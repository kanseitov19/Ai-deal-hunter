"""Scheduled Telegram long-poll intake for user-submitted listing leads."""

import os
import sys
import requests

from app.deal import format_deal_message, parse_deal_command

API = "https://api.telegram.org"


def telegram_call(session, base, method, **kwargs):
    response = session.post(f"{base}/{method}", json=kwargs, timeout=25)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram API error in {method}")
    return payload["result"]


def reply(session, base, chat_id, text, reply_to=None):
    data = {"chat_id": chat_id, "text": text}
    if reply_to is not None:
        data["reply_to_message_id"] = reply_to
    telegram_call(session, base, "sendMessage", **data)


def handle_text(session, base, message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = str(message.get("text") or "").strip()
    if chat_id is None or not text:
        return

    command = text.split(maxsplit=1)[0].split("@")[0].lower()
    if command in {"/start", "/help"}:
        reply(
            session, base, chat_id,
            "AI Deal Hunter KZ на связи.\n\n"
            "Пришлите карточку объявления в формате:\n"
            "/deal | Название | Цена покупки | Цена рынка | Ссылка | категория\n\n"
            "Категории: microphone, lighting, tripod, computer, components.\n"
            "Пример:\n"
            "/deal | DJI Mic Mini | 45000 | 80000 | https://www.olx.kz/... | microphone\n\n"
            "Указывайте реалистичную цену рынка сами. Бот пока не сканирует сайты автоматически."
        )
        return

    if command == "/deal":
        try:
            lead = parse_deal_command(text)
            reply(session, base, chat_id, format_deal_message(lead), message.get("message_id"))
        except ValueError as exc:
            reply(
                session, base, chat_id,
                f"Не получилось разобрать объявление: {exc}\n\n"
                "Формат:\n/deal | Название | Цена покупки | Цена рынка | Ссылка | категория"
            )
        return

    reply(session, base, chat_id, "Команды: /start, /help, /deal. Пришлите /help для примера.")


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Missing TELEGRAM_BOT_TOKEN.", file=sys.stderr)
        return 1

    session = requests.Session()
    base = f"{API}/bot{token}"
    try:
        updates = telegram_call(
            session, base, "getUpdates",
            timeout=10,
            allowed_updates=["message"],
        )
        last_update_id = None
        for update in updates:
            last_update_id = update.get("update_id", last_update_id)
            message = update.get("message")
            if message:
                handle_text(session, base, message)

        # Confirm processed updates so Telegram does not deliver them again.
        if last_update_id is not None:
            telegram_call(
                session, base, "getUpdates",
                offset=last_update_id + 1,
                timeout=1,
                allowed_updates=["message"],
            )
        print(f"Processed {len(updates)} Telegram update(s).")
        return 0
    except (requests.RequestException, RuntimeError) as exc:
        print(f"Telegram intake failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
