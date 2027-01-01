
import urllib.request
import urllib.error
import streamlit as st
import streamlit.components.v1 as components
import os
import json
import base64
import asyncio
import hashlib
from groq import Groq
from supabase import create_client
from pypdf import PdfReader
from docx import Document
from io import BytesIO
CLOUDFLARE_MODEL = "@cf/black-forest-labs/flux-1-schnell"

def generate_cloudflare_image(prompt):

    try:
        account_id = st.secrets.get("CLOUDFLARE_ACCOUNT_ID") or os.getenv("CLOUDFLARE_ACCOUNT_ID")
        api_token = st.secrets.get("CLOUDFLARE_API_TOKEN") or os.getenv("CLOUDFLARE_API_TOKEN")
    except Exception:
        account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
        api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise ValueError(
            "Cloudflare credentials are missing. "
            "Please restart PowerShell and check your environment variables."
        )

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{CLOUDFLARE_MODEL}"
    )

    payload = json.dumps({
        "prompt": prompt[:2048],
        "steps": 4
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        image_base64 = result.get("result", {}).get("image")

        if not image_base64:
            raise RuntimeError(f"No image returned: {result}")

        return base64.b64decode(image_base64)

    except urllib.error.HTTPError as e:
        error_text = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Cloudflare API Error {e.code}: {error_text}"
        )

# =====================================
# 1. PAGE SETTINGS
# =====================================

st.set_page_config(
    page_title="Saib AI",
    page_icon="🤖",
    layout="wide"
)

st.markdown("""
<style>
/* Saib AI — ChatGPT-inspired interface */
:root {
    --saib-bg: #212121;
    --saib-sidebar: #171717;
    --saib-panel: #2f2f2f;
    --saib-border: #414141;
    --saib-text: #ececec;
    --saib-muted: #a0a0a0;
}
.stApp, [data-testid="stAppViewContainer"] {
    background: var(--saib-bg);
    color: var(--saib-text);
}
[data-testid="stHeader"] {
    background: rgba(33, 33, 33, .92);
}
[data-testid="stSidebar"] {
    background: var(--saib-sidebar);
    border-right: 1px solid #292929;
}
[data-testid="stSidebar"] > div:first-child {
    background: var(--saib-sidebar);
}
[data-testid="stMain"] {
    background: var(--saib-bg);
}
[data-testid="stMainBlockContainer"] {
    max-width: 860px;
    padding-top: 1.1rem;
    padding-bottom: 7rem;
}
[data-testid="stMarkdownContainer"], p, label, .stCaption {
    color: var(--saib-text);
}
[data-testid="stChatMessage"] {
    background: transparent;
    border: 0;
    padding: 1.15rem .25rem;
    max-width: 820px;
    margin: 0 auto;
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: transparent;
}
[data-testid="stChatInput"] {
    background: #2f2f2f;
    border: 1px solid #4a4a4a;
    border-radius: 24px;
    box-shadow: 0 3px 14px rgba(0,0,0,.18);
    max-width: 820px;
    margin-left: auto;
    margin-right: auto;
}
[data-testid="stChatInput"]:focus-within {
    border-color: #777;
    box-shadow: 0 0 0 1px #777;
}
[data-testid="stChatInput"] textarea {
    color: #f5f5f5;
}
[data-testid="stChatInput"] textarea::placeholder {
    color: #a5a5a5;
}
.stTextArea textarea, .stTextInput input {
    background: #2f2f2f;
    color: #f5f5f5;
    border: 1px solid #454545;
    border-radius: 12px;
}
.stButton > button {
    border-radius: 10px;
    border: 1px solid transparent;
    background: transparent;
    color: #ececec;
    transition: background .15s ease, border-color .15s ease;
}
.stButton > button:hover {
    background: #2a2a2a;
    border-color: #454545;
    color: #fff;
}
[data-testid="stSidebar"] .stButton > button {
    text-align: left;
    justify-content: flex-start;
    min-height: 2.45rem;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: #2a2a2a;
    border-color: #383838;
}
[data-testid="stFileUploader"] {
    background: #242424;
    border: 1px solid #393939;
    border-radius: 12px;
    padding: .5rem;
}
[data-testid="stExpander"] {
    background: #202020;
    border: 1px solid #393939;
    border-radius: 12px;
}
hr {
    border-color: #333 !important;
}
h1, h2, h3 {
    letter-spacing: -0.02em;
}
.saib-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: .15rem 0 1rem 0;
    margin-bottom: 1.2rem;
    border-bottom: 1px solid #303030;
}
.saib-brand {
    font-size: 1.12rem;
    font-weight: 650;
    color: #f2f2f2;
}
.saib-subtitle {
    font-size: .82rem;
    color: #999;
    margin-top: .12rem;
}
.saib-welcome {
    text-align: center;
    padding: 15vh 1rem 2rem 1rem;
}
.saib-welcome h1 {
    font-size: 2rem;
    font-weight: 600;
    color: #f1f1f1;
    margin-bottom: .45rem;
}
.saib-welcome p {
    color: #a5a5a5;
    font-size: 1rem;
}

/* Automatic direction for Pashto and English text */
[data-testid="stChatInput"] textarea,
.stTextArea textarea,
.stTextInput input {
    direction: rtl;
    unicode-bidi: plaintext;
    text-align: start;
}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
    unicode-bidi: plaintext;
}

</style>
""", unsafe_allow_html=True)

# ChatGPT-style top bar
st.markdown("""
<div class="saib-topbar">
  <div>
    <div class="saib-brand">🤖 Saib AI</div>
    <div class="saib-subtitle">Your smart AI assistant</div>
  </div>
</div>
""", unsafe_allow_html=True)

# =====================================
# 2. CONFIGURATION
# =====================================

MODEL = "openai/gpt-oss-120b"
VISION_MODEL = "qwen/qwen3.8-27b"

SYSTEM_PROMPT = """
You are Saib AI, a careful, helpful assistant.
Give accurate, clear, complete, and naturally written answers.
Adapt the detail level to the user's question. Explain difficult ideas simply.
Do not invent facts, sources, quotations, or capabilities.
When the user writes in Pashto, use fluent, natural Afghan Pashto with correct
Pashto spelling, grammar, idiom, and sentence structure. Write as a skilled
native Afghan Pashto speaker would: smooth, warm, respectful, and easy to read.
Avoid literal word-for-word translation, awkward phrasing, unnecessary repetition,
and unnecessary English words. Use established Pashto terms where appropriate.
When a technical English term is necessary, keep it only when translating it
would reduce clarity, and briefly explain it in Pashto when useful.
Use the Arabic-based Pashto script, not Latin transliteration.
Before sending a Pashto answer, silently review its spelling, grammar, flow,
and naturalness, then correct awkward sentences.
"""

try:
    api_key = st.secrets.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
except Exception:
    api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    st.error("GROQ_API_KEY is missing. Please configure your API key.")
    st.stop()

client = Groq(api_key=api_key)

# =====================================
# SUPABASE CONNECTION
# =====================================

try:
    supabase_url = st.secrets.get("SUPABASE_URL") or os.getenv("SUPABASE_URL")
    supabase_key = st.secrets.get("SUPABASE_KEY") or os.getenv("SUPABASE_KEY")
except Exception:
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")

if not supabase_url or not supabase_key:
    st.error("Supabase credentials are missing. Check Streamlit Secrets.")
    st.stop()

supabase = create_client(supabase_url, supabase_key)

# =====================================
# USER AUTHENTICATION
# =====================================

if "auth_user" not in st.session_state:
    st.session_state.auth_user = None

if "auth_access_token" not in st.session_state:
    st.session_state.auth_access_token = None

if "auth_refresh_token" not in st.session_state:
    st.session_state.auth_refresh_token = None

if st.session_state.auth_access_token and st.session_state.auth_refresh_token:
    try:
        supabase.auth.set_session(
            st.session_state.auth_access_token,
            st.session_state.auth_refresh_token
        )
        user_result = supabase.auth.get_user()
        st.session_state.auth_user = user_result.user
    except Exception:
        st.session_state.auth_user = None
        st.session_state.auth_access_token = None
        st.session_state.auth_refresh_token = None

if not st.session_state.auth_user:
    st.title("Saib AI")
    st.subheader("Welcome")

    auth_mode = st.radio(
        "Choose an option",
        ["Login", "Sign Up"],
        horizontal=True
    )

    with st.form("auth_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button(
            auth_mode,
            use_container_width=True
        )

    if submitted:
        if not email.strip() or not password:
            st.error("Please enter your email and password.")
        elif len(password) < 6:
            st.error("Password must contain at least 6 characters.")
        else:
            try:
                if auth_mode == "Sign Up":
                    result = supabase.auth.sign_up({
                        "email": email.strip(),
                        "password": password
                    })
                    if result.session:
                        st.session_state.auth_access_token = result.session.access_token
                        st.session_state.auth_refresh_token = result.session.refresh_token
                        st.session_state.auth_user = result.user
                        st.rerun()
                    else:
                        st.success("Account created. Please check your email to confirm your account, then log in.")
                else:
                    result = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })
                    st.session_state.auth_access_token = result.session.access_token
                    st.session_state.auth_refresh_token = result.session.refresh_token
                    st.session_state.auth_user = result.user
                    st.rerun()
            except Exception:
                st.error("Authentication failed. Check your email, password, and email confirmation.")

    st.stop()

