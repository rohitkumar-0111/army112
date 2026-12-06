from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.supervisor import supervisor_graph
from app.core.security import OfficerSession, get_current_session
from app.db.models import AgentRun, ChatMessage
from app.db.session import gen_id, get_db
from app.services.procurement_ops import append_log_line

router = APIRouter(prefix="/api", tags=["assistant"])


class AssistantAskReq(BaseModel):
    question: str
    case_id: str | None = None
    context: str = "MAIN AGENT"
    session_id: str = "default"


def _serialize_message(m: ChatMessage) -> dict:
    return {
        "id": m.id,
        "sender": m.sender,
        "routedTo": m.routed_to,
        "time": m.time_label,
        "content": m.content,
        "actions": (m.meta_json or {}).get("actions", []),
        "sources": (m.meta_json or {}).get("sources", []),
        "confidence": (m.meta_json or {}).get("confidence"),
    }


def _build_sessions_list(db: Session, branch_id: str, role: str) -> list[dict]:
    q = db.query(ChatMessage)
    if role != "HQ":
        q = q.filter((ChatMessage.branch_id == branch_id) | (ChatMessage.session_id == "default"))
    rows = q.order_by(ChatMessage.created_at.asc()).all()

    grouped: dict[str, list[ChatMessage]] = {}
    for m in rows:
        grouped.setdefault(m.session_id, []).append(m)

    sessions_out = []
    for sid, msgs in grouped.items():
        first_user = next((m.content for m in msgs if m.sender == "user"), None)
        last_msg = msgs[-1]
        title = (first_user[:44] + "...") if first_user and len(first_user) > 44 else (first_user or ("Primary C2 Thread" if sid == "default" else "New Main Agent Chat"))
        preview = (last_msg.content.replace("\n", " ")[:68] + "...") if len(last_msg.content) > 68 else last_msg.content.replace("\n", " ")
        sessions_out.append({
            "session_id": sid,
            "title": title,
            "preview": preview,
            "message_count": len(msgs),
            "time": last_msg.time_label,
            "_sort": last_msg.created_at,
        })
    sessions_out.sort(key=lambda x: x["_sort"], reverse=True)
    for s in sessions_out:
        s.pop("_sort", None)
    return sessions_out


@router.get("/chat/sessions")
def list_chat_sessions(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    return {"sessions": _build_sessions_list(db, session.branch_id, session.role)}


@router.post("/chat/sessions")
def create_chat_session(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    sid = gen_id("chat")
    now_hm = datetime.now().strftime("%H:%M")
    welcome = ChatMessage(
        id=gen_id("m"),
        session_id=sid,
        branch_id=session.branch_id,
        sender="agent",
        routed_to="MAIN AGENT · ORCHESTRATOR",
        time_label=now_hm,
        content=f"ADN Main Agent ready in isolated mode ({session.branch_id}). Start a custom procurement case or ask any question.",
        meta_json={"actions": []},
    )
    db.add(welcome)
    db.commit()
    return {
        "session": {
            "session_id": sid,
            "title": "New Main Agent Chat",
            "preview": welcome.content[:68],
            "message_count": 1,
            "time": now_hm,
        },
        "messages": [_serialize_message(welcome)],
    }


@router.delete("/chat/sessions/{session_id}")
def delete_chat_session(session_id: str, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    if session_id == "default":
        now_hm = datetime.now().strftime("%H:%M")
        db.add(ChatMessage(
            id="m-0",
            session_id="default",
            branch_id=session.branch_id,
            sender="agent",
            routed_to="MAIN AGENT · ORCHESTRATOR",
            time_label=now_hm,
            content=f"ADN Main Agent online in isolated mode ({session.branch_id}). Start a custom procurement case or ask any DPM 2025 question.",
            meta_json={"status": "ONLINE"},
        ))
    db.commit()
    return {"sessions": _build_sessions_list(db, session.branch_id, session.role)}


@router.get("/chat")
def get_chat(session_id: str = "default", session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc()).all()
    return {"session_id": session_id, "messages": [_serialize_message(m) for m in msgs]}


@router.post("/assistant/ask")
@router.post("/chat")
def assistant_ask(req: AssistantAskReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    q = req.question.strip()
    now_hm = datetime.now().strftime("%H:%M")

    # Fetch last 8 chat turns BEFORE adding the new user message so follow-ups make sense
    recent_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == req.session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(8)
        .all()
    )
    history_text = "\n".join(
        f"{'USER' if m.sender == 'user' else m.routed_to}: {m.content[:260]}"
        for m in reversed(recent_msgs)
    )

    user_msg = ChatMessage(
        id=gen_id("m"),
        session_id=req.session_id,
        branch_id=session.branch_id,
        sender="user",
        routed_to=req.context,
        time_label=now_hm,
        content=q,
        meta_json={},
    )
    db.add(user_msg)

    out = supervisor_graph.invoke({
        "question": q,
        "history": history_text,
        "context": req.context,
        "case_id": req.case_id,
        "branch_id": session.branch_id,
        "appointment_id": session.appointment_id,
        "officer_name": session.officer.name,
        "role": session.role,
        "target_agent": "",
        "pending_agents": [],
        "agent_outputs": [],
        "tool": "",
        "params": {},
        "routed_to": "MAIN AGENT · ORCHESTRATOR",
        "reply": "",
        "actions": [],
        "sources": [],
        "confidence": 0.0,
        "tool_calls": [],
        "source_chunk_ids": [],
        "db": db,
    })

    db.add(AgentRun(
        id=gen_id("RUN"),
        case_id=req.case_id,
        appointment=session.appointment_id,
        query=q,
        tool_calls=out.get("tool_calls", []),
        source_chunk_ids=out.get("source_chunk_ids", []),
        cosine_confidence=out.get("confidence", 0.0),
        response=out["reply"],
    ))

    agent_msg = ChatMessage(
        id=gen_id("m"),
        session_id=req.session_id,
        branch_id=session.branch_id,
        sender="agent",
        routed_to=out["routed_to"],
        time_label=now_hm,
        content=out["reply"],
        meta_json={"actions": out.get("actions", []), "sources": out.get("sources", []), "confidence": out.get("confidence", 0.0)},
    )
    db.add(agent_msg)
    append_log_line(db, "AGENT", session.appointment_id, session.branch_id, "ORCHESTRATOR", out["routed_to"], "PASS")
    db.commit()

    return {
        "user_message": {"id": user_msg.id, "sender": "user", "routedTo": req.context, "time": now_hm, "content": q},
        "agent_message": {
            "id": agent_msg.id,
            "sender": "agent",
            "routedTo": out["routed_to"],
            "time": now_hm,
            "content": out["reply"],
            "actions": out.get("actions", []),
            "sources": out.get("sources", []),
            "confidence": out.get("confidence", 0.0),
        },
    }
