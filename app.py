import io, json, re, uuid
from datetime import datetime
from urllib.parse import parse_qs, urlparse
import docx, requests, streamlit as st, streamlit.components.v1 as components
from bs4 import BeautifulSoup
from groq import Groq
from pypdf import PdfReader
from youtube_transcript_api import YouTubeTranscriptApi

st.set_page_config(page_title="Note AI", page_icon="📓", layout="wide")
MODEL_ID = "openai/gpt-oss-20b"
for k, v in {"sources": [], "chat": [], "guide": None, "studio": {}, "video": None}.items():
    st.session_state.setdefault(k, v)

def copy_btn(text: str, label: str, fname: str | None = None, key: str | None = None):
    bid = f"b_{key or uuid.uuid4().hex[:8]}"
    components.html(
        f"<button id='{bid}' onclick='navigator.clipboard.writeText({json.dumps(text)}).then(()=>{{this.innerText=\"✅ Copied!\"}})' style='width:100%;padding:6px 10px;border-radius:6px;border:1px solid #cbd5e1;background:#f8fafc;cursor:pointer;font-weight:600'>{label}</button>",
        height=38,
    )
    if fname:
        st.caption(f"File: `{fname}`")

def ask_groq(messages: list[dict], json_mode: bool = False) -> str:
    api_key = st.secrets.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Set GROQ_API_KEY in Streamlit secrets.")
    kw = {"model": MODEL_ID, "messages": messages, "temperature": 0.3, "max_tokens": 3000}
    if json_mode:
        kw["response_format"] = {"type": "json_object"}
    return Groq(api_key=api_key).chat.completions.create(**kw).choices[0].message.content or ""

def add_src(title: str, stype: str, text: str):
    if text.strip():
        st.session_state.sources.append({"id": f"{len(st.session_state.sources)}_{datetime.now().timestamp()}", "title": title, "type": stype, "text": text.strip(), "active": True, "words": len(text.split())})

def parse_file(f) -> tuple[str, str]:
    raw = f.read()
    if f.name.lower().endswith(".pdf"):
        return "PDF", "\n\n".join((p.extract_text() or "").strip() for p in PdfReader(io.BytesIO(raw)).pages if (p.extract_text() or "").strip())
    if f.name.lower().endswith(".docx"):
        return "DOCX", "\n\n".join(p.text.strip() for p in docx.Document(io.BytesIO(raw)).paragraphs if p.text.strip())
    return "TXT", raw.decode("utf-8", errors="replace")

def parse_url(url: str) -> tuple[str, str]:
    soup = BeautifulSoup(requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15).text, "html.parser")
    t = soup.title.string.strip() if soup.title and soup.title.string else url
    for tag in soup(["script", "style", "nav", "footer"]): tag.decompose()
    return t[:70], "\n".join(ln.strip() for ln in soup.get_text("\n").splitlines() if len(ln.strip()) > 2)

def parse_yt(url: str) -> tuple[str, str]:
    p = urlparse(url.strip())
    vid = parse_qs(p.query).get("v", [None])[0] or (p.path.split("/")[-1] if p.path else "")
    m = re.search(r"([a-zA-Z0-9_-]{11})", vid or url)
    if not m: raise ValueError("Invalid YouTube URL")
    vid = m.group(1)
    segs = YouTubeTranscriptApi().fetch(vid, languages=["en"]) if hasattr(YouTubeTranscriptApi, "fetch") else YouTubeTranscriptApi.get_transcript(vid, languages=["en"])
    return f"YouTube ({vid})", "\n".join(f"[{int(getattr(s,'start',s.get('start',0)))//60:02d}:{int(getattr(s,'start',s.get('start',0)))%60:02d}] {getattr(s,'text',s.get('text','')).strip()}" for s in segs)

with st.sidebar:
    st.markdown("### 📚 Add Sources")
    up = st.file_uploader("PDF / DOCX / TXT", type=["pdf", "docx", "txt", "md"], accept_multiple_files=True)
    if st.button("Import Files", use_container_width=True) and up:
        for f in up:
            st_t, tx = parse_file(f); add_src(f.name, st_t, tx)
        st.rerun()
    u = st.text_input("Web or YouTube URL")
    if st.button("Fetch URL / YouTube", use_container_width=True) and u.strip():
        try:
            t, tx = parse_yt(u) if ("youtube.com" in u or "youtu.be" in u) else parse_url(u)
            add_src(t, "YT" if "YouTube" in t else "URL", tx); st.rerun()
        except Exception as e: st.error(str(e))
    pt = st.text_input("Paste Note Title"); pb = st.text_area("Paste Text", height=90)
    if st.button("Add Note", use_container_width=True) and pb.strip():
        add_src(pt or "Note", "TEXT", pb); st.rerun()
    st.divider()
    st.markdown("### 🧠 Active Context")
    for i, s in enumerate(st.session_state.sources):
        st.session_state.sources[i]["active"] = st.checkbox(f"{s['title']} ({s['words']}w)", value=s["active"], key=f"sb_{s['id']}")
    st.divider()
    st.markdown("### 🔌 API")
    st.caption(f"Model: `{MODEL_ID}`")
    st.success("GROQ_API_KEY ready") if st.secrets.get("GROQ_API_KEY") else st.error("Missing GROQ_API_KEY in st.secrets")

