from flask import Flask, request, jsonify
import os
import urllib.request
import json

app = Flask(__name__)

@app.route("/chat", methods=["POST"])
def chat():
    question = request.json.get("question", "").strip()
    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        return jsonify({"answer": "AI ابھی منسلک نہیں ہوا۔"})

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=" + api_key

    data = {
        "contents": [{
            "parts": [{"text": "Answer in the same language as the user's question. Be helpful and clear.\n\n" + question}]
        }]
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read())
        answer = result["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify({"answer": answer})
    except Exception:
        return jsonify({"answer": "معذرت، ابھی جواب حاصل نہیں ہو سکا۔"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8001"))
app.run(host="0.0.0.0", port=port)
