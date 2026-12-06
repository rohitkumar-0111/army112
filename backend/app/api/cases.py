from datetime import datetime, timezone
import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import OfficerSession, check_case_access, get_current_session
from app.db.crypto import decrypt_price
from app.db.models import (
    Bid,
    BidCheck,
    Folio,
    GateSignature,
    Note,
    NoteDraft,
    ProcurementCase,
    StageNorm,
)
from app.db.session import get_db
from app.services.procurement_ops import (
    add_custom_bid,
    append_log_line,
    append_signed_note,
    create_custom_case,
    create_folio_document,
    execute_raise_query,
    execute_sign_and_forward,
    get_stage_meta,
    save_stage_inputs,
    update_case_details,
)
from app.services.route_registry import build_route_spec

router = APIRouter(prefix="/api", tags=["cases"])


class CreateCaseReq(BaseModel):
    item: str
    qty: int = 100
    est_value: int = 5000000
    route: str = "REVENUE ROUTE · DPM 2025"
    classification: str = "RESTRICTED"
    route_code: str | None = None
    addons: list[str] = []
    route_fields: dict = {}


class PatchCaseReq(BaseModel):
    item: str | None = None
    qty: int | None = None
    est_value: int | None = None
    route: str | None = None
    classification: str | None = None
    route_code: str | None = None
    addons: list[str] | None = None
    route_fields: dict | None = None


class AddBidReq(BaseModel):
    vendor_name: str
    price: int
    compliant: bool = True
    reason: str = "OEM & QR parameters verified"


class NoteReq(BaseModel):
    text: str
    draft_only: bool = False


class SignReq(BaseModel):
    remark: str = ""
    stage_inputs: dict = {}


class QueryReq(BaseModel):
    question: str


class GenerateFolioReq(BaseModel):
    doc_type: str = "TEC_REPORT"
    stage_inputs: dict = {}


def _serialize_case(c: ProcurementCase, db: Session):
    norms = {n.stage_label: n.norm_days for n in db.query(StageNorm).all()}
    now = datetime.now(timezone.utc)
    entered = c.stage_entered_at.replace(tzinfo=timezone.utc) if c.stage_entered_at.tzinfo is None else c.stage_entered_at
    day_curr = max(0, (now - entered).days)
    day_norm = norms.get(c.pipeline_stage, 10)

    notes = db.query(Note).filter(Note.case_id == c.case_id).order_by(Note.note_no.asc()).all()
    folios = db.query(Folio).filter(Folio.case_id == c.case_id).order_by(Folio.folio_no.asc()).all()
    sigs = db.query(GateSignature).filter(GateSignature.case_id == c.case_id).all()
    signed_roles = {s.appointment for s in sigs}

    sig_chain = [
        {"role": r, "signed": (r in signed_roles) or (r == "CFA" and c.price_key_released)}
        for r in ["Chairman TEC", "Technical rep (DGQA)", "User rep", "CFA"]
    ]

    bids_out = []
    for b in db.query(Bid).filter(Bid.case_id == c.case_id).order_by(Bid.bid_id.asc()).all():
        chk = db.query(BidCheck).filter(BidCheck.bid_id == b.bid_id).first()
        price_val = decrypt_price(b.encrypted_price, c.encrypted_price_key) if c.price_key_released else None
        bids_out.append({
            "bid_id": b.bid_id,
            "vendor_name": b.vendor_name,
            "lpp_flag": b.lpp_flag,
            "result": "Compliant" if (not chk or chk.result == "PASS") else "Non-compliant",
            "reason": chk.reason if chk else "",
            "folio_ref": chk.folio_ref if chk else "",
            "price": price_val,
            "price_display": f"₹ {price_val:,}" if price_val is not None else "SEALED",
        })

    return {
        "case_id": c.case_id,
        "item": c.item,
        "qty": c.qty,
        "route": c.route,
        "route_spec": build_route_spec(c.route, c.route_meta),
        "est_value": c.est_value,
        "est_cost": f"₹ {c.est_value / 10000000:.2f} Cr" if c.est_value >= 10000000 else f"₹ {c.est_value:,}",
        "state": c.state,
        "pipeline_stage": c.pipeline_stage,
        "day_current": day_curr,
        "day_norm": day_norm,
        "stalled": day_curr > day_norm,
        "holder": c.holder_appointment,
        "classification": c.classification,
        "branch_id": c.branch_id,
        "price_key_released": c.price_key_released,
        "stage_meta": get_stage_meta(c.state, (c.route_meta or {}).get("route_code") or c.route),
        "notes": [
            {
                "note_no": n.note_no,
                "type": n.type,
                "author": n.author_appointment,
                "signer_mode": n.signer_mode,
                "text": n.text,
                "signed_at": n.signed_at.strftime("%d %b · %H:%M"),
                "hash": n.hash[:12] + "...",
            }
            for n in notes
        ],
        "folios": list({
            f.doc_type: {
                "id": f.id,
                "folio_no": f.folio_no,
                "doc_type": f.doc_type,
                "title": f.title,
                "sha256": f.sha256,
                "pdf_url": f"/api/folios/{f.id}/pdf",
            }
            for f in folios
        }.values()),
        "bids": bids_out,
        "signature_chain": sig_chain,
    }


