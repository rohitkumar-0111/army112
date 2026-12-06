"""
LangChain Hybrid RAG Engine for 400+ Page Indian Defence Manuals (DPM 2025 Vol. I & II / DAP 2020).

Pipeline (100% LangChain):
1. Loaders   : PyMuPDFLoader (PDF pages with exact page & file metadata) + DB RuleChunks
2. Splitter  : RecursiveCharacterTextSplitter (chunk_size=1000, chunk_overlap=180)
3. Embeddings: OllamaEmbeddings (if local Ollama nomic-embed-text is active) OR offline SklearnTfidfEmbeddings (zero external calls)
4. Retrievers: FAISS dense vector store (saved locally under storage/rag_faiss) + TFIDFRetriever (exact clause & DPMF-* matching)
5. Fusion    : Reciprocal Rank Fusion (RRF) + exact clause/DPMF boost for top-k high-accuracy retrieval
"""
from dataclasses import dataclass
import os
import pickle
import re
from threading import Lock
from typing import Any

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_community.retrievers import TFIDFRetriever
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR, OLLAMA_EMBED_MODEL, OLLAMA_URL, STORAGE_DIR
from app.db.models import RuleChunk

MANUALS_DIR = os.path.join(BASE_DIR, "manuals")
FAISS_INDEX_DIR = os.path.join(os.path.dirname(STORAGE_DIR), "rag_faiss")
TFIDF_CACHE_PATH = os.path.join(FAISS_INDEX_DIR, "tfidf_and_embedder.pkl")

os.makedirs(MANUALS_DIR, exist_ok=True)
os.makedirs(FAISS_INDEX_DIR, exist_ok=True)

_CLAUSE_RE = re.compile(
    r"(DPMF(?:\s*-\s*|\s*)?\d+[A-Za-z]?|Para\s+\d+(?:\.\d+)*|Chapter\s+[IVX\d]+|Appendix\s+[A-Z0-9-]+|Rule\s+[A-Z0-9-]+|\b\d+\.\d+(?:\.\d+)+\b)",
    re.I,
)


def pdf_safe_text(text: str) -> str:
    """Normalize PDF/Unicode symbols (rupee sign, Wingdings checkboxes, smart quotes) for WinAnsi PDFs."""
    if not text:
        return ""
    replacements = {
        "\u20b9": "Rs. ",
        "\uf0a3": "[ ]",
        "\uf0fe": "[x]",
        "\uf052": "[x]",
        "\u25a1": "[ ]",
        "\u2610": "[ ]",
        "\u2611": "[x]",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u2013": "-",
        "\u2014": "--",
        "\u2212": "-",
        "\u00ad": "",
        "\u00a0": " ",
        "\u2022": "-",
        "\t": " ",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


class LocalLSAEmbeddings(Embeddings):
    """Offline LangChain Embeddings using TF-IDF + TruncatedSVD (LSA) for fast local FAISS indexing."""

    def __init__(self, n_components: int = 256):
        self.n_components = n_components
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=25000, sublinear_tf=True)
        self.svd: TruncatedSVD | None = None
        self.fitted = False

    def fit(self, texts: list[str]) -> None:
        if not texts:
            texts = ["Indian Army Defence Procurement Manual DPM 2025"]
        X = self.vectorizer.fit_transform(texts)
        k = min(self.n_components, max(2, min(X.shape) - 1))
        if X.shape[0] >= 3 and X.shape[1] >= 3:
            self.svd = TruncatedSVD(n_components=k, random_state=42)
            self.svd.fit(X)
        else:
            self.svd = None
        self.fitted = True

    def _transform(self, texts: list[str]) -> list[list[float]]:
        if not self.fitted:
            self.fit(texts)
        X = self.vectorizer.transform(texts)
        if self.svd is not None:
            dense = self.svd.transform(X)
        else:
            dense = X.toarray()
        dense = normalize(dense, norm="l2")
        return dense.astype("float32").tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._transform(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._transform([text])[0]


@dataclass
class RagHit:
    text: str
    document: str
    clause: str
    page: int
    score: float
    chunk_id: int = 0


class _HybridRagState:
    def __init__(self):
        self.lock = Lock()
        self.vectorstore: FAISS | None = None
        self.tfidf: TFIDFRetriever | None = None
        self.docs: list[Document] = []
        self.embedder: Any = None
        self.backend_label: str = "Uninitialized"
        self.pdf_stats: list[dict[str, Any]] = []
        self.vol2_path: str | None = None
        self.vol2_catalog: dict[str, dict[str, Any]] = {}


_RAG = _HybridRagState()


def _detect_clause(text: str, fallback: str) -> str:
    m = _CLAUSE_RE.search(text)
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()
    return fallback


def _select_embedder(corpus_texts: list[str]) -> tuple[Embeddings, str]:
    """Use OllamaEmbeddings when nomic-embed-text is running locally, else fast offline LangChain LSA Embeddings."""
    try:
        import json
        import urllib.request
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=0.6) as resp:
            models = [m.get("name", "") for m in json.loads(resp.read().decode()).get("models", [])]
        if any(OLLAMA_EMBED_MODEL.split(":")[0] in m for m in models):
            from langchain_ollama import OllamaEmbeddings
            emb = OllamaEmbeddings(model=OLLAMA_EMBED_MODEL, base_url=OLLAMA_URL)
            emb.embed_query("test")
            return emb, f"LangChain Ollama ({OLLAMA_EMBED_MODEL}) + FAISS + TF-IDF"
    except Exception:
        pass

    emb = LocalLSAEmbeddings(n_components=256)
    emb.fit(corpus_texts)
    return emb, "LangChain FAISS (LSA) + TF-IDF Hybrid"


