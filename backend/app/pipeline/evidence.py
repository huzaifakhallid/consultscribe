"""How a quote is matched to a transcript line (copied from contracts/evidence.py).

Exact token match after normalisation. No fuzzy matching, on purpose: a fuzzy
threshold would let small invented details through.
"""

import re
import unicodedata

_TOKEN = re.compile(r"\d+(?:[./]\d+)*|[^\W\d_]+(?:'[^\W\d_]+)*")
_NUMBER = re.compile(r"\d+(?:[./]\d+)*")


def tokens(text: str) -> list[str]:
    folded = unicodedata.normalize("NFKC", text).replace("\u2019", "'").casefold()
    return _TOKEN.findall(folded)


def quote_in_line(quote: str, line: str) -> bool:
    q, words = tokens(quote), tokens(line)
    if not q:
        return False
    return any(words[i : i + len(q)] == q for i in range(len(words) - len(q) + 1))


def ungrounded_numbers(value: str, quotes: list[str]) -> list[str]:
    """Numbers in `value` that appear in none of the quotes."""
    known = {n for quote in quotes for n in _NUMBER.findall(quote)}
    return [n for n in _NUMBER.findall(value) if n not in known]
