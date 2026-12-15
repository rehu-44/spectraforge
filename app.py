import base64
from io import BytesIO
import streamlit as st
from PIL import Image, ExifTags, ImageStat
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

# 1. Page Configuration
st.set_page_config(
    page_title="Spectraforge | AI & Deepfake Forensics",
    page_icon="✦",
    layout="centered",
)

# 2. Session State Initialization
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

# 3. Claude-Inspired Warm Terracotta & Espresso Dark Theme CSS
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500;6..72,600&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

.stApp {
    background-color: #131210;
    background-image:
        radial-gradient(circle at 18% 12%, rgba(217, 119, 87, 0.16), transparent 46%),
        radial-gradient(circle at 85% 22%, rgba(224, 159, 125, 0.11), transparent 44%),
        radial-gradient(circle at 50% 90%, rgba(180, 83, 56, 0.10), transparent 50%),
        linear-gradient(rgba(255, 248, 240, 0.02) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 248, 240, 0.02) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 42px 42px, 42px 42px;
    font-family: 'Inter', sans-serif;
    color: #F4EFEA;
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

@keyframes smoothEnter {
    0% { opacity: 0; transform: translateY(12px); }
    100% { opacity: 1; transform: translateY(0); }
}
.block-container {
    animation: smoothEnter 0.42s cubic-bezier(0.22, 1, 0.36, 1);
}

/* Left-Aligned Brand Header (Claude Terracotta & Serif Display) */
.brand-header {
    display: flex;
    align-items: center;
    gap: 1.2rem;
    padding: 1.4rem 1.55rem;
    border-radius: 20px;
    background: linear-gradient(135deg, rgba(33, 30, 27, 0.92) 0%, rgba(24, 22, 20, 0.82) 100%);
    border: 1px solid rgba(217, 119, 87, 0.32);
    box-shadow: 0 20px 45px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 244, 232, 0.08);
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
    gap: 0.7rem;
    flex-wrap: wrap;
}
.brand-title {
    font-family: 'Newsreader', Georgia, serif;
    font-size: 2.3rem;
    font-weight: 600;
    letter-spacing: -0.02em;
    margin: 0;
    line-height: 1.08;
    background: linear-gradient(90deg, #F4EFEA 0%, #E8A587 48%, #D97757 100%);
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
    color: #F2B8A2;
    background: rgba(217, 119, 87, 0.16);
    border: 1px solid rgba(217, 119, 87, 0.38);
}
.brand-subtitle {
    color: #B8AFA6;
    font-size: 0.92rem;
    margin: 0.4rem 0 0 0;
    line-height: 1.48;
}

/* Warm Glassmorphic Cards */
.glass-card {
    background: rgba(29, 27, 24, 0.82);
    border: 1px solid rgba(217, 119, 87, 0.24);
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
    color: #E08A6B;
    margin-bottom: 0.35rem;
}

/* Active Session Status Bar */
.session-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.68rem 1.1rem;
    border-radius: 12px;
    background: rgba(217, 119, 87, 0.12);
    border: 1px solid rgba(217, 119, 87, 0.34);
    margin-bottom: 1rem;
    font-size: 0.84rem;
    color: #EDE6DF;
}
.status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #4ADE80;
    box-shadow: 0 0 8px #4ADE80;
    margin-right: 8px;
}

/* Inputs & File Uploader */
div[data-testid="stTextInput"] input {
    background-color: rgba(18, 16, 15, 0.95) !important;
    border: 1px solid rgba(217, 119, 87, 0.4) !important;
    border-radius: 12px !important;
    color: #FAF6F2 !important;
    font-family: 'JetBrains Mono', monospace !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #D97757 !important;
    box-shadow: 0 0 0 1px #D97757 !important;
}
section[data-testid="stFileUploader"] {
    background: rgba(29, 27, 24, 0.65);
    border: 1.5px dashed rgba(217, 119, 87, 0.45);
    border-radius: 16px;
    padding: 1rem;
    transition: all 0.25s ease;
}
section[data-testid="stFileUploader"]:hover {
    border-color: #E8A587;
    background: rgba(217, 119, 87, 0.08);
}