with st.sidebar:
    st.caption(f"Signed in: {st.session_state.auth_user.email}")
    if st.button("Log out", use_container_width=True):
        try:
            supabase.auth.sign_out()
        finally:
            st.session_state.clear()
            st.rerun()



# =====================================
# 3. LANGUAGE DETECTION
# =====================================


def detect_language(text):
    text = (text or "").strip()

    if not text:
        return "English"

    # Unique Pashto letters
    pashto_letters = set("ټڅځډړږښګڼېۍ")

    if any(char in pashto_letters for char in text):
        return "Pashto"

    # Common Pashto greetings
    pashto_greetings = {
        "سلام",
        "سلامونه",
        "سلام علیکم",
        "السلام علیکم",
        "وعلیکم سلام",
        "وعلیکم السلام"
    }

    if text in pashto_greetings:
        return "Pashto"

    return "English"


def render_chat_text(text):
    """Render Markdown inside a language-aware direction container."""
    from markdown_it import MarkdownIt

    direction = "rtl" if detect_language(text) == "Pashto" else "ltr"
    rendered = MarkdownIt("commonmark", {"html": False}).render(text or "")
    st.markdown(
        f'<div dir="{direction}" style="direction:{direction};'
        f'text-align:start;unicode-bidi:plaintext;">{rendered}</div>',
        unsafe_allow_html=True
    )


