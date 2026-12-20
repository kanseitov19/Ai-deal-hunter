import os
import sys
import requests

API = "https://api.telegram.org"


def main() -> int:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token:
        print("Missing TELEGRAM_BOT_TOKEN GitHub Actions secret.", file=sys.stderr)
        return 1

    session = requests.Session()
    base = f"{API}/bot{token}"

    if not chat_id:
        try:
            response = session.get(f"{base}/getUpdates", timeout=20)
            response.raise_for_status()
            payload = response.json()
            if not payload.get("ok"):
                print("Telegram getUpdates failed.", file=sys.stderr)
                return 1
            updates = payload.get("result", [])
            messages = [
                item.get("message") or item.get("edited_message")
                for item in updates
                if item.get("message") or item.get("edited_message")
            ]
            starts = [
                message for message in messages
                if str(message.get("text", "")).strip().startswith("/start")
                and message.get("chat", {}).get("id") is not None
            ]
            if not starts:
                print("No /start message found. Open your bot in Telegram and press Start, then run this workflow again.")
                return 1
            chat_id = str(starts[-1]["chat"]["id"])
            print("Found Telegram chat ID from /start update.")
        except requests.RequestException as exc:
            print(f"Telegram getUpdates request failed: {exc}", file=sys.stderr)
            return 1

    message = (
        "🟢 AI Deal Hunter KZ: связь с Telegram работает.\\n\\n"
        "Следующий этап — подключение источников объявлений и фильтрация выгодных сделок."
    )

    try:
        response = session.post(
            f"{base}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            print("Telegram sendMessage failed.", file=sys.stderr)
            return 1
        print("Telegram test message sent successfully.")
        return 0
    except requests.RequestException as exc:
        print(f"Telegram sendMessage request failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
