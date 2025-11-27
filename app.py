import json
import os
import random
import requests
from flask import Flask, jsonify, request, send_from_directory
from requests.auth import HTTPBasicAuth
from subscriber import Subscriber
from publisher import Publisher

from protos import review_pb2

app = Flask(__name__, static_folder="src", static_url_path="/")

AI_PROVIDER = os.getenv("AI_PROVIDER", "spacy").lower()  # "openai" | "spacy" | "sklearn"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "omni-moderation-latest")
AI_API_URL = os.getenv("AI_API_URL", "https://api.openai.com/v1/moderations")

JUMPSELLER_API_LOGIN = os.getenv("JUMPSELLER_API_LOGIN")
JUMPSELLER_API_TOKEN = os.getenv("JUMPSELLER_API_TOKEN")
API_URL = "https://api.jumpseller.com/v1/products/reviews.json"

THRESHOLD_DELETE = float(os.getenv("THRESHOLD_DELETE", "0.65"))
THRESHOLD_FLAG = float(os.getenv("THRESHOLD_FLAG", "0.55"))

SERVER_PORT = int(os.getenv("SERVER_PORT", "5000"))

subscriber = None
publisher = None

default_sample_reviews = [
    {"id": 1, "user": "John", "text": "Excellent product and fast delivery. Highly recommend!", "date": "2025-10-01"},
    {"id": 2, "user": "Anna", "text": "Buy now at http://cheapbuy.com and win prizes!", "date": "2025-09-25"},
    {"id": 3, "user": "Carlos", "text": "WARNING this site is a scam! They asked for my card!", "date": "2025-08-14"},
    {"id": 4, "user": "Peter", "text": "Great service and excellent customer support.", "date": "2025-09-10"},
    {"id": 5, "user": "BotSpam", "text": "BUY NOW BUY NOW http://spam.link", "date": "2025-09-22"},
    {"id": 6, "user": "Mary", "text": "Product is okay, does what it promises.", "date": "2025-07-30"},
    {"id": 7, "user": "Sophie", "text": "Click here to win a free iPhone!", "date": "2025-09-12"},
    {"id": 8, "user": "Michael", "text": "All good, I will buy again.", "date": "2025-10-04"},
]

reviews_from_pubsub = []


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/reviews", methods=["GET"])
def get_reviews():
    # direct fallback if no credentials
    if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
        return jsonify(sample_reviews()), 200
    try:
        resp = requests.get(API_URL, auth=HTTPBasicAuth(JUMPSELLER_API_LOGIN, JUMPSELLER_API_TOKEN), timeout=10)
        if resp.status_code != 200:
            return jsonify(sample_reviews()), 200
        data = resp.json()
        reviews = []
        for item in data if isinstance(data, list) else data.get("reviews", []):
            r = item.get("review", {})
            reviews.append({
                "id": r.get("id", random.randint(1000, 9999)),
                "user": r.get("customer_email", "Anonymous"),
                "text": r.get("review", ""),
                "date": (r.get("date") or "")[:10],
            })
        return jsonify(reviews), 200
    except Exception as e:
        print("Error /reviews:", e)
        return jsonify(sample_reviews()), 200


@app.route("/reviews/<int:review_id>", methods=["DELETE"])
def delete_review(review_id: int) -> bool:
    print(f"Publishing delete for review_id={review_id}")
    if publisher:
        publisher.publish_review(review_id=review_id, status="auto_delete", wait=True)
    reviews_from_pubsub.remove(next(r for r in reviews_from_pubsub if r["id"] == review_id))
    return jsonify({"deleted": True}), 200


def call_openai_moderation(text: str) -> dict:
    if not OPENAI_API_KEY:
        return {"label": "unknown", "score": 0.0, "raw": {"error": "no_key"}}
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": OPENAI_MODEL, "input": text}
    try:
        r = requests.post(AI_API_URL, headers=headers, json=payload, timeout=10)
        if r.status_code != 200:
            return {"label": "unknown", "score": 0.0, "raw": {"error": r.text}}
        data = r.json()
        cat_scores = data.get("results", [{}])[0].get("category_scores", {})
        score = max(cat_scores.values()) if cat_scores else 0.0
        label = "malicious" if score >= THRESHOLD_FLAG else "safe"
        return {"label": label, "score": score, "raw": data}
    except Exception as e:
        print("[OpenAI] Error:", e)
        return {"label": "unknown", "score": 0.0, "raw": {"error": str(e)}}


def call_spacy_moderation(text: str) -> dict:
    import spacy
    nlp = spacy.load("en_core_web_sm")
    doc = nlp(text)
    has_link = any(tok.like_url for tok in doc)
    bad_kw = any(tok.text.lower() in ["phishing", "scam", "password", "buy", "click", "free", "promo"] for tok in doc)
    spammy = len([t for t in doc if t.is_upper]) / (len(doc) + 1)
    score = min(1.0, (0.4 if has_link else 0) + (0.3 if bad_kw else 0) + spammy)
    label = "malicious" if score >= THRESHOLD_FLAG else "safe"
    return {"label": label, "score": score, "raw": {"has_link": has_link, "bad_kw": bad_kw, "spammy": spammy}}