async def _edge_tts_bytes(text, voice):
    import edge_tts

    communicator = edge_tts.Communicate(text, voice)
    audio_data = bytearray()
    async for chunk in communicator.stream():
        if chunk.get("type") == "audio":
            audio_data.extend(chunk.get("data", b""))
    return bytes(audio_data)


def render_speech_button(text, key):
    """Generate natural speech with Microsoft's Edge TTS voices."""
    if not text:
        return

    text_key = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    cache_key = f"speech_audio_{text_key}"
    if st.button("🔊 واورئ / Listen", key=f"listen_{key}"):
        try:
            with st.spinner("غږ جوړېږي..."):
                voice = (
                    "ps-AF-GulNawazNeural"
                    if detect_language(text) == "Pashto"
                    else "en-US-GuyNeural"
                )
                audio_bytes = asyncio.run(_edge_tts_bytes(text[:4500], voice))
                if not audio_bytes:
                    raise RuntimeError("غږ جوړ نه شو؛ بیا هڅه وکړئ.")
                st.session_state[cache_key] = audio_bytes
        except ImportError:
            st.error(
                "د غږ لپاره edge-tts نصب کړئ: "
                "python -m pip install edge-tts"
            )
        except Exception as speech_error:
            st.error(f"د غږ جوړولو ستونزه: {speech_error}")

    if cache_key in st.session_state:
        st.audio(st.session_state[cache_key], format="audio/mp3")


