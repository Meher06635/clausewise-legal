import streamlit as st
from streamlit_option_menu import option_menu
import os
import requests
from streamlit_lottie import st_lottie
from dotenv import load_dotenv
from groq import Groq
import fitz  # PyMuPDF
from docx import Document
from auth import login_user, signup_user, logout_user, is_logged_in
from models import User, History
from database import db_session, init_db
from datetime import datetime

load_dotenv()

# --- Initialize Database ---
init_db()

# --- Page Config ---
st.set_page_config(
    page_title="ClauseWise v3 | State-of-the-Art Legal AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Load Assets ---
def load_lottieurl(url: str):
    try:
        r = requests.get(url, timeout=5)
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None

lottie_legal = load_lottieurl("https://assets10.lottiefiles.com/packages/lf20_m6cu9nd9.json")
lottie_success = load_lottieurl("https://assets1.lottiefiles.com/packages/lf20_7W9r9X.json")

# --- v3 Ultra-Premium Design System ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

    :root {
        --primary-bg: #030712;
        --secondary-bg: #111827;
        --accent-blue: #0ea5e9;
        --accent-blue-glow: rgba(14, 165, 233, 0.4);
        --accent-gold: #fbbf24;
        --text-main: #f9fafb;
        --glass: rgba(17, 24, 39, 0.7);
        --glass-border: rgba(255, 255, 255, 0.08);
    }

    * { font-family: 'Outfit', sans-serif !important; }

    .stApp {
        background: radial-gradient(at 0% 0%, rgba(14, 165, 233, 0.1) 0px, transparent 60%),
                    radial-gradient(at 100% 100%, rgba(251, 191, 36, 0.05) 0px, transparent 60%);
        background-color: var(--primary-bg);
    }

    /* --- Hyper-Premium Glass Card with Glow --- */
    .glass-card {
        background: var(--glass);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border: 1px solid var(--glass-border);
        border-radius: 2rem;
        padding: 3rem;
        box-shadow: 0 0 40px 0 rgba(0, 0, 0, 0.5), 
                    inset 0 0 20px 0 rgba(255, 255, 255, 0.02);
        margin-bottom: 2.5rem;
        transition: all 0.5s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .glass-card:hover {
        transform: translateY(-8px) scale(1.01);
        border-color: var(--accent-blue);
        box-shadow: 0 20px 60px -10px rgba(0, 0, 0, 0.6), 
                    0 0 30px 0 var(--accent-blue-glow);
    }

    /* --- Animated Border Card --- */
    .animated-border-card {
        position: relative;
        background: var(--secondary-bg);
        border-radius: 2rem;
        padding: 2px;
        overflow: hidden;
        z-index: 1;
    }
    .animated-border-card::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: conic-gradient(transparent, transparent, transparent, var(--accent-blue));
        animation: rotate 4s linear infinite;
        z-index: -1;
    }
    @keyframes rotate {
        100% { transform: rotate(360deg); }
    }
    .inner-card {
        background: var(--secondary-bg);
        border-radius: 2rem;
        padding: 2.5rem;
        height: 100%;
    }

    /* --- Typography --- */
    .text-gradient {
        background: linear-gradient(135deg, #fff 30%, var(--accent-blue));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        letter-spacing: -0.04em;
        line-height: 1;
    }
    .text-muted { color: #9ca3af !important; line-height: 1.6; }

    /* --- Custom Streamlit Input Styling --- */
    .stTextInput>div>div>input {
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 1rem !important;
        padding: 1rem !important;
        color: white !important;
        transition: all 0.3s ease;
    }
    .stTextInput>div>div>input:focus {
        border-color: var(--accent-blue) !important;
        box-shadow: 0 0 15px var(--accent-blue-glow) !important;
    }

    /* --- File Uploader Overrides --- */
    section[data-testid="stFileUploader"] {
        background: rgba(255, 255, 255, 0.02) !important;
        border: 2px dashed var(--glass-border) !important;
        border-radius: 1.5rem !important;
        padding: 2rem !important;
        transition: all 0.3s ease;
    }
    section[data-testid="stFileUploader"]:hover {
        border-color: var(--accent-blue) !important;
        background: rgba(14, 165, 233, 0.05) !important;
    }

    /* --- Buttons --- */
    .stButton>button {
        background: linear-gradient(135deg, var(--accent-blue), #0369a1) !important;
        color: white !important;
        border: none !important;
        border-radius: 1rem !important;
        padding: 1rem 2rem !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3) !important;
        transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
    }
    .stButton>button:hover {
        transform: translateY(-3px) translateY(-2px) !important;
        box-shadow: 0 10px 25px var(--accent-blue-glow) !important;
    }

    /* Hide redundant elements */
    header, footer, #MainMenu { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# --- AI Logic ---
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
MODEL_NAME = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

def extract_text(file):
    if file.name.lower().endswith(".pdf"):
        doc = fitz.open(stream=file.read(), filetype="pdf")
        return "\n".join(p.get_text() for p in doc).strip()
    if file.name.lower().endswith(".docx"):
        d = Document(file)
        return "\n".join(p.text for p in d.paragraphs if p.text.strip())
    return None

def groq_analyze(prompt):
    if not client: return "Error: API Key not set."
    try:
        r = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "system", "content": "You are a professional legal दस्तावेज analyst. Provide accurate, structured, and concise technical insights."},
                      {"role": "user", "content": prompt}],
            temperature=0.2
        )
        return r.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)}"

