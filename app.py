import base64
from io import BytesIO
import streamlit as st
from PIL import Image, ExifTags
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

# 1. Page Configuration
st.set_page_config(
    page_title="Spectraforge | AI & Deepfake Forensics",
    page_icon="✦",
    layout="centered",
)

# 2. Initialize Navigation & Session State
if "page" not in st.session_state:
    st.session_state.page = "auth"
if "api_key" not in st.session_state:
    st.session_state.api_key = ""
if "active_model" not in st.session_state:
    st.session_state.active_model = "gemini-3.8-flash"

FREE_TIER_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
]

def get_gemini_client(key: str):
    clean_key = key.strip().strip('"').strip("'")
    return genai.Client(api_key=clean_key)

# 3. Gemini-Inspired Iridescent CSS & Smooth Page Transitions
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

.stApp {
    background-color: #0B0D13;
    background-image:
        radial-gradient(circle at 15% 10%, rgba(66, 133, 244, 0.16), transparent 45%),
        radial-gradient(circle at 85% 18%, rgba(155, 114, 203, 0.16), transparent 45%),
        radial-gradient(circle at 50% 85%, rgba(217, 101, 112, 0.10), transparent 50%),
        linear-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 40px 40px, 40px 40px;
    font-family: 'Inter', sans-serif;
    color: #E8EAED;
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

@keyframes pageFadeIn {
    0% { opacity: 0; transform: translateY(14px); }
    100% { opacity: 1; transform: translateY(0); }
}
.block-container {
    animation: pageFadeIn 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

/* Left-Aligned Brand Header */
.brand-header {
    display: flex;
    align-items: center;
    gap: 1.15rem;
    padding: 1.35rem 1.5rem;
    border-radius: 20px;
    background: linear-gradient(135deg, rgba(24, 28, 40, 0.85) 0%, rgba(16, 19, 28, 0.70) 100%);
    border: 1px solid rgba(155, 114, 203, 0.28);
    box-shadow: 0 18px 45px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    margin-bottom: 1.4rem;
    backdrop-filter: blur(14px);
}
.brand-text-col {
    display: flex;
    flex-direction: column;
    text-align: left;
}
.brand-title-row {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    flex-wrap: wrap;
}
.brand-title {
    font-size: 2.15rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    margin: 0;
    line-height: 1.1;
    background: linear-gradient(90deg, #4285F4 0%, #9B72CB 50%, #D96570 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.brand-pill {
    padding: 3px 10px;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #C4B5FD;
    background: rgba(155, 114, 203, 0.16);
    border: 1px solid rgba(155, 114, 203, 0.35);
}
.brand-subtitle {
    color: #9AA0A6;
    font-size: 0.92rem;
    margin: 0.4rem 0 0 0;
    line-height: 1.45;
}

/* Glassmorphic Section Cards */
.glass-card {
    background: rgba(22, 26, 38, 0.72);
    border: 1px solid rgba(155, 114, 203, 0.22);
    border-radius: 16px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 0.95rem;
    backdrop-filter: blur(12px);
}
.card-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.74rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    background: linear-gradient(90deg, #4285F4, #9B72CB, #D96570);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.35rem;
}

/* Active Session Status Bar */
.session-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.68rem 1.1rem;
    border-radius: 12px;
    background: rgba(66, 133, 244, 0.10);
    border: 1px solid rgba(66, 133, 244, 0.30);
    margin-bottom: 1rem;
    font-size: 0.84rem;
    color: #CBD5E1;
}
.status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #34D399;
    box-shadow: 0 0 8px #34D399;
    margin-right: 8px;
}

/* Inputs & Uploader */
div[data-testid="stTextInput"] input {
    background-color: rgba(11, 13, 19, 0.9) !important;
    border: 1px solid rgba(155, 114, 203, 0.38) !important;
    border-radius: 12px !important;
    color: #F8FAFC !important;
    font-family: 'JetBrains Mono', monospace !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #9B72CB !important;
    box-shadow: 0 0 0 1px #9B72CB !important;
}
section[data-testid="stFileUploader"] {
    background: rgba(22, 26, 38, 0.6);
    border: 1.5px dashed rgba(155, 114, 203, 0.42);
    border-radius: 16px;
    padding: 1rem;
    transition: all 0.25s ease;
}
section[data-testid="stFileUploader"]:hover {
    border-color: #D96570;
    background: rgba(155, 114, 203, 0.08);
}

/* Gemini Gradient Primary Button */
div.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #4285F4 0%, #9B72CB 52%, #D96570 100%) !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.75rem 1.5rem !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    color: #FFFFFF !important;
    box-shadow: 0 8px 25px rgba(155, 114, 203, 0.35) !important;
    transition: transform 0.15s ease, box-shadow 0.2s ease !important;
}
div.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 12px 32px rgba(217, 101, 112, 0.45) !important;
}

