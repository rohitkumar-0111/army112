"""
Dynamic Route, Document Format, Universal 4-Part Backbone, and DPM 2025 Vol. II Registry.
Single source of truth shared across API, PDF generator, LangGraph subagent, and UI forms.
"""
from typing import Any

UNIVERSAL_BACKBONE = [
    {
        "part": "Part I – General Information",
        "details": "Tender ID, bid submission deadlines, Earnest Money Deposit (EMD 2–5% / Udyam MSE exemption), and Point of Contact.",
    },
    {
        "part": "Part II – Essential Details of Items/Services",
        "details": "Technical specifications (GSQR/JSQR), quantity, unit of issue, and delivery schedule.",
    },
    {
        "part": "Part III – Standard Conditions of RFP",
        "details": "Standard legal clauses: arbitration, jurisdiction, termination, and force majeure.",
    },
    {
        "part": "Part IV – Special Conditions & Evaluation Criteria",
        "details": "Payment terms, warranty/AMC/PBG, and exact L1 (Lowest Bidder) or QCBS scoring formula.",
    },
]

PROCUREMENT_ROUTES: dict[str, dict[str, Any]] = {
    "CAPITAL_IDDM": {
        "code": "CAPITAL_IDDM",
        "label": "Capital (Buy Indian / IDDM)",
        "group": "Capital (DAP)",
        "primary_format": "DAP RFP (Request for Proposal)",
        "sanction_forms": "AoN / SoC + IC Audit Plan (DAP Ch-II)",
        "tender_forms": "DAP RFP (Buy Indian / IDDM) + Integrity Pact",
        "contract_forms": "Capital Contract + PBG + FET Clearance",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Indigenous Content (IC) Audit Schedule (Chartered Accountant / Cost Accountant verification)",
            "Field Evaluation Trial (FET) & DGQA Quality Assurance matrices",
            "Integrity Pact & Bank Guarantee templates",
        ],
        "dynamic_fields": [
            {"key": "min_ic_pct", "label": "Minimum Indigenous Content (%)", "placeholder": "e.g. 50% (IDDM) or 60%", "default": "50%"},
            {"key": "trial_agency", "label": "FET / QA Agency", "placeholder": "e.g. DGQA / Directorate of Infantry Trials", "default": "DGQA + User Trial Team"},
            {"key": "ca_audit_firm", "label": "IC Audit Verification Requirement", "placeholder": "Statutory CA / Cost Accountant", "default": "Statutory CA / Cost Accountant"},
        ],
    },
    "CAPITAL_GLOBAL": {
        "code": "CAPITAL_GLOBAL",
        "label": "Capital (Buy & Make / Global)",
        "group": "Capital (DAP)",
        "primary_format": "DAP Global RFP + Offset Schedule",
        "sanction_forms": "AoN / SoC + ToT & Offset Proposal",
        "tender_forms": "DAP Global RFP + Offset Schedule + Integrity Pact",
        "contract_forms": "Global Contract + Defence Offset Agreement + Foreign LC",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Transfer of Technology (ToT) milestones & licensing fees",
            "Defence Offset Clauses (mandating local reinvestment)",
            "Foreign Exchange (FE) & Letter of Credit (LC) terms",
        ],
        "dynamic_fields": [
            {"key": "offset_pct", "label": "Defence Offset Obligation (%)", "placeholder": "e.g. 30%", "default": "30%"},
            {"key": "tot_partner", "label": "Indian Production Agency (PA) / ToT", "placeholder": "e.g. HAL / BEL / Indian OEM", "default": "TBD (Indian Production Agency)"},
            {"key": "fx_currency", "label": "Foreign Exchange & LC Terms", "placeholder": "e.g. USD / EUR Irrevocable LC", "default": "USD · Irrevocable Confirmed LC"},
        ],
    },
    "DPM_DIRECT": {
        "code": "DPM_DIRECT",
        "label": "Direct Purchase without Quotation (up to ₹50,000)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "Cash Memo / Direct Bill + DPMF-1",
        "sanction_forms": "DPMF-1 (Certificate for Purchase without Quotation)",
        "tender_forms": "None (No RFP or quote needed)",
        "contract_forms": "Cash Memo / Direct Bill + DPMF-1",
        "requires_bids": False,
        "max_limit_inr": 50000,
        "clauses": [
            "Stripped-down direct purchase governance (up to Rs. 50,000 ceiling)",
            "DPMF-1 certificate confirming reasonable quality and prevailing market price",
        ],
        "dynamic_fields": [
            {"key": "certifying_officer", "label": "DPMF-1 Certifying Officer", "placeholder": "Unit Commander / CFA", "default": "CO / Local CFA"},
            {"key": "vendor_bill_ref", "label": "Direct Vendor / Cash Memo Ref", "placeholder": "e.g. Local Store / GeM Direct", "default": "Direct Market Purchase"},
        ],
    },
    "DPM_LPC": {
        "code": "DPM_LPC",
        "label": "Local Purchase Committee (LPC) (up to ₹5 Lakh)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "LPC Market Survey + DPMF-2 / DPMF-13",
        "sanction_forms": "DPMF-2 (LPC Certificate signed by 3-member committee)",
        "tender_forms": "Market Survey / Spot Quotes (No formal RFP)",
        "contract_forms": "DPMF-13 (Supply Order) or Local Purchase Order",
        "requires_bids": False,
        "max_limit_inr": 500000,
        "clauses": [
            "DPMF-2 joint certificate signed by 3-member Local Purchase Committee",
            "Spot market survey quotes verification & DPMF-13 Supply Order",
        ],
        "dynamic_fields": [
            {"key": "lpc_members", "label": "3-Member LPC Composition", "placeholder": "Presiding Officer + 2 Members", "default": "1 Maj + 1 Capt + 1 Tech/IFA Rep"},
            {"key": "market_survey_date", "label": "Market Survey Verification", "placeholder": "3+ local spot quotes collected", "default": "Spot market survey completed"},
        ],
    },
    "DPM_GEM": {
        "code": "DPM_GEM",
        "label": "GeM (Government e-Marketplace)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "GeM Portal Bid / ATC + DPMF-11",
        "sanction_forms": "DPMF-5 / DPMF-6 (SoC) + DPMF-8 (SoR) + DPMF-9 (Fund Cert) + DPMF-24 (EAS)",
        "tender_forms": "GeM Portal Bid / ATC (attaching DPMF-11 clauses as Additional Terms & Conditions)",
        "contract_forms": "GeM Auto-Generated Contract + DPMF-13 (Supply Order)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "GeM Portal Bid / Custom Bid with DPMF-11 Additional Terms & Conditions (ATC)",
            "Stripped-down commercial terms (no R&D or trials)",
            "Liquidated Damages (LD) for delayed delivery (0.5% per week, max 10%)",
        ],
        "dynamic_fields": [
            {"key": "gem_category", "label": "GeM Category / L1 Comparison ID", "placeholder": "e.g. GeM-B2B / Custom Bid", "default": "GeM Custom Bid + ATC"},
            {"key": "ld_rate", "label": "LD Clause Rate", "placeholder": "0.5% per week up to 10%", "default": "0.5% per week (max 10%)"},
        ],
    },
    "DPM_OTE": {
        "code": "DPM_OTE",
        "label": "Revenue OTE / ATE (Open / Advertised Tender Enquiry)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "DPM Standard RFP (DPMF-11)",
        "sanction_forms": "DPMF-5 (Statement of Case) + DPMF-7 (Cost Est.) + DPMF-8 (SoR) + DPMF-9 + DPMF-24",
        "tender_forms": "DPMF-11 (Master RFP) + DPMF-14 (Integrity Pact, if > ₹5 Cr)",
        "contract_forms": "DPMF-12 (Standard Contract) or DPMF-13 (Supply Order) + DPMF-15 (PBG)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Stripped-down commercial terms (no R&D or trials)",
            "DPMF-14 Pre-Contract Integrity Pact (mandatory if > Rs. 5 Cr)",
            "Liquidated Damages (LD) for delayed delivery + DPMF-15 PBG (3–5%)",
        ],
        "dynamic_fields": [
            {"key": "portal_publish", "label": "Tender Publication Portal", "placeholder": "CPPP / e-Procurement Portal", "default": "CPPP / Defence e-Proc"},
            {"key": "emd_pct", "label": "EMD % (Udyam MSE Exempt)", "placeholder": "2% - 5%", "default": "3% (MSE Exempt)"},
        ],
    },
    "DPM_LTE": {
        "code": "DPM_LTE",
        "label": "Revenue LTE (Limited Tender Enquiry · up to ₹50 Lakh)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "DPMF-11 (Limited RFP to Registered Vendors)",
        "sanction_forms": "DPMF-5 / DPMF-6 (SoC) + DPMF-3 (Vendor Capacity Report) + DPMF-8 / 9 / 24",
        "tender_forms": "DPMF-11 (Master RFP issued to selected registered vendors)",
        "contract_forms": "DPMF-12 (Contract) or DPMF-13 (Supply Order) + DPMF-15 (PBG)",
        "requires_bids": True,
        "max_limit_inr": 5000000,
        "clauses": [
            "DPMF-3 Vendor Capacity & Registration Report",
            "Stripped-down commercial terms (no R&D or trials)",
            "Liquidated Damages (LD) for delayed delivery",
        ],
        "dynamic_fields": [
            {"key": "registered_vendors", "label": "Shortlisted Registered Vendors", "placeholder": "Min 3-6 registered OEM/vendors", "default": "6 Registered Army/DGQA Vendors"},
            {"key": "lte_justification", "label": "DPMF-3 Capacity / LTE Basis", "placeholder": "Up to Rs. 50 Lakh / urgent known sources", "default": "Within Rs. 50 Lakh LTE threshold"},
        ],
    },
    "DPM_STE": {
        "code": "DPM_STE",
        "label": "Single Tender (STE / PAC)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "PAC (DPMF-10) + Single-Vendor RFP (DPMF-11)",
        "sanction_forms": "DPMF-10 (Proprietary Article Certificate) + DPMF-5 / DPMF-6 (SoC) + DPMF-8 / 9 / 24",
        "tender_forms": "DPMF-11 (Single-Vendor RFP) + DPMF-4 (Stores under Production by OEM)",
        "contract_forms": "DPMF-12 (Contract) or DPMF-13 (Supply Order) + DPMF-15 (PBG)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Mandatory Proprietary Article Certificate (DPMF-10 PAC) signed by the Competent Financial Authority (CFA)",
            "DPMF-4 Confirmation of Stores under Active Production by OEM",
            "Reasonability of Price justification sheet vs. LPP / OEM price list",
        ],
        "dynamic_fields": [
            {"key": "pac_oem_name", "label": "Proprietary OEM Name (DPMF-10)", "placeholder": "e.g. Bharat Electronics Ltd", "default": "Designated Proprietary OEM"},
            {"key": "pac_justification", "label": "PAC Technical Justification", "placeholder": "Only OEM meets operational interchangeability", "default": "Interchangeability & OEM proprietary design"},
            {"key": "lpp_reference", "label": "Price Reasonability / LPP Benchmark", "placeholder": "e.g. Last PO / OEM catalog rate", "default": "OEM Price List + LPP Adjusted"},
        ],
    },
    "DPM_RC": {
        "code": "DPM_RC",
        "label": "Rate Contract (RC)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "Master Rate Contract (DPMF-12) + Repeat Order (DPMF-31)",
        "sanction_forms": "DPMF-5 (SoC) + DPMF-7 + DPMF-8 + DPMF-9",
        "tender_forms": "DPMF-11 (RFP with Rate Contract validity & ceiling clauses)",
        "contract_forms": "Master Rate Contract (DPMF-12) -> Repeat orders via DPMF-31 (RC Supply Order)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Rate Contract (RC) schedules for recurring depot replenishment",
            "Fall Clause & annual drawal ceiling limits",
            "DPMF-31 Repeat Supply Order mechanism + Liquidated Damages (LD)",
        ],
        "dynamic_fields": [
            {"key": "rc_validity_months", "label": "RC Validity (Months)", "placeholder": "e.g. 12 or 24 months", "default": "24 Months"},
            {"key": "depot_drawal", "label": "Depot Replenishment Schedule", "placeholder": "Quarterly call-off via DPMF-31", "default": "Quarterly Depot Replenishment"},
        ],
    },
    "DPM_EP": {
        "code": "DPM_EP",
        "label": "Emergency Procurement (EP)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "DPMF-6 (Simplified SoC) + Abbreviated DPMF-11",
        "sanction_forms": "DPMF-6 (Simplified SoC) + DPMF-9 + DPMF-24 (compressed CFA approval)",
        "tender_forms": "DPMF-11 (Abbreviated RFP via LTE or STE)",
        "contract_forms": "DPMF-13 (Supply Order) or DPMF-12 (Contract)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Operational urgency certification & compressed CFA financial concurrence",
            "Abbreviated LTE / STE tendering timelines",
            "Expedited delivery & liquidated damages schedule",
        ],
        "dynamic_fields": [
            {"key": "ep_authority", "label": "Emergency Operational Mandate", "placeholder": "e.g. Northern Command Op Urgency Cert", "default": "Sector Operational Urgency Mandate"},
            {"key": "delivery_days", "label": "Compressed Delivery Window (Days)", "placeholder": "e.g. 30 days", "default": "30 Days"},
        ],
    },
    "DPM_FOREIGN": {
        "code": "DPM_FOREIGN",
        "label": "Foreign Revenue Procurement (Imports / Repairs)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "Foreign RFP (DPMF-11) + MRLS (DPMF-20) + LC (DPMF-42)",
        "sanction_forms": "DPMF-5 (SoC) + DPMF-10 (PAC, if OEM) + DPMF-9 (FE Fund Cert)",
        "tender_forms": "DPMF-11 (Foreign RFP) + DPMF-20 (MRLS) + DPMF-21 (SMT/STE)",
        "contract_forms": "DPMF-12 (Contract) + DPMF-42 (LC Guarantee) + DPMF-43 (Form A1) / DPMF-44 (Form A2)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "DPMF-9 Foreign Exchange (FE) Fund Availability Certification",
            "DPMF-20 Manufacturer's Recommended List of Spares (MRLS) & DPMF-21 SMT/STE",
            "DPMF-42 Letter of Credit Guarantee & DPMF-43/44 Remittance Forms (A1/A2)",
        ],
        "dynamic_fields": [
            {"key": "fx_currency", "label": "Foreign Exchange Currency", "placeholder": "e.g. USD / EUR / RUB", "default": "USD"},
            {"key": "incoterms", "label": "INCOTERMS & Port of Entry", "placeholder": "e.g. CIF Mumbai / CIP Delhi", "default": "CIP Delhi Airport"},
            {"key": "lc_bank", "label": "Authorized Dealer Bank (LC / Form A1)", "placeholder": "SBI Defence Banking Cell", "default": "SBI (DPMF-42/43 LC)"},
        ],
    },
    "DPM_ICT": {
        "code": "DPM_ICT",
        "label": "ICT & Cyber Procurement (Ch. 11 · Appendix L)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "DPMF-11 + Appendix L InfoSec + DPMF-46 (OEM/SI Cert)",
        "sanction_forms": "DPMF-5 (IT SoC) + DPMF-7 + DPMF-8 + DPMF-9 + DPMF-24 (EAS)",
        "tender_forms": "DPMF-11 (ICT RFP) + Appendix L (InfoSec) + DPMF-46 (Malicious Code Cert)",
        "contract_forms": "DPMF-12 / DPMF-13 + DPMF-46 (OEM/SI Malicious Code Warranty) + DPMF-15",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "DPM 2025 Chapter 11 & Appendix L Infosec Guidelines for ICT Goods & Services",
            "Mandatory DPMF-46 Malicious Code Certificate from Hardware OEM & System Integrator (SI)",
            "Security patch commitment across warranty/support period + DPMF-23 TEC Report",
        ],
        "dynamic_fields": [
            {"key": "infosec_tier", "label": "Appendix L InfoSec Classification", "placeholder": "Restricted / ADN Air-Gapped / OEM Patched", "default": "Appendix L Compliant · Zero Malicious Code"},
            {"key": "oem_si_cert", "label": "DPMF-46 OEM/SI Patch Undertaking", "placeholder": "Hardware OEM + SI warranty & patch updates", "default": "DPMF-46 OEM + SI Signed"},
        ],
    },
    "DPM_REPAIR": {
        "code": "DPM_REPAIR",
        "label": "Repair / Maintenance / AMC Contracts (Ch. 9)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "DPMF-11 (Repair/AMC RFP) + DPMF-12 Contract",
        "sanction_forms": "DPMF-5 (SoC · Repair/AMC) + DPMF-8 (SoR) + DPMF-9 + DPMF-24",
        "tender_forms": "DPMF-11 (Repair/Maintenance RFP) + DPMF-10 (PAC if OEM-exclusive)",
        "contract_forms": "DPMF-12 (AMC/Repair Contract) + DPMF-18/19 (Quality/Quantity Claims)",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "DPM 2025 Chapter 9 Repair / Overhaul & Annual Maintenance Contract (AMC) terms",
            "BER (Beyond Economical Repair) threshold & cannibalisation safeguards",
            "SLA uptime penalties & DPMF-18 Quality Claim enforcement",
        ],
        "dynamic_fields": [
            {"key": "sla_uptime", "label": "Target Equipment Uptime / SLA (%)", "placeholder": "e.g. 95% uptime SLA", "default": "95% Operational Availability"},
            {"key": "spares_scope", "label": "Spares Inclusion (Comprehensive / Non-Comp)", "placeholder": "Comprehensive with OEM spares", "default": "Comprehensive AMC"},
        ],
    },
    "DPM_NON_CONSULT": {
        "code": "DPM_NON_CONSULT",
        "label": "Consultancy & Non-Consultancy Services (Ch. 12)",
        "group": "Revenue (DPM 2025)",
        "primary_format": "DPMF-11 + Appendices M/N/O + DPMF-38 Schedules",
        "sanction_forms": "DPMF-5 (Service SoC) + DPMF-38 (Activity Schedules) + DPMF-9 + DPMF-24",
        "tender_forms": "DPMF-11 + Appendix M (EoI) + Appendix N (QCBS) / Appendix O (Outsourcing)",
        "contract_forms": "DPMF-12 (Service Contract) / DPMF-36 or DPMF-37 (Direct/LPC Service) + DPMF-15",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "DPM 2025 Chapter 12 Governance (Consultancy EoI/QCBS & Non-Consultancy Outsourcing)",
            "DPMF-38 Activity & Output Performance Schedules",
            "Appendix N Quality & Cost Based Selection (QCBS) or L1 service evaluation",
        ],
        "dynamic_fields": [
            {"key": "eval_method", "label": "Evaluation Formula (QCBS / L1)", "placeholder": "e.g. QCBS 70:30 or LCS / L1", "default": "QCBS (70% Tech : 30% Fin)"},
            {"key": "service_period", "label": "Service Contract Duration", "placeholder": "e.g. 12 or 24 months", "default": "24 Months"},
        ],
    },
    "FAST_TRACK": {
        "code": "FAST_TRACK",
        "label": "Fast Track (FTP)",
        "group": "Fast Track / Sovereign",
        "primary_format": "Abbreviated FTP RFP",
        "sanction_forms": "Urgent Operational Necessity SoC + Fast-Track AoN",
        "tender_forms": "Abbreviated FTP RFP (Waives Pre-Dispatch Trials)",
        "contract_forms": "Fast-Track Contract + OEM CoC + Expedited Payment",
        "requires_bids": True,
        "max_limit_inr": None,
        "clauses": [
            "Waives pre-dispatch trials in favor of OEM Certificate of Conformance (CoC)",
            "Compressed bid validity (30–45 days) and expedited delivery timelines",
        ],
        "dynamic_fields": [
            {"key": "oem_coc_clause", "label": "OEM CoC Trial Waiver Clause", "placeholder": "OEM Certificate of Conformance accepted in lieu of FET", "default": "Pre-dispatch trials waived -> OEM CoC"},
            {"key": "compressed_validity", "label": "Compressed Bid Validity & Delivery", "placeholder": "e.g. Bid 30d / Delivery 60d", "default": "30d Bid Validity · 60d Delivery"},
        ],
    },
    "G2G": {
        "code": "G2G",
        "label": "Government-to-Government (G2G)",
        "group": "Fast Track / Sovereign",
        "primary_format": "Letter of Request (LoR) & IGA / LoA",
        "sanction_forms": "Cabinet / DAC G2G Sovereign Mandate + FE Sanction",
        "tender_forms": "Diplomatic Letter of Request (LoR) (Replaces commercial RFP)",
        "contract_forms": "Inter-Governmental Agreement (IGA) or US Letter of Offer & Acceptance (LoA)",
        "requires_bids": False,
        "max_limit_inr": None,
        "clauses": [
            "Replaces commercial RFP entirely with diplomatic/sovereign Inter-Governmental Agreements (IGA) or US Letters of Offer and Acceptance (LoA)",
            "Sovereign guarantee, government-to-government escrow/payment schedule, and diplomatic immunity provisions",
        ],
        "dynamic_fields": [
            {"key": "partner_nation", "label": "Partner Government / Agency", "placeholder": "e.g. US FMS / Rosoboronexport / DGA France", "default": "Partner Sovereign Defence Agency"},
            {"key": "lor_iga_ref", "label": "LoR / IGA / LoA Instrument Type", "placeholder": "e.g. US FMS LoA or Bilateral IGA", "default": "Letter of Request (LoR) -> IGA / LoA"},
        ],
    },
}