def _load_all_documents(db: Session) -> tuple[list[Document], list[dict[str, Any]]]:
    """Load seeded rulebook chunks and split all PDFs in manuals/ using LangChain PyMuPDFLoader + RecursiveCharacterTextSplitter."""
    docs: list[Document] = []
    pdf_stats: list[dict[str, Any]] = []

    # 1. Seeded governance/DPM chunks (excluding raw internal format stubs)
    for ch in db.query(RuleChunk).filter(RuleChunk.document != "ADN Document Format Registry").all():
        docs.append(
            Document(
                page_content=ch.text,
                metadata={
                    "document": ch.document,
                    "clause": ch.clause,
                    "page": int(ch.page),
                    "chunk_id": int(ch.id),
                    "source_type": "seed",
                },
            )
        )

    # 2. Ingest every PDF in d:\mas\backend\manuals\
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1200,
        chunk_overlap=220,
        separators=["\n\n", "\n", ". ", " "],
    )
    pdf_files = sorted(f for f in os.listdir(MANUALS_DIR) if f.lower().endswith(".pdf"))
    for fname in pdf_files:
        fpath = os.path.join(MANUALS_DIR, fname)
        loader = PyMuPDFLoader(fpath)
        raw_pages = loader.load()
        chunks = splitter.split_documents(raw_pages)
        doc_title = os.path.splitext(fname)[0].replace("_", " ")
        for idx, cd in enumerate(chunks):
            page_no = int(cd.metadata.get("page", 0)) + 1
            clause = _detect_clause(cd.page_content, f"p.{page_no}")
            txt_u = cd.page_content.upper()
            is_toc = page_no <= 15 and ("INDEX" in txt_u or "CONTENTS" in txt_u or len(re.findall(r"\b\d+-\d+\b|DPMF\s+\d+\s*-", cd.page_content)) >= 2)
            cd.metadata.update({
                "document": doc_title,
                "clause": clause,
                "page": page_no,
                "is_toc": is_toc,
                "chunk_id": 10000 + len(docs) + idx,
                "source_type": "pdf_manual",
                "filename": fname,
            })
        docs.extend(chunks)
        pdf_stats.append({
            "filename": fname,
            "title": doc_title,
            "pages": len(raw_pages),
            "chunks": len(chunks),
            "size_kb": round(os.path.getsize(fpath) / 1024, 1),
        })

    return docs, pdf_stats


