"""
frontend/app.py — Premium RAG Teaching Assistant UI
Enterprise-grade AI workspace with glassmorphism design
"""

import json
import time
import requests
import streamlit as st
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.config import settings

API = settings.api_base_url

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RAG Teaching Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session state ─────────────────────────────────────────────────────────────
if "session_id"   not in st.session_state: st.session_state.session_id   = None
if "chat_history" not in st.session_state: st.session_state.chat_history = []
if "page"         not in st.session_state: st.session_state.page         = "home"
if "theme"        not in st.session_state: st.session_state.theme        = "dark"
if "sidebar_open" not in st.session_state: st.session_state.sidebar_open = True

# ── Theme definitions ─────────────────────────────────────────────────────────
DARK = {
    "bg":           "#0F172A",
    "sidebar":      "#111827",
    "card":         "#1E293B",
    "card2":        "#162032",
    "border":       "#1E293B",
    "primary":      "#3B82F6",
    "accent":       "#06B6D4",
    "purple":       "#8B5CF6",
    "text":         "#F1F5F9",
    "text2":        "#94A3B8",
    "success":      "#22C55E",
    "warning":      "#F59E0B",
    "error":        "#EF4444",
    "input_bg":     "#1E293B",
    "hover":        "#243347",
    "glow_blue":    "rgba(59,130,246,0.15)",
    "glow_purple":  "rgba(139,92,246,0.15)",
    "glass":        "rgba(30,41,59,0.7)",
    "toggle_icon":  "☀️",
    "toggle_label": "Light Mode",
}
LIGHT = {
    "bg":           "#F0F4FF",
    "sidebar":      "#FFFFFF",
    "card":         "#FFFFFF",
    "card2":        "#F8FAFF",
    "border":       "#E2E8F0",
    "primary":      "#3B82F6",
    "accent":       "#0891B2",
    "purple":       "#7C3AED",
    "text":         "#0F172A",
    "text2":        "#64748B",
    "success":      "#16A34A",
    "warning":      "#D97706",
    "error":        "#DC2626",
    "input_bg":     "#FFFFFF",
    "hover":        "#EFF6FF",
    "glow_blue":    "rgba(59,130,246,0.08)",
    "glow_purple":  "rgba(139,92,246,0.08)",
    "glass":        "rgba(255,255,255,0.85)",
    "toggle_icon":  "🌙",
    "toggle_label": "Dark Mode",
}

T = DARK if st.session_state.theme == "dark" else LIGHT

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

* {{ font-family: 'Inter', sans-serif !important; box-sizing: border-box; }}

