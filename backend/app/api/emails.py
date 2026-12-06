from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import hashlib
import json
import os
import secrets
import smtplib
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import (
    APP_BASE_URL,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USER,
    SMTP_USE_SSL,
    SMTP_USE_TLS,
    STORAGE_DIR,
)
from app.core.security import OfficerSession, check_case_access, get_current_session
from app.db.models import (
    AppointmentAssignment,
    EmailApprovalRequest,
    Folio,
    MailInbox,
    Officer,
    ProcurementCase,
)
from app.db.session import gen_id, get_db
from app.services.procurement_ops import (
    append_log_line,
    create_folio_document,
    execute_raise_query,
    execute_sign_and_forward,
    get_stage_meta,
)

router = APIRouter(prefix="/api", tags=["email-approvals"])

MAIL_CONFIG_PATH = os.path.join(os.path.dirname(STORAGE_DIR), "mail_config.json")
_MAIL_LOCK = Lock()

APPOINTMENT_EMAILS = {
    "CFA": ("cfa.nc01@adn.army.mil.in", "Brig. A. K. Sharma (CFA)"),
    "IFA": ("ifa.nc01@adn.army.mil.in", "Shri R. K. Verma, IDAS (IFA)"),
    "Chairman TEC": ("tec.nc01@adn.army.mil.in", "Col. S. Nair (Chairman TEC)"),
    "Dir Proc": ("dir.proc.nc01@adn.army.mil.in", "Col. R. S. Rathore (Dir Proc)"),
    "Branch DGO": ("dgo.nc01@adn.army.mil.in", "Brig. V. K. Menon (Branch DGO)"),
}


class SendApprovalEmailReq(BaseModel):
    target_appointment: str | None = None
    recipient_email: str | None = None
    recipient_name: str | None = None
    save_as_default: bool = True


class EmailActReq(BaseModel):
    action: str  # APPROVE | QUERY
    remark: str = ""


class OfficerContactUpdate(BaseModel):
    appointment_id: str
    name: str
    email: str


class SmtpConfigUpdate(BaseModel):
    host: str
    port: int = 587
    username: str = ""
    password: str | None = None
    from_email: str = ""
    use_tls: bool = True
    use_ssl: bool = False


class MailConfigReq(BaseModel):
    officers: list[OfficerContactUpdate] = []
    smtp: SmtpConfigUpdate | None = None


class TestEmailReq(BaseModel):
    to_email: str


def _default_mail_config() -> dict:
    return {
        "smtp": {
            "host": SMTP_HOST,
            "port": SMTP_PORT,
            "username": SMTP_USER,
            "password": SMTP_PASSWORD,
            "from_email": SMTP_FROM,
            "use_tls": SMTP_USE_TLS,
            "use_ssl": SMTP_USE_SSL,
        },
        "officers": {},
    }


