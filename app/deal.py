"""Listing intake and valuation helpers for manually supplied marketplace leads."""

from dataclasses import dataclass
from urllib.parse import urlparse

from app.scoring import score_listing


ALLOWED_CATEGORIES = {
    "microphone": ("микрофон", "петличка", "dji mic", "hollyland", "rode wireless"),
    "lighting": ("свет", "лампа", "софтбокс", "godox", "ulanzi", "ring light"),
    "tripod": ("штатив", "стойка", "трипод"),
    "computer": ("компьютер", "пк", "системный блок", "моноблок"),
    "components": ("видеокарта", "процессор", "материнская плата", "оперативная память", "ssd", "gtx", "rtx", "radeon"),
}


@dataclass(frozen=True)
class ListingLead:
    title: str
    asking_price_kzt: int
    reference_price_kzt: int
    url: str
    category: str
    source: str = "manual"

    def validate(self) -> None:
        if not self.title.strip():
            raise ValueError("Укажите название товара.")
        if self.asking_price_kzt <= 0 or self.reference_price_kzt <= 0:
            raise ValueError("Цена и рыночный ориентир должны быть больше нуля.")
        parsed = urlparse(self.url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Нужна полная ссылка на объявление.")
        if self.category not in ALLOWED_CATEGORIES:
            raise ValueError("Неизвестная категория.")

    def evaluate(self):
        self.validate()
        return score_listing(self.asking_price_kzt, self.reference_price_kzt)


def detect_category(title: str) -> str | None:
    normalized = title.casefold()
    for category, keywords in ALLOWED_CATEGORIES.items():
        if any(keyword in normalized for keyword in keywords):
            return category
    return None


def parse_deal_command(text: str) -> ListingLead:
    """Parse: /deal | title | asking price | market price | URL | category."""
    parts = [part.strip() for part in text.split("|")]
    if len(parts) != 6 or parts[0].split()[0].lower() != "/deal":
        raise ValueError(
            "Формат: /deal | Название | Цена покупки | Цена рынка | Ссылка | категория"
        )
    try:
        asking = int(parts[2].replace(" ", "").replace("₸", ""))
        market = int(parts[3].replace(" ", "").replace("₸", ""))
    except ValueError as exc:
        raise ValueError("Цены укажите целыми числами в тенге.") from exc

    category = parts[5].lower()
    lead = ListingLead(parts[1], asking, market, parts[4], category)
    lead.validate()
    return lead


def format_deal_message(lead: ListingLead) -> str:
    result = lead.evaluate()
    status = "🟢 ПОТЕНЦИАЛЬНО ВЫГОДНО" if result.eligible else "⚪ НЕ ПРОШЛО ФИЛЬТР"
    reasons = "\n".join(f"• {reason}" for reason in result.reasons)
    return (
        f"{status}\n"
        f"{lead.title}\n"
        f"Цена: {lead.asking_price_kzt:,} ₸\n"
        f"Ориентир рынка: {lead.reference_price_kzt:,} ₸\n"
        f"Разница: {result.price_gap_kzt:,} ₸ ({result.discount_percent}%)\n"
        f"Оценка: {result.score}/100\n"
        f"{reasons}\n"
        f"{lead.url}"
    )
