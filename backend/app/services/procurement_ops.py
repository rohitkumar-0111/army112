from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.db.crypto import (
    compute_log_hash,
    compute_note_hash,
    decrypt_price,
    encrypt_price,
    generate_case_price_key,
    sign_with_software_key,
)
from app.db.models import (
    Appointment,
    Bid,
    BidCheck,
    BudgetHead,
    Contract,
    Folio,
    GateSignature,
    LedgerEntry,
    LogLine,
    Note,
    ProcurementCase,
    RuleChunk,
    StateHistory,
)
from app.services.doc_generator import generate_folio_pdf
from app.services.rag_engine import lookup_manual_form_guidance, resolve_stage_manual_forms
from app.services.route_registry import (
    PROCUREMENT_ROUTES,
    build_route_spec,
    get_route_pipeline,
    get_route_stage_override,
    get_stage_input_fields,
    resolve_route_code,
)
from seed_rules import DOCUMENT_FORMATS

# Complete 3-Phase, 8-Stage Indian Army Procurement State Machine
# Aligns with the 4 Authorities: Line Directorate (Dir Proc), Technical Agency (DGQA/EME), IFA & PCDA, CFA
STAGE_FLOW = {
    "DRAFT_SOC": {
        "phase": "Phase 1: Before Buying",
        "authority": "1. Line Directorate (Dir Proc / SO-1)",
        "next_state": "SPECS_VETTED",
        "next_stage": "01 SoC",
        "next_holder": "Chairman TEC",
        "doc_type": "SOC",
        "approver": "Dir Proc",
        "action_label": "Approve SoC & Send QRs to DGQA/EME",
        "required_doc": "SoC + QRs / Tech Specs + Market Survey",
    },
    "SOC_APPROVED": {
        "phase": "Phase 1: Before Buying",
        "authority": "2. Technical Agency (DGQA/EME)",
        "next_state": "SPECS_VETTED",
        "next_stage": "02 AoN",
        "next_holder": "Chairman TEC",
        "doc_type": "QRS",
        "approver": "Chairman TEC",
        "action_label": "Vet QRs & Market Survey / LPP",
        "required_doc": "QRs + Market Survey / LPP Report",
    },
    "SPECS_VETTED": {
        "phase": "Phase 1: Before Buying",
        "authority": "3. IFA & Budget Branch",
        "next_state": "FIN_VETTING",
        "next_stage": "02 AoN",
        "next_holder": "IFA",
        "doc_type": "BAC",
        "approver": "IFA",
        "action_label": "Issue BAC & Route Draft RFP to IFA",
        "required_doc": "BAC (Budget Availability) + Draft RFP",
    },
    "FIN_VETTING": {
        "phase": "Phase 1: Before Buying",
        "authority": "3. IFA (Mandatory Financial Gate)",
        "next_state": "SANCTIONED",
        "next_stage": "02 AoN",
        "next_holder": "CFA",
        "doc_type": "IFA_CONCURRENCE",
        "approver": "IFA",
        "action_label": "Sign IFA Concurrence Note → Forward to CFA",
        "required_doc": "IFA Concurrence Note (Mandatory Gate)",
    },
    "OBSERVATION": {
        "phase": "Phase 1: Before Buying",
        "authority": "1. Line Directorate (Dir Proc)",
        "next_state": "FIN_VETTING",
        "next_stage": "02 AoN",
        "next_holder": "IFA",
        "doc_type": "IFA_CONCURRENCE",
        "approver": "Dir Proc",
        "action_label": "Resolve Query & Resubmit to IFA",
        "required_doc": "Query Reply & IFA Concurrence Note",
    },
    "SANCTIONED": {
        "phase": "Phase 1 → Phase 2",
        "authority": "4. CFA (AoN / Expenditure Sanction)",
        "next_state": "RFP_ISSUED",
        "next_stage": "03 RFP",
        "next_holder": "Dir Proc",
        "doc_type": "AON",
        "approver": "CFA",
        "action_label": "Sign AoN & Publish RFP (Unlocks Tender)",
        "required_doc": "AoN / Expenditure Sanction + Published RFP",
    },
    "RFP_ISSUED": {
        "phase": "Phase 2: Choosing the Vendor",
        "authority": "1. Line Directorate (Tender Opening Board)",
        "next_state": "BIDS_RECEIVED",
        "next_stage": "03 RFP",
        "next_holder": "Dir Proc",
        "doc_type": "BID_OPENING",
        "approver": "Dir Proc",
        "action_label": "Open Sealed Bids & Record Bid Opening Sheet",
        "required_doc": "Published RFP + Bid Opening Sheet",
    },
    "BIDS_RECEIVED": {
        "phase": "Phase 2: Choosing the Vendor",
        "authority": "2. Technical Agency (TEC + DGQA)",
        "next_state": "TECH_EVAL",
        "next_stage": "04 TEC",
        "next_holder": "CFA",
        "doc_type": "TEC_REPORT",
        "approver": "Chairman TEC",
        "action_label": "Sign TEC Report & Forward to CFA",
        "required_doc": "TEC Report (Technical Check First)",
    },
    "TECH_EVAL": {
        "phase": "Phase 2: Choosing the Vendor",
        "authority": "4. CFA (Unlocks Price Bids)",
        "next_state": "TEC_APPROVED",
        "next_stage": "05 CNC",
        "next_holder": "CFA",
        "doc_type": "CST",
        "approver": "CFA",
        "action_label": "CFA Approve TEC & Unlock Price Bids (CST)",
        "required_doc": "TEC Report + Unlocked CST",
    },
    "TEC_APPROVED": {
        "phase": "Phase 2: Choosing the Vendor",
        "authority": "3. CNC + IFA Rep",
        "next_state": "CNC",
        "next_stage": "05 CNC",
        "next_holder": "CFA",
        "doc_type": "CNC_MINUTES",
        "approver": "IFA",
        "action_label": "Conclude CNC & Sign Price Reasonability (IFA)",
        "required_doc": "CST + CNC Minutes & Price Reasonability",
    },
    "PRICE_OPEN": {
        "phase": "Phase 2: Choosing the Vendor",
        "authority": "4. CFA (Final Award Sanction)",
        "next_state": "AWARD_SANCTIONED",
        "next_stage": "05 CNC",
        "next_holder": "Dir Proc",
        "doc_type": "SANCTION_ORDER",
        "approver": "CFA",
        "action_label": "Grant Final Award Sanction (CFA)",
        "required_doc": "CNC Minutes + Award Sanction",
    },
    "CNC": {
        "phase": "Phase 2 → Phase 3",
        "authority": "4. CFA (Final Award Sanction)",
        "next_state": "CONTRACTED",
        "next_stage": "06 Contract",
        "next_holder": "Dir Proc",
        "doc_type": "SUPPLY_ORDER",
        "approver": "CFA",
        "action_label": "Sanction Award & Sign Supply Order + PBG",
        "required_doc": "Supply Order / Contract + Bank PBG (3–5%)",
    },
    "AWARD_SANCTIONED": {
        "phase": "Phase 3: After Buying",
        "authority": "1. Contract Operating Officer",
        "next_state": "CONTRACTED",
        "next_stage": "06 Contract",
        "next_holder": "Dir Proc",
        "doc_type": "SUPPLY_ORDER",
        "approver": "Dir Proc",
        "action_label": "Sign Supply Order & Verify Bank PBG",
        "required_doc": "Supply Order + PBG Verification",
    },
    "CONTRACTED": {
        "phase": "Phase 3: After Buying",
        "authority": "2. Technical Agency (DGQA QAO)",
        "next_state": "INSPECTED",
        "next_stage": "07 I-Note",
        "next_holder": "Dir Proc",
        "doc_type": "INSPECTION_NOTE",
        "approver": "Chairman TEC",
        "action_label": "DGQA Factory Inspection & Issue I-Note",
        "required_doc": "I-Note (Gate: No I-Note, No Dispatch)",
    },
    "INSPECTED": {
        "phase": "Phase 3: After Buying",
        "authority": "1. Depot Receipt Board / CO",
        "next_state": "RECEIVED",
        "next_stage": "07 I-Note",
        "next_holder": "Dir Proc",
        "doc_type": "CRV",
        "approver": "Dir Proc",
        "action_label": "Sign CRV / CRIV (Stock Ledger Entry)",
        "required_doc": "CRV / CRIV with Ledger Folio & Stamp",
    },
    "RECEIVED": {
        "phase": "Phase 3: After Buying",
        "authority": "3. Consignee / IFA",
        "next_state": "BILLED",
        "next_stage": "08 Payment",
        "next_holder": "IFA",
        "doc_type": "CONTINGENT_BILL",
        "approver": "Dir Proc",
        "action_label": "Countersign Contingent Bill & Forward to PCDA",
        "required_doc": "Contingent Bill + Tax Invoice + I-Note + CRV",
    },
    "BILLED": {
        "phase": "Phase 3: After Buying",
        "authority": "3. PCDA (Defence Finance & Accounts)",
        "next_state": "PAID",
        "next_stage": "08 Payment",
        "next_holder": "IFA",
        "doc_type": "CONTINGENT_BILL",
        "approver": "IFA",
        "action_label": "PCDA Audit & Release Payment (RTGS/NEFT)",
        "required_doc": "Audited Contingent Bill & RTGS Advice",
    },
    "PAID": {
        "phase": "Phase 3: Completed",
        "authority": "3. PCDA / Contract Cell",
        "next_state": "PAID",
        "next_stage": "08 Payment",
        "next_holder": "Dir Proc",
        "doc_type": "CONTINGENT_BILL",
        "approver": "IFA",
        "action_label": "Case Closed (Paid via PCDA)",
        "required_doc": "Payment Closure Record",
    },
}


