import os
import sys
import requests


def main() -> int:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        print("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID secret.", file=sys.stderr)
        return 1

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    message = (
        "🟢 AI Deal Hunter KZ: связь с Telegram работает.\n\n"
        "Это тест подключения. Поиск объявлений пока не запущен — "
        "следующим этапом подключим источники и фильтр выгодных предложений."
    )

    try:
        response = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=20)
        response.raise_for_status()
        payload = response.json()
        if not payload.get("ok"):
            print(f"Telegram API error: {payload}", file=sys.stderr)
            return 1
        print("Telegram message sent successfully.")
        return 0
    except requests.RequestException as exc:
        print(f"Telegram request failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