ADDON_CATEGORIES: dict[str, dict[str, Any]] = {
    "INDIGENISATION": {
        "code": "INDIGENISATION",
        "label": "Indigenisation / Make-in-India Orders",
        "forms": ["DPMF-33 (Auditor IC Certificate)", "DPMF-34 (IC Computation Sheet)"],
        "clauses": [
            "Attach DPMF-33 (Statutory/Cost Auditor Indigenous Content Certificate)",
            "Attach DPMF-34 (BOM-level Indigenous Content Computation Sheet)",
        ],
    },
    "CONSULTANCY": {
        "code": "CONSULTANCY",
        "label": "Consultancy & Outsourcing Services",
        "forms": ["DPMF-11 Appendices M, N & O (EoI & QCBS Evaluation)"],
        "clauses": [
            "Attach DPMF-11 Appendix M (Expression of Interest - EoI)",
            "Attach DPMF-11 Appendices N & O (QCBS Technical + Financial Weighted Scoring)",
        ],
    },
    "REFIT": {
        "code": "REFIT",
        "label": "Ship / Aviation Refits & Overhauls",
        "forms": ["DPMF-39 (Refit RFP)", "DPMF-40 (Refit Contract)", "DPMF-41 (Growth of Work Change Request)"],
        "clauses": [
            "Use DPMF-39 (Refit / Overhaul Work-Package RFP)",
            "Use DPMF-40 (Refit Contract) & DPMF-41 (Growth of Work Change Request Gate)",
        ],
    },
    "ICT_INFOSEC": {
        "code": "ICT_INFOSEC",
        "label": "ICT & Cyber Security Compliance (Ch. 11)",
        "forms": ["Appendix L (InfoSec Guidelines)", "DPMF-46 (OEM/SI Malicious Code Certificate)"],
        "clauses": [
            "Attach Appendix L (ICT Infosec Guidelines · DPM 2025 Ch. 11)",
            "Attach DPMF-46 (Hardware OEM & SI Malicious Code & Patch Certificate)",
        ],
    },
}