def get_stage_meta(state: str, route_code: str | None = None) -> dict:
    """Return stage metadata and stage-specific officer input schema from the active route pipeline."""
    override = get_route_stage_override(state, route_code) if route_code else None
    base = override if override else dict(STAGE_FLOW.get(state, STAGE_FLOW["DRAFT_SOC"]))
    base["input_fields"] = get_stage_input_fields(state, route_code)
    return base


def save_stage_inputs(db: Session, case: ProcurementCase, stage_inputs: dict | None) -> dict:
    """Persist stage-specific officer inputs into case.route_meta['stage_inputs'] so generated official PDFs reflect real data."""
    rm = dict(case.route_meta or {})
    merged = dict(rm.get("stage_inputs") or {})
    for k, v in (stage_inputs or {}).items():
        if v is not None and str(v).strip() != "":
            merged[str(k)] = str(v).strip()
    rm["stage_inputs"] = merged
    case.route_meta = rm
    flag_modified(case, "route_meta")
    db.flush()
    return merged


def append_log_line(db: Session, actor_type: str, appointment: str, branch_id: str, action: str, obj: str, result: str, rule_id: str = ""):
    last = db.query(LogLine).order_by(LogLine.seq.desc()).first()
    prev_h = last.hash if last else "GENESIS"
    next_seq = (last.seq + 1) if last else 1
    tm = datetime.now().strftime("%H:%M")
    lh = compute_log_hash(prev_h, next_seq, tm, appointment, action, obj, result)
    line = LogLine(
        time=tm,
        actor_type=actor_type,
        appointment=appointment,
        branch_id=branch_id,
        action=action,
        object=obj,
        result=result,
        rule_id=rule_id,
        prev_hash=prev_h,
        hash=lh,
    )
    db.add(line)
    return line