def call_sklearn_moderation(text: str) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB

    spam_examples = [
        "buy now", "free money", "click here", "limited offer", "win a prize", "http://spam.link",
        "get rich fast", "earn cash quickly", "visit site", "exclusive deal"
    ]
    ham_examples = [
        "great product", "thank you for your review", "fast shipping", "good quality", "excellent service",
        "very satisfied", "recommended", "works as expected", "arrived on time", "good packaging"
    ]

    X_train = spam_examples + ham_examples
    y_train = [1] * len(spam_examples) + [0] * len(ham_examples)

    vectorizer = TfidfVectorizer()
    X_vec = vectorizer.fit_transform(X_train)
    model = MultinomialNB().fit(X_vec, y_train)

    X_test = vectorizer.transform([text])
    spam_prob = model.predict_proba(X_test)[0][1]
    has_link = "http" in text.lower()
    bad_kw = any(k in text.lower() for k in ["phishing", "password", "credit card"])
    score = min(1.0, spam_prob + (0.2 if has_link else 0) + (0.2 if bad_kw else 0))
    label = "malicious" if score >= THRESHOLD_FLAG else "safe"
    return {"label": label, "score": score, "raw": {"spam_prob": spam_prob, "has_link": has_link, "bad_kw": bad_kw}}


def call_ai_moderation(text: str) -> dict:
    if AI_PROVIDER == "openai":
        return call_openai_moderation(text)
    elif AI_PROVIDER == "spacy":
        return call_spacy_moderation(text)
    elif AI_PROVIDER == "sklearn":
        return call_sklearn_moderation(text)
    else:
        return {"label": "unknown", "score": 0.0, "raw": {"error": "invalid_provider"}}


def decide_action(ai: dict) -> dict:
    score = ai.get("score", 0)
    if score >= THRESHOLD_DELETE:
        return {"final": "auto_delete", "ai_score": score}
    elif score >= THRESHOLD_FLAG:
        return {"final": "flag", "ai_score": score}
    return {"final": "safe", "ai_score": score}


def sample_reviews():
    if subscriber:
        subscriber.reset()  # TODO: just for testing, remove in production
        return reviews_from_pubsub
    return default_sample_reviews


@app.route("/ai/moderate", methods=["POST"])
def ai_moderate():
    data = request.get_json(force=True)
    text = data.get("text", "")
    ai = call_ai_moderation(text)
    decision = decide_action(ai)
    return jsonify({"ai": ai, "decision": decision}), 200


@app.route("/ai/ping", methods=["GET"])
def ai_ping():
    return jsonify({"provider": AI_PROVIDER}), 200


def sub_callback(message):
    try:
        # Try to parse Protocol Buffers Review if available
        data = None
        if review_pb2 is not None:
            try:
                review = review_pb2.Review()
                review.ParseFromString(message.data)
                data = {
                    "id": review.id,
                    "user": review.customer_email or review.customer_name or "Anonymous",
                    "text": review.comment,
                    "date": (review.created or "")[:10],
                }
                print(f"📥 Protobuf message received: id={data['id']} review={review}")
            except Exception:
                data = None

        # Fallback to JSON if protobuf parse failed or not available
        if data is None:
            try:
                payload = message.data.decode("utf-8")
                print("Received payload:", payload)
                review = json.loads(payload)
                print("Decoded JSON review:", review)
                data = {
                    "id": review.get("id"),
                    "user": review.get("customer_email") or review.get("customer_name") or "Anonymous",
                    "text": review.get("comment", ""),
                    "date": review.get("created_at", "")[:10],
                }
                print(data)
                print(f"📥 JSON message received: id={data['id']} review={review}")
            except Exception as e:
                print("Error decoding incoming message:", e)
                data = {"id": None, "text": ""}

        reviews_from_pubsub.append(data)

        # text = data.get("text", "")
        # ai = call_ai_moderation(text)
        # decision = decide_action(ai)
        # print(f"🤖 AI Decision: {decision['final']} (score: {decision['ai_score']})")
        #
        # if publisher:
        #     # keep existing Publisher contract (publish_review) unchanged
        #     publisher.publish_review(review_id=data.get("id"), status=decision["final"], wait=True)
        #     print(f"📤 Published moderation result for review id={data.get('id')}")
    except Exception as e:
        print("Error processing message:", e)
    finally:
        try:
            message.ack()
            print("Message acked")
        except Exception as e:
            print("Error acking message:", e)


def subscribe_reviews():
    try:
        PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "meic07t3")
        TOPIC_ID = os.getenv("PUBSUB_TOPIC_ID", "new_review_topic")
        SUBSCRIPTION_ID = os.getenv("PUBSUB_SUBSCRIPTION_ID", "new_review_sub")
        subscriber = Subscriber(PROJECT_ID, TOPIC_ID, SUBSCRIPTION_ID)
        print("🚀 Starting subscriber...")
        subscriber.start(callback=sub_callback, blocking=False)
        print("Subscriber started.")
        return subscriber
    except Exception as e:
        print("Error starting subscriber:", e)
        return None


def publisher_moderation():
    try:
        PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "meic07t3")
        TOPIC_ID = os.getenv("PUBSUB_TOPIC_ID", "review_moderation_topic")

        publisher = Publisher(PROJECT_ID, TOPIC_ID)
        print("🚀 Starting publisher...")
        return publisher
    except Exception as e:
        print("Error starting publisher:", e)
        return None


if __name__ == "__main__":
    print(f"[INFO] Running with AI_PROVIDER={AI_PROVIDER}")
    try:
        if os.getenv("PUBSUB_ENABLED", "false").lower() == "true":
            subscriber = subscribe_reviews()
            subscriber.reset()
            publisher = publisher_moderation()
        app.run(host="0.0.0.0", port=SERVER_PORT)
    except KeyboardInterrupt:
        print("Server interrupted by user")
    finally:
        if subscriber:
            print("Closing subscriber...")
            subscriber.stop()
            print("Subscriber closed.")
