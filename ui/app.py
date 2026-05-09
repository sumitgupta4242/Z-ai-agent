"""
ui/app.py  —  Local AI Google Workspace Controller
Run: streamlit run ui/app.py  (from the project root)

Setup flow enforced in the UI:
  Step 1 → Upload client_secret.json
  Step 2 → Connect Google Account (OAuth)
  Step 3 → Start chatting
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
import streamlit as st
from auth.google_auth import (
    get_credentials, save_uploaded_secret,
    is_authenticated, clear_token,
)
from ollama_agent import OllamaAgent, list_ollama_models, check_ollama_running

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Workspace AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }
.stApp { background-color: #0d0f14; color: #e2e8f0; }
section[data-testid="stSidebar"] { background-color: #111318 !important; border-right: 1px solid #1e2330; }

/* Setup steps */
.step-card {
    background: #111820; border: 1px solid #1e2c40;
    border-radius: 10px; padding: 20px 24px; margin-bottom: 16px;
}
.step-card.done { border-left: 3px solid #22c55e; }
.step-card.active { border-left: 3px solid #3b82f6; }
.step-card.waiting { border-left: 3px solid #334155; opacity: 0.5; }
.step-title { font-family: 'IBM Plex Mono', monospace; font-size: 0.9rem; color: #94a3b8; margin-bottom: 10px; }
.step-title.done { color: #22c55e; }
.step-title.active { color: #60a5fa; }

/* Chat bubbles */
.chat-user {
    background: #1a2035; border: 1px solid #2a3555;
    border-radius: 12px 12px 4px 12px; padding: 12px 16px;
    margin: 8px 0; margin-left: 12%; color: #a5c9ff; font-size: 0.93rem;
}
.chat-assistant {
    background: #0e1520; border: 1px solid #1e2c40; border-left: 3px solid #3b82f6;
    border-radius: 4px 12px 12px 12px; padding: 12px 16px;
    margin: 8px 0; margin-right: 12%; color: #e2e8f0; font-size: 0.93rem;
}
.tool-badge {
    background: #0f2235; border: 1px solid #1e4060; border-radius: 6px;
    padding: 5px 12px; font-family: 'IBM Plex Mono', monospace;
    font-size: 0.76rem; color: #60a5fa; display: inline-block; margin: 3px 0;
}
.tool-result {
    background: #0a1a10; border: 1px solid #1a3a20; border-left: 3px solid #22c55e;
    border-radius: 4px; padding: 8px 12px;
    font-family: 'IBM Plex Mono', monospace; font-size: 0.76rem;
    color: #86efac; margin: 3px 0; overflow-x: auto; white-space: pre-wrap;
}
.tool-error {
    background: #1a0a0a; border: 1px solid #3a1a1a; border-left: 3px solid #ef4444;
    border-radius: 4px; padding: 8px 12px;
    font-family: 'IBM Plex Mono', monospace; font-size: 0.76rem;
    color: #fca5a5; margin: 3px 0;
}

/* Status pills */
.pill-green { background:#0a2010;color:#22c55e;border:1px solid #1a4020;padding:4px 12px;border-radius:20px;font-size:0.78rem;font-family:'IBM Plex Mono',monospace;display:inline-block; }
.pill-red   { background:#1a0808;color:#ef4444;border:1px solid #3a1010;padding:4px 12px;border-radius:20px;font-size:0.78rem;font-family:'IBM Plex Mono',monospace;display:inline-block; }
.pill-blue  { background:#08101a;color:#60a5fa;border:1px solid #102040;padding:4px 12px;border-radius:20px;font-size:0.78rem;font-family:'IBM Plex Mono',monospace;display:inline-block; }

/* Buttons */
.stButton > button {
    background: #1e2d45; color: #60a5fa; border: 1px solid #2a4060;
    border-radius: 6px; font-family: 'IBM Plex Mono', monospace; font-size: 0.82rem;
}
.stButton > button:hover { background: #2a3d60; border-color: #3b82f6; color: #93c5fd; }

/* Inputs */
.stTextInput > div > div > input {
    background: #111820 !important; color: #e2e8f0 !important;
    border: 1px solid #1e2c40 !important; border-radius: 8px !important;
}
.stSelectbox > div > div { background: #111820; color: #e2e8f0; border: 1px solid #1e2c40; }
div[data-testid="stFileUploader"] { background: #0d1520; border: 1px dashed #2a3555; border-radius: 8px; }
h1 { font-family: 'IBM Plex Mono', monospace !important; color: #e2e8f0 !important; font-size: 1.6rem !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state init ─────────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "agent": None,
        "messages": [],
        "model": "llama3",
        "authed": is_authenticated(),
        "secret_saved": os.path.exists("client_secret.json"),
        "setup_done": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

# Derive setup_done
st.session_state.setup_done = (
    st.session_state.secret_saved
    and st.session_state.authed
    and check_ollama_running()
)

# ── SIDEBAR ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## `workspace_ai`")
    st.caption("Local AI · Google Workspace")
    st.divider()

    # Ollama status
    ollama_ok = check_ollama_running()
    if ollama_ok:
        models = list_ollama_models()
        st.markdown('<span class="pill-green">● Ollama running</span>', unsafe_allow_html=True)
        if models:
            st.session_state.model = st.selectbox(
                "Model", models,
                index=models.index(st.session_state.model) if st.session_state.model in models else 0,
                label_visibility="collapsed",
            )
        else:
            st.warning("No models. Run: `ollama pull llama3`")
    else:
        st.markdown('<span class="pill-red">● Ollama offline</span>', unsafe_allow_html=True)
        st.error("Run: `ollama serve`")

    st.divider()

    # Google auth status
    if st.session_state.authed:
        st.markdown('<span class="pill-green">● Google connected</span>', unsafe_allow_html=True)
        if st.button("🔓 Sign out of Google"):
            clear_token()
            st.session_state.authed = False
            st.rerun()
    else:
        st.markdown('<span class="pill-red">● Google not connected</span>', unsafe_allow_html=True)

    st.divider()

    if st.session_state.setup_done:
        st.markdown('<span class="pill-blue">✓ Ready to chat</span>', unsafe_allow_html=True)
        st.divider()
        if st.button("🗑️ Clear chat history"):
            st.session_state.messages = []
            if st.session_state.agent:
                st.session_state.agent.reset()
            st.rerun()

    st.markdown("""
