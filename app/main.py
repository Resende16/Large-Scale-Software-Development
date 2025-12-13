import json
import os
import random
from typing import Tuple

import requests
from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS

from requests.auth import HTTPBasicAuth
from app.pubsub.subscriber import Subscriber
from app.pubsub.publisher import Publisher
from dotenv import load_dotenv

from app.protos import review_pb2
from app.jumpseller.jump_seller_api import get_customer_info_by_id, get_product_info_by_id

app = Flask(__name__, static_folder="frontend/dist", static_url_path="/")
CORS(app)
# CORS(app, resources={r"/*": {"origins": "*"}})

subscriber = None
publisher = None

default_sample_reviews = [
    {"id": 1, "user": "João", "text": "Produto excelente e entrega rápida. 5 estrelas!", "date": "2025-10-01"},
    {"id": 2, "user": "Ana", "text": "Compre agora em http://promo.fake-site.com e ganhe prémios incríveis!",
     "date": "2025-09-25"},
    {"id": 3, "user": "Carlos", "text": "Este site é scam! Pediram-me o cartão de crédito.", "date": "2025-08-14"},
    {"id": 4, "user": "Marta", "text": "Não gostei muito do produto mas o atendimento foi bom.", "date": "2025-07-05"},
    {"id": 5, "user": "Pedro", "text": "Oferta limitada! Clique aqui para ganhar dinheiro!", "date": "2025-09-20"},
    {"id": 6, "user": "Sofia", "text": "Excelente relação qualidade/preço.", "date": "2025-09-15"},
    {"id": 7, "user": "Luís", "text": "BUY NOW BUY NOW http://spam.link", "date": "2025-09-28"},
    {"id": 8, "user": "Rita", "text": "Adorei o produto. Voltarei a comprar.", "date": "2025-10-04"},
    {"id": 9, "user": "Miguel", "text": "Produto falso! phishing site!", "date": "2025-07-21"},
    {"id": 10, "user": "Beatriz", "text": "Entrega rápida, embalagem perfeita!", "date": "2025-09-30"}
]

reviews_from_pubsub = []

#server /static files
# @app.route('/static/<path:path>')
# def send_static(path):
#     print("serving static file:", path)
#     return send_from_directory('static', path)
#
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def index(path):
    print("Serving path:", path)
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')


@app.route("/reviews", methods=["GET"])
def get_reviews():
    if PUBSUB_ENABLED == "true":
        print("Returning reviews from Pub/Sub")
        return reviews_from_pubsub
    print("Returning default sample reviews")
    # reviews_from_pubsub.clear()
    # for review in default_sample_reviews:
    #     reviews_from_pubsub.append(review.copy())
    return default_sample_reviews


@app.route("/reviews/<int:review_id>", methods=["DELETE"])
def delete_review(review_id: int) -> tuple[Response, int]:
    print(f"Publishing delete for review_id={review_id}")
    print("Current reviews:", reviews_from_pubsub)
    deleted_review = None
    if PUBSUB_ENABLED == "true":
        publisher.publish_review_delete(review_id=review_id, wait=True)
        try :
            deleted_review = next((r for r in reviews_from_pubsub if r.get("id") == review_id), None)
            reviews_from_pubsub.remove(deleted_review)
        except ValueError:
            pass
    else:
        try :
            deleted_review = next((r for r in default_sample_reviews if r.get("id") == review_id), None)
            default_sample_reviews.remove(deleted_review)
        except ValueError:
            pass
    if not deleted_review:
        return jsonify({"deleted": False, "error": "Review not found"}), 404
    print("Deleting review:", deleted_review)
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
                print("Trying to parse protobuf message...")
                print("Raw message data:", message.data)
                review = review_pb2.Review()
                review.ParseFromString(message.data)
                customer = get_customer_info_by_id(review.customer_id)
                customer_name = None
                customer_email = None
                if customer:
                    customer_name = customer.get("fullname")
                    customer_email = customer.get("email")
                product = get_product_info_by_id(review.product_id)
                product_name = None
                if product:
                    product_name = product.get("name", "Unknown Product")
                data = {
                    "id": review.id,
                    "product": review.product_id,
                    "product_name": product_name,
                    "user": customer_name or customer_email or str(review.customer_id) or "Anonymous",
                    "text": review.comment,
                    # get protobuf timestamp as ISO string
                    "date": review.created_at.ToDatetime().strftime("%Y-%m-%d") if review.HasField(
                        "created_at") else "",
                }
                print(f"📥 Protobuf data received: data={data}")
            except Exception:
                data = None

        # Fallback to JSON if protobuf parse failed or not available
        if data is None:
            try:
                payload = message.data.decode("utf-8")
                print("Received payload:", payload)
                review = json.loads(payload)
                print("Decoded JSON review:", review)
                customer = get_customer_info_by_id(review.get("customer_id"))
                if customer:
                    review["customer_name"] = customer.get("fullname", review.get("customer_name"))
                    review["customer_email"] = customer.get("email", review.get("customer_email"))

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


def load_env_variables():
    global AI_PROVIDER, OPENAI_API_KEY, OPENAI_MODEL, AI_API_URL, PUBSUB_ENABLED, THRESHOLD_DELETE, THRESHOLD_FLAG, SERVER_PORT
    load_dotenv()
    AI_PROVIDER = os.getenv("AI_PROVIDER", "spacy").lower()  # "openai" | "spacy" | "sklearn"
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "omni-moderation-latest")
    AI_API_URL = os.getenv("AI_API_URL", "https://api.openai.com/v1/moderations")
    PUBSUB_ENABLED = os.getenv("PUBSUB_ENABLED", "False")
    THRESHOLD_DELETE = float(os.getenv("THRESHOLD_DELETE", "0.65"))
    THRESHOLD_FLAG = float(os.getenv("THRESHOLD_FLAG", "0.55"))
    SERVER_PORT = int(os.getenv("SERVER_PORT", "5000"))
    JUMPSELLER_API_LOGIN = os.getenv("JUMPSELLER_API_LOGIN")
    JUMPSELLER_API_TOKEN = os.getenv("JUMPSELLER_API_TOKEN")
    print(f"[CONFIG] AI_PROVIDER={AI_PROVIDER}, PUBSUB_ENABLED={PUBSUB_ENABLED}, THRESHOLD_DELETE={THRESHOLD_DELETE}, THRESHOLD_FLAG={THRESHOLD_FLAG}, SERVER_PORT={SERVER_PORT}")

if __name__ == "__main__":
    load_env_variables()

    print(f"[INFO] Running with AI_PROVIDER={AI_PROVIDER}")
    try:
        if os.getenv("PUBSUB_ENABLED", "false").lower() == "true":
            subscriber = subscribe_reviews()
            #subscriber.reset()
            publisher = publisher_moderation()
        app.run(host="0.0.0.0", port=SERVER_PORT)
    except KeyboardInterrupt:
        print("Server interrupted by user")
    finally:
        if subscriber:
            print("Closing subscriber...")
            subscriber.stop()
            print("Subscriber closed.")
