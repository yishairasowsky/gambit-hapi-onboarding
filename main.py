import uuid
from flask import Flask, request, jsonify, send_from_directory

import bball_client
from harness import TradeHarness

app = Flask(__name__, static_folder="static")
sessions: dict[str, TradeHarness] = {}

# Load team + player cache at startup
bball_client.load_cache()


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.post("/chat")
def chat():
    body = request.get_json()
    msg = body.get("message", "").strip()
    sid = body.get("session_id") or str(uuid.uuid4())

    if sid not in sessions:
        sessions[sid] = TradeHarness()

    result = sessions[sid].run_turn(msg)
    return jsonify({"session_id": sid, **result})
