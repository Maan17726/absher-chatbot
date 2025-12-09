const chatContainer = document.getElementById("chat-container");
const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const quickChips = document.querySelectorAll(".quick-chip");

function appendMessage(text, sender = "bot") {
    const msg = document.createElement("div");
    msg.classList.add("chat-message", sender);

    const bubble = document.createElement("div");
    bubble.classList.add("chat-bubble");
    bubble.textContent = text;

    msg.appendChild(bubble);
    chatContainer.appendChild(msg);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// رسالة ترحيبية
appendMessage(
    "مرحبًا بك في المساعد الذكي لخدمات أبشر 👋\n" +
    "اكتب ما تريد الاستفسار عنه، أو اختر إحدى الخدمات الشائعة من القائمة الجانبية."
);

// إرسال رسالة أساسية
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
            appendMessage(data.reply, "bot");
        }
    } catch (err) {
        appendMessage("تعذر الاتصال بالخادم حاليًا. تأكد من تشغيل التطبيق.", "bot");
        console.error(err);
    }

    sendBtn.disabled = false;
});

// أزرار الخدمات الجانبية الجاهزة
quickChips.forEach(chip => {
    chip.addEventListener("click", () => {
        const prompt = chip.getAttribute("data-prompt");
        if (prompt) {
            userInput.value = prompt;
            chatForm.dispatchEvent(new Event("submit"));
        }
    });
});
