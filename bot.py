
import os
import logging
import requests
from flask import Flask, request
from google import genai

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

8831249601:AAE492UJuf7oZrik6Thd3DazHT_P9wsJyoM = os.environ["8831249601:AAE492UJuf7oZrik6Thd3DazHT_P9wsJyoM"]
AQ.Ab8RN6KymGiowxICVZFKH7TSddgvPqHefSbdxt9y9GegNCaQeA = os.environ["AQ.Ab8RN6KymGiowxICVZFKH7TSddgvPqHefSbdxt9y9GegNCaQeA"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "")

client = genai.Client(api_key=GEMINI_API_KEY)

MODEL = "gemini-2.5-flash"

# ذاكرة مؤقتة لكل مستخدم
conversations = {}

def send_message(chat_id, message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": message[:4000]
            },
            timeout=20
        )
    except requests.RequestException:
        logging.exception("Telegram send error")


@app.route("/")
def home():
    return "KAYL AI is online!"


@app.route("/webhook", methods=["POST"])
def webhook():
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        return "Unauthorized", 401

    data = request.get_json(silent=True) or {}
    message = data.get("message", {})
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    user_text = message.get("text", "").strip()

    if not chat_id or not user_text:
        return "OK", 200

    if user_text == "/start":
        send_message(
            chat_id,
            "👑 أهلاً بيك في KAYL AI!\n\n"
            "أنا مساعدك الذكي 🤖\n"
            "اسألني أي سؤال وهساعدك.\n\n"
            "اكتب /clear لمسح المحادثة."
        )
        return "OK", 200

    if user_text == "/clear":
        conversations.pop(chat_id, None)
        send_message(chat_id, "✅ تم مسح المحادثة.")
        return "OK", 200

    try:
        history = conversations.get(chat_id, [])

        prompt = (
            "أنت KAYL AI، مساعد ذكي ومحترم. "
            "أجب بلغة المستخدم، وكن واضحاً ومفيداً.\n\n"
            + "\n".join(history)
            + f"\nالمستخدم: {user_text}\nKAYL AI:"
        )

        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        answer = response.text or "لم أتمكن من الإجابة."

        history.extend([
            f"المستخدم: {user_text}",
            f"KAYL AI: {answer}"
        ])

        conversations[chat_id] = history[-12:]

        send_message(chat_id, answer)

    except Exception:
        logging.exception("AI error")
        send_message(
            chat_id,
            "حصل خطأ مؤقت، حاول مرة تانية بعد قليل."
        )

    return "OK", 200


if RENDER_URL:
    result = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook",
        json={
            "url": RENDER_URL.rstrip("/") + "/webhook",
            "secret_token": WEBHOOK_SECRET
        },
        timeout=20
    )
    logging.info("Webhook setup: %s", result.status_code)
