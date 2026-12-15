import os
import streamlit as st
from PIL import Image
from pydantic import BaseModel
from google import genai
from google.genai import types

class Verdict(BaseModel):
    is_ai_generated: bool
    confidence: int

st.set_page_config(page_title="Spectraforge", layout="centered")
st.title("Spectraforge")
st.caption("Upload an image to check whether it is AI-generated or authentic.")

api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
if not api_key:
    st.error("Missing GEMINI_API_KEY in Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=api_key)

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
                st.error(f"**AI-GENERATED** (Confidence: {result.confidence}%)")
            else:
                st.success(f"**NOT AI-GENERATED** (Confidence: {result.confidence}%)")