<div style="font-family:'IBM Plex Mono',monospace;font-size:0.7rem;color:#334155;line-height:1.8;margin-top:16px;">
🔒 AI runs 100% locally<br>
📁 Credentials stay on disk<br>
🚫 No OpenAI / Anthropic used
</div>
""", unsafe_allow_html=True)

# ── MAIN ───────────────────────────────────────────────────────────────────────
st.markdown("# `Local AI Workspace Controller`")
st.markdown(
    '<div style="color:#475569;font-size:0.88rem;margin-bottom:28px;">'
    'Gmail · Calendar · Drive · Sheets · Docs · Contacts — via natural language · powered by Ollama'
    '</div>',
    unsafe_allow_html=True,
)

# ══════════════════════════════════════════════════════════════
#  SETUP FLOW  (shown until all 3 steps complete)
# ══════════════════════════════════════════════════════════════
if not st.session_state.setup_done:

    st.markdown("### Setup")
    st.markdown("Complete the three steps below to start chatting.")
    st.markdown("")

    # ── STEP 1: Upload client_secret.json ─────────────────────
    step1_done = st.session_state.secret_saved
    card1_class = "done" if step1_done else "active"
    title1_class = "done" if step1_done else "active"
    icon1 = "✅" if step1_done else "①"

    st.markdown(
        f'<div class="step-card {card1_class}">'
        f'<div class="step-title {title1_class}">{icon1} Upload Google OAuth credentials</div>',
        unsafe_allow_html=True,
    )

    if step1_done:
        st.markdown("**`client_secret.json` found** — credentials are ready.")
        if st.button("🔄 Replace credentials file"):
            st.session_state.secret_saved = False
            st.rerun()
    else:
        st.markdown(
            "Download your **OAuth 2.0 Client ID** (Desktop App) from "
            "[Google Cloud Console](https://console.cloud.google.com/apis/credentials) "
            "and upload it here. The file never leaves your machine."
        )
        uploaded = st.file_uploader(
            "Upload client_secret.json",
            type=["json"],
            key="secret_uploader",
            label_visibility="collapsed",
        )
        if uploaded is not None:
            try:
                raw = uploaded.read()
                # Basic validation — must have web or installed key
                parsed = json.loads(raw)
                if "installed" not in parsed and "web" not in parsed:
                    st.error("This doesn't look like a valid OAuth client secret file. "
                             "Make sure you download the 'Desktop App' type from Google Cloud Console.")
                else:
                    save_uploaded_secret(raw)
                    st.session_state.secret_saved = True
                    st.success("✅ client_secret.json saved!")
                    st.rerun()
            except json.JSONDecodeError:
                st.error("Invalid JSON file.")
            except Exception as e:
                st.error("Error saving file: " + str(e))

    st.markdown("</div>", unsafe_allow_html=True)

    # ── STEP 2: Google OAuth ───────────────────────────────────
    step2_done = st.session_state.authed
    if step1_done:
        card2_class = "done" if step2_done else "active"
        title2_class = "done" if step2_done else "active"
        icon2 = "✅" if step2_done else "②"
    else:
        card2_class = "waiting"
        title2_class = ""
        icon2 = "②"

    st.markdown(
        f'<div class="step-card {card2_class}">'
        f'<div class="step-title {title2_class}">{icon2} Connect your Google Account</div>',
        unsafe_allow_html=True,
    )

    if step2_done:
        st.markdown("**Google account connected.** Token saved to `token.json`.")
    elif step1_done:
        st.markdown(
            "Click the button below. A browser window will open asking you to "
            "sign in and grant permissions for Gmail, Calendar, Drive, Sheets, Docs, and Contacts."
        )
        if os.path.exists(os.path.join(os.path.expanduser("~"), ".workspace_ai_token.json")):
            st.warning("⚠️ A `token.json` already exists but may be broken. Click Reset to delete it first.")
            if st.button("🗑️ Reset token.json"):
                clear_token()
                st.session_state.authed = False
                st.success("Deleted. Now click Connect below.")
                st.rerun()
        if st.button("🔑 Connect Google Account (opens browser)"):
            with st.spinner("Waiting for browser authorization…"):
                try:
                    clear_token()  # always wipe stale token before fresh auth
                    get_credentials()
                    st.session_state.authed = True
                    st.success("✅ Google account connected!")
                    st.rerun()
                except Exception as e:
                    err = str(e)
                    clear_token()
                    st.error("OAuth failed: " + err)
                    if "refresh_token" in err or "expected format" in err:
                        st.info("Stale token cleared. Please click Connect again.")
    else:
        st.markdown("*Complete Step 1 first.*")

    st.markdown("</div>", unsafe_allow_html=True)

    # ── STEP 3: Ollama ─────────────────────────────────────────
    step3_done = ollama_ok
    if step1_done and step2_done:
        card3_class = "done" if step3_done else "active"
        title3_class = "done" if step3_done else "active"
        icon3 = "✅" if step3_done else "③"
    else:
        card3_class = "waiting"
        title3_class = ""
        icon3 = "③"

    st.markdown(
        f'<div class="step-card {card3_class}">'
        f'<div class="step-title {title3_class}">{icon3} Start Ollama locally</div>',
        unsafe_allow_html=True,
    )

    if step3_done:
        st.markdown("**Ollama is running.** Model: `" + st.session_state.model + "`")
    else:
        st.markdown(
            "Ollama is not detected. Open a terminal and run:"
        )
        st.code("ollama serve\nollama pull llama3", language="bash")
        if st.button("🔄 Check again"):
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    if step1_done and step2_done and step3_done:
        st.success("🎉 All set! Reload the page or wait a moment…")
        st.rerun()

    st.stop()   # Don't show the chat UI until setup is complete

# ══════════════════════════════════════════════════════════════
#  CHAT UI  (shown only after setup is complete)
# ══════════════════════════════════════════════════════════════

# Status bar
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown('<div class="pill-green">● Ollama OK</div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="pill-green">● Google Auth</div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="pill-blue">Model: ' + st.session_state.model + '</div>', unsafe_allow_html=True)
with c4:
    turns = len([m for m in st.session_state.messages if m["role"] == "user"])
    st.markdown('<div class="pill-blue">Turns: ' + str(turns) + '</div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Chat history
if not st.session_state.messages:
    st.markdown("""
