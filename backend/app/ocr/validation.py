import re

# Normal Indian private/commercial plate pattern, with optional BH-series form.
STANDARD = re.compile(r"^(?:[A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{1,4}|[0-9]{2}BH[0-9]{4}[A-Z]{1,2})$")

def normalize_text(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())

def validate_registration(text: str) -> tuple[str, bool]:
    normalized=normalize_text(text)
    return normalized, bool(STANDARD.fullmatch(normalized))
