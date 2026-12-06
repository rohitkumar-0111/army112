import hashlib
import math
import urllib.request
import json
from app.core.config import OLLAMA_EMBED_MODEL, OLLAMA_URL
from app.db.models import RuleChunk
from app.db.session import SessionLocal

DPM_2025_CHUNKS = [
    {
        "document": "DPM 2025",
        "clause": "Para 4.18",
        "page": 84,
        "text": "DPM 2025 Para 4.18 (TEC Evaluation & CFA Concurrence): The Technical Evaluation Committee (TEC) shall evaluate all bids strictly against Qualitative Requirements (QRs) specified in the RFP. TEC reports signed by Chairman TEC, DGQA rep, and User rep must be concurred by the Competent Financial Authority (CFA) prior to opening of commercial price bids (CNC).",
    },
    {
        "document": "DPM 2025",
        "clause": "Para 4.5",
        "page": 62,
        "text": "DPM 2025 Para 4.5 (Single Tender / PAC): Single Tender Enquiry without Proprietary Article Certificate (PAC) is permissible only in cases of extreme operational urgency certified by the Commander and concurred by IFA, with CFA approval.",
    },
    {
        "document": "DPM 2025",
        "clause": "Para 3.12",
        "page": 45,
        "text": "DPM 2025 Para 3.12 (Reasonableness of Prices & LPP): Estimated value and CNC reasonableness shall be benchmarked against Last Purchase Price (LPP) adjusted for escalation/FX variance. Variances exceeding +/- 5% require explicit IFA financial justification.",
    },
    {
        "document": "DPM 2025",
        "clause": "Para 7.9",
        "page": 141,
        "text": "DPM 2025 Para 7.9 (Performance Bank Guarantee - PBG): Successful vendor shall furnish a PBG of 5% of contract value valid for 60 days beyond warranty/delivery obligations. Any extension of PBG requires counter-signature by the Branch DGO / Contract Cell.",
    },
    {
        "document": "DPM 2025",
        "clause": "Para 2.8",
        "page": 29,
        "text": "DPM 2025 Para 2.8 (Earnest Money Deposit - EMD): Bid security (EMD) is fixed between 2% and 5% of estimated value. Micro and Small Enterprises (MSEs) registered with Udyam are exempt from EMD upon submitting a Bid Securing Declaration.",
    },
    {
        "document": "ADN Governance Manual",
        "clause": "Rule IB-04",
        "page": 18,
        "text": "ADN Inter-Branch Rule IB-04 (Dual-DGO Clearance): Cross-command transfer of vendor pricing or QA history requires need-to-know redaction (zero operational deployment data) and Dual-DGO clearance from both Originating and Receiving Branch DGOs.",
    },
]