def rebuild_rag_index(db: Session) -> dict[str, Any]:
    """(Re)build and persist the LangChain FAISS + TF-IDF hybrid index from DB chunks and manuals/*.pdf."""
    with _RAG.lock:
        docs, pdf_stats = _load_all_documents(db)
        if not docs:
            docs = [Document(page_content="Indian Army DPM 2025", metadata={"document": "DPM 2025", "clause": "General", "page": 1, "chunk_id": 0})]

        texts = [d.page_content for d in docs]
        embedder, backend_label = _select_embedder(texts)

        vectorstore = FAISS.from_documents(docs, embedder)
        tfidf = TFIDFRetriever.from_documents(docs, k=12)

        vectorstore.save_local(FAISS_INDEX_DIR)
        with open(TFIDF_CACHE_PATH, "wb") as f:
            pickle.dump({"docs": docs, "embedder": embedder, "backend_label": backend_label, "pdf_stats": pdf_stats}, f)

        _RAG.vectorstore = vectorstore
        _RAG.tfidf = tfidf
        _RAG.docs = docs
        _RAG.embedder = embedder
        _RAG.backend_label = backend_label
        _RAG.pdf_stats = pdf_stats

        return {
            "status": "ok",
            "backend": backend_label,
            "total_chunks": len(docs),
            "manuals": pdf_stats,
        }


def _ensure_index_loaded(db: Session) -> None:
    if _RAG.vectorstore is not None and _RAG.tfidf is not None:
        return
    with _RAG.lock:
        if _RAG.vectorstore is not None and _RAG.tfidf is not None:
            return
        if os.path.exists(os.path.join(FAISS_INDEX_DIR, "index.faiss")) and os.path.exists(TFIDF_CACHE_PATH):
            try:
                with open(TFIDF_CACHE_PATH, "rb") as f:
                    cached = pickle.load(f)
                docs = cached["docs"]
                embedder = cached["embedder"]
                vs = FAISS.load_local(FAISS_INDEX_DIR, embedder, allow_dangerous_deserialization=True)
                _RAG.vectorstore = vs
                _RAG.tfidf = TFIDFRetriever.from_documents(docs, k=12)
                _RAG.docs = docs
                _RAG.embedder = embedder
                _RAG.backend_label = cached.get("backend_label", "LangChain FAISS + TF-IDF")
                _RAG.pdf_stats = cached.get("pdf_stats", [])
                return
            except Exception:
                pass
    rebuild_rag_index(db)


def retrieve_rules(db: Session, query: str, top_k: int = 5) -> list[RagHit]:
    """Hybrid LangChain retrieval combining FAISS dense similarity + TFIDFRetriever + exact DPMF/Para boost via RRF."""
    _ensure_index_loaded(db)
    vs = _RAG.vectorstore
    tfidf = _RAG.tfidf
    if vs is None or tfidf is None:
        return []

    # Expand DPMF-XX <-> DPMF XX so hyphenated queries match space-formatted MoD PDFs
    norm_query = re.sub(r"\bDPMF[-\s]?(\d+[A-Za-z]?)\b", r"DPMF-\1 DPMF \1", query, flags=re.I)

    k_cand = max(15, top_k * 4)
    dense_hits = vs.similarity_search_with_score(norm_query, k=k_cand)
    lex_hits = tfidf.invoke(norm_query)

    # Reciprocal Rank Fusion (RRF) across dense FAISS + lexical TF-IDF + exact form heading matches
    rrf: dict[tuple, dict[str, Any]] = {}

    def _key(d: Document) -> tuple:
        return (d.metadata.get("document", ""), d.metadata.get("page", 0), d.page_content[:80])

    for rank, (doc, dist) in enumerate(dense_hits, 1):
        k = _key(doc)
        entry = rrf.setdefault(k, {"doc": doc, "score": 0.0})
        entry["score"] += 1.0 / (50 + rank)

    for rank, doc in enumerate(lex_hits[:k_cand], 1):
        k = _key(doc)
        entry = rrf.setdefault(k, {"doc": doc, "score": 0.0})
        entry["score"] += 1.2 / (40 + rank)

    # Exact clause / DPMF form code / Para boost (scans loaded docs so form definitions are never missed)
    query_codes = [re.sub(r"[-\s]+", "", m.lower()) for m in _CLAUSE_RE.findall(query)]
    if query_codes:
        for d in _RAG.docs:
            hay = (str(d.metadata.get("clause", "")) + " " + d.page_content).lower()
            hay_compact = re.sub(r"[-\s]+", "", hay)
            if any(code in hay_compact for code in query_codes):
                k = _key(d)
                entry = rrf.setdefault(k, {"doc": d, "score": 0.0})
                entry["score"] += 0.06
                if "format of" in hay or "{refers to" in hay:
                    entry["score"] += 0.05

    # Down-rank Table-of-Contents / Index pages so actual rule/form pages always win
    for entry in rrf.values():
        if entry["doc"].metadata.get("is_toc"):
            entry["score"] *= 0.35

    ranked = sorted(rrf.values(), key=lambda x: x["score"], reverse=True)[:top_k]
    max_s = ranked[0]["score"] if ranked else 1.0
    out: list[RagHit] = []
    for item in ranked:
        d = item["doc"]
        norm_score = min(0.99, round(item["score"] / (max_s or 1.0) * 0.95, 2))
        out.append(
            RagHit(
                text=d.page_content,
                document=str(d.metadata.get("document", "DPM 2025")),
                clause=str(d.metadata.get("clause", "")),
                page=int(d.metadata.get("page", 1)),
                score=norm_score,
                chunk_id=int(d.metadata.get("chunk_id", 0)),
            )
        )
    return out


