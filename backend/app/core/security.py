from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable
import hashlib
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import JWT_ALGORITHM, JWT_SECRET
from app.db.models import Appointment, AppointmentAssignment, Officer, ProcurementCase
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class OfficerSession:
    officer: Officer
    appointment: Appointment
    branch_id: str

    @property
    def role(self) -> str:
        return self.appointment.tier

    @property
    def appointment_id(self) -> str:
        return self.appointment.id

    @property
    def clearance(self) -> str:
        return self.appointment.clearance


def hash_password(password: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), b"adn-c2-salt", 100_000).hex()


def verify_password(plain_password: str, password_hash: str) -> bool:
    return hash_password(plain_password) == password_hash


def create_access_token(officer: Officer, appointment: Appointment, branch_id: str) -> str:
    payload = {
        "sub": officer.id,
        "username": officer.username,
        "appointment_id": appointment.id,
        "tier": appointment.tier,
        "branch_id": branch_id,
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_session(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> OfficerSession:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        officer_id = payload.get("sub")
        appt_id = payload.get("appointment_id")
        branch_id = payload.get("branch_id", "NC-01")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    officer = db.query(Officer).filter(Officer.id == officer_id).first()
    appt = db.query(Appointment).filter(Appointment.id == appt_id).first()
    if not officer or not appt:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalid")
    return OfficerSession(officer=officer, appointment=appt, branch_id=branch_id)


def require_roles(*allowed_tiers: str) -> Callable:
    def _guard(session: OfficerSession = Depends(get_current_session)) -> OfficerSession:
        if session.role not in allowed_tiers:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"3-Check RBAC Gate Blocked: Tier {session.role} lacks {', '.join(allowed_tiers)}",
            )
        return session

    return _guard


def check_case_access(session: OfficerSession, case: ProcurementCase, require_holder: bool = False):
    """3-Check Access Gate: (1) Tier, (2) Appointment Role, (3) Branch/Clearance & Case Membership."""
    if session.role != "HQ" and case.branch_id != session.branch_id:
        raise HTTPException(status_code=403, detail="3-Check Gate Blocked: Cross-branch case access denied")
    if case.classification == "TOP SECRET" and "TOP" not in session.clearance:
        raise HTTPException(status_code=403, detail="3-Check Gate Blocked: Insufficient clearance")
    if require_holder and session.role == "USER" and case.holder_appointment != session.appointment_id:
        if session.appointment_id != "Dir Proc":
            raise HTTPException(
                status_code=403,
                detail=f"3-Check Gate Blocked: Case currently held by {case.holder_appointment}",
            )
