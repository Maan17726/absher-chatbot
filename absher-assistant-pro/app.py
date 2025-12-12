from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv
import os
import json

from rag_engine import RAGEngine
from decision_engine import DecisionEngine
from executor import Executor

# ------------------------------------------------------------
# Setup
# ------------------------------------------------------------

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "user_data.json")

app = Flask(__name__, static_folder="static", static_url_path="/static")

# ------------------------------------------------------------
# Initialize Engines
# ------------------------------------------------------------

rag = RAGEngine(docs_root="gov_docs")
rag.load_corpus()

decision_engine = DecisionEngine()
executor = Executor(db_path=DB_PATH)

# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def load_db():
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

# ------------------------------------------------------------
# Frontend
# ------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")

# ------------------------------------------------------------
# API: User Snapshot
# ------------------------------------------------------------

@app.route("/api/me", methods=["GET"])
def api_me():
    try:
        db = load_db()
        u = db["user_profile"]

        unpaid = [v for v in u.get("violations", []) if v.get("status") == "unpaid"]

        alerts = []

        if u.get("passport", {}).get("status") == "expired":
            alerts.append({
                "key": "passport",
                "severity": "danger",
                "title": "جواز السفر منتهي",
                "detail": f"انتهى بتاريخ {u['passport'].get('expiry_gregorian')}"
            })

        if unpaid:
            alerts.append({
                "key": "violations",
                "severity": "warning",
                "title": "مخالفات غير مسددة",
                "detail": f"عددها {len(unpaid)}"
            })

        return jsonify({
            "user": {
                "name": u.get("name"),
                "age": u.get("age")
            },
            "wallet": u.get("wallet", {}),
            "alerts": alerts,
            "counts": {
                "unpaid_violations": len(unpaid),
                "vehicles": len(db.get("vehicles", []))
            }
        })

    except Exception as e:
        return jsonify({
            "error": "Failed to load user snapshot",
            "details": str(e)
        }), 500

# ------------------------------------------------------------
# API: Decision
# ------------------------------------------------------------

@app.route("/api/decision", methods=["POST"])
def api_decision():
    try:
        body = request.json or {}
        question = body.get("question", "").strip()

        if not question:
            return jsonify({"error": "Question is required"}), 400

        rag_results = rag.retrieve(question, top_k=6)
        db = load_db()

        decision = decision_engine.evaluate(
            question=question,
            user_db=db,
            rag_results=rag_results
        )

        return jsonify({"decision": decision.to_dict()})

    except Exception as e:
        return jsonify({
            "error": "Decision engine failed",
            "details": str(e)
        }), 500

# ------------------------------------------------------------
# API: Execute
# ------------------------------------------------------------

@app.route("/api/execute", methods=["POST"])
def api_execute():
    try:
        body = request.json or {}

        action_key = body.get("action_key")
        payload = body.get("payload", {})

        if not action_key:
            return jsonify({"error": "action_key is required"}), 400

        result = executor.execute(action_key, payload)
        return jsonify({"result": result.to_dict()})

    except Exception as e:
        return jsonify({
            "error": "Execution failed",
            "details": str(e)
        }), 500

# ------------------------------------------------------------
# Health
# ------------------------------------------------------------

@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
