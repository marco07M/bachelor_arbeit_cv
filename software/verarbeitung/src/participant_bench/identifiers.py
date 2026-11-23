"""Comparison-only ID normalization. Never rewrite recognized or reference values."""

import re
import unicodedata


def normalized_user_id(value: str | None, *, ignore_leading_zeros: bool = True, strip_q_prefix: bool = True) -> str:
    text = unicodedata.normalize("NFC", value or "").strip()
    if strip_q_prefix and re.fullmatch(r"Q[0-9]+", text):
        text = text[1:]
    if ignore_leading_zeros and re.fullmatch(r"[0-9]+", text):
        return text.lstrip("0") or "0"
    return text


def user_id_rule(ignore_leading_zeros: bool, strip_q_prefix: bool = False) -> str:
    prefix = "Ein einzelnes Q direkt vor einer Ziffernfolge entfällt im Vergleich. " if strip_q_prefix else ""
    if ignore_leading_zeros:
        return prefix + ("Für den Vergleich werden führende Nullen rein numerischer User IDs entfernt "
                "(0047285 = 47285). Originalwerte bleiben erhalten.")
    return prefix + "IDs behalten für diesen gespeicherten Vergleich ihre führenden Nullen."