# Canonical locked document formats stored in RAG (RuleChunk) so every generated PDF uses the exact same structure
DOCUMENT_FORMATS = {
    "SOC": {
        "dpmf": "DPMF 5 / DPMF 6 (Para 4.3.1)",
        "title": "STATEMENT OF CASE (SoC) — DPMF 5",
        "sections": [
            "1-2. Initiating Unit, Nomenclature & Category (DPMF 7)",
            "3-4. Operational Justification (Fresh/Upgrade/Replace) & Schedule of Requirements (DPMF 8)",
            "5-7. Quantity Working, Est. Cost (LPP/BQ · DPMF 7) & Last Purchase Details",
            "8-10. Availability of Funds (DPMF 9), CFA Authority & Mode of Tendering",
        ],
        "prepared_by": "Staff Officer (SO-1 / Dir Proc)",
        "signed_by": "Director / DDG",
        "approved_by": "Head of Line Directorate / CFA",
    },
    "QRS": {
        "dpmf": "DPMF 8 (DPMF 5 Ser. 4)",
        "title": "SCHEDULE OF REQUIREMENTS (SoR / QRs) — DPMF 8",
        "sections": [
            "1-3. Scope of Supply, End-Use, Essential Parameters & Drawings (Annex 1–2)",
            "4-6. BIS Mark, Advance Sample & Preservation/Packing/Marking",
            "7-8. Inspection Procedure, Conformity Criteria & Statutory Type Tests",
        ],
        "prepared_by": "Line Directorate + Technical Reps",
        "signed_by": "DGQA / EME / ADB",
        "approved_by": "QR Approval Committee / DG",
    },
    "BAC": {
        "dpmf": "DPMF 9 (Para 4.4.7)",
        "title": "FUND AVAILABILITY DETERMINATION CERTIFICATE — DPMF 9",
        "sections": [
            "A-B. CGDA Code Head & Total FY Budget Allocation (CFY + Subsequent FYs)",
            "C-E. Ongoing Committed Liabilities, Certified Proposals & Emergency Provision",
            "F-G. Available Balance (B-C-D-E) & Funds Required Certification",
        ],
        "prepared_by": "Budget / Accounts Cell",
        "signed_by": "Officer Initiating Proposal / Dir (FP)",
        "approved_by": "Verified by IFA Office",
    },
    "IFA_CONCURRENCE": {
        "dpmf": "Para 4.4 / Ch. 4",
        "title": "IFA CONCURRENCE NOTE (MANDATORY GATE)",
        "sections": [
            "1. Scrutiny of SoC (DPMF 5), Cost Est. (DPMF 7) & Fund Availability (DPMF 9)",
            "2. DPM 2025 Procedural & Tendering Mode Compliance Check",
            "3. Financial Concurrence U.O. Decision Prior to CFA Sanction",
        ],
        "prepared_by": "AAO / AO",
        "signed_by": "IFA / Addl IFA",
        "approved_by": "Mandatory Gate Prior to CFA Sanction",
    },
    "AON": {
        "dpmf": "DPMF 24 (Para 4.4.4 / 5.24.1)",
        "title": "ACCEPTANCE OF NECESSITY (AoN) / EXPENDITURE ANGLE SANCTION — DPMF 24",
        "sections": [
            "1-5. Item Description, Purpose, Delegation Authority Schedule & CFA Designation",
            "6-8. Quantity Sanctioned, Amount (Unit/Freight/Total) & Multi-Year Fund Availability",
            "9-12. Budget Heads, CGDA Code Head, IFA Concurrence Ref & Paying Agency",
        ],
        "prepared_by": "SO-1 / Dir Proc",
        "signed_by": "Competent Financial Authority (CFA)",
        "approved_by": "CFA (Unlocks Tender Publication)",
    },
    "RFP": {
        "dpmf": "DPMF 11 (Para 5.6)",
        "title": "REQUEST FOR PROPOSAL (MASTER RFP) — DPMF 11",
        "sections": [
            "Part I-II. General Information (EMD/Schedule) & Essential Details (SoR/DP/Consignee)",
            "Part III-IV. Standard Conditions of Contract & Special Conditions (Warranty/LD/PBG)",
            "Part V. Evaluation Criteria (L1/TEC/QCBS) & Format Checklist",
        ],
        "prepared_by": "Procurement Wing",
        "signed_by": "RFP Issuing Officer (Col / Director)",
        "approved_by": "CFA (with AoN)",
    },
    "BID_OPENING": {
        "dpmf": "Para 5.17 / Ch. 5",
        "title": "BID OPENING SHEET",
        "sections": [
            "1. Tender Opening Board Composition",
            "2. Sealed Technical & Commercial Packets Received",
            "3. EMD (Para 2.8) / Udyam MSE Exemption & Preliminary Check",
        ],
        "prepared_by": "Tender Opening Board",
        "signed_by": "Presiding Officer + 2 Members + Vendor Reps",
        "approved_by": "Filed on Correspondence Side",
    },
    "TEC_REPORT": {
        "dpmf": "DPMF 23 (Para 5.18.6)",
        "title": "TECHNICAL EVALUATION COMMITTEE (TEC) REPORT — DPMF 23",
        "sections": [
            "1. Parameter-Wise Compliance Against Essential QRs (Acceptable Range vs. Sample)",
            "2. Within-Range Determination & Technical Acceptability Matrix (DPMF 23)",
            "3. Recommendation for CFA Concurrence Prior to Commercial Bid Opening",
        ],
        "prepared_by": "TEC Board",
        "signed_by": "Chairman TEC + DGQA Rep + User Rep",
        "approved_by": "CFA (Mandatory Before Price Bid Opening)",
    },
    "CST": {
        "dpmf": "DPMF 25 / Para 5.20",
        "title": "COMPARATIVE STATEMENT OF TENDERS (CST)",
        "sections": [
            "1. Technically Qualified Bidders Pool (Post-CFA TEC Approval)",
            "2. Landed Price Comparison (Basic, GST, Freight, LPP / Cost Analysis DPMF 25)",
            "3. L1 / QCBS Determination & Ranking",
        ],
        "prepared_by": "CNC Secretariat",
        "signed_by": "CNC Chairman + IFA Rep + Members",
        "approved_by": "Vetted by IFA Rep",
    },
    "CNC_MINUTES": {
        "dpmf": "Para 5.22 / DPMF 25",
        "title": "CNC MINUTES & PRICE REASONABILITY CERTIFICATE",
        "sections": [
            "1. Cost Analysis (DPMF 25) & Negotiation Proceedings with L1 Vendor",
            "2. Price Reasonability Declaration vs. LPP / Benchmark Price",
            "3. Award Recommendation for CFA Expenditure Angle Sanction (DPMF 24)",
        ],
        "prepared_by": "CNC Member Secretary",
        "signed_by": "All CNC Members + L1 Vendor Rep",
        "approved_by": "IFA Concurs -> CFA Final Award Sanction",
    },
    "SANCTION_ORDER": {
        "dpmf": "DPMF 24 (Para 5.24.1)",
        "title": "EXPENDITURE ANGLE SANCTION (EAS) — DPMF 24",
        "sections": [
            "1-6. Approved Vendor, Item Description, Authority Schedule, CFA & Qty Sanctioned",
            "7-10. Sanctioned Cost (Unit/Freight/Total), Fund Availability & CGDA Code Head",
            "11-12. IFA Concurrence Ref & Paying Agency (PCDA / CDA) Direction",
        ],
        "prepared_by": "Dir Proc",
        "signed_by": "Competent Financial Authority (CFA)",
        "approved_by": "CFA Final Sanction",
    },
    "SUPPLY_ORDER": {
        "dpmf": "DPMF 13 / DPMF 12 (Para 5.25.1)",
        "title": "SUPPLY ORDER (SO) / CONTRACT — DPMF 13",
        "sections": [
            "Part I-II. Bid Acceptance, Technical Specs, Quantity, Rate, Delivery Period & Consignee",
            "Part III-IV. Standard Conditions, Special Conditions, Warranty & Liquidated Damages",
            "Part V. Distribution Addresses, PBG (DPMF 15, 3-5%) & 7-Day Seller Acknowledgement",
        ],
        "prepared_by": "Contract Operating Officer",
        "signed_by": "Contract Operating Officer (President of India) + Vendor",
        "approved_by": "Copies to Vendor, IFA, PCDA, DGQA, Depot",
    },
    "INSPECTION_NOTE": {
        "dpmf": "DPMF 18 / DPMF 47",
        "title": "DGQA INSPECTION NOTE (I-NOTE)",
        "sections": ["1. Batch & Factory Sampling Details", "2. Quality Assurance Test Results", "3. Dispatch Clearance Certification"],
        "prepared_by": "DGQA QAO",
        "signed_by": "QAO / Controller (DGQA)",
        "approved_by": "Mandatory Gate: No I-Note, No Dispatch",
    },
    "CRV": {
        "title": "CERTIFIED RECEIPT VOUCHER (CRV / CRIV)",
        "sections": ["1. Consignment Count & Condition Verification", "2. Stock Ledger Folio Entry", "3. Depot Acceptance Stamp"],
        "prepared_by": "Storekeeper",
        "signed_by": "Receipt Board Officer + Commandant / CO",
        "approved_by": "Ledger Folio & Unit Round Stamp",
    },
    "CONTINGENT_BILL": {
        "dpmf": "DPMF 17 (ECS Mandate) / Ch. 6",
        "title": "CONTINGENT BILL & PAYMENT VOUCHER",
        "sections": ["1. Tax Invoice & Supply Order Reference", "2. Attached I-Note, CRV & PBG Verification", "3. PCDA Audit & RTGS/NEFT Release"],
        "prepared_by": "Vendor / Contract Cell",
        "signed_by": "Vendor + Contract Operating Officer / Consignee",
        "approved_by": "PCDA Audit & RTGS/NEFT Payment",
    },
}