def append_signed_note(
    db: Session,
    case: ProcurementCase,
    note_type: str,
    author_appointment: str,
    text: str,
    folio_refs: list[int] | None = None,
) -> Note:
    last_note = db.query(Note).filter(Note.case_id == case.case_id).order_by(Note.note_no.desc()).first()
    next_no = (last_note.note_no + 1) if last_note else 1
    prev_h = last_note.hash if last_note else "GENESIS"
    appt = db.query(Appointment).filter(Appointment.id == author_appointment).first() or db.query(Appointment).first()
    signed_dt = datetime.now(timezone.utc).replace(microsecond=0)
    sig = sign_with_software_key(text, appt.private_key_pem)
    nh = compute_note_hash(prev_h, next_no, author_appointment, text, signed_dt)

    note = Note(
        note_no=next_no,
        case_id=case.case_id,
        type=note_type,
        author_appointment=author_appointment,
        signature=sig,
        signer_mode="demo_software_signer",
        text=text,
        folio_refs=folio_refs or [],
        signed_at=signed_dt,
        prev_hash=prev_h,
        hash=nh,
    )
    db.add(note)
    return note


def create_folio_document(
    db: Session,
    case: ProcurementCase,
    doc_type: str,
    title: str,
    summary: str,
    explicit_form_code: str | None = None,
    ai_draft: dict | None = None,
) -> Folio:
    existing = (
        db.query(Folio)
        .filter(Folio.case_id == case.case_id, Folio.doc_type == doc_type)
        .order_by(Folio.folio_no.desc())
        .first()
    )
    if existing:
        target_fno = existing.folio_no
    else:
        last_f = db.query(Folio).filter(Folio.case_id == case.case_id).order_by(Folio.folio_no.desc()).first()
        target_fno = (last_f.folio_no + 1) if last_f else 1

    bids = db.query(Bid).filter(Bid.case_id == case.case_id).all()
    bid_dicts = []
    for b in bids:
        chk = db.query(BidCheck).filter(BidCheck.bid_id == b.bid_id).first()
        bid_dicts.append({
            "vendor_name": b.vendor_name,
            "encrypted_price": b.encrypted_price,
            "lpp_flag": b.lpp_flag,
            "result": "Compliant" if (not chk or chk.result == "PASS") else "Non-compliant",
        })

    notes = [
        {"note_no": n.note_no, "author_appointment": n.author_appointment, "text": n.text}
        for n in db.query(Note).filter(Note.case_id == case.case_id).order_by(Note.note_no.asc()).all()
    ]

    # Lookup canonical format specification + exact Vol. II DPMF templates via LangChain RAG
    fmt_chunk = db.query(RuleChunk).filter(RuleChunk.clause == f"FORMAT-{doc_type}").first()
    format_spec = DOCUMENT_FORMATS.get(doc_type)
    route_spec = build_route_spec(case.route, case.route_meta)
    route_spec["branch_id"] = case.branch_id
    manual_forms = resolve_stage_manual_forms(
        db,
        doc_type=doc_type,
        route_spec=route_spec,
        explicit_form_code=explicit_form_code,
        query_hint=f"{title} {summary}",
    )
    manual_guidance = lookup_manual_form_guidance(
        db,
        doc_type,
        route_spec.get("label", case.route),
        form_codes=[f["code"] for f in manual_forms],
        refers_to=manual_forms[0].get("refers_to", "") if manual_forms else "",
    )
    if manual_guidance:
        route_spec["manual_excerpt"] = manual_guidance

    bh = db.query(BudgetHead).first()
    entries = db.query(LedgerEntry).filter(LedgerEntry.budget_head_id == bh.id).all() if bh else []
    spent = sum(e.amount for e in entries if e.entry_type == "EXPENDITURE")
    committed = sum(e.amount for e in entries if e.entry_type == "COMMITMENT")
    allot = bh.allotment if bh else 100000000
    budget_snap = {
        "code_head": bh.code_head if bh else "110/04",
        "allotment": allot,
        "spent": spent,
        "committed": committed,
        "free": max(0, allot - spent - committed),
    }

    fpath, sha = generate_folio_pdf(
        case_id=case.case_id,
        folio_no=target_fno,
        doc_type=doc_type,
        title=title,
        item=case.item,
        qty=case.qty,
        route=case.route,
        est_value=case.est_value,
        classification=case.classification,
        holder=case.holder_appointment,
        notes=notes,
        bids=bid_dicts if (bid_dicts and doc_type in ("BID_OPENING", "TEC_REPORT", "CST", "CNC_MINUTES", "AON", "SANCTION_ORDER", "SUPPLY_ORDER")) else None,
        price_key_released=case.price_key_released,
        encrypted_price_key=case.encrypted_price_key,
        extra_summary=summary,
        format_spec=format_spec,
        route_spec=route_spec,
        budget_snapshot=budget_snap,
        manual_forms=manual_forms,
        ai_draft=ai_draft,
    )
    applied_forms_lbl = ", ".join(m["code"] for m in manual_forms) or (fmt_chunk.clause if fmt_chunk else f"FORMAT-{doc_type}")
    if fmt_chunk or manual_forms:
        append_log_line(db, "SYSTEM", "FormatRegistry", case.branch_id, "RAG_FORMAT_LOCK", f"{case.case_id} {applied_forms_lbl}", "LOCKED", applied_forms_lbl)
    if existing:
        existing.title = title
        existing.file_path = fpath
        existing.sha256 = sha
        db.flush()
        return existing

    folio = Folio(folio_no=target_fno, case_id=case.case_id, doc_type=doc_type, title=title, file_path=fpath, sha256=sha)
    db.add(folio)
    db.flush()
    return folio