def _load_mail_config() -> dict:
    with _MAIL_LOCK:
        cfg = _default_mail_config()
        if os.path.exists(MAIL_CONFIG_PATH):
            try:
                with open(MAIL_CONFIG_PATH, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    if isinstance(raw.get("smtp"), dict):
                        cfg["smtp"].update(raw["smtp"])
                    if isinstance(raw.get("officers"), dict):
                        cfg["officers"] = raw["officers"]
            except Exception:
                pass
        return cfg


def _save_mail_config(cfg: dict) -> None:
    with _MAIL_LOCK:
        os.makedirs(os.path.dirname(MAIL_CONFIG_PATH), exist_ok=True)
        with open(MAIL_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)


def _resolve_branch_officers(db: Session, branch_id: str) -> list[dict]:
    cfg = _load_mail_config()
    saved_branch = cfg.get("officers", {}).get(branch_id, {})

    db_map: dict[str, tuple[str, str]] = {}
    rows = (
        db.query(AppointmentAssignment, Officer)
        .join(Officer, AppointmentAssignment.officer_id == Officer.id)
        .filter(AppointmentAssignment.branch_id == branch_id, AppointmentAssignment.active == True)
        .all()
    )
    for assign, off in rows:
        db_map[assign.appointment_id] = (off.email, off.name)

    roles = ["Dir Proc", "Chairman TEC", "IFA", "CFA", "Branch DGO"]
    out = []
    for role in roles:
        def_email, def_name = APPOINTMENT_EMAILS.get(role, ("", role))
        db_email, db_name = db_map.get(role, (def_email, def_name))
        entry = saved_branch.get(role, {})
        out.append({
            "appointment_id": role,
            "name": entry.get("name") or db_name,
            "email": entry.get("email") or db_email,
        })
    return out


def _get_recipient_for_role(db: Session, branch_id: str, tgt: str) -> tuple[str, str]:
    for item in _resolve_branch_officers(db, branch_id):
        if item["appointment_id"] == tgt:
            return item["email"], item["name"]
    return APPOINTMENT_EMAILS.get(tgt, ("cfa.nc01@adn.army.mil.in", f"{tgt} Officer"))


def _send_via_smtp(
    recipient_email: str,
    subject: str,
    html_body: str,
    attachments: list[tuple[str, bytes]] | None = None,
) -> tuple[str, str]:
    """Send real HTML email + PDF attachments via configured SMTP (TLS/SSL/local), returning (status, detail)."""
    smtp_cfg = _load_mail_config()["smtp"]
    host = str(smtp_cfg.get("host") or SMTP_HOST).strip()
    port = int(smtp_cfg.get("port") or SMTP_PORT)
    user = str(smtp_cfg.get("username") or "").strip()
    pwd = str(smtp_cfg.get("password") or "")
    from_addr = str(smtp_cfg.get("from_email") or user or SMTP_FROM).strip()
    use_tls = bool(smtp_cfg.get("use_tls", True))
    use_ssl = bool(smtp_cfg.get("use_ssl", False)) or port == 465

    if not recipient_email or "@" not in recipient_email:
        return "CAPTURED_OFFLINE_INBOX", "Invalid recipient email address"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = recipient_email
    msg.set_content("Please view this clearance request in HTML or open the approval link provided.")
    msg.add_alternative(html_body, subtype="html")

    for fname, data in attachments or []:
        msg.add_attachment(data, maintype="application", subtype="pdf", filename=fname)

    # Localhost 1025 with no server is treated cleanly as offline demo fallback
    try:
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, timeout=10) as s:
                s.ehlo()
                if user and pwd:
                    s.login(user, pwd)
                s.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=10) as s:
                s.ehlo()
                if use_tls and port != 1025:
                    s.starttls()
                    s.ehlo()
                if user and pwd:
                    s.login(user, pwd)
                s.send_message(msg)
        return "SENT_SMTP", f"Delivered via {host}:{port} to {recipient_email}"
    except Exception as exc:
        return "CAPTURED_OFFLINE_INBOX", f"{host}:{port} unavailable ({exc})"


