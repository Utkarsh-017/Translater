import streamlit as st
from processor import AI_Engine

# 1. SETUP PAGE (Sidebar starts open)
st.set_page_config(page_title="LangBuddy", layout="wide", initial_sidebar_state="expanded")

# 2. LOAD ENGINE (Cached)
@st.cache_resource(show_spinner="Loading Heavy AI Models... This takes 1 minute...")
def load_ai():
    return AI_Engine()

with st.spinner("Starting AI Engine... Please wait..."):
    engine = load_ai()

# 3. INIT SESSION STATE (The Memory & UI Toggles)
def init_state():
    st.session_state.chat_log = [{
        "role": "system", 
        "content": """You are an elite, professional bilingual translator.
        Rules:
        1. Translate English to Hindi (Devanagari script) and Hindi to English.
        2. CONTEXT IS KING: Always read the previous conversation history to understand the exact context.
        3. NATURAL PHRASING: Do not use literal word-for-word translations. Use natural, conversational idioms.
        4. COMMON PHRASE CHEAT SHEET:
           - "Hello, how are you?" -> "नमस्ते, आप कैसे हैं?" or "नमस्ते, क्या हाल है?"
           - "I am fine" / "I am good" -> "मैं ठीक हूँ"
           - "What's up?" -> "क्या हो रहा है?"
           - 'Great' (Mood/Wellbeing) -> 'Theek' or 'Badhiya'. 
           - 'Great' (Status/Respect) -> 'Mahan' or 'Shrestha'. 
        5. Output ONLY the translated text. No quotes, no introductions."""
    }]
    st.session_state.display_log = []

if 'chat_log' not in st.session_state:
    init_state()

# Default to rotated for the opposite user
if 'flip_top' not in st.session_state:
    st.session_state.flip_top = True 

# --- NEW: UNDO FUNCTION ---
def undo_last_action():
    if st.session_state.display_log:
        st.session_state.display_log.pop() # Remove from screen
        # Remove the last User/Assistant pair from AI memory (keep system prompt safe)
        if len(st.session_state.chat_log) >= 3:
            st.session_state.chat_log.pop()
            st.session_state.chat_log.pop()
        st.toast("↩️ Last translation undone!", icon="✅")

# --- NEW: VOICE ABORT CHECKER ---
def check_voice_abort(txt, lang):
    """Checks if the user said 'cancel', 'mistake', etc."""
    txt_low = txt.lower()
    
    # Only abort if the phrase is short. If they said a 20-word sentence that happens to contain "stop", don't abort.
    if len(txt.split()) > 6: 
        return False
        
    if lang == "English":
        abort_words = ["cancel", "mistake", "stop", "never mind", "ignore that", "scratch that"]
    else:
        # Hindi abort words (written in english characters as whisper often transcribes short words this way before translation)
        abort_words = ["cancel", "ruko", "galti", "chhod do", "rehne do", "रद्द", "रुको", "गलती"]
        
    return any(word in txt_low for word in abort_words)


# 4. CSS (Dark Mode Glassmorphism & Column Rotation)
rotation_deg = 180 if st.session_state.flip_top else 0

