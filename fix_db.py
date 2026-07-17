from backend.database import SessionLocal, Document

db = SessionLocal()
docs = db.query(Document).filter(Document.status.in_(["error", "pending"])).all()
for d in docs:
    print(f"Deleting: {d.filename} ({d.status})")
    db.delete(d)
db.commit()
db.close()
print("Done!")