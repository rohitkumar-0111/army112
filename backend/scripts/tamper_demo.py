"""
Demonstrates database immutability triggers and SHA-256 hash-chain detection:
  1. Attempts a normal UPDATE on `note` -> blocked by immutability trigger.
  2. Uses trigger bypass to tamper Note 13, verifies chain catches it, and restores Note 13 cleanly.
"""
from sqlalchemy import text
from app.db.crypto import compute_note_hash
from app.db.migrations import SQLITE_TRIGGERS
from app.db.models import Note
from app.db.session import IS_SQLITE, SessionLocal, engine


def verify_all_chains(db):
    broken = []
    case_ids = [r[0] for r in db.query(Note.case_id).distinct().all()]
    for cid in case_ids:
        notes = db.query(Note).filter(Note.case_id == cid).order_by(Note.note_no.asc()).all()
        prev = "GENESIS"
        for n in notes:
            expected = compute_note_hash(prev, n.note_no, n.author_appointment, n.text, n.signed_at)
            if n.prev_hash != prev or n.hash != expected:
                broken.append({"table": "note", "case_id": cid, "note_no": n.note_no})
            prev = n.hash
    return {"status": "TAMPERED" if broken else "VALID", "broken": broken}


def _update_note_bypassing_trigger(new_text: str):
    with engine.begin() as conn:
        if IS_SQLITE:
            conn.execute(text("DROP TRIGGER IF EXISTS trg_note_immutable_upd"))
            conn.execute(text("UPDATE note SET text = :txt WHERE case_id = 'PR-0412' AND note_no = 13"), {"txt": new_text})
            conn.execute(text(SQLITE_TRIGGERS[0]))
        else:
            conn.execute(text("ALTER TABLE note DISABLE TRIGGER trg_note_immutable"))
            conn.execute(text("UPDATE note SET text = :txt WHERE case_id = 'PR-0412' AND note_no = 13"), {"txt": new_text})
            conn.execute(text("ALTER TABLE note ENABLE TRIGGER trg_note_immutable"))


def run_tamper_demo():
    print("1. Attempting normal UPDATE on note 13 (should fail due to trigger)...")
    try:
        with engine.begin() as conn:
            conn.execute(text("UPDATE note SET text = 'TAMPERED' WHERE case_id = 'PR-0412' AND note_no = 13"))
    except Exception as e:
        print("   BLOCKED AS EXPECTED:", str(e).splitlines()[0])

    db = SessionLocal()
    orig_text = db.query(Note).filter(Note.case_id == "PR-0412", Note.note_no == 13).first().text
    db.close()

    print("2. Simulating trigger bypass to alter Note 13...")
    _update_note_bypassing_trigger("SILENTLY ALTERED AMOUNT")

    db = SessionLocal()
    res = verify_all_chains(db)
    print("3. Verify-Chain result after tamper:", res)
    db.close()

    print("4. Restoring original Note 13 text...")
    _update_note_bypassing_trigger(orig_text)

    db = SessionLocal()
    print("5. Verify-Chain result after restore:", verify_all_chains(db))
    db.close()


if __name__ == "__main__":
    run_tamper_demo()
