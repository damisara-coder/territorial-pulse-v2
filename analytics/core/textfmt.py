"""French number formatting for generated texts (12.5 → 12,5)."""
import re

_DEC = re.compile(r"(\d)\.(\d)")


def frnum(text: str) -> str:
    return _DEC.sub(r"\1,\2", text) if isinstance(text, str) else text
