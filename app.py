import html
import io
import json
import re
import uuid
from datetime import datetime
from urllib.parse import parse_qs, urlparse

import docx
import requests
import streamlit as st
import streamlit.components.v1 as components
from bs4 import BeautifulSoup
from groq import Groq
from pypdf import PdfReader
from youtube_transcript_api import YouTubeTranscriptApi

# ---------------------------------------------------------------------------
# Page Configuration & Custom UI Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Note AI | Grounded Research Workspace",
    page_icon="📓",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2.5rem;
    max-width: 1260px;
}

.note-header {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #1d4ed8 100%);
    padding: 1.35rem 1.75rem;
    border-radius: 14px;
    color: #f8fafc;
    margin-bottom: 1.25rem;
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 4px 20px rgba(15, 23, 42, 0.12);
}
.note-header h1 {
    margin: 0;
    font-size: 1.65rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #ffffff;
}
.note-header p {
    margin: 0.3rem 0 0 0;
    font-size: 0.92rem;
    color: #cbd5e1;
}
.model-pill {
    display: inline-block;
    background: rgba(59, 130, 246, 0.25);
    border: 1px solid rgba(147, 197, 253, 0.4);
    color: #dbeafe;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    margin-top: 0.55rem;
}

.ui-card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.15rem 1.25rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
.ui-card h4 {
    margin: 0 0 0.4rem 0;
    color: #0f172a;
    font-size: 1.02rem;
    font-weight: 600;
}
.ui-card p {
    margin: 0;
    color: #475569;
    font-size: 0.88rem;
    line-height: 1.5;
}

.badge {
    display: inline-block;
    padding: 0.15rem 0.55rem;
    border-radius: 6px;
    font-size: 0.74rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}