def dispatch_stage_approval_email(
    db: Session,
    c: ProcurementCase,
    sender_appointment: str,
    target_appointment: str | None = None,
    recipient_email: str | None = None,
    recipient_name: str | None = None,
    save_as_default: bool = True,
) -> dict:
    route_code = (c.route_meta or {}).get("route_code") or c.route
    meta = get_stage_meta(c.state, route_code)
    tgt = target_appointment or meta["approver"]
    def_email, def_name = _get_recipient_for_role(db, c.branch_id, tgt)
    r_email = (recipient_email or "").strip() or def_email
    r_name = (recipient_name or "").strip() or def_name

    # Persist console-entered email for this officer role when requested
    if save_as_default and recipient_email and recipient_email.strip():
        cfg = _load_mail_config()
        cfg.setdefault("officers", {}).setdefault(c.branch_id, {})[tgt] = {
            "name": r_name,
            "email": r_email,
        }
        _save_mail_config(cfg)
        for assign, off in (
            db.query(AppointmentAssignment, Officer)
            .join(Officer, AppointmentAssignment.officer_id == Officer.id)
            .filter(AppointmentAssignment.branch_id == c.branch_id, AppointmentAssignment.appointment_id == tgt)
            .all()
        ):
            off.email = r_email
            if recipient_name and recipient_name.strip():
                off.name = r_name

    # Ensure the stage's required official document exists as a PDF folio
    doc_type = meta["doc_type"]
    existing = db.query(Folio).filter(Folio.case_id == c.case_id, Folio.doc_type == doc_type).first()
    if not existing:
        create_folio_document(
            db,
            c,
            doc_type,
            f"{doc_type.replace('_', ' ').title()}",
            "",
        )

    folios = db.query(Folio).filter(Folio.case_id == c.case_id).order_by(Folio.folio_no.desc()).limit(3).all()
    folio_ids = [f.id for f in folios]
    attachments: list[tuple[str, bytes]] = []
    for f in folios[:2]:
        if f.file_path and os.path.exists(f.file_path):
            try:
                with open(f.file_path, "rb") as pf:
                    attachments.append((os.path.basename(f.file_path), pf.read()))
            except Exception:
                pass

    raw_token = secrets.token_urlsafe(24)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    approve_url = f"{APP_BASE_URL}/approve/{raw_token}"

    ear = EmailApprovalRequest(
        id=gen_id("EAR"),
        token_hash=token_hash,
        case_id=c.case_id,
        transition=f"{c.state}->{meta['next_state']}",
        target_appointment=tgt,
        recipient_email=r_email,
        recipient_name=r_name,
        attached_folio_ids=folio_ids,
        status="PENDING",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=48),
    )
    db.add(ear)

    folio_list_html = "".join(
        f"<li><b>{f.title}</b> — SHA-256: <code>{f.sha256[:20]}...</code></li>" for f in folios
    )
    html_body = f"""
    <div style="font-family:sans-serif;background:#06090B;color:#F1F5F9;padding:24px;border:1px solid #1E293B;border-radius:8px;">
      <div style="color:#34D399;font-size:12px;letter-spacing:1px;">{c.classification} · INTEGRATED HQ OF MoD (ARMY) · {c.branch_id}</div>
      <h2 style="margin:8px 0;color:#F8FAFC;">Clearance Action Required: {c.case_id} — {c.item}</h2>
      <p>Stage: <b>{c.pipeline_stage} ({c.state})</b> → Next: <b>{meta['next_stage']} ({meta['next_state']})</b> | Est. Value: <b>Rs. {c.est_value:,}</b></p>
      <p>Approving Authority: <b>{tgt} ({r_name})</b></p>
      <p>Action Requested: <b>{meta['action_label']}</b></p>
      <p>Attached Documents ({len(attachments)} PDF(s) attached):</p>
      <ul>{folio_list_html}</ul>
      <p style="margin-top:18px;">
        <a href="{approve_url}" style="background:#10B981;color:#042F2E;padding:10px 18px;text-decoration:none;border-radius:6px;font-weight:600;display:inline-block;">
          Review &amp; Approve Document →
        </a>
      </p>
      <p style="font-size:11px;color:#94A3B8;margin-top:16px;">If button fails, open: {approve_url}</p>
    </div>
    """
    subject = f"[{c.classification}] {tgt} Approval: {c.case_id} ({c.item}) — {c.pipeline_stage}"
    smtp_status, smtp_detail = _send_via_smtp(r_email, subject, html_body, attachments=attachments)

    db.add(MailInbox(
        id=gen_id("MAIL"),
        recipient_email=r_email,
        recipient_name=r_name,
        subject=subject,
        html_body=html_body,
        approval_token=raw_token,
        case_id=c.case_id,
        smtp_status=smtp_status,
    ))
    append_log_line(db, "OFFICER", sender_appointment, c.branch_id, "DISPATCH_EMAIL", f"{c.case_id} ({c.pipeline_stage}) -> {r_email}", smtp_status)
    return {
        "request_id": ear.id,
        "token": raw_token,
        "approve_url": f"/approve/{raw_token}",
        "target_appointment": tgt,
        "recipient_email": r_email,
        "recipient_name": r_name,
        "smtp_status": smtp_status,
        "smtp_detail": smtp_detail,
    }


