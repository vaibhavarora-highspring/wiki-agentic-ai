import os
import json
import time
import subprocess
import wikipedia
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# ================== PATHS ==================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
CSV_PATH = os.path.join(DATA_DIR, "output.csv")

# ================== ENV ==================
load_dotenv(os.path.join(BASE_DIR, ".env"))
API_KEY = os.getenv("GEMINI_API_KEY")

print("🔑 API KEY LOADED:", bool(API_KEY))
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not found")

# ================== GEMINI ==================
from google import genai

MODELS_TO_TRY = [
    "gemini-1.5-flash-latest",
    "gemini-1.5-flash-8b-latest",
    "gemini-1.5-pro-latest",
    "gemini-2.5-flash-lite",
]

MODEL_NAME = MODELS_TO_TRY[0]
client = genai.Client(api_key=API_KEY)

print("🤖 Using model:", MODEL_NAME)

# ================== APP ==================
app = Flask(__name__)
CORS(app)

# ================== DISAMBIGUATION HINTS ==================
COMPANY_HINTS = {
    "apple": "Apple Inc.",
    "amazon": "Amazon.com",
    "meta": "Meta Platforms",
    "facebook": "Meta Platforms",
    "google": "Google LLC",
    "microsoft": "Microsoft Corporation",
    "tesla": "Tesla, Inc.",
    "netflix": "Netflix, Inc.",
    "adobe": "Adobe Inc.",
    "oracle": "Oracle Corporation",
    "salesforce": "Salesforce, Inc.",
    "twitter": "Twitter, Inc.",
    "uber": "Uber Technologies",
    "airbnb": "Airbnb, Inc.",
    "zoom": "Zoom Video Communications",
}

# ================== HELPERS ==================

def load_companies():
    path = os.path.join(DATA_DIR, "companies.csv")
    with open(path) as f:
        return [line.strip() for line in f.readlines()[1:] if line.strip()]


def get_wikipedia_text(company):
    """Get Wikipedia text with smart disambiguation"""
    try:
        wikipedia.set_lang("en")
        
        # Use hint if available
        search_query = COMPANY_HINTS.get(company.lower(), company)
        
        results = wikipedia.search(search_query)
        if not results:
            return None, None

        # Try to find company page (avoid disambiguation pages)
        for title in results[:10]:
            try:
                # Skip disambiguation pages
                if "(disambiguation)" in title.lower():
                    continue
                
                page = wikipedia.page(title, auto_suggest=False)
                content = page.content.lower()
                
                # Check if it's actually a company page
                company_indicators = [
                    "company", "corporation", "inc.", "llc", "limited",
                    "founded", "headquarters", "ceo", "revenue", "industry"
                ]
                
                # If searching for a known ambiguous name, be more strict
                if company.lower() in COMPANY_HINTS:
                    if any(indicator in content[:1000] for indicator in company_indicators):
                        print(f"📄 Wikipedia page used: {page.title}")
                        return page.title, page.content
                else:
                    # For other companies, accept first result
                    print(f"📄 Wikipedia page used: {page.title}")
                    return page.title, page.content
                    
            except Exception:
                continue

    except Exception as e:
        print("⚠️ Wikipedia failed:", e)

    return None, None


def clean_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()
    return text


def extract_llm(company, wiki_text, attributes, max_retries=2):
    attr_block = "\n".join(f"- {a}" for a in attributes)

    prompt = f"""
Extract ONLY the following attributes for the COMPANY "{company}" from the text.

IMPORTANT: This should be about the COMPANY/CORPORATION, not other meanings.

Attributes:
{attr_block}

Rules:
- Use "Not Available" if not explicitly stated
- Description must be 1 concise sentence about the company
- Return ONLY valid JSON
- No markdown
- No explanation

Wikipedia text:
\"\"\"
{wiki_text[:12000]}
\"\"\"
"""

    for attempt in range(max_retries):
        for model in MODELS_TO_TRY:
            try:
                print(f"🔄 Try {attempt+1}/{max_retries} | Model: {model}")
                
                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )
                cleaned = clean_json(response.text)
                result = json.loads(cleaned)
                
                print(f"✅ Success with {model}")
                return result

            except Exception as e:
                error_msg = str(e)
                
                if "RESOURCE_EXHAUSTED" in error_msg or "429" in error_msg:
                    print(f"⚠️ {model} quota hit, trying next...")
                    time.sleep(2)
                    continue
                
                if "404" in error_msg or "not found" in error_msg.lower():
                    print(f"⚠️ {model} not available, trying next...")
                    continue
                
                if "json" in error_msg.lower():
                    print(f"⚠️ JSON error with {model}, trying next...")
                    time.sleep(1)
                    continue
                
                print(f"❌ Error with {model}: {str(e)[:200]}")
                
                if model == MODELS_TO_TRY[-1] and attempt == max_retries - 1:
                    return {"error": "All models failed"}
                
                time.sleep(1)
                break

    return {"error": "Max retries exceeded"}


def save_to_csv(results, attributes):
    if not results:
        return

    headers = ["Company"] + attributes

    with open(CSV_PATH, "w", encoding="utf-8") as f:
        f.write(",".join(headers) + "\n")

        for company, data in results.items():
            if isinstance(data, dict) and "error" in data:
                print(f"⚠️ Skipping {company} from CSV (extraction failed)")
                continue
                
            row = [company]
            for attr in attributes:
                value = data.get(attr, "Not Available")
                value = str(value).replace('"', '""')
                row.append(value)
            f.write(",".join(f'"{x}"' for x in row) + "\n")

    print("💾 CSV written:", CSV_PATH)

# ================== ROUTES ==================

@app.route("/extract", methods=["POST"])
def extract():
    try:
        body = request.json or {}

        mode = body.get("mode")
        attributes = body.get("attributes", [])
        company = (body.get("company") or "").strip()

        if mode == "single" and not company:
            return jsonify({"error": "Company name required"}), 400

        if not attributes:
            return jsonify({"error": "Select at least one attribute"}), 400

        companies = [company] if mode == "single" else load_companies()
        results = {}
        successful = 0

        for comp in companies:
            print("🧠 Extracting:", comp)

            title, wiki = get_wikipedia_text(comp)
            if not wiki:
                results[comp] = {"error": "Wikipedia not found"}
                continue

            data = extract_llm(title, wiki, attributes)
            results[comp] = data
            
            if "error" not in data:
                successful += 1

            time.sleep(1)

        save_to_csv(results, attributes)

        # Build graph
        print("🔨 Building graph...")
        subprocess.run(["python", os.path.join(BACKEND_DIR, "build_graph.py")])

        return jsonify({
            "results": results,
            "_meta": {
                "model": MODEL_NAME,
                "total": len(companies),
                "successful": successful,
                "failed": len(companies) - successful
            }
        })
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/company_graph.html")
def serve_graph():
    return send_from_directory(BACKEND_DIR, "company_graph.html")


@app.route("/lib/<path:filename>")
def serve_lib(filename):
    return send_from_directory(BACKEND_DIR, filename)


if __name__ == "__main__":
    print("🚀 Starting server...")
    app.run(debug=False, host='127.0.0.1', port=5000)