def lookup_manual_form_guidance(
    db: Session,
    doc_type: str,
    route_label: str,
    form_codes: list[str] | None = None,
    refers_to: str = "",
) -> str | None:
    """Query LangChain RAG (preferring DPM 2025 Vol. I rules) matching the active form/paragraph & route."""
    _ensure_index_loaded(db)
    if not _RAG.pdf_stats:
        return None
    codes_part = " ".join(form_codes or [])
    if refers_to or codes_part:
        query = f"{codes_part} {refers_to} {route_label}"
    else:
        query = f"{doc_type.replace('_', ' ')} {route_label} procedure paragraph"
    hits = retrieve_rules(db, query, top_k=5)
    pdf_hits = [h for h in hits if h.chunk_id >= 10000]
    if not pdf_hits:
        return None
    # Prefer Vol. I narrative rule over repeating Vol. II form TOC/text
    vol1_hits = [h for h in pdf_hits if "volume i" in h.document.lower() or "vol. i" in h.document.lower() or "volume_i" in h.document.lower()]
    # Ensure exact paragraph number mentioned in `refers_to` wins when present
    if refers_to:
        para_nums = re.findall(r"\b\d+\.\d+(?:\.\d+)+\b", refers_to)
        exact_para = [h for h in (vol1_hits or pdf_hits) if any(pn in h.text or pn in h.clause for pn in para_nums)]
        top = exact_para[0] if exact_para else (vol1_hits[0] if vol1_hits else pdf_hits[0])
    else:
        top = vol1_hits[0] if vol1_hits else pdf_hits[0]
    snippet = pdf_safe_text(" ".join(top.text.split()))[:900]
    return f"[{top.document} · {top.clause}, p.{top.page}] {snippet}"


def normalize_form_code(code: str) -> str:
    """Normalize form identifiers like 'DPMF-10', 'DPMF - 42', or 'Appendix-L' into canonical keys."""
    c = re.sub(r"\s+", " ", (code or "").strip()).upper()
    m_d = re.match(r"DPMF\s*-?\s*(\d+[A-Z]?)$", c)
    if m_d:
        return f"DPMF {m_d.group(1)}"
    m_a = re.match(r"APPENDIX\s*-?\s*([A-Z0-9]+)$", c)
    if m_a:
        return f"APPENDIX {m_a.group(1)}"
    return c


