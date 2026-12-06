from datetime import datetime, timedelta, timezone
import hashlib

from app.db.crypto import (
    compute_log_hash,
    compute_note_hash,
    encrypt_price,
    generate_case_price_key,
    generate_ed25519_keypair,
    sign_with_software_key,
)
from app.db.migrations import run_migrations
from app.db.models import (
    AgentDraft,
    Appointment,
    AppointmentAssignment,
    Bid,
    BidCheck,
    Branch,
    BudgetHead,
    ChatMessage,
    Contract,
    DgoRule,
    Folio,
    GateDef,
    GateSignature,
    InterbranchRequest,
    LedgerEntry,
    LogLine,
    Note,
    Officer,
    PipelineStageMap,
    ProcurementCase,
    StageNorm,
    StateHistory,
    TransferManifest,
)
from app.db.session import SessionLocal
from app.services.doc_generator import generate_folio_pdf
from seed_rules import seed_rules


def hash_password(password: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), b"adn-c2-salt", 100_000).hex()


def seed_all():
    run_migrations()
    db = SessionLocal()
    try:
        if db.query(Branch).first():
            seed_rules()
            return {"seeded": False, "message": "PostgreSQL already seeded"}

        now = datetime.now(timezone.utc)

        # 1. Branches
        branches = [
            Branch(id="NC-01", name="Northern Command", code="Branch 01", dgo_name="Brig. V. K. Menon", sla_pct="96.4%", compliance_status="COMPLIANT"),
            Branch(id="WC-02", name="Western Command", code="Branch 02", dgo_name="Brig. S. P. Gill", sla_pct="98.1%", compliance_status="COMPLIANT"),
            Branch(id="EC-03", name="Eastern Command", code="Branch 03", dgo_name="Brig. M. K. Tiwari", sla_pct="95.0%", compliance_status="REVIEW"),
            Branch(id="SC-04", name="Southern Command", code="Branch 04", dgo_name="Brig. R. Nair", sla_pct="99.2%", compliance_status="COMPLIANT"),
            Branch(id="HQ-GC", name="HQ Global Command · New Delhi", code="Global HQ", dgo_name="Lt. Gen. A. K. Deshmukh", sla_pct="97.2%", compliance_status="COMPLIANT"),
        ]
        db.add_all(branches)

        # 2. Appointments & Software Keypairs
        appts_spec = [
            ("Dir Proc", "USER", "RESTRICTED"),
            ("Chairman TEC", "USER", "RESTRICTED"),
            ("IFA", "USER", "RESTRICTED"),
            ("CFA", "DGO", "RESTRICTED · DGO"),
            ("Branch DGO", "DGO", "RESTRICTED · DGO"),
            ("Global Command HQ", "HQ", "TOP · GLOBAL C2"),
        ]
        appt_keys = {}
        for aid, tier, clr in appts_spec:
            priv, pub = generate_ed25519_keypair()
            appt_keys[aid] = priv
            db.add(Appointment(id=aid, tier=tier, clearance=clr, public_key_pem=pub, private_key_pem=priv))

        # 3. Officers & Assignments
        pw = hash_password("demo123")
        officers = [
            Officer(id="IC-64219M", username="rathore", password_hash=pw, name="Col. R. S. Rathore", email="dir.proc.nc01@adn.army.mil.in", clearance="RESTRICTED"),
            Officer(id="IC-51804K", username="menon", password_hash=pw, name="Brig. V. K. Menon", email="dgo.nc01@adn.army.mil.in", clearance="RESTRICTED · DGO"),
            Officer(id="IC-40112A", username="deshmukh", password_hash=pw, name="Lt. Gen. A. K. Deshmukh", email="dg.hq@adn.army.mil.in", clearance="TOP · GLOBAL C2"),
            Officer(id="IC-59011P", username="sharma", password_hash=pw, name="Brig. A. K. Sharma", email="cfa.nc01@adn.army.mil.in", clearance="RESTRICTED · DGO"),
        ]
        db.add_all(officers)
        db.flush()

        db.add_all([
            AppointmentAssignment(officer_id="IC-64219M", appointment_id="Dir Proc", branch_id="NC-01", active=True),
            AppointmentAssignment(officer_id="IC-51804K", appointment_id="Branch DGO", branch_id="NC-01", active=True),
            AppointmentAssignment(officer_id="IC-40112A", appointment_id="Global Command HQ", branch_id="HQ-GC", active=True),
            AppointmentAssignment(officer_id="IC-59011P", appointment_id="CFA", branch_id="NC-01", active=True),
        ])

        # 4. Pipeline Stage Map & Norms (8 stages)
        stage_norms = [
            ("01", "01 SoC", 7),
            ("02", "02 AoN", 7),
            ("03", "03 RFP", 10),
            ("04", "04 TEC", 10),
            ("05", "05 CNC", 10),
            ("06", "06 Contract", 14),
            ("07", "07 I-Note", 7),
            ("08", "08 Payment", 7),
        ]
        for code, lbl, nd in stage_norms:
            db.add(StageNorm(stage_code=code, stage_label=lbl, norm_days=nd))

        state_map = [
            ("DRAFT_SOC", "01", "01 SoC", 1),
            ("SOC_APPROVED", "01", "01 SoC", 2),
            ("SPECS_VETTED", "02", "02 AoN", 3),
            ("FIN_VETTING", "02", "02 AoN", 4),
            ("OBSERVATION", "02", "02 AoN", 5),
            ("SANCTIONED", "02", "02 AoN", 6),
            ("RFP_ISSUED", "03", "03 RFP", 7),
            ("BIDS_RECEIVED", "03", "03 RFP", 8),
            ("TECH_EVAL", "04", "04 TEC", 9),
            ("TEC_APPROVED", "04", "04 TEC", 10),
            ("PRICE_OPEN", "05", "05 CNC", 11),
            ("CNC", "05", "05 CNC", 12),
            ("AWARD_SANCTIONED", "05", "05 CNC", 13),
            ("CONTRACTED", "06", "06 Contract", 14),
            ("INSPECTED", "07", "07 I-Note", 15),
            ("RECEIVED", "08", "08 Payment", 16),
            ("BILLED", "08", "08 Payment", 17),
            ("PAID", "08", "08 Payment", 18),
        ]
        for st, sc, sl, so in state_map:
            db.add(PipelineStageMap(state=st, stage_code=sc, stage_label=sl, sort_order=so))
        db.flush()

        # 5. Gate Definitions
        db.add_all([
            GateDef(
                transition="TECH_EVAL->TEC_APPROVED",
                required_roles=["Chairman TEC", "Technical rep (DGQA)", "User rep", "CFA"],
                required_folio_types=["SOC", "IFA_CONCURRENCE", "RFP", "TEC_REPORT"],
            ),
            GateDef(
                transition="DRAFT_SOC->SOC_APPROVED",
                required_roles=["Dir Proc", "CFA"],
                required_folio_types=["SOC"],
            ),
        ])

        # 6. 48 Live Cases across 8 stages: 9, 7, 8, 10, 5, 4, 3, 2 (6 stalled)
        focus_key = generate_case_price_key()
        pr0412 = ProcurementCase(
            case_id="PR-0412",
            item="Winter jackets, 1,000",
            qty=1000,
            route="REVENUE ROUTE · DPM 2025",
            est_value=14200000,
            state="TECH_EVAL",
            pipeline_stage="04 TEC",
            stage_entered_at=now - timedelta(days=4),
            holder_appointment="CFA",
            classification="RESTRICTED",
            branch_id="NC-01",
            price_key_released=False,
            encrypted_price_key=focus_key,
        )
        db.add(pr0412)

        named_cases = [
            ("PR-0398", "Tactical night-vision optics", 120, 38500000, "FIN_VETTING", "02 AoN", 12, "IFA", "NC-01"),
            ("PR-0420", "High-altitude rations", 45, 26000000, "RFP_ISSUED", "03 RFP", 2, "Dir Proc", "NC-01"),
            ("PR-0340", "Field radio sets", 85, 21500000, "CONTRACTED", "06 Contract", 6, "Dir Proc", "NC-01"),
        ]
        for cid, itm, q, val, st, ps, days, hld, br in named_cases:
            db.add(ProcurementCase(
                case_id=cid, item=itm, qty=q, est_value=val, state=st, pipeline_stage=ps,
                stage_entered_at=now - timedelta(days=days), holder_appointment=hld,
                branch_id=br, price_key_released=(ps in ("05 CNC", "06 Contract", "07 I-Note", "08 Payment")),
                encrypted_price_key=generate_case_price_key(),
            ))

        # Remaining 44 cases to reach exact distribution: 9, 7, 8, 10, 5, 4, 3, 2 (and 5 more stalled = 6 total stalled)
        stage_specs = [
            ("01 SoC", "DRAFT_SOC", 9, 1, "Dir Proc"),
            ("02 AoN", "SPECS_VETTED", 6, 1, "IFA"),       # + PR-0398 = 7
            ("03 RFP", "BIDS_RECEIVED", 7, 1, "Dir Proc"),   # + PR-0420 = 8
            ("04 TEC", "TECH_EVAL", 9, 1, "Chairman TEC"),   # + PR-0412 = 10
            ("05 CNC", "CNC", 5, 1, "CFA"),
            ("06 Contract", "CONTRACTED", 3, 0, "Dir Proc"), # + PR-0340 = 4
            ("07 I-Note", "INSPECTED", 3, 0, "Dir Proc"),
            ("08 Payment", "BILLED", 2, 0, "IFA"),
        ]
        sample_items = [
            "Extreme-cold sleeping bags", "Ballistic helmets Mk-IV", "Solar micro-grid kits",
            "Portable SATCOM terminals", "Thermal weapon sights", "Mountain boot pairs",
            "Diesel generator sets 15kVA", "Field surgical kits", "Kevlar body armour",
            "Encrypted VHF handsets",
        ]
        seq_id = 500
        for ps, st, count, stalled_cnt, hld in stage_specs:
            for i in range(count):
                seq_id += 1
                is_stalled = i < stalled_cnt
                days_ago = 12 if is_stalled else 3
                br = ["NC-01", "WC-02", "EC-03", "SC-04"][seq_id % 4]
                db.add(ProcurementCase(
                    case_id=f"PR-{seq_id:04d}",
                    item=sample_items[seq_id % len(sample_items)],
                    qty=50 + (seq_id % 5) * 25,
                    est_value=4500000 + (seq_id % 7) * 1500000,
                    state=st,
                    pipeline_stage=ps,
                    stage_entered_at=now - timedelta(days=days_ago),
                    holder_appointment=hld,
                    branch_id=br,
                    price_key_released=(ps in ("05 CNC", "06 Contract", "07 I-Note", "08 Payment")),
                    encrypted_price_key=generate_case_price_key(),
                ))
        db.flush()

        # 7. PR-0412 Encrypted Bids & BidChecks
        bids_data = [
            ("BID-412-A", "Vendor A", 13650000, "PASS", "OEM enclosed; thermal spec -25C verified", "Folio 31"),
            ("BID-412-B", "Vendor B", 13980000, "PASS", "OEM enclosed; DGQA sample passed", "Folio 31"),
            ("BID-412-C", "Vendor C", 13410000, "FAIL", "Jacket weight +320g above QR max", "Folio 31"),
            ("BID-412-D", "Vendor D", 15100000, "FAIL", "OEM authorisation certificate missing", "Folio 28"),
            ("BID-412-E", "Vendor E", 14120000, "PASS", "All QRs & EMD verified", "Folio 31"),
        ]
        bid_objs_for_pdf = []
        for bid_id, vname, price, res, reason, fref in bids_data:
            enc = encrypt_price(price, focus_key)
            db.add(Bid(bid_id=bid_id, case_id="PR-0412", vendor_name=vname, encrypted_price=enc, lpp_flag="WITHIN_NORM"))
            db.add(BidCheck(bid_id=bid_id, parameter="QR & OEM Compliance", result=res, reason=reason, folio_ref=fref))
            bid_objs_for_pdf.append({"vendor_name": vname, "encrypted_price": enc, "lpp_flag": "WITHIN_NORM", "result": "Compliant" if res == "PASS" else "Non-compliant"})

        # 8. Hash-Chained Notes on PR-0412 (Notes 13 & 14)
        n13_dt = (now - timedelta(days=2)).replace(microsecond=0)
        n13_txt = "Bid opening done. Technical bids from 5 vendors logged. Record at Folio 28."
        n13_sig = sign_with_software_key(n13_txt, appt_keys["Dir Proc"])
        n13_hash = compute_note_hash("GENESIS", 13, "Dir Proc", n13_txt, n13_dt)

        n14_dt = (now - timedelta(hours=4)).replace(microsecond=0)
        n14_txt = "3 of 5 bids compliant (Vendors A, B, E). Matrix at Folio 31. Forwarded for CFA approval."
        n14_sig = sign_with_software_key(n14_txt, appt_keys["Chairman TEC"])
        n14_hash = compute_note_hash(n13_hash, 14, "Chairman TEC", n14_txt, n14_dt)

        db.add_all([
            Note(note_no=13, case_id="PR-0412", type="MINUTE", author_appointment="Dir Proc", signature=n13_sig, signer_mode="demo_software_signer", text=n13_txt, folio_refs=[28], signed_at=n13_dt, prev_hash="GENESIS", hash=n13_hash),
            Note(note_no=14, case_id="PR-0412", type="MINUTE", author_appointment="Chairman TEC", signature=n14_sig, signer_mode="demo_software_signer", text=n14_txt, folio_refs=[31], signed_at=n14_dt, prev_hash=n13_hash, hash=n14_hash),
        ])

        # 9. Gate Signatures (3/4 signed, CFA pending)
        for role in ["Chairman TEC", "Technical rep (DGQA)", "User rep"]:
            db.add(GateSignature(
                case_id="PR-0412",
                transition="TECH_EVAL->TEC_APPROVED",
                appointment=role,
                signature=sign_with_software_key(f"PR-0412:{role}", appt_keys["Chairman TEC"]),
                signed_via="PORTAL",
            ))

        db.add(StateHistory(case_id="PR-0412", from_state="BIDS_RECEIVED", to_state="TECH_EVAL", by_appointment="Dir Proc"))

        # 10. Generate Real PDF Folios for PR-0412 (Folios 12, 18, 22, 28, 31)
        folio_specs = [
            (12, "SOC", "12 Statement of Case", "Operational justification for 1,000 extreme-cold-weather jackets (-25C rating) under Revenue Route DPM 2025."),
            (18, "IFA_CONCURRENCE", "18 IFA Concurrence", "IFA financial concurrence granted under Code Head 110/04. LPP benchmark verified within +3.2% variance."),
            (22, "RFP", "22 Published RFP", "Open Tender Enquiry published on ADN & CPPP with 21-day bid window and DGQA thermal compliance clause."),
            (28, "CST", "28 Bid Opening & Sealed CST", "5 sealed technical bids opened by Board of Officers. Prices remain cryptographically sealed until CFA TEC approval."),
            (31, "TEC_REPORT", "31 TEC Evaluation Report", "3 of 5 bidders compliant (Vendor A, B, E). Vendor C failed weight QR (+320g); Vendor D missing OEM cert."),
        ]
        for fno, dtype, title, summ in folio_specs:
            fpath, sha = generate_folio_pdf(
                case_id="PR-0412",
                folio_no=fno,
                doc_type=dtype,
                title=title,
                item="Winter jackets, 1,000",
                qty=1000,
                route="REVENUE ROUTE · DPM 2025",
                est_value=14200000,
                classification="RESTRICTED",
                holder="CFA",
                notes=[{"note_no": 13, "author_appointment": "Dir Proc", "text": n13_txt}, {"note_no": 14, "author_appointment": "Chairman TEC", "text": n14_txt}],
                bids=bid_objs_for_pdf if fno in (28, 31) else None,
                price_key_released=False,
                encrypted_price_key=focus_key,
                extra_summary=summ,
            )
            db.add(Folio(folio_no=fno, case_id="PR-0412", doc_type=dtype, title=title, file_path=fpath, sha256=sha))

        # 11. Budget Head & Ledger Entries -> 62% Spent, 16% Committed, 22% Free (out of ₹10,00,00,000)
        bh = BudgetHead(id="BH-110-04", code_head="110/04", title="Defence Budget (NC-01)", branch_id="NC-01", allotment=100000000)
        db.add(bh)
        db.flush()
        db.add_all([
            LedgerEntry(budget_head_id="BH-110-04", entry_type="EXPENDITURE", amount=40500000, case_id="PR-0311", note="Q1–Q2 settled winter & high-altitude clothing bills"),
            LedgerEntry(budget_head_id="BH-110-04", entry_type="EXPENDITURE", amount=21500000, case_id="PR-0340", note="Field radio sets milestone payment released"),
            LedgerEntry(budget_head_id="BH-110-04", entry_type="COMMITMENT", amount=14200000, case_id="PR-0412", note="CFA hold for Winter jackets, 1,000 (TEC stage)"),
            LedgerEntry(budget_head_id="BH-110-04", entry_type="COMMITMENT", amount=1800000, case_id="PR-0420", note="Initial AoN earmark for high-altitude rations"),
        ])

        # 12. Contract (PR-0340 PBG 21d) & Agent Draft (PR-0420 RFP)
        db.add(Contract(
            case_id="PR-0340",
            vendor_name="Bharat Tactical Comms",
            supply_order_no="SO-0340/NC-01",
            pbg_expiry=now + timedelta(days=21),
            delivery_due=now + timedelta(days=45),
        ))
        db.add(AgentDraft(
            id="DRF-420",
            case_id="PR-0420",
            doc_type="RFP",
            title="Draft RFP — High-altitude rations (GSQR-442)",
            draft_text="Open Tender Enquiry for 45 MT High-Altitude Composite Rations compliant with DFRL shelf-life standard (18 months) and cold-chain QA.",
            status="READY",
        ))

        # 13. Hash-Chained Log Lines
        seed_logs = [
            ("10:18", "OFFICER", "Chairman TEC", "NC-01", "SIGN_NOTE", "PR-0412 · Note 14", "PASS", "DPM-4.18"),
            ("10:31", "AGENT", "Procurement Subagent", "NC-01", "STALL_ALERT", "PR-0398 (IFA 12d)", "FLAGGED", "STAGE-NORM"),
            ("10:42", "AGENT", "Procurement Subagent", "NC-01", "DRAFT_RFP", "PR-0420 (GSQR-442)", "READY", "DPM-3.12"),
            ("11:05", "OFFICER", "Dir Proc", "NC-01", "IB_REQUEST", "IBT-401 (NC-01->WC-02)", "PENDING", "IB-04"),
        ]
        prev_l = "GENESIS"
        for idx, (tm, atype, appt, br, act, obj, res, rid) in enumerate(seed_logs, 1):
            lh = compute_log_hash(prev_l, idx, tm, appt, act, obj, res)
            db.add(LogLine(time=tm, actor_type=atype, appointment=appt, branch_id=br, action=act, object=obj, result=res, rule_id=rid, prev_hash=prev_l, hash=lh))
            prev_l = lh

        # 14. DGO Rules, Interbranch Requests & Zone 1 Transfer Manifests
        db.add_all([
            DgoRule(id="DGO-R1", branch_id="NC-01", plain_text="Allow Ordnance agent spares availability checks from Western Command (WC-02)", effect="ALLOW", keyword_scope="spares", enabled=True),
            DgoRule(id="DGO-R2", branch_id="NC-01", plain_text="Require Dual-DGO clearance for vendor pricing & QA history transfers", effect="ALLOW", keyword_scope="pricing", enabled=True),
            DgoRule(id="DGO-R3", branch_id="NC-01", plain_text="Block raw operational unit deployment locations in cross-branch responses", effect="DENY", keyword_scope="deployment", enabled=True),
        ])
        db.add(InterbranchRequest(
            id="IBR-401", from_branch="WC-02", to_branch="NC-01", case_id="PR-0412",
            requested_by="Ordnance Agent (WC-02)", subject="Ord agent requests spares & winter-gear QA check",
            rule_id="IB-04", status="PENDING",
        ))
        db.add_all([
            TransferManifest(id="Z1-GEM-01", portal="GeM", case_id="PR-0420", direction="OUTBOUND", step_index=3, status="PLANNED_BRIDGE", manifest_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", sanitised_fields=["internal_notes", "unit_location"]),
            TransferManifest(id="Z1-PCDA-02", portal="PCDA", case_id="PR-0340", direction="OUTBOUND", step_index=6, status="PLANNED_BRIDGE", manifest_sha256="8f434346648f6b96df89dda901c5176b10a6d83961dd3c1ac88b59b2dc327aa4", sanitised_fields=["internal_notes"]),
        ])

        # 15. Initial Chat Message
        db.add(ChatMessage(
            id="m-0", session_id="default", branch_id="NC-01", sender="agent",
            routed_to="MAIN AGENT · ORCHESTRATOR", time_label="10:00",
            content="ADN Main Agent online in 100% offline PostgreSQL mode (NC-01). 48 live cases, hash-chained notes/logs, encrypted bids, and DPM 2025 RAG are active.",
            meta_json={"status": "ONLINE"},
        ))

        db.commit()
        seed_rules()
        return {"seeded": True, "cases": db.query(ProcurementCase).count(), "folios": db.query(Folio).count()}
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_all())
