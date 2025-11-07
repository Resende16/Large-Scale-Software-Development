import os
from flask import Flask, request, jsonify, abort
import requests
import time
import random
from requests.auth import HTTPBasicAuth
import json
from typing import Dict

AI_MOCK = os.getenv("AI_MOCK", "false").lower() == "true"

app = Flask(__name__, static_folder='src', static_url_path='')

JUMPSELLER_API_LOGIN = os.getenv("JUMPSELLER_API_LOGIN")
JUMPSELLER_API_TOKEN = os.getenv("JUMPSELLER_API_TOKEN")
API_URL = "https://api.jumpseller.com/v1/products/reviews.json"

if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
    print("[WARNING] Sem credenciais Jumpseller: /reviews pode falhar;")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "omni-moderation-latest")  
AI_API_URL = os.getenv("AI_API_URL", "https://api.openai.com/v1/moderations")

AUTO_DELETE_ENABLED = os.getenv("AUTO_DELETE_ENABLED", "false").lower() == "true"
THRESHOLD_DELETE = float(os.getenv("THRESHOLD_DELETE", "0.85"))
THRESHOLD_FLAG = float(os.getenv("THRESHOLD_FLAG", "0.55"))

# Retry/backoff config
MAX_ATTEMPTS = int(os.getenv("AI_MAX_ATTEMPTS", "5"))
BASE_BACKOFF = float(os.getenv("AI_BASE_BACKOFF", "0.5"))


@app.route("/", methods=["GET"])
def index():
    print("Serving index.html")
    
    try:
        file = app.send_static_file('index.html')
        return file
    except Exception as e:
        print(f"Error serving index.html: {e}")
        abort(500)


@app.route("/reviews", methods=["GET"])
def reviews():
    if os.getenv("GET_REVIEWS_DISABLED") == "true":
        return jsonify([]), 200

    if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
        return jsonify([]), 200

    params = request.args.to_dict()
    try:
        resp = requests.get(
            API_URL,
            params=params,
            auth=HTTPBasicAuth(JUMPSELLER_API_LOGIN, JUMPSELLER_API_TOKEN),
            timeout=10
        )
    except requests.RequestException as e:
        print("[/reviews] request error:", e)
        return jsonify([]), 200

    if resp.status_code >= 400:
        print("[/reviews] upstream status", resp.status_code, resp.text[:200])
        return jsonify([]), 200

    try:
        upstream = resp.json()
    except ValueError:
        print("[/reviews] invalid JSON from upstream")
        return jsonify([]), 200

    out = []
    try:
        for item in upstream if isinstance(upstream, list) else (upstream.get("reviews") or []):
            r = item.get("review", {})
            if r.get("status") == "unread":
                out.append({
                    "id": r.get("id"),
                    "user": r.get("customer_email") or "Anónimo",
                    "text": r.get("review") or "",
                    "date": (r.get("date") or "")[:10]
                })
    except Exception as e:
        print("[/reviews] normalize error:", e)
        return jsonify([]), 200

    return jsonify(out), 200


def call_ai_moderation(text: str) -> dict:
    if AI_MOCK:
        import re
        has_link = bool(re.search(r'https?://', text, re.I))
        bad = any(w in text.lower() for w in ["phishing", "scam", "password", "credit card", "click here", "buy now"])
        score = 0.9 if (has_link and bad) else (0.65 if has_link else 0.05)
        label = "malicious" if score >= 0.55 else "safe"
        return {"label": label, "score": score, "raw": {"mock": True}}

    if not OPENAI_API_KEY:
        return {"label": "unknown", "score": 0.0, "raw": {"reason": "no_api_key"}}

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {"model": OPENAI_MODEL, "input": text}

    attempt = 0
    while attempt < MAX_ATTEMPTS:
        try:
            attempt += 1
            r = requests.post(AI_API_URL, headers=headers, json=payload, timeout=10)
            print(f"[AI] attempt={attempt} status={r.status_code}")
            if r.status_code == 200:
                data = r.json()
                results = data.get("results") or []
                if results:
                    cat_scores = results[0].get("category_scores") or {}
                    agg_score = max(cat_scores.values()) if cat_scores else 0.0
                    label = "malicious" if agg_score >= 0.55 else "safe"
                    return {"label": label, "score": float(agg_score), "raw": data}
                else:
                    return {"label": "unknown", "score": 0.0, "raw": data}

            if r.status_code in (429, 503, 500):
                retry_after = r.headers.get("Retry-After")
                if retry_after:
                    try:
                        wait = float(retry_after)
                    except:
                        wait = BASE_BACKOFF * (2 ** (attempt - 1))
                else:
                    wait = BASE_BACKOFF * (2 ** (attempt - 1))
                    wait = wait * (0.8 + random.random() * 0.4)  
                print(f"[AI] throttled (status={r.status_code}), sleeping {wait:.2f}s (attempt {attempt})")
                time.sleep(wait)
                continue

            if 400 <= r.status_code < 500:
                print("[AI] client error", r.status_code, r.text[:500])
                return {"label": "unknown", "score": 0.0, "raw": {"status": r.status_code, "text": r.text}}

            print("[AI] server error", r.status_code, r.text[:500])
            time.sleep(BASE_BACKOFF * (2 ** (attempt - 1)))
            continue

        except requests.RequestException as e:
            print(f"[AI] request exception: {e} (attempt {attempt})")
            time.sleep(BASE_BACKOFF * (2 ** (attempt - 1)))

    print("[AI] exhausted attempts, falling back to mock/fallback")
    import re
    has_link = bool(re.search(r'https?://', text, re.I))
    score = 0.7 if has_link else 0.05
    label = "malicious" if score >= 0.55 else "safe"
    return {"label": label, "score": score, "raw": {"error": "exhausted_attempts"}}



@app.route("/ai/ping", methods=["GET"])
def ai_ping():
    if AI_MOCK:
        return jsonify({"ok": True, "mock": True})
    if not OPENAI_API_KEY:
        return jsonify({"ok": False, "error": "no_api_key"}), 400
    try:
        r = requests.post(AI_API_URL, headers={
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json"
        }, json={"model": OPENAI_MODEL, "input": "ping"}, timeout=5)
        return jsonify({"ok": r.status_code == 200, "status": r.status_code, "text": r.text[:500]})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500



def decide_action(local: Dict, ai: Dict) -> Dict:

    ai_score = ai.get("score", 0.0)
    ai_label = ai.get("label", "unknown")

    auto_delete = ai_score >= THRESHOLD_DELETE or (local.get("malicious") and ai_score >= THRESHOLD_FLAG)
    if auto_delete:
        return {"final": "auto_delete", "ai_score": ai_score, "ai_label": ai_label}

    if ai_score >= THRESHOLD_FLAG or local.get("spam") or local.get("malicious"):
        return {"final": "flag", "ai_score": ai_score, "ai_label": ai_label}

    return {"final": "safe", "ai_score": ai_score, "ai_label": ai_label}


@app.route("/ai/moderate", methods=["POST"])
def ai_moderate():

    body = request.get_json(force=True, silent=True) or {}
    text = (body.get("text") or "").strip()
    local = body.get("local") or {}

    if not text:
        return jsonify({"error": "Missing text"}), 400

    ai = call_ai_moderation(text)
    decision = decide_action(local, ai)


    if decision["final"] == "auto_delete" and AUTO_DELETE_ENABLED:
        pass

    return jsonify({
        "id": body.get("id"),
        "ai": ai,
        "decision": decision
    })



if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
