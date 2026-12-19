# Marketplace access check — 2026-12-20

Scope: public listings in Almaty only, OLX.kz and Kaspi Объявления.

## Findings

### OLX.kz
- The public site offers a “Сохранить параметры поиска” feature and says it can notify users when similar listings appear.
- OLX help documents email and push notifications.
- The official OLX API cannot read other people's adverts; it only manages adverts belonging to accounts that explicitly connected their account to the app.
- The published robots.txt disallows crawling search paths and RSS paths. Do not build a crawler against those paths or try to bypass access controls.

Useful official pages:
- https://help.olx.kz/olxkzhelp/s/article/настроить-уведомления-V42?language=ru
- https://developer.olx.kz/docs/faq
- https://www.olx.kz/robots.txt

### Kaspi Объявления
- Public listing pages can be viewed without signing in.
- The published robots.txt disallows API/gateway paths and several query-string search patterns. Do not call those disallowed paths or reverse-engineer private app endpoints.
- The user agreement says automated ad submission through unauthorized apps/resources is prohibited. This clause is about publishing ads; it is not evidence of a blanket ban on reading public pages.
- No official public API for searching other people's classifieds was identified.

Useful official pages:
- https://obyavleniya.kaspi.kz/
- https://obyavleniya.kaspi.kz/robots.txt
- https://obyavleniya.kaspi.kz/content/rules-kaspi/

## Implementation decision

Do not ship an unattended scraper for either marketplace at this stage:
- OLX's official API does not provide other sellers' listings, and its robots.txt disallows search/RSS crawling.
- Kaspi has no identified public search API, and its robots.txt disallows the relevant API/search patterns.

Keep the bot and deal-scoring engine. The safe MVP ingestion path is:
1. Use OLX's built-in saved-search email/push alerts.
2. Feed an alert or a shared public listing link into the Telegram bot for extraction and deal scoring.
3. Accept Kaspi public listing links in the same way.
4. Only add automatic marketplace ingestion if an approved feed/API or explicit permission becomes available.

All analysis must be limited to Almaty. Do not collect seller phone numbers or other unnecessary personal data. Never use account cookies, private APIs, CAPTCHA bypass, or anti-bot evasion.