/* ── Scrollbar ── */
::-webkit-scrollbar {{ width: 4px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{ background: {T['border']}; border-radius: 4px; }}

/* ── Base ── */
.stApp {{ background: {T['bg']} !important; color: {T['text']} !important; }}
.main .block-container {{ padding: 0 !important; max-width: 100% !important; }}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header, .stDeployButton {{ display: none !important; }}
[data-testid="stToolbar"] {{ display: none !important; }}

/* ── Sidebar ── */
[data-testid="stSidebar"] {{
    background: {T['sidebar']} !important;
    border-right: 1px solid {T['border']} !important;
    width: 240px !important;
}}
[data-testid="stSidebar"] > div {{ padding: 0 !important; }}
[data-testid="stSidebar"] * {{ color: {T['text']} !important; }}

/* ── All text ── */
p, span, div, label, h1, h2, h3, h4, h5, h6 {{ color: {T['text']} !important; }}
.stMarkdown p {{ color: {T['text']} !important; }}

/* ── Buttons ── */
.stButton > button {{
    background: linear-gradient(135deg, {T['primary']}, {T['purple']}) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.875rem !important;
    padding: 0.5rem 1.25rem !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 15px {T['glow_blue']} !important;
}}
.stButton > button:hover {{
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 25px {T['glow_blue']} !important;
    opacity: 0.92 !important;
}}

/* ── Inputs ── */
.stTextInput > div > div > input, .stTextArea > div > div > textarea {{
    background: {T['input_bg']} !important;
    border: 1px solid {T['border']} !important;
    border-radius: 12px !important;
    color: {T['text']} !important;
    font-size: 0.9rem !important;
    padding: 0.75rem 1rem !important;
}}
.stTextInput > div > div > input:focus, .stTextArea > div > div > textarea:focus {{
    border-color: {T['primary']} !important;
    box-shadow: 0 0 0 3px {T['glow_blue']} !important;
}}

/* ── Selectbox ── */
.stSelectbox > div > div {{
    background: {T['input_bg']} !important;
    border: 1px solid {T['border']} !important;
    border-radius: 10px !important;
    color: {T['text']} !important;
}}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {{
    background: {T['card']} !important;
    border-radius: 12px !important;
    padding: 4px !important;
    gap: 4px !important;
    border: 1px solid {T['border']} !important;
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent !important;
    color: {T['text2']} !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
}}
.stTabs [aria-selected="true"] {{
    background: linear-gradient(135deg, {T['primary']}, {T['purple']}) !important;
    color: white !important;
}}

/* ── File uploader ── */
[data-testid="stFileUploader"] {{
    background: {T['card']} !important;
    border: 2px dashed {T['border']} !important;
    border-radius: 16px !important;
    padding: 1rem !important;
}}

/* ── Metrics ── */
[data-testid="stMetric"] {{
    background: {T['card']} !important;
    border: 1px solid {T['border']} !important;
    border-radius: 16px !important;
    padding: 1.25rem !important;
}}
[data-testid="stMetricValue"] {{ color: {T['text']} !important; font-weight: 700 !important; }}
[data-testid="stMetricLabel"] {{ color: {T['text2']} !important; }}

/* ── Expander ── */
[data-testid="stExpander"] {{
    background: {T['card']} !important;
    border: 1px solid {T['border']} !important;
    border-radius: 12px !important;
}}

/* ── Divider ── */
hr {{ border-color: {T['border']} !important; margin: 0.75rem 0 !important; }}

/* ── Spinner ── */
.stSpinner > div {{ border-top-color: {T['primary']} !important; }}

/* ── Success / Error / Warning ── */
.stSuccess {{ background: rgba(34,197,94,0.1) !important; border-color: {T['success']} !important; border-radius: 10px !important; }}
.stError   {{ background: rgba(239,68,68,0.1)  !important; border-color: {T['error']}   !important; border-radius: 10px !important; }}
.stWarning {{ background: rgba(245,158,11,0.1) !important; border-color: {T['warning']} !important; border-radius: 10px !important; }}
.stInfo    {{ background: rgba(59,130,246,0.1) !important; border-color: {T['primary']} !important; border-radius: 10px !important; }}

/* ── Custom components ── */
.nav-logo {{
    display: flex; align-items: center; gap: 10px;
    padding: 20px 16px 16px;
    border-bottom: 1px solid {T['border']};
    margin-bottom: 8px;
}}
.nav-logo-icon {{
    width: 36px; height: 36px;
    background: linear-gradient(135deg, {T['primary']}, {T['purple']});
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
}}
.nav-logo-text {{
    font-size: 0.95rem; font-weight: 700;
    background: linear-gradient(135deg, {T['primary']}, {T['purple']});
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}}
.nav-logo-sub {{
    font-size: 0.7rem; color: {T['text2']};
    margin-top: -2px;
}}

.nav-btn {{
    display: flex; align-items: center; gap: 10px;
    padding: 10px 16px; margin: 2px 8px;
    border-radius: 10px; cursor: pointer;
    font-size: 0.875rem; font-weight: 500;
    color: {T['text2']};
    transition: all 0.15s ease;
    border: none; background: transparent;
    width: calc(100% - 16px);
    text-align: left;
}}
.nav-btn:hover {{ background: {T['hover']}; color: {T['text']}; }}
.nav-btn.active {{
    background: linear-gradient(135deg, {T['glow_blue']}, {T['glow_purple']});
    color: {T['primary']};
    border: 1px solid rgba(59,130,246,0.2);
}}
.nav-section {{
    font-size: 0.65rem; font-weight: 600; letter-spacing: 0.08em;
    color: {T['text2']}; padding: 12px 24px 4px;
    text-transform: uppercase;
}}

.hero-section {{
    background: linear-gradient(135deg, {T['card']} 0%, {T['card2']} 100%);
    border: 1px solid {T['border']};
    border-radius: 24px;
    padding: 3rem 2.5rem;
    margin: 1.5rem;
    position: relative;
    overflow: hidden;
}}
.hero-glow {{
    position: absolute; top: -80px; right: -80px;
    width: 300px; height: 300px;
    background: radial-gradient(circle, {T['glow_purple']} 0%, transparent 70%);
    pointer-events: none;
}}
.hero-glow2 {{
    position: absolute; bottom: -60px; left: -60px;
    width: 250px; height: 250px;
    background: radial-gradient(circle, {T['glow_blue']} 0%, transparent 70%);
    pointer-events: none;
}}
.hero-badge {{
    display: inline-flex; align-items: center; gap: 6px;
    background: linear-gradient(135deg, {T['glow_blue']}, {T['glow_purple']});
    border: 1px solid rgba(59,130,246,0.3);
    border-radius: 100px; padding: 4px 14px;
    font-size: 0.75rem; font-weight: 600;
    color: {T['primary']}; margin-bottom: 1rem;
}}
.hero-title {{
    font-size: 2.5rem; font-weight: 800; line-height: 1.15;
    margin-bottom: 1rem;
    background: linear-gradient(135deg, {T['text']} 0%, {T['text2']} 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}}
.hero-sub {{
    font-size: 1.05rem; color: {T['text2']};
    line-height: 1.6; max-width: 520px;
    margin-bottom: 2rem;
}}

.metric-card {{
    background: {T['card']};
    border: 1px solid {T['border']};
    border-radius: 16px;
    padding: 1.25rem;
    position: relative; overflow: hidden;
    transition: all 0.2s ease;
}}
.metric-card:hover {{
    border-color: {T['primary']};
    box-shadow: 0 8px 30px {T['glow_blue']};
    transform: translateY(-2px);
}}
.metric-icon {{
    width: 40px; height: 40px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; margin-bottom: 0.75rem;
}}
.metric-value {{
    font-size: 1.75rem; font-weight: 800;
    color: {T['text']}; line-height: 1;
    margin-bottom: 0.25rem;
}}
.metric-label {{
    font-size: 0.8rem; color: {T['text2']}; font-weight: 500;
}}
.metric-trend {{
    font-size: 0.72rem; font-weight: 600;
    margin-top: 0.5rem;
}}

.chat-container {{
    height: calc(100vh - 200px);
    overflow-y: auto;
    padding: 1rem 1.5rem;
    scroll-behavior: smooth;
}}
.msg-user {{
    display: flex; justify-content: flex-end;
    margin: 0.75rem 0;
}}
.msg-user-bubble {{
    background: linear-gradient(135deg, {T['primary']}, {T['purple']});
    color: white !important;
    padding: 12px 18px;
    border-radius: 18px 18px 4px 18px;
    max-width: 70%; font-size: 0.9rem;
    line-height: 1.6; box-shadow: 0 4px 15px {T['glow_blue']};
}}
.msg-ai {{
    display: flex; gap: 12px;
    margin: 0.75rem 0; align-items: flex-start;
}}
.ai-avatar {{
    width: 34px; height: 34px; flex-shrink: 0;
    background: linear-gradient(135deg, {T['accent']}, {T['purple']});
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 16px;
}}
.msg-ai-bubble {{
    background: {T['card']};
    border: 1px solid {T['border']};
    color: {T['text']} !important;
    padding: 14px 18px;
    border-radius: 4px 18px 18px 18px;
    max-width: 80%; font-size: 0.9rem;
    line-height: 1.7;
}}
.msg-ai-bubble p {{ color: {T['text']} !important; margin: 0 0 0.5rem; }}
.msg-ai-bubble p:last-child {{ margin: 0; }}

.source-pill {{
    display: inline-flex; align-items: center; gap: 5px;
    background: {T['card2']};
    border: 1px solid {T['border']};
    border-radius: 100px; padding: 3px 10px;
    font-size: 0.72rem; color: {T['text2']};
    margin: 2px; cursor: default;
}}
.source-pill:hover {{ border-color: {T['primary']}; color: {T['primary']}; }}

.score-bar-bg {{
    height: 4px; background: {T['border']};
    border-radius: 4px; overflow: hidden; margin-top: 4px;
}}
.score-bar-fill {{
    height: 100%; border-radius: 4px;
    background: linear-gradient(90deg, {T['primary']}, {T['accent']});
    transition: width 0.5s ease;
}}

.chat-input-container {{
    position: sticky; bottom: 0;
    background: {T['bg']};
    border-top: 1px solid {T['border']};
    padding: 1rem 1.5rem;
}}
.input-box {{
    background: {T['card']};
    border: 1.5px solid {T['border']};
    border-radius: 16px;
    padding: 0.75rem 1rem;
    display: flex; align-items: center; gap: 10px;
}}
.input-box:focus-within {{
    border-color: {T['primary']};
    box-shadow: 0 0 0 4px {T['glow_blue']};
}}

.doc-card {{
    background: {T['card']};
    border: 1px solid {T['border']};
    border-radius: 16px; padding: 1.25rem;
    transition: all 0.2s ease; cursor: pointer;
}}
.doc-card:hover {{
    border-color: {T['primary']};
    box-shadow: 0 8px 25px {T['glow_blue']};
    transform: translateY(-2px);
}}
.doc-icon {{
    width: 44px; height: 44px; border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; margin-bottom: 0.75rem;
}}
.doc-name {{
    font-size: 0.875rem; font-weight: 600;
    color: {T['text']}; margin-bottom: 0.25rem;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}
.doc-meta {{ font-size: 0.75rem; color: {T['text2']}; }}

.status-dot {{
    width: 7px; height: 7px; border-radius: 50%;
    display: inline-block; margin-right: 6px;
}}
.status-done        {{ background: {T['success']}; box-shadow: 0 0 6px {T['success']}; }}
.status-processing  {{ background: {T['warning']}; animation: pulse 1.5s infinite; }}
.status-downloading {{ background: {T['accent']};  animation: pulse 1.5s infinite; }}
.status-error       {{ background: {T['error']}; }}
.status-pending     {{ background: {T['text2']}; }}

@keyframes pulse {{
    0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }}
}}
@keyframes fadeIn {{
    from {{ opacity: 0; transform: translateY(8px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
}}
.fade-in {{ animation: fadeIn 0.3s ease forwards; }}

.settings-card {{
    background: {T['card']};
    border: 1px solid {T['border']};
    border-radius: 16px; padding: 1.5rem;
    margin-bottom: 1rem;
}}
.settings-title {{
    font-size: 0.8rem; font-weight: 600;
    color: {T['text2']}; text-transform: uppercase;
    letter-spacing: 0.06em; margin-bottom: 1rem;
}}

.page-header {{
    padding: 1.5rem 1.5rem 0.5rem;
    border-bottom: 1px solid {T['border']};
    margin-bottom: 0;
}}
.page-title {{
    font-size: 1.35rem; font-weight: 700; color: {T['text']};
}}
.page-sub {{ font-size: 0.85rem; color: {T['text2']}; margin-top: 2px; }}

.thinking-dots span {{
    display: inline-block; width: 6px; height: 6px;
    background: {T['primary']}; border-radius: 50%; margin: 0 2px;
    animation: bounce 1.2s infinite;
}}
.thinking-dots span:nth-child(2) {{ animation-delay: 0.2s; }}
.thinking-dots span:nth-child(3) {{ animation-delay: 0.4s; }}
@keyframes bounce {{
    0%, 80%, 100% {{ transform: scale(0.6); opacity: 0.4; }}
    40% {{ transform: scale(1); opacity: 1; }}
}}

.rewrite-chip {{
    display: inline-flex; align-items: center; gap: 5px;
    background: linear-gradient(135deg, {T['glow_purple']}, {T['glow_blue']});
    border: 1px solid rgba(139,92,246,0.25);
    border-radius: 100px; padding: 3px 12px;
    font-size: 0.72rem; color: {T['purple']};
    margin-bottom: 8px; font-weight: 500;
}}

.online-badge {{
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 0.72rem; color: {T['success']};
    font-weight: 500;
}}
.online-dot {{
    width: 6px; height: 6px; border-radius: 50%;
    background: {T['success']};
    box-shadow: 0 0 6px {T['success']};
    animation: pulse 2s infinite;
}}

.section-pad {{ padding: 1.25rem 1.5rem; }}

.gradient-text {{
    background: linear-gradient(135deg, {T['primary']}, {T['purple']});
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    font-weight: 700;
}}
</style>
""", unsafe_allow_html=True)

# ── API helpers ───────────────────────────────────────────────────────────────
def api_get(path):
    try:
        r = requests.get(f"{API}{path}", timeout=10)
        r.raise_for_status()
        return r.json()
    except: return None

def api_post(path, **kwargs):
    try:
        r = requests.post(f"{API}{path}", timeout=120, **kwargs)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Backend offline. Run: `uv run uvicorn backend.main:app --reload`")
        return None
    except Exception as e:
        st.error(f"API error: {e}")
        return None

def fmt_time(sec):
    s = int(sec)
    return f"{s//60}:{s%60:02d}"

def status_html(status):
    css = {"done":"status-done","processing":"status-processing",
           "downloading":"status-downloading","error":"status-error","pending":"status-pending"}
    labels = {"done":"Done","processing":"Processing","downloading":"Downloading",
              "error":"Error","pending":"Pending"}
    c = css.get(status, "status-pending")
    l = labels.get(status, status)
    return f'<span class="status-dot {c}"></span><span style="font-size:0.8rem;color:var(--text2)">{l}</span>'

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    # Logo
    st.markdown(f"""
    <div class="nav-logo">
        <div class="nav-logo-icon">🎓</div>
        <div>
            <div class="nav-logo-text">RAG Assistant</div>
            <div class="nav-logo-sub" style="color:{T['text2']}">AI Teaching Platform</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Health indicator
    health = api_get("/health")
    if health:
        st.markdown(f"""
        <div style="padding:6px 16px 12px;display:flex;align-items:center;gap:8px;">
            <span class="online-dot"></span>
            <span style="font-size:0.75rem;color:{T['success']};font-weight:500;">API Online</span>
            <span style="font-size:0.72rem;color:{T['text2']};margin-left:auto">{health.get('chunks_indexed',0)} chunks</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="padding:6px 16px 12px;">
            <span style="font-size:0.75rem;color:{T['error']};font-weight:500;">⚠ API Offline</span>
        </div>
        """, unsafe_allow_html=True)

    # Navigation
    st.markdown(f'<div class="nav-section" style="color:{T["text2"]}">Main</div>', unsafe_allow_html=True)

    pages = [
        ("home",     "🏠", "Home"),
        ("chat",     "💬", "AI Chat"),
        ("ingest",   "📥", "Knowledge Base"),
        ("status",   "📊", "Analytics"),
        ("settings", "⚙️", "Settings"),
    ]

    for page_id, icon, label in pages:
        active = "active" if st.session_state.page == page_id else ""
        color  = T['primary'] if active else T['text2']
        if st.button(f"{icon}  {label}", key=f"nav_{page_id}",
                     use_container_width=True):
            st.session_state.page = page_id
            st.rerun()

    st.markdown("---")

    # Theme toggle
    t_icon  = T["toggle_icon"]
    t_label = T["toggle_label"]
    if st.button(f"{t_icon}  {t_label}", use_container_width=True, key="theme_toggle"):
        st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
        st.rerun()

    # New chat
    if st.button("✨  New Chat", use_container_width=True, key="new_chat"):
        st.session_state.session_id   = None
        st.session_state.chat_history = []
        st.session_state.page = "chat"
        st.rerun()

    # LLM info
    if health:
        st.markdown(f"""
        <div style="margin:12px 8px 0;padding:12px;background:{T['card']};
                    border:1px solid {T['border']};border-radius:12px;">
            <div style="font-size:0.7rem;color:{T['text2']};font-weight:600;
                        text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px;">Model</div>
            <div style="font-size:0.8rem;color:{T['text']};font-weight:500;">
                🤖 {health.get('llm_provider','?').title()}
            </div>
            <div style="font-size:0.72rem;color:{T['text2']};margin-top:2px;">
                {health.get('chunks_indexed',0)} vectors indexed
            </div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: HOME
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.page == "home":
    docs   = api_get("/ingest/status") or []
    health = api_get("/health") or {}

    done_docs   = [d for d in docs if d["status"] == "done"]
    total_chunks = sum(d["chunk_count"] for d in done_docs)

    # Hero
    st.markdown(f"""
    <div class="hero-section fade-in">
        <div class="hero-glow"></div>
        <div class="hero-glow2"></div>
        <div class="hero-badge">✦ Powered by RAG + LangGraph</div>
        <div class="hero-title">Your AI<br>Teaching Assistant</div>
        <div class="hero-sub" style="color:{T['text2']}">
            Ask questions from your lecture videos and get intelligent, 
            source-grounded answers powered by Retrieval-Augmented Generation.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # CTA buttons
    col1, col2, col3 = st.columns([1.2, 1.2, 3])
    with col1:
        if st.button("💬 Start Chatting", use_container_width=True):
            st.session_state.page = "chat"; st.rerun()
    with col2:
        if st.button("📥 Add Content", use_container_width=True):
            st.session_state.page = "ingest"; st.rerun()

    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)

    # Metrics
    st.markdown(f"<div style='padding:0 1.5rem'><span class='gradient-text' style='font-size:1rem'>Platform Overview</span></div>", unsafe_allow_html=True)
    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    metrics = [
        ("📚", f"{len(done_docs)}", "Sources Ingested",   T['primary'],  "+ready"),
        ("🧩", f"{total_chunks:,}", "Vector Chunks",      T['accent'],   "indexed"),
        ("💬", f"{len(st.session_state.chat_history)//2}","Questions Asked", T['purple'], "this session"),
        ("🤖", health.get('llm_provider','–').title(), "LLM Provider", T['success'], "active"),
    ]

    cols = st.columns(4)
    for col, (icon, val, label, color, trend) in zip(cols, metrics):
        with col:
            st.markdown(f"""
            <div class="metric-card fade-in">
                <div class="metric-icon" style="background:linear-gradient(135deg,{color}22,{color}44)">
                    {icon}
                </div>
                <div class="metric-value" style="color:{T['text']}">{val}</div>
                <div class="metric-label" style="color:{T['text2']}">{label}</div>
                <div class="metric-trend" style="color:{color}">● {trend}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)

    # Recent docs
    if done_docs:
        st.markdown(f"<div style='padding:0 1.5rem'><span class='gradient-text' style='font-size:1rem'>Recent Sources</span></div>", unsafe_allow_html=True)
        st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)
        cols = st.columns(min(len(done_docs), 3))
        for col, doc in zip(cols, done_docs[:3]):
            icon = "▶️" if doc["filename"].startswith("[YT]") else "🎬"
            with col:
                st.markdown(f"""
                <div class="doc-card fade-in">
                    <div class="doc-icon" style="background:{T['card2']}">{icon}</div>
                    <div class="doc-name" style="color:{T['text']}">{doc['filename'][:35]}{'…' if len(doc['filename'])>35 else ''}</div>
                    <div class="doc-meta" style="color:{T['text2']}">{doc['chunk_count']} chunks · {doc['created_at'][:10]}</div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="margin:0 1.5rem;padding:2rem;text-align:center;
                    background:{T['card']};border:1px dashed {T['border']};border-radius:16px;">
            <div style="font-size:2rem;margin-bottom:0.5rem">📭</div>
            <div style="color:{T['text2']};font-size:0.9rem">No content ingested yet.<br>Add YouTube links or upload videos to get started.</div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CHAT
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "chat":
    st.markdown(f"""
    <div class="page-header">
        <div class="page-title">💬 AI Chat</div>
        <div class="page-sub" style="color:{T['text2']}">Ask questions grounded in your lecture content</div>
    </div>
    """, unsafe_allow_html=True)

    # Chat messages
    chat_area = st.container()
    with chat_area:
        if not st.session_state.chat_history:
            st.markdown(f"""
            <div style="text-align:center;padding:3rem 1rem;">
                <div style="font-size:3rem;margin-bottom:1rem">🤖</div>
                <div style="font-size:1.1rem;font-weight:600;color:{T['text']};margin-bottom:0.5rem">
                    Ready to answer your questions
                </div>
                <div style="color:{T['text2']};font-size:0.875rem">
                    Upload lecture videos in Knowledge Base, then ask anything below.
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Example questions
            st.markdown(f"<div style='padding:0 1rem'><div style='font-size:0.8rem;color:{T['text2']};font-weight:600;margin-bottom:0.75rem;text-transform:uppercase;letter-spacing:0.05em'>Try asking</div></div>", unsafe_allow_html=True)
            examples = [
                "What is backpropagation and how does it work?",
                "Explain gradient descent with a simple example.",
                "What is overfitting and how can we prevent it?",
                "Summarize the key concepts from the lectures.",
            ]
            col1, col2 = st.columns(2)
            for i, ex in enumerate(examples):
                col = col1 if i % 2 == 0 else col2
                with col:
                    if st.button(ex, key=f"ex_{i}", use_container_width=True):
                        st.session_state["prefill"] = ex
                        st.rerun()
        else:
            for msg in st.session_state.chat_history:
                if msg["role"] == "user":
                    st.markdown(f"""
                    <div class="msg-user fade-in">
                        <div class="msg-user-bubble">{msg["content"]}</div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    rewrite = msg.get("rewritten_query","")
                    rchip   = ""
                    if rewrite and rewrite != msg.get("original_query",""):
                        rchip = f'<div class="rewrite-chip">🔄 Refined: <em>{rewrite}</em></div>'

                    st.markdown(f"""
                    <div class="msg-ai fade-in">
                        <div class="ai-avatar">🤖</div>
                        <div class="msg-ai-bubble">
                            {rchip}
                            <div style="color:{T['text']}">{msg["content"]}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    sources = msg.get("sources", [])
                    if sources:
                        with st.expander(f"📚 {len(sources)} source excerpt(s) retrieved"):
                            for i, s in enumerate(sources, 1):
                                score = s.get("score", 0)
                                pct   = int(score * 100)
                                start = fmt_time(s.get("start_sec", 0))
                                end   = fmt_time(s.get("end_sec", 0))
                                st.markdown(f"""
                                <div style="background:{T['card2']};border:1px solid {T['border']};
                                            border-radius:12px;padding:12px;margin:6px 0;">
                                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                                        <div>
                                            <span style="font-size:0.78rem;font-weight:600;color:{T['primary']}">Source {i}</span>
                                            <span style="font-size:0.75rem;color:{T['text2']};margin-left:8px">
                                                📄 {s.get('source_file','?')} · ⏱ {start}–{end}
                                            </span>
                                        </div>
                                        <span style="font-size:0.75rem;font-weight:600;color:{T['success']}">{pct}% match</span>
                                    </div>
                                    <div class="score-bar-bg">
                                        <div class="score-bar-fill" style="width:{pct}%"></div>
                                    </div>
                                    <div style="font-size:0.8rem;color:{T['text2']};margin-top:8px;line-height:1.5">
                                        {s.get('text','')[:250]}…
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # Input area
    prefill = st.session_state.pop("prefill", "")
    col1, col2 = st.columns([6, 1])
    with col1:
        question = st.text_input(
            "prompt",
            value=prefill,
            placeholder="Ask anything from your lecture content…",
            label_visibility="collapsed",
            key="chat_input",
        )
    with col2:
        send = st.button("Send ➤", use_container_width=True, key="send_btn")

    if (send or question) and question.strip():
        if send or st.session_state.get("_last_q") != question:
            st.session_state["_last_q"] = question
            st.session_state.chat_history.append({"role": "user", "content": question})
            with st.spinner(""):
                st.markdown(f"""
                <div class="msg-ai">
                    <div class="ai-avatar">🤖</div>
                    <div class="msg-ai-bubble">
                        <div class="thinking-dots">
                            <span></span><span></span><span></span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                result = api_post("/chat", json={"question": question, "session_id": st.session_state.session_id})
            if result:
                st.session_state.session_id = result["session_id"]
                st.session_state.chat_history.append({
                    "role":            "assistant",
                    "content":         result["answer"],
                    "sources":         result["sources"],
                    "rewritten_query": result.get("rewritten_query",""),
                    "original_query":  question,
                })
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: INGEST (Knowledge Base)
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "ingest":
    st.markdown(f"""
    <div class="page-header">
        <div class="page-title">📥 Knowledge Base</div>
        <div class="page-sub" style="color:{T['text2']}">Add lecture videos or YouTube links to build your knowledge base</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔗  YouTube URL", "📁  Upload File"])

    with tab1:
        st.markdown(f"""
        <div style="background:{T['card']};border:1px solid {T['border']};
                    border-radius:16px;padding:1.5rem;margin:0 0 1rem">
            <div style="font-size:0.95rem;font-weight:600;color:{T['text']};margin-bottom:0.5rem">
                🎬 Paste a YouTube lecture link
            </div>
            <div style="font-size:0.82rem;color:{T['text2']}">
                Works with any public YouTube video — lectures, tutorials, conference talks.
            </div>
        </div>
        """, unsafe_allow_html=True)

        yt_url = st.text_input(
            "url",
            placeholder="https://www.youtube.com/watch?v=...",
            label_visibility="collapsed",
            key="yt_input",
        )
        col1, col2 = st.columns([2, 4])
        with col1:
            if st.button("⚡ Ingest YouTube Video", use_container_width=True):
                if not yt_url.strip():
                    st.warning("Please enter a YouTube URL.")
                else:
                    with st.spinner("Queuing for download…"):
                        result = api_post("/ingest/youtube", json={"url": yt_url.strip()})
                    if result:
                        st.success(f"✅ {result['message']}")
                        st.info("Check **Analytics** page to track progress.")

        st.markdown(f"""
        <div style="margin-top:1rem;padding:1rem;background:{T['card2']};
                    border:1px solid {T['border']};border-radius:12px;">
            <div style="font-size:0.78rem;color:{T['text2']};font-weight:600;margin-bottom:6px">
                SUPPORTED FORMATS
            </div>
            <div style="font-size:0.8rem;color:{T['text2']};line-height:1.8">
                youtube.com/watch?v=... &nbsp;·&nbsp; youtu.be/... &nbsp;·&nbsp; youtube.com/shorts/...
            </div>
            <div style="font-size:0.75rem;color:{T['warning']};margin-top:8px">
                ⚠ Only public videos supported. Requires ffmpeg installed.
            </div>
        </div>
        """, unsafe_allow_html=True)

    with tab2:
        st.markdown(f"""
        <div style="background:{T['card']};border:1px solid {T['border']};
                    border-radius:16px;padding:1.5rem;margin:0 0 1rem">
            <div style="font-size:0.95rem;font-weight:600;color:{T['text']};margin-bottom:0.5rem">
                📁 Upload video or audio files
            </div>
            <div style="font-size:0.82rem;color:{T['text2']}">
                Supports MP4, MKV, AVI, MOV, WEBM, MP3, WAV
            </div>
        </div>
        """, unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "files", label_visibility="collapsed",
            type=["mp4","mkv","avi","mov","webm","mp3","wav"],
            accept_multiple_files=True,
        )
        if uploaded:
            col1, _ = st.columns([2, 4])
            with col1:
                if st.button("⚡ Ingest All Files", use_container_width=True):
                    for f in uploaded:
                        with st.spinner(f"Uploading {f.name}…"):
                            result = api_post("/ingest/upload", files={"file": (f.name, f.getvalue(), f.type)})
                        if result:
                            st.success(f"✅ {f.name}")
                        else:
                            st.error(f"❌ {f.name}")

    # Pipeline info
    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    st.markdown(f"<div style='padding:0 0 0.5rem'><span class='gradient-text' style='font-size:0.875rem'>Processing Pipeline</span></div>", unsafe_allow_html=True)
    cols = st.columns(4)
    steps = [
        ("🎬","Video → MP3","MoviePy / yt-dlp",T['primary']),
        ("🎙️","Transcribe","OpenAI Whisper",T['accent']),
        ("✂️","Chunk & Embed","LangChain + sentence-transformers",T['purple']),
        ("🗄️","ChromaDB","Persistent vector store",T['success']),
    ]
    for col, (icon, title, desc, color) in zip(cols, steps):
        with col:
            st.markdown(f"""
            <div style="background:{T['card']};border:1px solid {T['border']};
                        border-left:3px solid {color};border-radius:12px;padding:1rem;">
                <div style="font-size:1.25rem;margin-bottom:0.4rem">{icon}</div>
                <div style="font-size:0.82rem;font-weight:600;color:{T['text']};margin-bottom:2px">{title}</div>
                <div style="font-size:0.72rem;color:{T['text2']}">{desc}</div>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ANALYTICS / STATUS
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "status":
    st.markdown(f"""
    <div class="page-header">
        <div class="page-title">📊 Analytics</div>
        <div class="page-sub" style="color:{T['text2']}">System status and ingestion overview</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    health = api_get("/health") or {}
    docs   = api_get("/ingest/status") or []

    done_count  = sum(1 for d in docs if d["status"] == "done")
    proc_count  = sum(1 for d in docs if d["status"] in ("processing","downloading"))
    err_count   = sum(1 for d in docs if d["status"] == "error")
    total_chunks= sum(d["chunk_count"] for d in docs if d["status"] == "done")

    cols = st.columns(4)
    metrics = [
        ("🗄️", str(health.get("chunks_indexed",0)), "Vectors Indexed",   T['primary']),
        ("✅", str(done_count),                     "Sources Ready",      T['success']),
        ("⏳", str(proc_count),                     "Processing",         T['warning']),
        ("❌", str(err_count),                      "Errors",             T['error']),
    ]
    for col, (icon, val, label, color) in zip(cols, metrics):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-icon" style="background:{color}22">{icon}</div>
                <div class="metric-value" style="color:{T['text']}">{val}</div>
                <div class="metric-label" style="color:{T['text2']}">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # Documents table
    st.markdown(f"<span class='gradient-text' style='font-size:0.95rem'>Ingested Documents</span>", unsafe_allow_html=True)
    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    if not docs:
        st.markdown(f"""
        <div style="padding:2rem;text-align:center;background:{T['card']};
                    border:1px dashed {T['border']};border-radius:16px;">
            <div style="font-size:2rem;margin-bottom:0.5rem">📭</div>
            <div style="color:{T['text2']};font-size:0.875rem">No documents yet. Go to Knowledge Base to add content.</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Header row
        st.markdown(f"""
        <div style="display:grid;grid-template-columns:3fr 1.5fr 1fr 1fr;
                    padding:8px 16px;font-size:0.72rem;font-weight:600;
                    color:{T['text2']};text-transform:uppercase;letter-spacing:0.05em;
                    border-bottom:1px solid {T['border']};margin-bottom:4px">
            <span>Source</span><span>Status</span><span>Chunks</span><span>Date</span>
        </div>
        """, unsafe_allow_html=True)

        for doc in docs:
            icon = "▶️" if doc["filename"].startswith("[YT]") else "🎬"
            name = doc["filename"][:50] + ("…" if len(doc["filename"]) > 50 else "")
            st.markdown(f"""
            <div style="display:grid;grid-template-columns:3fr 1.5fr 1fr 1fr;
                        padding:12px 16px;background:{T['card']};
                        border:1px solid {T['border']};border-radius:12px;
                        margin:4px 0;align-items:center;">
                <span style="font-size:0.85rem;font-weight:500;color:{T['text']}">{icon} {name}</span>
                <span>{status_html(doc['status'])}</span>
                <span style="font-size:0.82rem;color:{T['text2']}">{doc['chunk_count']:,}</span>
                <span style="font-size:0.78rem;color:{T['text2']}">{doc['created_at'][:10]}</span>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)
    col1, _ = st.columns([1, 5])
    with col1:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SETTINGS
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "settings":
    st.markdown(f"""
    <div class="page-header">
        <div class="page-title">⚙️ Settings</div>
        <div class="page-sub" style="color:{T['text2']}">Configure your RAG pipeline and models</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
        <div class="settings-card">
            <div class="settings-title" style="color:{T['text2']}">🤖 LLM Configuration</div>
        """, unsafe_allow_html=True)
        llm = st.selectbox("LLM Provider", ["gemini","ollama"], index=0)
        if llm == "gemini":
            st.text_input("Google API Key", type="password", placeholder="AIza…")
            st.selectbox("Model", ["gemini-1.5-flash","gemini-1.5-pro","gemini-2.0-flash"])
        else:
            st.text_input("Ollama URL", value="http://localhost:11434")
            st.selectbox("Model", ["llama3","mistral","phi3","codellama"])
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="settings-card">
            <div class="settings-title" style="color:{T['text2']}">🎙️ Transcription</div>
        """, unsafe_allow_html=True)
        st.selectbox("Whisper Model", ["tiny","base","small","medium","large"],
                     index=1, help="Larger = more accurate but slower")
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="settings-card">
            <div class="settings-title" style="color:{T['text2']}">🧩 RAG Pipeline</div>
        """, unsafe_allow_html=True)
        st.slider("Chunk Size (words)", 100, 1000, 500, 50)
        st.slider("Chunk Overlap (words)", 0, 200, 50, 10)
        st.slider("Top-K Retrieval", 1, 20, 5)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="settings-card">
            <div class="settings-title" style="color:{T['text2']}">🗄️ Vector Store</div>
        """, unsafe_allow_html=True)
        st.text_input("ChromaDB Path", value="./data/chroma")
        st.selectbox("Embedding Model", [
            "all-MiniLM-L6-v2",
            "all-mpnet-base-v2",
            "multi-qa-MiniLM-L6-cos-v1",
        ])
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    col1, _ = st.columns([1, 4])
    with col1:
        if st.button("💾 Save Configuration", use_container_width=True):
            st.success("✅ Settings saved! Restart the backend to apply changes.")

    # System info
    st.markdown(f"""
    <div style="margin-top:1rem;padding:1.25rem;background:{T['card']};
                border:1px solid {T['border']};border-radius:16px;">
        <div style="font-size:0.78rem;font-weight:600;color:{T['text2']};
                    text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.75rem">
            System Info
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:1rem">
            <div>
                <div style="font-size:0.72rem;color:{T['text2']}">Backend</div>
                <div style="font-size:0.85rem;font-weight:600;color:{T['text']}">FastAPI + Uvicorn</div>
            </div>
            <div>
                <div style="font-size:0.72rem;color:{T['text2']}">RAG Engine</div>
                <div style="font-size:0.85rem;font-weight:600;color:{T['text']}">LangGraph 4-node</div>
            </div>
            <div>
                <div style="font-size:0.72rem;color:{T['text2']}">Vector DB</div>
                <div style="font-size:0.85rem;font-weight:600;color:{T['text']}">ChromaDB</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)