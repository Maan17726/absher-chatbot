from flask import Flask, render_template, request, jsonify, send_file
import requests
import os
import json
from dotenv import load_dotenv

# استيراد الأنظمة المتقدمة
from voice_engine import speech_to_text, text_to_speech
from workflow_generator import generate_workflow
from transparency_engine import get_transparency_info
from ai_engine import detect_service, build_ai_prompt

load_dotenv()

app = Flask(__name__)

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
API_URL = "https://api.deepseek.com/chat/completions"

# تحميل بيانات الخدمات
with open("services_data/services.json", "r", encoding="utf-8") as f:
    SERVICES = json.load(f)


@app.route("/")
def index():
    return render_template("index.html")


# ------------------------------------------------------
# 📌 1) الدردشة الأساسية (نفس كودك + إضافة ربط الخدمات)
# ------------------------------------------------------
@app.route("/api/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")

    # محاولة ربط السؤال بخدمة
    matched_service = detect_service(user_message, SERVICES)

    # بناء Prompt ذكي
    prompt = build_ai_prompt(matched_service, user_message)

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_message}
        ]
    }

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }

    response = requests.post(API_URL, json=payload, headers=headers)
    data = response.json()

    reply = data["choices"][0]["message"]["content"]
    return jsonify({"reply": reply, "service": matched_service})


# ------------------------------------------------------
# 📌 2) API: جلب جميع الخدمات للخريطة التفاعلية
# ------------------------------------------------------
@app.route("/api/services", methods=["GET"])
def list_services():
    return jsonify(SERVICES)


# ------------------------------------------------------
# 📌 3) API: مولّد المسارات الذكي
# ------------------------------------------------------
@app.route("/api/workflow", methods=["POST"])
def workflow():
    service_id = request.json.get("service_id")
    flow = generate_workflow(service_id, SERVICES)
    return jsonify(flow)


# ------------------------------------------------------
# 📌 4) API: لوحة الشفافية
# ------------------------------------------------------
@app.route("/api/transparency", methods=["POST"])
def transparency():
    service_id = request.json.get("service_id")
    info = get_transparency_info(service_id)
    return jsonify(info)


# ------------------------------------------------------
# 📌 5) API: تحويل الصوت إلى نص (STT)
# ------------------------------------------------------
@app.route("/api/voice-to-text", methods=["POST"])
def voice_to_text():
    audio_file = request.files["audio"]
    text = speech_to_text(audio_file)
    return jsonify({"text": text})


# ------------------------------------------------------
# 📌 6) API: تحويل النص إلى صوت (TTS)
# ------------------------------------------------------
@app.route("/api/text-to-voice", methods=["POST"])
def text_to_voice():
    text = request.json.get("text")
    audio_path = text_to_speech(text)
    return send_file(audio_path, mimetype="audio/mpeg")


# ------------------------------------------------------
# تشغيل السيرفر
# ------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
