# From askier/pii.py, unchanged (comments are in Polish).
# Contact details reach the model as tokens like [TEL-1]. The real value comes back only in what a person sees.
# Database fields are masked by their name (phone, email, address), free text by a pattern.
# Names are left alone on purpose: without them the chat can't say who is responsible for what.
# Stream covers a token that arrives cut in half in a streamed answer ("[TE" + "L-1]").

PATTERNS = [   # kolejność ma znaczenie: dłuższe ciągi cyfr przed krótszymi
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("KONTO", re.compile(r"(?<![\w])(?:PL ?)?\d{2}(?: ?\d{4}){6}(?!\d)")),
    ("PESEL", re.compile(r"(?<!\d)\d{11}(?!\d)")),
    ("TEL", re.compile(r"(?<![\w+])(?:\+\d{2}[ -]?)?\d{3}[ -]?\d{3}[ -]?\d{3}(?!\d)")),
]
FIELDS = {"phone": "TEL", "telefon": "TEL", "email": "EMAIL", "address": "ADRES", "adres": "ADRES"}
TOKEN = re.compile(r"\[(?:TEL|EMAIL|ADRES|PESEL|KONTO)-\d+\]")


class Vault:
    def __init__(self):
        self.real: dict[str, str] = {}      # znacznik → wartość
        self._token: dict[str, str] = {}    # wartość → znacznik

    @property
    def count(self) -> int:
        return len(self.real)

    def token(self, kind: str, value: str) -> str:
        value = str(value).strip()
        if value not in self._token:
            n = sum(t.startswith(f"[{kind}-") for t in self.real) + 1
            self._token[value] = f"[{kind}-{n}]"
            self.real[self._token[value]] = value
        return self._token[value]

    def text(self, s: str) -> str:
        for kind, pattern in PATTERNS:
            s = pattern.sub(lambda m: self.token(kind, m.group(0)), s)
        return s

    def rows(self, rows: list[dict]) -> list[dict]:
        """Wiersze z bazy: pola kontaktowe znamy z nazwy, resztę sprawdza wzorzec."""
        out = []
        for r in rows:
            out.append({k: self.token(FIELDS[k], v) if k in FIELDS and v else self.text(v) if isinstance(v, str) else v
                        for k, v in r.items()})
        return out

    def reveal(self, s: str) -> str:
        return TOKEN.sub(lambda m: self.real.get(m.group(0), m.group(0)), s)

    def reveal_obj(self, obj):
        """Wynik modelu (słownik, lista) z prawdziwymi wartościami zamiast znaczników."""
        if isinstance(obj, str):
            return self.reveal(obj)
        if isinstance(obj, dict):
            return {k: self.reveal_obj(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.reveal_obj(v) for v in obj]
        return obj


class Stream:
    """Tekst przychodzi kawałkami, a znacznik może się przeciąć w połowie („[TE" + „L-1]").
    Wstrzymuje niedomknięty kawałek, aż przyjdzie reszta."""

    def __init__(self, vault: Vault):
        self.vault, self.pending = vault, ""

    def feed(self, text: str) -> str:
        self.pending += text
        cut = self.pending.rfind("[")
        if cut == -1 or "]" in self.pending[cut:] or len(self.pending) - cut > 12:
            cut = len(self.pending)
        out, self.pending = self.pending[:cut], self.pending[cut:]
        return self.vault.reveal(out)

    def flush(self) -> str:
        out, self.pending = self.pending, ""
        return self.vault.reveal(out)
