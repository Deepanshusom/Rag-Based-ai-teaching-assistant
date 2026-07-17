@echo off
:: ── RAG Teaching Assistant v2 – uv-powered setup (Windows) ──────────────────

echo.
echo ╔═══════════════════════════════════════════════════════════╗
echo ║   RAG Teaching Assistant v2 - Setup (uv)                 ║
echo ║   Stack: FastAPI + LangGraph + ChromaDB + Streamlit      ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.

:: ── Install uv if missing ─────────────────────────────────────────────────────
where uv >nul 2>&1
IF ERRORLEVEL 1 (
    echo 📦  uv not found - installing uv ...
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    echo ✅  uv installed
) ELSE (
    FOR /F "tokens=*" %%i IN ('uv --version') DO echo ✅  %%i found
)

:: ── Pin Python 3.11 and create venv ──────────────────────────────────────────
echo.
echo 🐍  Installing Python 3.11 via uv ...
uv python install 3.11

echo.
echo ⚡  Creating virtual environment + installing all dependencies...
echo     (This may take a few minutes on first run)
echo.
uv sync --python 3.11

:: ── Copy .env if missing ──────────────────────────────────────────────────────
IF NOT EXIST ".env" (
    copy .env.example .env >nul
    echo.
    echo 📝  Created .env from .env.example
    echo     ⚠️  Open .env and set your GOOGLE_API_KEY before running!
) ELSE (
    echo ⏭  .env already exists - skipping.
)

:: ── Done ─────────────────────────────────────────────────────────────────────
echo.
echo ╔═══════════════════════════════════════════════════════════╗
echo ║   ✅  Setup Complete!                                     ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.
echo   Next steps:
echo     1. Add GOOGLE_API_KEY to .env
echo     2. Start PostgreSQL (or update DATABASE_URL in .env)
echo     3. Run the app:
echo.
echo        Terminal 1:  uv run uvicorn backend.main:app --reload
echo        Terminal 2:  uv run streamlit run frontend/app.py
echo.
pause
