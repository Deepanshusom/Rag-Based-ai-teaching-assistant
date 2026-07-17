"""
backend/main.py — FastAPI application
Endpoints:
  POST /ingest/upload      Upload & ingest a video/audio file
  POST /ingest/youtube     Ingest from a YouTube URL
  GET  /ingest/status      List all ingested documents
  POST /chat               Ask a question (RAG pipeline)
  GET  /chat/history/{id}  Fetch session history
  GET  /health             Health check
"""

import json
import uuid
import shutil
import re
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import create_tables, get_db, Document, ChatSession, ChatMessage
from backend.vectorstore import add_chunks, collection_count
from backend.rag_graph import run_rag

# ── App setup ─────────────────────────────────────────────────────────────────
app = FastAPI(
    title="RAG Teaching Assistant API",
    description="LangChain + LangGraph + ChromaDB powered teaching assistant",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("./data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
def startup():
    create_tables()


# ── Schemas ───────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question:   str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    answer:          str
    sources:         list
    rewritten_query: str
    session_id:      str

class YouTubeRequest(BaseModel):
    url: str


# ── Helpers ───────────────────────────────────────────────────────────────────

def is_youtube_url(url: str) -> bool:
    pattern = r"(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)[\w\-]+"
    return bool(re.match(pattern, url))


def process_file(filepath: Path, doc_id: int, source_name: str = None):
    """Background task: transcribe → chunk → embed → store."""
    from backend.database import SessionLocal
    db = SessionLocal()
    doc = db.query(Document).filter(Document.id == doc_id).first()

    try:
        doc.status = "processing"
        db.commit()

        suffix     = filepath.suffix.lower()
        audio_path = filepath

        # ── Extract audio if video ────────────────────────────────────────────
        if suffix in {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv"}:
            from moviepy.editor import VideoFileClip
            mp3_path = filepath.with_suffix(".mp3")
            clip = VideoFileClip(str(filepath))
            clip.audio.write_audiofile(str(mp3_path), verbose=False, logger=None)
            clip.close()
            audio_path = mp3_path

        # ── Transcribe ────────────────────────────────────────────────────────
        import whisper
        model  = whisper.load_model(settings.whisper_model)
        result = model.transcribe(str(audio_path), verbose=False)
        segments = result["segments"]

        # ── Chunk ─────────────────────────────────────────────────────────────
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )

        display_name = source_name or filepath.name
        full_text    = " ".join(s["text"] for s in segments)
        raw_chunks   = splitter.split_text(full_text)
        total_dur    = segments[-1]["end"] if segments else 0
        chars_total  = len(full_text) or 1

        chunks, metadatas, ids = [], [], []
        char_pos = 0
        for i, chunk in enumerate(raw_chunks):
            start_ratio = char_pos / chars_total
            end_ratio   = (char_pos + len(chunk)) / chars_total
            chunks.append(chunk)
            metadatas.append({
                "source_file": display_name,
                "chunk_id":    i,
                "start_sec":   round(start_ratio * total_dur, 1),
                "end_sec":     round(end_ratio   * total_dur, 1),
            })
            ids.append(f"{filepath.stem}_chunk_{i}")
            char_pos += len(chunk)

        # ── Embed + store in ChromaDB ─────────────────────────────────────────
        add_chunks(chunks, metadatas, ids)

        doc.status      = "done"
        doc.chunk_count = len(chunks)
        db.commit()
        print(f"✅  Ingested {display_name}  ({len(chunks)} chunks)")

    except Exception as e:
        doc.status = "error"
        db.commit()
        print(f"❌  Error ingesting: {e}")
    finally:
        db.close()


def download_youtube_audio(url: str, output_dir: Path) -> tuple[Path, str]:
    """Download YouTube audio as MP3, return (filepath, video_title)."""
    import yt_dlp

    ydl_opts = {
        "format":           "bestaudio/best",
        "outtmpl":          str(output_dir / "%(id)s.%(ext)s"),
        "postprocessors":   [{
            "key":            "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "128",
        }],
        "quiet":            True,
        "no_warnings":      True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info     = ydl.extract_info(url, download=True)
        title    = info.get("title", info["id"])
        video_id = info["id"]

    audio_path = output_dir / f"{video_id}.mp3"
    return audio_path, title


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status":         "ok",
        "llm_provider":   settings.llm_provider,
        "chunks_indexed": collection_count(),
    }


# ── Ingest: File Upload ───────────────────────────────────────────────────────

@app.post("/ingest/upload")
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    allowed = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".mp3", ".wav"}
    suffix  = Path(file.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(400, f"Unsupported file type: {suffix}")

    dest = UPLOAD_DIR / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    existing = db.query(Document).filter(Document.filename == file.filename).first()
    if existing:
        existing.status = "pending"
        db.commit()
        doc = existing
    else:
        doc = Document(filename=file.filename, source_type="video")
        db.add(doc)
        db.commit()
        db.refresh(doc)

    background_tasks.add_task(process_file, dest, doc.id, file.filename)
    return {"message": f"File '{file.filename}' uploaded. Processing started.", "doc_id": doc.id}


# ── Ingest: YouTube URL ───────────────────────────────────────────────────────

@app.post("/ingest/youtube")
async def ingest_youtube(
    req: YouTubeRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    if not is_youtube_url(req.url):
        raise HTTPException(400, "Invalid YouTube URL. Supported: youtube.com/watch?v=... or youtu.be/...")

    # Check duplicate by URL stored as filename
    existing = db.query(Document).filter(Document.filename == req.url).first()
    if existing and existing.status == "done":
        return {"message": "This YouTube video is already ingested.", "doc_id": existing.id}

    # Create DB record immediately
    doc = existing or Document(filename=req.url, source_type="youtube")
    if not existing:
        db.add(doc)
    else:
        doc.status = "pending"
    db.commit()
    db.refresh(doc)

    # Download + process in background
    def download_and_process(url: str, doc_id: int):
        from backend.database import SessionLocal
        db2 = SessionLocal()
        try:
            doc2 = db2.query(Document).filter(Document.id == doc_id).first()
            doc2.status = "downloading"
            db2.commit()
            audio_path, title = download_youtube_audio(url, UPLOAD_DIR)

            # Use title only if no other doc has that filename
            display_name = f"[YT] {title[:80]}"
            existing = db2.query(Document).filter(
                Document.filename == display_name,
                Document.id != doc_id
            ).first()
            if not existing:
                doc2.filename = display_name
            db2.commit()
            db2.close()
            process_file(audio_path, doc_id, source_name=display_name)
        except Exception as e:
            db2.rollback()
            doc2 = db2.query(Document).filter(Document.id == doc_id).first()
            if doc2:
                doc2.status = "error"
                db2.commit()
            db2.close()
            print(f"❌  YouTube download error: {e}")

    background_tasks.add_task(download_and_process, req.url, doc.id)
    return {"message": "YouTube video queued for download and processing.", "doc_id": doc.id}


# ── Ingest: Status ────────────────────────────────────────────────────────────

@app.get("/ingest/status")
def ingest_status(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [
        {
            "id":          d.id,
            "filename":    d.filename,
            "status":      d.status,
            "chunk_count": d.chunk_count,
            "created_at":  d.created_at.isoformat(),
        }
        for d in docs
    ]


# ── Chat ──────────────────────────────────────────────────────────────────────

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    if collection_count() == 0:
        raise HTTPException(400, "No documents indexed yet. Please upload files or add a YouTube URL first.")

    session_id = req.session_id or str(uuid.uuid4())
    session    = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
    if not session:
        session = ChatSession(session_id=session_id, title=req.question[:60])
        db.add(session)
        db.commit()

    result = run_rag(req.question)

    db.add(ChatMessage(session_id=session_id, role="user",      content=req.question))
    db.add(ChatMessage(session_id=session_id, role="assistant", content=result["answer"],
                       sources=json.dumps(result["sources"])))
    db.commit()

    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        rewritten_query=result["rewritten_query"],
        session_id=session_id,
    )


@app.get("/chat/history/{session_id}")
def chat_history(session_id: str, db: Session = Depends(get_db)):
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    return [
        {
            "role":       m.role,
            "content":    m.content,
            "sources":    json.loads(m.sources or "[]"),
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]


@app.get("/chat/sessions")
def list_sessions(db: Session = Depends(get_db)):
    sessions = db.query(ChatSession).order_by(ChatSession.created_at.desc()).limit(20).all()
    return [{"session_id": s.session_id, "title": s.title, "created_at": s.created_at.isoformat()}
            for s in sessions]