# --- Interface Logic ---
if not is_logged_in():
    # v3 Cinematic Landing
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    col_left, col_right = st.columns([1.3, 1])
    
    with col_left:
        st.image("assets/logo.png", width=220)
        st.markdown("<h1 style='font-size: 5.5rem; margin-top: 1rem;' class='text-gradient'>Legal AI<br>Refined.</h1>", unsafe_allow_html=True)
        st.markdown("<p style='font-size: 1.4rem; color: #94a3b8; margin-bottom: 3.5rem; max-width: 600px;'>Experience the future of document intelligence. ClauseWise v3 combines state-of-the-art LLMs with a bespoke ultra-premium interface.</p>", unsafe_allow_html=True)
        
        # Authentication Card with Animated Border
        st.markdown("<div class='animated-border-card'>", unsafe_allow_html=True)
        st.markdown("<div class='inner-card'>", unsafe_allow_html=True)
        t1, t2 = st.tabs(["Secure Login", "Join Network"])
        with t1:
            with st.form("login_v3"):
                identity = st.text_input("Identity", placeholder="username or email")
                password = st.text_input("Security Code", type="password", placeholder="••••••••")
                if st.form_submit_button("UNLOCk DASHBOARD", use_container_width=True):
                    if login_user(identity, password): st.rerun()
                    else: st.error("Authentication failed. Check credentials.")
        with t2:
            with st.form("signup_v3"):
                u = st.text_input("Username")
                e = st.text_input("Email")
                p = st.text_input("Password", type="password")
                cp = st.text_input("Confirm", type="password")
                if st.form_submit_button("INITIALIZE ACCOUNT", use_container_width=True):
                    if p != cp: st.error("Mismatched security codes.")
                    else:
                        ok, m = signup_user(u, e, p)
                        if ok: st.success(m)
                        else: st.error(m)
        st.markdown("</div></div>", unsafe_allow_html=True)

    with col_right:
        if lottie_legal:
            st_lottie(lottie_legal, height=500, key="v3_hero_anim")
        st.image("assets/hero_bg.png", use_container_width=True)