/* Secondary Button */
div.stButton > button[kind="secondary"] {
    background: rgba(22, 26, 38, 0.85) !important;
    border: 1px solid rgba(155, 114, 203, 0.35) !important;
    border-radius: 10px !important;
    color: #CBD5E1 !important;
    font-size: 0.82rem !important;
}
div.stButton > button[kind="secondary"]:hover {
    border-color: #D96570 !important;
    color: #FFFFFF !important;
}

/* Image Preview with Gemini Gradient Scanline */
.preview-frame {
    position: relative;
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid rgba(155, 114, 203, 0.42);
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.65);
    margin: 1rem 0 1.25rem 0;
    background: #07090E;
}
.preview-frame img {
    width: 100%;
    display: block;
    max-height: 460px;
    object-fit: contain;
}
.scan-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(66,133,244,0) 0%, rgba(155,114,203,0.22) 50%, rgba(217,101,112,0) 100%);
    height: 35%;
    animation: scanline 2.4s linear infinite;
    pointer-events: none;
}
@keyframes scanline {
    0% { top: -35%; }
    100% { top: 100%; }
}

/* Verdict Result Cards */
.verdict-card {
    border-radius: 18px;
    padding: 1.45rem;
    margin-top: 1.2rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.25rem;
    backdrop-filter: blur(12px);
    animation: pageFadeIn 0.4s ease-out;
}
.verdict-ai {
    background: linear-gradient(135deg, rgba(217, 101, 112, 0.18) 0%, rgba(22, 26, 38, 0.9) 100%);
    border: 1px solid rgba(217, 101, 112, 0.5);
    box-shadow: 0 12px 35px rgba(217, 101, 112, 0.2);
}
.verdict-real {
    background: linear-gradient(135deg, rgba(66, 133, 244, 0.18) 0%, rgba(22, 26, 38, 0.9) 100%);
    border: 1px solid rgba(66, 133, 244, 0.5);
    box-shadow: 0 12px 35px rgba(66, 133, 244, 0.2);
}

/* Breakdown Grid */
.breakdown-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.75rem;
    margin-top: 0.9rem;
}
.breakdown-box {
    background: rgba(22, 26, 38, 0.75);
    border: 1px solid rgba(155, 114, 203, 0.22);
    border-radius: 12px;
    padding: 0.85rem 1rem;
}
.breakdown-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #93C5FD;
    margin-bottom: 0.3rem;
}
.breakdown-text {
    font-size: 0.82rem;
    color: #E2E8F0;
    line-height: 1.4;
}

