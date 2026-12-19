# AI Deal Hunter KZ

Telegram alert bot for potentially profitable listings in Kazakhstan.

## Current MVP stage
This first version verifies the Telegram connection. Marketplace collection and deal scoring are intentionally not enabled yet: OLX.kz and Kaspi.kz access methods must be checked before implementing collectors.

## GitHub secrets
Set these in **Settings → Secrets and variables → Actions**:
- `TELEGRAM_BOT_TOKEN` — token from @BotFather
- `TELEGRAM_CHAT_ID` — your Telegram numeric chat ID

## Test the Telegram connection
1. Open the repository's **Actions** tab.
2. Select **Telegram connection test**.
3. Click **Run workflow** → **Run workflow**.
4. A test message should arrive in your Telegram chat.

Never put bot tokens in source files or commit them to the repository.