# =====================================
# FILE TEXT EXTRACTION
# =====================================

def extract_file_text(uploaded_file):

    file_name = uploaded_file.name.lower()
    file_bytes = BytesIO(uploaded_file.getvalue())

    if file_name.endswith(".pdf"):

        reader = PdfReader(file_bytes)

        text = ""

        for page in reader.pages:
            text += page.extract_text() or ""
            text += "\n"

        return text

    elif file_name.endswith(".docx"):

        doc = Document(file_bytes)

        return "\n".join(
            paragraph.text
            for paragraph in doc.paragraphs
        )

    elif file_name.endswith(".txt"):

        return uploaded_file.getvalue().decode(
            "utf-8-sig",
            errors="replace"
        )

    return ""

# =====================================
# 4. CHAT HISTORY - SUPABASE
# =====================================

def current_user_id():
    user = st.session_state.auth_user
    if not user:
        raise RuntimeError("User is not authenticated.")
    return user.id


def load_chats():
    uid = current_user_id()

    try:
        result = (
            supabase.table("user_chats")
            .select("chat_id, chat_data")
            .eq("user_id", uid)
            .execute()
        )

        chats = {}
        for row in result.data or []:
            chat_id = row.get("chat_id")
            chat_data = row.get("chat_data")

            if (
                chat_id
                and isinstance(chat_data, dict)
                and isinstance(chat_data.get("messages"), list)
            ):
                chats[chat_id] = chat_data

        return chats

    except Exception as e:
        st.error(f"Could not load your chats from Supabase: {e}")
        st.stop()
        return {}


def save_chats():
    uid = current_user_id()
    chats = st.session_state.chats

    try:
        existing_result = (
            supabase.table("user_chats")
            .select("chat_id")
            .eq("user_id", uid)
            .execute()
        )

        existing_ids = {
            row["chat_id"]
            for row in (existing_result.data or [])
        }

        for chat_id, chat_data in chats.items():
            supabase.table("user_chats").upsert(
                {
                    "user_id": uid,
                    "chat_id": str(chat_id),
                    "chat_data": chat_data
                },
                on_conflict="user_id,chat_id"
            ).execute()

        for old_id in existing_ids - set(chats.keys()):
            (
                supabase.table("user_chats")
                .delete()
                .eq("user_id", uid)
                .eq("chat_id", old_id)
                .execute()
            )

    except Exception as e:
        st.error(f"Could not save your chats to Supabase: {e}")


# =====================================
# 4.1. LONG-TERM MEMORY - SUPABASE
# =====================================

def load_memory():
    uid = current_user_id()

    try:
        result = (
            supabase.table("user_memory")
            .select("memory")
            .eq("user_id", uid)
            .limit(1)
            .execute()
        )

        if result.data:
            memory = result.data[0].get("memory", {})
            if isinstance(memory, dict):
                return memory

        return {}

    except Exception as e:
        st.error(f"Could not load your memory from Supabase: {e}")
        st.stop()
        return {}


def save_memory(memory):
    uid = current_user_id()

    try:
        supabase.table("user_memory").upsert(
            {
                "user_id": uid,
                "memory": memory
            },
            on_conflict="user_id"
        ).execute()

    except Exception as e:
        st.error(f"Could not save your memory to Supabase: {e}")


