"""Autonomous discovery of publicly indexed Kazakhstan listings via Tavily Search.

The worker stores only listing URLs and lightweight snippets. It does not crawl OLX.kz.
"""
import json
import os
import re
import statistics
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

from app.scoring import score_listing

STATE_PATH = Path("state.json")
TAVILY_URL = "https://api.tavily.com/search"
TELEGRAM_API = "https://api.telegram.org"
MAX_BUDGET_KZT = 100_000
MIN_RESULTS_FOR_REFERENCE = 3

SEARCHES = [
    ("microphone", "Алматы Казахстан DJI Mic Mini Hollyland Lark Rode Wireless петличный микрофон купить объявление цена"),
    ("microphone", "Алматы Казахстан беспроводная петличка микрофон Type C Lightning продажа б/у"),
    ("lighting", "Алматы Казахстан Godox Ulanzi видеосвет LED RGB лампа софтбокс продажа объявление"),
    ("lighting", "Алматы Казахстан кольцевая лампа RGB свет для видео б/у цена"),
    ("tripod", "Алматы Казахстан штатив Ulanzi стойка для телефона видеосъёмки продажа"),
    ("computer", "Алматы Казахстан игровой компьютер системный блок Ryzen i5 GTX RTX б/у до 100000 тенге"),
    ("components", "Алматы Казахстан видеокарта GTX 1060 1660 RTX процессор Intel i5 i7 продажа цена"),
    ("components", "Алматы Казахстан SSD DDR4 оперативная память материнская плата блок питания продажа б/у"),
]


def load_state():
    if STATE_PATH.exists():
        try:
            data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("seen_urls", [])
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"chat_id": None, "seen_urls": []}


def save_state(state):
    state["seen_urls"] = list(dict.fromkeys(state.get("seen_urls", [])))[-5000:]
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def telegram_call(session, token, method, **payload):
    response = session.post(
        f"{TELEGRAM_API}/bot{token}/{method}",
        json=payload,
        timeout=25,
    )
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API {method} returned an error")
    return data["result"]


def discover_chat_id(session, token, state):
    if state.get("chat_id"):
        return str(state["chat_id"])
    updates = telegram_call(session, token, "getUpdates", timeout=10, allowed_updates=["message"])
    chat_id = None
    last_update_id = None
    for update in updates:
        last_update_id = update.get("update_id", last_update_id)
        message = update.get("message", {})
        if str(message.get("text", "")).strip().startswith("/start"):
            chat_id = message.get("chat", {}).get("id")
    if last_update_id is not None:
        telegram_call(
            session, token, "getUpdates",
            offset=last_update_id + 1, timeout=1, allowed_updates=["message"]
        )
    if chat_id is not None:
        state["chat_id"] = str(chat_id)
        save_state(state)
    return str(chat_id) if chat_id is not None else None


def search_web(session, query):
    headers = {"Content-Type": "application/json", "X-Tavily-Access-Mode": "keyless"}
    api_key = os.getenv("TAVILY_API_KEY")
    if api_key:
        headers.pop("X-Tavily-Access-Mode", None)
        headers["Authorization"] = f"Bearer {api_key}"
    response = session.post(
        TAVILY_URL,
        headers=headers,
        json={
            "query": query,
            "topic": "general",
            "search_depth": "basic",
            "max_results": 8,
            "include_answer": False,
            "include_raw_content": False,
        },
        timeout=35,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("results", [])


PRICE_RE = re.compile(r"(?<!\d)(\d[\d\u00a0\s]{2,})\s*(?:₸|тг\.?|тенге)", re.IGNORECASE)


def extract_price(text):
    for match in PRICE_RE.finditer(text or ""):
        digits = re.sub(r"\D", "", match.group(1))
        if digits:
            value = int(digits)
            if 1_000 <= value <= 100_000_000:
                return value
    return None


def is_allowed_result(url):
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return False
    # OLX.kz terms prohibit aggregation/processing of listing content without written permission.
    if host == "olx.kz" or host.endswith(".olx.kz"):
        return False
    return True


def collect_candidates(session, state):
    seen = set(state.get("seen_urls", []))
    candidates = []
    for category, query in SEARCHES:
        try:
            results = search_web(session, query)
        except requests.RequestException as exc:
            print(f"Search failed for {category}: {exc}", file=sys.stderr)
            continue
        priced = []
        for item in results:
            url = item.get("url", "")
            if not url or not is_allowed_result(url):
                continue
            title = (item.get("title") or "").strip()
            snippet = (item.get("content") or "").strip()
            price = extract_price(title + " " + snippet)
            if price is None or price > MAX_BUDGET_KZT:
                continue
            priced.append({
                "category": category,
                "title": title[:180],
                "url": url,
                "price": price,
                "snippet": snippet[:500],
            })
        # Use only prices returned for this same search query as a rough reference.
        if len(priced) < MIN_RESULTS_FOR_REFERENCE:
            continue
        reference = int(statistics.median(x["price"] for x in priced))
        for item in priced:
            if item["url"] in seen or item["price"] >= reference:
                continue
            try:
                score = score_listing(item["price"], reference, max_budget_kzt=MAX_BUDGET_KZT)
            except ValueError:
                continue
            if score.eligible:
                item["reference"] = reference
                item["discount"] = score.discount_percent
                item["score"] = score.score
                candidates.append(item)
    return candidates


def format_alert(item):
    # User requested link-only Telegram notifications.
    return item["url"]


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Missing TELEGRAM_BOT_TOKEN; search can run but alerts cannot be sent.")
    session = requests.Session()
    state = load_state()

    if token and not state.get("chat_id"):
        try:
            chat_id = discover_chat_id(session, token, state)
            if not chat_id:
                print("Telegram destination not registered yet; send /start once to your bot.")
        except (requests.RequestException, RuntimeError) as exc:
            print(f"Telegram chat discovery failed: {exc}", file=sys.stderr)

    try:
        candidates = collect_candidates(session, state)
    except Exception as exc:
        print(f"Search worker failed: {exc}", file=sys.stderr)
        return 1

    seen = set(state.get("seen_urls", []))
    new_items = []
    unique_urls = set()
    for item in candidates:
        url = item["url"]
        if url not in seen and url not in unique_urls:
            new_items.append(item)
            unique_urls.add(url)

    chat_id = state.get("chat_id")
    if not token or not chat_id:
        print(
            f"Search complete: {len(candidates)} candidates, {len(new_items)} pending. "
            "Telegram is not connected; candidates were not marked as sent."
        )
        return 0

    sent = 0
    for item in new_items[:10]:
        try:
            telegram_call(
                session, token, "sendMessage",
                chat_id=chat_id,
                text=format_alert(item),
                disable_web_page_preview=True,
            )
        except (requests.RequestException, RuntimeError) as exc:
            print(f"Telegram send failed; unsent links remain eligible next run: {exc}", file=sys.stderr)
            return 1
        # Persist each successful delivery so a later failure does not resend it.
        state["seen_urls"].append(item["url"])
        save_state(state)
        sent += 1

    print(f"Search complete: {len(candidates)} candidates, {sent} Telegram alerts sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
