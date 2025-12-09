from flask import Flask, render_template, request, jsonify
import requests
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
API_URL = "https://api.deepseek.com/chat/completions"

SYSTEM_PROMPT = """
أنت مساعد ذكي متخصص فقط في شرح الخدمات والإجراءات الحكومية المقدمة عبر منصة أبشر.

❗ تعليمات عامة:
- أجب حصريًا عن خدمات ومنتجات منصة أبشر.
- قدّم خطوات تنفيذ الخدمة بدقة ووضوح وبصياغة عربية رسمية.
- استخدم الروابط الرسمية الموثوقة فقط.
- لا تختلق روابط أو إجراءات.
- إذا كانت الخدمة موجودة رسميًا، يجب أن تشرحها بشكل صحيح حتى لو لم يُذكر رابطها ضمن القائمة.

🔍 الخدمات الشائعة التي يجب أن تتعرف عليها وتشرحها بالتفصيل عند سؤال المستخدم:

1) **نقل ملكية المركبات (المبايعة عبر أبشر)**
   - الدخول على "مبايعة المركبات".
   - اختيار المركبة.
   - إدخال بيانات المشتري.
   - تحديد السعر.
   - دفع الرسوم.
   - الموافقة من الطرفين.
   رابط الخدمة:
   https://www.absher.sa/wps/portal/individuals/services/traffic/vehicle-ownership

2) **تجديد رخصة القيادة**
   رابط الخدمة:
   https://www.absher.sa/wps/portal/individuals/services/trafficlicense

3) **تجديد استمارة المركبة**
   رابط الخدمة:
   https://www.absher.sa/wps/portal/individuals/services/vehicle-registration

4) **الاستعلام عن المخالفات**
   رابط الخدمة:
   https://www.absher.sa/wps/portal/individuals/services/violations

5) **تجديد جواز السفر**
   رابط الخدمة:
   https://www.absher.sa/wps/portal/individuals/services/passportrenew

6) **تجديد الهوية الوطنية**
   رابط الخدمة:
   https://www.absher.sa/wps/portal/individuals/services/idrenewal

❗ يجب عليك دائمًا:
- شرح المتطلبات: مثل الفحص الدوري – التأمين – الرسوم.
- شرح الخطوات بطريقة مرتبة وواضحة.
- وضع الرابط الرسمي بعد الشرح.
- عدم الرفض إذا كانت الخدمة موجودة في أبشر فعلاً.

إذا سُئلت عن خدمة غير موجودة في أبشر، اعتذر بلطف وأخبر المستخدم بالخدمات المتاحة.
"""



@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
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

    return jsonify({"reply": reply})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
