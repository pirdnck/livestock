"""
berkah_ternak.engine
~~~~~~~~~~~~~~~~~~~~
NLP parsing layer: detects intent and extracts order items from raw text.
Stateless — pure input → output.  No knowledge of FSM or UI.
"""
import re


class LivestockEngine:
    MENU_DATA: dict = {
        "susu":   {"price": 12_000, "emoji": "🥛", "desc": "Susu Sapi Segar (1 Liter)"},
        "telur":  {"price": 26_000, "emoji": "🥚", "desc": "Telur Ayam Pilihan (1 Kg)"},
        "daging": {"price": 35_000, "emoji": "🍗", "desc": "Daging Ayam Segar (1 Kg)"},
        "madu":   {"price": 50_000, "emoji": "🍯", "desc": "Madu Murni Alami (250ml)"},
    }

    _ALIASES: dict[str, str] = {
        "sus": "susu", "susu sapi": "susu", "susu segar": "susu",
        "telor": "telur", "tlur": "telur", "telur ayam": "telur",
        "dagng": "daging", "ayam": "daging", "daging ayam": "daging",
        "ayam segar": "daging", "chicken": "daging",
        "mdo": "madu", "honey": "madu", "madu murni": "madu",
    }

    _INTENT_PATTERNS: list[tuple[str, str]] = [
        ("RESET",    r"\b(reset|ulang|batal|kosongkan)\b"),
        ("ASK_MENU", r"\b(produk|daftar|stok|list|menu|katalog|apa saja)\b"),
        ("CHECKOUT", r"\b(selesai|bayar|checkout|cukup|ya|oke|fix|confirm|konfirmasi)\b"),
    ]

    _REDUCE_PATTERN = re.compile(r"\b(kurang|kurangi|hapus|hilangkan|remove)\b", re.I)

    MIN_QTY = 1
    MAX_QTY = 99

    def __init__(self) -> None:
        self.menu_data = self.MENU_DATA

        all_keys = sorted(
            list(self.MENU_DATA.keys()) + list(self._ALIASES.keys()),
            key=len, reverse=True,
        )
        pattern = "|".join(re.escape(k) for k in all_keys)

        self._re_number = re.compile(r"\b(\d+)\b")
        self._re_menu   = re.compile(rf"\b({pattern})\b", re.IGNORECASE)
        self._re_split  = re.compile(r"[,.]|\bdan\b|\b&\b", re.IGNORECASE)
        self._compiled_intents = [
            (label, re.compile(pat, re.IGNORECASE))
            for label, pat in self._INTENT_PATTERNS
        ]

    # ── Public API ──────────────────────────────────────────────────────
    def detect_intent(self, text: str) -> str:
        """Returns: RESET | ASK_MENU | CHECKOUT | REDUCE | ORDER"""
        lowered = text.lower().strip()
        if self._REDUCE_PATTERN.search(lowered):
            return "REDUCE"
        for label, pattern in self._compiled_intents:
            if pattern.search(lowered):
                return label
        return "ORDER"

    def parse_orders(self, full_text: str) -> list[dict]:
        """Split on conjunctions, extract (item, qty, price, emoji) per segment."""
        segments = self._re_split.split(full_text)
        return [
            order
            for seg in segments
            if seg.strip()
            for order in [self._parse_segment(seg)]
            if order is not None
        ]

    def resolve_alias(self, raw_key: str) -> str:
        return self._ALIASES.get(raw_key.lower().strip(), raw_key.lower().strip())

    # ── Private ─────────────────────────────────────────────────────────
    def _parse_segment(self, text: str) -> dict | None:
        text = text.lower().strip()
        item_match = self._re_menu.search(text)
        if not item_match:
            return None

        item_key = self.resolve_alias(item_match.group(1))
        if item_key not in self.MENU_DATA:
            return None

        qty_match = self._re_number.search(text)
        qty = int(qty_match.group(1)) if qty_match else 1
        qty = max(self.MIN_QTY, min(self.MAX_QTY, qty))

        return {
            "item":  item_key,
            "qty":   qty,
            "price": self.MENU_DATA[item_key]["price"],
            "emoji": self.MENU_DATA[item_key]["emoji"],
        }