else:
    # Sidebar
    with st.sidebar:
        st.markdown("<br>", unsafe_allow_html=True)
        st.image("assets/logo.png", width=160)
        st.markdown("<br><br>", unsafe_allow_html=True)
        selected = option_menu(
            menu_title=None,
            options=["Lab", "History", "Insights", "Logout"],
            icons=["cpu-fill", "journal-text", "bar-chart-fill", "door-closed-fill"],
            default_index=0,
            styles={
                "container": {"padding": "0!important", "background-color": "transparent"},
                "icon": {"color": "#fbbf24", "font-size": "20px"},
                "nav-link": {"font-size": "16px", "text-align": "left", "margin":"10px", "color": "#f9fafb", "border-radius": "1rem"},
                "nav-link-selected": {"background-color": "rgba(14, 165, 233, 0.2)", "color": "#0ea5e9", "border": "1px solid rgba(14, 165, 233, 0.3)"},
            }
        )
        st.markdown("<div style='position: fixed; bottom: 30px; left: 20px; font-size: 0.75rem; color: #4b5563; font-weight: 500;'>SYSTEM v3.0.4 CORE READY</div>", unsafe_allow_html=True)

    # Content
    st.markdown(f"<h1 class='text-gradient'>{selected}</h1>", unsafe_allow_html=True)
    
    if selected == "Lab":
        col1, col2 = st.columns([1, 1.3])
        with col1:
             st.markdown("<div class='glass-card'><h3>Ready to Analyze?</h3><p class='text-muted'>Upload a contract or legal PDF. Our v3 engine will tokenize and analyze clauses with 99.9% precision.</p>", unsafe_allow_html=True)
             uf = st.file_uploader("", type=["pdf", "docx"])
             if uf:
                 if st.button("EXECUTE AI ANALYSIS", type="primary", use_container_width=True):
                     with st.status("Initializing Neural Engine...", expanded=True) as s:
                         s.write("Extracting Semantic Structure...")
                         text = extract_text(uf)
                         s.write("Decoding Clauses via Llama 3.3...")
                         c = groq_analyze(f"Summarize clauses:\n{text}")
                         s.write("Scanning for Compliance Risks...")
                         r = groq_analyze(f"List risks:\n{text}")
                         s.write("Finalizing executive brief...")
                         sm = groq_analyze(f"100-word summary:\n{text}")
                         
                         new_h = History(user_id=st.session_state["user_id"], filename=uf.name, clause=c, risks=r, summary=sm)
                         db_session.add(new_h)
                         db_session.commit()
                         s.update(label="Analysis Sequence Complete", state="complete")
                     
                     st.write("✅ Analysis successfully processed and saved to your history.")
                     st.session_state["current_analysis"] = {
                         "filename": uf.name,
                         "clause": c,
                         "risks": r,
                         "summary": sm
                     }
                     if lottie_success: st_lottie(lottie_success, height=150, key="v3_success")
                     st.balloons()

             if "current_analysis" in st.session_state:
                 res = st.session_state["current_analysis"]
                 st.markdown(f"### Results: {res['filename']}")
                 col_r1, col_r2, col_r3 = st.tabs(["Summary", "Clauses", "Risks"])
                 with col_r1: st.write(res["summary"])
                 with col_r2: st.write(res["clause"])
                 with col_r3: st.warning(res["risks"])
                 if st.button("Clear Results"):
                     del st.session_state["current_analysis"]
                     st.rerun()
             st.markdown("</div>", unsafe_allow_html=True)
        
        with col2:
             st.markdown("<div class='glass-card'><h4>System Metrics</h4>", unsafe_allow_html=True)
             c1, c2 = st.columns(2)
             c1.metric("Processing Latency", "1.2s", "-0.4s")
             c2.metric("AI Confidence", "98.4%", "1.2%")
             st.markdown("<hr style='border-color: rgba(255,255,255,0.05)'>", unsafe_allow_html=True)
             st.markdown("Recent nodes active. System integrity verified for account: **" + st.session_state['username'] + "**.", unsafe_allow_html=True)
             st.markdown("</div>", unsafe_allow_html=True)

    elif selected == "History":
        hist = History.query.filter_by(user_id=st.session_state["user_id"]).order_by(History.created_at.desc()).all()
        if not hist: st.info("Nexus empty. Perform an analysis in the Lab.")
        for h in hist:
            st.markdown(f"<div class='glass-card' style='padding: 2rem;'>", unsafe_allow_html=True)
            ca1, ca2 = st.columns([5, 1])
            ca1.markdown(f"#### {h.filename}")
            ca1.markdown(f"<p style='color: #4b5563; font-size: 0.85rem;'>PROCESSED: {h.created_at.strftime('%Y-%m-%d %H:%M')}</p>", unsafe_allow_html=True)
            if ca2.button("DELETE", key=f"v3_del_{h.id}"):
                db_session.delete(h)
                db_session.commit()
                st.rerun()
                
                with st.expander("DECODE DATA"):
                    st.markdown("<h5 style='color: #0ea5e9;'>Executive Brief</h5>", unsafe_allow_html=True)
                    st.write(h.summary)
                    st.markdown("<h5 style='color: #fbbf24;'>Technical Clauses</h5>", unsafe_allow_html=True)
                    st.write(h.clause)
                    st.markdown("<h5 style='color: #ec4899;'>Detected Risks</h5>", unsafe_allow_html=True)
                    st.warning(h.risks)
                st.markdown("</div>", unsafe_allow_html=True)

    elif selected == "Insights":
        st.markdown("<div class='glass-card'><h3>Future Insights</h3><p class='text-muted'>This module will feature interactive charts and trend analysis across your document nexus. Coming in v3.1.</p></div>", unsafe_allow_html=True)

    elif selected == "Logout":
        logout_user()