def create_custom_case(
    db: Session,
    item: str,
    qty: int,
    est_value: int,
    route: str = "REVENUE ROUTE · DPM 2025",
    classification: str = "RESTRICTED",
    branch_id: str = "NC-01",
    creator_appointment: str = "Dir Proc",
    route_code: str | None = None,
    addons: list[str] | None = None,
    route_fields: dict | None = None,
    agent_rationale: str = "",
    rag_sources: list[dict] | None = None,
) -> ProcurementCase:
    """Create a brand-new custom procurement case at Stage 01 SoC with dynamic route forms, SOC PDF & Note 1."""
    count = db.query(ProcurementCase).count()
    case_id = f"PR-{800 + count + 1:04d}"
    while db.query(ProcurementCase).filter(ProcurementCase.case_id == case_id).first():
        count += 1
        case_id = f"PR-{800 + count + 1:04d}"

    r_code = resolve_route_code(route_code or route)
    route_label = PROCUREMENT_ROUTES[r_code]["label"] if (route_code or route not in ("REVENUE ROUTE · DPM 2025", "CAPITAL ROUTE · DAP 2020")) else route
    r_meta = {
        "route_code": r_code,
        "addons": list(addons or []),
        "fields": dict(route_fields or {}),
        "agent_rationale": agent_rationale,
        "rag_sources": list(rag_sources or []),
    }

    steps = get_route_pipeline(r_code)
    step0 = steps[0]
    meta0 = get_stage_meta("DRAFT_SOC", r_code)
    init_stage = step0["stage_name"]
    init_doc = step0["doc_type"]
    init_holder = meta0.get("approver", "Dir Proc")

    key = generate_case_price_key()
    case = ProcurementCase(
        case_id=case_id,
        item=item.strip(),
        qty=max(1, qty),
        route=route_label,
        route_meta=r_meta,
        est_value=max(1000, est_value),
        state="DRAFT_SOC",
        pipeline_stage=init_stage,
        stage_entered_at=datetime.now(timezone.utc),
        holder_appointment=init_holder,
        classification=classification,
        branch_id=branch_id,
        price_key_released=False,
        encrypted_price_key=key,
    )
    db.add(case)
    db.flush()

    append_signed_note(
        db,
        case,
        "MINUTE",
        creator_appointment,
        f"Initiated {r_code} procurement case {case_id} ({len(steps)}-stage pipeline) for {qty:,} x {item} (Est. Rs. {est_value:,}) under {route_label}. Folio 1 ({step0['dpmf']}) generated.",
        folio_refs=[1],
    )
    create_folio_document(
        db,
        case,
        init_doc,
        f"{step0['stage_name']} ({step0['dpmf']})",
        f"Initiated {qty:,} units of {item} (Est. Rs. {est_value:,}) under {route_label}. Required at {init_stage}: {meta0.get('required_doc', step0['dpmf'])}.",
    )
    db.add(StateHistory(case_id=case_id, from_state=None, to_state="DRAFT_SOC", by_appointment=creator_appointment))
    append_log_line(db, "OFFICER", creator_appointment, branch_id, "CREATE_CASE", f"{case_id} ({item})", "PASS", "DPM-2.1")
    return case


