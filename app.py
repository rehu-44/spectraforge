import os
import streamlit as st
from PIL import Image
from pydantic import BaseModel
from google import genai
from google.genai import types

# 1. Page Setup
st.set_page_config(page_title="Spectraforge", layout="centered")

# 2. Google Login Gate
if not st.user.is_logged_in:
    st.title("Spectraforge")
    st.subheader("AI-Generated Media Detector")
    st.write("Sign in with your Google account to verify whether images are AI-generated or authentic.")
    if st.button("Sign in with Google", type="primary", use_container_width=True):
        st.login()
    st.stop()

# 3. Top User Bar (Shown after login)
col1, col2 = st.columns([4, 1])
with col1:
    st.caption(f"Signed in as **{st.user.name}** ({st.user.email})")
with col2:
    if st.button("Log out"):
        st.logout()

st.title("Spectraforge")
st.caption("Upload an image to check whether it is AI-generated or authentic.")

# 4. Binary Verdict Schema & Gemini Client
class Verdict(BaseModel):
    is_ai_generated: bool
    confidence: int

api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
if not api_key:
    st.error("Missing GEMINI_API_KEY in Streamlit Secrets.")
    st.stop()

# Automatically support both Vertex AI Express keys (AQ.) and AI Studio keys (AIza)
if api_key.startswith("AQ."):
    client = genai.Client(vertexai=True, api_key=api_key)
    model_name = "gemini-2.5-flash"
else:
    client = genai.Client(api_key=api_key)
    model_name = "gemini-2.5-flash"

# 5. Image Uploader & Scanner
uploaded_file = st.file_uploader("Choose an image (JPG, PNG, WEBP)", type=["jpg", "jpeg", "png", "webp"])

if uploaded_file is not None:
    image = Image.open(uploaded_file)
    st.image(image, caption="Uploaded Media", use_container_width=True)

    if st.button("Scan Image", type="primary", use_container_width=True):
        with st.spinner("Scanning image..."):
            prompt = (
                "Analyze this image to determine if it is AI-generated or a real camera photo. "
                "Do NOT flag an image as AI-generated merely because it has beauty smoothing, "
                "portrait blur, color filters, or social media compression. Only mark "
                "is_ai_generated as true if there are genuine synthetic generation artifacts."
            )
            response = client.models.generate_content(
                model=model_name,
                contents=[image, prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=Verdict,
                    temperature=0.1,
                ),
            )
            result = Verdict.model_validate_json(response.text)

            if result.is_ai_generated:
                st.error(f"**AI-GENERATED** (Confidence: {result.confidence}%)")
            else:
                st.success(f"**NOT AI-GENERATED** (Confidence: {result.confidence}%)")