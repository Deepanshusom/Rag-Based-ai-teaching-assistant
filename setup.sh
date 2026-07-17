#!/bin/bash
# ── RAG Teaching Assistant v2 – uv-powered setup (Linux / macOS) ─────────────

set -e

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║   RAG Teaching Assistant v2 - Setup (uv)                 ║"
echo "║   Stack: FastAPI + LangGraph + ChromaDB + Streamlit      ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# ── Install uv ────────────────────────────────────────────────────────────────
if ! command -v uv &>/dev/null; then
    echo "📦  Installing uv ..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi
echo "✅  uv $(uv --version)"

# ── Python 3.11 + venv ────────────────────────────────────────────────────────
echo "🐍  Installing Python 3.11 via uv ..."
uv python install 3.11

echo ""
echo "⚡  Creating virtual environment + installing dependencies ..."
uv sync --python 3.11

# ── .env ──────────────────────────────────────────────────────────────────────
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "📝  Created .env — add your GOOGLE_API_KEY before running!"
else
    echo "⏭  .env exists — skipping."
fi

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║   ✅  Setup Complete!                                     ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "  Next steps:"
echo "    1. Add GOOGLE_API_KEY to .env"
echo "    2. Start PostgreSQL (or update DATABASE_URL in .env)"
echo "    3. Run the app:"
echo ""
echo "     Terminal 1:  uv run uvicorn backend.main:app --reload"
echo "     Terminal 2:  uv run streamlit run frontend/app.py"
echo ""
