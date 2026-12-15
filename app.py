import base64
import html
import re
from io import BytesIO
from typing import List, Literal

import numpy as np
import streamlit as st
from PIL import ExifTags, Image, ImageChops, ImageFilter, ImageOps
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

# ---------------------------------------------------------------------------
# 1. Page config & session state
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Spectraforge | AI & Deepfake Forensics", page_icon="✦", layout="centered")

FREE_TIER_MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]

for key, default in {"page": "auth", "api_key": "", "active_model": FREE_TIER_MODELS[0]}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def get_gemini_client(key: str):
    return genai.Client(api_key=key.strip().strip('"').strip("'"))


# ---------------------------------------------------------------------------
# 2. Theme (unchanged look, plus a few new classes for evidence + badges)
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500;6..72,600&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
.stApp{background-color:#131210;background-image:radial-gradient(circle at 18% 12%,rgba(217,119,87,.16),transparent 46%),radial-gradient(circle at 85% 22%,rgba(224,159,125,.11),transparent 44%),radial-gradient(circle at 50% 90%,rgba(180,83,56,.10),transparent 50%),linear-gradient(rgba(255,248,240,.02) 1px,transparent 1px),linear-gradient(90deg,rgba(255,248,240,.02) 1px,transparent 1px);background-size:100% 100%,100% 100%,100% 100%,42px 42px,42px 42px;font-family:'Inter',sans-serif;color:#F4EFEA;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu,footer{visibility:hidden;}
@keyframes smoothEnter{0%{opacity:0;transform:translateY(12px);}100%{opacity:1;transform:translateY(0);}}
.block-container{animation:smoothEnter .42s cubic-bezier(.22,1,.36,1);}
.brand-header{display:flex;align-items:center;gap:1.2rem;padding:1.4rem 1.55rem;border-radius:20px;background:linear-gradient(135deg,rgba(33,30,27,.92),rgba(24,22,20,.82));border:1px solid rgba(217,119,87,.32);box-shadow:0 20px 45px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,244,232,.08);margin-bottom:1.4rem;backdrop-filter:blur(14px);}
.brand-text-col{display:flex;flex-direction:column;text-align:left;}
.brand-title-row{display:flex;align-items:center;gap:.7rem;flex-wrap:wrap;}
.brand-title{font-family:'Newsreader',Georgia,serif;font-size:2.3rem;font-weight:600;letter-spacing:-.02em;margin:0;line-height:1.08;background:linear-gradient(90deg,#F4EFEA,#E8A587 48%,#D97757);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.brand-pill{padding:3px 10px;border-radius:999px;font-family:'JetBrains Mono',monospace;font-size:.68rem;letter-spacing:.06em;text-transform:uppercase;color:#F2B8A2;background:rgba(217,119,87,.16);border:1px solid rgba(217,119,87,.38);}
.brand-subtitle{color:#B8AFA6;font-size:.92rem;margin:.4rem 0 0 0;line-height:1.48;}
.glass-card{background:rgba(29,27,24,.82);border:1px solid rgba(217,119,87,.24);border-radius:16px;padding:1.2rem 1.4rem;margin-bottom:.95rem;backdrop-filter:blur(12px);}
.card-label{font-family:'JetBrains Mono',monospace;font-size:.74rem;font-weight:600;text-transform:uppercase;letter-spacing:.08em;color:#E08A6B;margin-bottom:.35rem;}
.session-bar{display:flex;align-items:center;justify-content:space-between;padding:.68rem 1.1rem;border-radius:12px;background:rgba(217,119,87,.12);border:1px solid rgba(217,119,87,.34);margin-bottom:1rem;font-size:.84rem;color:#EDE6DF;}
.status-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#4ADE80;box-shadow:0 0 8px #4ADE80;margin-right:8px;}
div[data-testid="stTextInput"] input{background-color:rgba(18,16,15,.95)!important;border:1px solid rgba(217,119,87,.4)!important;border-radius:12px!important;color:#FAF6F2!important;font-family:'JetBrains Mono',monospace!important;}
div[data-testid="stTextInput"] input:focus{border-color:#D97757!important;box-shadow:0 0 0 1px #D97757!important;}
section[data-testid="stFileUploader"]{background:rgba(29,27,24,.65);border:1.5px dashed rgba(217,119,87,.45);border-radius:16px;padding:1rem;transition:all .25s ease;}
section[data-testid="stFileUploader"]:hover{border-color:#E8A587;background:rgba(217,119,87,.08);}
div.stButton>button[kind="primary"]{background:linear-gradient(135deg,#D97757,#C25E3E)!important;border:1px solid rgba(255,226,210,.25)!important;border-radius:12px!important;padding:.75rem 1.5rem!important;font-weight:600!important;font-size:1rem!important;color:#FFFBF7!important;box-shadow:0 8px 24px rgba(217,119,87,.35)!important;transition:transform .15s ease,box-shadow .2s ease!important;}
div.stButton>button[kind="primary"]:hover{transform:translateY(-1px)!important;box-shadow:0 12px 30px rgba(217,119,87,.5)!important;}
div.stButton>button[kind="secondary"]{background:rgba(33,30,27,.9)!important;border:1px solid rgba(217,119,87,.38)!important;border-radius:10px!important;color:#E5DDD5!important;font-size:.82rem!important;}
div.stButton>button[kind="secondary"]:hover{border-color:#E8A587!important;color:#FFF!important;}
.preview-frame{position:relative;border-radius:16px;overflow:hidden;border:1px solid rgba(217,119,87,.45);box-shadow:0 16px 40px rgba(0,0,0,.65);margin:1rem 0 1.25rem 0;background:#0D0C0B;}
.preview-frame img{width:100%;display:block;max-height:460px;object-fit:contain;}
.scan-overlay{position:absolute;inset:0;background:linear-gradient(180deg,rgba(217,119,87,0),rgba(217,119,87,.24) 50%,rgba(232,165,135,0));height:35%;animation:scanline 2.4s linear infinite;pointer-events:none;}
@keyframes scanline{0%{top:-35%;}100%{top:100%;}}
.verdict-card{border-radius:18px;padding:1.45rem;margin-top:1.2rem;display:flex;align-items:center;justify-content:space-between;gap:1.25rem;backdrop-filter:blur(12px);animation:smoothEnter .4s ease-out;}
.verdict-ai{background:linear-gradient(135deg,rgba(220,38,38,.20),rgba(29,27,24,.94));border:1px solid rgba(248,113,113,.55);box-shadow:0 12px 35px rgba(220,38,38,.22);}
.verdict-real{background:linear-gradient(135deg,rgba(16,185,129,.18),rgba(29,27,24,.94));border:1px solid rgba(52,211,153,.5);box-shadow:0 12px 35px rgba(16,185,129,.18);}
.verdict-unsure{background:linear-gradient(135deg,rgba(234,179,8,.16),rgba(29,27,24,.94));border:1px solid rgba(250,204,21,.5);box-shadow:0 12px 35px rgba(234,179,8,.15);}
.breakdown-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:.75rem;margin-top:.9rem;}
.breakdown-box{background:rgba(29,27,24,.85);border:1px solid rgba(217,119,87,.24);border-radius:12px;padding:.9rem 1rem;}
.breakdown-title{font-family:'JetBrains Mono',monospace;font-size:.7rem;text-transform:uppercase;letter-spacing:.06em;color:#E8A587;margin-bottom:.3rem;}
.breakdown-text{font-size:.82rem;color:#EDE6DF;line-height:1.42;}
.ev-row{display:flex;gap:.6rem;align-items:flex-start;padding:.55rem 0;border-bottom:1px solid rgba(217,119,87,.14);font-size:.82rem;color:#EDE6DF;line-height:1.4;}
.ev-row:last-child{border-bottom:none;}
.badge{flex-shrink:0;font-family:'JetBrains Mono',monospace;font-size:.62rem;text-transform:uppercase;letter-spacing:.05em;padding:2px 8px;border-radius:999px;border:1px solid;}
.b-ai{color:#FCA5A5;border-color:rgba(248,113,113,.55);background:rgba(220,38,38,.14);}
.b-real{color:#6EE7B7;border-color:rgba(52,211,153,.5);background:rgba(16,185,129,.12);}
.b-meta{color:#FDE68A;border-color:rgba(250,204,21,.5);background:rgba(234,179,8,.12);}
.feature-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:.75rem;margin-top:1rem;}
.feature-item{background:rgba(29,27,24,.75);border:1px solid rgba(217,119,87,.22);border-radius:12px;padding:.95rem;text-align:left;}
.feature-item h4{margin:.35rem 0 .2rem 0;font-size:.86rem;color:#FAF6F2;}
.feature-item p{margin:0;font-size:.75rem;color:#B8AFA6;}
</style>
""",
    unsafe_allow_html=True,
)

DEEPFAKE_LOGO_SVG = (
    '<svg width="68" height="68" viewBox="0 0 68 68" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">'
    '<defs><linearGradient id="claudeGrad" x1="4" y1="4" x2="64" y2="64" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#F2B8A2"/><stop offset="50%" stop-color="#D97757"/><stop offset="100%" stop-color="#9A3412"/>'
    '</linearGradient></defs>'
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
    f'<div class="brand-header">{DEEPFAKE_LOGO_SVG}<div class="brand-text-col"><div class="brand-title-row">'
    f'<h1 class="brand-title">Spectraforge</h1><span class="brand-pill">Deepfake &amp; AI Forensics</span></div>'
    f'<p class="brand-subtitle">Ensemble forensic analysis: provenance metadata, signal-level checks, and multi-pass vision reasoning.</p>'
    f'</div></div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# 3. Schemas
# ---------------------------------------------------------------------------
class Evidence(BaseModel):
    category: Literal["lighting", "texture", "anatomy", "edges", "background", "text", "other"]
    observation: str = Field(description="One concrete, visible observation. Do not invent details you cannot see.")
    direction: Literal["ai", "real"] = Field(description="Does this observation point toward AI/manipulation or a genuine capture?")
    severity: Literal["strong", "moderate", "weak"] = Field(
        description="strong = hard to explain by a real camera/compression; weak = could easily be innocent."
    )


class ForensicPass(BaseModel):
    scene_summary: str = Field(description="What the image shows, including whether a human face is present.")
    evidence: List[Evidence] = Field(description="3 to 8 items. Only include things actually visible in the image.")
    face_swap_check: str = Field(
        description="If a face is present: compare face vs neck/ears/hairline for skin-tone, sharpness, grain and lighting "
        "mismatch, and check the face boundary for blending halos. If no face, say 'no face present'."
    )
    ai_probability: int = Field(
        description="0-100 probability that the image is AI-generated or face-manipulated. 50 means genuinely undecided. "
        "Use values near 50 when evidence is weak or conflicting; reserve <10 or >90 for strong, convergent evidence."
    )


BASE_RULES = (
    "You are a senior digital image forensics examiner separating genuine camera photographs from AI-generated images "
    "(Flux, Midjourney, Imagen, GPT-image, DALL-E, Stable Diffusion, Sora frames) and deepfake face-swaps/edits.\n\n"
    "CALIBRATION RULES:\n"
    "1. Never treat these as evidence of AI on their own: smartphone HDR, portrait-mode blur, beauty/skin-smoothing filters, "
    "low-light noise, motion blur, WhatsApp/Instagram/screenshot recompression, low resolution, stripped EXIF.\n"
    "2. Strong AI evidence: mismatched eye catchlights or pupil shapes; melted/asymmetric ears, glasses, jewelry, teeth; "
    "extra/fused fingers; garbled text or logos; impossible fabric folds or hair-to-skin merging; shadows that contradict "
    "each other; repeating textures; overly uniform 'plastic' skin with no pores AND no sensor grain; halo/blend seams around a face; "
    "face sharpness or color mismatch against the neck and body.\n"
    "3. Strong REAL evidence: coherent, physically consistent lighting; natural irregular skin pores and blemishes; "
    "legible incidental text; messy, unposed real-world detail; consistent grain across face and background.\n"
    "4. Report ONLY what you can actually see. If you are unsure, say so and keep ai_probability near 50. "
    "A wrong confident answer is worse than an uncertain one.\n"
    "5. You are also given automated signal hints. They are weak, noisy heuristics. Never base your verdict on them alone."
)

PASS_STYLES = {
    "neutral": "Weigh evidence for and against AI generation evenly.",
    "prosecutor": (
        "Adopt a skeptical stance: actively hunt for generative artifacts or manipulation seams. "
        "But list only artifacts that are genuinely present; if you find none, state that and score low."
    ),
    "defender": (
        "Adopt the opposite stance: actively look for evidence that this is a genuine, unedited camera capture "
        "(consistent grain, natural imperfections, physical plausibility). "
        "But if you notice real generative artifacts, you must report them and score high."
    ),
}

# ---------------------------------------------------------------------------
# 4. Local forensic signals
# ---------------------------------------------------------------------------
AI_META_TOKENS = [
    b"trainedalgorithmicmedia", b"midjourney", b"stable diffusion", b"comfyui", b"automatic1111",
    b"dall-e", b"dall\xc2\xb7e", b"adobe firefly", b"made with google ai", b"synthid",
]
AI_PNG_KEYS = {"parameters", "prompt", "workflow", "sd-metadata", "invokeai_metadata", "dream", "negative prompt"}
CAMERA_EXIF_TAGS = {"Make", "Model", "Software", "DateTimeOriginal", "LensModel", "ISOSpeedRatings", "ExposureTime", "FNumber"}


def metadata_forensics(img: Image.Image, raw: bytes) -> dict:
    """Provenance checks. Only explicit AI markers count as hard evidence; missing EXIF proves nothing."""
    hard, notes = [], []
    lower = raw[:4_000_000].lower()
    for tok in AI_META_TOKENS:
        if tok in lower:
            hard.append(f"Embedded marker: '{tok.decode(errors='ignore')}'")
    if b"c2pa" in lower or b"jumb" in lower:
        notes.append("Content Credentials (C2PA) manifest present - verify it with a C2PA tool; it can come from AI tools or real cameras.")
    for k, v in (img.info or {}).items():
        if str(k).lower() in AI_PNG_KEYS:
            hard.append(f"PNG text chunk '{k}' typical of image generators")
    cam = {}
    try:
        for tag_id, value in img.getexif().items():
            name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if name in CAMERA_EXIF_TAGS:
                cam[name] = str(value)[:60]
    except Exception:
        pass
    sw = cam.get("Software", "").lower()
    if any(t in sw for t in ("diffusion", "midjourney", "dall", "firefly", "comfy")):
        hard.append(f"EXIF Software tag: {cam['Software']}")
    if cam.get("Make") and cam.get("Model"):
        notes.append(f"Camera EXIF present ({cam['Make']} {cam['Model']}); easy to forge, so only weak support for authenticity.")
    if cam.get("Software") and not hard:
        notes.append(f"EXIF Software: {cam['Software']} (editing software is not proof of AI).")
    w, h = img.size
    if w == h and w in (512, 768, 1024, 1536, 2048):
        notes.append(f"Square {w}x{h} - a common generator output size (weak hint).")
    elif w % 64 == 0 and h % 64 == 0 and max(w, h) >= 768:
        notes.append(f"Both dimensions divisible by 64 ({w}x{h}) - common in diffusion output (weak hint).")
    return {"hard_ai": hard, "notes": notes, "exif": cam}


def signal_forensics(img: Image.Image, is_jpeg: bool) -> dict:
    """Cheap pixel-level hints: noise residual, high-frequency spectrum, and ELA. Hints only, never decisive."""
    out = {}
    try:
        gray = ImageOps.grayscale(img)
        gray.thumbnail((1024, 1024))
        arr = np.asarray(gray, dtype=np.float32)
        resid = arr - np.asarray(gray.filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32)
        out["noise_resid_std"] = float(resid.std())

        s = min(arr.shape)
        c = arr[(arr.shape[0] - s) // 2:(arr.shape[0] + s) // 2, (arr.shape[1] - s) // 2:(arr.shape[1] + s) // 2]
        win = np.outer(np.hanning(s), np.hanning(s))
        mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2((c - c.mean()) * win))))
        yy, xx = np.indices(mag.shape)
        rr = np.hypot(yy - s / 2, xx - s / 2) / (s / 2)
        hf = mag[(rr > 0.55) & (rr < 1.0)]
        out["hf_energy_ratio"] = float(hf.mean() / (mag[rr < 0.25].mean() + 1e-6))
        out["spectral_peak_ratio"] = float(np.percentile(hf, 99.9) / (np.median(hf) + 1e-6))

        if is_jpeg:
            buf = BytesIO()
            img.convert("RGB").save(buf, "JPEG", quality=90)
            buf.seek(0)
            ela = np.asarray(ImageChops.difference(img.convert("RGB"), Image.open(buf)).convert("L"), dtype=np.float32)
            out["ela_mean"] = float(ela.mean())
            out["ela_p99"] = float(np.percentile(ela, 99))
    except Exception:
        pass
    return out


def hints_to_text(meta: dict, sig: dict, img: Image.Image, raw: bytes) -> str:
    parts = [f"Resolution={img.width}x{img.height}", f"Format={img.format or 'UNKNOWN'}", f"SizeKB={len(raw)//1024}"]
    if meta["hard_ai"]:
        parts.append("EXPLICIT_AI_METADATA=" + "; ".join(meta["hard_ai"]))
    parts += meta["notes"]
    if sig:
        parts.append("SignalHints(" + ", ".join(f"{k}={v:.2f}" for k, v in sig.items()) + ") "
                     "[very low noise_resid_std (<1.2) with high resolution can mean synthetic smoothness OR heavy denoise; "
                     "spectral_peak_ratio is high when periodic upsampling artifacts exist; unreliable after resizing/compression]")
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# 5. Image helpers
# ---------------------------------------------------------------------------
def to_jpeg_bytes(img: Image.Image, quality: int = 95) -> bytes:
    buf = BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def make_detail_crops(img: Image.Image) -> List[bytes]:
    """Native-resolution tiles (center + four quadrants) so texture artifacts are not lost to downscaling."""
    w, h = img.size
    if min(w, h) < 600:
        return []
    cw, ch = min(w, 1024), min(h, 1024)
    boxes = [
        ((w - cw) // 2, (h - ch) // 2),
        (0, 0), (w - cw, 0), (0, h - ch), (w - cw, h - ch),
    ]
    return [to_jpeg_bytes(img.crop((x, y, x + cw, y + ch))) for x, y in boxes[:5]]


def preview_b64(img: Image.Image) -> str:
    p = img.convert("RGB")
    p.thumbnail((1024, 1024))
    return base64.b64encode(to_jpeg_bytes(p, 85)).decode()


# ---------------------------------------------------------------------------
# 6. Gemini analysis (multi-pass with model fallback)
# ---------------------------------------------------------------------------
def run_pass(client, models: List[str], parts: list, style: str, hints: str):
    prompt = (
        f"Forensic examination task. Stance: {PASS_STYLES[style]}\n"
        f"Automated hints: {hints}\n"
        "The first image is the full photograph. Any further images are native-resolution detail crops of the same photo "
        "(center and corners) - inspect skin, hair, fabric, edges and text in them closely.\n"
        "Fill in the evidence list first, then the face-swap check, then give ai_probability."
    )
    last = None
    for m in models:
        for _ in range(2):  # one retry for transient/JSON errors
            try:
                resp = client.models.generate_content(
                    model=m,
                    contents=parts + [prompt],
                    config=types.GenerateContentConfig(
                        system_instruction=BASE_RULES,
                        response_mime_type="application/json",
                        response_schema=ForensicPass,
                        temperature=0.2,
                        media_resolution="MEDIA_RESOLUTION_HIGH",
                    ),
                )
                return ForensicPass.model_validate_json(resp.text), m
            except Exception as e:
                last = e
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                    break  # quota hit: move to next model
    raise last


def aggregate(passes: List[ForensicPass], meta: dict):
    probs = [p.ai_probability for p in passes]
    mean = sum(probs) / len(probs)
    spread = max(probs) - min(probs)
    if spread > 40:  # passes disagree: pull toward undecided
        mean = 50 + (mean - 50) * 0.6
    if meta["hard_ai"]:
        mean = max(mean, 97.0)
    return round(mean), spread


def verdict_band(p: int, spread: int, hard: bool):
    if hard or p >= 70:
        return "ai"
    if p <= 30 and spread <= 40:
        return "real"
    return "unsure"


def render_ring(value: int, color: str, label: str) -> str:
    r = 34
    circ = 2 * 3.14159 * r
    off = circ - (value / 100) * circ
    return (
        f'<div style="text-align:center"><svg width="88" height="88" viewBox="0 0 88 88">'
        f'<circle cx="44" cy="44" r="{r}" stroke="rgba(255,255,255,0.12)" stroke-width="7" fill="none"/>'
        f'<circle cx="44" cy="44" r="{r}" stroke="{color}" stroke-width="7" fill="none" stroke-dasharray="{circ}" '
        f'stroke-dashoffset="{off}" stroke-linecap="round" transform="rotate(-90 44 44)"/>'
        f'<text x="44" y="49" text-anchor="middle" fill="#FFFFFF" font-family="JetBrains Mono, monospace" font-size="16" font-weight="700">{value}%</text>'
        f'</svg><div style="font-family:\'JetBrains Mono\',monospace;font-size:.62rem;color:#B8AFA6;letter-spacing:.06em">{label}</div></div>'
    )


def esc(s) -> str:
    return html.escape(str(s))


# ---------------------------------------------------------------------------
# PAGE 1: AUTH
# ---------------------------------------------------------------------------
if st.session_state.page == "auth":
    st.markdown(
        '<div class="glass-card"><div class="card-label">Step 1 of 2 // API Key Authentication</div>'
        '<div style="font-size:.92rem;color:#E5DDD5;line-height:1.55;">Enter your personal Google Gemini API key from Google AI Studio. '
        'It stays in your browser session memory only and is never stored.</div></div>',
        unsafe_allow_html=True,
    )
    key_input = st.text_input("Gemini API Key", type="password", placeholder="Paste your Gemini API Key",
                              label_visibility="collapsed").strip().strip('"').strip("'")
    if st.button("Authenticate & Enter Studio ->", type="primary", use_container_width=True):
        if not key_input:
            st.warning("Please paste your Gemini API key before continuing.")
        elif not (key_input.startswith("AQ.") or key_input.startswith("AIza")):
            st.error("Invalid key format. Paste a valid Gemini API key from Google AI Studio.")
        elif len(key_input) < 25:
            st.error("That API key looks incomplete. Please copy the entire key.")
        else:
            st.session_state.api_key = key_input
            st.session_state.page = "scanner"
            st.rerun()

    st.markdown(
        '<div class="feature-grid">'
        '<div class="feature-item"><div style="font-size:1.25rem;">🧾</div><h4>Provenance Check</h4><p>AI metadata, C2PA &amp; PNG prompt chunks</p></div>'
        '<div class="feature-item"><div style="font-size:1.25rem;">🔬</div><h4>3-Pass Ensemble</h4><p>Neutral, skeptic &amp; defender analysis + detail crops</p></div>'
        '<div class="feature-item"><div style="font-size:1.25rem;">🎯</div><h4>Calibrated Score</h4><p>Says "inconclusive" instead of guessing</p></div>'
        '</div>'
        '<p style="margin-top:1.15rem;font-size:.85rem;color:#B8AFA6;">Need a free API key? '
        '<a href="https://aistudio.google.com/apikey" target="_blank" style="color:#E08A6B;text-decoration:none;font-weight:600;">Google AI Studio &rarr;</a></p>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# PAGE 2: SCANNER
# ---------------------------------------------------------------------------
elif st.session_state.page == "scanner":
    k = st.session_state.api_key
    col_status, col_btn = st.columns([3.5, 1.3])
    with col_status:
        st.markdown(
            f'<div class="session-bar"><div><span class="status-dot"></span><strong>Authenticated Session</strong> &nbsp;|&nbsp; '
            f'<span style="font-family:\'JetBrains Mono\',monospace;font-size:.78rem;color:#F2B8A2;">{esc(k[:6])}••••{esc(k[-4:])}</span></div></div>',
            unsafe_allow_html=True,
        )
    with col_btn:
        if st.button("<- Change Key", type="secondary", use_container_width=True):
            st.session_state.api_key = ""
            st.session_state.page = "auth"
            st.rerun()

    st.markdown(
        '<div class="glass-card"><div class="card-label">Step 2 of 2 // Media Forensic Inspection</div>'
        '<div style="font-size:.9rem;color:#E5DDD5;">Upload the <b>original, highest-quality file</b> you have (JPG, PNG, WEBP). '
        'Screenshots and re-shared copies destroy forensic traces and lower accuracy.</div></div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([2, 1.3])
    with c1:
        st.session_state.active_model = st.selectbox(
            "Forensic Engine Model", FREE_TIER_MODELS,
            index=FREE_TIER_MODELS.index(st.session_state.active_model),
            help="Falls back across the other models automatically on quota errors.",
        )
    with c2:
        thorough = st.toggle("Thorough mode (3 passes)", value=True,
                             help="Runs neutral, skeptic and defender passes with detail crops. Uses 3 API calls.")

    uploaded = st.file_uploader("Upload image", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")

    if uploaded is not None:
        raw = uploaded.getvalue()
        mime = uploaded.type or "image/jpeg"
        try:
            img = Image.open(BytesIO(raw))
            img.load()
        except Exception as e:
            st.error(f"Could not read that image: {e}")
            st.stop()
        fmt = (img.format or "").upper()
        img_up = ImageOps.exif_transpose(img)

        st.markdown(
            f'<div class="preview-frame"><img src="data:image/jpeg;base64,{preview_b64(img_up)}" alt="Target Media"/>'
            f'<div class="scan-overlay"></div></div>',
            unsafe_allow_html=True,
        )

        if st.button("Run Forensic Scan", type="primary", use_container_width=True):
            try:
                client = get_gemini_client(k)
                prog = st.progress(0, text="Reading provenance metadata and signal hints...")
                meta = metadata_forensics(img, raw)
                sig = signal_forensics(img_up, is_jpeg=(fmt == "JPEG"))
                hints = hints_to_text(meta, sig, img, raw)

                full_part = types.Part.from_bytes(data=raw, mime_type=mime)
                crop_parts = [types.Part.from_bytes(data=c, mime_type="image/jpeg") for c in make_detail_crops(img_up)]
                styles = ["neutral", "prosecutor", "defender"] if thorough else ["neutral"]
                preferred = st.session_state.active_model
                models = [preferred] + [m for m in FREE_TIER_MODELS if m != preferred]

                passes, used = [], []
                for i, style in enumerate(styles):
                    prog.progress(int((i + 0.3) / len(styles) * 90) + 5, text=f"Forensic pass {i+1}/{len(styles)} ({style})...")
                    parts = [full_part] + (crop_parts if thorough else [])
                    p, m = run_pass(client, models, parts, style, hints)
                    passes.append(p)
                    used.append(m)
                prog.progress(100, text="Aggregating evidence...")

                prob, spread = aggregate(passes, meta)
                band = verdict_band(prob, spread, bool(meta["hard_ai"]))
                prog.empty()

                if band == "ai":
                    cls, color, title, tag = "verdict-ai", "#F87171", "LIKELY AI-GENERATED / MANIPULATED", "#FCA5A5"
                elif band == "real":
                    cls, color, title, tag = "verdict-real", "#34D399", "LIKELY AUTHENTIC CAPTURE", "#6EE7B7"
                else:
                    cls, color, title, tag = "verdict-unsure", "#FACC15", "INCONCLUSIVE", "#FDE68A"

                if meta["hard_ai"]:
                    summary = "Explicit generator provenance found in the file metadata: " + "; ".join(meta["hard_ai"])
                elif band == "unsure":
                    summary = ("Evidence is mixed or the analysis passes disagreed. Try the original file, a higher-resolution "
                               "version, or a second opinion from a dedicated detector.")
                else:
                    summary = passes[0].scene_summary

                st.markdown(
                    f'<div class="verdict-card {cls}"><div>'
                    f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:.75rem;color:{tag};letter-spacing:.08em;">'
                    f'FORENSIC VERDICT // {len(passes)}-PASS ENSEMBLE ({esc(used[0])})</div>'
                    f'<div style="font-size:1.4rem;font-weight:700;color:#FFF;margin:.2rem 0;">{title}</div>'
                    f'<div style="font-size:.86rem;color:#EDE6DF;">{esc(summary)}</div></div>'
                    f'<div>{render_ring(prob, color, "AI PROBABILITY")}</div></div>',
                    unsafe_allow_html=True,
                )

                if len(passes) > 1:
                    st.caption("Per-pass AI probability: " + "  |  ".join(
                        f"{s}: {p.ai_probability}%" for s, p in zip(styles, passes)) + f"  (spread {spread})")

                # Evidence list, de-duplicated and sorted by severity
                order = {"strong": 0, "moderate": 1, "weak": 2}
                seen, rows = set(), []
                for p in passes:
                    for ev in p.evidence:
                        sig_key = (ev.category, ev.observation.lower()[:60])
                        if sig_key in seen:
                            continue
                        seen.add(sig_key)
                        rows.append(ev)
                rows.sort(key=lambda e: (order[e.severity], e.direction))

                ev_html = "".join(
                    f'<div class="ev-row"><span class="badge {"b-ai" if e.direction=="ai" else "b-real"}">'
                    f'{"AI" if e.direction=="ai" else "REAL"} · {esc(e.severity)}</span>'
                    f'<span><b style="color:#E8A587">{esc(e.category)}:</b> {esc(e.observation)}</span></div>'
                    for e in rows[:14]
                )
                for note in meta["hard_ai"] + meta["notes"]:
                    ev_html += (f'<div class="ev-row"><span class="badge b-meta">META</span><span>{esc(note)}</span></div>')

                st.markdown(
                    f'<div class="glass-card" style="margin-top:1rem"><div class="card-label">Evidence Ledger</div>{ev_html}</div>',
                    unsafe_allow_html=True,
                )

                faces = [p.face_swap_check for p in passes if "no face" not in p.face_swap_check.lower()]
                sig_txt = ", ".join(f"{a}={b:.2f}" for a, b in sig.items()) or "unavailable"
                st.markdown(
                    f'<div class="breakdown-grid">'
                    f'<div class="breakdown-box"><div class="breakdown-title">🎭 Face-Swap Check</div>'
                    f'<div class="breakdown-text">{esc(faces[0]) if faces else "No face detected."}</div></div>'
                    f'<div class="breakdown-box"><div class="breakdown-title">📡 Signal Hints (weak)</div>'
                    f'<div class="breakdown-text" style="font-family:JetBrains Mono,monospace;font-size:.72rem;">{esc(sig_txt)}</div></div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.caption("No detector is perfect. Treat this as decision support, not proof - especially for heavily "
                           "compressed, screenshotted or lightly edited images.")
            except Exception as e:
                st.error(f"Scan failed: {e}")