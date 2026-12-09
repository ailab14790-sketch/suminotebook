# 📓 Note AI — Grounded Research & Studio Workspace

**Note AI** is a NotebookLM-inspired research assistant built with **Streamlit** and powered by **Groq** (`openai/gpt-oss-20b`). Ingest documents, articles, or YouTube transcripts, chat with inline `[Source Title]` citations, generate study guides and podcast scripts, and build scene-by-scene video storyboards with one-click copy support.

---

## ✨ Features

* **Multi-Source Ingestion**: Add **PDF**, **DOCX**, **TXT/MD**, **Web URLs**, **YouTube Transcripts**, and **Pasted Text**, then toggle which sources stay active in context.
* **1) Chat & Guide**: Grounded chat with inline source citations, copyable responses, a **Notebook Guide** (`note_ai_guide.md`), and suggested follow-up questions.
* **2) Studio**: Generate **Audio Overview (Deep-Dive Podcast)** (`note_ai_audio_overview.md`), **Study Guide & Quiz** (`note_ai_study_guide.md`), **Executive Briefing Doc** (`note_ai_briefing_doc.md`), and **Timeline & Chronology** (`note_ai_timeline.md`) with copy and download options.
* **3) Sources**: Manage active/inactive sources, check word counts, copy or preview extracted text, and remove individual or all sources.
* **4) Video Overview Script & Storyboard**: Generate structured video scenes with timestamps, voiceover narration, visual/B-roll prompts, and on-screen overlays, with copy and download support for `note_ai_video_storyboard.md` and `note_ai_voiceover_script.txt`.

---

## 🚀 Local Setup

1. **Create and enter your project directory**
   ```bash
   mkdir note-ai
   cd note-ai
