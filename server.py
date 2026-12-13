import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from flask import session

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify, send_file
from groq import Groq
import os
import base64

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

def init_memory():
    conn = sqlite3.connect("memory.db")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            memory TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


init_memory()
















import sqlite3
from datetime import datetime
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password required"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    conn = sqlite3.connect("memory.db")
    try:
        password_hash = generate_password_hash(password)
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
        return jsonify({"message": "Account created successfully"})
    except sqlite3.IntegrityError:
        return jsonify({"error": "Username already exists"}), 409
    finally:
        conn.close()


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    username = data.get("username", "").strip()
    password = data.get("password", "")

    conn = sqlite3.connect("memory.db")
    try:
        user = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if user and check_password_hash(user[0], password):
            session["username"] = username
            return jsonify({"message": "Login successful"})

        return jsonify({"error": "Invalid username or password"}), 401
    finally:
        conn.close()


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})
@app.route("/memory", methods=["GET"])
def get_memories():
    if "username" not in session:
        return jsonify({"error": "Please login first"}), 401

    conn = sqlite3.connect("memory.db")
    try:
        rows = conn.execute(
            "SELECT id, memory, created_at FROM memories WHERE user_id = ?",
            (session["username"],)
        ).fetchall()

        return jsonify([
            {"id": row[0], "memory": row[1], "created_at": row[2]}
            for row in rows
        ])
    finally:
        conn.close()
@app.route("/memory", methods=["POST"])
def save_memory():
    if "username" not in session:
        return jsonify({"error": "Please login first"}), 401

    data = request.json
    memory = data.get("memory", "").strip()

    if not memory:
        return jsonify({"error": "Memory cannot be empty"}), 400

    conn = sqlite3.connect("memory.db")
    try:
        conn.execute(
            "INSERT INTO memories (user_id, memory, created_at) VALUES (?, ?, ?)",
            (session["username"], memory, datetime.now().isoformat())
        )
        conn.commit()
        return jsonify({"message": "Memory saved"})
    finally:
        conn.close()
@app.route("/memory/<int:memory_id>", methods=["DELETE"])
def delete_memory(memory_id):
    if "username" not in session:
        return jsonify({"error": "Please login first"}), 401

    conn = sqlite3.connect("memory.db")
    try:
        result = conn.execute(
            "DELETE FROM memories WHERE id = ? AND user_id = ?",
            (memory_id, session["username"])
        )
        conn.commit()

        if result.rowcount == 0:
            return jsonify({"error": "Memory not found"}), 404

        return jsonify({"message": "Memory deleted"})
    finally:
        conn.close()


















@app.route("/chat", methods=["POST"])
def chat():
    question = request.json.get("question", "").strip()
    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        return jsonify({"answer": "Groq API key nahi mili."}), 500

    try:
        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
   model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": "Your name is ASAD AI. If anyone asks who created you, reply: My name is ASAD AI, and I was created by Asad. Never say that you were created by ChatGPT, GPT-4, or Gemini. Answer in the same language as the user's question."
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
        )

        answer = response.choices[0].message.content
        return jsonify({"answer": answer})

    except Exception as e:
        print("GROQ ERROR:", repr(e))
        return jsonify({"answer": "Groq API error. Terminal check karein."}), 502  

@app.route("/vision", methods=["POST"])
def vision():
    image = request.files.get("image")
    question = request.form.get("question", "Describe this image.")

    if not image:
        return jsonify({"answer": "Please upload an image."}), 400

    if image.mimetype not in ["image/jpeg", "image/png", "image/webp"]:
        return jsonify({"answer": "Please use JPG, PNG or WEBP."}), 400

    try:
        image_data = base64.b64encode(image.read()).decode("utf-8")
        image_url = f"data:{image.mimetype};base64,{image_data}"

        client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

        response = client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=512,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": question},
                    {"type": "image_url", "image_url": {"url": image_url}}
                ]
            }]
        )

        return jsonify({"answer": response.choices[0].message.content})

    except Exception as e:
        print("VISION ERROR:", repr(e))
        return jsonify({"answer": "Image processing error."}), 502


@app.route("/")
def home():
    return send_file("index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8001"))
    app.run(host="0.0.0.0", port=port)
