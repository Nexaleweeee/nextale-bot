# -*- coding: utf-8 -*-
"""
Телеграм-бот NexTale: показывает услуги и принимает заявки.
Работает без установки библиотек, нужен только Python 3.8+.

Как запустить:
  1. Создай бота в Telegram у @BotFather и получи токен.
  2. Задай переменную BOT_TOKEN (токен) и ADMIN_ID (твой ID, чтобы заявки приходили тебе).
     Свой ID узнаешь так: запусти бота и напиши ему /id
  3. Запусти:  python nextale_bot.py
"""
import json
import os
import time
import urllib.request

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = os.environ.get("ADMIN_ID", "").strip()

API_URL = "https://api.telegram.org/bot" + BOT_TOKEN + "/"

# ---------- Тексты (меняй под себя) ----------
WELCOME = (
    "Здравствуйте! Это NexTale.\n"
    "Делаем сайты, Telegram-боты, видео и презентации для бизнеса.\n\n"
    "Выберите, что вас интересует:"
)
SERVICES = (
    "Что мы делаем:\n\n"
    "• Сайты и лендинги\n"
    "• Telegram-боты\n"
    "• Видео и Shorts с озвучкой на русском, казахском или английском\n"
    "• Презентации на русском и казахском\n\n"
    "Стоимость зависит от задачи. Оставьте заявку, и мы свяжемся с вами."
)
DONE = "Спасибо! Заявка принята, мы скоро свяжемся с вами."

MENU = {
    "inline_keyboard": [
        [{"text": "Услуги", "callback_data": "services"}],
        [{"text": "Оставить заявку", "callback_data": "order"}],
    ]
}

# Здесь хранится, на каком шаге заявки сейчас каждый человек
state = {}


def api(method, **params):
    data = json.dumps(params).encode("utf-8")
    req = urllib.request.Request(
        API_URL + method, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send(chat_id, text, markup=None):
    params = {"chat_id": chat_id, "text": text}
    if markup:
        params["reply_markup"] = markup
    api("sendMessage", **params)


def start_order(chat_id):
    state[chat_id] = {"step": "need", "data": {}}
    send(chat_id, "Что вам нужно сделать? Опишите коротко.\n\nОтмена: /cancel")


def handle_message(msg):
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()

    if text.startswith("/start"):
        state.pop(chat_id, None)
        send(chat_id, WELCOME, MENU)
        return
    if text.startswith("/id"):
        send(chat_id, "Ваш ID: " + str(chat_id))
        return
    if text.startswith("/cancel"):
        state.pop(chat_id, None)
        send(chat_id, "Заявка отменена.", MENU)
        return

    if chat_id not in state:
        send(chat_id, "Выберите, что вас интересует:", MENU)
        return

    if not text:
        send(chat_id, "Пожалуйста, напишите ответ текстом.")
        return

    current = state[chat_id]
    if current["step"] == "need":
        current["data"]["need"] = text
        current["step"] = "name"
        send(chat_id, "Как вас зовут?")
    elif current["step"] == "name":
        current["data"]["name"] = text
        current["step"] = "phone"
        send(chat_id, "Ваш номер телефона для связи:")
    elif current["step"] == "phone":
        current["data"]["phone"] = text
        finish_order(msg, current["data"])
        state.pop(chat_id, None)


def finish_order(msg, data):
    chat_id = msg["chat"]["id"]
    user = msg.get("from", {})
    username = user.get("username")
    contact = "@" + username if username else "без username"
    report = (
        "Новая заявка!\n\n"
        "Задача: " + data["need"] + "\n"
        "Имя: " + data["name"] + "\n"
        "Телефон: " + data["phone"] + "\n"
        "Telegram: " + contact
    )
    if ADMIN_ID:
        try:
            send(ADMIN_ID, report)
        except Exception as error:
            print("Не удалось отправить заявку владельцу:", error)
    else:
        print("ADMIN_ID не задан, заявка не отправлена владельцу:\n" + report)
    send(chat_id, DONE, MENU)


def handle_callback(query):
    chat_id = query["message"]["chat"]["id"]
    api("answerCallbackQuery", callback_query_id=query["id"])
    if query.get("data") == "services":
        send(chat_id, SERVICES, MENU)
    elif query.get("data") == "order":
        start_order(chat_id)


def handle(update):
    if "message" in update:
        handle_message(update["message"])
    elif "callback_query" in update:
        handle_callback(update["callback_query"])


def main():
    if not BOT_TOKEN:
        print("Не задан BOT_TOKEN. Получи токен у @BotFather и задай его в переменной BOT_TOKEN.")
        return
    print("Бот запущен")
    offset = None
    while True:
        try:
            params = {"timeout": 30}
            if offset:
                params["offset"] = offset
            result = api("getUpdates", **params)
            for update in result.get("result", []):
                offset = update["update_id"] + 1
                try:
                    handle(update)
                except Exception as error:
                    print("Ошибка обработки:", error)
        except Exception as error:
            print("Ошибка связи, повтор через 5 секунд:", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
