"""CLI helper to index all PDFs in d:\\mas\\backend\\manuals\\ into the LangChain FAISS + TF-IDF index."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal
from app.services.rag_engine import MANUALS_DIR, rebuild_rag_index


def main():
    t0 = time.time()
    pdfs = [f for f in os.listdir(MANUALS_DIR) if f.lower().endswith(".pdf")]
    print(f"Scanning {MANUALS_DIR} ({len(pdfs)} PDFs found)...")
    db = SessionLocal()
    try:
        res = rebuild_rag_index(db)
    finally:
        db.close()
    dt = round(time.time() - t0, 2)
    print(f"Indexed in {dt}s | Backend: {res['backend']} | Total chunks: {res['total_chunks']}")
    for m in res["manuals"]:
        print(f"  - {m['filename']}: {m['pages']} pages -> {m['chunks']} chunks ({m['size_kb']} KB)")


if __name__ == "__main__":
    main()
