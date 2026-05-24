# frontend/app.py
"""
AI Smart Code Reviewer — Streamlit Frontend
A modern, dark-themed dashboard for AI-powered code analysis.

Run with: streamlit run frontend/app.py
"""

import hashlib
import os
import time
import requests
import streamlit as st
import plotly.graph_objects as go
from pygments import highlight
from pygments.lexers import PythonLexer, JavascriptLexer, JavaLexer, CppLexer, get_lexer_by_name
from pygments.formatters import HtmlFormatter
from datetime import datetime

# ─── Configuration ────────────────────────────────────────────────────────────
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

# ─── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Smart Code Reviewer",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS — Dark Modern Theme ───────────────────────────────────────────
st.markdown("""
<style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── Global Styles ─────────────────────────── */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background: linear-gradient(135deg, #0a0a1a 0%, #0d1117 50%, #0a0a1f 100%);
        color: #e6edf3;
    }

    /* ── Sidebar ────────────────────────────────── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1117 0%, #161b22 100%);
        border-right: 1px solid #30363d;
    }

    [data-testid="stSidebar"] .stMarkdown h1,
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: #58a6ff;
    }

    /* ── Buttons ────────────────────────────────── */
    .stButton > button {
        background: linear-gradient(135deg, #238636 0%, #2ea043 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-family: 'Inter', sans-serif;
        font-weight: 600;
        font-size: 14px;
        transition: all 0.2s ease;
        box-shadow: 0 2px 8px rgba(35, 134, 54, 0.3);
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, #2ea043 0%, #3fb950 100%);
        transform: translateY(-1px);
        box-shadow: 0 4px 16px rgba(35, 134, 54, 0.4);
    }

    /* ── Text Inputs ────────────────────────────── */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: #161b22;
        color: #e6edf3;
        border: 1px solid #30363d;
        border-radius: 8px;
        font-family: 'JetBrains Mono', monospace;
    }

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #58a6ff;
        box-shadow: 0 0 0 2px rgba(88, 166, 255, 0.2);
    }

    /* ── Select Box ─────────────────────────────── */
    .stSelectbox > div > div {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        color: #e6edf3;
    }

    /* ── Cards ──────────────────────────────────── */
    .card {
        background: linear-gradient(135deg, #161b22 0%, #1c2128 100%);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        transition: border-color 0.2s ease;
    }

    .card:hover {
        border-color: #58a6ff;
    }

    /* ── Score Badge ────────────────────────────── */
    .score-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
    }

    .score-excellent { background: rgba(46, 160, 67, 0.2); color: #3fb950; border: 1px solid #3fb950; }
    .score-good      { background: rgba(88, 166, 255, 0.2); color: #58a6ff; border: 1px solid #58a6ff; }
    .score-average   { background: rgba(210, 153, 34, 0.2); color: #d29922; border: 1px solid #d29922; }
    .score-poor      { background: rgba(248, 81, 73, 0.2); color: #f85149; border: 1px solid #f85149; }

    /* ── Severity Badges ────────────────────────── */
    .sev-high   { background: rgba(248, 81, 73, 0.15); color: #f85149; border: 1px solid rgba(248,81,73,0.4); padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; }
    .sev-medium { background: rgba(210, 153, 34, 0.15); color: #d29922; border: 1px solid rgba(210,153,34,0.4); padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; }
    .sev-low    { background: rgba(46, 160, 67, 0.15); color: #3fb950; border: 1px solid rgba(46,160,67,0.4); padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; }

    /* ── Hero Section ───────────────────────────── */
    .hero {
        text-align: center;
        padding: 3rem 2rem;
        background: linear-gradient(135deg, rgba(88,166,255,0.05) 0%, rgba(63,185,80,0.05) 100%);
        border: 1px solid #30363d;
        border-radius: 16px;
        margin-bottom: 2rem;
    }

    .hero h1 {
        font-size: 2.8rem;
        font-weight: 700;
        background: linear-gradient(135deg, #58a6ff 0%, #3fb950 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }

    .hero p { color: #8b949e; font-size: 1.1rem; }

    /* ── Metric Cards ───────────────────────────── */
    .metric-card {
        background: linear-gradient(135deg, #161b22 0%, #1c2128 100%);
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 1.2rem;
        text-align: center;
    }

    .metric-number {
        font-size: 2.2rem;
        font-weight: 700;
        color: #58a6ff;
    }

    .metric-label {
        font-size: 0.85rem;
        color: #8b949e;
        margin-top: 4px;
    }

    /* ── Code Display ───────────────────────────── */
    .code-container {
        background: #0d1117;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 1rem;
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        overflow-x: auto;
        max-height: 400px;
        overflow-y: auto;
    }

    /* ── Section Headers ────────────────────────── */
    .section-header {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 1.2rem;
        font-weight: 600;
        color: #e6edf3;
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #30363d;
    }

    /* ── Success / Error Alerts ─────────────────── */
    .alert-success {
        background: rgba(46, 160, 67, 0.1);
        border: 1px solid rgba(46, 160, 67, 0.4);
        border-radius: 8px;
        padding: 12px 16px;
        color: #3fb950;
    }

    .alert-error {
        background: rgba(248, 81, 73, 0.1);
        border: 1px solid rgba(248, 81, 73, 0.4);
        border-radius: 8px;
        padding: 12px 16px;
        color: #f85149;
    }

    /* ── File Uploader ──────────────────────────── */
    [data-testid="stFileUploader"] {
        background: #161b22;
        border: 2px dashed #30363d;
        border-radius: 12px;
        padding: 1rem;
    }

    /* ── Tabs ───────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: #161b22;
        border-radius: 8px;
        gap: 4px;
    }

    .stTabs [data-baseweb="tab"] {
        color: #8b949e;
        border-radius: 6px;
        padding: 8px 16px;
    }

    .stTabs [aria-selected="true"] {
        background: #21262d;
        color: #e6edf3;
    }

    /* ── Progress Bar ───────────────────────────── */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #58a6ff, #3fb950);
    }

    /* ── Scrollbar ──────────────────────────────── */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #0d1117; }
    ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: #58a6ff; }

    /* ── Success Popup Card ─────────────────────────── */
    @keyframes popIn {
        from { transform: scale(0.85); opacity: 0; }
        to   { transform: scale(1);    opacity: 1; }
    }
    .success-popup-card {
        background: linear-gradient(135deg, #1c2128 0%, #21262d 100%);
        border: 2px solid #3fb950;
        border-radius: 20px;
        padding: 2.5rem 2rem 1.5rem 2rem;
        text-align: center;
        box-shadow: 0 16px 48px rgba(63, 185, 80, 0.25),
                    0 0 0 1px rgba(63, 185, 80, 0.1);
        animation: popIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
        margin: 1.5rem 0 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


# ─── Helper: API Calls ─────────────────────────────────────────────────────────

def get_headers():
    """Return auth headers if logged in."""
    token = st.session_state.get("token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def api_post(endpoint: str, json_data: dict = None, files=None, timeout: int = 60):
    """Make a POST request to the backend."""
    # Auth endpoints return 401/409 as expected errors (wrong password, duplicate email)
    # — do NOT treat them as session-expiry.
    _AUTH_ENDPOINTS = ("/auth/login", "/auth/register")
    is_auth_endpoint = any(endpoint.startswith(ep) for ep in _AUTH_ENDPOINTS)

    try:
        url = f"{BACKEND_URL}{endpoint}"
        if files:
            response = requests.post(url, headers=get_headers(), files=files, timeout=timeout)
        else:
            response = requests.post(url, headers=get_headers(), json=json_data, timeout=timeout)
        # Auto-logout on expired / invalid token (happens when backend restarts)
        # Skip this for auth endpoints — they use 401/403 for credential errors.
        if not is_auth_endpoint and response.status_code in (401, 403):
            st.session_state.clear()
            st.warning("⚠️ Your session has expired. Please log in again.")
            st.rerun()
        # Rate limit message
        if response.status_code == 429:
            st.error("⏳ Too many requests — please wait a minute and try again.")
            return None
        return response
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend. Make sure the FastAPI server is running on port 8000.")
        return None
    except requests.exceptions.Timeout:
        st.error("⏱️ Request timed out. The server is taking too long to respond.")
        return None


def api_get(endpoint: str, params: dict = None, timeout: int = 30):
    """Make a GET request to the backend."""
    try:
        url = f"{BACKEND_URL}{endpoint}"
        response = requests.get(url, headers=get_headers(), params=params, timeout=timeout)
        if response.status_code in (401, 403):
            st.session_state.clear()
            st.warning("⚠️ Your session has expired. Please log in again.")
            st.rerun()
        return response
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend.")
        return None


# ─── Helper: Score Rendering ───────────────────────────────────────────────────

def score_class(score: float) -> str:
    if score >= 8: return "score-excellent"
    elif score >= 6: return "score-good"
    elif score >= 4: return "score-average"
    else: return "score-poor"


def score_emoji(score: float) -> str:
    if score >= 8: return "🟢"
    elif score >= 6: return "🔵"
    elif score >= 4: return "🟡"
    else: return "🔴"


def render_scores(scores: dict):
    """Render a radar/spider chart for code quality scores using Plotly."""
    categories = ["Readability", "Performance", "Security", "Maintainability"]
    values = [
        scores.get("readability", 0),
        scores.get("performance", 0),
        scores.get("security", 0),
        scores.get("maintainability", 0),
    ]
    # Close the radar chart loop
    values_loop = values + [values[0]]
    categories_loop = categories + [categories[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values_loop,
        theta=categories_loop,
        fill="toself",
        fillcolor="rgba(88, 166, 255, 0.15)",
        line=dict(color="#58a6ff", width=2),
        marker=dict(color="#58a6ff", size=8),
        name="Code Quality",
    ))
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 10], gridcolor="#30363d", color="#8b949e"),
            angularaxis=dict(gridcolor="#30363d", color="#8b949e"),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        margin=dict(l=40, r=40, t=40, b=40),
        height=300,
        font=dict(color="#e6edf3", family="Inter"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Score metric cards
    cols = st.columns(5)
    score_items = [
        ("📖 Readability", scores.get("readability", 0)),
        ("⚡ Performance", scores.get("performance", 0)),
        ("🔒 Security", scores.get("security", 0)),
        ("🔧 Maintainability", scores.get("maintainability", 0)),
        ("⭐ Overall", scores.get("overall", 0)),
    ]
    for col, (label, val) in zip(cols, score_items):
        with col:
            cls = score_class(val)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-number">{val:.1f}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)


def render_review_result(result: dict):
    """Render the full AI review result in a structured, beautiful layout."""

    # Summary card
    st.markdown("""<div class="section-header">📋 AI Summary</div>""", unsafe_allow_html=True)
    st.markdown(f"""<div class="card"><p style="color:#c9d1d9;line-height:1.7">{result.get("summary", "No summary.")}</p></div>""", unsafe_allow_html=True)

    # Readability Feedback — use container instead of expander (avoids nested expander error)
    if result.get("readability_feedback"):
        st.markdown("""<div class="section-header">📖 Readability Feedback</div>""", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="card">
            <p style='color:#c9d1d9;line-height:1.7'>{result['readability_feedback']}</p>
        </div>""", unsafe_allow_html=True)

    # Logic Analysis
    if result.get("logic_analysis"):
        st.markdown("""<div class="section-header">🧠 Logic Analysis</div>""", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="card">
            <p style='color:#c9d1d9;line-height:1.7'>{result['logic_analysis']}</p>
        </div>""", unsafe_allow_html=True)

    # Scores
    st.markdown("""<div class="section-header">📊 Quality Scores</div>""", unsafe_allow_html=True)
    render_scores(result.get("scores", {}))

    # Bugs
    bugs = result.get("bugs", [])
    st.markdown(f"""<div class="section-header">🐛 Detected Bugs ({len(bugs)})</div>""", unsafe_allow_html=True)
    if bugs:
        for bug in bugs:
            sev = bug.get("severity", "medium").lower()
            line_text = f"Line {bug['line']}" if bug.get("line") else "—"
            st.markdown(f"""
            <div class="card" style="border-left: 3px solid {'#f85149' if sev=='high' else '#d29922' if sev=='medium' else '#3fb950'}">
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px">
                    <span class="sev-{sev}">{sev.upper()}</span>
                    <span style="color:#8b949e;font-size:12px">{line_text}</span>
                </div>
                <p style="color:#c9d1d9;margin:0">{bug.get('description','')}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-success">✅ No bugs detected!</div>', unsafe_allow_html=True)

    # Security Issues
    sec_issues = result.get("security_issues", [])
    st.markdown(f"""<div class="section-header">🔒 Security Issues ({len(sec_issues)})</div>""", unsafe_allow_html=True)
    if sec_issues:
        for issue in sec_issues:
            cwe = f" · <code>{issue['cwe']}</code>" if issue.get("cwe") else ""
            st.markdown(f"""
            <div class="card" style="border-left: 3px solid #f85149">
                <p style="color:#c9d1d9;margin:0">🚨 {issue.get('description','')}{cwe}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-success">✅ No security issues found!</div>', unsafe_allow_html=True)

    # Improvements — show as styled cards instead of nested expanders
    improvements = result.get("improvements", [])
    st.markdown(f"""<div class="section-header">💡 Improvement Suggestions ({len(improvements)})</div>""", unsafe_allow_html=True)
    if improvements:
        for i, imp in enumerate(improvements, 1):
            desc = imp.get('description', '')
            example = imp.get('example', '')
            st.markdown(f"""
            <div class="card" style="border-left: 3px solid #58a6ff">
                <p style="color:#e6edf3;font-weight:600;margin-bottom:6px">💡 #{i}</p>
                <p style="color:#c9d1d9;margin:0">{desc}</p>
            </div>""", unsafe_allow_html=True)
            if example:
                st.code(example, language="python")
    else:
        st.info("No specific improvements suggested.")


# ─── Pages ────────────────────────────────────────────────────────────────────

def page_login():
    """Login and Registration page."""
    st.markdown("""
    <div class="hero">
        <h1>🤖 AI Smart Code Reviewer</h1>
        <p>Upload your code and get instant AI-powered review with bug detection, quality scores, and improvement suggestions.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab1, tab2 = st.tabs(["🔑 Login", "📝 Sign Up"])

        with tab1:
            with st.form("login_form"):
                st.markdown("### Welcome Back")

                # ── Show error/success from previous submit ──────────────────
                if st.session_state.get("login_error"):
                    st.error(st.session_state.pop("login_error"))

                email = st.text_input("Email", placeholder="you@example.com", key="login_email")
                password = st.text_input("Password", type="password", placeholder="Your password", key="login_pass")
                submitted = st.form_submit_button("Login →", use_container_width=True)

                if submitted:
                    if not email or not password:
                        st.session_state["login_error"] = "⚠️ Please fill in all fields."
                        st.rerun()
                    elif "@" not in email or "." not in email.split("@")[-1]:
                        st.session_state["login_error"] = "⚠️ Please enter a valid email address (e.g. you@example.com)."
                        st.rerun()
                    else:
                        with st.spinner("Logging in..."):
                            resp = api_post("/auth/login", {"email": email, "password": password})
                        if resp and resp.status_code == 200:
                            data = resp.json()
                            st.session_state["token"] = data["access_token"]
                            st.session_state["user"] = data["user"]
                            st.session_state["page"] = "dashboard"
                            st.rerun()
                        elif resp and resp.status_code == 401:
                            st.session_state["login_error"] = "❌ Wrong email or password. Please try again."
                            st.rerun()
                        elif resp and resp.status_code == 422:
                            st.session_state["login_error"] = "⚠️ Please enter a valid email address (e.g. you@example.com)."
                            st.rerun()
                        elif resp and resp.status_code == 429:
                            st.session_state["login_error"] = "⏳ Too many login attempts. Please wait a minute and try again."
                            st.rerun()
                        elif resp:
                            try:
                                detail = resp.json().get("detail", "Login failed.")
                                if isinstance(detail, list):
                                    detail = "Please enter a valid email address."
                            except Exception:
                                detail = "Login failed. Please try again."
                            st.session_state["login_error"] = f"❌ {detail}"
                            st.rerun()
                        # If resp is None, api_post() already displayed the connection/timeout error

        with tab2:
            with st.form("register_form"):
                st.markdown("### Create Account")

                # ── Show error/success from previous submit ──────────────────
                if st.session_state.get("register_error"):
                    st.error(st.session_state.pop("register_error"))

                name = st.text_input("Full Name", placeholder="Your name", key="reg_name")
                email = st.text_input("Email", placeholder="you@example.com", key="reg_email")
                password = st.text_input("Password", type="password", placeholder="Min 8 characters", key="reg_pass")
                submitted = st.form_submit_button("Create Account →", use_container_width=True)

                if submitted:
                    if not name or not email or not password:
                        st.session_state["register_error"] = "⚠️ Please fill in all fields."
                        st.rerun()
                    elif "@" not in email or "." not in email.split("@")[-1]:
                        st.session_state["register_error"] = "⚠️ Please enter a valid email address (e.g. you@example.com)."
                        st.rerun()
                    elif len(password) < 8:
                        st.session_state["register_error"] = "⚠️ Password must be at least 8 characters."
                        st.rerun()
                    else:
                        with st.spinner("Creating your account..."):
                            resp = api_post("/auth/register", {"name": name, "email": email, "password": password})
                        if resp and resp.status_code == 200:
                            data = resp.json()
                            st.session_state["token"] = data["access_token"]
                            st.session_state["user"] = data["user"]
                            st.session_state["page"] = "dashboard"
                            st.success("Account created! Welcome! 🎉")
                            time.sleep(1)
                            st.rerun()
                        elif resp and resp.status_code == 409:
                            st.session_state["register_error"] = "❌ An account with this email already exists. Please log in instead."
                            st.rerun()
                        elif resp and resp.status_code == 422:
                            st.session_state["register_error"] = "⚠️ Please enter a valid email address (e.g. you@example.com)."
                            st.rerun()
                        elif resp and resp.status_code == 429:
                            st.session_state["register_error"] = "⏳ Too many attempts. Please wait a minute and try again."
                            st.rerun()
                        elif resp:
                            try:
                                detail = resp.json().get("detail", "Registration failed.")
                                if isinstance(detail, list):
                                    detail = "Please check your details and try again."
                            except Exception:
                                detail = "Registration failed. Please try again."
                            st.session_state["register_error"] = f"❌ {detail}"
                            st.rerun()
                        # If resp is None, api_post() already displayed the connection/timeout error


def page_dashboard():
    """Dashboard — overview stats and quick access."""
    user = st.session_state.get("user", {})
    st.markdown(f"""
    <div class="hero" style="padding:2rem;text-align:left">
        <h1 style="font-size:1.8rem">👋 Welcome back, {user.get('name', 'Developer')}!</h1>
        <p>Your AI-powered code review workspace is ready.</p>
    </div>
    """, unsafe_allow_html=True)

    # Fetch history for stats
    resp = api_get("/review/history", {"limit": 50})
    reviews = resp.json() if resp and resp.status_code == 200 else []

    # Stats row
    total = len(reviews)
    avg_score = sum(r.get("overall_score", 0) for r in reviews) / total if total else 0
    langs = {}
    for r in reviews:
        lang = r.get("language", "unknown")
        langs[lang] = langs.get(lang, 0) + 1
    top_lang = max(langs, key=langs.get) if langs else "—"

    col1, col2, col3, col4 = st.columns(4)
    metrics = [
        ("🔍 Total Reviews", str(total), "All time"),
        ("⭐ Avg Score", f"{avg_score:.1f}/10", "Overall quality"),
        ("💻 Top Language", top_lang.capitalize(), "Most analyzed"),
        ("🚀 Status", "Active", "System healthy"),
    ]
    for col, (label, value, sub) in zip([col1, col2, col3, col4], metrics):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:0.8rem;color:#8b949e;margin-bottom:4px">{label}</div>
                <div class="metric-number" style="font-size:1.8rem">{value}</div>
                <div class="metric-label">{sub}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Recent reviews
    if reviews:
        st.markdown("""<div class="section-header">📋 Recent Reviews</div>""", unsafe_allow_html=True)
        for r in reviews[:5]:
            score = r.get("overall_score", 0)
            cls = score_class(score)
            emoji = score_emoji(score)
            created = r.get("created_at", "")[:10] if r.get("created_at") else "Unknown"
            name = r.get("filename") or f"{r.get('language','code')} snippet"

            col_info, col_score, col_btn = st.columns([4, 1, 1])
            with col_info:
                st.markdown(f"""
                <div style="padding:0.5rem 0">
                    <span style="color:#e6edf3;font-weight:500">📄 {name}</span>
                    <span style="color:#8b949e;font-size:12px;margin-left:12px">{created}</span>
                </div>
                """, unsafe_allow_html=True)
            with col_score:
                st.markdown(f"""<span class="score-badge {cls}">{emoji} {score:.1f}</span>""", unsafe_allow_html=True)
            with col_btn:
                if st.button("View", key=f"view_{r['id']}"):
                    st.session_state["view_review_id"] = r["id"]
                    st.session_state["page"] = "history"
                    st.rerun()
    else:
        st.markdown("""
        <div class="card" style="text-align:center;padding:3rem">
            <div style="font-size:3rem;margin-bottom:1rem">🚀</div>
            <h3 style="color:#58a6ff">No reviews yet!</h3>
            <p style="color:#8b949e">Go to Code Review to analyze your first file.</p>
        </div>
        """, unsafe_allow_html=True)


def page_code_review():
    """Code Review page — upload file or paste code."""
    st.markdown("""<div class="section-header" style="font-size:1.5rem">🔍 Code Review</div>""", unsafe_allow_html=True)
    st.markdown("<p style='color:#8b949e'>Upload a file or paste your code to get an instant AI-powered review.</p>", unsafe_allow_html=True)

    tab_upload, tab_paste = st.tabs(["📁 Upload File", "📝 Paste Code"])

    # ── Tab 1: File Upload ─────────────────────────────────────────────────────
    with tab_upload:
        st.markdown("<br>", unsafe_allow_html=True)
        uploaded = st.file_uploader(
            "Drop your code file here",
            type=["py", "js", "java", "cpp"],
            help="Supported: Python (.py), JavaScript (.js), Java (.java), C++ (.cpp) — Max 1 MB"
        )

        # ── Track which file has already been analyzed ─────────────────────────
        # Build a unique key from filename + size so selecting a different file
        # automatically resets the "already analyzed" state.
        current_file_key = f"{uploaded.name}::{uploaded.size}" if uploaded else None
        analyzed_file_key = st.session_state.get("upload_analyzed_key")

        # If the user cleared the uploader or selected a NEW file, wipe old state
        if current_file_key != analyzed_file_key:
            st.session_state.pop("upload_analyzed_key", None)
            # Also clear the previous result so old review doesn't linger
            st.session_state.pop("last_review", None)

        already_analyzed = (
            uploaded is not None
            and current_file_key == st.session_state.get("upload_analyzed_key")
        )

        if uploaded:
            st.markdown(f"""
            <div class="card">
                <b>📄 {uploaded.name}</b> &nbsp;|&nbsp;
                <span style="color:#8b949e">{uploaded.size / 1024:.1f} KB</span>
            </div>
            """, unsafe_allow_html=True)

            # Preview the file
            content = uploaded.read().decode("utf-8", errors="replace")
            uploaded.seek(0)  # Reset for upload

            with st.expander("👁️ Preview Code", expanded=False):
                ext = uploaded.name.rsplit(".", 1)[-1] if "." in uploaded.name else "text"
                st.code(content[:2000], language=ext)

            if already_analyzed:
                # Show a disabled-style info banner instead of the button
                st.markdown("""
                <div style="
                    background: rgba(88,166,255,0.08);
                    border: 1px solid rgba(88,166,255,0.3);
                    border-radius: 8px;
                    padding: 0.6rem 1.2rem;
                    color: #58a6ff;
                    font-weight: 600;
                    text-align: center;
                ">✅ Already analyzed — select a new file to analyze again</div>
                """, unsafe_allow_html=True)
            else:
                if st.button("🚀 Analyze Code", key="btn_upload_analyze", use_container_width=True):
                    with st.spinner("🤖 AI is analyzing your code... This may take 10-30 seconds."):
                        files = {"file": (uploaded.name, uploaded, "text/plain")}
                        resp = api_post("/review/analyze/upload", files=files, timeout=120)

                    if resp and resp.status_code == 200:
                        review_data = resp.json()
                        st.session_state["last_review"] = review_data
                        st.session_state["upload_analyzed_key"] = current_file_key
                        st.session_state["show_success_popup"] = True
                        st.rerun()
                    elif resp:
                        st.error(f"Analysis failed: {resp.json().get('detail', 'Unknown error')}")

    # ── Tab 2: Paste Code ──────────────────────────────────────────────────────
    with tab_paste:
        st.markdown("<br>", unsafe_allow_html=True)
        col_lang, col_filename = st.columns([2, 3])
        with col_lang:
            language = st.selectbox(
                "Language",
                options=["python", "javascript", "java", "cpp"],
                format_func=lambda x: {"python": "🐍 Python", "javascript": "🟨 JavaScript",
                                        "java": "☕ Java", "cpp": "⚙️ C++"}.get(x, x),
            )
        with col_filename:
            filename = st.text_input("Filename (optional)", placeholder="e.g. main.py", max_chars=255)

        code_input = st.text_area(
            "Paste your code here",
            height=350,
            placeholder="# Paste your code here...\ndef hello_world():\n    print('Hello, World!')",
            key="paste_code_area",
        )

        # ── Track which paste has already been analyzed ─────────────────────────
        # Key = hash of (code + language) so changing either re-enables the button.
        paste_key = hashlib.md5(f"{code_input}::{language}".encode()).hexdigest() if code_input.strip() else None
        paste_already_analyzed = (
            paste_key is not None
            and paste_key == st.session_state.get("paste_analyzed_key")
        )
        # Reset if user changes the code or language
        if paste_key != st.session_state.get("paste_analyzed_key"):
            if "paste_analyzed_key" in st.session_state and paste_key != st.session_state["paste_analyzed_key"]:
                pass  # will be overwritten on next successful analyze

        if paste_already_analyzed:
            st.markdown("""
            <div style="
                background: rgba(88,166,255,0.08);
                border: 1px solid rgba(88,166,255,0.3);
                border-radius: 8px;
                padding: 0.6rem 1.2rem;
                color: #58a6ff;
                font-weight: 600;
                text-align: center;
            ">✅ Already analyzed — change the code or language to analyze again</div>
            """, unsafe_allow_html=True)
        else:
            if st.button("🚀 Analyze Code", key="btn_paste_analyze", use_container_width=True):
                if not code_input.strip():
                    st.warning("Please paste some code first.")
                else:
                    with st.spinner("🤖 AI is analyzing your code... This may take 10-30 seconds."):
                        payload = {
                            "code": code_input,
                            "language": language,
                            "filename": filename or None,
                        }
                        resp = api_post("/review/analyze/paste", payload, timeout=120)

                    if resp and resp.status_code == 200:
                        review_data = resp.json()
                        st.session_state["last_review"] = review_data
                        st.session_state["paste_analyzed_key"] = paste_key
                        st.session_state["show_success_popup"] = True
                        st.rerun()
                    elif resp:
                        st.error(f"Analysis failed: {resp.json().get('detail', 'Unknown error')}")

    # ── Centered Success Popup ────────────────────────────────────────────
    if st.session_state.get("show_success_popup"):
        _, center_col, _ = st.columns([1, 2, 1])
        with center_col:
            st.markdown("""
            <style>
            @keyframes popIn {
                from { transform: scale(0.85); opacity: 0; }
                to   { transform: scale(1);    opacity: 1; }
            }
            .success-popup-card {
                background: linear-gradient(135deg, #1c2128 0%, #21262d 100%);
                border: 2px solid #3fb950;
                border-radius: 20px;
                padding: 2.5rem 2rem 1.5rem 2rem;
                text-align: center;
                box-shadow: 0 16px 48px rgba(63, 185, 80, 0.25),
                            0 0 0 1px rgba(63, 185, 80, 0.1);
                animation: popIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
                margin: 1.5rem 0 0.5rem 0;
            }
            </style>
            <div class="success-popup-card">
                <div style="font-size:3.5rem; margin-bottom:0.6rem;">✅</div>
                <div style="font-size:1.4rem; font-weight:700; color:#3fb950; margin-bottom:0.4rem;">
                    Analysis Complete!
                </div>
                <div style="font-size:0.9rem; color:#8b949e; line-height:1.6;">
                    Your code has been reviewed by AI.<br>
                    Scroll down to see the results.
                </div>
            </div>
            """, unsafe_allow_html=True)

            # ✕ Close button — lives inside the same column, fully clickable
            if st.button("✕  Close", key="close_success_popup", use_container_width=True):
                st.session_state["show_success_popup"] = False
                st.rerun()

    # ── Display Last Review Result ─────────────────────────────────────────────
    if st.session_state.get("last_review"):
        review = st.session_state["last_review"]
        result = review.get("result", {})

        st.markdown("---")
        col_title, col_pdf = st.columns([4, 1])
        with col_title:
            st.markdown(f"""<div class="section-header" style="font-size:1.3rem">
                📊 Review Results — {review.get('filename') or review.get('language','').upper()} Code
            </div>""", unsafe_allow_html=True)
        with col_pdf:
            review_id = review.get("id")
            if review_id and st.button("📥 Download PDF"):
                with st.spinner("Generating PDF..."):
                    resp = api_get(f"/export/pdf/{review_id}", timeout=30)
                if resp and resp.status_code == 200:
                    st.download_button(
                        label="⬇️ Save PDF",
                        data=resp.content,
                        file_name=f"code_review_{review_id[:8]}.pdf",
                        mime="application/pdf",
                    )

        render_review_result(result)


def page_github_analyzer():
    """GitHub Repository Analyzer page."""
    st.markdown("""<div class="section-header" style="font-size:1.5rem">🐙 GitHub Repository Analyzer</div>""", unsafe_allow_html=True)
    st.markdown("<p style='color:#8b949e'>Paste a GitHub repository URL to analyze all source code files automatically.</p>", unsafe_allow_html=True)

    # ── Show stored error (after rerun, button is back to normal state) ─────────
    if st.session_state.get("github_error"):
        st.error(st.session_state.pop("github_error"))

    # ── Input widgets (NOT inside st.form — forms reset state on long submits) ──
    repo_url = st.text_input(
        "GitHub Repository URL",
        placeholder="https://github.com/owner/repository",
        key="github_repo_input",
        help="Only public repositories are supported without a GitHub token.",
    )
    max_files = st.slider(
        "Maximum files to analyze", min_value=1, max_value=15, value=5,
        key="github_max_files",
        help="More files = more detailed analysis but takes longer.",
    )

    # Disable the button while a request is in flight
    analyzing = st.session_state.get("github_analyzing", False)

    btn_clicked = st.button(
        "🔍 Analyze Repository" if not analyzing else "⏳ Analyzing…",
        key="btn_github_analyze",
        use_container_width=True,
        disabled=analyzing,
    )

    if btn_clicked:
        if not repo_url.strip():
            st.warning("Please enter a GitHub repository URL.")
        elif not repo_url.startswith("https://github.com/"):
            st.error("❌ URL must start with https://github.com/")
        else:
            st.session_state["github_analyzing"] = True
            st.session_state.pop("github_reviews", None)   # clear old results
            st.rerun()

    # ── Spinner + API call happen on the rerun where github_analyzing==True ────
    if st.session_state.get("github_analyzing"):
        repo = st.session_state.get("github_repo_input", "")
        n    = st.session_state.get("github_max_files", 5)

        with st.spinner(f"🤖 Fetching and analyzing up to {n} files from GitHub… This may take a minute or two."):
            resp = api_post("/github/analyze", {"repo_url": repo, "max_files": n}, timeout=300)

        st.session_state["github_analyzing"] = False   # always reset flag

        if resp and resp.status_code == 200:
            reviews = resp.json()
            st.session_state["github_reviews"] = reviews
            st.session_state["github_repo_url"] = repo
            st.session_state["github_success_popup"] = True
            st.session_state.pop("github_error", None)
            st.rerun()
        elif resp:
            try:
                detail = resp.json().get("detail", "Unknown error")
            except Exception:
                detail = resp.text or "Unknown error"
            # Store error + rerun so button resets to normal state
            st.session_state["github_error"] = f"❌ Analysis failed: {detail}"
            st.rerun()
        else:
            # api_post() already showed its own connection error via st.error()
            st.session_state["github_error"] = "❌ Cannot reach the backend server. Please make sure it is running on port 8000 and try again."
            st.rerun()

    # ── Success popup for GitHub ────────────────────────────────────────────────
    if st.session_state.get("github_success_popup"):
        reviews_count = len(st.session_state.get("github_reviews", []))
        _, center_col, _ = st.columns([1, 2, 1])
        with center_col:
            st.markdown(f"""
            <div class="success-popup-card">
                <div style="font-size:3.5rem; margin-bottom:0.6rem;">✅</div>
                <div style="font-size:1.4rem; font-weight:700; color:#3fb950; margin-bottom:0.4rem;">
                    Repository Analyzed!
                </div>
                <div style="font-size:0.9rem; color:#8b949e; line-height:1.6;">
                    <b style="color:#e6edf3;">{reviews_count} file(s)</b> reviewed by AI.<br>
                    Scroll down to see the results.
                </div>
            </div>
            """, unsafe_allow_html=True)
            if st.button("✕  Close", key="close_github_popup", use_container_width=True):
                st.session_state["github_success_popup"] = False
                st.rerun()

    # Show GitHub analysis results
    if st.session_state.get("github_reviews"):
        reviews = st.session_state["github_reviews"]
        repo_url_display = st.session_state.get("github_repo_url", "")

        st.markdown(f"""
        <div class="card">
            <b>🐙 Repository:</b> <a href="{repo_url_display}" style="color:#58a6ff">{repo_url_display}</a>
            &nbsp;|&nbsp; <b>{len(reviews)} files analyzed</b>
        </div>
        """, unsafe_allow_html=True)

        # Summary scores
        all_scores = [r.get("result", {}).get("scores", {}).get("overall", 0) for r in reviews]
        avg = sum(all_scores) / len(all_scores) if all_scores else 0

        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f"""<div class="metric-card"><div class="metric-number">{len(reviews)}</div><div class="metric-label">Files Analyzed</div></div>""", unsafe_allow_html=True)
        with col2:
            st.markdown(f"""<div class="metric-card"><div class="metric-number">{avg:.1f}/10</div><div class="metric-label">Avg Quality Score</div></div>""", unsafe_allow_html=True)
        with col3:
            total_bugs = sum(len(r.get("result", {}).get("bugs", [])) for r in reviews)
            st.markdown(f"""<div class="metric-card"><div class="metric-number">{total_bugs}</div><div class="metric-label">Total Bugs Found</div></div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Per-file results in expanders
        for review in reviews:
            result = review.get("result", {})
            scores = result.get("scores", {})
            overall = scores.get("overall", 0)
            fname = review.get("filename", "Unknown file")

            with st.expander(f"{score_emoji(overall)} {fname} — Score: {overall:.1f}/10", expanded=False):
                # Display summary only inside expander to avoid nested expander error
                st.markdown(f"<p style='color:#c9d1d9'>{result.get('summary','')}</p>", unsafe_allow_html=True)
                scores = result.get('scores', {})
                overall_s = scores.get('overall', 0)
                cols = st.columns(5)
                for col, (lbl, key) in zip(cols, [("📖 Read","readability"),("⚡ Perf","performance"),("🔒 Sec","security"),("🔧 Maint","maintainability"),("⭐ Overall","overall")]):
                    with col:
                        v = scores.get(key, 0)
                        st.markdown(f"<div class='metric-card'><div class='metric-number' style='font-size:1.3rem'>{v:.1f}</div><div class='metric-label'>{lbl}</div></div>", unsafe_allow_html=True)
                bugs = result.get('bugs', [])
                if bugs:
                    st.markdown(f"**🐛 {len(bugs)} bug(s) found**")
                    for b in bugs[:3]:
                        sev = b.get('severity','medium').lower()
                        st.markdown(f"<span class='sev-{sev}'>{sev.upper()}</span> {b.get('description','')}" , unsafe_allow_html=True)
                st.session_state[f"show_full_{result.get('id', overall)}"] = True


def page_history():
    """Review History page."""
    st.markdown("""<div class="section-header" style="font-size:1.5rem">📚 Review History</div>""", unsafe_allow_html=True)

    resp = api_get("/review/history", {"limit": 50})
    if not resp or resp.status_code != 200:
        st.error("Could not load review history.")
        return

    reviews = resp.json()

    if not reviews:
        st.markdown("""
        <div class="card" style="text-align:center;padding:3rem">
            <div style="font-size:3rem">📭</div>
            <h3 style="color:#58a6ff">No reviews yet</h3>
            <p style="color:#8b949e">Start by reviewing some code!</p>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown(f"<p style='color:#8b949e'>{len(reviews)} reviews found</p>", unsafe_allow_html=True)

    # Check if we should show a specific review
    view_id = st.session_state.pop("view_review_id", None)

    for r in reviews:
        score = r.get("overall_score", 0)
        cls = score_class(score)
        emoji = score_emoji(score)
        name = r.get("filename") or f"{r.get('language','code').capitalize()} snippet"
        created = r.get("created_at", "")[:19].replace("T", " ") if r.get("created_at") else "—"
        summary = r.get("summary", "")[:120]

        col_info, col_meta, col_actions = st.columns([4, 2, 1])
        with col_info:
            st.markdown(f"""
            <div style="padding:0.5rem 0">
                <div style="font-weight:600;color:#e6edf3">📄 {name}</div>
                <div style="color:#8b949e;font-size:12px;margin-top:2px">{summary}...</div>
            </div>
            """, unsafe_allow_html=True)
        with col_meta:
            st.markdown(f"""
            <div style="padding:0.5rem 0">
                <span class="score-badge {cls}">{emoji} {score:.1f}/10</span><br>
                <span style="color:#8b949e;font-size:11px">{created}</span>
            </div>
            """, unsafe_allow_html=True)
        with col_actions:
            if st.button("👁️", key=f"hist_view_{r['id']}", help="View full review"):
                st.session_state["expanded_review_id"] = r["id"]

        # Expand full review inline if selected
        if st.session_state.get("expanded_review_id") == r["id"] or view_id == r["id"]:
            with st.spinner("Loading review..."):
                detail_resp = api_get(f"/review/{r['id']}")
            if detail_resp and detail_resp.status_code == 200:
                detail = detail_resp.json()
                st.markdown(f"""
                <div class="card" style="border: 1px solid #58a6ff; margin-top:0.5rem; padding:1.5rem; border-radius:12px">
                    <div class="section-header" style="font-size:1.1rem; margin-top:0">📊 Full Review — {name}</div>
                </div>""", unsafe_allow_html=True)
                render_review_result(detail.get("result", {}))

                # PDF download
                if st.button("📥 Download PDF", key=f"pdf_{r['id']}"):
                    pdf_resp = api_get(f"/export/pdf/{r['id']}", timeout=30)
                    if pdf_resp and pdf_resp.status_code == 200:
                        st.download_button(
                            label="⬇️ Save PDF",
                            data=pdf_resp.content,
                            file_name=f"code_review_{r['id'][:8]}.pdf",
                            mime="application/pdf",
                            key=f"dl_pdf_{r['id']}",
                        )

        st.markdown("<hr style='border-color:#21262d;margin:0.5rem 0'>", unsafe_allow_html=True)


# ─── Sidebar Navigation ────────────────────────────────────────────────────────

def render_sidebar():
    """Render the sidebar navigation."""
    with st.sidebar:
        st.markdown("""
        <div style="text-align:center;padding:1rem 0 0.5rem">
            <div style="font-size:2.5rem">🤖</div>
            <h2 style="color:#58a6ff;margin:0;font-size:1.1rem">AI Code Reviewer</h2>
            <p style="color:#8b949e;font-size:0.75rem;margin-top:4px">Powered by Groq LLM</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Navigation items
        nav_items = [
            ("dashboard", "🏠 Dashboard"),
            ("code_review", "🔍 Code Review"),
            ("github", "🐙 GitHub Analyzer"),
            ("history", "📚 Review History"),
        ]

        current_page = st.session_state.get("page", "login")
        for page_key, label in nav_items:
            is_active = current_page == page_key
            if st.button(
                label,
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state["page"] = page_key
                st.rerun()

        st.markdown("---")

        # User info
        user = st.session_state.get("user", {})
        if user:
            st.markdown(f"""
            <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;padding:12px;margin-bottom:12px">
                <div style="font-weight:600;color:#e6edf3">👤 {user.get('name','User')}</div>
                <div style="color:#8b949e;font-size:11px;margin-top:2px">{user.get('email','')}</div>
            </div>
            """, unsafe_allow_html=True)

        if st.button("🚪 Logout", use_container_width=True):
            # SECURITY: Clear all session state on logout
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

        st.markdown("---")
        st.markdown("""
        <div style="color:#8b949e;font-size:11px;text-align:center">
            <b>Supported Languages</b><br>
            🐍 Python &nbsp; 🟨 JS &nbsp; ☕ Java &nbsp; ⚙️ C++
        </div>
        """, unsafe_allow_html=True)


# ─── Main App Router ───────────────────────────────────────────────────────────

def main():
    """Main app entry point — handles routing between pages."""

    # Initialize session state defaults
    if "page" not in st.session_state:
        st.session_state["page"] = "login"

    # Route: not logged in → show login page
    if not st.session_state.get("token"):
        page_login()
        return

    # Logged in → show sidebar + current page
    render_sidebar()

    current_page = st.session_state.get("page", "dashboard")

    if current_page == "dashboard":
        page_dashboard()
    elif current_page == "code_review":
        page_code_review()
    elif current_page == "github":
        page_github_analyzer()
    elif current_page == "history":
        page_history()
    else:
        page_dashboard()


if __name__ == "__main__":
    main()
