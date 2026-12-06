"""Generate every procurement PDF document type & DPM 2025 route/add-on example into d:\\mas\\sample_generated_pdfs."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.crypto import encrypt_price, generate_case_price_key
from app.db.session import SessionLocal
from app.services.doc_generator import generate_folio_pdf
from app.services.rag_engine import lookup_manual_form_guidance, resolve_stage_manual_forms
from app.services.route_registry import build_route_spec
from seed_rules import DOCUMENT_FORMATS

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sample_generated_pdfs")
BUDGET_SAMPLE = {
    "code_head": "110/04 (Army Stores)",
    "allotment": 250000000,
    "committed": 42000000,
    "spent": 38000000,
    "free": 170000000,
}


def _make_bids(enc_key: str, price_base: int) -> list[dict]:
    return [
        {
            "vendor_name": "Bharat Electronics Ltd (BEL)",
            "encrypted_price": encrypt_price(price_base, enc_key),
            "lpp_flag": "WITHIN_NORM",
            "result": "Compliant",
        },
        {
            "vendor_name": "Tata Advanced Systems Ltd",
            "encrypted_price": encrypt_price(int(price_base * 1.07), enc_key),
            "lpp_flag": "WITHIN_NORM",
            "result": "Compliant",
        },
        {
            "vendor_name": "Alpha Defence Electronics",
            "encrypted_price": encrypt_price(int(price_base * 0.94), enc_key),
            "lpp_flag": "ABOVE_ESTIMATE",
            "result": "Non-compliant",
        },
    ]


def _make_notes(case_id: str, route_code: str, route_label: str) -> list[dict]:
    if route_code == "DPM_DIRECT":
        return [{"note_no": 1, "author_appointment": "Dir Proc", "text": f"Initiated {case_id} under {route_label}. Personal quality & price satisfaction recorded per Para 2.4.1 (no IFA/RFP needed <= Rs. 50,000)."}]
    if route_code == "DPM_LPC":
        return [{"note_no": 1, "author_appointment": "Dir Proc", "text": f"Initiated {case_id} under {route_label}. 3-member LPC spot market survey conducted per Para 2.4.2 (<= Rs. 5 Lakh)."}]
    return [
        {"note_no": 1, "author_appointment": "Dir Proc", "text": f"Initiated {case_id} under {route_label}. Essential QRs & cost estimate verified."},
        {"note_no": 2, "author_appointment": "IFA", "text": "Financial concurrence accorded under CGDA Code Head 110/04 subject to DPM 2025 compliance."},
    ]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    db = SessionLocal()
    enc_key = generate_case_price_key()

    # Part A: All 15 Canonical Document Types (showing every stage document format)
    # Part B: All Route-Specific & Vol. II Add-On Examples (showing route differences)
    samples = [
        # --- Stage Documents (Custom OTE / Standard Army Example) ---
        ("01_STAGE_SOC_DPMF5_7_8.pdf", "EX-PR-01", "SOC", "Statement of Case (SoC) - Tactical Field Printers", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Dir Proc", False, None, "Operational replenishment of rugged printers for Northern Command field HQ."),
        ("02_STAGE_QRS_DPMF8.pdf", "EX-PR-01", "QRS", "Schedule of Requirements (SoR / QRs)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Chairman TEC", False, None, "GSQR / OEM specs requiring MIL-STD-810G shock resistance & dust sealing."),
        ("03_STAGE_BAC_DPMF9.pdf", "EX-PR-01", "BAC", "Fund Availability Certificate (DPMF 9)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "IFA", False, None, "Funds certified available under Major Head 2076 / Code Head 110/04."),
        ("04_STAGE_IFA_CONCURRENCE.pdf", "EX-PR-01", "IFA_CONCURRENCE", "IFA Mandatory Financial Concurrence Note", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "IFA", False, None, "Concurred by IFA NC-01 after verifying DPMF 5, DPMF 7, DPMF 8 & DPMF 9."),
        ("05_STAGE_AON_EAS_DPMF24.pdf", "EX-PR-01", "AON", "Acceptance of Necessity / EAS (DPMF 24)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "CFA", False, None, "CFA accorded Acceptance of Necessity & sanctioned float of OTE tender."),
        ("06_STAGE_RFP_OTE_DPMF11_14.pdf", "EX-PR-02", "RFP", "Master RFP + Integrity Pact (OTE > Rs. 5 Cr)", "Armoured Vehicle Thermal Imagers", 40, 62000000, "DPM_OTE", [], "Dir Proc", False, None, "Two-bid OTE Master RFP (DPMF 11) with Pre-Contract Integrity Pact (DPMF 14) above Rs. 5 Cr."),
        ("07_STAGE_BID_OPENING.pdf", "EX-PR-01", "BID_OPENING", "Bid Opening Sheet (Para 5.17)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Dir Proc", False, None, "Three sealed bids received before deadline; EMD & Udyam exemptions recorded."),
        ("08_STAGE_TEC_REPORT_DPMF23.pdf", "EX-PR-01", "TEC_REPORT", "TEC Report (DPMF 23)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Chairman TEC", False, None, "TEC evaluated sample compliance vs Annex-1; 2 vendors compliant, 1 rejected."),
        ("09_STAGE_CST_DPMF25.pdf", "EX-PR-01", "CST", "Comparative Statement of Tenders (CST)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "IFA", True, None, "Commercial bids decrypted after CFA TEC approval; BEL adjudged L1."),
        ("10_STAGE_CNC_MINUTES_DPMF25.pdf", "EX-PR-01", "CNC_MINUTES", "CNC Minutes & Price Reasonability", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "IFA", True, None, "CNC benchmarked L1 rate against LPP + 3% escalation and declared reasonable."),
        ("11_STAGE_SANCTION_ORDER_DPMF24.pdf", "EX-PR-01", "SANCTION_ORDER", "Final Expenditure Angle Sanction (DPMF 24)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "CFA", True, None, "Final CFA award sanction accorded in favour of L1 compliant vendor BEL."),
        ("12_STAGE_SUPPLY_ORDER_DPMF13_12_15.pdf", "EX-PR-01", "SUPPLY_ORDER", "Five-Part Supply Order (DPMF 13) + PBG", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Dir Proc", True, None, "Formal SO placed; 5% Bank PBG (DPMF 15) verified; delivery period 60 days."),
        ("13_STAGE_INSPECTION_NOTE_DGQA.pdf", "EX-PR-01", "INSPECTION_NOTE", "DGQA Inspection Note (I-Note)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Chairman TEC", True, None, "100% batch acceptance & ESS environmental test passed; dispatch cleared."),
        ("14_STAGE_CRV_RECEIPT_VOUCHER.pdf", "EX-PR-01", "CRV", "Certified Receipt Voucher (CRV)", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "Dir Proc", True, None, "120 units received intact at Ordnance Depot NC-01; taken on Stock Ledger."),
        ("15_STAGE_CONTINGENT_BILL_PCDA.pdf", "EX-PR-01", "CONTINGENT_BILL", "Contingent Bill & PCDA Payment Voucher", "Heavy-Duty Tactical Laser Printers", 120, 7500000, "DPM_OTE", [], "IFA", True, None, "Audited against SO, DGQA I-Note & CRV; payment cleared via PCDA RTGS."),

        # --- All Route-Specific & Vol. II Add-On Examples ---
        ("16_ROUTE_DIRECT_DPMF1.pdf", "EX-DIR-01", "SANCTION_ORDER", "Direct Purchase Certificate (DPMF 1)", "Field Office Laser Toner Cartridges", 12, 42000, "DPM_DIRECT", [], "Dir Proc", False, "DPMF 1", "Direct spot purchase without quotation <= Rs. 50,000 under Para 2.4.1."),
        ("17_ROUTE_LPC_DPMF2.pdf", "EX-LPC-01", "SANCTION_ORDER", "Local Purchase Committee Cert (DPMF 2)", "Portable 2kVA Inverter Generators", 5, 385000, "DPM_LPC", [], "CFA", False, "DPMF 2", "3-member LPC market survey conducted <= Rs. 5 Lakh under Para 2.4.2; spot quotes compared."),
        ("18_ROUTE_GEM_BID_ATC.pdf", "EX-GEM-01", "RFP", "GeM Portal Custom Bid + ATC (DPMF 11)", "Networked Multifunction Copiers", 15, 2400000, "DPM_GEM", [], "Dir Proc", False, None, "GeM Custom Bid floated with DPMF 11 Additional Terms & Conditions (LD 0.5%/wk)."),
        ("19_ROUTE_LTE_DPMF3_CAPACITY.pdf", "EX-LTE-01", "SOC", "Limited Tender Enquiry SoC + DPMF 3", "Night Vision Optical Battery Packs", 200, 3600000, "DPM_LTE", [], "Dir Proc", False, "DPMF 3", "LTE <= Rs. 50 Lakh issued to 6 DGQA-registered vendors with DPMF 3 Capacity Report."),
        ("20_ROUTE_STE_PAC_DPMF10_4.pdf", "EX-STE-01", "SANCTION_ORDER", "Proprietary Article Certificate (DPMF 10 PAC)", "BEL Swathi Radar Transceiver Module", 4, 14500000, "DPM_STE", [], "CFA", True, "DPMF 10", "Single Tender / PAC justified for OEM interchangeability + DPMF 4 stores under production."),
        ("21_ROUTE_EP_SIMPLIFIED_DPMF6.pdf", "EX-EP-01", "SOC", "Emergency Procurement Simplified SoC (DPMF 6)", "High-Altitude Siachen Thermal Gloves & Crampons", 500, 4800000, "DPM_EP", [], "Dir Proc", False, "DPMF 6", "Compressed EP SoC under operational urgency with expedited CFA approval & 30d delivery."),
        ("22_ROUTE_RC_REPEAT_DPMF31.pdf", "EX-RC-01", "SUPPLY_ORDER", "Rate Contract Supply Order (DPMF 31)", "ALS Truck Run-Flat Tyre Sets (Quarterly Drawal)", 400, 8800000, "DPM_RC", [], "Dir Proc", True, "DPMF 31", "Repeat supply order against active 24-month Master Rate Contract (DPMF 12) with Fall Clause."),
        ("23_ROUTE_FOREIGN_IMPORT_DPMF20_42.pdf", "EX-FOR-01", "SUPPLY_ORDER", "Foreign Contract + MRLS + LC Guarantee", "Imported Helicopter Inertial Navigation Units", 4, 45000000, "DPM_FOREIGN", [], "CFA", True, "DPMF 42", "Foreign import contract (INCOTERMS CIP Delhi) with DPMF 20 MRLS, DPMF 42 LC & Form A1/A2."),
        ("24_ROUTE_ICT_CYBER_DPMF46_APPL.pdf", "EX-ICT-01", "RFP", "ICT Procurement RFP + Appendix L + DPMF 46", "Air-Gapped ADN Core Switches & Firewalls", 12, 11000000, "DPM_ICT", ["ICT_INFOSEC"], "Dir Proc", False, "DPMF 46", "Chapter 11 ICT procurement mandating Appendix L InfoSec compliance & DPMF 46 Malicious Code Cert."),
        ("25_ROUTE_REPAIR_AMC_CH9.pdf", "EX-REP-01", "SOC", "Repair / AMC Statement of Case (Ch. 9)", "155mm Howitzer Fire Control System AMC", 6, 9200000, "DPM_REPAIR", [], "Dir Proc", False, None, "Chapter 9 Comprehensive AMC with 95% operational availability SLA & BER assessment."),
        ("26_ROUTE_NON_CONSULT_DPMF38_APPO.pdf", "EX-NCS-01", "RFP", "Consultancy / Outsourcing RFP (DPMF 38 + App. O)", "Command Depot Managed Fleet Diagnostics", 1, 6500000, "DPM_NON_CONSULT", ["CONSULTANCY"], "Dir Proc", False, "DPMF 38", "Chapter 12 Outsourcing RFP using DPMF 38 Activity Schedules & QCBS 70:30 scoring."),
        ("27_ADDON_INDIGENISATION_DPMF33_34.pdf", "EX-IND-01", "CST", "Buy Indian IDDM + IC Audit (DPMF 33 & 34)", "Indigenous SDR Tactical Handheld Radios", 150, 125000000, "CAPITAL_IDDM", ["INDIGENISATION"], "IFA", True, "DPMF 33", "DAP Buy Indian-IDDM with Statutory Auditor IC Certificate (DPMF 33) & IC Sheet (DPMF 34)."),
        ("28_ADDON_REFIT_DPMF39_40_41.pdf", "EX-REF-01", "RFP", "Aviation Mid-Life Refit RFP (DPMF 39 / 40 / 41)", "Army Aviation Helicopter Airframe Overhaul", 2, 84000000, "DPM_REPAIR", ["REFIT"], "Dir Proc", False, "DPMF 39", "Specialized Vol. II Refit package attaching DPMF 39 Refit RFP, DPMF 40 Contract & DPMF 41 GoW."),
        ("29_ROUTE_FAST_TRACK_FTP.pdf", "EX-FTP-01", "CRV", "Fast Track OEM CoC Acceptance (Trials Waived)", "Counter-UAS Drone Jammer Manpacks", 25, 32000000, "FAST_TRACK", [], "Dir Proc", True, None, "FTP procurement waiving pre-dispatch trials in favor of OEM Certificate of Conformance (CoC)."),
        ("30_ROUTE_G2G_IGA_LOA.pdf", "EX-G2G-01", "SUPPLY_ORDER", "Government-to-Government Sovereign IGA / LoA", "Chinook Heavy-Lift Mission Spares (FMS LoA)", 1, 180000000, "G2G", [], "CFA", True, None, "Sovereign US FMS Letter of Offer & Acceptance (LoA) replacing commercial RFP/TEC/CNC."),
    ]

    try:
        manifest_lines = ["DPM 2025 SAMPLE GENERATED PDFs INDEX", "=" * 60, ""]
        for fname, cid, dtype, title, item, qty, est, rc, addons, holder, rel, explicit_fc, summary in samples:
            rs = build_route_spec(rc, {"route_code": rc, "addons": addons})
            m_forms = resolve_stage_manual_forms(db, dtype, rs, explicit_form_code=explicit_fc, query_hint=f"{title} {summary}")
            guidance = lookup_manual_form_guidance(
                db,
                dtype,
                rs["label"],
                form_codes=[f["code"] for f in m_forms],
                refers_to=m_forms[0].get("refers_to", "") if m_forms else "",
            )
            if guidance:
                rs["manual_excerpt"] = guidance
            out_path = os.path.join(OUT_DIR, fname)
            fpath, sha = generate_folio_pdf(
                case_id=cid,
                folio_no=1,
                doc_type=dtype,
                title=title,
                item=item,
                qty=qty,
                route=rs["label"],
                est_value=est,
                classification="RESTRICTED",
                holder=holder,
                notes=_make_notes(cid, rc, rs["label"]),
                bids=_make_bids(enc_key, int(est * 0.96)) if rs.get("requires_bids", True) else None,
                price_key_released=rel,
                encrypted_price_key=enc_key,
                extra_summary=summary,
                format_spec=DOCUMENT_FORMATS.get(dtype),
                route_spec=rs,
                budget_snapshot=BUDGET_SAMPLE,
                manual_forms=m_forms,
                output_path=out_path,
            )
            kb = round(os.path.getsize(fpath) / 1024, 1)
            f_codes = ", ".join(f["code"] for f in m_forms) or "None"
            line = f"{fname:42s} | {rc:15s} | {dtype:15s} | Forms: {f_codes:32s} | {kb:5.1f} KB"
            print(line)
            manifest_lines.append(line)

        with open(os.path.join(OUT_DIR, "00_INDEX.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(manifest_lines) + "\n")
    finally:
        db.close()


if __name__ == "__main__":
    main()
