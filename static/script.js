const chatContainer = document.getElementById("chat-container");
const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const quickChips = document.querySelectorAll(".quick-chip");
const voiceBtn = document.getElementById("voice-btn");

// -----------------------------
// 1) دالة إضافة رسالة
// -----------------------------
function appendMessage(text, sender = "bot", allowTTS = false) {
    const msg = document.createElement("div");
    msg.classList.add("chat-message", sender);

    const bubble = document.createElement("div");
    bubble.classList.add("chat-bubble");
    bubble.textContent = text;

    msg.appendChild(bubble);

    // زر تشغيل الصوت للردود من المساعد
    if (allowTTS && sender === "bot") {
        const ttsBtn = document.createElement("button");
        ttsBtn.classList.add("tts-btn");
        ttsBtn.textContent = "🔊";
        ttsBtn.title = "استمع للرد";
        ttsBtn.onclick = () => playTTS(text);
        msg.appendChild(ttsBtn);
    }

    chatContainer.appendChild(msg);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// -----------------------------
// 2) رسالة ترحيب أولية
// -----------------------------
appendMessage(
    "مرحبًا بك في المساعد الذكي لخدمات أبشر 👋\n" +
    "اكتب استفسارك أو استخدم زر 🎤 للتحدث صوتيًا."
);

// -----------------------------
// 3) إرسال رسالة نصية
// -----------------------------
chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = userInput.value.trim();
    if (!text) return;

    appendMessage(text, "user");
    userInput.value = "";
    sendBtn.disabled = true;

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text })
        });

        if (!res.ok) {
            appendMessage("حدث خطأ أثناء معالجة الطلب. حاول مرة أخرى لاحقًا.", "bot");
        } else {
            const data = await res.json();
            appendMessage(data.reply, "bot", true);
        }
    } catch (err) {
        appendMessage("تعذر الاتصال بالخادم حاليًا. تأكد من تشغيل التطبيق.", "bot");
        console.error(err);
    }

    sendBtn.disabled = false;
});

// -----------------------------
// 4) أزرار الخدمات الجاهزة
// -----------------------------
quickChips.forEach(chip => {
    chip.addEventListener("click", () => {
        const prompt = chip.getAttribute("data-prompt");
        if (prompt) {
            userInput.value = prompt;
            chatForm.dispatchEvent(new Event("submit"));
        }
    });
});

// =======================================================
// 🎤 5) تسجيل الصوت وإرساله (Speech-to-Text)
// =======================================================
let mediaRecorder;
let audioChunks = [];

voiceBtn.addEventListener("click", async () => {
    // لو يسجل الآن → أوقف التسجيل
    if (mediaRecorder && mediaRecorder.state === "recording") {
        mediaRecorder.stop();
        voiceBtn.classList.remove("recording");
        voiceBtn.textContent = "🎤";
        return;
    }

    // طلب إذن الميكروفون
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream);

    audioChunks = [];
    mediaRecorder.start();
    voiceBtn.classList.add("recording");
    voiceBtn.textContent = "⏺";

    mediaRecorder.addEventListener("dataavailable", event => {
        audioChunks.push(event.data);
    });

    mediaRecorder.addEventListener("stop", async () => {
        const audioBlob = new Blob(audioChunks, { type: "audio/webm" });
        const formData = new FormData();
        formData.append("audio", audioBlob, "audio.webm");

        // إرسال الصوت للسيرفر لتحويله لنص
        const res = await fetch("/api/voice-to-text", {
            method: "POST",
            body: formData
        });

        const data = await res.json();

        appendMessage(data.text, "user");

        // إرسال النص للدردشة مباشرة
        const replyRes = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: data.text })
        });

        const replyData = await replyRes.json();
        appendMessage(replyData.reply, "bot", true);
    });
});

// =======================================================
// 🔊 6) تحويل النص إلى صوت (TTS)
// =======================================================
async function playTTS(text) {
    const res = await fetch("/api/text-to-voice", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text })
    });

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);

    const audio = new Audio(url);
    audio.play();
}
