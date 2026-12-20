import html, json, os, re, sqlite3, sys, time, xml.etree.ElementTree as ET
from urllib.parse import quote_plus
import requests

ROOT = os.path.dirname(os.path.dirname(__file__))
CONFIG = os.path.join(ROOT, "config", "queries.json")
DB = os.path.join(ROOT, "data", "seen.sqlite3")

def price_from(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    for pat in [r"(\d[\d\s\u00a0.,]{2,})\s*(?:₸|тг\.?|тенге)", r"(\d{1,3}(?:[\s\u00a0]\d{3})+)"]:
        m = re.search(pat, text, re.I)
        if m:
            n = int(re.sub(r"\D", "", m.group(1)))
            if 500 <= n <= 100000000:
                return n
    return None

def feed(query):
    url = "https://www.bing.com/search?format=rss&cc=KZ&q=" + quote_plus(query)
    r = requests.get(url, headers={"User-Agent":"Mozilla/5.0 DealHunterKZ/0.1"}, timeout=25)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    return [{"title": html.unescape(x.findtext("title","")).strip(),
             "url": x.findtext("link","").strip(),
             "description": html.unescape(x.findtext("description","")).strip()}
            for x in root.findall(".//item")]

def main():
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Missing Telegram secrets", file=sys.stderr); return 1
    with open(CONFIG, encoding="utf-8") as f: cfg = json.load(f)
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS seen(url TEXT PRIMARY KEY, ts INTEGER)")
    sent = 0
    for category, rules in cfg["categories"].items():
        for query in rules["queries"]:
            try:
                for item in feed(query):
                    text = (item["title"] + " " + item["description"]).lower()
                    if not item["url"] or not any(d in item["url"].lower() for d in rules["domains"]): continue
                    if not any(k.lower() in text for k in rules["keywords"]): continue
                    price = price_from(text)
                    if price is None or price > int(cfg["max_budget_kzt"]): continue
                    if db.execute("SELECT 1 FROM seen WHERE url=?", (item["url"],)).fetchone(): continue
                    msg = ("🟠 КАНДИДАТ НА СДЕЛКУ\n\n" + f"Категория: {category}\nЦена из сниппета: {price:,} ₸\n"
                           + f"{item['title']}\n{item['url']}\n\n"
                           + "Предварительный фильтр: проверь цену, наличие и состояние на странице. Прибыль не гарантирована.")
                    resp = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                                         json={"chat_id":chat,"text":msg}, timeout=20)
                    resp.raise_for_status()
                    if not resp.json().get("ok"): raise RuntimeError("Telegram API rejected message")
                    db.execute("INSERT OR IGNORE INTO seen VALUES(?,?)", (item["url"], int(time.time())))
                    db.commit(); sent += 1; time.sleep(1)
            except Exception as e:
                print(f"Feed failed [{category}]: {e}", file=sys.stderr)
    print(f"Sent {sent} candidate alerts.")
    return 0

if __name__ == "__main__": raise SystemExit(main())