/* Claude Terracotta Primary Button */
div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #D97757 0%, #C25E3E 100%) !important;
    border: 1px solid rgba(255, 226, 210, 0.25) !important;
    border-radius: 12px !important;
    padding: 0.75rem 1.5rem !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    color: #FFFBF7 !important;
    box-shadow: 0 8px 24px rgba(217, 119, 87, 0.35) !important;
    transition: transform 0.15s ease, box-shadow 0.2s ease !important;
}
div.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 12px 30px rgba(217, 119, 87, 0.5) !important;
}

/* Secondary Button */
div.stButton > button[kind="secondary"] {
    background: rgba(33, 30, 27, 0.9) !important;
    border: 1px solid rgba(217, 119, 87, 0.38) !important;
    border-radius: 10px !important;
    color: #E5DDD5 !important;
    font-size: 0.82rem !important;
}
div.stButton > button[kind="secondary"]:hover {
    border-color: #E8A587 !important;
    color: #FFFFFF !important;
}

/* Image Preview Frame with Warm Amber Scanline */
.preview-frame {
    position: relative;
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid rgba(217, 119, 87, 0.45);
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.65);
    margin: 1rem 0 1.25rem 0;
    background: #0D0C0B;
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
    background: linear-gradient(180deg, rgba(217,119,87,0) 0%, rgba(217,119,87,0.24) 50%, rgba(232,165,135,0) 100%);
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
    animation: smoothEnter 0.4s ease-out;
}
.verdict-ai {
    background: linear-gradient(135deg, rgba(220, 38, 38, 0.20) 0%, rgba(29, 27, 24, 0.94) 100%);
    border: 1px solid rgba(248, 113, 113, 0.55);
    box-shadow: 0 12px 35px rgba(220, 38, 38, 0.22);
}
.verdict-real {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.18) 0%, rgba(29, 27, 24, 0.94) 100%);
    border: 1px solid rgba(52, 211, 153, 0.5);
    box-shadow: 0 12px 35px rgba(16, 185, 129, 0.18);
}

/* Forensic Evidence Breakdown */
.breakdown-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.75rem;
    margin-top: 0.9rem;
}
.breakdown-box {
    background: rgba(29, 27, 24, 0.85);
    border: 1px solid rgba(217, 119, 87, 0.24);
    border-radius: 12px;
    padding: 0.9rem 1rem;
}
.breakdown-title {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #E8A587;
    margin-bottom: 0.3rem;
}
.breakdown-text {
    font-size: 0.82rem;
    color: #EDE6DF;
    line-height: 1.42;
}

