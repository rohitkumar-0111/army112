from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.db.session import Base


def utc_now():
    return datetime.now(timezone.utc)


class Branch(Base):
    __tablename__ = "branch"

    id = Column(String(16), primary_key=True)  # NC-01, WC-02, EC-03, SC-04, HQ-GC
    name = Column(String(120), nullable=False)
    code = Column(String(64), nullable=False)
    dgo_name = Column(String(120), nullable=False)
    sla_pct = Column(String(16), default="97.0%")
    compliance_status = Column(String(32), default="COMPLIANT")


class Appointment(Base):
    __tablename__ = "appointment"

    id = Column(String(64), primary_key=True)  # Dir Proc, CFA, Chairman TEC, IFA, Branch DGO, Global Command HQ
    tier = Column(String(16), nullable=False)  # USER | DGO | HQ
    clearance = Column(String(64), nullable=False)
    public_key_pem = Column(Text, nullable=False)
    private_key_pem = Column(Text, nullable=False)


class Officer(Base):
    __tablename__ = "officer"

    id = Column(String(32), primary_key=True)  # IC-64219M, etc.
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    name = Column(String(120), nullable=False)
    email = Column(String(120), nullable=False)
    clearance = Column(String(64), nullable=False)


class AppointmentAssignment(Base):
    __tablename__ = "appointment_assignment"

    id = Column(Integer, primary_key=True, autoincrement=True)
    officer_id = Column(String(32), ForeignKey("officer.id"), nullable=False)
    appointment_id = Column(String(64), ForeignKey("appointment.id"), nullable=False)
    branch_id = Column(String(16), ForeignKey("branch.id"), nullable=False)
    active = Column(Boolean, default=True)


class PipelineStageMap(Base):
    __tablename__ = "pipeline_stage_map"

    state = Column(String(40), primary_key=True)
    stage_code = Column(String(8), nullable=False)  # 01..08
    stage_label = Column(String(40), nullable=False)  # 01 SoC .. 08 Payment
    sort_order = Column(Integer, nullable=False)


class StageNorm(Base):
    __tablename__ = "stage_norm"

    stage_code = Column(String(8), primary_key=True)
    stage_label = Column(String(40), nullable=False)
    norm_days = Column(Integer, nullable=False)


class ProcurementCase(Base):
    __tablename__ = "case"

    case_id = Column(String(32), primary_key=True)
    item = Column(String(200), nullable=False)
    qty = Column(Integer, nullable=False, default=1)
    route = Column(String(120), nullable=False, default="REVENUE ROUTE · DPM 2025")
    route_meta = Column(JSON, default=dict)
    est_value = Column(BigInteger, nullable=False)
    state = Column(String(40), ForeignKey("pipeline_stage_map.state"), nullable=False)
    pipeline_stage = Column(String(40), nullable=False)
    stage_entered_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    holder_appointment = Column(String(64), ForeignKey("appointment.id"), nullable=False)
    classification = Column(String(32), nullable=False, default="RESTRICTED")
    branch_id = Column(String(16), ForeignKey("branch.id"), nullable=False)
    price_key_released = Column(Boolean, default=False, nullable=False)
    encrypted_price_key = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    notes = relationship("Note", back_populates="case", cascade="all, delete-orphan")
    folios = relationship("Folio", back_populates="case", cascade="all, delete-orphan")
    bids = relationship("Bid", back_populates="case", cascade="all, delete-orphan")


class StateHistory(Base):
    __tablename__ = "state_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    from_state = Column(String(40), nullable=True)
    to_state = Column(String(40), nullable=False)
    at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    by_appointment = Column(String(64), nullable=False)