.badge-pdf { background: #fee2e2; color: #991b1b; }
.badge-docx { background: #dbeafe; color: #1e40af; }
.badge-txt { background: #f1f5f9; color: #334155; }
.badge-url { background: #dcfce7; color: #166534; }
.badge-yt { background: #ffedd5; color: #9a3412; }
.badge-text { background: #f3e8ff; color: #6b21a8; }

.scene-card {
    background: #f8fafc;
    border-left: 4px solid #2563eb;
    border-top: 1px solid #e2e8f0;
    border-right: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 0.45rem;
}
.scene-meta {
    font-size: 0.8rem;
    font-weight: 700;
    color: #2563eb;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.35rem;
}
.scene-title {
    font-size: 1.08rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 0.65rem;
}
.scene-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.9rem;
}
.scene-box {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 0.75rem 0.9rem;
    font-size: 0.88rem;
    color: #1e293b;
}
.scene-box strong {
    display: block;
    font-size: 0.76rem;
    text-transform: uppercase;
    color: #64748b;
    margin-bottom: 0.3rem;
}
.overlay-pill {
    margin-top: 0.65rem;
    background: #eff6ff;
    border: 1px dashed #93c5fd;
    color: #1e3a8a;
    padding: 0.45rem 0.75rem;
    border-radius: 6px;
    font-size: 0.84rem;
    font-weight: 500;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0.5rem;
    border-bottom: 1px solid #e2e8f0;
}
.stTabs [data-baseweb="tab"] {
    height: 44px;
    border-radius: 8px 8px 0 0;
    padding: 0 1rem;
    font-weight: 600;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Constants & Session State Initialization
# ---------------------------------------------------------------------------
MODEL_ID = "openai/gpt-oss-20b"
MAX_CONTEXT_CHARS = 95_000


def init_state():
    defaults = {
        "sources": [],
        "chat_history": [],
        "notebook_guide": None,
        "suggested_questions": [],
        "studio_outputs": {},
        "storyboard_data": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


init_state()

# ---------------------------------------------------------------------------
# Reusable One-Click Copy Button Component
# ---------------------------------------------------------------------------
def render_copy_button(
    text_to_copy: str,
    label: str = "📋 Copy",
    file_name: str | None = None,
    key: str | None = None,
):
    """Renders a client-side clipboard button with optional file name caption and feedback."""
    btn_id = f"copy_{key or uuid.uuid4().hex[:10]}"
    safe_json_text = json.dumps(text_to_copy)
    safe_label = html.escape(label)

    component_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            margin: 0;
            padding: 0;
            background: transparent;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}
        .copy-btn {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
            width: 100%;
            box-sizing: border-box;
            background: #f8fafc;
            color: #1e293b;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            padding: 7px 14px;
            font-size: 13.5px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.16s ease;
        }}
        .copy-btn:hover {{
            background: #eff6ff;
            border-color: #2563eb;
            color: #1d4ed8;
        }}
        .copy-btn.copied {{
            background: #dcfce7;
            border-color: #16a34a;
            color: #15803d;
        }}
    </style>
    </head>
    <body>
        <button id="{btn_id}" class="copy-btn" onclick="copyText_{btn_id}()">{safe_label}</button>
        <script>
            function copyText_{btn_id}() {{
                const text = {safe_json_text};
                const btn = document.getElementById("{btn_id}");
                const orig = btn.innerHTML;

                const markCopied = () => {{
                    btn.innerHTML = "✅ Copied!";
                    btn.classList.add("copied");
                    setTimeout(() => {{
                        btn.innerHTML = orig;
                        btn.classList.remove("copied");
                    }}, 1800);
                }};

                if (navigator.clipboard && window.isSecureContext) {{
                    navigator.clipboard.writeText(text).then(markCopied).catch(() => fallbackCopy(text, markCopied));
                }} else {{
                    fallbackCopy(text, markCopied);
                }}
            }}

            function fallbackCopy(text, callback) {{
                const ta = document.createElement("textarea");
                ta.value = text;
                ta.style.position = "fixed";
                ta.style.left = "-9999px";
                document.body.appendChild(ta);
                ta.focus();
                ta.select();
                try {{
                    document.execCommand("copy");
                    callback();
                }} catch (err) {{}}
                document.body.removeChild(ta);
            }}
        </script>
    </body>
    </html>
    """
    components.html(component_html, height=40)
    if file_name:
        st.caption(f"Target file name: `{file_name}`")


# ---------------------------------------------------------------------------
# Groq Client & Inference Helpers
# ---------------------------------------------------------------------------
def get_groq_client() -> Groq | None:
    api_key = st.secrets.get("GROQ_API_KEY", "").strip()
    if not api_key:
        return None
    return Groq(api_key=api_key)


def call_groq(
    messages: list[dict],
    temperature: float = 0.3,
    max_tokens: int = 4096,
    json_mode: bool = False,
) -> str:
    client = get_groq_client()
    if client is None:
        raise RuntimeError(
            "Missing `GROQ_API_KEY` in `.streamlit/secrets.toml` (or Streamlit Cloud Secrets)."
        )

    kwargs = {
        "model": MODEL_ID,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    completion = client.chat.completions.create(**kwargs)
    return completion.choices[0].message.content or ""


# ---------------------------------------------------------------------------
# Multi-Source Ingestion Parsers
# ---------------------------------------------------------------------------
def add_source(title: str, source_type: str, content: str) -> bool:
    cleaned = re.sub(r"\n{3,}", "\n\n", content).strip()
    if not cleaned:
        return False

    existing_titles = {s["title"] for s in st.session_state.sources}
    final_title = title.strip() or f"Untitled {source_type}"
    counter = 2
    while final_title in existing_titles:
        final_title = f"{title.strip()} ({counter})"
        counter += 1

    st.session_state.sources.append(
        {
            "id": f"src_{len(st.session_state.sources) + 1}_{int(datetime.now().timestamp())}",
            "title": final_title,
            "type": source_type,
            "content": cleaned,
            "active": True,
            "added_at": datetime.now().strftime("%H:%M"),
            "words": len(cleaned.split()),
        }
    )
    return True


def parse_uploaded_file(uploaded_file) -> tuple[str, str]:
    name = uploaded_file.name
    lower = name.lower()
    raw_bytes = uploaded_file.read()

    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                pages.append(f"[Page {idx}]\n{txt.strip()}")
        return "PDF", "\n\n".join(pages)

    if lower.endswith(".docx"):
        doc = docx.Document(io.BytesIO(raw_bytes))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)
        return "DOCX", "\n\n".join(paragraphs)

    return "TXT", raw_bytes.decode("utf-8", errors="replace")


def fetch_web_url(url: str) -> tuple[str, str]:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
        )
    }
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    page_title = soup.title.string.strip() if soup.title and soup.title.string else url

    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()

    main_node = soup.find("article") or soup.find("main") or soup.body
    text = main_node.get_text(separator="\n") if main_node else soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines() if len(line.strip()) > 2]
    return page_title[:80], "\n".join(lines)


def extract_youtube_id(url: str) -> str | None:
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if "youtu.be" in host:
        return parsed.path.lstrip("/").split("/")[0] or None
    if "youtube.com" in host:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        if parsed.path.startswith(("/shorts/", "/embed/", "/v/")):
            parts = parsed.path.strip("/").split("/")
            return parts[1] if len(parts) > 1 else None
    match = re.search(r"([a-zA-Z0-9_-]{11})", url)
    return match.group(1) if match else None


def fetch_youtube_transcript(url: str) -> tuple[str, str]:
    video_id = extract_youtube_id(url)
    if not video_id:
        raise ValueError("Could not extract a valid YouTube video ID from the URL.")

    if hasattr(YouTubeTranscriptApi, "fetch"):
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
        segments = [
            {"start": getattr(s, "start", 0), "text": getattr(s, "text", "")}
            for s in fetched
        ]
    else:
        segments = YouTubeTranscriptApi.get_transcript(
            video_id, languages=["en", "en-US", "en-GB"]
        )

    formatted_lines = []
    for seg in segments:
        mins, secs = divmod(int(seg["start"]), 60)
        formatted_lines.append(f"[{mins:02d}:{secs:02d}] {seg['text'].strip()}")

    return f"YouTube ({video_id})", "\n".join(formatted_lines)


def build_grounded_context() -> tuple[str, list