def update_case_details(
    db: Session,
    case: ProcurementCase,
    appointment_id: str,
    item: str | None = None,
    qty: int | None = None,
    est_value: int | None = None,
    route: str | None = None,
    classification: str | None = None,
    route_code: str | None = None,
    addons: list[str] | None = None,
    route_fields: dict | None = None,
) -> tuple[ProcurementCase, list[str], Folio | None]:
    """Update editable fields on an existing procurement case with a hash-chained minute note and audit log."""
    changes: list[str] = []
    if item is not None and item.strip() and item.strip() != case.item:
        changes.append(f"Item: '{case.item}' -> '{item.strip()}'")
        case.item = item.strip()
    if qty is not None and int(qty) > 0 and int(qty) != case.qty:
        changes.append(f"Qty: {case.qty:,} -> {int(qty):,}")
        case.qty = int(qty)
    if est_value is not None and int(est_value) > 0 and int(est_value) != case.est_value:
        changes.append(f"Est. Cost: Rs. {case.est_value:,} -> Rs. {int(est_value):,}")
        case.est_value = int(est_value)
    cur_meta = dict(case.route_meta or {})
    if route_code is not None or (route is not None and route.strip()):
        new_code = resolve_route_code(route_code or route)
        new_label = PROCUREMENT_ROUTES[new_code]["label"] if route_code else route.strip()
        if new_label != case.route or cur_meta.get("route_code") != new_code:
            changes.append(f"Route: '{case.route}' -> '{new_label}'")
            case.route = new_label
            cur_meta["route_code"] = new_code
    if addons is not None and list(addons) != list(cur_meta.get("addons") or []):
        changes.append(f"Vol. II Add-Ons: {', '.join(addons) or 'None'}")
        cur_meta["addons"] = list(addons)
    if route_fields is not None and dict(route_fields) != dict(cur_meta.get("fields") or {}):
        merged_f = {**(cur_meta.get("fields") or {}), **route_fields}
        cur_meta["fields"] = merged_f
        changes.append("Route schedule fields updated")
    case.route_meta = cur_meta
    if classification is not None and classification.strip().upper() != case.classification:
        cls_u = classification.strip().upper()
        changes.append(f"Classification: {case.classification} -> {cls_u}")
        case.classification = cls_u

    if not changes:
        return case, [], None

    # Keep active commitment ledger entry aligned if est_value or item changed after RFP_ISSUED
    for le in db.query(LedgerEntry).filter(LedgerEntry.case_id == case.case_id, LedgerEntry.entry_type == "COMMITMENT").all():
        le.amount = case.est_value
        le.note = f"AoN/IFA commitment for {case.item}"

    summary = "; ".join(changes)
    meta = get_stage_meta(case.state)
    doc_type = "SOC" if case.state == "DRAFT_SOC" else meta["doc_type"]
    folio = create_folio_document(
        db,
        case,
        doc_type,
        f"Amended {doc_type.replace('_', ' ').title()} ({case.pipeline_stage})",
        f"Amended case {case.case_id} details by {appointment_id}: {summary}.",
    )
    append_signed_note(
        db,
        case,
        "MINUTE",
        appointment_id,
        f"Edited {case.case_id} details: {summary}. Amended Folio {folio.folio_no} ({doc_type}) generated.",
        folio_refs=[folio.folio_no],
    )
    append_log_line(db, "OFFICER", appointment_id, case.branch_id, "EDIT_CASE", f"{case.case_id}: {summary}", "PASS", "DPM-2.1")
    db.flush()
    return case, changes, folio