class Note(Base):
    __tablename__ = "note"
    __table_args__ = (UniqueConstraint("case_id", "note_no", name="uq_case_note_no"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    note_no = Column(Integer, nullable=False)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    type = Column(String(24), nullable=False, default="MINUTE")  # MINUTE | QUERY | APPROVAL
    author_appointment = Column(String(64), nullable=False)
    signature = Column(Text, nullable=False)
    signer_mode = Column(String(40), nullable=False, default="demo_software_signer")
    text = Column(Text, nullable=False)
    folio_refs = Column(JSON, default=list)
    signed_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    prev_hash = Column(String(64), nullable=False)
    hash = Column(String(64), nullable=False)

    case = relationship("ProcurementCase", back_populates="notes")


class NoteDraft(Base):
    __tablename__ = "note_draft"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    author_appointment = Column(String(64), nullable=False)
    text = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Folio(Base):
    __tablename__ = "folio"
    __table_args__ = (UniqueConstraint("case_id", "folio_no", name="uq_case_folio_no"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    folio_no = Column(Integer, nullable=False)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    doc_type = Column(String(32), nullable=False)  # SOC | RFP | TEC_REPORT | CST | SANCTION_ORDER | IFA_CONCURRENCE
    title = Column(String(200), nullable=False)
    file_path = Column(Text, nullable=False)
    sha256 = Column(String(64), nullable=False)
    superseded_by = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    case = relationship("ProcurementCase", back_populates="folios")


class Bid(Base):
    __tablename__ = "bid"

    bid_id = Column(String(32), primary_key=True)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    vendor_name = Column(String(120), nullable=False)
    encrypted_price = Column(Text, nullable=False)
    lpp_flag = Column(String(32), default="WITHIN_NORM")

    case = relationship("ProcurementCase", back_populates="bids")
    checks = relationship("BidCheck", back_populates="bid", cascade="all, delete-orphan")


class BidCheck(Base):
    __tablename__ = "bid_check"

    id = Column(Integer, primary_key=True, autoincrement=True)
    bid_id = Column(String(32), ForeignKey("bid.bid_id"), nullable=False)
    parameter = Column(String(80), nullable=False)
    result = Column(String(24), nullable=False)  # PASS | FAIL
    reason = Column(Text, default="")
    folio_ref = Column(String(64), default="")

    bid = relationship("Bid", back_populates="checks")


class GateDef(Base):
    __tablename__ = "gate_def"

    transition = Column(String(80), primary_key=True)  # e.g. TECH_EVAL->TEC_APPROVED
    required_roles = Column(JSON, nullable=False)
    required_folio_types = Column(JSON, nullable=False)


class GateSignature(Base):
    __tablename__ = "gate_signature"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    transition = Column(String(80), nullable=False)
    appointment = Column(String(64), nullable=False)
    signed_at = Column(DateTime(timezone=True), default=utc_now)
    signature = Column(Text, nullable=False)
    signed_via = Column(String(24), default="PORTAL")  # PORTAL | EMAIL_LINK


class BudgetHead(Base):
    __tablename__ = "budget_head"

    id = Column(String(32), primary_key=True)  # BH-110-04
    code_head = Column(String(64), nullable=False)
    title = Column(String(160), nullable=False)
    branch_id = Column(String(16), ForeignKey("branch.id"), nullable=False)
    allotment = Column(BigInteger, nullable=False)


class LedgerEntry(Base):
    __tablename__ = "ledger_entry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    budget_head_id = Column(String(32), ForeignKey("budget_head.id"), nullable=False)
    entry_type = Column(String(24), nullable=False)  # HOLD | COMMITMENT | EXPENDITURE
    amount = Column(BigInteger, nullable=False)
    case_id = Column(String(32), nullable=True)
    note = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class Contract(Base):
    __tablename__ = "contract"

    id = Column(Integer, primary_key=True, autoincrement=True)
    case_id = Column(String(32), ForeignKey("case.case_id"), unique=True, nullable=False)
    vendor_name = Column(String(120), nullable=False)
    supply_order_no = Column(String(64), nullable=False)
    pbg_expiry = Column(DateTime(timezone=True), nullable=False)
    delivery_due = Column(DateTime(timezone=True), nullable=False)


class LogLine(Base):
    __tablename__ = "log_line"

    seq = Column(Integer, primary_key=True, autoincrement=True)
    time = Column(String(32), nullable=False)
    actor_type = Column(String(24), nullable=False)  # OFFICER | AGENT | SYSTEM | HQ
    appointment = Column(String(64), nullable=False)
    branch_id = Column(String(16), nullable=False, default="NC-01")
    action = Column(String(64), nullable=False)
    object = Column(String(120), nullable=False)
    result = Column(String(32), nullable=False)
    rule_id = Column(String(40), default="")
    prev_hash = Column(String(64), nullable=False)
    hash = Column(String(64), nullable=False)


class RuleChunk(Base):
    __tablename__ = "rule_chunk"

    id = Column(Integer, primary_key=True, autoincrement=True)
    text = Column(Text, nullable=False)
    document = Column(String(120), nullable=False)
    clause = Column(String(64), nullable=False)
    page = Column(Integer, nullable=False)
    embedding = Column(JSON, nullable=False)  # 768-dim embedding vector


class AgentRun(Base):
    __tablename__ = "agent_run"

    id = Column(String(32), primary_key=True)
    case_id = Column(String(32), nullable=True)
    appointment = Column(String(64), nullable=False)
    query = Column(Text, nullable=False)
    tool_calls = Column(JSON, default=list)
    source_chunk_ids = Column(JSON, default=list)
    cosine_confidence = Column(Float, default=0.0)
    response = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class AgentDraft(Base):
    __tablename__ = "agent_draft"

    id = Column(String(32), primary_key=True)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    doc_type = Column(String(32), nullable=False)
    title = Column(String(200), nullable=False)
    draft_text = Column(Text, nullable=False)
    status = Column(String(24), default="READY")
    created_at = Column(DateTime(timezone=True), default=utc_now)


class EmailApprovalRequest(Base):
    __tablename__ = "email_approval_request"

    id = Column(String(32), primary_key=True)
    token_hash = Column(String(64), unique=True, nullable=False)
    case_id = Column(String(32), ForeignKey("case.case_id"), nullable=False)
    transition = Column(String(80), nullable=False)
    target_appointment = Column(String(64), nullable=False)
    recipient_email = Column(String(120), nullable=False)
    recipient_name = Column(String(120), nullable=False)
    attached_folio_ids = Column(JSON, default=list)
    status = Column(String(24), default="PENDING")  # PENDING | APPROVED | QUERY_RAISED | EXPIRED
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    acted_at = Column(DateTime(timezone=True), nullable=True)


class MailInbox(Base):
    __tablename__ = "mail_inbox"

    id = Column(String(32), primary_key=True)
    recipient_email = Column(String(120), nullable=False)
    recipient_name = Column(String(120), nullable=False)
    subject = Column(String(255), nullable=False)
    html_body = Column(Text, nullable=False)
    approval_token = Column(String(128), nullable=False)
    case_id = Column(String(32), nullable=False)
    smtp_status = Column(String(64), default="CAPTURED_OFFLINE")
    created_at = Column(DateTime(timezone=True), default=utc_now)


class InterbranchRequest(Base):
    __tablename__ = "interbranch_request"

    id = Column(String(32), primary_key=True)
    from_branch = Column(String(16), nullable=False)
    to_branch = Column(String(16), nullable=False)
    case_id = Column(String(32), nullable=True)
    requested_by = Column(String(120), nullable=False)
    subject = Column(String(255), nullable=False)
    rule_id = Column(String(64), nullable=False)
    status = Column(String(32), default="PENDING")  # PENDING | APPROVED | DENIED | BLOCKED
    reason = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now)


class DgoRule(Base):
    __tablename__ = "dgo_rule"

    id = Column(String(16), primary_key=True)
    branch_id = Column(String(16), nullable=False)
    plain_text = Column(Text, nullable=False)
    effect = Column(String(16), nullable=False, default="ALLOW")  # ALLOW | DENY
    keyword_scope = Column(String(64), nullable=False)
    enabled = Column(Boolean, default=True)


class TransferManifest(Base):
    __tablename__ = "transfer_manifest"

    id = Column(String(32), primary_key=True)
    portal = Column(String(32), nullable=False)  # GeM | CPPP | Bank PBG | PCDA
    case_id = Column(String(32), nullable=False)
    direction = Column(String(24), nullable=False)  # OUTBOUND | INBOUND
    step_index = Column(Integer, default=6)
    status = Column(String(32), default="PLANNED_BRIDGE")
    manifest_sha256 = Column(String(64), nullable=False)
    sanitised_fields = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class ChatMessage(Base):
    __tablename__ = "chat_message"

    id = Column(String(32), primary_key=True)
    session_id = Column(String(64), default="default", index=True)
    branch_id = Column(String(16), default="NC-01")
    sender = Column(String(16), nullable=False)  # user | agent
    routed_to = Column(String(80), default="MAIN AGENT · ORCHESTRATOR")
    time_label = Column(String(24), nullable=False)
    content = Column(Text, nullable=False)
    meta_json = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)