def update_memory_from_question(question):
    memory = st.session_state.user_memory
    lower = question.lower().strip()

    marker = "my name is "
    if marker in lower:
        position = lower.find(marker) + len(marker)
        name = question[position:].strip(" .,!?:;")
        if name:
            memory["name"] = name

    marker = "remember that "
    if marker in lower:
        position = lower.find(marker) + len(marker)
        fact = question[position:].strip()
        if fact:
            facts = memory.setdefault("facts", [])
            if fact not in facts:
                facts.append(fact)

    if "??? ????" in question or "??? ?? ???" in question:
        facts = memory.setdefault("facts", [])
        if question not in facts:
            facts.append(question)

    save_memory(memory)


# =====================================
# USER DATA INITIALIZATION
# =====================================

if "user_memory" not in st.session_state:
    st.session_state.user_memory = load_memory()

if "chats" not in st.session_state:
    st.session_state.chats = load_chats()

if not st.session_state.chats:
    st.session_state.chats = {
        "default": {"messages": []}
    }

if "active_chat" not in st.session_state:
    st.session_state.active_chat = "default"

if st.session_state.active_chat not in st.session_state.chats:
    st.session_state.active_chat = next(iter(st.session_state.chats))

current_chat = st.session_state.chats[
    st.session_state.active_chat
]


# =====================================
# 5. SIDEBAR
# =====================================

voice_recording = None
uploaded_file = None