@router.get("/mail/config")
def get_mail_config(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    branch_id = session.branch_id if session.branch_id != "HQ-GC" else "NC-01"
    cfg = _load_mail_config()
    sc = cfg["smtp"]
    return {
        "branch_id": branch_id,
        "officers": _resolve_branch_officers(db, branch_id),
        "smtp": {
            "host": sc.get("host", SMTP_HOST),
            "port": int(sc.get("port", SMTP_PORT)),
            "username": sc.get("username", ""),
            "from_email": sc.get("from_email", SMTP_FROM),
            "use_tls": bool(sc.get("use_tls", True)),
            "use_ssl": bool(sc.get("use_ssl", False)),
            "has_password": bool(sc.get("password")),
            "configured": bool(sc.get("host") and int(sc.get("port", 1025)) != 1025),
        },
    }


@router.put("/mail/config")
def update_mail_config(req: MailConfigReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    branch_id = session.branch_id if session.branch_id != "HQ-GC" else "NC-01"
    cfg = _load_mail_config()
    branch_map = cfg.setdefault("officers", {}).setdefault(branch_id, {})

    for item in req.officers:
        branch_map[item.appointment_id] = {
            "name": item.name.strip(),
            "email": item.email.strip(),
        }
        for _, off in (
            db.query(AppointmentAssignment, Officer)
            .join(Officer, AppointmentAssignment.officer_id == Officer.id)
            .filter(AppointmentAssignment.branch_id == branch_id, AppointmentAssignment.appointment_id == item.appointment_id)
            .all()
        ):
            off.email = item.email.strip()
            if item.name.strip():
                off.name = item.name.strip()

    if req.smtp:
        cur = cfg["smtp"]
        cur["host"] = req.smtp.host.strip()
        cur["port"] = int(req.smtp.port)
        cur["username"] = req.smtp.username.strip()
        cur["from_email"] = (req.smtp.from_email or req.smtp.username or SMTP_FROM).strip()
        cur["use_tls"] = bool(req.smtp.use_tls)
        cur["use_ssl"] = bool(req.smtp.use_ssl)
        if req.smtp.password is not None and req.smtp.password != "":
            cur["password"] = req.smtp.password

    _save_mail_config(cfg)
    db.commit()
    return get_mail_config(session, db)


@router.post("/mail/test")
def send_test_email(req: TestEmailReq, session: OfficerSession = Depends(get_current_session)):
    html = (
        "<div style='font-family:sans-serif;padding:18px;background:#06090B;color:#F1F5F9;border:1px solid #1E293B;'>"
        "<h3 style='color:#34D399;margin-top:0;'>IHQ of MoD (Army) · Procurement Console SMTP Test</h3>"
        f"<p>SMTP delivery verified successfully for branch <b>{session.branch_id}</b> at {datetime.now().strftime('%d %b %Y %H:%M')}.</p>"
        "</div>"
    )
    status, detail = _send_via_smtp(req.to_email.strip(), "[TEST] Army Procurement Console SMTP Verification", html)
    return {"status": status, "detail": detail}


@router.post("/cases/{case_id}/send-approval-email")
def send_approval_email(
    case_id: str,
    req: SendApprovalEmailReq,
    session: OfficerSession = Depends(get_current_session),
    db: Session = Depends(get_db),
):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    res = dispatch_stage_approval_email(
        db,
        c,
        session.appointment_id,
        req.target_appointment,
        req.recipient_email,
        req.recipient_name,
        save_as_default=req.save_as_default,
    )
    db.commit()
    return res


@router.get("/mail-inbox")
def list_mail_inbox(db: Session = Depends(get_db)):
    mails = db.query(MailInbox).order_by(MailInbox.created_at.desc()).all()
    return {
        "emails": [
            {
                "id": m.id,
                "recipient_email": m.recipient_email,
                "recipient_name": m.recipient_name,
                "subject": m.subject,
                "html_body": m.html_body,
                "approval_token": m.approval_token,
                "case_id": m.case_id,
                "smtp_status": m.smtp_status,
                "created_at": m.created_at.strftime("%d %b · %H:%M"),
            }
            for m in mails
        ]
    }


@router.get("/approvals/email/{token}")
def get_email_approval(token: str, db: Session = Depends(get_db)):
    th = hashlib.sha256(token.encode("utf-8")).hexdigest()
    ear = db.query(EmailApprovalRequest).filter(EmailApprovalRequest.token_hash == th).first()
    if not ear:
        raise HTTPException(404, "Approval token invalid or not found")
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == ear.case_id).first()
    folios = db.query(Folio).filter(Folio.id.in_(ear.attached_folio_ids or [])).all()
    return {
        "status": ear.status,
        "target_appointment": ear.target_appointment,
        "recipient_name": ear.recipient_name,
        "case": {
            "case_id": c.case_id,
            "item": c.item,
            "qty": c.qty,
            "est_value": c.est_value,
            "state": c.state,
            "pipeline_stage": c.pipeline_stage,
            "classification": c.classification,
            "price_key_released": c.price_key_released,
        },
        "folios": [
            {"id": f.id, "folio_no": f.folio_no, "title": f.title, "sha256": f.sha256, "pdf_url": f"/api/folios/{f.id}/pdf"}
            for f in folios
        ],
    }


@router.post("/approvals/email/{token}/act")
def act_on_email_approval(token: str, req: EmailActReq, db: Session = Depends(get_db)):
    th = hashlib.sha256(token.encode("utf-8")).hexdigest()
    ear = db.query(EmailApprovalRequest).filter(EmailApprovalRequest.token_hash == th).first()
    if not ear:
        raise HTTPException(404, "Approval token not found")
    if ear.status != "PENDING":
        raise HTTPException(400, f"Already acted upon ({ear.status})")

    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == ear.case_id).first()
    act = req.action.strip().upper()
    if act == "APPROVE":
        try:
            execute_sign_and_forward(db, c, ear.target_appointment, ear.recipient_name, req.remark, signed_via="EMAIL_LINK")
        except ValueError as e:
            raise HTTPException(400, str(e))
        ear.status = "APPROVED"
    elif act == "QUERY":
        execute_raise_query(db, c, ear.target_appointment, ear.recipient_name, req.remark or "Clarification requested via email link.")
        ear.status = "QUERY_RAISED"
    else:
        raise HTTPException(400, "Action must be APPROVE or QUERY")

    ear.acted_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": ear.status, "case_state": c.state, "pipeline_stage": c.pipeline_stage, "price_key_released": c.price_key_released}