def add_custom_bid(
    db: Session,
    case: ProcurementCase,
    vendor_name: str,
    price_inr: int,
    compliant: bool = True,
    reason: str = "OEM & QR parameters verified",
) -> Bid:
    bid_count = db.query(Bid).filter(Bid.case_id == case.case_id).count()
    bid_id = f"BID-{case.case_id.replace('PR-', '')}-{bid_count + 1}"
    enc = encrypt_price(price_inr, case.encrypted_price_key)
    lpp = "WITHIN_NORM" if price_inr <= int(case.est_value * 1.05) else "ABOVE_ESTIMATE"
    b = Bid(bid_id=bid_id, case_id=case.case_id, vendor_name=vendor_name.strip(), encrypted_price=enc, lpp_flag=lpp)
    db.add(b)
    db.add(BidCheck(bid_id=bid_id, parameter="QR & OEM Compliance", result="PASS" if compliant else "FAIL", reason=reason, folio_ref="TEC Check"))
    append_log_line(db, "OFFICER", "Dir Proc", case.branch_id, "LOG_SEALED_BID", f"{case.case_id} · {vendor_name}", "ENCRYPTED", "DPM-4.18")
    db.flush()
    return b


def _get_l1_compliant_bid(db: Session, case: ProcurementCase) -> tuple[str | None, int | None]:
    """Return (vendor_name, decrypted_price) of lowest compliant bid, or (None, None)."""
    best_vendor, best_price = None, None
    for b in db.query(Bid).filter(Bid.case_id == case.case_id).all():
        failed = db.query(BidCheck).filter(BidCheck.bid_id == b.bid_id, BidCheck.result == "FAIL").first()
        if failed:
            continue
        p = decrypt_price(b.encrypted_price, case.encrypted_price_key)
        if p is not None and (best_price is None or p < best_price):
            best_vendor, best_price = b.vendor_name, p
    return best_vendor, best_price


