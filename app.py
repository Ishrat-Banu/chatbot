from flask import Flask, render_template, request, jsonify, session
from datetime import timedelta
from groq import Groq
from dotenv import load_dotenv
import os
import uuid

load_dotenv()

app = Flask(__name__)

# Secure keys
app.secret_key = os.getenv("FLASK_SECRET_KEY", "fallback_secret_key")
app.permanent_session_lifetime = timedelta(minutes=60)

# Groq Client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------- CHAT API ----------------
@app.route("/chat", methods=["POST"])
def chat():
    try:
        user_message = request.form["message"]
        chat_id = request.form.get("chat_id", "default")

        if "chats" not in session:
            session["chats"] = {}

        chats = session["chats"]

        if chat_id not in chats:
            chats[chat_id] = []

        chats[chat_id].append({"role": "user", "content": user_message})

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=chats[chat_id],
            max_tokens=300
        )

        bot_reply = response.choices[0].message.content.strip()

        chats[chat_id].append({"role": "assistant", "content": bot_reply})

        session["chats"] = chats

        return jsonify({"reply": bot_reply})

    except Exception as e:
        return jsonify({"error": str(e)})


# ---------------- ACTIVE CHAT LIST (PIN SUPPORT) ----------------
@app.route("/get_chats")
def get_chats():
    chats = session.get("chats", {})
    pinned = session.get("pinned", [])

    titles = []

    # Pinned chats first
    for chat_id in pinned:
        if chat_id in chats:
            msgs = chats[chat_id]
            title = msgs[0]["content"][:25] + "..." if msgs else "Pinned Chat"
            titles.append({"id": chat_id, "title": "📌 " + title})

    # Other chats next
    for chat_id, messages in chats.items():
        if chat_id not in pinned:
            title = messages[0]["content"][:25] + "..." if messages else "New Chat"
            titles.append({"id": chat_id, "title": title})

    return jsonify(titles)


# ---------------- PIN CHAT ----------------
@app.route("/pin_chat", methods=["POST"])
def pin_chat():
    chat_id = request.form["chat_id"]

    if "pinned" not in session:
        session["pinned"] = []

    pinned = session["pinned"]

    if chat_id not in pinned:
        pinned.append(chat_id)

    session["pinned"] = pinned
    return jsonify({"success": True})


# ---------------- UNPIN CHAT ----------------
@app.route("/unpin_chat", methods=["POST"])
def unpin_chat():
    chat_id = request.form["chat_id"]

    pinned = session.get("pinned", [])

    if chat_id in pinned:
        pinned.remove(chat_id)

    session["pinned"] = pinned
    return jsonify({"success": True})


# ---------------- ARCHIVED CHAT LIST ----------------
@app.route("/get_archived")
def get_archived():
    archived = session.get("archived", {})
    titles = []

    for chat_id, messages in archived.items():
        title = messages[0]["content"][:25] + "..." if messages else "Archived Chat"
        titles.append({"id": chat_id, "title": title})

    return jsonify(titles)


# ---------------- GET SINGLE CHAT ----------------
@app.route("/get_chat/<chat_id>")
def get_chat(chat_id):
    chats = session.get("chats", {})
    archived = session.get("archived", {})

    if chat_id in chats:
        return jsonify(chats[chat_id])
    elif chat_id in archived:
        return jsonify(archived[chat_id])
    else:
        return jsonify([])


# ---------------- NEW CHAT ----------------
@app.route("/new_chat")
def new_chat():
    if "chats" not in session:
        session["chats"] = {}

    new_id = str(uuid.uuid4())
    session["chats"][new_id] = []

    return jsonify({"chat_id": new_id})


# ---------------- RENAME CHAT ----------------
@app.route("/rename_chat", methods=["POST"])
def rename_chat():
    try:
        chat_id = request.form["chat_id"]
        new_title = request.form["title"]

        chats = session.get("chats", {})
        archived = session.get("archived", {})

        if chat_id in chats and chats[chat_id]:
            chats[chat_id][0]["content"] = new_title
        elif chat_id in archived and archived[chat_id]:
            archived[chat_id][0]["content"] = new_title

        session["chats"] = chats
        session["archived"] = archived

        return jsonify({"success": True})

    except Exception as e:
        return jsonify({"error": str(e)})


# ---------------- ARCHIVE CHAT ----------------
@app.route("/archive_chat", methods=["POST"])
def archive_chat():
    try:
        chat_id = request.form["chat_id"]

        if "archived" not in session:
            session["archived"] = {}

        chats = session.get("chats", {})
        archived = session["archived"]
        pinned = session.get("pinned", [])

        # Move chat
        if chat_id in chats:
            archived[chat_id] = chats.pop(chat_id)

        # Remove pin if pinned
        if chat_id in pinned:
            pinned.remove(chat_id)

        session["chats"] = chats
        session["archived"] = archived
        session["pinned"] = pinned

        return jsonify({"success": True})

    except Exception as e:
        return jsonify({"error": str(e)})


# ---------------- RESTORE ARCHIVED CHAT ----------------
@app.route("/restore_chat", methods=["POST"])
def restore_chat():
    try:
        chat_id = request.form["chat_id"]

        if "archived" not in session:
            session["archived"] = {}

        archived = session["archived"]
        chats = session.get("chats", {})

        if chat_id in archived:
            chats[chat_id] = archived.pop(chat_id)

        session["chats"] = chats
        session["archived"] = archived

        return jsonify({"success": True})

    except Exception as e:
        return jsonify({"error": str(e)})


# ---------------- DELETE CHAT ----------------
@app.route("/delete_chat", methods=["POST"])
def delete_chat():
    try:
        chat_id = request.form["chat_id"]

        chats = session.get("chats", {})
        archived = session.get("archived", {})
        pinned = session.get("pinned", [])

        if chat_id in chats:
            chats.pop(chat_id)

        if chat_id in archived:
            archived.pop(chat_id)

        if chat_id in pinned:
            pinned.remove(chat_id)

        session["chats"] = chats
        session["archived"] = archived
        session["pinned"] = pinned

        return jsonify({"success": True})

    except Exception as e:
        return jsonify({"error": str(e)})


# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)