@router.get("/cases")
def list_cases(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    q = db.query(ProcurementCase)
    if session.role != "HQ":
        q = q.filter(ProcurementCase.branch_id == session.branch_id)
    rows = q.order_by(ProcurementCase.created_at.desc(), ProcurementCase.case_id.asc()).all()
    return {
        "cases": [
            {
                "case_id": c.case_id,
                "item": c.item,
                "qty": c.qty,
                "est_value": c.est_value,
                "state": c.state,
                "pipeline_stage": c.pipeline_stage,
                "holder": c.holder_appointment,
                "branch_id": c.branch_id,
                "price_key_released": c.price_key_released,
            }
            for c in rows
        ]
    }


@router.post("/cases")
def create_case(req: CreateCaseReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = create_custom_case(
        db=db,
        item=req.item,
        qty=req.qty,
        est_value=req.est_value,
        route=req.route,
        classification=req.classification,
        branch_id=session.branch_id if session.branch_id != "HQ-GC" else "NC-01",
        creator_appointment=session.appointment_id,
        route_code=req.route_code,
        addons=req.addons,
        route_fields=req.route_fields,
    )
    db.commit()
    return {"case": _serialize_case(c, db)}


@router.get("/cases/{case_id}")
def get_case(case_id: str, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    return {"case": _serialize_case(c, db)}


@router.patch("/cases/{case_id}")
def patch_case(case_id: str, req: PatchCaseReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    _, changes, _ = update_case_details(
        db,
        c,
        session.appointment_id,
        item=req.item,
        qty=req.qty,
        est_value=req.est_value,
        route=req.route,
        classification=req.classification,
        route_code=req.route_code,
        addons=req.addons,
        route_fields=req.route_fields,
    )
    if changes:
        db.commit()
    return {"case": _serialize_case(c, db), "changes": changes}


@router.post("/cases/{case_id}/bids")
def add_case_bid(case_id: str, req: AddBidReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    add_custom_bid(db, c, req.vendor_name, req.price, req.compliant, req.reason)
    db.commit()
    return {"case": _serialize_case(c, db)}


@router.get("/cases/{case_id}/notes")
def get_case_notes(case_id: str, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    return {"notes": _serialize_case(c, db)["notes"]}


@router.post("/cases/{case_id}/notes")
def post_case_note(case_id: str, req: NoteReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    if req.draft_only:
        draft = db.query(NoteDraft).filter(NoteDraft.case_id == case_id, NoteDraft.author_appointment == session.appointment_id).first()
        if draft:
            draft.text = req.text
        else:
            db.add(NoteDraft(case_id=case_id, author_appointment=session.appointment_id, text=req.text))
        db.commit()
        return {"saved_draft": True}

    append_signed_note(db, c, "MINUTE", session.appointment_id, req.text.strip())
    append_log_line(db, "OFFICER", session.appointment_id, c.branch_id, "APPEND_NOTE", case_id, "SIGNED")
    db.commit()
    return {"case": _serialize_case(c, db)}


@router.post("/cases/{case_id}/sign")
def sign_case_gate(case_id: str, req: SignReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    if session.role == "USER" and session.appointment_id not in (c.holder_appointment, "Dir Proc"):
        raise HTTPException(403, f"Gate signature requires {c.holder_appointment} or DGO/HQ authority")

    if req.stage_inputs:
        save_stage_inputs(db, c, req.stage_inputs)
    try:
        execute_sign_and_forward(db, c, session.appointment_id, session.officer.name, req.remark, signed_via="PORTAL")
    except ValueError as e:
        raise HTTPException(400, str(e))
    db.commit()
    return {"case": _serialize_case(c, db)}


@router.post("/cases/{case_id}/query")
def query_case(case_id: str, req: QueryReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    execute_raise_query(db, c, session.appointment_id, session.officer.name, req.question)
    db.commit()
    return {"case": _serialize_case(c, db)}


@router.get("/cases/{case_id}/bids")
def get_case_bids(case_id: str, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    data = _serialize_case(c, db)
    return {"case_id": case_id, "price_key_released": c.price_key_released, "bids": data["bids"]}


@router.post("/cases/{case_id}/folios/generate")
def generate_case_folio(case_id: str, req: GenerateFolioReq, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    c = db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first()
    if not c:
        raise HTTPException(404, "Case not found")
    check_case_access(session, c)
    if req.stage_inputs:
        save_stage_inputs(db, c, req.stage_inputs)
    from seed_rules import DOCUMENT_FORMATS
    official_title = (DOCUMENT_FORMATS.get(req.doc_type) or {}).get("title") or req.doc_type.replace("_", " ").title()
    f_obj = create_folio_document(
        db,
        c,
        req.doc_type,
        official_title,
        "",
    )
    append_log_line(db, "OFFICER", session.appointment_id, c.branch_id, "GENERATE_PDF", f"{case_id} Folio {f_obj.folio_no}", "PASS")
    db.commit()
    return {"folio": {"id": f_obj.id, "folio_no": f_obj.folio_no, "doc_type": f_obj.doc_type, "title": f_obj.title, "sha256": f_obj.sha256, "pdf_url": f"/api/folios/{f_obj.id}/pdf"}}


@router.get("/folios/{folio_id}/pdf")
def stream_folio_pdf(folio_id: int, db: Session = Depends(get_db)):
    f = db.query(Folio).filter(Folio.id == folio_id).first()
    if not f or not os.path.exists(f.file_path):
        raise HTTPException(404, "Folio PDF not found")
    return FileResponse(
        f.file_path,
        media_type="application/pdf",
        content_disposition_type="inline",
        filename=os.path.basename(f.file_path),
    )
