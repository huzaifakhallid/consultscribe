"""Frozen contract: how a quote is matched to a transcript line.

Exact token match after normalisation. No fuzzy matching, on purpose: a fuzzy
threshold would let small invented details through.
Copy to backend/app/pipeline/evidence.py in M1 together with the cases below as tests.
"""

import re
import unicodedata

_TOKEN = re.compile(r"\d+(?:[./]\d+)*|[^\W\d_]+(?:'[^\W\d_]+)*")
_NUMBER = re.compile(r"\d+(?:[./]\d+)*")


def tokens(text: str) -> list[str]:
    folded = unicodedata.normalize("NFKC", text).replace("\u2019", "'").casefold()
    return _TOKEN.findall(folded)


def quote_in_line(quote: str, line: str) -> bool:
    q, l = tokens(quote), tokens(line)
    if not q:
        return False
    return any(l[i : i + len(q)] == q for i in range(len(l) - len(q) + 1))


def ungrounded_numbers(value: str, quotes: list[str]) -> list[str]:
    """Numbers in `value` that appear in none of the quotes."""
    known = {n for quote in quotes for n in _NUMBER.findall(quote)}
    return [n for n in _NUMBER.findall(value) if n not in known]


if __name__ == "__main__":
    line = "Your temperature is 38.4, and I don\u2019t see any swelling."
    assert quote_in_line("temperature is 38.4", line)
    assert quote_in_line("I don't see any swelling", line)
    assert not quote_in_line("temperature is 38", line)
    assert not quote_in_line("temperature 38.4", line)
    assert not quote_in_line("see any swell", line)
    assert not quote_in_line("...", line)
    assert ungrounded_numbers("500 mg", ["take 500 milligrams"]) == []
    assert ungrounded_numbers("500 mg", ["take some paracetamol"]) == ["500"]
    assert ungrounded_numbers("120/80", ["blood pressure is 120/80"]) == []
    print("ok")