def _ensure_vol2_catalog() -> tuple[str | None, dict[str, dict[str, Any]]]:
    """Parse DPM 2025 Vol. II TOC index once to map all DPMF 1-47 & Appendix A-O to exact PDF pages."""
    with _RAG.lock:
        if _RAG.vol2_catalog and _RAG.vol2_path and os.path.exists(_RAG.vol2_path):
            return _RAG.vol2_path, _RAG.vol2_catalog

        if not os.path.isdir(MANUALS_DIR):
            return None, {}
        pdfs = sorted(f for f in os.listdir(MANUALS_DIR) if f.lower().endswith(".pdf"))
        vol2_name = next(
            (f for f in pdfs if re.search(r"vol(?:ume)?[\s._-]*(?:ii|2)\b", f, re.I) or "appendices" in f.lower()),
            None,
        )
        if not vol2_name:
            return None, {}
        vol2_path = os.path.join(MANUALS_DIR, vol2_name)

        import fitz

        doc = fitz.open(vol2_path)
        # Locate TOC pages (first 12 pages containing Heading / Pages / Appendix / DPMF list) and body page offset
        toc_text = ""
        body_offset = 7
        for i in range(min(15, len(doc))):
            txt = doc[i].get_text()
            if i < 12 and "Heading" in txt and "Pages" in txt and ("Appendix" in txt or "DPMF" in txt):
                toc_text += "\n" + txt
            if re.search(r"^\s*DPM\s*-\s*2025\s*\(Vol\.\s*II\).*\n\(1\)\s*\nAppendix A", txt, re.M):
                body_offset = i  # printed page (1) sits at 0-based index `i` -> 1-based PDF page = manual_page + i
        if body_offset == 7:
            for i in range(min(20, len(doc))):
                if re.search(r"\n\(62\)\s*\nDPMF 1\b", doc[i].get_text()):
                    body_offset = (i + 1) - 62
                    break

        pattern = re.compile(
            r"(Appendix\s+[A-Z]|DPMF(?:\s*-\s*|\s*)?\d+)\s*(?:\n\s*)?-\s*([^\n]+(?:\n(?!\s*\d+\s+(?:Appendix|DPMF))[^\n]+)*?)\s+(\d+(?:-\d+)?)",
            re.I,
        )
        catalog: dict[str, dict[str, Any]] = {}
        for raw_code, raw_title, page_span in pattern.findall(toc_text):
            key = normalize_form_code(raw_code)
            parts = [int(p) for p in page_span.split("-")]
            m_start = parts[0]
            m_end = parts[-1]
            title = re.sub(r"\s+", " ", raw_title).strip()
            pdf_start = max(1, m_start + body_offset)
            pdf_end = min(len(doc), m_end + body_offset)
            catalog[key] = {
                "code": key,
                "title": title,
                "manual_pages": page_span,
                "pdf_start": pdf_start,
                "pdf_end": pdf_end,
            }
        doc.close()
        _RAG.vol2_path = vol2_path
        _RAG.vol2_catalog = catalog
        return vol2_path, catalog


def list_manual_forms() -> dict[str, dict[str, Any]]:
    """Return catalog of all indexed DPM 2025 Vol. II forms (DPMF 1-47 & Appendix A-O)."""
    _, catalog = _ensure_vol2_catalog()
    return dict(catalog)