/* Feature Grid */
.feature-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.75rem;
    margin-top: 1rem;
}
.feature-item {
    background: rgba(22, 26, 38, 0.65);
    border: 1px solid rgba(155, 114, 203, 0.18);
    border-radius: 12px;
    padding: 0.9rem;
    text-align: left;
}
.feature-item h4 {
    margin: 0.35rem 0 0.2rem 0;
    font-size: 0.85rem;
    color: #F1F5F9;
}
.feature-item p {
    margin: 0;
    font-size: 0.75rem;
    color: #9AA0A6;
}
</style>
""",
    unsafe_allow_html=True,
)

# 4. Left-Aligned Deepfake Forensics Logo & Header
DEEPFAKE_LOGO_SVG = (
    '<svg width="68" height="68" viewBox="0 0 68 68" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">'
    '<defs>'
    '<linearGradient id="geminiGrad" x1="4" y1="4" x2="64" y2="64" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#4285F4"/>'
    '<stop offset="50%" stop-color="#9B72CB"/>'
    '<stop offset="100%" stop-color="#D96570"/>'
    '</linearGradient>'
    '</defs>'
    '<path d="M16 6H10C7.79 6 6 7.79 6 10V16" stroke="url(#geminiGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M52 6H58C60.21 6 62 7.79 62 10V16" stroke="url(#geminiGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M16 62H10C7.79 62 6 60.21 6 58V52" stroke="url(#geminiGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M52 62H58C60.21 62 62 60.21 62 58V52" stroke="url(#geminiGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M34 14C23.5 14 17 21.5 17 32C17 43.5 23.8 52 34 54" stroke="#4285F4" stroke-width="2.4" stroke-linecap="round"/>'
    '<circle cx="26" cy="30" r="2.2" fill="#4285F4"/>'
    '<path d="M27 42C29.2 44 31.5 44.8 34 44.8" stroke="#4285F4" stroke-width="2.2" stroke-linecap="round"/>'
    '<path d="M34 14C44.5 14 51 21.5 51 32C51 43.5 44.2 52 34 54" stroke="#D96570" stroke-width="2.4" stroke-dasharray="3.5 3" stroke-linecap="round"/>'
    '<rect x="39.5" y="27.8" width="4.4" height="4.4" rx="1" stroke="#D96570" stroke-width="1.8"/>'
    '<line x1="34" y1="22" x2="48" y2="22" stroke="#9B72CB" stroke-width="1.3" stroke-opacity="0.7"/>'
    '<line x1="34" y1="36" x2="49" y2="36" stroke="#D96570" stroke-width="1.3" stroke-opacity="0.7"/>'
    '<path d="M34 44.8H40L42 42.5" stroke="#D96570" stroke-width="2" stroke-linecap="round"/>'
    '<line x1="34" y1="10" x2="34" y2="58" stroke="url(#geminiGrad)" stroke-width="2"/>'
    '<path d="M53 11C53 14.5 54.5 16 58 16C54.5 16 53 17.5 53 21C53 17.5 51.5 16 48 16C51.5 16 53 14.5 53 11Z" fill="url(#geminiGrad)"/>'
    '</svg>'
)

st.markdown(
    f'<div class="brand-header">'
    f'{DEEPFAKE_LOGO_SVG}'
    f'<div class="brand-text-col">'
    f'<div class="brand-title-row">'
    f'<h1 class="brand-title">Spectraforge</h1>'
    f'<span class="brand-pill">Deepfake &amp; AI Forensics</span>'
    f'</div>'
    f'<p class="brand-subtitle">Detect synthetic faces, diffusion artifacts, and AI-manipulated media using Gemini multimodal reasoning.</p>'
    f'</div>'
    f'</div>',
    unsafe_allow_html=True,
)

# 5. Chain-of-Thought Forensic Schema (Forces step-by-step analysis BEFORE boolean verdict)
class ForensicVerdict(BaseModel):
    lighting_and_shadows: str = Field(
        description="Analyze light direction, specular eye reflections (catchlights), and shadow consistency."
    )
    anatomy_and_structure: str = Field(
        description="Inspect hands, fingers, teeth, ears, jewelry symmetry, glasses frames, and hairline transitions."
    )
    texture_and_sensor_noise: str = Field(
        description="Evaluate skin pores, fabric weave, natural camera ISO grain vs. waxy diffusion smoothing."
    )
    background_and_text: str = Field(
        description="Check background geometry, straight lines, reflections, and legibility of any small text/logos."
    )
    forensic_summary: str = Field(
        description="Concise 1-2 sentence explanation justifying the final verdict based on the observations above."
    )
    is_ai_generated: bool = Field(
        description="True ONLY if clear synthetic generation, deepfake face-swap, or diffusion artifacts are present. False for authentic camera photos (even with filters, makeup, or social media compression)."
    )
    confidence: int = Field(
        description="Confidence score from 50 to 99 based on strength of visual evidence."
    )

SYSTEM_INSTRUCTION = """You are an elite digital media forensic investigator specializing in detecting AI-generated imagery (Midjourney, Flux, Stable Diffusion, DALL-E, Imagen, Sora) and deepfake face-swaps.