ctx = "\n\n".join(f"=== {s['title']} ===\n{s['text'][:20000]}" for s in st.session_state.sources if s["active"])
st.title("📓 Note AI")
st.caption(f"Powered by Groq (`{MODEL_ID}`) • {sum(1 for s in st.session_state.sources if s['active'])} active source(s)")

t1, t2, t3, t4 = st.tabs(["💬 1) Chat & Guide", "🎙️ 2) Studio", "🗂️ 3) Sources", "🎬 4) Video Overview Script & Storyboard"])

with t1:
    c_l, c_r = st.columns([1.5, 1])
    with c_l:
        if st.session_state.chat:
            copy_btn("\n\n".join(f"**{m['role']}:** {m['content']}" for m in st.session_state.chat), "📋 Copy Chat", "note_ai_chat.md", "chat_all")
        for idx, m in enumerate(st.session_state.chat):
            with st.chat_message(m["role"]):
                st.markdown(m["content"])
                if m["role"] == "assistant": copy_btn(m["content"], "📋 Copy Reply", key=f"m_{idx}")
        if q := st.chat_input("Ask from active sources...", disabled=not ctx):
            st.session_state.chat.append({"role": "user", "content": q})
            ans = ask_groq([{"role": "system", "content": f"Answer strictly using sources with [Title] citations:\n{ctx}"}, {"role": "user", "content": q}])
            st.session_state.chat.append({"role": "assistant", "content": ans}); st.rerun()
    with c_r:
        st.subheader("🧭 Notebook Guide")
        if st.button("Generate Guide", use_container_width=True, disabled=not ctx):
            st.session_state.guide = ask_groq([{"role": "user", "content": f"Summarize key points with [Title] citations:\n{ctx}"}])
        if st.session_state.guide:
            st.markdown(st.session_state.guide)
            copy_btn(st.session_state.guide, "📋 Copy Guide", "note_ai_guide.md", "guide")

with t2:
    st.subheader("🎙️ Studio")
    for k, lbl in [("podcast", "🎧 Audio Overview Script"), ("study", "📖 Study Guide"), ("brief", "📑 Briefing Doc"), ("timeline", "⏳ Timeline")]:
        if st.button(f"Generate {lbl}", disabled=not ctx):
            st.session_state.studio[k] = ask_groq([{"role": "user", "content": f"Create {lbl} from sources:\n{ctx}"}])
        if k in st.session_state.studio:
            with st.expander(lbl, expanded=True):
                copy_btn(st.session_state.studio[k], "📋 Copy", f"note_ai_{k}.md", f"st_{k}")
                st.download_button(f"Download note_ai_{k}.md", st.session_state.studio[k], f"note_ai_{k}.md", key=f"dl_{k}")
                st.markdown(st.session_state.studio[k])

with t3:
    st.subheader("🗂️ Sources")
    for i, s in enumerate(st.session_state.sources):
        with st.container(border=True):
            st.write(f"**{s['title']}** ({s['type']} • {s['words']} words)")
            copy_btn(s["text"], "📋 Copy Source Text", s["title"], f"src_{i}")
            st.text(s["text"][:1500])

with t4:
    st.subheader("🎬 Video Overview Script & Storyboard")
    scenes_n = st.slider("Scenes", 3, 8, 5)
    if st.button("Generate Storyboard", type="primary", disabled=not ctx):
        raw = ask_groq([{"role": "user", "content": f"Return JSON with title and scenes (list of scene, time, narration, visual, overlay) for {scenes_n} scenes from:\n{ctx}"}], json_mode=True)
        st.session_state.video = json.loads(raw)
    if st.session_state.video:
        vid = st.session_state.video
        st.markdown(f"### {vid.get('title', 'Video Storyboard')}")
        full_sb = json.dumps(vid, indent=2)
        copy_btn(full_sb, "📋 Copy Storyboard", "note_ai_video_storyboard.md", "sb_all")
        for sc in vid.get("scenes", []):
            st.markdown(f"**Scene {sc.get('scene','')} ({sc.get('time','')})** — *{sc.get('overlay','')}*\n\n- **Narration:** {sc.get('narration','')}\n- **Visual:** {sc.get('visual','')}")
            copy_btn(sc.get("narration", ""), f"📋 Copy Scene {sc.get('scene','')} Narration", key=f"vn_{sc.get('scene','')}")