def extract_manual_form(code: str, max_pages: int = 3, max_chars: int = 4200) -> dict[str, Any] | None:
    """Extract clean verbatim prescribed template text and metadata for any DPMF/Appendix from Vol. II PDF."""
    vol2_path, catalog = _ensure_vol2_catalog()
    key = normalize_form_code(code)
    meta = catalog.get(key)
    if not vol2_path or not meta:
        return None

    import fitz

    doc = fitz.open(vol2_path)
    p_start = meta["pdf_start"]
    p_end = min(meta["pdf_end"], p_start + max_pages - 1)
    chunks: list[str] = []
    for pno in range(p_start, p_end + 1):
        raw = doc[pno - 1].get_text()
        # Strip running header "DPM - 2025 (Vol. II) Appendices and Forms\n(page)"
        cleaned = re.sub(r"DPM\s*-\s*2025\s*\(Vol\.\s*II\)\s*Appendices and Forms\s*\n\(\d+\)\s*\n?", "", raw)
        chunks.append(cleaned.strip())
    doc.close()

    full_text = pdf_safe_text("\n".join(chunks))
    # Extract "Refers to Paragraph ..." header if present
    ref_m = re.search(r"[\(\{]\s*Refers to\s+([^\)\}]+)[\)\}]", full_text, re.I)
    refers_to = re.sub(r"\s+", " ", ref_m.group(1)).strip() if ref_m else ""
    if len(full_text) > max_chars:
        full_text = full_text[:max_chars].rsplit("\n", 1)[0] + "\n[... continued in DPM 2025 Vol. II ...]"

    return {
        "code": key,
        "title": pdf_safe_text(meta["title"]),
        "refers_to": pdf_safe_text(refers_to),
        "manual_pages": meta["manual_pages"],
        "pdf_pages": f"{p_start}-{meta['pdf_end']}" if p_start != meta["pdf_end"] else str(p_start),
        "source_doc": os.path.basename(vol2_path),
        "text": full_text,
    }


