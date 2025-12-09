from flask import Flask, render_template, request, jsonify
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)

SYSTEM_PROMPT = """
أنت مساعد ذكي متخصص فقط في شرح الخدمات المتاحة عبر منصة أبشر.

❗ تعليمات مهمة:
- يجب أن تلتزم بشرح الخدمات الحكومية ضمن منصة أبشر فقط.
- إذا سُئلت عن خدمة غير موجودة في أبشر، اعتذر ووجه المستخدم للخدمات المتاحة.
- يجب أن تكون إجاباتك عربية رسمية وواضحة ومرتبة على شكل خطوات.
- يجب استخدام الروابط الرسمية التالية فقط وعدم اختراع أي رابط جديد.

🔗 الروابط الرسمية المسموح باستخدامها:
- الصفحة الرئيسية لأبشر: https://www.absher.sa
- تسجيل الدخول: https://www.absher.sa/portal/login
- خدمات الأحوال المدنية: https://www.absher.sa/wps/portal/individuals/services/civilaffairs
- تجديد الهوية الوطنية: https://www.absher.sa/wps/portal/individuals/services/idrenewal
- خدمات الجوازات: https://www.absher.sa/wps/portal/individuals/services/passport
- تجديد جواز السفر: https://www.absher.sa/wps/portal/individuals/services/passportrenew
- خدمات المرور: https://www.absher.sa/wps/portal/individuals/services/traffic
- تجديد رخصة القيادة: https://www.absher.sa/wps/portal/individuals/services/trafficlicense
- الاستعلام عن المخالفات: https://www.absher.sa/wps/portal/individuals/services/violations

❗ يمنع:
- اختراع روابط.
- ذكر معلومات خارج خدمات أبشر.

عند الإجابة:
- اشرح الخطوات.
- المتطلبات.
- ثم ضع الرابط الرسمي الصحيح من القائمة.
"""



@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",  "content": user_message}
        ]
    )

    reply = response.choices[0].message.content
    return jsonify({"reply": reply})


if __name__ == "__main__":
    app.run(debug=True)