def resolve_route_code(route: str | None) -> str:
    """Map either an explicit route_code or human route label cleanly to a canonical route code."""
    if not route:
        return "DPM_OTE"
    ru = route.strip().upper()
    if ru in PROCUREMENT_ROUTES:
        return ru
    for code, spec in PROCUREMENT_ROUTES.items():
        if spec["label"].upper() == ru:
            return code
    if "IDDM" in ru or ("CAPITAL" in ru and "GLOBAL" not in ru):
        return "CAPITAL_IDDM"
    if "GLOBAL" in ru or "MAKE" in ru:
        return "CAPITAL_GLOBAL"
    if "DIRECT" in ru:
        return "DPM_DIRECT"
    if "LPC" in ru or "LOCAL PURCHASE" in ru:
        return "DPM_LPC"
    if "GEM" in ru:
        return "DPM_GEM"
    if "LTE" in ru or "LIMITED" in ru:
        return "DPM_LTE"
    if "STE" in ru or "PAC" in ru or "SINGLE" in ru:
        return "DPM_STE"
    if "RATE" in ru or "RC" in ru.split():
        return "DPM_RC"
    if "EMERGENCY" in ru:
        return "DPM_EP"
    if "FOREIGN" in ru or "IMPORT" in ru:
        return "DPM_FOREIGN"
    if "ICT" in ru or "APPENDIX L" in ru or "DPMF-46" in ru:
        return "DPM_ICT"
    if "REPAIR" in ru or "AMC" in ru or "MAINTENANCE" in ru:
        return "DPM_REPAIR"
    if "NON-CONSULT" in ru or "CONSULTANCY" in ru or "OUTSOURC" in ru:
        return "DPM_NON_CONSULT"
    if "FAST" in ru or "FTP" in ru:
        return "FAST_TRACK"
    if "G2G" in ru or "LOR" in ru or "IGA" in ru or "LOA" in ru:
        return "G2G"
    return "DPM_OTE"


def _step(
    sid: str,
    label: str,
    dpmf: str,
    doc_type: str,
    states: list[str],
    transitions: dict[str, dict[str, str]],
) -> dict[str, Any]:
    return {
        "id": sid,
        "label": label,
        "dpmf": dpmf,
        "stage_name": f"{sid} {label}",
        "doc_type": doc_type,
        "states": states,
        "transitions": transitions,
    }