def validate_stage_prerequisites(db: Session, case: ProcurementCase) -> None:
    """Block stage advancement unless required case, budget, and vendor bid data is present."""
    st = case.state
    if st == "PAID":
        raise ValueError(f"{case.case_id} is already completed and PAID.")

    if not case.item or not case.item.strip() or case.qty <= 0 or case.est_value <= 0:
        raise ValueError(f"Cannot advance {case.case_id}: valid item description, quantity, and estimated value are required.")

    route_spec = build_route_spec(case.route, case.route_meta)
    max_lim = route_spec.get("max_limit_inr")
    if max_lim is not None and case.est_value > max_lim and st == "DRAFT_SOC":
        raise ValueError(
            f"Route limit exceeded for {route_spec['label']}: ceiling is Rs. {max_lim:,}, but {case.case_id} is Rs. {case.est_value:,}. "
            f"Switch to OTE/ATE, Capital, or edit the estimated cost."
        )

    if st in ("DRAFT_SOC", "SPECS_VETTED", "FIN_VETTING", "SANCTIONED"):
        bh = db.query(BudgetHead).first()
        existing_comm = db.query(LedgerEntry).filter(LedgerEntry.case_id == case.case_id, LedgerEntry.entry_type == "COMMITMENT").first()
        if bh and not existing_comm:
            entries = db.query(LedgerEntry).filter(LedgerEntry.budget_head_id == bh.id).all()
            spent = sum(e.amount for e in entries if e.entry_type == "EXPENDITURE")
            committed = sum(e.amount for e in entries if e.entry_type == "COMMITMENT")
            free = max(0, bh.allotment - spent - committed)
            if case.est_value > free:
                raise ValueError(
                    f"Insufficient Defence Budget under Code Head {bh.code_head}: {case.case_id} needs Rs. {case.est_value:,}, only Rs. {free:,} is free."
                )

    if route_spec.get("requires_bids", True) and st in ("RFP_ISSUED", "BIDS_RECEIVED"):
        bid_cnt = db.query(Bid).filter(Bid.case_id == case.case_id).count()
        if bid_cnt == 0:
            raise ValueError(
                f"Cannot advance {case.case_id} from {st} ({case.pipeline_stage}): at least 1 vendor bid must be entered first. "
                f"Add a bid in the Bids tab or say 'add bid from Bharat Electronics for 95 lakh'."
            )

    if route_spec.get("requires_bids", True) and st in ("TECH_EVAL", "TEC_APPROVED", "PRICE_OPEN", "CNC"):
        bids = db.query(Bid).filter(Bid.case_id == case.case_id).all()
        if not bids:
            raise ValueError(
                f"Cannot advance {case.case_id} from {st} ({case.pipeline_stage}): no vendor bids logged. Add at least 1 compliant bid first."
            )
        l1_vendor, _ = _get_l1_compliant_bid(db, case)
        if not l1_vendor:
            raise ValueError(
                f"Cannot advance {case.case_id} from {st}: at least 1 technically compliant vendor bid (PASS) is required before CNC/Contract."
            )