Follow a strict forensic methodology:
1. Examine specular highlights in both eyes (catchlights must match the environment's light sources).
2. Inspect anatomical edge cases: finger joints, fingernails, ear cartilage folds, teeth alignment, hair strands merging into skin/background, and eyeglasses/earrings symmetry.
3. Distinguish real camera optical artifacts (motion blur, low-light ISO noise, smartphone HDR, portrait mode bokeh, JPEG compression, beauty filters) from true generative synthesis (painterly micro-textures, impossible geometry, garbled background text, asymmetrical clothing seams, blended boundaries around a swapped face).
4. Never guess randomly. Complete all four visual inspection fields carefully before deciding is_ai_generated."""

def extract_exif_summary(img: Image.Image) -> str:
    try:
        exif_data = img.getexif()
        if not exif_data:
            return "No EXIF hardware metadata present (common in social media downloads and AI images)."
        relevant_tags = {}
        for tag_id, value in exif_data.items():
            tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if tag_name in {"Make", "Model", "Software", "DateTimeOriginal", "LensModel", "ISOSpeedRatings", "ExposureTime", "FNumber"}:
                relevant_tags[tag_name] = str(value)[:80]
        if not relevant_tags:
            return "Minimal EXIF tags present; no camera hardware signature found."
        return "EXIF Metadata Found: " + ", ".join(f"{k}={v}" for k, v in relevant_tags.items())
    except Exception:
        return "EXIF metadata unreadable."

def image_to_base64(img: Image.Image) -> str:
    buffered = BytesIO()
    img.convert("RGB").save(buffered, format="JPEG", quality=92)
    return base64.b64encode(buffered.getvalue()).decode()

def render_confidence_ring(confidence: int, color: str) -> str:
    radius = 34
    circumference = 2 * 3.14159 * radius
    offset = circumference - (confidence / 100) * circumference
    return (
        f'<svg width="88" height="88" viewBox="0 0 88 88">'
        f'<circle cx="44" cy="44" r="{radius}" stroke="rgba(255,255,255,0.12)" stroke-width="7" fill="none"/>'
        f'<circle cx="44" cy="44" r="{radius}" stroke="{color}" stroke-width="7" fill="none" '
        f'stroke-dasharray="{circumference}" stroke-dashoffset="{offset}" '
        f'stroke-linecap="round" transform="rotate(-90 44 44)"/>'
        f'<text x="44" y="49" text-anchor="middle" fill="#FFFFFF" font-family="JetBrains Mono, monospace" '
        f'font-size="16" font-weight="700">{confidence}%</text>'
        f'</svg>'
    )

def analyze_with_fallback(client, raw_bytes: bytes, mime_type: str, exif_summary: str, preferred_model: str):
    models_to_try = [preferred_model] + [m for m in FREE_TIER_MODELS if m != preferred_model]
    last_error = None
    image_part = types.Part.from_bytes(data=raw_bytes, mime_type=mime_type)
    prompt = (
        f"Perform a pixel-level forensic audit on the attached image.\n"
        f"File Metadata Context: {exif_summary}\n"
        f"Inspect lighting, anatomy, sensor noise/texture, and background/text before issuing your verdict."
    )
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[image_part, prompt],
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=ForensicVerdict,
                    temperature=0.0,
                    media_resolution="MEDIA_RESOLUTION_HIGH",
                ),
            )
            return ForensicVerdict.model_validate_json(response.text), model_name
        except Exception as err:
            last_error = err
            continue
    raise last_error

# ==========================================
# PAGE 1: AUTHENTICATION PAGE
# ==========================================
if st.session_state.page == "auth":
    st.markdown(
        '<div class="glass-card">'
        '<div class="card-label">Step 1 of 2 // API Key Authentication</div>'
        '<div style="font-size: 0.92rem; color: #CBD5E1; line-height: 1.5;">'
        'Paste your personal Google Gemini API key (<code>AQ...</code>) from Google AI Studio to unlock the forensic workspace. '
        'Your key stays strictly in memory for this session and is never stored.'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    key_input = st.text_input(
        "Gemini API Key",
        type="password",
        placeholder="Paste your Gemini API Key (AQ...)",
        label_visibility="collapsed",
    ).strip().strip('"').strip("'")

    if st.button("Authenticate & Enter Studio →", type="primary", use_container_width=True):
        if not key_input:
            st.warning("Please paste your Gemini API key before continuing.")
        elif not (key_input.startswith("AQ.") or key_input.startswith("AIza")):
            st.error("Invalid key format. Paste a valid Gemini API key from Google AI Studio.")
        elif len(key_input) < 25:
            st.error("That API key looks incomplete. Please copy the entire key from Google AI Studio.")
        else:
            st.session_state.api_key = key_input
            st.session_state.page = "scanner"
            st.rerun()

    st.markdown(
        '<div class="feature-grid">'
        '<div class="feature-item">'
        '<div style="font-size: 1.25rem;">🎭</div>'
        '<h4>Deepfake Detection</h4>'
        '<p>Flags synthetic faces &amp; GAN edits</p>'
        '</div>'
        '<div class="feature-item">'
        '<div style="font-size: 1.25rem;">🔐</div>'
        '<h4>Zero-Storage BYOK</h4>'
        '<p>Runs directly on your own API quota</p>'
        '</div>'
        '<div class="feature-item">'
        '<div style="font-size: 1.25rem;">✦</div>'
        '<h4>Gemini Forensics</h4>'
        '<p>High-res pixel &amp; EXIF reasoning</p>'
        '</div>'
        '</div>'
        '<p style="text-align:left; margin-top: 1.15rem; font-size: 0.85rem; color: #9AA0A6;">'
        'Need a free API key? Create one at '
        '<a href="https://aistudio.google.com/apikey" target="_blank" style="color: #9B72CB; text-decoration: none; font-weight: 600;">'
        'Google AI Studio &rarr;'
        '</a>'
        '</p>',
        unsafe_allow_html=True,
    )

# ==========================================
# PAGE 2: FORENSIC SCANNER PAGE
# ==========================================
elif st.session_state.page == "scanner":
    masked_key = f"{st.session_state.api_key[:6]}••••{st.session_state.api_key[-4:]}"
    col_status, col_btn = st.columns([3.5, 1.3])
    with col_status:
        st.markdown(
            f'<div class="session-bar">'
            f'<div><span class="status-dot"></span><strong>Authenticated Session</strong> &nbsp;|&nbsp; '
            f'<span style="font-family:\'JetBrains Mono\',monospace; font-size:0.78rem; color:#93C5FD;">{masked_key}</span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_btn:
        if st.button("← Change Key