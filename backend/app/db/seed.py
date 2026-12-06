import hashlib
from app.db.models import (
    ApprovalRequest,
    AuditLog,
    Branch,
    CaseNote,
    ChatMessage,
    Folio,
    InterBranchTransfer,
    ProcurementCase,
    User,
    VendorBid,
)
from app.db.session import Base, SessionLocal, engine


def hash_password(password: str) -> str:
    salt = "adn-c2-salt"
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return dk.hex()


def _ensure_secondary_case_details(db):
    """Populate folios, notes, bids, steps & signature chains for PR-0398, PR-0420, and PR-0340."""
    details = {
        "PR-0398": {
            "steps": [
                {"label": "SoC", "state": "done"},
                {"label": "QRs", "state": "done"},
                {"label": "IFA (12d)", "state": "current"},
                {"label": "AoN", "state": "pending"},
                {"label": "RFP", "state": "pending"},
                {"label": "TEC", "state": "pending"},
                {"label": "CNC", "state": "pending"},
                {"label": "Award", "state": "pending"},
            ],
            "sig": [
                {"role": "GS (Ops) Sponsor", "signed": True},
                {"role": "Technical rep (Optics)", "signed": True},
                {"role": "IFA Concurrence", "signed": False},
                {"role": "CFA / DGO", "signed": False},
            ],
            "agent_check": "Stalled 12d at IFA Office (norm 7d). Code Head 110/08 LPP variance (+6.4%) flagged for IFA clarification under DPM 2025 Para 3.12.",
            "notes": [
                (8, "GS (OPS)", True, "21 Nov · 09:40", "Statement of Case & GSQR-518 approved for 120 Gen-3 tactical night-vision monoculars."),
                (9, "DIR PROC", True, "22 Nov · 15:10", "Forwarded to IFA Office for financial concurrence. LPP benchmark attached at Folio 14."),
            ],
            "folios": [
                (6, "06 SoC", "Operational necessity for 120 Gen-3 NVGs for forward night patrolling under Revenue Route DPM 2025."),
                (10, "10 GSQR-518", "Technical qualitative requirements: FOM >= 1800, IP67 waterproof, AA/CR123 dual battery support."),
                (14, "14 LPP & Estimate", "Cost estimation ₹ 3.85 Cr based on 2024 Western Command LPP + 6.4% FX adjustment; awaiting IFA concurrence."),
            ],
            "bids": [
                ("Bharat Optronics", True, "pass (pre-RFP)", True, "Compliant"),
                ("Tonbo Imaging", True, "pass (pre-RFP)", True, "Compliant"),
                ("Alpha Electro-Optics", False, "✗ FOM 1650", False, "Non-compliant"),
            ],
        },
        "PR-0420": {
            "steps": [
                {"label": "SoC", "state": "done"},
                {"label": "QRs", "state": "done"},
                {"label": "IFA", "state": "done"},
                {"label": "AoN", "state": "done"},
                {"label": "RFP (ready)", "state": "current"},
                {"label": "TEC", "state": "pending"},
                {"label": "CNC", "state": "pending"},
                {"label": "Award", "state": "pending"},
            ],
            "sig": [
                {"role": "ASC Supply Rep", "signed": True},
                {"role": "IFA Concurrence", "signed": True},
                {"role": "CFA (AoN)", "signed": True},
                {"role": "Dir Proc (RFP)", "signed": False},
            ],
            "agent_check": "Draft RFP aligned with GSQR-442 and DPM 2025 standard ATC clauses. Ready for Dir Proc e-publication on ADN & CPPP.",
            "notes": [
                (10, "ASC REP", True, "29 Nov · 14:20", "AoN accorded for ₹ 2.60 Cr high-altitude composite rations (18-month shelf life)."),
                (11, "PROCUREMENT AGENT", False, "03 Dec · 10:42", "Drafted RFP against GSQR-442 with cold-chain QA clause. Ready for review."),
            ],
            "folios": [
                (9, "09 SoC", "Requirement for 45 MT high-altitude freeze-dried rations for winter stocking in Sector North."),
                (15, "15 IFA & AoN", "IFA concurrence and CFA Acceptance of Necessity granted under Code Head 105/02."),
                (19, "19 Draft RFP", "Open Tender Enquiry draft prepared with 15-day accelerated delivery schedule and DFRL lab QA clause."),
            ],
            "bids": [
                ("Himalayan Foods Ltd", True, "pass (RFI)", True, "Compliant"),
                ("Defence Nutrition Co", True, "pass (RFI)", True, "Compliant"),
            ],
        },
        "PR-0340": {
            "steps": [
                {"label": "SoC", "state": "done"},
                {"label": "QRs", "state": "done"},
                {"label": "IFA", "state": "done"},
                {"label": "AoN", "state": "done"},
                {"label": "RFP", "state": "done"},
                {"label": "TEC", "state": "done"},
                {"label": "CNC", "state": "done"},
                {"label": "Award (PBG 21d)", "state": "current"},
            ],
            "sig": [
                {"role": "Chairman TEC", "signed": True},
                {"role": "Chairman CNC", "signed": True},
                {"role": "CFA / DGO", "signed": True},
                {"role": "Contract Cell", "signed": True},
            ],
            "agent_check": "Supply Order SO-0340 awarded to L1 (Bharat Tactical Comms) at ₹ 2.15 Cr. PBG 60-day extension approved via APR-903 under DPM 2025 Para 7.9.",
            "notes": [
                (21, "CONTRACT CELL", True, "18 Nov · 16:00", "Supply Order SO-0340 issued. 80% consignment delivered and accepted by DGQA."),
                (22, "DGO (BRIG. MENON)", True, "03 Dec · 16:40", "DSC Approved APR-903: 60-day PBG extension cleared for remaining 20% consignment."),
            ],
            "folios": [
                (16, "16 CNC Minutes", "Commercial negotiation concluded at ₹ 2.15 Cr (-4.1% below LPP benchmark)."),
                (24, "24 Supply Order", "Supply Order SO-0340 placed on Bharat Tactical Comms for 85 VHF Manpack Radio Sets."),
                (29, "29 PBG Ledger", "Performance Bank Guarantee (5% = ₹ 10.75 L) verified and extended by 60 days."),
            ],
            "bids": [
                ("Bharat Tactical Comms", True, "pass (L1)", True, "Compliant"),
                ("Vayu Comms Systems", True, "pass (L2)", True, "Compliant"),
                ("Indus RF Tech", True, "✗ IP65", True, "Non-compliant"),
            ],
        },
    }

    updated = False
    for cid, d in details.items():
        c = db.query(ProcurementCase).filter(ProcurementCase.id == cid).first()
        if not c:
            continue
        if not c.steps_json:
            c.steps_json = d["steps"]
            updated = True
        if not c.signature_chain_json:
            c.signature_chain_json = d["sig"]
            updated = True
        if not c.agent_check:
            c.agent_check = d["agent_check"]
            updated = True
        if db.query(Folio).filter(Folio.case_id == cid).count() == 0:
            for num, lbl, summ in d["folios"]:
                db.add(Folio(case_id=cid, folio_num=num, label=lbl, summary=summ))
            updated = True
        if db.query(CaseNote).filter(CaseNote.case_id == cid).count() == 0:
            for num, auth, dsc, tm, txt in d["notes"]:
                db.add(CaseNote(case_id=cid, note_num=num, author=auth, dsc_signed=dsc, immutable=dsc, time_label=tm, text=txt))
            updated = True
        if db.query(VendorBid).filter(VendorBid.case_id == cid).count() == 0:
            for vname, oem, specs, emd, res in d["bids"]:
                db.add(VendorBid(case_id=cid, vendor_name=vname, oem_verified=oem, specs_status=specs, emd_verified=emd, result=res))
            updated = True
    if updated:
        db.commit()
    return updated


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Branch).first():
            backfilled = _ensure_secondary_case_details(db)
            return {"seeded": False, "backfilled": backfilled, "message": "Database already seeded"}

        branches = [
            Branch(id="NC-01", name="Northern Command", code="Branch 01", dgo_name="Brig. V. K. Menon", active_cases=48, stalled_cases=6, budget_util_pct=62, sla_pct="96.4%", compliance_status="COMPLIANT"),
            Branch(id="WC-02", name="Western Command", code="Branch 02", dgo_name="Brig. S. P. Gill", active_cases=34, stalled_cases=2, budget_util_pct=71, sla_pct="98.1%", compliance_status="COMPLIANT"),
            Branch(id="EC-03", name="Eastern Command", code="Branch 03", dgo_name="Brig. M. K. Tiwari", active_cases=29, stalled_cases=3, budget_util_pct=58, sla_pct="95.0%", compliance_status="REVIEW"),
            Branch(id="SC-04", name="Southern Command", code="Branch 04", dgo_name="Brig. R. Nair", active_cases=22, stalled_cases=1, budget_util_pct=49, sla_pct="99.2%", compliance_status="COMPLIANT"),
            Branch(id="HQ-GC", name="HQ Global Command · New Delhi", code="Global HQ", dgo_name="Lt. Gen. A. K. Deshmukh", active_cases=133, stalled_cases=12, budget_util_pct=60, sla_pct="97.2%", compliance_status="COMPLIANT"),
        ]
        db.add_all(branches)

        users = [
            User(
                id="IC-64219M",
                username="rathore",
                password_hash=hash_password("demo123"),
                role="USER",
                label="Branch User",
                name="Col. R. S. Rathore",
                appointment="Dir Proc · GS (Proc)",
                branch_id="NC-01",
                clearance="RESTRICTED",
                accent="bg-sky-400",
                description="Main Agent Chat + all 5 LOE Workspaces (Procurement Active)",
            ),
            User(
                id="IC-51804K",
                username="menon",
                password_hash=hash_password("demo123"),
                role="DGO",
                label="Branch DGO Official",
                name="Brig. V. K. Menon",
                appointment="DGO · Authorised Official",
                branch_id="NC-01",
                clearance="RESTRICTED · DGO",
                accent="bg-emerald-400",
                description="Full Branch Access + DGO Approvals Queue & Agent Audit Logs",
            ),
            User(
                id="IC-40112A",
                username="deshmukh",
                password_hash=hash_password("demo123"),
                role="HQ",
                label="Global Command HQ",
                name="Lt. Gen. A. K. Deshmukh",
                appointment="DG HQ · Global Oversight",
                branch_id="HQ-GC",
                clearance="TOP · GLOBAL C2",
                accent="bg-amber-400",
                description="Multi-Branch Telemetry, All DGOs Oversight & Cross-Branch Ledger",
            ),
        ]
        db.add_all(users)

        pr0412 = ProcurementCase(
            id="PR-0412",
            branch_id="NC-01",
            title="Winter jackets, 1,000",
            route="REVENUE ROUTE · DPM 2025",
            stage_id="04",
            stage_label="TEC · awaiting CFA",
            day_current=4,
            day_norm=10,
            est_cost="₹ 1.42 Cr",
            holder="CFA / DGO",
            stalled=False,
            steps_json=[
                {"label": "SoC", "state": "done"},
                {"label": "QRs", "state": "done"},
                {"label": "IFA", "state": "done"},
                {"label": "AoN", "state": "done"},
                {"label": "RFP", "state": "done"},
                {"label": "TEC (awaiting CFA)", "state": "current"},
                {"label": "CNC", "state": "pending"},
                {"label": "Award", "state": "pending"},
            ],
            signature_chain_json=[
                {"role": "Chairman TEC", "signed": True},
                {"role": "Technical rep (DGQA)", "signed": True},
                {"role": "User rep", "signed": True},
                {"role": "CFA / DGO", "signed": False},
            ],
            agent_check="All 5 bids verified against RFP QRs & DPM 2025 Para 4.18. 2 non-conforming items flagged (Vendor C weight +320g; Vendor D missing OEM cert). LPP variance within norm.",
        )
        other_cases = [
            ProcurementCase(id="PR-0398", branch_id="NC-01", title="Tactical night-vision optics", route="REVENUE ROUTE · DPM 2025", stage_id="02", stage_label="Stalled on IFA (12d)", day_current=12, day_norm=7, est_cost="₹ 3.85 Cr", holder="IFA Office", stalled=True),
            ProcurementCase(id="PR-0420", branch_id="NC-01", title="High-altitude rations", route="REVENUE ROUTE · DPM 2025", stage_id="03", stage_label="RFP · ready for edit", day_current=2, day_norm=7, est_cost="₹ 2.60 Cr", holder="Dir Proc", stalled=False),
            ProcurementCase(id="PR-0340", branch_id="NC-01", title="Field radio sets", route="REVENUE ROUTE · DPM 2025", stage_id="06", stage_label="Awarded · PBG 21d", day_current=6, day_norm=14, est_cost="₹ 2.15 Cr", holder="Contract Cell", stalled=False),
        ]
        db.add(pr0412)
        db.add_all(other_cases)

        db.add_all([
            CaseNote(case_id="PR-0412", note_num=13, author="DIR PROC", dsc_signed=True, immutable=True, time_label="02 Dec · 11:15", text="Bid opening done. Technical bids from 5 vendors logged. Record at Folio 28."),
            CaseNote(case_id="PR-0412", note_num=14, author="CHAIRMAN TEC", dsc_signed=True, immutable=True, time_label="04 Dec · 10:18", text="3 of 5 bids compliant. Matrix at Folio 31. Forwarded for CFA / DGO approval."),
        ])

        db.add_all([
            Folio(case_id="PR-0412", folio_num=12, label="12 SoC", summary="Operational justification for 1,000 extreme-cold-weather jackets (-25°C rating) for high-altitude sector deployment under Revenue Route DPM 2025."),
            Folio(case_id="PR-0412", folio_num=18, label="18 IFA", summary="IFA financial concurrence granted under Code Head 110/04. LPP benchmark verified within +3.2% variance."),
            Folio(case_id="PR-0412", folio_num=22, label="22 RFP", summary="Open Tender Enquiry published on ADN & CPPP with 21-day bid window and DGQA thermal compliance clause."),
            Folio(case_id="PR-0412", folio_num=28, label="28 Bid Opening", summary="5 sealed technical bids opened by Board of Officers. Earnest Money Deposit (EMD) verified for all 5 bidders."),
            Folio(case_id="PR-0412", folio_num=31, label="31 TEC Report", summary="Technical Evaluation Committee report signed by Chairman TEC, DGQA, and User Rep. 3 of 5 bidders compliant; forwarded for CFA/DGO approval."),
        ])

        db.add_all([
            VendorBid(case_id="PR-0412", vendor_name="Vendor A", oem_verified=True, specs_status="pass", emd_verified=True, result="Compliant"),
            VendorBid(case_id="PR-0412", vendor_name="Vendor B", oem_verified=True, specs_status="pass", emd_verified=True, result="Compliant"),
            VendorBid(case_id="PR-0412", vendor_name="Vendor C", oem_verified=True, specs_status="✗ weight", emd_verified=True, result="Non-compliant"),
            VendorBid(case_id="PR-0412", vendor_name="Vendor D", oem_verified=False, specs_status="pass", emd_verified=True, result="Non-compliant"),
            VendorBid(case_id="PR-0412", vendor_name="Vendor E", oem_verified=True, specs_status="pass", emd_verified=True, result="Compliant"),
        ])

        db.add_all([
            ApprovalRequest(
                id="APR-901",
                request_type="PROCUREMENT GATE",
                case_id="PR-0412",
                branch_id="NC-01",
                branch_display="Northern Command – Branch 01",
                title="CFA / DGO Sign-off: TEC Report — Winter jackets, 1,000",
                requested_by="Col. R. S. Rathore (Dir Proc)",
                time_label="Today · 10:18",
                status="PENDING",
                summary="Approving the TEC report unlocks commercial price bid opening (CNC) for 3 compliant vendors (Vendor A, B, E).",
                policy_rule="DPM 2025 · Para 4.18 (TEC Evaluation & CFA Concurrence)",
                agent_verification="Verified by Procurement Subagent: 3/5 bids compliant, 2 non-compliant documented at Folio 31. DSC chain complete up to User Rep.",
                checklist_json=[
                    {"label": "DSC Signature Chain (Chairman TEC, DGQA, User Rep)", "ok": True},
                    {"label": "LPP Variance within +/- 5% norm (+3.2%)", "ok": True},
                    {"label": "Zero Blacklisted Vendors in Compliant Pool", "ok": True},
                    {"label": "Budget Code Head 110/04 Availability Confirmed", "ok": True},
                ],
            ),
            ApprovalRequest(
                id="APR-902",
                request_type="INTER-BRANCH DATA",
                case_id="PR-0412",
                branch_id="NC-01",
                branch_display="NC-01 → WC-02",
                title="Inter-Branch Data Request: Western Command Vendor Pricing & QA",
                requested_by="Main Agent (via Dir Proc)",
                time_label="Today · 11:05",
                status="PENDING",
                summary="Requesting historical winter gear pricing & QA rejection logs for Vendor A & B from Western Command (Branch 02) prior to CNC.",
                policy_rule="ADN Inter-Branch Rule IB-04 · Dual-DGO Clearance",
                agent_verification="Scope strictly redacted to Vendor A & B pricing/QA metrics. Zero operational deployment data included.",
                checklist_json=[
                    {"label": "ADN Isolated Tunnel Authenticated", "ok": True},
                    {"label": "Need-to-Know Redaction Applied by Main Agent", "ok": True},
                    {"label": "Originating DGO Approval (Northern Command)", "ok": False},
                    {"label": "Receiving DGO Concurrence (Western Command)", "ok": True},
                ],
            ),
            ApprovalRequest(
                id="APR-903",
                request_type="PROCUREMENT GATE",
                case_id="PR-0340",
                branch_id="NC-01",
                branch_display="Northern Command – Branch 01",
                title="PBG Extension Counter-Signature — Field radio sets",
                requested_by="Contract Cell · NC-01",
                time_label="Yesterday · 16:40",
                status="APPROVED",
                summary="60-day extension of Performance Bank Guarantee for final 20% consignment QA.",
                policy_rule="DPM 2025 · Para 7.9 (PBG Validity)",
                agent_verification="Verified against Supply Order SO-0340. Bank guarantee format compliant.",
                checklist_json=[
                    {"label": "Original PBG Expiry Verified (21 days remaining)", "ok": True},
                    {"label": "Vendor Consent Attached", "ok": True},
                ],
                decided_by="Brig. V. K. Menon (DGO)",
            ),
        ])

        db.add_all([
            InterBranchTransfer(id="IBT-401", from_branch="NC-01", to_branch="WC-02", case_id="PR-0412", subject="Vendor A & B Winter Gear Pricing (PR-0412)", policy_rule="IB-04 · Dual-DGO", status="AWAITING DGO", time_label="11:05"),
            InterBranchTransfer(id="IBT-398", from_branch="WC-02", to_branch="NC-01", case_id="PR-0412", subject="LPP Benchmark Sheet — Tactical Boots", policy_rule="IB-02 · Standard LPP", status="COMPLETED", time_label="09:12"),
            InterBranchTransfer(id="IBT-395", from_branch="EC-03", to_branch="HQ-GC", case_id=None, subject="Q3 Revenue Utilisation Rollup", policy_rule="IB-01 · HQ Telemetry", status="COMPLETED", time_label="08:30"),
        ])

        db.add_all([
            AuditLog(id="LOG-108", time_label="10:42", category="AGENT", branch_id="NC-01", actor="Procurement Subagent", message="Drafted RFP for PR-0420 (High-altitude rations) against GSQR-442."),
            AuditLog(id="LOG-107", time_label="10:31", category="AGENT", branch_id="NC-01", actor="Procurement Subagent", message="PR-0398 stalled on IFA for 12 days; owner & DGO alerted."),
            AuditLog(id="LOG-106", time_label="10:18", category="USER", branch_id="NC-01", actor="Chairman TEC", message="Signed Note 14 (DSC) on PR-0412. TEC report routed to CFA / DGO."),
            AuditLog(id="LOG-105", time_label="09:52", category="AGENT", branch_id="NC-01", actor="Main Agent → Procurement", message="Policy query answered: Single-tender eligibility under DPM 2025."),
            AuditLog(id="LOG-104", time_label="09:40", category="INTER-BRANCH", branch_id="WC-02", actor="DGO Western Command", message="Pre-approved Vendor A/B pricing ledger share to NC-01 (Rule IB-04)."),
            AuditLog(id="LOG-103", time_label="09:15", category="APPROVAL", branch_id="EC-03", actor="DGO Eastern Command", message="Approved AoN Gate for EC-0194 (High-altitude tentage) via DSC."),
        ])

        db.add(
            ChatMessage(
                id="m-0",
                session_id="default",
                branch_id="NC-01",
                sender="agent",
                routed_to="MAIN AGENT · ORCHESTRATOR",
                time_label="10:00",
                content="ADN Main Agent online in isolated branch mode (NC-01). Procurement Subagent is active for DPM 2025 workflows; Satellite, Intelligence, Equipment & Decision Support subagents are in Standby. How can I assist you?",
                meta_json={"status": "ONLINE"},
            )
        )

        db.commit()
        _ensure_secondary_case_details(db)
        return {"seeded": True, "message": "Seeded Indian Army C2 demo data"}
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_database())
