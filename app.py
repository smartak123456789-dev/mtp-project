import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")

if not API_KEY:
    raise ValueError("❌ GOOGLE_API_KEY is missing in .env file")

# Configure Gemini
genai.configure(api_key=API_KEY)

# Test API key and model before starting the server
try:
    model_test = genai.GenerativeModel(MODEL)
    test_resp = model_test.generate_content("Hello! Just testing the Gemini connection.")
    print("✅ Gemini API connection successful!")
    print(f"📌 Using model: {MODEL}")
except Exception as e:
    raise RuntimeError(f"❌ Gemini API test failed: {e}")



app = Flask(__name__)

@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": MODEL})

def build_prompt(title, proposal_chunk):
    return f"""
You are an expert research proposal reviewer.

TITLE:
{title}

PROPOSAL CHUNK:
{proposal_chunk}

INSTRUCTIONS:
1. Write a section titled SUMMARY with exactly 3-5 sentences.
2. Write a section titled STRENGTHS with at least 5 bullet points.
3. Write a section titled WEAKNESSES with at least 5 bullet points.
4. Write a section titled SUGGESTIONS with exactly 6 numbered, actionable recommendations.

FORMAT RULES:
- Each section title must be in ALL CAPS (e.g., SUMMARY).
- Separate each section with a blank line.
- Bullet points start with a dash (-).
- Numbered suggestions start with "1." and continue sequentially.
- DO NOT skip any section.
- Keep language concise and professional.
"""

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.json or {}
    title = data.get("title", "").strip()
    proposal = data.get("proposal", "").strip()

    if not proposal:
        return jsonify({"error": "Proposal text is required"}), 400

    try:
        model = genai.GenerativeModel(MODEL)
    except Exception as e:
        return jsonify({"error": "Model initialization failed", "detail": str(e)}), 500

    chunks = [proposal[i:i+3000] for i in range(0, len(proposal), 3000)]
    all_responses = []

    for idx, chunk in enumerate(chunks, start=1):
        prompt = build_prompt(title, chunk)
        try:
            resp = model.generate_content(prompt)
            text = getattr(resp, "text", str(resp))
            all_responses.append(text)
        except Exception as e:
            return jsonify({"error": f"Gemini request failed at chunk {idx}", "detail": str(e)}), 500

    return jsonify({"analysis": "\n\n".join(all_responses)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)), debug=True)