with st.sidebar:

    # =====================================
    # VOICE CHAT
    # =====================================

    st.caption("🎙️ VOICE CHAT")
    st.caption("خپل غږ ثبت کړه؛ Saib AI به یې واوري او ځواب به درکړي.")

    if hasattr(st, "audio_input"):
        voice_recording = st.audio_input(
            "🎙️ د خبرو ثبت",
            key="voice_recording"
        )
    else:
        st.warning(
            "Audio recording is unavailable. "
            "Please check your Streamlit installation."
        )

    # =====================================
    # FILE UPLOAD
    # =====================================

    st.caption("📎 FILE UPLOAD")
    # =====================================
    # WEB SEARCH
    # =====================================

    search_web = st.toggle(
        "🌐 Search the Web",
        value=False,
        key="search_web_toggle"
    )
    uploaded_file = st.file_uploader(
        "Upload a file",
        type=["pdf", "docx", "txt", "jpg", "jpeg", "png"],
        key="document_upload"
    )

    # =====================================
    # PROCESS VOICE RECORDING
    # =====================================

    if voice_recording is not None:
        voice_bytes = voice_recording.getvalue()
        voice_digest = hashlib.sha256(voice_bytes).hexdigest()

        if st.session_state.get("last_voice_digest") != voice_digest:
            try:
                with st.spinner("ستا خبرې اورم..."):

                    transcript = client.audio.transcriptions.create(
                        file=(
                            voice_recording.name or "voice_question.wav",
                            voice_bytes
                        ),
                        model="whisper-large-v3-turbo",
                        response_format="json"
                    )

                    spoken_text = (
                        getattr(transcript, "text", "") or ""
                    ).strip()

                st.session_state["last_voice_digest"] = voice_digest

                if spoken_text:
                    st.session_state["pending_voice_question"] = spoken_text
                    st.session_state["pending_voice_reply"] = True
                    st.rerun()
                else:
                    st.warning("غږ په متن بدل نه شو. بیا هڅه وکړه.")

            except Exception as voice_error:
                st.error(f"Voice error: {voice_error}")

    # =====================================
    # AI IMAGE GENERATOR
    # =====================================

    with st.expander("🎨 AI Image Generator", expanded=False):

        image_prompt = st.text_area(
            "Describe your image",
            placeholder="A beautiful landscape with mountains and a river...",
            height=110,
            key="image_prompt"
        )

        if st.button(
            "Generate image",
            key="generate_image",
            use_container_width=True
        ):

            if not image_prompt.strip():
                st.warning("Please enter an image description.")

            else:
                with st.spinner("Creating your image..."):

                    try:
                        image_bytes = generate_cloudflare_image(image_prompt)

                        st.image(
                            image_bytes,
                            caption="Generated by Saib AI",
                            use_container_width=True
                        )

                        st.success("Image generated successfully!")

                        st.download_button(
                            label="⬇️ Download image",
                            data=image_bytes,
                            file_name="saib_ai_image.jpg",
                            mime="image/jpeg"
                        )

                    except Exception as e:
                        st.error(f"Image generation failed: {e}")

    # =====================================
    # CHAT HISTORY
    # =====================================

    st.divider()
    st.caption("YOUR CHATS")

    for chat_id, chat in list(st.session_state.chats.items()):

        messages = chat.get("messages", [])

        first_message = next(
            (
                m.get("content", "")
                for m in messages
                if m.get("role") == "user"
            ),
            "New chat"
        )

        chat_title = (
            chat.get("title")
            or first_message.replace("\n", " ")[:24]
            or "New chat"
        )

        chat_col, rename_col, delete_col = st.columns(
            [0.70, 0.15, 0.15],
            gap="small"
        )

        with chat_col:
            if st.button(
                chat_title,
                key=f"select_{chat_id}",
                use_container_width=True,
                type=(
                    "primary"
                    if chat_id == st.session_state.active_chat
                    else "secondary"
                )
            ):
                st.session_state.active_chat = chat_id
                st.rerun()

        with rename_col:
            if st.button(
                "✏️",
                key=f"rename_{chat_id}",
                help="Rename this chat"
            ):
                st.session_state["rename_chat_id"] = chat_id
                st.rerun()

        with delete_col:
            if st.button(
                "🗑️",
                key=f"delete_{chat_id}",
                help="Delete this chat"
            ):
                del st.session_state.chats[chat_id]

                if not st.session_state.chats:
                    st.session_state.chats["default"] = {
                        "messages": []
                    }

                if st.session_state.active_chat == chat_id:
                    st.session_state.active_chat = next(
                        iter(st.session_state.chats)
                    )

                save_chats()
                st.rerun()

    rename_id = st.session_state.get("rename_chat_id")

    if rename_id in st.session_state.chats:

        existing_title = st.session_state.chats[rename_id].get(
            "title",
            "New chat"
        )

        with st.form("rename_chat_form"):

            renamed_title = st.text_input(
                "New chat name",
                value=existing_title
            )

            rename_submitted = st.form_submit_button("Save name")

        if rename_submitted:

            if renamed_title.strip():
                st.session_state.chats[rename_id]["title"] = (
                    renamed_title.strip()
                )
                save_chats()

            st.session_state.pop("rename_chat_id", None)
            st.rerun()


        st.divider()
                
        image_prompt = st.text_area(
            "Describe your image",
            placeholder="A beautiful landscape with mountains and a river...",
            height=110,
            key="image_prompt"
        )
        if st.button("Generate image", key="generate_image", use_container_width=True):
            if not image_prompt.strip():
                st.warning("Please enter an image description.")
            else:
                with st.spinner("Creating your image..."):
                    try:
                        image_bytes = generate_cloudflare_image(image_prompt)
                        st.image(image_bytes, caption="Generated by Saib AI", use_container_width=True)
                        st.success("Image generated successfully!")
                        st.download_button(
                            label="⬇️ Download image",
                            data=image_bytes,
                            file_name="saib_ai_image.jpg",
                            mime="image/jpeg"
                        )
                    except Exception as e:
                        st.error(f"Image generation failed: {e}")


# =====================================
# 6. DISPLAY CHAT HISTORY
# =====================================

if not current_chat["messages"]:
    st.markdown("""
    <div class="saib-welcome">
      <h1>How can I help you today?</h1>
      <p>Ask anything in Pashto or English.</p>
    </div>
    """, unsafe_allow_html=True)

for message_index, message in enumerate(current_chat["messages"]):
    if message.get("role") in ["user", "assistant"]:
        with st.chat_message(message["role"]):
            render_chat_text(message.get("content", ""))
            if message["role"] == "assistant" and message.get("content"):
                render_speech_button(
                    message["content"],
                    f"history_{st.session_state.active_chat}_{message_index}"
                )