<div style="text-align:center;padding:48px 20px;color:#334155;">
    <div style="font-size:2.8rem;margin-bottom:14px">⚡</div>
    <div style="font-family:'IBM Plex Mono',monospace;font-size:0.85rem;color:#475569;line-height:2;">
        "Show me my next 5 meetings"<br>
        "Find emails from Rahul with invoice in subject"<br>
        "Create a doc called Q3 Notes and add a summary"<br>
        "Search Drive for last month's report and share it with priya@co.com"
    </div>
</div>
""", unsafe_allow_html=True)

for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown('<div class="chat-user">👤 ' + msg["content"] + '</div>', unsafe_allow_html=True)
    elif msg["role"] == "tool_call":
        params_str = json.dumps(msg["params"])
        st.markdown(
            '<div class="tool-badge">⚙ ' + msg["tool"] + '(' + params_str + ')</div>',
            unsafe_allow_html=True,
        )
    elif msg["role"] == "tool_result":
        preview = msg["content"][:400] + ("…" if len(msg["content"]) > 400 else "")
        if msg["status"] == "success":
            st.markdown('<div class="tool-result">✅ ' + msg["tool"] + ' →\n' + preview + '</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="tool-error">❌ ' + msg["tool"] + ' error: ' + preview + '</div>', unsafe_allow_html=True)
    elif msg["role"] == "assistant":
        st.markdown('<div class="chat-assistant">🤖 ' + msg["content"] + '</div>', unsafe_allow_html=True)

# Input form
st.markdown("<br>", unsafe_allow_html=True)
with st.form("chat_form", clear_on_submit=True):
    col_in, col_btn = st.columns([6, 1])
    with col_in:
        user_input = st.text_input(
            "Message",
            placeholder="e.g. 'Show my calendar for tomorrow' or 'Find unread emails from last week'",
            label_visibility="collapsed",
        )
    with col_btn:
        submitted = st.form_submit_button("Send ▶", use_container_width=True)

if submitted and user_input.strip():
    # Init / re-init agent if model changed
    if (st.session_state.agent is None
            or st.session_state.agent.model != st.session_state.model):
        st.session_state.agent = OllamaAgent(model=st.session_state.model)

    st.session_state.messages.append({"role": "user", "content": user_input.strip()})

    def on_tool_call(tool_name, params, preamble=""):
        if preamble:
            st.session_state.messages.append({"role": "assistant", "content": preamble})
        st.session_state.messages.append({
            "role": "tool_call", "tool": tool_name, "params": params,
        })

    def on_tool_result(tool_name, result_text, status):
        st.session_state.messages.append({
            "role": "tool_result", "tool": tool_name,
            "content": result_text, "status": status,
        })

    with st.spinner("Thinking…"):
        try:
            reply = st.session_state.agent.chat(
                user_input.strip(),
                on_tool_call=on_tool_call,
                on_tool_result=on_tool_result,
            )
            st.session_state.messages.append({"role": "assistant", "content": reply})
        except ConnectionError as e:
            st.session_state.messages.append({
                "role": "assistant",
                "content": "❌ **Connection Error**: " + str(e),
            })
        except Exception as e:
            st.session_state.messages.append({
                "role": "assistant",
                "content": "❌ **Error**: " + str(e),
            })

    st.rerun()