def resolve_stage_manual_forms(
    db: Session | None,
    doc_type: str,
    route_spec: dict[str, Any] | None = None,
    explicit_form_code: str | None = None,
    query_hint: str = "",
    max_forms: int = 3,
) -> list[dict[str, Any]]:
    """Select and extract ONLY the exact DPM 2025 Vol. II forms prescribed for this stage & route."""
    _, catalog = _ensure_vol2_catalog()
    if not catalog:
        return []

    code_pat = re.compile(r"(DPMF(?:\s*-\s*|\s*)?\d+|Appendix\s+[A-Z])", re.I)
    ordered_codes: list[str] = []

    def _add(code_or_text: str | None) -> None:
        if not code_or_text:
            return
        for raw_m in code_pat.findall(code_or_text):
            norm = normalize_form_code(raw_m)
            if norm in catalog and norm not in ordered_codes:
                ordered_codes.append(norm)

    rs = route_spec or {}
    route_code = str(rs.get("code") or "")
    addons = set(rs.get("addons") or [])

    # 1. Explicit form requested by caller/agent (e.g. "DPMF 10", "DPMF 14")
    if explicit_form_code:
        _add(explicit_form_code)

    # 2. Exact stage + route prescribed form set (zero cross-reference scraping from unrelated chunks)
    route_stage_overrides: dict[tuple[str, str], list[str]] = {
        ("DPM_DIRECT", "SANCTION_ORDER"): ["DPMF 1"],
        ("DPM_DIRECT", "SOC"): ["DPMF 1"],
        ("DPM_DIRECT", "SUPPLY_ORDER"): ["DPMF 1"],
        ("DPM_LPC", "SANCTION_ORDER"): ["DPMF 2"],
        ("DPM_LPC", "SOC"): ["DPMF 2"],
        ("DPM_LPC", "SUPPLY_ORDER"): ["DPMF 13", "DPMF 2"],
        ("DPM_EP", "SOC"): ["DPMF 6"],
        ("DPM_LTE", "SOC"): ["DPMF 3", "DPMF 5"],
        ("DPM_STE", "SOC"): ["DPMF 10", "DPMF 5"],
        ("DPM_STE", "SANCTION_ORDER"): ["DPMF 10", "DPMF 4", "DPMF 24"],
        ("DPM_STE", "RFP"): ["DPMF 11", "DPMF 4"],
        ("DPM_RC", "SUPPLY_ORDER"): ["DPMF 31"],
        ("DPM_FOREIGN", "SOC"): ["DPMF 5", "DPMF 20", "DPMF 21"],
        ("DPM_FOREIGN", "RFP"): ["DPMF 11", "APPENDIX J"],
        ("DPM_FOREIGN", "SUPPLY_ORDER"): ["DPMF 12", "DPMF 42", "DPMF 43"],
        ("DPM_ICT", "RFP"): ["DPMF 11", "APPENDIX L", "DPMF 46"],
        ("DPM_ICT", "SUPPLY_ORDER"): ["DPMF 12", "DPMF 46"],
        ("DPM_NON_CONSULT", "SOC"): ["DPMF 38", "DPMF 5"],
        ("DPM_NON_CONSULT", "RFP"): ["DPMF 38", "APPENDIX O", "APPENDIX M"],
        ("DPM_NON_CONSULT", "CST"): ["APPENDIX N"],
        ("G2G", "SUPPLY_ORDER"): [],  # Sovereign IGA/LoA replaces commercial DPMF forms
        ("FAST_TRACK", "CRV"): [],    # OEM CoC replaces pre-dispatch DPMF trials
    }

    default_stage_forms: dict[str, list[str]] = {
        "SOC": ["DPMF 5", "DPMF 7"],
        "QRS": ["DPMF 8"],
        "BAC": ["DPMF 9"],
        "IFA_CONCURRENCE": [],
        "AON": ["DPMF 24"],
        "RFP": ["DPMF 11"],
        "BID_OPENING": [],
        "TEC_REPORT": ["DPMF 23"],
        "CST": ["DPMF 25"],
        "CNC_MINUTES": ["DPMF 25"],
        "SANCTION_ORDER": ["DPMF 24"],
        "SUPPLY_ORDER": ["DPMF 13", "DPMF 15"],
        "INSPECTION_NOTE": ["DPMF 47", "DPMF 18"],
        "CRV": [],
        "CONTINGENT_BILL": ["DPMF 17"],
    }

    if (route_code, doc_type) in route_stage_overrides:
        for fc in route_stage_overrides[(route_code, doc_type)]:
            _add(fc)
    elif doc_type in default_stage_forms:
        for fc in default_stage_forms[doc_type]:
            _add(fc)

    # 3. Contextual route / Vol. II add-on attachments at the matching stage
    if doc_type == "RFP" and route_code == "DPM_OTE" and "integrity" in query_hint.lower():
        _add("DPMF 14")
    if "INDIGENISATION" in addons and doc_type in ("SOC", "RFP", "CST", "CNC_MINUTES", "SUPPLY_ORDER"):
        _add("DPMF 33")
        _add("DPMF 34")
    if "REFIT" in addons and doc_type == "RFP":
        ordered_codes = ["DPMF 39"] + [c for c in ("DPMF 40", "DPMF 41") if c in catalog]
    elif "REFIT" in addons and doc_type == "SUPPLY_ORDER":
        _add("DPMF 40")
        _add("DPMF 41")
    if "ICT_INFOSEC" in addons and doc_type in ("RFP", "TEC_REPORT", "SUPPLY_ORDER"):
        _add("APPENDIX L")
        _add("DPMF 46")
    if "CONSULTANCY" in addons and doc_type in ("RFP", "CST", "CNC_MINUTES"):
        _add("APPENDIX M" if doc_type == "RFP" else "APPENDIX N")
        if doc_type == "RFP":
            _add("APPENDIX O")

    # 4. RAG fallback ONLY if stage/route had no explicit form mapped above (matching clause header only)
    if db is not None and not ordered_codes and doc_type not in ("IFA_CONCURRENCE", "BID_OPENING", "CRV") and route_code != "G2G":
        rag_q = f"{doc_type.replace('_', ' ')} {rs.get('label', '')} format DPMF"
        for h in retrieve_rules(db, rag_q, top_k=3):
            if "vol" in h.document.lower():
                _add(h.clause)

    extracted: list[dict[str, Any]] = []
    for fc in ordered_codes[:max_forms]:
        item = extract_manual_form(fc)
        if item:
            extracted.append(item)
    return extracted


def get_manuals_status(db: Session) -> dict[str, Any]:
    """Return inventory of uploaded PDF manuals and active LangChain RAG index statistics."""
    _ensure_index_loaded(db)
    _, catalog = _ensure_vol2_catalog()
    return {
        "backend": _RAG.backend_label,
        "manuals_dir": MANUALS_DIR,
        "total_chunks": len(_RAG.docs),
        "manuals": _RAG.pdf_stats,
        "vol2_forms_indexed": len(catalog),
    }