def get_embedding(text: str) -> list[float]:
    """Use local Ollama nomic-embed-text when available, else deterministic 768-dim normalized hash vector."""
    try:
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/embeddings",
            data=json.dumps({"model": OLLAMA_EMBED_MODEL, "prompt": text}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            emb = json.loads(resp.read().decode("utf-8")).get("embedding")
            if isinstance(emb, list) and len(emb) == 768:
                return [float(x) for x in emb]
    except Exception:
        pass

    # Deterministic 768-dim offline lexical-hash embedding fallback
    vec = [0.0] * 768
    for tok in text.lower().split():
        h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % 768
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def seed_rules():
    db = SessionLocal()
    try:
        existing_clauses = {r.clause for r in db.query(RuleChunk).all()}
        added = 0
        for item in DPM_2025_CHUNKS:
            if item["clause"] in existing_clauses:
                continue
            db.add(RuleChunk(text=item["text"], document=item["document"], clause=item["clause"], page=item["page"], embedding=get_embedding(item["text"])))
            added += 1

        for idx, (dtype, spec) in enumerate(DOCUMENT_FORMATS.items(), 1):
            clause = f"FORMAT-{dtype}"
            txt = (
                f"Document Format {dtype} [{spec.get('dpmf', dtype)}] ({spec['title']}): "
                f"Sections: {' | '.join(spec['sections'])}. "
                f"Prepared by: {spec['prepared_by']}. Signed by: {spec['signed_by']}. Approved by: {spec['approved_by']}."
            )
            existing = db.query(RuleChunk).filter(RuleChunk.clause == clause).first()
            if existing:
                if existing.text != txt:
                    existing.text = txt
                    existing.embedding = get_embedding(txt)
                    added += 1
            else:
                db.add(RuleChunk(text=txt, document="ADN Document Format Registry", clause=clause, page=idx, embedding=get_embedding(txt)))
                added += 1

        db.commit()
        return {"seeded": added > 0, "added": added, "total": db.query(RuleChunk).count()}
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_rules())
