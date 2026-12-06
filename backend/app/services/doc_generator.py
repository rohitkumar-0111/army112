"""Official Indian Army / Ministry of Defence (DPM 2025) PDF Document Generator."""
import os
import re
from datetime import datetime
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import STORAGE_DIR
from app.db.crypto import decrypt_price, file_sha256
from app.services.rag_engine import pdf_safe_text


def _clean(value: Any) -> str:
    return escape(pdf_safe_text(str(value or "")))


def _resolve_doc_header(doc_type: str, format_spec: dict | None, route_spec: dict | None, manual_forms: list[dict] | None) -> dict:
    """Return official MoD form code, formal title, and signatory roles without system/debug tags."""
    r_code = (route_spec or {}).get("code", "")
    form_codes = [f.get("code", "") for f in (manual_forms or [])]
    base = dict(format_spec or {})

    if r_code == "DPM_DIRECT" and doc_type in ("SOC", "SANCTION_ORDER", "AON", "SUPPLY_ORDER"):
        return {
            "dpmf": "DPMF-1 (Para 2.4.1)",
            "title": "CERTIFICATE FOR PURCHASE OF GOODS / SERVICES WITHOUT QUOTATION",
            "prepared_by": "Procuring Officer / Indenter",
            "verified_by": "Unit Commander / CO",
            "approved_by": "Competent Financial Authority (CFA)",
        }
    if r_code == "DPM_LPC" and doc_type in ("SOC", "SANCTION_ORDER", "AON"):
        return {
            "dpmf": "DPMF-2 (Para 2.4.2)",
            "title": "LOCAL PURCHASE COMMITTEE (LPC) CERTIFICATE",
            "prepared_by": "Member 1 & Member 2 (LPC)",
            "verified_by": "Presiding Officer (LPC)",
            "approved_by": "Competent Financial Authority (CFA)",
        }
    if r_code == "DPM_STE" and ("DPMF 10" in form_codes or doc_type in ("SOC", "SANCTION_ORDER")):
        return {
            "dpmf": "DPMF-10 (Para 5.8.7)",
            "title": "PROPRIETARY ARTICLE CERTIFICATE (PAC)",
            "prepared_by": "Initiating Directorate",
            "verified_by": "Integrated Finance (IFA)",
            "approved_by": "Competent Financial Authority (CFA)",
        }
    if r_code == "DPM_EP" and doc_type == "SOC":
        return {
            "dpmf": "DPMF-6 (Para 4.3.1)",
            "title": "SIMPLIFIED STATEMENT OF CASE (SoC)",
            "prepared_by": "Staff Officer (Dir Proc)",
            "verified_by": "Integrated Finance (IFA)",
            "approved_by": "Competent Financial Authority (CFA)",
        }
    if r_code == "G2G" and doc_type == "SUPPLY_ORDER":
        return {
            "dpmf": "Sovereign IGA / LoA",
            "title": "INTER-GOVERNMENTAL AGREEMENT (IGA) / LETTER OF OFFER & ACCEPTANCE",
            "prepared_by": "Sovereign Acquisition Cell",
            "verified_by": "Ministry of Defence (Fin)",
            "approved_by": "Competent Sovereign Authority",
        }

    clean_title = re.sub(r"\s*[—–-]+\s*DPMF[-\s]?\d+.*$", "", str(base.get("title") or doc_type.replace("_", " ").upper())).strip()
    return {
        "dpmf": base.get("dpmf") or ", ".join(form_codes) or doc_type,
        "title": clean_title,
        "prepared_by": base.get("prepared_by", "Dir Proc"),
        "verified_by": base.get("signed_by", "Designated Board / IFA"),
        "approved_by": base.get("approved_by", "CFA"),
    }