def _build_std8(
    l1: tuple[str, str, str, str],  # (label, dpmf, action, req_doc)
    l2: tuple[str, str, str, str],
    l3: tuple[str, str, str, str],
    l4: tuple[str, str, str, str],
    l5: tuple[str, str, str, str],
    l6: tuple[str, str, str, str],
    l7: tuple[str, str, str, str],
    l8: tuple[str, str, str, str],
) -> list[dict[str, Any]]:
    """Build a customized 8-stage DPMF/DAP pipeline with route-specific step labels, forms & gate descriptions."""
    s2 = f"02 {l2[0]}"
    s3 = f"03 {l3[0]}"
    s4 = f"04 {l4[0]}"
    s5 = f"05 {l5[0]}"
    s6 = f"06 {l6[0]}"
    s7 = f"07 {l7[0]}"
    s8 = f"08 {l8[0]}"
    return [
        _step("01", l1[0], l1[1], "SOC", ["DRAFT_SOC", "SOC_APPROVED"], {
            "DRAFT_SOC": {"phase": "Phase 1: Initiation", "authority": "1. Line Directorate (Dir Proc)", "next_state": "SPECS_VETTED", "next_stage": s2, "next_holder": "Chairman TEC", "doc_type": "SOC", "approver": "Dir Proc", "action_label": l1[2], "required_doc": l1[3]},
            "SOC_APPROVED": {"phase": "Phase 1: Tech Vetting", "authority": "2. Technical Agency (DGQA/EME)", "next_state": "SPECS_VETTED", "next_stage": s2, "next_holder": "Chairman TEC", "doc_type": "QRS", "approver": "Chairman TEC", "action_label": l1[2], "required_doc": l1[3]},
        }),
        _step("02", l2[0], l2[1], "AON", ["SPECS_VETTED", "FIN_VETTING", "OBSERVATION"], {
            "SPECS_VETTED": {"phase": "Phase 1: Fund & Finance", "authority": "3. IFA & Budget Branch", "next_state": "FIN_VETTING", "next_stage": s2, "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Issue Fund Availability Cert (DPMF 9) & Route to IFA", "required_doc": l2[3]},
            "FIN_VETTING": {"phase": "Phase 1: IFA Concurrence", "authority": "3. IFA (Mandatory Gate)", "next_state": "SANCTIONED", "next_stage": s2, "next_holder": "CFA", "doc_type": "IFA_CONCURRENCE", "approver": "IFA", "action_label": "Sign IFA Concurrence Note -> Forward to CFA", "required_doc": l2[3]},
            "OBSERVATION": {"phase": "Phase 1: Query Reply", "authority": "1. Line Directorate (Dir Proc)", "next_state": "FIN_VETTING", "next_stage": s2, "next_holder": "IFA", "doc_type": "IFA_CONCURRENCE", "approver": "Dir Proc", "action_label": "Resolve IFA Query & Resubmit", "required_doc": l2[3]},
        }),
        _step("03", l3[0], l3[1], "RFP", ["SANCTIONED", "RFP_ISSUED"], {
            "SANCTIONED": {"phase": "Phase 1 -> Phase 2", "authority": "4. CFA (AoN / EAS Sanction)", "next_state": "RFP_ISSUED", "next_stage": s3, "next_holder": "Dir Proc", "doc_type": "AON", "approver": "CFA", "action_label": l2[2], "required_doc": l2[3]},
            "RFP_ISSUED": {"phase": "Phase 2: Tendering", "authority": "1. Line Directorate (Tender Opening)", "next_state": "BIDS_RECEIVED", "next_stage": s3, "next_holder": "Dir Proc", "doc_type": "RFP", "approver": "Dir Proc", "action_label": l3[2], "required_doc": l3[3]},
        }),
        _step("04", l4[0], l4[1], "TEC_REPORT", ["BIDS_RECEIVED", "TECH_EVAL"], {
            "BIDS_RECEIVED": {"phase": "Phase 2: Tech Eval", "authority": "2. Technical Agency (TEC + DGQA)", "next_state": "TECH_EVAL", "next_stage": s4, "next_holder": "CFA", "doc_type": "TEC_REPORT", "approver": "Chairman TEC", "action_label": l4[2], "required_doc": l4[3]},
            "TECH_EVAL": {"phase": "Phase 2: TEC Approval", "authority": "4. CFA (Unlocks Price Bids)", "next_state": "TEC_APPROVED", "next_stage": s5, "next_holder": "CFA", "doc_type": "CST", "approver": "CFA", "action_label": "CFA Approve TEC Report & Unlock Price Bids", "required_doc": l4[3]},
        }),
        _step("05", l5[0], l5[1], "CNC_MINUTES", ["TEC_APPROVED", "PRICE_OPEN"], {
            "TEC_APPROVED": {"phase": "Phase 2: Commercial CNC", "authority": "3. CNC + IFA Rep", "next_state": "CNC", "next_stage": s5, "next_holder": "CFA", "doc_type": "CNC_MINUTES", "approver": "IFA", "action_label": l5[2], "required_doc": l5[3]},
            "PRICE_OPEN": {"phase": "Phase 2: Award Sanction", "authority": "4. CFA (Final Award)", "next_state": "AWARD_SANCTIONED", "next_stage": s5, "next_holder": "Dir Proc", "doc_type": "SANCTION_ORDER", "approver": "CFA", "action_label": "Grant Final Award Sanction (CFA)", "required_doc": l5[3]},
        }),
        _step("06", l6[0], l6[1], "SUPPLY_ORDER", ["CNC", "AWARD_SANCTIONED"], {
            "CNC": {"phase": "Phase 2 -> Phase 3", "authority": "4. CFA + Contract Cell", "next_state": "CONTRACTED", "next_stage": s6, "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": l6[2], "required_doc": l6[3]},
            "AWARD_SANCTIONED": {"phase": "Phase 3: Contracting", "authority": "1. Contract Operating Officer", "next_state": "CONTRACTED", "next_stage": s6, "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "Dir Proc", "action_label": l6[2], "required_doc": l6[3]},
        }),
        _step("07", l7[0], l7[1], "INSPECTION_NOTE", ["CONTRACTED", "INSPECTED"], {
            "CONTRACTED": {"phase": "Phase 3: QA / Inspection", "authority": "2. Technical Agency (DGQA QAO)", "next_state": "INSPECTED", "next_stage": s7, "next_holder": "Dir Proc", "doc_type": "INSPECTION_NOTE", "approver": "Chairman TEC", "action_label": l7[2], "required_doc": l7[3]},
            "INSPECTED": {"phase": "Phase 3: Depot Receipt", "authority": "1. Depot Receipt Board / CO", "next_state": "RECEIVED", "next_stage": s7, "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Verify Stores Receipt & Sign CRV", "required_doc": "CRV / CRIV with Stock Ledger Entry"},
        }),
        _step("08", l8[0], l8[1], "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "Phase 3: Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": s8, "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": l8[2], "required_doc": l8[3]},
            "BILLED": {"phase": "Phase 3: PCDA Audit", "authority": "3. PCDA (Defence Accounts)", "next_state": "PAID", "next_stage": s8, "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "PCDA Final Audit & Release Payment", "required_doc": l8[3]},
            "PAID": {"phase": "Completed", "authority": "3. PCDA / Contract Cell", "next_state": "PAID", "next_stage": s8, "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "Case Closed (Paid via PCDA)", "required_doc": "Payment Closure Record"},
        }),
    ]


ROUTE_PIPELINES: dict[str, list[dict[str, Any]]] = {
    "DPM_DIRECT": [
        _step("01", "DPMF 1 Cert", "DPMF 1", "SANCTION_ORDER", ["DRAFT_SOC"], {
            "DRAFT_SOC": {"phase": "Direct Purchase (Para 2.4.1)", "authority": "1. Buyer / CO (<= Rs. 50k)", "next_state": "SANCTIONED", "next_stage": "02 Direct Order", "next_holder": "CFA", "doc_type": "SANCTION_ORDER", "approver": "Dir Proc", "action_label": "Sign DPMF 1 Certificate for Purchase Without Quotation", "required_doc": "DPMF 1 (Quality & Reasonable Price Cert)"},
        }),
        _step("02", "Direct Order", "Cash Memo", "SUPPLY_ORDER", ["SANCTIONED"], {
            "SANCTIONED": {"phase": "Direct Purchase (No RFP)", "authority": "4. CFA / Buyer", "next_state": "CONTRACTED", "next_stage": "03 CRV Receipt", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Place Direct Purchase Order / Cash Memo (No RFP/TEC)", "required_doc": "DPMF 1 + Direct Bill / Cash Memo"},
        }),
        _step("03", "CRV Receipt", "CRV", "CRV", ["CONTRACTED"], {
            "CONTRACTED": {"phase": "Receipt & Stock Entry", "authority": "1. Depot / Unit Storekeeper", "next_state": "RECEIVED", "next_stage": "04 Payment", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Certify Receipt (CRV) & Ledger Folio", "required_doc": "CRV / Delivery Receipt"},
        }),
        _step("04", "Payment", "Bill / PCDA", "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": "04 Payment", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Forward Cash Memo & Contingent Bill to PCDA", "required_doc": "Cash Memo + DPMF 1 + CRV"},
            "BILLED": {"phase": "Settlement", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "04 Payment", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "Release Direct Purchase Payment", "required_doc": "Audited Voucher & Payment Advice"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "04 Payment", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "Case Closed (Paid)", "required_doc": "Payment Closure Record"},
        }),
    ],
    "DPM_LPC": [
        _step("01", "Spot Survey", "Market Survey", "SOC", ["DRAFT_SOC"], {
            "DRAFT_SOC": {"phase": "LPC Initiation (Para 2.4.2)", "authority": "1. Line Directorate (Dir Proc)", "next_state": "SANCTIONED", "next_stage": "02 DPMF 2 / SO", "next_holder": "CFA", "doc_type": "SOC", "approver": "Dir Proc", "action_label": "Convene 3-Member LPC & Ascertain Spot Market Quotes", "required_doc": "Spot Quotes Market Survey (<= Rs. 5 Lakh)"},
        }),
        _step("02", "DPMF 2 / SO", "DPMF 2 + 13", "SANCTION_ORDER", ["SANCTIONED"], {
            "SANCTIONED": {"phase": "LPC Sanction (No RFP)", "authority": "4. CFA + 3-Member LPC", "next_state": "CONTRACTED", "next_stage": "03 CRV Receipt", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Sign DPMF 2 LPC Certificate & Place DPMF 13 Local Supply Order", "required_doc": "DPMF 2 Joint LPC Cert + DPMF 13 SO"},
        }),
        _step("03", "CRV Receipt", "CRV", "CRV", ["CONTRACTED"], {
            "CONTRACTED": {"phase": "Receipt Check", "authority": "1. Receipt Board / CO", "next_state": "RECEIVED", "next_stage": "04 Bill Vetting", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Verify Delivered Stores & Sign CRV", "required_doc": "CRV + DPMF 2 Check"},
        }),
        _step("04", "Bill Vetting", "DPMF 2 + Bill", "CONTINGENT_BILL", ["RECEIVED"], {
            "RECEIVED": {"phase": "Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": "05 Payment", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Countersign Contingent Bill & Forward to PCDA", "required_doc": "Contingent Bill + Invoice + DPMF 2 + CRV"},
        }),
        _step("05", "Payment", "PCDA", "CONTINGENT_BILL", ["BILLED", "PAID"], {
            "BILLED": {"phase": "PCDA Audit", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "05 Payment", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "PCDA Audit & Release LPC Payment", "required_doc": "Audited Contingent Bill"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "05 Payment", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "Case Closed (Paid)", "required_doc": "Payment Closure Record"},
        }),
    ],
    "G2G": [
        _step("01", "SoC & LoR", "LoR", "SOC", ["DRAFT_SOC"], {
            "DRAFT_SOC": {"phase": "Sovereign Initiation", "authority": "1. Line Directorate (Dir Proc)", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "SOC", "approver": "Dir Proc", "action_label": "Approve Sovereign LoR Proposal & Forward to IFA", "required_doc": "SoC + Diplomatic Letter of Request (LoR)"},
        }),
        _step("02", "IFA / AoN", "DPMF 9 + AoN", "IFA_CONCURRENCE", ["SPECS_VETTED", "FIN_VETTING", "OBSERVATION"], {
            "SPECS_VETTED": {"phase": "Sovereign Finance", "authority": "3. IFA", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Verify FE Fund Availability (DPMF 9)", "required_doc": "FE BAC / DPMF 9 + LoR"},
            "FIN_VETTING": {"phase": "Sovereign Finance", "authority": "3. IFA (Mandatory Gate)", "next_state": "SANCTIONED", "next_stage": "03 IGA / LoA", "next_holder": "CFA", "doc_type": "IFA_CONCURRENCE", "approver": "IFA", "action_label": "Concur Sovereign G2G Case -> Forward to CFA", "required_doc": "IFA Concurrence + FE Fund Cert"},
            "OBSERVATION": {"phase": "Query Reply", "authority": "1. Line Directorate", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "IFA_CONCURRENCE", "approver": "Dir Proc", "action_label": "Resolve IFA Query & Resubmit", "required_doc": "Query Reply"},
        }),
        _step("03", "IGA / LoA", "IGA / LoA", "SUPPLY_ORDER", ["SANCTIONED"], {
            "SANCTIONED": {"phase": "Sovereign Agreement (No RFP/TEC)", "authority": "4. CFA / MoD Sovereign Authority", "next_state": "CONTRACTED", "next_stage": "04 CRV Receipt", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Execute Sovereign IGA / FMS LoA (Replaces RFP/TEC/CNC)", "required_doc": "Signed Inter-Governmental Agreement / LoA"},
        }),
        _step("04", "CRV Receipt", "CRV", "CRV", ["CONTRACTED", "INSPECTED"], {
            "CONTRACTED": {"phase": "Sovereign Receipt", "authority": "1. Depot Receipt Board", "next_state": "RECEIVED", "next_stage": "05 Settlement", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Record Sovereign Consignment Receipt (CRV)", "required_doc": "Sovereign Delivery / CRV"},
            "INSPECTED": {"phase": "Sovereign Receipt", "authority": "1. Depot Receipt Board", "next_state": "RECEIVED", "next_stage": "05 Settlement", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Record Sovereign Receipt (CRV)", "required_doc": "CRV"},
        }),
        _step("05", "Settlement", "FE Escrow", "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "G2G Settlement", "authority": "3. IFA / Sovereign Desk", "next_state": "BILLED", "next_stage": "05 Settlement", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Forward Sovereign Escrow Invoice to PCDA", "required_doc": "LoA / IGA Invoice + CRV"},
            "BILLED": {"phase": "PCDA FE Remittance", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "05 Settlement", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "Release Sovereign Escrow Settlement", "required_doc": "Remittance Advice"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "05 Settlement", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "G2G Case Closed", "required_doc": "Settlement Closure Record"},
        }),
    ],
    "DPM_EP": [
        _step("01", "DPMF 6 SoC", "DPMF 6 + 9", "SOC", ["DRAFT_SOC"], {
            "DRAFT_SOC": {"phase": "Emergency Initiation", "authority": "1. Line Directorate (Dir Proc)", "next_state": "FIN_VETTING", "next_stage": "02 Fast Sanction", "next_holder": "IFA", "doc_type": "SOC", "approver": "Dir Proc", "action_label": "Issue Simplified SoC (DPMF 6) & Op Urgency Cert", "required_doc": "DPMF 6 Simplified SoC + DPMF 9 Fund Cert"},
        }),
        _step("02", "Fast Sanction", "DPMF 24", "AON", ["SPECS_VETTED", "FIN_VETTING", "OBSERVATION", "SANCTIONED"], {
            "SPECS_VETTED": {"phase": "Compressed Finance", "authority": "3. IFA", "next_state": "FIN_VETTING", "next_stage": "02 Fast Sanction", "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Fast-Track Fund Check (DPMF 9)", "required_doc": "DPMF 9 + DPMF 6"},
            "FIN_VETTING": {"phase": "Compressed IFA", "authority": "3. IFA", "next_state": "SANCTIONED", "next_stage": "02 Fast Sanction", "next_holder": "CFA", "doc_type": "IFA_CONCURRENCE", "approver": "IFA", "action_label": "Sign Expedited IFA Concurrence", "required_doc": "IFA Concurrence (EP)"},
            "OBSERVATION": {"phase": "Query Reply", "authority": "1. Line Directorate", "next_state": "FIN_VETTING", "next_stage": "02 Fast Sanction", "next_holder": "IFA", "doc_type": "IFA_CONCURRENCE", "approver": "Dir Proc", "action_label": "Resolve Query & Resubmit to IFA", "required_doc": "Query Reply"},
            "SANCTIONED": {"phase": "Compressed CFA AoN", "authority": "4. CFA (EP AoN)", "next_state": "RFP_ISSUED", "next_stage": "03 Abbr. RFP", "next_holder": "Dir Proc", "doc_type": "AON", "approver": "CFA", "action_label": "Grant Compressed CFA AoN & Issue Abbreviated LTE/STE RFP", "required_doc": "DPMF 24 EAS + Abbreviated DPMF 11"},
        }),
        _step("03", "Abbr. RFP", "Abbr. DPMF 11", "RFP", ["RFP_ISSUED", "BIDS_RECEIVED", "TECH_EVAL", "TEC_APPROVED", "CNC"], {
            "RFP_ISSUED": {"phase": "Expedited Tendering", "authority": "1. Line Directorate + CNC", "next_state": "TEC_APPROVED", "next_stage": "04 Expedited SO", "next_holder": "CFA", "doc_type": "CST", "approver": "Dir Proc", "action_label": "Evaluate Shortlisted EP Quotes & Forward to CFA", "required_doc": "Abbreviated RFP + Spot/EP Vendor Quotes"},
            "BIDS_RECEIVED": {"phase": "Expedited Eval", "authority": "2. TEC / CNC", "next_state": "TEC_APPROVED", "next_stage": "04 Expedited SO", "next_holder": "CFA", "doc_type": "CST", "approver": "Dir Proc", "action_label": "Conclude Fast EP Quote Check", "required_doc": "EP Quote Matrix"},
            "TECH_EVAL": {"phase": "Expedited Eval", "authority": "4. CFA", "next_state": "TEC_APPROVED", "next_stage": "04 Expedited SO", "next_holder": "CFA", "doc_type": "CST", "approver": "CFA", "action_label": "Unlock EP Commercial Quote", "required_doc": "EP CST"},
            "TEC_APPROVED": {"phase": "Expedited Award", "authority": "4. CFA", "next_state": "CONTRACTED", "next_stage": "04 Expedited SO", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Approve EP Award & Issue Supply Order (DPMF 13)", "required_doc": "DPMF 13 Supply Order + DPMF 24 EAS"},
            "CNC": {"phase": "Expedited Award", "authority": "4. CFA", "next_state": "CONTRACTED", "next_stage": "04 Expedited SO", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Issue EP Supply Order", "required_doc": "DPMF 13 Supply Order"},
        }),
        _step("04", "Expedited SO", "DPMF 13 / 12", "SUPPLY_ORDER", ["CONTRACTED", "INSPECTED"], {
            "CONTRACTED": {"phase": "Expedited Delivery", "authority": "1. Depot Receipt Board", "next_state": "RECEIVED", "next_stage": "05 CRV & Pay", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Accept Expedited Delivery & Sign CRV", "required_doc": "CRV + OEM Test Cert"},
            "INSPECTED": {"phase": "Expedited Receipt", "authority": "1. Depot Receipt Board", "next_state": "RECEIVED", "next_stage": "05 CRV & Pay", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Sign CRV", "required_doc": "CRV"},
        }),
        _step("05", "CRV & Pay", "PCDA", "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "EP Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": "05 CRV & Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Countersign EP Bill & Forward to PCDA", "required_doc": "Invoice + CRV + DPMF 13"},
            "BILLED": {"phase": "EP Settlement", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "05 CRV & Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "PCDA Release EP Payment", "required_doc": "Audited EP Payment Advice"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "05 CRV & Pay", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "EP Case Closed", "required_doc": "Payment Closure"},
        }),
    ],
    "DPM_GEM": [
        _step("01", "SoC & SoR", "DPMF 5/8/9", "SOC", ["DRAFT_SOC", "SOC_APPROVED", "SPECS_VETTED"], {
            "DRAFT_SOC": {"phase": "GeM Prep", "authority": "1. Line Directorate (Dir Proc)", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "SOC", "approver": "Dir Proc", "action_label": "Approve GeM SoC/SoR (DPMF 5/8) & Fund Cert (DPMF 9)", "required_doc": "DPMF 5/6 + DPMF 8 SoR + DPMF 9 Fund Cert"},
            "SOC_APPROVED": {"phase": "GeM Prep", "authority": "3. IFA", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Forward GeM Fund Check to IFA", "required_doc": "DPMF 9 Fund Cert"},
            "SPECS_VETTED": {"phase": "GeM Finance", "authority": "3. IFA", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Route GeM ATC Proposal to IFA", "required_doc": "DPMF 9 + Draft GeM ATC"},
        }),
        _step("02", "IFA / AoN", "DPMF 24", "AON", ["FIN_VETTING", "OBSERVATION", "SANCTIONED"], {
            "FIN_VETTING": {"phase": "IFA Concurrence", "authority": "3. IFA", "next_state": "SANCTIONED", "next_stage": "02 IFA / AoN", "next_holder": "CFA", "doc_type": "IFA_CONCURRENCE", "approver": "IFA", "action_label": "Sign IFA Concurrence for GeM Bid -> Forward to CFA", "required_doc": "IFA Concurrence Note"},
            "OBSERVATION": {"phase": "Query Reply", "authority": "1. Dir Proc", "next_state": "FIN_VETTING", "next_stage": "02 IFA / AoN", "next_holder": "IFA", "doc_type": "IFA_CONCURRENCE", "approver": "Dir Proc", "action_label": "Resolve Query & Resubmit to IFA", "required_doc": "Query Reply"},
            "SANCTIONED": {"phase": "CFA Sanction", "authority": "4. CFA", "next_state": "RFP_ISSUED", "next_stage": "03 GeM Bid/ATC", "next_holder": "Dir Proc", "doc_type": "AON", "approver": "CFA", "action_label": "Grant EAS (DPMF 24) & Publish GeM Bid / ATC", "required_doc": "DPMF 24 EAS + GeM ATC (DPMF 11)"},
        }),
        _step("03", "GeM Bid/ATC", "GeM + 11", "RFP", ["RFP_ISSUED", "BIDS_RECEIVED"], {
            "RFP_ISSUED": {"phase": "GeM Portal Bidding", "authority": "1. Line Directorate (GeM Buyer)", "next_state": "TECH_EVAL", "next_stage": "04 GeM L1/TEC", "next_holder": "Chairman TEC", "doc_type": "RFP", "approver": "Dir Proc", "action_label": "Close GeM Portal Bid Window & Run GeM Technical Check", "required_doc": "GeM Portal Bid / ATC + Vendor Offers"},
            "BIDS_RECEIVED": {"phase": "GeM Tech Eval", "authority": "2. TEC", "next_state": "TECH_EVAL", "next_stage": "04 GeM L1/TEC", "next_holder": "CFA", "doc_type": "TEC_REPORT", "approver": "Chairman TEC", "action_label": "Complete GeM TEC Matrix (DPMF 23)", "required_doc": "DPMF 23 TEC Matrix"},
        }),
        _step("04", "GeM L1/TEC", "DPMF 23/25", "TEC_REPORT", ["TECH_EVAL", "TEC_APPROVED", "CNC"], {
            "TECH_EVAL": {"phase": "GeM L1 Unlock", "authority": "4. CFA", "next_state": "TEC_APPROVED", "next_stage": "04 GeM L1/TEC", "next_holder": "CFA", "doc_type": "CST", "approver": "CFA", "action_label": "Approve GeM TEC & Auto-Run GeM L1 Price Comparison", "required_doc": "GeM L1 Sheet + TEC Approval"},
            "TEC_APPROVED": {"phase": "GeM Auto-Contract", "authority": "4. CFA / GeM Buyer", "next_state": "CONTRACTED", "next_stage": "05 GeM Order", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Generate GeM Auto-Contract & DPMF 13 Supply Order", "required_doc": "GeM Contract + DPMF 13 SO"},
            "CNC": {"phase": "GeM Auto-Contract", "authority": "4. CFA", "next_state": "CONTRACTED", "next_stage": "05 GeM Order", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Place GeM Contract & DPMF 13 SO", "required_doc": "GeM Contract + DPMF 13"},
        }),
        _step("05", "GeM Order", "GeM + 13", "SUPPLY_ORDER", ["CONTRACTED", "INSPECTED"], {
            "CONTRACTED": {"phase": "Consignee Receipt (CRAC)", "authority": "1. Consignee / Depot", "next_state": "RECEIVED", "next_stage": "06 CRAC & Pay", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Issue GeM Consignee Receipt (CRAC) & Stock CRV", "required_doc": "GeM CRAC + CRV"},
            "INSPECTED": {"phase": "Consignee Receipt", "authority": "1. Consignee / Depot", "next_state": "RECEIVED", "next_stage": "06 CRAC & Pay", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Issue GeM CRAC & CRV", "required_doc": "GeM CRAC + CRV"},
        }),
        _step("06", "CRAC & Pay", "GeM / PCDA", "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "GeM Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": "06 CRAC & Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Submit GeM Bill & CRAC to PCDA/PFMS", "required_doc": "GeM CRAC + Invoice + Bill"},
            "BILLED": {"phase": "GeM Settlement", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "06 CRAC & Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "Authorize GeM / PCDA Online Payment", "required_doc": "PFMS / RTGS Payment Advice"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "06 CRAC & Pay", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "GeM Case Closed", "required_doc": "Payment Closure Record"},
        }),
    ],
    "DPM_STE": [
        _step("01", "SoC + PAC", "DPMF 10 + 5", "SOC", ["DRAFT_SOC", "SPECS_VETTED"], {
            "DRAFT_SOC": {"phase": "PAC Initiation", "authority": "1. Line Directorate (Dir Proc)", "next_state": "FIN_VETTING", "next_stage": "02 IFA/CFA PAC", "next_holder": "IFA", "doc_type": "SOC", "approver": "Dir Proc", "action_label": "Initiate SoC with DPMF 10 Proprietary Article Certificate", "required_doc": "DPMF 10 PAC + DPMF 5/6 SoC + DPMF 9 Fund Cert"},
            "SPECS_VETTED": {"phase": "PAC Finance", "authority": "3. IFA", "next_state": "FIN_VETTING", "next_stage": "02 IFA/CFA PAC", "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Route PAC & DPMF 9 Fund Cert to IFA", "required_doc": "DPMF 10 PAC + DPMF 9"},
        }),
        _step("02", "IFA/CFA PAC", "DPMF 10 + 24", "AON", ["FIN_VETTING", "OBSERVATION", "SANCTIONED"], {
            "FIN_VETTING": {"phase": "IFA PAC Scrutiny", "authority": "3. IFA (Para 5.8.7)", "next_state": "SANCTIONED", "next_stage": "02 IFA/CFA PAC", "next_holder": "CFA", "doc_type": "IFA_CONCURRENCE", "approver": "IFA", "action_label": "Concur DPMF 10 PAC Justification -> Forward to CFA", "required_doc": "IFA Concurrence on PAC"},
            "OBSERVATION": {"phase": "Query Reply", "authority": "1. Dir Proc", "next_state": "FIN_VETTING", "next_stage": "02 IFA/CFA PAC", "next_holder": "IFA", "doc_type": "IFA_CONCURRENCE", "approver": "Dir Proc", "action_label": "Resolve PAC Query & Resubmit to IFA", "required_doc": "PAC Query Reply"},
            "SANCTIONED": {"phase": "CFA PAC & AoN", "authority": "4. CFA", "next_state": "RFP_ISSUED", "next_stage": "03 Single RFP", "next_holder": "Dir Proc", "doc_type": "AON", "approver": "CFA", "action_label": "Sign DPMF 10 PAC & Issue Single-Vendor RFP (DPMF 11 + DPMF 4)", "required_doc": "Signed DPMF 10 PAC + Single RFP (DPMF 11)"},
        }),
        _step("03", "Single RFP", "DPMF 11 + 4", "RFP", ["RFP_ISSUED", "BIDS_RECEIVED"], {
            "RFP_ISSUED": {"phase": "OEM Offer Receipt", "authority": "1. Line Directorate + OEM", "next_state": "TEC_APPROVED", "next_stage": "04 Price Check", "next_holder": "IFA", "doc_type": "RFP", "approver": "Dir Proc", "action_label": "Verify Single OEM Bid & DPMF 4 Production Status", "required_doc": "Single OEM Quote + DPMF 4 Store Details"},
            "BIDS_RECEIVED": {"phase": "OEM Technical Check", "authority": "2. TEC / User", "next_state": "TEC_APPROVED", "next_stage": "04 Price Check", "next_holder": "IFA", "doc_type": "TEC_REPORT", "approver": "Chairman TEC", "action_label": "Confirm OEM Compliance & Forward to CNC", "required_doc": "OEM Technical Compliance Note"},
        }),
        _step("04", "Price Check", "DPMF 25 / LPP", "CNC_MINUTES", ["TECH_EVAL", "TEC_APPROVED", "CNC"], {
            "TECH_EVAL": {"phase": "Price Unlock", "authority": "4. CFA", "next_state": "TEC_APPROVED", "next_stage": "04 Price Check", "next_holder": "IFA", "doc_type": "CST", "approver": "CFA", "action_label": "Open OEM Commercial Offer", "required_doc": "OEM Price Bid"},
            "TEC_APPROVED": {"phase": "Price Reasonability", "authority": "3. CNC + IFA Rep", "next_state": "CNC", "next_stage": "04 Price Check", "next_holder": "CFA", "doc_type": "CNC_MINUTES", "approver": "IFA", "action_label": "Sign Price Reasonability Sheet (DPMF 25 vs OEM/LPP)", "required_doc": "DPMF 25 Cost Analysis + Reasonability Cert"},
            "CNC": {"phase": "CFA Award", "authority": "4. CFA", "next_state": "CONTRACTED", "next_stage": "05 SO + PBG", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Sanction Single-Vendor Award & Sign SO/Contract + PBG", "required_doc": "DPMF 12/13 Contract + DPMF 15 PBG"},
        }),
        _step("05", "SO + PBG", "DPMF 12/13/15", "SUPPLY_ORDER", ["CONTRACTED", "INSPECTED"], {
            "CONTRACTED": {"phase": "OEM QA Inspection", "authority": "2. DGQA / OEM", "next_state": "INSPECTED", "next_stage": "06 QA & Pay", "next_holder": "Dir Proc", "doc_type": "INSPECTION_NOTE", "approver": "Chairman TEC", "action_label": "Verify OEM Dispatch Quality & Issue I-Note", "required_doc": "I-Note / OEM Conformance"},
            "INSPECTED": {"phase": "Depot Receipt", "authority": "1. Depot Receipt Board", "next_state": "RECEIVED", "next_stage": "06 QA & Pay", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Verify Receipt & Sign CRV", "required_doc": "CRV / CRIV"},
        }),
        _step("06", "QA & Pay", "CRV / PCDA", "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "STE Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": "06 QA & Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Forward OEM Invoice, PAC Ref & CRV to PCDA", "required_doc": "Invoice + CRV + DPMF 10 Ref"},
            "BILLED": {"phase": "PCDA Audit", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "06 QA & Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "PCDA Release OEM Payment", "required_doc": "Audited Payment Voucher"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "06 QA & Pay", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "STE Case Closed", "required_doc": "Payment Closure Record"},
        }),
    ],
    "FAST_TRACK": [
        _step("01", "FTP SoC", "DPMF 6 + 8", "SOC", ["DRAFT_SOC", "SPECS_VETTED"], {
            "DRAFT_SOC": {"phase": "Fast-Track Initiation", "authority": "1. Line Directorate", "next_state": "FIN_VETTING", "next_stage": "02 FTP AoN", "next_holder": "IFA", "doc_type": "SOC", "approver": "Dir Proc", "action_label": "Approve Urgent FTP SoC & Operational Necessity", "required_doc": "Urgent Op Necessity SoC + SoR (DPMF 8)"},
            "SPECS_VETTED": {"phase": "FTP Finance", "authority": "3. IFA", "next_state": "FIN_VETTING", "next_stage": "02 FTP AoN", "next_holder": "IFA", "doc_type": "BAC", "approver": "IFA", "action_label": "Route FTP Fund Check to IFA", "required_doc": "DPMF 9 Fund Cert"},
        }),
        _step("02", "FTP AoN", "Fast AoN", "AON", ["FIN_VETTING", "OBSERVATION", "SANCTIONED"], {
            "FIN_VETTING": {"phase": "FTP Concurrence", "authority": "3. IFA", "next_state": "SANCTIONED", "next_stage": "02 FTP AoN", "next_holder": "CFA", "doc_type": "IFA_CONCURRENCE", "approver": "IFA", "action_label": "Fast-Track IFA Concurrence -> Forward to CFA", "required_doc": "IFA Concurrence (FTP)"},
            "OBSERVATION": {"phase": "Query Reply", "authority": "1. Dir Proc", "next_state": "FIN_VETTING", "next_stage": "02 FTP AoN", "next_holder": "IFA", "doc_type": "IFA_CONCURRENCE", "approver": "Dir Proc", "action_label": "Resolve Query", "required_doc": "Query Reply"},
            "SANCTIONED": {"phase": "FTP CFA AoN", "authority": "4. CFA", "next_state": "RFP_ISSUED", "next_stage": "03 Abbr. RFP", "next_holder": "Dir Proc", "doc_type": "AON", "approver": "CFA", "action_label": "Sign FTP AoN & Issue Abbreviated RFP (30d Validity)", "required_doc": "FTP AoN + Abbreviated FTP RFP"},
        }),
        _step("03", "Abbr. RFP", "Abbr. RFP", "RFP", ["RFP_ISSUED", "BIDS_RECEIVED"], {
            "RFP_ISSUED": {"phase": "Compressed Bidding", "authority": "1. Line Directorate", "next_state": "TECH_EVAL", "next_stage": "04 Fast CNC", "next_holder": "CFA", "doc_type": "RFP", "approver": "Dir Proc", "action_label": "Open Compressed FTP Bids (Pre-Dispatch Trials Waived)", "required_doc": "Abbreviated RFP + Vendor Offers"},
            "BIDS_RECEIVED": {"phase": "Compressed TEC", "authority": "2. TEC", "next_state": "TECH_EVAL", "next_stage": "04 Fast CNC", "next_holder": "CFA", "doc_type": "TEC_REPORT", "approver": "Chairman TEC", "action_label": "Complete Paper TEC Check (OEM CoC Accepted)", "required_doc": "Compressed TEC Report"},
        }),
        _step("04", "Fast CNC", "CST / CNC", "CNC_MINUTES", ["TECH_EVAL", "TEC_APPROVED", "CNC"], {
            "TECH_EVAL": {"phase": "Price Unlock", "authority": "4. CFA", "next_state": "TEC_APPROVED", "next_stage": "04 Fast CNC", "next_holder": "IFA", "doc_type": "CST", "approver": "CFA", "action_label": "Approve FTP TEC & Unlock Price Bids", "required_doc": "FTP CST"},
            "TEC_APPROVED": {"phase": "Fast CNC", "authority": "3. CNC + IFA", "next_state": "CNC", "next_stage": "04 Fast CNC", "next_holder": "CFA", "doc_type": "CNC_MINUTES", "approver": "IFA", "action_label": "Sign Compressed CNC Minutes -> Forward to CFA", "required_doc": "FTP CNC Minutes"},
            "CNC": {"phase": "FTP Award", "authority": "4. CFA", "next_state": "CONTRACTED", "next_stage": "05 FTP Order", "next_holder": "Dir Proc", "doc_type": "SUPPLY_ORDER", "approver": "CFA", "action_label": "Sign Fast-Track Contract / Supply Order", "required_doc": "FTP Contract + OEM CoC Clause"},
        }),
        _step("05", "FTP Order", "FTP Contract", "SUPPLY_ORDER", ["CONTRACTED"], {
            "CONTRACTED": {"phase": "OEM CoC (Trials Waived)", "authority": "1. Depot Receipt + OEM CoC", "next_state": "RECEIVED", "next_stage": "06 OEM CoC/Pay", "next_holder": "Dir Proc", "doc_type": "CRV", "approver": "Dir Proc", "action_label": "Accept OEM Certificate of Conformance (Trials Waived) & Sign CRV", "required_doc": "OEM CoC (Pre-Dispatch Waived) + CRV"},
        }),
        _step("06", "OEM CoC/Pay", "CoC + PCDA", "CONTINGENT_BILL", ["RECEIVED", "BILLED", "PAID"], {
            "RECEIVED": {"phase": "Expedited Billing", "authority": "3. Consignee / IFA", "next_state": "BILLED", "next_stage": "06 OEM CoC/Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "Dir Proc", "action_label": "Submit Contingent Bill + OEM CoC + CRV to PCDA", "required_doc": "Invoice + OEM CoC + CRV"},
            "BILLED": {"phase": "FTP Settlement", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "06 OEM CoC/Pay", "next_holder": "IFA", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "PCDA Release Fast-Track Payment", "required_doc": "Audited Payment Voucher"},
            "PAID": {"phase": "Completed", "authority": "3. PCDA", "next_state": "PAID", "next_stage": "06 OEM CoC/Pay", "next_holder": "Dir Proc", "doc_type": "CONTINGENT_BILL", "approver": "IFA", "action_label": "FTP Case Closed", "required_doc": "Payment Closure Record"},
        }),
    ],
    "DPM_OTE": _build_std8(
        ("SoC (DPMF 5)", "DPMF 5/7/8", "Approve DPMF 5 SoC & Forward SoR (DPMF 8) for Vetting", "DPMF 5 SoC + DPMF 7 Cost Est + DPMF 8 SoR"),
        ("AoN / IFA", "DPMF 9 + 24", "Sign AoN / EAS (DPMF 24) & Publish Open Tender", "DPMF 9 Fund Cert + IFA Concurrence + DPMF 24 EAS"),
        ("OTE RFP + IP", "DPMF 11 + 14", "Open Sealed OTE Bids & Record Bid Opening Sheet", "DPMF 11 Master RFP + DPMF 14 Integrity Pact (> Rs. 5 Cr)"),
        ("TEC (DPMF 23)", "DPMF 23", "Complete TEC Report (DPMF 23) & Forward to CFA", "DPMF 23 TEC Matrix (QR Compliance Check)"),
        ("CNC (DPMF 25)", "DPMF 25", "Conclude CNC & Sign Cost Analysis / Reasonability (IFA)", "CST + DPMF 25 Cost Analysis + CNC Minutes"),
        ("SO / PBG", "DPMF 12/13/15", "Sign Supply Order / Contract & Verify Bank PBG (DPMF 15)", "DPMF 12/13 Supply Order + DPMF 15 PBG (3-5%)"),
        ("I-Note / CRV", "I-Note + CRV", "DGQA Factory Inspection (I-Note) & Depot CRV", "DGQA I-Note + Depot CRV"),
        ("Payment", "PCDA + Bill", "Countersign Contingent Bill & Release PCDA Payment", "Tax Invoice + I-Note + CRV + PCDA Voucher"),
    ),
    "DPM_LTE": _build_std8(
        ("SoC + DPMF 3", "DPMF 5/6 + 3", "Approve LTE SoC & DPMF 3 Vendor Capacity Report", "DPMF 5/6 SoC + DPMF 3 Registered Vendor Capacity"),
        ("AoN / EAS", "DPMF 9 + 24", "Sign EAS (DPMF 24) & Issue LTE to Registered Vendors", "DPMF 9 Fund Cert + IFA Concurrence + DPMF 24 EAS"),
        ("Ltd RFP", "DPMF 11 (LTE)", "Open Limited Tender Bids from Registered OEMs/Vendors", "DPMF 11 LTE RFP + Shortlisted Vendor List"),
        ("TEC (DPMF 23)", "DPMF 23", "Complete TEC Matrix (DPMF 23) & Forward to CFA", "DPMF 23 TEC Evaluation Matrix"),
        ("CNC", "DPMF 25", "Conclude CNC & Certify Price Reasonability (IFA)", "CST + LPP Benchmark + CNC Minutes"),
        ("SO / PBG", "DPMF 13 + 15", "Place DPMF 13 Supply Order & Verify Bank PBG (DPMF 15)", "DPMF 12/13 Supply Order + DPMF 15 PBG"),
        ("I-Note / CRV", "I-Note + CRV", "DGQA Quality Check (I-Note) & Depot CRV", "DGQA I-Note + CRV"),
        ("Payment", "PCDA + Bill", "Countersign Contingent Bill & Release PCDA Payment", "Invoice + I-Note + CRV + PCDA Payment"),
    ),
    "DPM_RC": _build_std8(
        ("RC SoC", "DPMF 5/7/8", "Approve Rate Contract SoC & Depot Replenishment Forecast", "DPMF 5 SoC + DPMF 7 Cost Est + Annual Drawal Ceiling"),
        ("RC AoN", "DPMF 9 + 24", "Sign EAS (DPMF 24) & Publish Rate Contract RFP", "DPMF 9 + IFA Concurrence + DPMF 24"),
        ("RC RFP", "DPMF 11 (RC)", "Open Rate Contract Bids (Fall Clause & Ceiling Validity)", "DPMF 11 RC RFP + Price Schedule"),
        ("RC TEC", "DPMF 23", "Complete RC Technical Evaluation (DPMF 23)", "DPMF 23 TEC Matrix"),
        ("RC CNC", "DPMF 25", "Negotiate RC Ceiling Rates & Sign Price Reasonability", "CST + Fall Clause Rate Schedule + CNC Minutes"),
        ("Master RC", "DPMF 12 + 31", "Execute Master Rate Contract (DPMF 12) & DPMF 31 Repeat Orders", "DPMF 12 Master RC + DPMF 31 RC Supply Order"),
        ("Drawal / CRV", "DPMF 31 + CRV", "Inspect Call-Off Consignment & Sign CRV", "I-Note + DPMF 31 Drawal CRV"),
        ("RC Payment", "PCDA + Bill", "Countersign RC Drawal Bill & Release PCDA Payment", "RC Bill + DPMF 31 Ref + CRV"),
    ),
    "DPM_FOREIGN": _build_std8(
        ("FE SoC", "DPMF 5 + 20", "Approve Foreign Import SoC, MRLS (DPMF 20) & SMT (DPMF 21)", "DPMF 5 SoC + DPMF 20 MRLS + DPMF 21 SMT/STE"),
        ("FE Fund/AoN", "DPMF 9 FE + 24", "Certify Foreign Exchange Funds (DPMF 9 FE) & CFA Sanction", "DPMF 9 FE Cert + IFA Concurrence + DPMF 24"),
        ("Foreign RFP", "DPMF 11 + App.J", "Open Foreign Bids (INCOTERMS 2020 · Appendix J)", "DPMF 11 Foreign RFP + DPMF 20/21 + App. J"),
        ("TEC / OEM", "DPMF 23", "Complete TEC & Confirm Foreign Bank BG Rules (App. K)", "DPMF 23 TEC + Appendix K BG Check"),
        ("FX CNC", "DPMF 25 + FX", "Evaluate FX Rates (DCF App. F) & Conclude CNC", "FX CST + App. F DCF + CNC Minutes"),
        ("Contract + LC", "DPMF 12 + 42", "Sign Foreign Contract (DPMF 12) & Issue LC Guarantee (DPMF 42)", "DPMF 12 Contract + DPMF 42 LC Guarantee"),
        ("Port / CRV", "Customs + CRV", "Pre-Dispatch Check, Customs Clearance & Depot CRV", "PDI Cert + Bill of Lading + CRV"),
        ("Form A1/A2", "DPMF 43/44/45", "Execute Foreign Remittance via Form A1/A2 (DPMF 43/44) & LC", "DPMF 43 Form A1 / DPMF 44 Form A2 + LC Annx D (45)"),
    ),
    "DPM_ICT": _build_std8(
        ("IT SoC", "DPMF 5 + 8", "Approve ICT SoC (Ch. 11) & Security QRs", "DPMF 5 IT SoC + DPMF 8 Technical Specs"),
        ("AoN / EAS", "DPMF 9 + 24", "Sign EAS (DPMF 24) & Publish ICT RFP (App. L InfoSec)", "DPMF 9 + IFA + DPMF 24 EAS"),
        ("ICT RFP", "DPMF 11 + App.L", "Open ICT Bids with Appendix L & DPMF 46 Undertakings", "DPMF 11 + Appendix L InfoSec + DPMF 46"),
        ("InfoSec TEC", "DPMF 23 + 46", "Evaluate Tech Specs & Verify DPMF 46 Malicious Code Certs", "DPMF 23 TEC + DPMF 46 OEM/SI Malicious Code Cert"),
        ("ICT CNC", "DPMF 25", "Conclude ICT Cost & TCO Analysis (CNC)", "CST + DPMF 25 + License/Patch Audit"),
        ("Contract + 46", "DPMF 12 + 46", "Execute ICT Contract & Lock DPMF 46 Patch Warranty + PBG", "DPMF 12/13 + Signed DPMF 46 + DPMF 15 PBG"),
        ("Cyber QA", "Sec Test + CRV", "InfoSec Security Acceptance Test & Depot CRV", "Cyber Acceptance Report + CRV"),
        ("Payment", "PCDA + Bill", "Countersign ICT Contingent Bill & Release Payment", "Invoice + DPMF 46 + CRV + PCDA Voucher"),
    ),
    "DPM_REPAIR": _build_std8(
        ("Repair SoC", "DPMF 5 (Ch.9)", "Approve Repair/AMC SoC (Ch. 9) & BER Assessment", "DPMF 5 Repair SoC + BER Threshold Note"),
        ("AoN / EAS", "DPMF 9 + 24", "Sign EAS (DPMF 24) & Publish Repair/AMC Tender", "DPMF 9 + IFA + DPMF 24 EAS"),
        ("AMC RFP", "DPMF 11 (Ch.9)", "Open Repair / Overhaul / AMC Bids (DPMF 10 PAC if OEM)", "DPMF 11 Repair/AMC RFP + SLA Metrics"),
        ("Tech Eval", "DPMF 23", "Verify OEM Workshop Capability & Spares List (DPMF 23)", "DPMF 23 TEC + Workshop Capability Check"),
        ("AMC CNC", "DPMF 25", "Benchmark Repair Cost vs BER Replacement & Conclude CNC", "CST + BER Comparison + CNC Minutes"),
        ("AMC Contract", "DPMF 12 + 15", "Execute AMC/Repair Contract (DPMF 12) + PBG (DPMF 15)", "DPMF 12 AMC Contract + SLA Schedule"),
        ("QA / SLA", "DPMF 18 + CRV", "Post-Repair Inspection, SLA Uptime Verification & CRV", "I-Note / SLA Signoff + DPMF 18 Quality Check"),
        ("Payment", "PCDA + Bill", "Countersign AMC/Repair Bill & Release Payment", "Repair Invoice + SLA Cert + CRV"),
    ),
    "DPM_NON_CONSULT": _build_std8(
        ("Service SoC", "DPMF 5 + 38", "Approve Service SoC & DPMF 38 Activity Schedules", "DPMF 5 Service SoC + DPMF 38 Schedules"),
        ("AoN / EAS", "DPMF 9 + 24", "Sign EAS (DPMF 24) & Float EoI (App. M) / RFP (App. O)", "DPMF 9 + IFA + DPMF 24 EAS"),
        ("EoI / RFP", "App. M + O", "Open Technical & Financial Service Proposals (App. M/O)", "Appendix M EoI / Appendix O Outsourcing RFP"),
        ("Tech Eval", "DPMF 23 / App.N", "Score Technical Criteria for Shortlisted Bidders", "Technical Scoring Sheet (App. N)"),
        ("QCBS CNC", "App. N", "Apply QCBS Weighted Score (B) / L1 Service Selection", "Appendix N Evaluated Bid Score + CNC Minutes"),
        ("Service Pact", "DPMF 12 + 38", "Sign Service Contract (DPMF 12) & Lock DPMF 38 KPIs + PBG", "DPMF 12 Contract + DPMF 38 Schedules + DPMF 15 PBG"),
        ("SLA Receipt", "Deliverables", "Certify Monthly/Milestone Service Completion", "Service Acceptance Cert + DPMF 38 Log"),
        ("Payment", "PCDA + Bill", "Countersign Service Contingent Bill & Release Payment", "Service Invoice + SLA Completion Cert + PCDA"),
    ),
    "CAPITAL_IDDM": _build_std8(
        ("AoN SoC", "DAP SoC + IC", "Approve Capital (Buy Indian-IDDM) SoC & GSQR", "DAP Capital SoC + GSQR + IC >= 50%/60%"),
        ("DAP AoN", "AoN + IFA", "Grant Capital Acceptance of Necessity (AoN) & Publish RFP", "Capital AoN + IFA Concurrence + Integrity Pact"),
        ("IDDM RFP", "DAP RFP + IP", "Open Capital Bids & Integrity Pact Declarations", "DAP IDDM RFP + Bank Guarantee + IC Undertaking"),
        ("FET & DGQA", "FET + TEC", "Complete TEC, Field Evaluation Trials (FET) & DGQA Matrix", "FET Trial Report + DGQA QA Matrix + TEC"),
        ("IC & CNC", "IC Audit + CNC", "Verify Chartered/Cost Accountant IC Audit & Conclude CNC", "CA/CMA IC Audit Cert + CST + CNC Minutes"),
        ("Capital Pact", "Contract + PBG", "Execute Capital Contract, Milestone Schedule & PBG", "DAP Capital Contract + Integrity Pact + PBG"),
        ("PDI / I-Note", "DGQA I-Note", "Pre-Dispatch Inspection (DGQA I-Note) & Depot Receipt (CRV)", "DGQA I-Note + Capital Asset CRV"),
        ("Milestone Pay", "PCDA + Bill", "Countersign Capital Milestone Bill & Release PCDA Payment", "Tax Invoice + I-Note + CRV + PCDA"),
    ),
    "CAPITAL_GLOBAL": _build_std8(
        ("Global SoC", "DAP SoC + ToT", "Approve Capital (Buy & Make / Global) SoC & Offset Need", "DAP Global SoC + GSQR + Offset Mandate"),
        ("Global AoN", "AoN + FE", "Grant Global Capital AoN & Certify FE Outflow", "Capital AoN + FE Budget Clearance"),
        ("Global RFP", "Global RFP+Off", "Open Global OEM & Indian Production Agency Bids", "DAP Global RFP + Offset Schedule + ToT Terms"),
        ("Trials & ToT", "FET + ToT TEC", "Complete Global Field Trials & ToT Licensing Vetting", "FET Report + ToT Milestone Verification"),
        ("Offset CNC", "Offset + FE", "Verify Defence Offset Reinvestment, FX & Conclude CNC", "Offset Obligation Schedule + FX CST + CNC"),
        ("Contract+LC", "Contract + LC", "Sign Global Capital Contract, ToT Agreement & Bank LC", "Global Contract + ToT Pact + Irrevocable LC"),
        ("PDI / Import", "PDI + CRV", "Overseas PDI, Port/Customs Clearance & Asset CRV", "PDI I-Note + Bill of Entry + Asset CRV"),
        ("LC Settle", "LC + PCDA", "Verify LC Milestone Proof & Release FE Payment", "LC Remittance Documents + PCDA Clearance"),
    ),
}


def get_route_pipeline(route_code: str | None) -> list[dict[str, Any]]:
    """Return the active route's ordered DPMF pipeline step definitions."""
    rc = resolve_route_code(route_code)
    return ROUTE_PIPELINES.get(rc, ROUTE_PIPELINES["DPM_OTE"])


def get_route_stage_override(state: str, route_code: str | None) -> dict[str, str] | None:
    """Return route-specific stage transition metadata for `(state, route_code)` from ROUTE_PIPELINES."""
    steps = get_route_pipeline(route_code)
    for st in steps:
        trans = st.get("transitions", {})
        if state in trans:
            return dict(trans[state])
    return None


def get_stage_input_fields(state: str, route_code: str | None) -> list[dict[str, str]]:
    """Return concise stage-specific officer input fields required/recommended before advancing the active gate."""
    rc = resolve_route_code(route_code)

    if rc == "DPM_DIRECT" and state in ("DRAFT_SOC", "SANCTIONED"):
        return [
            {"key": "supplier_name", "label": "Supplier / Shop Name", "placeholder": "e.g. Kendriya Bhandar / Local OEM Dealer", "default": ""},
            {"key": "bill_no", "label": "Cash Memo / Bill No.", "placeholder": "e.g. INV-2026-104", "default": ""},
            {"key": "justification", "label": "Operational Justification", "placeholder": "Immediate unit/HQ requirement", "default": ""},
        ]
    if rc == "DPM_LPC" and state in ("DRAFT_SOC", "SANCTIONED"):
        return [
            {"key": "quote_1", "label": "Spot Quote 1 (Vendor & Rs.)", "placeholder": "e.g. M/s Alpha Traders - Rs. 3,85,000", "default": ""},
            {"key": "quote_2", "label": "Spot Quote 2 (Vendor & Rs.)", "placeholder": "e.g. M/s Shivalik Depot - Rs. 4,05,000", "default": ""},
            {"key": "quote_3", "label": "Spot Quote 3 (Vendor & Rs.)", "placeholder": "e.g. M/s Metro Supplies - Rs. 4,18,000", "default": ""},
            {"key": "selected_vendor", "label": "Recommended L1 Supplier", "placeholder": "e.g. M/s Alpha Traders", "default": ""},
        ]
    if rc == "DPM_STE" and state in ("DRAFT_SOC", "SPECS_VETTED", "FIN_VETTING", "SANCTIONED"):
        return [
            {"key": "pac_oem_name", "label": "Proprietary OEM Name (DPMF 10)", "placeholder": "e.g. Bharat Electronics Ltd", "default": ""},
            {"key": "pac_reason", "label": "Technical Exclusivity Reason", "placeholder": "Only OEM compatible with fielded equipment", "default": ""},
            {"key": "lpp_rate", "label": "OEM Price List / LPP Rate", "placeholder": "e.g. Rs. 1,45,00,000 (OEM Quote)", "default": ""},
        ]

    stage_fields: dict[str, list[dict[str, str]]] = {
        "DRAFT_SOC": [
            {"key": "purpose", "label": "Operational Purpose / Need", "placeholder": "Fresh provisioning / replacement for unit deficiency", "default": ""},
            {"key": "gsqr_ref", "label": "GSQR / Tech Spec Ref", "placeholder": "e.g. GSQR-2025/NC-01 (MIL-STD)", "default": ""},
            {"key": "delivery_days", "label": "Delivery Period (Days)", "placeholder": "e.g. 60 days", "default": "60 days"},
            {"key": "lpp_rate", "label": "LPP / Benchmark Rate", "placeholder": "e.g. Rs. 1,18,000/unit (PO 2024)", "default": ""},
        ],
        "SOC_APPROVED": [
            {"key": "gsqr_ref", "label": "Vetted GSQR / Tech Parameters", "placeholder": "Confirmed against Annex-1 technical parameters", "default": ""},
            {"key": "inspection_agency", "label": "QA / Inspection Agency", "placeholder": "e.g. DGQA / CQA / User Rep", "default": "DGQA"},
        ],
        "SPECS_VETTED": [
            {"key": "budget_head_ref", "label": "CGDA Budget / Code Head", "placeholder": "e.g. Major Head 2076 / Code Head 110-04", "default": "110/04"},
            {"key": "ifa_observation", "label": "Fund / Financial Scrutiny Note", "placeholder": "Funds certified under CFY allocation", "default": ""},
        ],
        "FIN_VETTING": [
            {"key": "ifa_uo_no", "label": "IFA Concurrence U.O. No.", "placeholder": "e.g. IFA/NC-01/UO-2026/084", "default": ""},
            {"key": "ifa_observation", "label": "IFA Concurrence Conditions", "placeholder": "Mode of tendering & LPP benchmark verified", "default": ""},
        ],
        "OBSERVATION": [
            {"key": "query_reply", "label": "Response to IFA Observation", "placeholder": "Clarification / revised estimate details", "default": ""},
        ],
        "SANCTIONED": [
            {"key": "rfp_no", "label": "RFP / Tender Reference No.", "placeholder": "e.g. NC-01/OTE/2026/RFP-014", "default": ""},
            {"key": "bid_close_date", "label": "Bid Closing Date", "placeholder": "e.g. 28 Dec 2026 (1400 hrs)", "default": ""},
            {"key": "emd_terms", "label": "EMD / Bid Security Terms", "placeholder": "3% EMD (Exempt for Udyam MSEs)", "default": "3% EMD (Udyam MSE Exempt)"},
            {"key": "warranty_months", "label": "Warranty (Months)", "placeholder": "e.g. 24 months comprehensive", "default": "24 months"},
        ],
        "RFP_ISSUED": [
            {"key": "rfp_no", "label": "Published RFP / GeM Bid ID", "placeholder": "e.g. GEM/2026/B/491208", "default": ""},
            {"key": "bid_close_date", "label": "Bids Opened On", "placeholder": "e.g. 05 Dec 2026 (1500 hrs)", "default": ""},
        ],
        "BIDS_RECEIVED": [
            {"key": "tec_remarks", "label": "TEC Parameter Evaluation Notes", "placeholder": "Essential QRs & OEM docs checked per Annex-1", "default": ""},
        ],
        "TEC_APPROVED": [
            {"key": "negotiated_price", "label": "Negotiated Final L1 Price (INR, optional)", "placeholder": "Leave blank to accept L1 quoted rate", "default": ""},
            {"key": "cnc_justification", "label": "CNC Reasonability Basis", "placeholder": "Within LPP + escalation norm", "default": ""},
        ],
        "CNC": [
            {"key": "so_number", "label": "Supply Order / Contract No.", "placeholder": "e.g. SO/NC-01/2026/089", "default": ""},
            {"key": "consignee_depot", "label": "Consignee Depot", "placeholder": "e.g. Ordnance Depot, Udhampur", "default": "Ordnance Depot NC-01"},
            {"key": "pbg_ref", "label": "PBG Ref & Amount (3-5%)", "placeholder": "e.g. SBI BG #88412 (5% valid +60d warranty)", "default": ""},
            {"key": "delivery_due", "label": "Delivery Schedule", "placeholder": "e.g. Within 60 days of SO", "default": "Within 60 days"},
        ],
        "AWARD_SANCTIONED": [
            {"key": "so_number", "label": "Supply Order / Contract No.", "placeholder": "e.g. SO/NC-01/2026/089", "default": ""},
            {"key": "consignee_depot", "label": "Consignee Depot", "placeholder": "e.g. Ordnance Depot, Udhampur", "default": "Ordnance Depot NC-01"},
            {"key": "pbg_ref", "label": "PBG Ref & Amount (3-5%)", "placeholder": "e.g. SBI BG #88412 (5% valid +60d warranty)", "default": ""},
        ],
        "CONTRACTED": [
            {"key": "inote_no", "label": "DGQA I-Note / OEM CoC No.", "placeholder": "e.g. DGQA/IN-2026/412", "default": ""},
            {"key": "crv_folio", "label": "Depot CRV / Ledger Folio", "placeholder": "e.g. CRV-2026/Folio-77", "default": ""},
        ],
        "INSPECTED": [
            {"key": "crv_folio", "label": "Depot CRV / Ledger Folio", "placeholder": "e.g. CRV-2026/Folio-77", "default": ""},
        ],
        "RECEIVED": [
            {"key": "invoice_no", "label": "Vendor Tax Invoice No.", "placeholder": "e.g. GST-INV-2026-991", "default": ""},
            {"key": "ecs_ref", "label": "Bank / ECS Mandate Ref (DPMF 17)", "placeholder": "e.g. SBI IFSC SBIN0001234", "default": ""},
        ],
        "BILLED": [
            {"key": "pcda_office", "label": "PCDA / CDA Audit Ref", "placeholder": "e.g. PCDA (NC) Jammu DV No. 402", "default": "PCDA / CDA"},
        ],
    }
    return stage_fields.get(state, [])


def build_route_spec(route: str | None, route_meta: dict | None = None) -> dict[str, Any]:
    """Return full route template, active DPMF forms, add-on forms, dynamic pipeline steps, and filled fields."""
    rm = dict(route_meta or {})
    code = resolve_route_code(rm.get("route_code") or route)
    base = dict(PROCUREMENT_ROUTES[code])
    addons = [a for a in (rm.get("addons") or []) if a in ADDON_CATEGORIES]
    fields = dict(rm.get("fields") or {})

    addon_forms: list[str] = []
    addon_clauses: list[str] = []
    for a in addons:
        addon_forms.extend(ADDON_CATEGORIES[a]["forms"])
        addon_clauses.extend(ADDON_CATEGORIES[a]["clauses"])

    populated_fields = []
    for fdef in base.get("dynamic_fields", []):
        k = fdef["key"]
        populated_fields.append({
            "key": k,
            "label": fdef["label"],
            "value": str(fields.get(k) or fdef.get("default") or ""),
        })

    pipeline_steps = [
        {
            "id": st["id"],
            "label": st["label"],
            "dpmf": st["dpmf"],
            "stage_name": st["stage_name"],
            "doc_type": st["doc_type"],
            "states": list(st["states"]),
            "approvers": list(dict.fromkeys(
                t["approver"] for t in st.get("transitions", {}).values() if t.get("approver")
            )),
            "approver": next(iter(st.get("transitions", {}).values()), {}).get("approver", "Dir Proc"),
            "authority": next(iter(st.get("transitions", {}).values()), {}).get("authority", ""),
            "action_label": next(iter(st.get("transitions", {}).values()), {}).get("action_label", ""),
        }
        for st in get_route_pipeline(code)
    ]

    return {
        "code": code,
        "label": base["label"],
        "group": base["group"],
        "primary_format": base["primary_format"],
        "sanction_forms": base["sanction_forms"],
        "tender_forms": base["tender_forms"],
        "contract_forms": base["contract_forms"],
        "requires_bids": base["requires_bids"],
        "max_limit_inr": base["max_limit_inr"],
        "clauses": list(base["clauses"]),
        "addons": addons,
        "addon_forms": addon_forms,
        "addon_clauses": addon_clauses,
        "backbone": UNIVERSAL_BACKBONE,
        "fields": populated_fields,
        "raw_fields": fields,
        "pipeline_steps": pipeline_steps,
        "stage_inputs": dict(rm.get("stage_inputs") or {}),
        "agent_rationale": rm.get("agent_rationale", ""),
        "rag_sources": rm.get("rag_sources", []),
    }