st.markdown(f"""
<style>
    /* Hide default Streamlit branding */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    /* header {{visibility: hidden;}} */
    
    /* Sleek Dark/Black Background */
    [data-testid="stAppViewContainer"] {{
        background-color: #000000;
        background-image: radial-gradient(circle at 50% 0%, #1a1a24 0%, #000000 80%);
    }}
    
    /* Darken the Sidebar to match */
    [data-testid="stSidebar"] {{
        background-color: #0a0a0a !important;
    }}

    /* Unified Dark Glassmorphism Chat Box */
    .chat-box {{
        background: rgba(30, 30, 30, 0.6);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        padding: 30px 20px; 
        border-radius: 20px; 
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 20px;
        min-height: 150px;
    }}

    /* Rotate the ENTIRE Column for User B */
    div[data-testid="stColumn"]:has(.user-b-marker),
    div[data-testid="column"]:has(.user-b-marker) {{
        transform: rotate({rotation_deg}deg);
        transition: transform 0.6s cubic-bezier(0.4, 0, 0.2, 1);
    }}

    /* Pill-Shaped Gradient Buttons */
    .stButton button {{
        width: 100%; 
        height: 60px; 
        font-size: 20px; 
        font-weight: bold; 
        border-radius: 50px;
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: white;
        border: none;
        box-shadow: 0 4px 15px rgba(79, 172, 254, 0.2);
        transition: all 0.3s ease;
    }}
    .stButton button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(79, 172, 254, 0.4);
    }}
    .stButton button:active {{
        transform: translateY(1px);
    }}
    
    /* Custom Styling for the Undo Buttons */
    div[data-testid="stButton"]:has(button:contains("Undo")) button {{
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        box-shadow: none;
        font-size: 16px;
    }}
    div[data-testid="stButton"]:has(button:contains("Undo")) button:hover {{
        background: rgba(255, 50, 50, 0.2); /* Soft red on hover to indicate deletion */
        border: 1px solid rgba(255, 50, 50, 0.5);
    }}
    
    .stMarkdown p {{
        color: #e5e7eb;
    }}
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR (Settings, Recents & Clear Button) ---
with st.sidebar:
    st.markdown("<h2 style='text-align: center; color: #ffffff;'>⚙️ Controls</h2>", unsafe_allow_html=True)
    
    st.toggle("🔄 Flip User B Screen", key="flip_top")
    st.write("##")
    
    if st.button("🗑️ Clear Chat History", key="clear_btn"):
        init_state()
        st.rerun()
        
    st.markdown("---")
    st.markdown("<h3 style='text-align: center; color: #ffffff;'>🕒 History</h3>", unsafe_allow_html=True)
    
    if not st.session_state.display_log:
        st.info("No translations yet. Start speaking!")
    else:
        for entry in reversed(st.session_state.display_log):
            st.markdown(f"**{entry['sender']}**: {entry['original']}")
            st.markdown(f"↳ *{entry['translated']}*")
            st.markdown("---")

# --- TOP HALF (USER B: ENGLISH) ---
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.markdown('<div class="user-b-marker"></div>', unsafe_allow_html=True)
    
    html_b = f"""
    <div class="chat-box">
        <h3 style='text-align: center; color: #d1d5db; margin-bottom: 5px; margin-top: 0px;'>👤 User B (English)</h3>
    """
    if st.session_state.display_log:
        last = st.session_state.display_log[-1]
        if last['sender'] == 'Hindi':
            html_b += f"<div style='text-align: center; margin-bottom: 5px;'><span style='background-color: rgba(255, 255, 255, 0.1); color: #d1d5db; padding: 6px 14px; border-radius: 15px; font-size: 15px; font-style: italic;'>User A said: {last['original']}</span></div>"
            html_b += f"<div style='font-size: 30px; font-weight: 800; text-align: center; color: #ffffff; margin-top: 10px;'>{last['translated']}</div>"
    html_b += "</div>"
    st.markdown(html_b, unsafe_allow_html=True)
    
    # Split the button area into Mic (80%) and Undo (20%)
    btn_col1, btn_col2 = st.columns([4, 1])
    with btn_col1:
        speak_eng = st.button("🎤 TAP TO SPEAK (ENGLISH)", key="btn_eng")
    with btn_col2:
        undo_eng = st.button("↩️ Undo", key="undo_eng")

    if undo_eng:
        undo_last_action()
        st.rerun()

    if speak_eng:
        with st.spinner("Listening..."):
            f = engine.record()
            txt = engine.transcribe(f, force_hindi=False)
            
            if txt:
                # CHECK FOR MISTAKES
                if check_voice_abort(txt, "English"):
                    st.toast("🚫 Recording cancelled by user.", icon="🛑")
                else:
                    trans = engine.translate(txt, st.session_state.chat_log.copy(), "English")
                    st.session_state.chat_log.append({"role": "user", "content": f"English: {txt}"})
                    st.session_state.chat_log.append({"role": "assistant", "content": trans})
                    st.session_state.display_log.append({"sender": "English", "original": txt, "translated": trans})
                    
                    engine.speak(trans, "Hindi")
                    st.rerun()

st.markdown("""<hr style="height:2px;border:none;color:#333333;background-color:#333333;margin: 0px 0px;" />""", unsafe_allow_html=True)

# --- BOTTOM HALF (USER A: HINDI) ---
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    html_a = f"""
    <div class="chat-box" style="margin-top: 20px;">
        <h3 style='text-align: center; color: #d1d5db; margin-bottom: 5px; margin-top: 0px;'>👤 User A (Hindi)</h3>
    """
    if st.session_state.display_log:
        last = st.session_state.display_log[-1]
        if last['sender'] == 'English':
            html_a += f"<div style='text-align: center; margin-bottom: 5px;'><span style='background-color: rgba(255, 255, 255, 0.1); color: #d1d5db; padding: 6px 14px; border-radius: 15px; font-size: 15px; font-style: italic;'>User B said: {last['original']}</span></div>"
            html_a += f"<div style='font-size: 30px; font-weight: 800; text-align: center; color: #ffffff; margin-top: 10px;'>{last['translated']}</div>"
    html_a += "</div>"
    st.markdown(html_a, unsafe_allow_html=True)
    
    # Split the button area into Mic (80%) and Undo (20%)
    btn_col3, btn_col4 = st.columns([4, 1])
    with btn_col3:
        speak_hin = st.button("🎤 TAP TO SPEAK (HINDI)", key="btn_hin")
    with btn_col4:
        undo_hin = st.button("↩️ Undo", key="undo_hin")

    if undo_hin:
        undo_last_action()
        st.rerun()

    if speak_hin:
        with st.spinner("Listening..."):
            f = engine.record()
            txt = engine.transcribe(f, force_hindi=True)
            
            if txt:
                # CHECK FOR MISTAKES
                if check_voice_abort(txt, "Hindi"):
                    st.toast("🚫 Recording cancelled by user.", icon="🛑")
                else:
                    trans = engine.translate(txt, st.session_state.chat_log.copy(), "Hindi")
                    st.session_state.chat_log.append({"role": "user", "content": f"Hindi: {txt}"})
                    st.session_state.chat_log.append({"role": "assistant", "content": trans})
                    st.session_state.display_log.append({"sender": "Hindi", "original": txt, "translated": trans})
                    
                    engine.speak(trans, "English")
                    st.rerun()