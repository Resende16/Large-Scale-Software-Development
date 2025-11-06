# python
import os
from flask import Flask, request, jsonify, abort
import requests
from requests.auth import HTTPBasicAuth

app = Flask(__name__, static_folder='src', static_url_path='')

JUMPSELLER_API_LOGIN = os.getenv("JUMPSELLER_API_LOGIN")
JUMPSELLER_API_TOKEN = os.getenv("JUMPSELLER_API_TOKEN")
API_URL = "https://api.jumpseller.com/v1/products/reviews.json"

if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
    raise RuntimeError("Defina as variáveis de ambiente JUMPSELLER_API_LOGIN e JUMPSELLER_API_TOKEN")


@app.route("/", methods=["GET"])
def index():
    print("Serving index.html")
    # Retorna `src/index.html`
    try:
        file = app.send_static_file('index.html')
        return file
    except Exception as e:
        print(f"Error serving index.html: {e}")
        abort(500)


@app.route("/reviews", methods=["GET"])
def reviews():
    if os.getenv("GET_REVIEWS_DISABLED") == "true":
        return jsonify({"error": "Obtaining reviews is disabled"}), 403

    params = request.args.to_dict()
    try:
        resp = requests.get(API_URL, params=params, auth=HTTPBasicAuth(JUMPSELLER_API_LOGIN, JUMPSELLER_API_TOKEN),
                            timeout=10)
    except requests.RequestException as e:
        return jsonify({"error": "Erro na requisição externa", "details": str(e)}), 502

    try:
        data = []
        # Extract only relevant fields from each review.
        for review in resp.json():
            # Only include unread reviews
            if review["review"]["status"] == "unread":
                data.append({
                    "id": review["review"]["id"],
                    "user": review["review"]["customer_email"],
                    "text": review["review"]["review"],
                    "date": review["review"]["date"]
                })

    except ValueError:
        return jsonify(
            {"error": "Resposta inválida do Jumpseller", "status_code": resp.status_code, "body": resp.text}), 502

    if resp.status_code >= 400:
        return jsonify({"error": "API Jumpseller retornou erro", "status_code": resp.status_code,
                        "response": data}), resp.status_code

    return jsonify(data)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
