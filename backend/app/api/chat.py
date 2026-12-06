from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator_graph
from app.core.security import get_current_user
from app.db.models import AuditLog, ChatMessage, User
from app.db.session import gen_id, get_db

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatSendReq(BaseModel):
    message: str
    context: str = "MAIN AGENT"
    case_id: str | None = None
    session_id: str = "default"


def _serialize_msg(m: ChatMessage):
    return {
        "id": m.id,
        "sender": m.sender,
        "routedTo": m.routed_to,
        "time": m.time_label,
        "content": m.content,
        "actions": (m.meta_json or {}).get("actions", []),
    }


@router.get("")
def get_chat_history(session_id: str = "default", current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at.asc()).all()
    return {"messages": [_serialize_msg(m) for m in msgs]}


@router.post("")
def send_chat(req: ChatSendReq, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now_hm = datetime.now().strftime("%H:%M")
    user_msg = ChatMessage(
        id=gen_id("m"),
        session_id=req.session_id,
        branch_id=current_user.branch_id,
        sender="user",
        routed_to=req.context,
        time_label=now_hm,
        content=req.message.strip(),
        meta_json={},
    )
    db.add(user_msg)

    result = orchestrator_graph.invoke({
        "message": req.message.strip(),
        "context": req.context,
        "case_id": req.case_id,
        "branch_id": current_user.branch_id,
        "intent": "",
        "routed_to": "MAIN AGENT · ORCHESTRATOR",
        "reply": "",
        "actions": [],
        "db": db,
    })

    agent_msg = ChatMessage(
        id=gen_id("m"),
        session_id=req.session_id,
        branch_id=current_user.branch_id,
        sender="agent",
        routed_to=result["routed_to"],
        time_label=now_hm,
        content=result["reply"],
        meta_json={"actions": result.get("actions", [])},
    )
    db.add(agent_msg)

    db.add(AuditLog(
        id=gen_id("LOG"),
        time_label=now_hm,
        category="AGENT",
        branch_id=current_user.branch_id,
        actor=result["routed_to"],
        message=f"Processed query in context [{req.context}]: {req.message[:80]}",
    ))
    db.commit()
    return {"user_message": _serialize_msg(user_msg), "agent_message": _serialize_msg(agent_msg)}
