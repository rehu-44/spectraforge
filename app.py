import base64
from io import BytesIO
import streamlit as st
from PIL import Image
from pydantic import BaseModel
from google import genai
from google.genai import types

# 1. Page Configuration
st.set_page_config(
    page_title="Spectraforge | AI Media Forensics",
    page_icon="🛡️",
    layout="centered",
)

# 2. Custom Cyber-Forensics CSS & Animations
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

    /* Global Dark Theme & Ambient Grid Background */
    .stApp {
        background-color: #070B14;
        background-image:
            radial-gradient(circle at 50% 0%, rgba(56, 189, 248, 0.14), transparent 55%),
            radial-gradient(circle at 85% 30%, rgba(139, 92, 246, 0.10), transparent 45%),
            linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px);
        background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
        font-family: 'Inter', sans-serif;
        color: #E2E8F0;
    }

    /* Hide default Streamlit header/footer chrome */
    header[data-testid="stHeader"] { background: transparent; }
    #MainMenu, footer { visibility: hidden; }

    /* Hero Banner */
    .hero-wrapper {
        text-align: center;
        padding: 1.2rem 1rem 1.8rem 1rem;
        border-radius: 20px;
        background: linear-gradient(180deg, rgba(15, 23, 42, 0.75) 0%, rgba(15, 23, 42, 0.35) 100%);
        border: 1px solid rgba(56, 189, 248, 0.22);
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        margin-bottom: 1.5rem;
        backdrop-filter: blur(12px);
    }
    .hero-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #38BDF8;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.3);
        margin-bottom: 0.75rem;
    }
    .hero-title {
        font-size: 2.5rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        margin: 0.2rem 0;
        background: linear-gradient(135deg, #FFFFFF 0%, #38BDF8 55%, #A78BFA 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .hero-subtitle {
        color: #94A3B8;
        font-size: 0.98rem;
        max-width: 520px;
        margin: 0.4rem auto 0 auto;
        line-height: 1.55;
    }

    /* Glassmorphic Card Container */
    .glass-card {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 16px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1.2rem;
        backdrop-filter: blur(10px);
    }
    .card-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #38BDF8;
        margin-bottom: 0.35rem;
    }

    /* Input & File Uploader Styling */
    div[data-testid="stTextInput"] input {
        background-color: rgba(7, 11, 20, 0.85) !important;
        border: 1px solid rgba(56, 189, 248, 0.3) !important;
        border-radius: 10px !important;
        color: #F8FAFC !important;
        font-family: 'JetBrains Mono', monospace !important;
    }
    section[data-testid="stFileUploader"] {
        background: rgba(15, 23, 42, 0.55);
        border: 1.5px dashed rgba(56, 189, 248, 0.35);
        border-radius: 16px;
        padding: 1rem;
        transition: border-color 0.25s ease, background 0.25s ease;
    }
    section[data-testid="stFileUploader"]:hover {
        border-color: #38BDF8;
        background: rgba(56, 189, 248, 0.06);
    }

    /* Primary Scan Button */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0284C7 0%, #6366F1 100%) !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.75rem 1.5rem !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        letter-spacing: 0.02em !important;
        color: #FFFFFF !important;
        box-shadow: 0 8px 25px rgba(56, 189, 248, 0.3) !important;
        transition: transform 0.15s ease, box-shadow 0.2s ease !important;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 12px 30px rgba(99, 102, 241, 0.45) !important;
    }

    /* Image Preview Frame with Corner Viewfinder Brackets */
    .preview-frame {
        position: relative;
        border-radius: 16px;
        overflow: hidden;
        border: 1px solid rgba(56, 189, 248, 0.35);
        box-shadow: 0 16px 40px rgba(0, 0, 0, 0.6);
        margin: 1rem 0 1.25rem 0;
        background: #05080F;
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
        background: linear-gradient(180deg, rgba(56,189,248,0) 0%, rgba(56,189,248,0.18) 50%, rgba(56,189,248,0) 100%);
        height: 35%;
        animation: scanline 2.4s linear infinite;
        pointer-events: none;
    }
    @keyframes scanline {
        0% { top: -35%; }
        100% { top: 100%; }
    }

    /* Verdict Result Card */
    .verdict-card {
        border-radius: 18px;
        padding: 1.5rem;
        margin-top: 1.2rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1.25rem;
        backdrop-filter: blur(12px);
    }
    .verdict-ai {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.16) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(248, 113, 113, 0.45);
        box-shadow: 0 12px 35px rgba(239, 68, 68, 0.18);
    }
    .verdict-real {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.16) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(52, 211, 153, 0.45);
        box-shadow: 0 12px 35px rgba(16, 185, 129, 0.18);
    }

    /* Feature Pills Row */
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.75rem;
        margin-top: 1rem;
    }
    .feature-item {
        background: rgba(15, 23, 42, 0.55);
        border: 1px solid rgba(148, 163, 184, 0.14);
        border-radius: 12px;
        padding: 0.85rem;
        text-align: center;
    }
    .feature-item h4 {
        margin: 0.35rem 0 0.2rem 0;
        font-size: 0.85rem;
        color: #F1F5F9;
    }
    .feature-item p {
        margin: 0;
        font-size: 0.75rem;
        color: #94A3B8;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 3. Custom SVG Emblem & Hero Section
HERO_SVG = """
<svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" style="margin-bottom: 6px;">
  <defs>
    <linearGradient id="sfGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#A78BFA"/>
    </linearGradient>
  </defs>
  <polygon points="32,4 56,18 56,46 32,60 8,46 8,18" stroke="url(#sfGrad)" stroke-width="2.5" fill="rgba(56,189,248,0.08)"/>
  <polygon points="32,14 47,23 47,41 32,50 17,41 17,23" stroke="#38BDF8" stroke-width="1.5" stroke-dasharray="4 3" fill="none"/>
  <circle cx="32" cy="32" r="7" fill="url(#sfGrad)"/>
  <line x1="32" y1="4" x2="32" y2="14" stroke="#38BDF8" stroke-width="2"/>
  <line x1="32" y1="50" x2="32" y2="60" stroke="#A78BFA" stroke-width="2"/>
</svg>
"""

st.markdown(
    f"""
    <div class="hero-wrapper">
        {HERO_SVG}
        <div><span class="hero-badge">Multimodal Forensic Engine</span></div>
        <h1 class="hero-title">Spectraforge</h1>
        <p class="hero-subtitle">
            Inspect images for synthetic diffusion patterns, lighting inconsistencies, and generative artifacts using your own Gemini API key.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 4. Schema Definition
class Verdict(BaseModel):
    is_ai_generated: bool
    confidence: int

# 5. BYOK Authentication Card
st.markdown(
    """
    <div class="glass-card">
        <div class="card-label">01 // Session Authentication</div>
        <div style="font-size: 0.88rem; color: #CBD5E1; margin-bottom: 0.4rem;">
            Enter your personal Google Gemini API key. Your key stays strictly in your active browser session and is never stored.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

user_api_key = st.text_input(
    "Gemini API Key",
    type="password",
    placeholder="AIza... or AQ...",
    label_visibility="collapsed",
).strip()

if not user_api_key:
    st.markdown(
        """
        <div class="feature-grid">
            <div class="feature-item">
                <div style="font-size: 1.3rem;">🔒</div>
                <h4>Zero-Storage BYOK</h4>
                <p>Runs directly on your own API quota</p>
            </div>
            <div class="feature-item">
                <div style="font-size: 1.3rem;">🔬</div>
                <h4>Artifact Forensics</h4>
                <p>Detects diffusion &amp; GAN anomalies</p>
            </div>
            <div class="feature-item">
                <div style="font-size: 1.3rem;">⚡</div>
                <h4>Instant Verdict</h4>
                <p>Binary classification &amp; confidence score</p>
            </div>
        </div>
        <p style="text-align:center; margin-top: 1.2rem; font-size: 0.85rem; color: #94A3B8;">
            Need a free key? Generate one in seconds at
            <a href="https://aistudio.google.com/apikey" target="_blank" style="color: #38BDF8; text-decoration: none; font-weight: 600;">
                Google AI Studio &rarr;
            </a>
        </p>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# Initialize Gemini Client with User's Key
if user_api_key.startswith("AQ."):
    client = genai.Client(vertexai=True, api_key=user_api_key)
else:
    client = genai.Client(api_key=user_api_key)

# 6. Media Upload Section
st.markdown(
    """
    <div class="glass-card" style="margin-top: 0.8rem;">
        <div class="card-label">02 // Target Media Upload</div>
        <div style="font-size: 0.88rem; color: #CBD5E1;">
            Drop a high-resolution image below (JPG, PNG, or WEBP) to begin pixel-level forensic reasoning.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Upload image",
    type=["jpg", "jpeg", "png", "webp"],
    label_visibility="collapsed",
)

def image_to_base64(img: Image.Image) -> str:
    buffered = BytesIO()
    img.convert("RGB").save(buffered, format="JPEG", quality=90)
    return base64.b64encode(buffered.getvalue()).decode()

def render_confidence_ring(confidence: int, color: str) -> str:
    radius = 34
    circumference = 2 * 3.14159 * radius
    offset = circumference - (confidence / 100) * circumference
    return f"""
    <svg width="88" height="88" viewBox="0 0 88 88">
        <circle cx="44" cy="44" r="{radius}" stroke="rgba(255,255,255,0.12)" stroke-width="7" fill="none"/>
        <circle cx="44" cy="44" r="{radius}" stroke="{color}" stroke-width="7" fill="none"
                stroke-dasharray="{circumference}" stroke-dashoffset="{offset}"
                stroke-linecap="round" transform="rotate(-90 44 44)"/>
        <text x="44" y="49" text-anchor="middle" fill="#FFFFFF" font-family="JetBrains Mono, monospace"
              font-size="16" font-weight="700">{confidence}%</text>
    </svg>
    """

if uploaded_file is not None:
    image = Image.open(uploaded_file)
    img_b64 = image_to_base64(image)

    # Render image inside sleek scanner viewfinder frame
    st.markdown(
        f"""
        <div class="preview-frame">
            <img src="data:image/jpeg;base64,{img_b64}" alt="Target Media"/>
            <div class="scan-overlay"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Run Forensic Scan", type="primary", use_container_width=True):
        with st.spinner("Analyzing frequency patterns, lighting physics, and synthetic artifacts..."):
            try:
                prompt = (
                    "Analyze this image to determine if it is AI-generated or a real camera photo. "
                    "Do NOT flag an image as AI-generated merely because it has beauty smoothing, "
                    "portrait blur, color filters, or social media compression. Only mark "
                    "is_ai_generated as true if there are genuine synthetic generation artifacts."
                )
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=[image, prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=Verdict,
                        temperature=0.1,
                    ),
                )
                result = Verdict.model_validate_json(response.text)

                if result.is_ai_generated:
                    ring_svg = render_confidence_ring(result.confidence, "#F87171")
                    st.markdown(
                        f"""
                        <div class="verdict-card verdict-ai">
                            <div>
                                <div style="font-family:'JetBrains Mono',monospace; font-size:0.75rem; color:#FCA5A5; letter-spacing:0.08em;">
                                    FORENSIC VERDICT // SYNTHETIC MEDIA DETECTED
                                </div>
                                <div style="font-size:1.55rem; font-weight:700; color:#FEF2F2; margin:0.2rem 0;">
                                    AI-GENERATED
                                </div>
                                <div style="font-size:0.86rem; color:#CBD5E1;">
                                    Structural or textural anomalies consistent with generative synthesis were identified.
                                </div>
                            </div>
                            <div>{ring_svg}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    ring_svg = render_confidence_ring(result.confidence, "#34D399")
                    st.markdown(
                        f"""
                        <div class="verdict-card verdict-real">
                            <div>
                                <div style="font-family:'JetBrains Mono',monospace; font-size:0.75rem; color:#6EE7B7; letter-spacing:0.08em;">
                                    FORENSIC VERDICT // ORGANIC CAPTURE
                                </div>
                                <div style="font-size:1.55rem; font-weight:700; color:#ECFDF5; margin:0.2rem 0;">
                                    NOT AI-GENERATED
                                </div>
                                <div style="font-size:0.86rem; color:#CBD5E1;">
                                    No synthetic generation artifacts detected; consistent with authentic photography.
                                </div>
                            </div>
                            <div>{ring_svg}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            except Exception as e:
                st.error(f"Scan failed — please check that your API key is valid and active. Details: {e}")