cat << 'EOF' > app.py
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
    grid-template