def execute_sign_and_forward(
    db: Session,
    case: ProcurementCase,
    appointment_id: str,
    officer_name: str,
    remark: str = "",
    signed_via: str = "PORTAL",
):
    """Atomic 8-stage transition: validate prerequisites, sign gate, hash-chain note, advance stage, unlock bids, generate PDF."""
    validate_stage_prerequisites(db, case)
    old_state = case.state

    meta = get_stage_meta(old_state, (case.route_meta or {}).get("route_code") or case.route)
    new_state = meta["next_state"]
    new_stage = meta["next_stage"]
    new_holder = meta["next_holder"]
    doc_type = meta["doc_type"]
    transition = f"{old_state}->{new_state}"

    # Unlock sealed price bids when reaching/passing TEC approval or compressed award gates
    if old_state == "TECH_EVAL" or new_state in ("TEC_APPROVED", "CNC", "CONTRACTED"):
        case.price_key_released = True

    l1_vendor, l1_price = _get_l1_compliant_bid(db, case)

    # Budget ledger transitions (COMMITMENT at Sanction/RFP/Contract; converts to EXPENDITURE when PAID)
    bh = db.query(BudgetHead).first()
    if bh and new_state in ("SANCTIONED", "RFP_ISSUED", "CONTRACTED"):
        existing_comm = db.query(LedgerEntry).filter(LedgerEntry.case_id == case.case_id, LedgerEntry.entry_type == "COMMITMENT").first()
        if not existing_comm:
            db.add(LedgerEntry(budget_head_id=bh.id, entry_type="COMMITMENT", amount=case.est_value, case_id=case.case_id, note=f"AoN/IFA commitment for {case.item}"))
    elif bh and new_state == "PAID":
        db.query(LedgerEntry).filter(LedgerEntry.case_id == case.case_id, LedgerEntry.entry_type == "COMMITMENT").delete()
        existing_exp = db.query(LedgerEntry).filter(LedgerEntry.case_id == case.case_id, LedgerEntry.entry_type == "EXPENDITURE").first()
        neg_raw = ((case.route_meta or {}).get("stage_inputs") or {}).get("negotiated_price")
        try:
            neg_price = int(str(neg_raw).replace(",", "").strip()) if neg_raw else None
        except Exception:
            neg_price = None
        pay_amt = neg_price or l1_price or case.est_value
        if not existing_exp:
            db.add(LedgerEntry(budget_head_id=bh.id, entry_type="EXPENDITURE", amount=pay_amt, case_id=case.case_id, note=f"Final payment released for {case.item} ({l1_vendor or 'Contracted Vendor'})"))

    # Contract record creation on CONTRACTED
    if new_state == "CONTRACTED" and not db.query(Contract).filter(Contract.case_id == case.case_id).first():
        now = datetime.now(timezone.utc)
        st_in = (case.route_meta or {}).get("stage_inputs") or {}
        custom_vendor = st_in.get("selected_vendor") or st_in.get("supplier_name") or st_in.get("pac_oem_name")
        so_num = st_in.get("so_number") or f"SO-{case.case_id}/{case.branch_id}"
        db.add(Contract(
            case_id=case.case_id,
            vendor_name=l1_vendor or custom_vendor or "L1 Compliant Vendor",
            supply_order_no=so_num,
            pbg_expiry=now + timedelta(days=90),
            delivery_due=now + timedelta(days=60),
        ))

    via_tag = "Approved via Email Link" if signed_via == "EMAIL_LINK" else "Signed via Portal"
    note_text = f"{via_tag} by {officer_name} ({appointment_id}). Transition {old_state} → {new_state} ({new_stage}). {remark}".strip()

    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first() or db.query(Appointment).first()
    sig = sign_with_software_key(f"{case.case_id}:{transition}:{appointment_id}", appt.private_key_pem)
    db.add(GateSignature(case_id=case.case_id, transition=transition, appointment=appointment_id, signature=sig, signed_via=signed_via))

    case.state = new_state
    case.pipeline_stage = new_stage
    case.holder_appointment = new_holder
    case.stage_entered_at = datetime.now(timezone.utc)
    db.add(StateHistory(case_id=case.case_id, from_state=old_state, to_state=new_state, by_appointment=appointment_id))

    # Generate the stage's official PDF folio
    official_lbl = (DOCUMENT_FORMATS.get(doc_type) or {}).get("title") or doc_type.replace("_", " ").title()
    folio = create_folio_document(
        db,
        case,
        doc_type,
        f"{official_lbl}",
        f"{remark}".strip() if remark and remark != "Concurred & signed via Portal" else "",
    )
    note = append_signed_note(db, case, "APPROVAL", appointment_id, note_text, folio_refs=[folio.folio_no])
    append_log_line(db, "OFFICER", appointment_id, case.branch_id, "ADVANCE_STAGE", f"{case.case_id} ({old_state}->{new_state})", "PASS", "DPM-2025")
    return note


def execute_raise_query(db: Session, case: ProcurementCase, appointment_id: str, officer_name: str, query_text: str):
    old_state = case.state
    note = append_signed_note(db, case, "QUERY", appointment_id, f"QUERY raised by {officer_name} ({appointment_id}): {query_text}")
    rc = (case.route_meta or {}).get("route_code") or case.route
    obs_meta = get_stage_meta("OBSERVATION", rc)
    case.state = "OBSERVATION"
    case.pipeline_stage = obs_meta.get("next_stage", "02 AoN")
    case.holder_appointment = "Dir Proc"
    case.stage_entered_at = datetime.now(timezone.utc)
    db.add(StateHistory(case_id=case.case_id, from_state=old_state, to_state="OBSERVATION", by_appointment=appointment_id))
    append_log_line(db, "OFFICER", appointment_id, case.branch_id, "RAISE_QUERY", case.case_id, "OBSERVATION", "DPM-4.18")
    return note
