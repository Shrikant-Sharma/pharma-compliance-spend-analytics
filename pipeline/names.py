"""Name cleaning and Jaro-Winkler similarity, in plain Python."""
import re

SUFFIXES = {"JR", "SR", "II", "III", "IV", "MD", "DO", "PA", "NP", "PHD"}


def clean(name):
    """Upper case, letters only, suffixes and titles dropped: "O'Brien-Smith Jr." becomes "OBRIEN SMITH"."""
    words = re.sub(r"[^A-Z ]", " ", re.sub(r"['.]", "", str(name).upper())).split()
    return " ".join(w for w in words if w not in SUFFIXES)


def jaro(a, b):
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    window = max(len(a), len(b)) // 2 - 1
    used, matches_a = [False] * len(b), []
    for i, ch in enumerate(a):
        for j in range(max(0, i - window), min(len(b), i + window + 1)):
            if not used[j] and b[j] == ch:
                used[j] = True
                matches_a.append(ch)
                break
    if not matches_a:
        return 0.0
    matches_b = [b[j] for j in range(len(b)) if used[j]]
    swaps = sum(x != y for x, y in zip(matches_a, matches_b)) / 2
    m = len(matches_a)
    return (m / len(a) + m / len(b) + (m - swaps) / m) / 3


def jaro_winkler(a, b):
    """Jaro, with a bonus for a shared start of up to four letters. 1.0 is identical."""
    base = jaro(a, b)
    prefix = 0
    for x, y in zip(a[:4], b[:4]):
        if x != y:
            break
        prefix += 1
    return base + prefix * 0.1 * (1 - base)


def similarity(last_a, first_a, last_b, first_b):
    """One number for two people: the last name counts for 60%, the first name for 40%."""
    return 0.6 * jaro_winkler(last_a, last_b) + 0.4 * jaro_winkler(first_a, first_b)