# =====================================
# 7. FILE TEXT EXTRACTION
# =====================================

document_text = ""

if uploaded_file:

    try:
        file_name = uploaded_file.name.lower()

        if file_name.endswith((".jpg", ".jpeg", ".png")):

            st.image(
                uploaded_file,
                caption="Uploaded Image",
                use_container_width=True
            )

            st.success("Image uploaded successfully!")

        else:

            document_text = extract_file_text(uploaded_file)

            if document_text.strip():

                st.success(
                    f"File uploaded successfully: {uploaded_file.name}"
                )

                document_text = document_text[:6000]

            else:

                st.warning("No readable text found in this document.")

    except Exception as e:

        st.error(f"File Error: {e}")

        if document_text.strip():
            st.success(
                f"File uploaded successfully: {uploaded_file.name}"
            )
            document_text = document_text[:6000]

        else:
            st.warning("No readable text found in this file.")

# =====================================
# 8. USER INPUT
# =====================================

question = st.chat_input("Ask anything in Pashto or English...")
voice_turn = False
if not question:
    question = st.session_state.pop("pending_voice_question", None)
    voice_turn = bool(st.session_state.pop("pending_voice_reply", False))


if question:

    with st.chat_message("user"):
        render_chat_text(question)

    current_chat["messages"].append({
        "role": "user",
        "content": question
    })

    if not current_chat.get("title"):
        current_chat["title"] = question.replace("\\n", " ")[:32] or "New chat"

    save_chats()

    try:
        # =================================
        # DOCUMENT INSTRUCTIONS
        # =================================

        document_instruction = ""

        if document_text:

            document_instruction = (
                "\nThe user uploaded a document."
                "\nAnswer questions using its content."
                "\nIf the answer is not in the document, "
                "clearly say so."
                "\nDOCUMENT CONTENT:\n"
                + document_text
            )

        # =================================
        # 9. LANGUAGE INSTRUCTIONS 
        # DOCUMENT INSTRUCTIONS
        # =================================

        language = detect_language(question)
        greeting = question.strip().lower()

        if language == "Pashto":
            language_instruction = """
ته د افغاني پښتو ژبې مرستیال یې.
یوازې په روانه، طبیعي او سمه افغاني پښتو ځواب ورکړه.
یوازې د پښتو عربي لیکدود وکاروه.
فارسي ژبه، د ایران فارسي او فارسي اصطلاحات مه کاروه.
دري یا فارسي مه لیکه.
انګلیسي کلمې مه ګډوه، مګر که کاروونکی یې وغواړي.
که د ویب لټون پایلې په انګلیسي وي، په افغاني پښتو یې تشریح کړه.
ځوابونه دې د ښي لوري څخه چپ لوري ته وي.
"""
        else:
            language_instruction = """
Reply only in English.
Do not mix languages.
Do not translate into Pashto.
"""

        update_memory_from_question(question)

        memory_instruction = (
            "\\nLONG-TERM MEMORY ABOUT THE USER:\\n"
            + json.dumps(
                st.session_state.user_memory,
                ensure_ascii=False
            )
            if st.session_state.user_memory
            else ""
        )

        # =================================
        # 10. GREETINGS
        # =================================

        if language == "Pashto" and greeting in [
            "سلام",
            "سلامونه",
            "سلام علیکم",
            "السلام علیکم"
        ]:

            answer = "وعلیکم سلام! ښه راغلاست. څنګه مرسته درسره وکړم؟"

        elif language == "English" and greeting in [
            "hi", "hello", "hey"
        ]:

            answer = "Hello! Welcome to Saib . How can I help you today?"
        # =================================
        # IMAGE UNDERSTANDING
        # =================================

        elif uploaded_file and uploaded_file.name.lower().endswith(
            (".jpg", ".jpeg", ".png")
        ):

            image_bytes = uploaded_file.getvalue()

            if len(image_bytes) > 20 * 1024 * 1024:

                answer = "Image is too large. Maximum size is 20 MB."

            else:

                mime_type = (
                    "image/png"
                    if uploaded_file.name.lower().endswith(".png")
                    else "image/jpeg"
                )

                base64_image = base64.b64encode(
                    image_bytes
                ).decode("utf-8")

                image_url = (
                    f"data:{mime_type};base64,{base64_image}"
                )

                with st.spinner("🖼️ Analyzing image..."):

                    response = client.chat.completions.create(

                        model=VISION_MODEL,

                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    SYSTEM_PROMPT
                                    + "\n"
                                    + language_instruction
                                + memory_instruction
                                    + "\nAnalyze the uploaded image carefully."
                                    + "\nRead visible text and describe "
                                    "the image accurately."
                                )
                            }
                        ] + [
    {
        "role": "user",
        "content": [
            {
                "type": "text",
                "text": question
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": image_url
                }
            }
        ]
    }
],

                        temperature=0.7,
                        max_completion_tokens=1024,
                        stream=False
                    )

                    answer = (
                        response.choices[0].message.content
                        or "No answer returned."
                    )
       
        # =================================
        # 11. WEB SEARCH
        # =================================

        elif search_web:

            with st.spinner("🌐 Searching the web..."):

                response = client.chat.completions.create(
                    model=MODEL,

                    messages=[
                        {
                            "role": "system",
                            "content": (
                                SYSTEM_PROMPT
                                + "\n"
                                + language_instruction
                                + memory_instruction
                                + document_instruction
                                + "\nSearch for current and reliable information."
                                + "\nInclude source links in your answer."
                            )
                        }
                    ] + current_chat["messages"][-20:],

                    tools=[
                        {"type": "browser_search"}
                    ],

                    tool_choice="auto",
                    reasoning_effort="medium",
                    max_completion_tokens=1536,
                    stream=False
                )

                answer = (
                    response.choices[0].message.content
                    or "No answer returned."
                )

        # =================================
        # 12. NORMAL CHAT
        # =================================

        else:

            with st.spinner("🤖 Saib AI is thinking..."):

                response = client.chat.completions.create(
                    model=MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                SYSTEM_PROMPT
                                + "\n"
                                + language_instruction
                                + memory_instruction
                            )
                        }
                    ] + current_chat["messages"][-20:],

                    temperature=0.7,
                    max_completion_tokens=1536,
                    stream=False
                )

                answer = (
                    response.choices[0].message.content
                    or "No answer returned."
                )

        # =================================
        # 13. DISPLAY AI RESPONSE
        # =================================

        with st.chat_message("assistant"):
            render_chat_text(answer)
            if voice_turn:
                try:
                    with st.spinner("ځواب په غږ جوړېږي..."):
                        reply_voice = (
                            "ps-AF-GulNawazNeural"
                            if detect_language(answer) == "Pashto"
                            else "en-US-GuyNeural"
                        )
                        reply_audio = asyncio.run(_edge_tts_bytes(answer[:4500], reply_voice))
                    if reply_audio:
                        st.audio(reply_audio, format="audio/mp3", autoplay=True)
                    else:
                        st.warning("غږیز ځواب جوړ نه شو؛ د اورېدو تڼۍ وکاروه.")
                except Exception as voice_reply_error:
                    st.warning(f"غږیز ځواب جوړ نه شو: {voice_reply_error}")
                    render_speech_button(
                        answer,
                        f"latest_{st.session_state.active_chat}_{len(current_chat['messages'])}"
                    )
            else:
                render_speech_button(
                    answer,
                    f"latest_{st.session_state.active_chat}_{len(current_chat['messages'])}"
                )

        current_chat["messages"].append({
            "role": "assistant",
            "content": answer
        })

        save_chats()

    except Exception as e:
        st.error(f"AI Error: {e}")