/* Feature Grid */
.feature-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.75rem;
    margin-top: 1rem;
}
.feature-item {
    background: rgba(29, 27, 24, 0.75);
    border: 1px solid rgba(217, 119, 87, 0.22);
    border-radius: 12px;
    padding: 0.95rem;
    text-align: left;
}
.feature-item h4 {
    margin: 0.35rem 0 0.2rem 0;
    font-size: 0.86rem;
    color: #FAF6F2;
}
.feature-item p {
    margin: 0;
    font-size: 0.75rem;
    color: #B8AFA6;
}
</style>
""",
    unsafe_allow_html=True,
)

# 4. Left-Aligned Deepfake Forensics Logo (Terracotta / Copper / Warm Gold)
DEEPFAKE_LOGO_SVG = (
    '<svg width="68" height="68" viewBox="0 0 68 68" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">'
    '<defs>'
    '<linearGradient id="claudeGrad" x1="4" y1="4" x2="64" y2="64" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#F2B8A2"/>'
    '<stop offset="50%" stop-color="#D97757"/>'
    '<stop offset="100%" stop-color="#9A3412"/>'
    '</linearGradient>'
    '</defs>'
    '<path d="M16 6H10C7.79 6 6 7.79 6 10V16" stroke="url(#claudeGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M52 6H58C60.21 6 62 7.79 62 10V16" stroke="url(#claudeGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M16 62H10C7.79 62 6 60.21 6 58V52" stroke="url(#claudeGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M52 62H58C60.21 62 62 60.21 62 58V52" stroke="url(#claudeGrad)" stroke-width="2.5" stroke-linecap="round"/>'
    '<path d="M34 14C23.5 14 17 21.5 17 32C17 43.5 23.8 52 34 54" stroke="#E8A587" stroke-width="2.4" stroke-linecap="round"/>'
    '<circle cx="26" cy="30" r="2.2" fill="#E8A587"/>'
    '<path d="M27 42C29.2 44 31.5 44.8 34 44.8" stroke="#E8A587" stroke-width="2.2" stroke-linecap="round"/>'
    '<path d="M34 14C44.5 14 51 21.5 51 32C51 43.5 44.2 52 34 54" stroke="#D97757" stroke-width="2.4" stroke-dasharray="3.5 3" stroke-linecap="round"/>'
    '<rect x="39.5" y="27.8" width="4.4" height="4.4" rx="1" stroke="#D97757" stroke-width="1.8"/>'
    '<line x1="34" y1="22" x2="48" y2="22" stroke="#D97757" stroke-width="1.3" stroke-opacity="0.7"/>'
    '<line x1="34" y1="36" x2="49" y2="36" stroke="#D97757" stroke-width="1.3" stroke-opacity="0.7"/>'
    '<path d="M34 44.8H40L42 42.5" stroke="#D97757" stroke-width="2" stroke-linecap="round"/>'
    '<line x1="34" y1="10" x2="34" y2="58" stroke="url(#claudeGrad)" stroke-width="2"/>'
    '<path d="M53 11C53 14.5 54.5 16 58 16C54.5 16 53 17.5 53 21C53 17.5 51.5 16 48 16C51.5 16 53 14.5 53 11Z" fill="#D97757"/>'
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
    f'<p class="brand-subtitle">High-precision forensic detection for synthetic faces, diffusion artifacts, and manipulated media.</p>'
    f'</div>'
    f'</div>',
    unsafe_allow_html=True,
)

# 5. Calibrated Multi-Step Forensic Schema
class ForensicVerdict(BaseModel):
    physics_and_lighting: str = Field(
        description="Check light direction, eye catchlight reflections, shadow falloff, and glass/mirror reflections."
    )
    micro_texture_and_noise: str = Field(
        description="Check skin pore irregularity, fabric weave, hair strands, and natural camera ISO noise vs. synthetic diffusion smoothness."
    )
    anatomy_and_edge_coherence: str = Field(
        description="Check fingers, teeth, ear folds, eyeglasses frames, jewelry symmetry, and face-swap boundary blending."
    )
    background_and_semantics: str = Field(
        description="Check background straight lines, text/signage legibility, and physical plausibility of objects."
    )
    authenticity_vs_synthesis_balance: str = Field(
        description="Weigh evidence favoring a real camera capture against evidence favoring AI generation before deciding."
    )
    forensic_summary: str = Field(
        description="Clear 1-2 sentence explanation of why the image is classified as AI-generated or authentic."
    )
    is_ai_generated: bool = Field(
        description="True ONLY if concrete evidence of AI generation or deepfake manipulation exists. False if consistent with a real photograph."
    )
    confidence: int = Field(
        description="Calibrated confidence percentage from 55 to 99."
    )

SYSTEM_INSTRUCTION = (
    "You are a senior digital image forensics examiner. Your job is to accurately separate real camera photographs "
    "from AI-generated images (Flux, Midjourney, Imagen, DALL-E, Stable Diffusion, Sora) and deepfake face-swaps.\n\n"
    "CRITICAL CALIBRATION RULES:\n"
    "1. DO NOT falsely flag real photos just because they have smartphone HDR, portrait-mode background blur, "
    "low-light camera noise, motion blur, skin smoothing/makeup, or WhatsApp/Instagram JPEG compression.\n"
    "2. DO flag AI-generated images and deepfakes by spotting concrete generative failures: mismatched eye catchlights, "
    "melted or asymmetrical ear cartilage/glasses/jewelry, waxy/painterly skin texture lacking natural sensor noise, "
    "garbled background text/logos, impossible clothing folds, or soft halo blending around a swapped face.\n"
    "3. Fill out all five reasoning fields objectively before setting is_ai_generated."
)

def extract_forensic_metadata(img: Image.Image, raw_bytes: bytes) -> str:
    details = [f"Resolution={img.width}x{img.height}", f"Format={img.format or 'UNKNOWN'}", f"SizeKB={len(raw_bytes)//1024}"]
    try:
        stat = ImageStat.Stat(img.convert("L"))
        details.append(f"LumaStdDev={stat.stddev[0]:.1f}")
    except Exception:
        pass
    try:
        exif_data = img.getexif()
        if exif_data:
            tags = {}
            for tag_id, value in exif_data.items():
                tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                if tag_name in {"Make", "Model", "Software", "DateTimeOriginal", "LensModel", "ISOSpeedRatings", "ExposureTime", "FNumber"}:
                    tags[tag_name] = str(value)[:60]
            if tags:
                details.append("EXIF={" + ", ".join(f"{k}:{v}" for k, v in tags.items()) + "}")
            else:
                details.append("EXIF=Stripped/Minimal")
        else:
            details.append("EXIF=None")
    except Exception:
        details.append("EXIF=Unreadable")
    return " | ".join(details)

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

def analyze_with_fallback(client, raw_bytes: bytes, mime_type: str, metadata_summary: str, preferred_model: str):
    models_to_try = [preferred_model] + [m for m in FREE_TIER_MODELS if m != preferred_model]
    last_error = None
    image_part = types.Part.from_bytes(data=raw_bytes, mime_type=mime_type)
    prompt = (
        f"Conduct a rigorous forensic examination of this image.\n"
        f"Technical Signal Context: {metadata_summary}\n"
        f"Evaluate lighting physics, sensor micro-texture, anatomical/edge coherence, and background semantics "
        f"before determining whether this image is AI-generated or an authentic camera capture."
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
        '<div style="font-size: 0.92rem; color: #E5DDD5; line-height: 1.55;">'
        'Enter your personal Google Gemini API key (<code>AQ...</code>) from Google AI Studio to unlock the forensic studio. '
        'Your key remains strictly in your browser session memory and is never stored.'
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

    if st.button("Authenticate & Enter Studio ->", type="primary", use_container_width=True):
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
        '<h4>Deepfake Forensics</h4>'
        '<p>Detects face-swaps &amp; GAN synthesis</p>'
        '</div>'
        '<div class="feature-item">'
        '<div style="font-size: 1.25rem;">🔬</div>'
        '<h4>5-Point Audit</h4>'
        '<p>Physics, pores, anatomy &amp; EXIF check</p>'
        '</div>'
        '<div class="feature-item">'
        '<div style="font-size: 1.25rem;">🔐</div>'
        '<h4>Zero-Storage BYOK</h4>'
        '<p>Runs privately on your own API quota</p>'
        '</div>'
        '</div>'
        '<p style="text-align:left; margin-top: 1.15rem; font-size: 0.85rem; color: #B8AFA6;">'
        'Need a free API key? Generate one at '
        '<a href="https://aistudio.google.com/apikey" target="_blank" style="color: #E08A6B; text-decoration: none; font-weight: 600;">'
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
            f'<span style="font-family:\'JetBrains Mono\',monospace; font-size:0.78rem; color:#F2B8A2;">{masked_key}</span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_btn:
        if st.button("<- Change Key", type="secondary", use_container_width=True):
            st.session_state.api_key = ""
            st.session_state.page = "auth"
            st.rerun()

    st.markdown(
        '<div class="glass-card">'
        '<div class="card-label">Step 2 of 2 // Media Forensic Inspection</div>'
        '<div style="font-size: 0.9rem; color: #E5DDD5;">'
        'Upload an original image (JPG, PNG, or WEBP) for high-resolution pixel, lighting, and EXIF forensic inspection.'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.session_state.active_model = st.selectbox(
        "Forensic Engine Model",
        options=FREE_TIER_MODELS,
        index=FREE_TIER_MODELS.index(st.session_state.active_model),
        help="Automatically falls back across free-tier models if one reaches a quota limit.",
    )

    uploaded_file = st.file_uploader(
        "Upload image",
        type=["jpg", "jpeg", "png", "webp"],
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        raw_bytes = uploaded_file.getvalue()
        mime_type = uploaded_file.type or "image/jpeg"
        image = Image.open(BytesIO(raw_bytes))
        metadata_summary = extract_forensic_metadata(image, raw_bytes)
        img_b64 = image_to_base64(image)

        st.markdown(
            f'<div class="preview-frame">'
            f'<img src="data:image/jpeg;base64,{img_b64}" alt="Target Media"/>'
            f'<div class="scan-overlay"></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if st.button("Run Forensic Scan", type="primary", use_container_width=True):
            with st.spinner("Running 5-point high-resolution forensic audit..."):
                try:
                    client = get_gemini_client(st.session_state.api_key)
                    result, used_model = analyze_with_fallback(
                        client, raw_bytes, mime_type, metadata_summary, st.session_state.active_model
                    )

                    if result.is_ai_generated:
                        ring_svg = render_confidence_ring(result.confidence, "#F87171")
                        st.markdown(
                            f'<div class="verdict-card verdict-ai">'
                            f'<div>'
                            f'<div style="font-family:\'JetBrains Mono\',monospace; font-size:0.75rem; color:#FCA5A5; letter-spacing:0.08em;">'
                            f'FORENSIC VERDICT // SYNTHETIC OR DEEPFAKE DETECTED ({used_model})'
                            f'</div>'
                            f'<div style="font-size:1.55rem; font-weight:700; color:#FEF2F2; margin:0.2rem 0;">'
                            f'AI-GENERATED'
                            f'</div>'
                            f'<div style="font-size:0.86rem; color:#EDE6DF;">'
                            f'{result.forensic_summary}'
                            f'</div>'
                            f'</div>'
                            f'<div>{ring_svg}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        ring_svg = render_confidence_ring(result.confidence, "#34D399")
                        st.markdown(
                            f'<div class="verdict-card verdict-real">'
                            f'<div>'
                            f'<div style="font-family:\'JetBrains Mono\',monospace; font-size:0.75rem; color:#6EE7B7; letter-spacing:0.08em;">'
                            f'FORENSIC VERDICT // ORGANIC CAPTURE ({used_model})'
                            f'</div>'
                            f'<div style="font-size:1.55rem; font-weight:700; color:#ECFDF5; margin:0.2rem 0;">'
                            f'NOT AI-GENERATED'
                            f'</div>'
                            f'<div style="font-size:0.86rem; color:#EDE6DF;">'
                            f'{result.forensic_summary}'
                            f'</div>'
                            f'</div>'
                            f'<div>{ring_svg}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

                    st.markdown(
                        f'<div class="breakdown-grid">'
                        f'<div class="breakdown-box">'
                        f'<div class="breakdown-title">💡 Lighting &amp; Reflections</div>'
                        f'<div class="breakdown-text">{result.physics_and_lighting}</div>'
                        f'</div>'
                        f'<div class="breakdown-box">'
                        f'<div class="breakdown-title">🧬 Anatomy &amp; Edge Coherence</div>'
                        f'<div class="breakdown-text">{result.anatomy_and_edge_coherence}</div>'
                        f'</div>'
                        f'<div class="breakdown-box">'
                        f'<div class="breakdown-title">🔬 Sensor Grain &amp; Micro-Texture</div>'
                        f'<div class="breakdown-text">{result.micro_texture_and_noise}</div>'
                        f'</div>'
                        f'<div class="breakdown-box">'
                        f'<div class="breakdown-title">📐 Semantics &amp; Signal Metadata</div>'
                        f'<div class="breakdown-text">{result.background_and_semantics}<br><span style="color:#B8AFA6; font-size:0.74rem;">{metadata_summary}</span></div>'
                        f'</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                except Exception as e:
                    st.error(f"Scan failed: {e}")