def _decrypt_and_rank_bids(
    bids: list[dict] | None,
    price_key_released: bool,
    encrypted_price_key: str | None,
) -> tuple[list[dict], dict | None]:
    """Decrypt commercial quotes when authorized and rank technically compliant bidders (L1, L2, ...)."""
    enriched: list[dict] = []
    for b in bids or []:
        dec_price = None
        if price_key_released and encrypted_price_key and b.get("encrypted_price"):
            try:
                dec_price = decrypt_price(b["encrypted_price"], encrypted_price_key)
            except Exception:
                dec_price = None
        enriched.append({
            "vendor_name": b["vendor_name"],
            "result": b.get("result", "Compliant"),
            "lpp_flag": b.get("lpp_flag", "WITHIN_NORM"),
            "price": dec_price,
            "rank": "-",
        })

    compliant = [x for x in enriched if x["result"] == "Compliant" and x["price"] is not None]
    compliant.sort(key=lambda x: x["price"])
    for idx, x in enumerate(compliant):
        x["rank"] = f"L{idx + 1}"

    l1 = compliant[0] if compliant else next((x for x in enriched if x["result"] == "Compliant"), None)
    return enriched, l1


def generate_folio_pdf(
    case_id: str,
    folio_no: int,
    doc_type: str,
    title: str,
    item: str,
    qty: int,
    route: str,
    est_value: int,
    classification: str,
    holder: str,
    notes: list[dict] | None = None,
    bids: list[dict] | None = None,
    price_key_released: bool = False,
    encrypted_price_key: str | None = None,
    extra_summary: str = "",
    format_spec: dict | None = None,
    route_spec: dict | None = None,
    budget_snapshot: dict | None = None,
    manual_forms: list[dict] | None = None,
    ai_draft: dict | None = None,
    output_path: str | None = None,
) -> tuple[str, str]:
    """Generate a clean, to-the-point official MoD / Indian Army procurement PDF without debug/reference clutter."""
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        file_path = output_path
    else:
        case_dir = os.path.join(STORAGE_DIR, case_id)
        os.makedirs(case_dir, exist_ok=True)
        safe_type = doc_type.lower().replace(" ", "_")
        file_path = os.path.join(case_dir, f"folio_{folio_no}_{safe_type}.pdf")

    doc = SimpleDocTemplate(file_path, pagesize=A4, leftMargin=42, rightMargin=42, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    cls_style = ParagraphStyle("ClsHdr", parent=styles["Normal"], alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=9, textColor=colors.HexColor("#0F172A"))
    right_style = ParagraphStyle("RightMeta", parent=styles["Normal"], alignment=TA_RIGHT, fontSize=8.5, textColor=colors.HexColor("#334155"))
    title_style = ParagraphStyle("OffTitle", parent=styles["Title"], alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=13, spaceAfter=4, spaceBefore=6, textColor=colors.HexColor("#0F172A"))
    sub_style = ParagraphStyle("OffSub", parent=styles["Normal"], alignment=TA_CENTER, fontSize=9, textColor=colors.HexColor("#475569"))
    sec_style = ParagraphStyle("SecHdr", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=10, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#0F172A"))
    norm = ParagraphStyle("BodyNorm", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#1E293B"))

    rs = route_spec or {}
    r_code = rs.get("code", "DPM_OTE")
    branch_id = rs.get("branch_id", "NC-01")
    si = dict(rs.get("stage_inputs") or {})
    rf = dict(rs.get("raw_fields") or {})
    bs = budget_snapshot or {"code_head": "110/04", "allotment": 100000000, "committed": 0, "spent": 0, "free": 100000000}
    today_str = datetime.now().strftime("%d %b %Y")
    unit_rate = max(1, round(est_value / max(1, qty)))

    eff = _resolve_doc_header(doc_type, format_spec, route_spec, manual_forms)
    ranked_bids, l1_bid = _decrypt_and_rank_bids(bids, price_key_released, encrypted_price_key)
    l1_vendor = si.get("selected_vendor") or si.get("supplier_name") or (l1_bid["vendor_name"] if l1_bid else None) or si.get("pac_oem_name") or rf.get("pac_oem_name") or "To be finalized"

    neg_raw = si.get("negotiated_price")
    try:
        neg_val = int(str(neg_raw).replace(",", "").strip()) if neg_raw else None
    except Exception:
        neg_val = None
    award_amt = neg_val or (l1_bid["price"] if (l1_bid and l1_bid["price"] is not None) else est_value)

    def _p(txt: Any) -> Paragraph:
        return Paragraph(_clean(txt), norm)

    def _tbl(data: list[list], widths: list[int], hdr_bg: str = "#1E293B", bold_col0: bool = False):
        t = Table(data, colWidths=widths, repeatRows=1)
        cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(hdr_bg)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]
        if bold_col0:
            cmds.append(("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"))
            cmds.append(("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#F8FAFC")))
        t.setStyle(TableStyle(cmds))
        story.append(t)
        story.append(Spacer(1, 8))

    story: list = []

    # --- Official MoD / Indian Army Letterhead ---
    story.append(Paragraph(f"<u>{_clean(classification)}</u>", cls_style))
    story.append(Spacer(1, 6))
    hdr_tbl = Table(
        [
            [
                Paragraph(f"<b>INTEGRATED HQ OF MoD (ARMY)</b><br/>Directorate / Branch: {_clean(branch_id)}", norm),
                Paragraph(f"<b>Form:</b> {_clean(eff['dpmf'])}<br/><b>File Ref:</b> {_clean(case_id)}/{folio_no}<br/><b>Date:</b> {today_str}", right_style),
            ]
        ],
        colWidths=[290, 210],
    )
    hdr_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("LINEBELOW", (0, 0), (-1, -1), 0.8, colors.HexColor("#334155"))]))
    story.append(hdr_tbl)

    doc_title = (ai_draft or {}).get("title") or eff["title"]
    story.append(Paragraph(_clean(doc_title), title_style))
    story.append(Paragraph(_clean(f"Procurement of {qty:,} x {item}"), sub_style))
    story.append(Spacer(1, 10))

    # --- If AI Agent specifically drafted sections in chat, include them concisely ---
    if ai_draft and ai_draft.get("sections"):
        for sec in ai_draft["sections"]:
            story.append(Paragraph(_clean(sec.get("heading") or "Particulars"), sec_style))
            story.append(Paragraph(_clean(sec.get("body") or ""), norm))
            story.append(Spacer(1, 4))
        if ai_draft.get("filled_fields"):
            ff_rows = [["Field", "Particulars"]] + [
                [_p(r[0]), _p(r[1])] for r in ai_draft["filled_fields"] if isinstance(r, (list, tuple)) and len(r) >= 2
            ]
            if len(ff_rows) > 1:
                _tbl(ff_rows, [185, 315], bold_col0=True)

    # --- Official Form Body (Exact To-the-Point Content per DPMF & Route) ---
    elif r_code == "DPM_DIRECT" and doc_type in ("SOC", "SANCTION_ORDER", "AON", "SUPPLY_ORDER"):
        supplier = si.get("supplier_name") or rf.get("vendor_bill_ref") or "Local Authorised Supplier"
        bill_no = si.get("bill_no") or f"{case_id}-BILL-01"
        justif = si.get("justification") or extra_summary or "Immediate operational requirement (Para 2.4.1)."
        cert_off = rf.get("certifying_officer") or f"{holder} ({branch_id})"
        story.append(Paragraph(
            f'<i>"I, {_clean(cert_off)}, am personally satisfied that the goods/services purchased as described below are of the requisite quality and specifications/performance standards and have been purchased from a reliable supplier at a reasonable price."</i>',
            norm,
        ))
        story.append(Spacer(1, 8))
        _tbl(
            [
                ["Ser / Field", "Particulars"],
                ["Ref. No. / Place / Date", _p(f"{case_id}/DPMF-1 | {branch_id} | {today_str}")],
                ["Description of Goods / Services", _p(item)],
                ["Purpose and Justification", _p(justif)],
                ["Indenter", _p(f"Branch {branch_id} ({holder})")],
                ["Quantity (Goods)", _p(f"{qty:,} units")],
                ["Supplier / Service Provider", _p(supplier)],
                ["Unit Price / Rate", _p(f"Rs. {unit_rate:,}")],
                ["Taxes / Duties / Other Charges", _p("As per GST Bill / Other Charges: Nil")],
                ["Total Price / Contract Price", _p(f"Rs. {est_value:,}")],
                ["Vide Bill No. & Payment Favouring", _p(f"{bill_no} | Drawn in favour of {supplier}")],
                ["Buyer / Procuring Officer", _p(f"{cert_off}")],
            ],
            [195, 305],
            bold_col0=True,
        )

    elif r_code == "DPM_LPC" and doc_type in ("SOC", "SANCTION_ORDER", "AON"):
        lpc_members = rf.get("lpc_members") or "Presiding Officer (Maj) + Member 2 (Capt) + Member 3 (Tech/Fin Rep)"
        story.append(Paragraph(
            '<i>"Certified that we, the undersigned members of the Local Purchase Committee, are jointly and individually satisfied that the goods/services recommended below are of the requisite specifications and quality, priced at the prevailing market rate, and the recommended supplier is reliable, competent, and not debarred by the Ministry of Defence."</i>',
            norm,
        ))
        story.append(Spacer(1, 8))
        _tbl(
            [
                ["Particulars", "Details"],
                ["Ref. No. / Date / Indenter", _p(f"{case_id}/DPMF-2 | {today_str} | Branch {branch_id}")],
                ["Description & Quantity", _p(f"{item} ({qty:,} units)")],
                ["Selected Supplier (L1)", _p(l1_vendor)],
                ["Total Recommended Cost", _p(f"Rs. {est_value:,} (Unit Rate: Rs. {unit_rate:,})")],
                ["Cheque Drawn in Favour Of", _p(l1_vendor)],
                ["LPC Members (1, 2, 3)", _p(lpc_members)],
            ],
            [185, 315],
            bold_col0=True,
        )
        story.append(Paragraph("Details of Spot Quotations Ascertained", sec_style))
        q1 = si.get("quote_1") or f"{l1_vendor} - Rs. {est_value:,} (Selected L1)"
        q2 = si.get("quote_2") or f"Alternate Local Vendor A - Rs. {int(est_value * 1.06):,}"
        q3 = si.get("quote_3") or f"Alternate Local Vendor B - Rs. {int(est_value * 1.11):,}"
        _tbl(
            [
                ["Ser", "Ascertained Market Quotation", "Remarks"],
                ["1", _p(q1), _p("Recommended L1")],
                ["2", _p(q2), _p("Higher")],
                ["3", _p(q3), _p("Higher")],
            ],
            [35, 335, 130],
        )

    elif r_code == "DPM_STE" and doc_type in ("SOC", "SANCTION_ORDER"):
        oem = si.get("pac_oem_name") or rf.get("pac_oem_name") or l1_vendor
        pac_reason = si.get("pac_reason") or rf.get("pac_justification") or "Proprietary OEM design & operational interchangeability with fielded equipment."
        lpp_rate = si.get("lpp_rate") or rf.get("lpp_reference") or f"Rs. {est_value:,} (OEM Catalog / LPP)"
        story.append(Paragraph(f"<b>Description of Goods / Services:</b> {_clean(qty)} x {_clean(item)}", norm))
        story.append(Spacer(1, 6))
        _tbl(
            [
                ["Clause", "Proprietary Article Declaration"],
                ["(a)", _p(f"The goods are manufactured / services provided by M/s {oem}.")],
                ["(b)", _p(f"No other make/model is acceptable because: {pac_reason}")],
                ["(c)", _p(f"Authorised Dealer / Direct OEM: M/s {oem} (Stores in active production per DPMF-4).")],
                ["(d)", _p(f"Price Reasonability / LPP Benchmark: {lpp_rate}")],
                ["(e)", _p(f"Concurrence of Integrated Finance (IFA): Obtained vide {si.get('ifa_uo_no') or f'IFA/{case_id}'}.")],
                ["(f)", _p(f"Approval of Competent Financial Authority (CFA): Submitted / Approved for Rs. {est_value:,}.")],
            ],
            [50, 450],
            bold_col0=True,
        )

    elif r_code == "G2G" and doc_type == "SUPPLY_ORDER":
        partner = rf.get("partner_nation") or "Partner Sovereign Defence Agency"
        instr = rf.get("lor_iga_ref") or "Letter of Request (LoR) / Bilateral IGA / FMS LoA"
        _tbl(
            [
                ["Clause", "Sovereign Acquisition Particulars"],
                ["Instrument", _p(instr)],
                ["Partner Government / Agency", _p(partner)],
                ["Stores / Services Covered", _p(f"{qty:,} x {item}")],
                ["Committed Sovereign Value", _p(f"Rs. {est_value:,} (FE Code Head {bs['code_head']})")],
                ["Commercial Tendering Waiver", _p("Governed by sovereign bilateral agreement; commercial RFP/TEC/CNC waived.")],
                ["Delivery & Escrow Settlement", _p(si.get("delivery_due") or "As per LoA delivery milestone & G2G escrow schedule")],
            ],
            [170, 330],
            bold_col0=True,
        )

    elif doc_type == "SOC":
        purpose = si.get("purpose") or extra_summary or "Operational replenishment for deficiency / scaled requirement."
        gsqr = si.get("gsqr_ref") or "Enclosed at DPMF-8 (Schedule of Requirements)"
        lpp_rate = si.get("lpp_rate") or f"Rs. {unit_rate:,}/unit (Benchmarked)"
        dp = si.get("delivery_days") or rf.get("delivery_days") or "60 days from Supply Order"
        _tbl(
            [
                ["Ser.", "Particulars", "Details"],
                ["1", _p("Initiating Directorate / Unit"), _p(f"Branch {branch_id} ({holder})")],
                ["2", _p("Item(s) & Quantity (DPMF-7)"), _p(f"{item} · Net Qty: {qty:,} units")],
                ["3", _p("Operational Justification"), _p(purpose)],
                ["4", _p("Technical Specs / Delivery (DPMF-8)"), _p(f"{gsqr} | Delivery: {dp}")],
                ["5", _p("Estimated Cost & LPP Benchmark"), _p(f"Total Rs. {est_value:,} (Unit ~Rs. {unit_rate:,}) | LPP: {lpp_rate}")],
                ["6", _p("Availability of Funds (DPMF-9)"), _p(f"Code Head {bs['code_head']} · Free Balance: Rs. {bs['free']:,}")],
                ["7", _p("Mode of Procurement"), _p(rs.get("label") or route)],
            ],
            [35, 175, 290],
        )

    elif doc_type == "QRS":
        _tbl(
            [
                ["Ser.", "Particulars (DPMF-8)", "Requirement"],
                ["1", _p("Scope of Supply & End-Use"), _p(f"Supply of {qty:,} x {item} for {branch_id} operational deployment")],
                ["2", _p("Essential Technical Parameters"), _p(si.get("gsqr_ref") or "As per approved GSQR / OEM Specifications (Annex-1)")],
                ["3", _p("Delivery Period"), _p(si.get("delivery_days") or "60 days from Supply Order")],
                ["4", _p("Preservation, Packing & Advance Sample"), _p("Standard Service packing; advance sample prior to bulk dispatch if applicable")],
                ["5", _p("Inspection & Quality Agency"), _p(si.get("inspection_agency") or "DGQA / User Inspection per Acceptance Test Procedure")],
            ],
            [35, 175, 290],
        )

    elif doc_type == "BAC":
        head_ref = si.get("budget_head_ref") or str(bs["code_head"])
        _tbl(
            [
                ["Ser.", "Fund Availability Particulars (DPMF-9)", "Amount (INR)"],
                ["A", _p("CGDA Code Head Proposed"), _p(head_ref)],
                ["B", _p("Total Allocation Under Code Head (CFY)"), _p(f"Rs. {bs['allotment']:,}")],
                ["C", _p("Committed Liabilities (Ongoing Contracts/SOs)"), _p(f"Rs. {bs['committed']:,}")],
                ["D", _p("Cumulative Expenditure Released"), _p(f"Rs. {bs['spent']:,}")],
                ["E", _p("Balance Available for Fresh Commitments (B - C - D)"), _p(f"Rs. {bs['free']:,}")],
                ["F", _p("Funds Required for Present Proposal"), _p(f"Rs. {est_value:,}")],
            ],
            [35, 310, 155],
        )
        story.append(Paragraph(
            f"<b>Certification:</b> Funds of Rs. {est_value:,} are certified available under Code Head {_clean(head_ref)}.",
            norm,
        ))
        story.append(Spacer(1, 6))

    elif doc_type == "IFA_CONCURRENCE":
        uo_no = si.get("ifa_uo_no") or f"IFA/{branch_id}/{case_id}/UO-01"
        obs = si.get("ifa_observation") or extra_summary or "SoC (DPMF-5/6), Cost Estimate (DPMF-7) & Fund Availability (DPMF-9) scrutinized and found in order."
        _tbl(
            [
                ["Item", "Financial Concurrence Details"],
                ["IFA U.O. Reference", _p(uo_no)],
                ["Proposal & Estimated Outlay", _p(f"{qty:,} x {item} | Rs. {est_value:,}")],
                ["Mode of Tendering Verified", _p(rs.get("label") or route)],
                ["Budget Availability", _p(f"Verified against Code Head {bs['code_head']} (Free Rs. {bs['free']:,})")],
                ["Financial Scrutiny & Decision", _p(f"CONCURRED — {obs}")],
            ],
            [170, 330],
            bold_col0=True,
        )

    elif doc_type in ("AON", "SANCTION_ORDER"):
        _tbl(
            [
                ["Ser.", "EAS / Sanction Particulars (DPMF-24)", "Details"],
                ["1-2", _p("Description of Stores & Vendor"), _p(f"{item} · Vendor: {l1_vendor}")],
                ["3-4", _p("Purpose & Financial Power Schedule"), _p(f"{si.get('purpose') or 'Operational requirement'} · Delegation of Financial Powers")],
                ["5-6", _p("Competent Financial Authority & Qty"), _p(f"CFA | Quantity Sanctioned: {qty:,} units")],
                ["7", _p("Total Amount Sanctioned"), _p(f"Rs. {award_amt:,} (Unit Rate ~Rs. {max(1, round(award_amt / max(1, qty))):,})")],
                ["8-10", _p("Funds & CGDA Code Head"), _p(f"Available (Yes) · Code Head {bs['code_head']} (Free Rs. {bs['free']:,})")],
                ["11-12", _p("IFA Concurrence & Paying Agency"), _p(f"{si.get('ifa_uo_no') or f'IFA/{case_id}'} · Paying Agency: {si.get('pcda_office') or 'PCDA / CDA'}")],
            ],
            [40, 175, 285],
        )

    elif doc_type == "RFP":
        rfp_no = si.get("rfp_no") or f"{branch_id}/{case_id}/RFP-01"
        close_dt = si.get("bid_close_date") or "As per e-Procurement / GeM portal schedule"
        emd = si.get("emd_terms") or rf.get("emd_pct") or "3% of Est. Value (Exempt for Udyam MSEs)"
        war = si.get("warranty_months") or "24 months comprehensive OEM warranty"
        ip_line = "Integrity Pact (DPMF-14) mandatory (> Rs. 5 Cr). " if est_value > 50000000 else ""
        _tbl(
            [
                ["Part", "RFP Section", "Terms & Requirements"],
                ["Part I", _p("General Information"), _p(f"RFP No: {rfp_no} | Closing: {close_dt} | EMD: {emd}")],
                ["Part II", _p("Essential Details (SoR)"), _p(f"{qty:,} x {item} | Delivery: {si.get('delivery_days') or '60 days'} | Specs: {si.get('gsqr_ref') or 'Annex-1'}")],
                ["Part III", _p("Standard Conditions"), _p(f"{ip_line}Standard Arbitration, Option/Repeat Clause & Termination per MoD terms.")],
                ["Part IV", _p("Special Conditions"), _p(f"PBG 3-5% valid +60d beyond {war}; LD @ 0.5% per week (max 10%); Paying Agency: PCDA.")],
                ["Part V", _p("Evaluation Criteria"), _p("Technical Bid evaluation first (DPMF-23), followed by Commercial L1 comparison on landed cost.")],
            ],
            [50, 125, 325],
        )

    elif doc_type == "BID_OPENING":
        rfp_no = si.get("rfp_no") or f"{branch_id}/{case_id}/RFP-01"
        opened_on = si.get("bid_close_date") or today_str
        story.append(Paragraph(f"<b>Tender Ref:</b> {_clean(rfp_no)} | <b>Opened On:</b> {_clean(opened_on)} | <b>Total Bids Received:</b> {len(ranked_bids)}", norm))
        story.append(Spacer(1, 6))
        rows = [["Ser", "Bidder Name", "Technical Packet", "Commercial Packet", "LPP Norm Check"]]
        for i, b in enumerate(ranked_bids, 1):
            p_txt = f"Rs. {b['price']:,}" if b["price"] is not None else "SEALED (Fernet Vault)"
            rows.append([str(i), _p(b["vendor_name"]), _p("Received (T-Bid)"), _p(p_txt), _p(b["lpp_flag"])])
        if len(rows) == 1:
            rows.append(["1", _p("No bids logged yet"), _p("-"), _p("-"), _p("-")])
        _tbl(rows, [30, 175, 95, 115, 85])

    elif doc_type == "TEC_REPORT":
        if si.get("tec_remarks"):
            story.append(Paragraph(f"<b>TEC Assessment Summary:</b> {_clean(si['tec_remarks'])}", norm))
            story.append(Spacer(1, 6))
        rows = [["Ser", "Vendor / Bidder", "QR & OEM Parameters", "Within Range", "Technically Acceptable", "LPP Norm"]]
        for i, b in enumerate(ranked_bids, 1):
            ok = "Yes" if b["result"] == "Compliant" else "No"
            rows.append([str(i), _p(b["vendor_name"]), _p(si.get("gsqr_ref") or "RFP Annex-1 QRs"), ok, _p(b["result"]), _p(b["lpp_flag"])])
        if len(rows) == 1:
            rows.append(["1", _p("Awaiting vendor submissions"), _p("Per RFP"), "-", _p("Pending"), _p("-")])
        _tbl(rows, [30, 145, 115, 65, 80, 65])

    elif doc_type in ("CST", "CNC_MINUTES"):
        rows = [["Ser", "Bidder", "Tech Status", "LPP Check", "Quoted Price (INR)", "Rank"]]
        for i, b in enumerate(ranked_bids, 1):
            p_txt = f"Rs. {b['price']:,}" if b["price"] is not None else "[SEALED]"
            rows.append([str(i), _p(b["vendor_name"]), _p(b["result"]), _p(b["lpp_flag"]), _p(p_txt), _p(b["rank"])])
        if len(rows) == 1:
            rows.append(["1", _p("No commercial bids decrypted"), _p("-"), _p("-"), _p("-"), _p("-")])
        _tbl(rows, [30, 160, 75, 75, 110, 50])
        cnc_note = si.get("cnc_justification") or "Lowest technically compliant bidder (L1) checked against LPP / benchmark estimate."
        _tbl(
            [
                ["CNC Determination", "Particulars"],
                ["Recommended Award Vendor", _p(f"{l1_vendor} ({(l1_bid or {}).get('rank', 'L1')})")],
                ["Recommended Contract Value", _p(f"Rs. {award_amt:,}" + (f" (Negotiated down to Rs. {neg_val:,})" if neg_val else ""))],
                ["Reasonability & Financial Justification", _p(cnc_note)],
            ],
            [185, 315],
            bold_col0=True,
        )

    elif doc_type == "SUPPLY_ORDER":
        so_no = si.get("so_number") or f"SO-{case_id}/{branch_id}"
        consignee = si.get("consignee_depot") or f"Commandant, Ordnance Depot {branch_id}"
        pbg = si.get("pbg_ref") or "5% Performance Bank Guarantee valid +60 days beyond warranty"
        dp = si.get("delivery_due") or si.get("delivery_days") or "60 days from date of issue"
        story.append(Paragraph(f"<b>To:</b> M/s {_clean(l1_vendor)} | <b>Order No:</b> {_clean(so_no)} dated {today_str}", norm))
        story.append(Spacer(1, 6))
        _tbl(
            [
                ["Part", "Supply Order Schedule (DPMF-13)", "Confirmed Particulars"],
                ["Part I", _p("Acceptance of Seller's Bid"), _p(f"Formal order placed on M/s {l1_vendor} on behalf of President of India.")],
                ["Part II", _p("Schedule of Items, Price & Delivery"), _p(f"{qty:,} x {item} | Total Value: Rs. {award_amt:,} | Delivery: {dp} | Consignee: {consignee}")],
                ["Part III", _p("Standard Conditions"), _p("Arbitration, Force Majeure, Fall Clause & Termination per MoD standard conditions.")],
                ["Part IV", _p("Special Conditions & PBG"), _p(f"PBG: {pbg} | LD @ 0.5%/wk (max 10%) | Payment: 100% via PCDA/CDA.")],
                ["Part V", _p("Distribution & Acknowledgement"), _p("Vendor, IFA, PCDA, DGQA, Consignee Depot (Acknowledge within 7 days).")],
            ],
            [50, 145, 305],
        )

    elif doc_type in ("INSPECTION_NOTE", "CRV", "CONTINGENT_BILL"):
        inote = si.get("inote_no") or (f"OEM CoC Accepted (Trials Waived)" if r_code == "FAST_TRACK" else f"DGQA/IN-{case_id}")
        crv = si.get("crv_folio") or f"CRV/{branch_id}/{case_id}"
        inv = si.get("invoice_no") or f"INV-{case_id}-01"
        pcda = si.get("pcda_office") or "PCDA / CDA"
        ecs = si.get("ecs_ref") or "Verified per DPMF-17 ECS Mandate"
        _tbl(
            [
                ["Field", "Post-Contract / Payment Particulars"],
                ["Contractor / Supplier", _p(l1_vendor)],
                ["Store / Quantity / Value", _p(f"{qty:,} x {item} | Pay Amount: Rs. {award_amt:,}")],
                ["Supply Order Reference", _p(si.get("so_number") or f"SO-{case_id}/{branch_id}")],
                ["Quality / Inspection Note Ref", _p(inote)],
                ["Depot Receipt Voucher (CRV)", _p(crv)],
                ["Tax Invoice & ECS Mandate", _p(f"Invoice: {inv} | ECS: {ecs}")],
                ["Paying & Audit Authority", _p(f"{pcda} (Code Head {bs['code_head']})")],
            ],
            [185, 315],
            bold_col0=True,
        )

    # --- Mandatory Category Add-On Undertakings (only if active on this case) ---
    addons = set(rs.get("addons") or [])
    if (r_code == "DPM_ICT" or "ICT_INFOSEC" in addons) and doc_type in ("RFP", "TEC_REPORT", "SUPPLY_ORDER"):
        story.append(Paragraph(
            f"<b>DPMF-46 OEM / SI Malicious Code Certificate:</b> Firmware & microcode supplied by M/s {_clean(l1_vendor)} shall carry latest security patches with zero embedded Trojans/malware (Appendix L InfoSec).",
            norm,
        ))
        story.append(Spacer(1, 6))
    if "INDIGENISATION" in addons and doc_type in ("RFP", "CST", "CNC_MINUTES", "SUPPLY_ORDER"):
        story.append(Paragraph(
            f"<b>DPMF-33 / 34 Indigenous Content (IC):</b> Contractor / OEM shall submit Statutory / Cost Auditor Indigenous Content Certificate (DPMF-33) & BOM Computation (DPMF-34) for {_clean(rf.get('ic_pct') or '>= 50% IC')}.",
            norm,
        ))
        story.append(Spacer(1, 6))

    # --- Concise Recorded Minutes (if real officer remarks exist) ---
    real_notes = [n for n in (notes or []) if not n["text"].startswith("Initiated ")]
    if real_notes:
        story.append(Paragraph("Recorded Approvals & Remarks", sec_style))
        for n in real_notes[-5:]:
            story.append(Paragraph(f"<b>Note {n['note_no']} ({_clean(n['author_appointment'])}):</b> {_clean(n['text'])}", norm))
            story.append(Spacer(1, 3))

    # --- Clean Formal Signature Matrix ---
    story.append(Spacer(1, 12))
    sig_table = Table(
        [
            ["Prepared By", "Verified / Concurred By", "Approved / Signed By"],
            [_p(f"\n\n____________________\n{eff['prepared_by']}"), _p(f"\n\n____________________\n{eff['verified_by']}"), _p(f"\n\n____________________\n{eff['approved_by']}")],
        ],
        colWidths=[166, 167, 167],
    )
    sig_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(sig_table)

    doc.build(story)
    with open(file_path, "rb") as f:
        digest = file_sha256(f.read())
    return file_path, digest
