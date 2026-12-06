from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import OfficerSession, create_access_token, get_current_session, verify_password
from app.db.crypto import compute_log_hash
from app.db.models import Appointment, AppointmentAssignment, Branch, LogLine, Officer
from app.db.session import get_db

router = APIRouter(tags=["auth"])


class LoginReq(BaseModel):
    username: str
    password: str


class DemoSwitchReq(BaseModel):
    role: str


def _serialize_session(officer: Officer, appt: Appointment, branch: Branch | None):
    accents = {"USER": "bg-sky-400", "DGO": "bg-emerald-400", "HQ": "bg-amber-400"}
    labels = {"USER": "Branch User", "DGO": "Branch DGO Official", "HQ": "Global Command HQ"}
    return {
        "id": officer.id,
        "username": officer.username,
        "role": appt.tier,
        "label": labels.get(appt.tier, appt.tier),
        "name": officer.name,
        "email": officer.email,
        "appointment": appt.id,
        "branch_id": branch.id if branch else "NC-01",
        "branch": f"{branch.name} – {branch.code}" if branch and branch.id != "HQ-GC" else (branch.name if branch else "NC-01"),
        "branchShort": branch.id if branch else "NC-01",
        "clearance": appt.clearance,
        "serviceId": officer.id,
        "accent": accents.get(appt.tier, "bg-sky-400"),
    }


def _append_auth_log(db: Session, appt_id: str, branch_id: str, action: str, obj: str):
    last = db.query(LogLine).order_by(LogLine.seq.desc()).first()
    prev_h = last.hash if last else "GENESIS"
    next_seq = (last.seq + 1) if last else 1
    tm = datetime.now().strftime("%H:%M")
    lh = compute_log_hash(prev_h, next_seq, tm, appt_id, action, obj, "PASS")
    db.add(LogLine(
        time=tm, actor_type="OFFICER", appointment=appt_id, branch_id=branch_id,
        action=action, object=obj, result="PASS", rule_id="RBAC-3CHECK", prev_hash=prev_h, hash=lh,
    ))


@router.post("/api/login")
@router.post("/api/auth/login")
def login(req: LoginReq, db: Session = Depends(get_db)):
    officer = db.query(Officer).filter(Officer.username == req.username.strip().lower()).first()
    if not officer or not verify_password(req.password, officer.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    assign = db.query(AppointmentAssignment).filter(
        AppointmentAssignment.officer_id == officer.id, AppointmentAssignment.active == True
    ).first()
    appt = db.query(Appointment).filter(Appointment.id == assign.appointment_id).first()
    branch = db.query(Branch).filter(Branch.id == assign.branch_id).first()
    token = create_access_token(officer, appt, assign.branch_id)
    return {"access_token": token, "token_type": "bearer", "user": _serialize_session(officer, appt, branch)}


@router.post("/api/auth/demo-switch")
def demo_switch(req: DemoSwitchReq, db: Session = Depends(get_db)):
    tier = req.role.strip().upper()
    appt = db.query(Appointment).filter(Appointment.tier == tier).first()
    if not appt:
        raise HTTPException(status_code=404, detail=f"No appointment for tier {tier}")
    # Prefer Dir Proc for USER, Branch DGO for DGO, Global Command HQ for HQ
    preferred = {"USER": "Dir Proc", "DGO": "Branch DGO", "HQ": "Global Command HQ"}.get(tier)
    if preferred:
        p_appt = db.query(Appointment).filter(Appointment.id == preferred).first()
        if p_appt:
            appt = p_appt
    assign = db.query(AppointmentAssignment).filter(
        AppointmentAssignment.appointment_id == appt.id, AppointmentAssignment.active == True
    ).first()
    officer = db.query(Officer).filter(Officer.id == assign.officer_id).first()
    branch = db.query(Branch).filter(Branch.id == assign.branch_id).first()
    token = create_access_token(officer, appt, assign.branch_id)
    _append_auth_log(db, appt.id, assign.branch_id, "DEMO_SWITCH", f"{officer.name} ({appt.id})")
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": _serialize_session(officer, appt, branch)}


@router.get("/api/auth/me")
def me(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    branch = db.query(Branch).filter(Branch.id == session.branch_id).first()
    return {"user": _serialize_session(session.officer, session.appointment, branch)}
