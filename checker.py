"""Estimates how many guesses an attacker needs to find a password.

People build passwords from words, names, dates and keyboard patterns, and
attackers try those first. The checker therefore splits the password into the
pieces that are easiest to guess and multiplies the guesses for each piece.
The idea comes from zxcvbn (Wheeler, 2016). This is our own simpler version.
"""
import math
import os
import re

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
LISTS = [("common_passwords.txt", "common password"),
         ("malay_words.txt", "Malay word or name"),
         ("english_words.txt", "English word"),
         ("english_names.txt", "name")]
LETTER_FOR = str.maketrans("@4831!05$7", "aabeiiosst")  # P@55w0rd -> password
ROWS = ["abcdefghijklmnopqrstuvwxyz", "01234567890", "qwertyuiop",
        "asdfghjkl", "zxcvbnm", "1qaz2wsx3edc4rfv"]
UNKNOWN_CHARACTER = 10     # guesses for each character that fits no pattern
GUESSES_PER_SECOND = 10_000  # after a leak from a site that stores passwords well
LEVELS = [(1e6, "Very weak"), (1e9, "Weak"), (1e12, "Fair"), (1e15, "Good"),
          (math.inf, "Strong")]


def read(name):
    with open(os.path.join(FOLDER, name), encoding="utf-8") as f:
        return f.read().split()


def build_ranks():
    """Give each word its place in its list. Common words have low numbers."""
    ranks = {}
    for name, kind in LISTS:
        words = read(name)
        for place, word in enumerate(words, 1):
            if name == "malay_words.txt":
                place = len(words)  # this list is not sorted by how common words are
            if word not in ranks or place < ranks[word][0]:
                ranks[word] = (place, kind)
    return ranks


RANKS = build_ranks()


# ---------- what an attacker can recognise ----------
def as_word(piece):
    """A word, allowing for capitals, swapped symbols and reversed spelling."""
    best = None
    lower = piece.lower()
    plain = lower.translate(LETTER_FOR)
    for spelling, tries in ((lower, 1), (plain, 2), (lower[::-1], 2)):
        if spelling in RANKS:
            place, kind = RANKS[spelling]
            guesses = place * tries
            if best is None or guesses < best[0]:
                best = (guesses, kind + (" with swapped symbols"
                                         if spelling not in (lower, lower[::-1]) else ""))
    if best and piece != lower:
        simple = piece[1:] == lower[1:] or piece.isupper()
        best = (best[0] * (2 if simple else 2 ** min(6, sum(map(str.isupper, piece)) + 1)),
                best[1])
    return best


def as_sequence(piece):
    lower = piece.lower()
    for row in ROWS:
        if lower in row or lower in row[::-1]:
            return 20 * len(piece), "keyboard or number sequence"


def as_repeat(piece):
    match = re.fullmatch(r"(.+?)\1+", piece)
    if match:
        block = match.group(1)
        return estimate(block)[0] * (len(piece) // len(block)) + 10, "repeated pattern"


def as_date(piece):
    if re.fullmatch(r"(19[3-9]\d|20[0-4]\d)", piece):
        return 120, "year"
    match = re.fullmatch(r"(\d\d)[/.-]?(\d\d)[/.-]?(\d\d|19\d\d|20\d\d)", piece)
    if match and 1 <= int(match[1]) <= 31 and 1 <= int(match[2]) <= 12:
        return 365 * 120, "date"


def patterns(piece):
    found = [as_sequence(piece), as_date(piece), as_repeat(piece)]
    if len(piece) >= 3:
        found.append(as_word(piece))
    return [f for f in found if f]


# ---------- the estimate ----------
def estimate(password):
    """Return the fewest guesses, and the pieces that lead to that number."""
    best = [(1, [])]  # best[i] covers the first i characters
    for end in range(1, len(password) + 1):
        options = []
        for begin in range(end):
            piece = password[begin:end]
            before, pieces = best[begin]
            choices = []
            if end - begin >= 3:
                choices = patterns(piece)
            if end - begin == 1:
                choices.append((UNKNOWN_CHARACTER, None))
            for guesses, kind in choices:
                options.append((before * guesses, pieces + [(piece, kind)]))
        best.append(min(options, key=lambda o: o[0]))
    guesses, pieces = best[-1]
    return max(1, guesses), join_unknown(pieces)


def join_unknown(pieces):
    joined = []
    for text, kind in pieces:
        if kind is None and joined and joined[-1][1] is None:
            joined[-1] = (joined[-1][0] + text, None)
        else:
            joined.append((text, kind))
    return joined


def time_needed(guesses):
    seconds = guesses / 2 / GUESSES_PER_SECOND  # on average, half the guesses
    if seconds < 1:
        return "less than a second"
    for size, name in ((60, "second"), (60, "minute"), (24, "hour"), (365, "day"),
                       (100, "year")):
        if seconds < size:
            count = max(1, round(seconds))
            return f"{count} {name}{'s' if count != 1 else ''}"
        seconds /= size
    return "more than 100 years"


def advice(password, pieces):
    tips = []
    kinds = " ".join(kind or "" for _, kind in pieces)
    if len(password) < 15:
        tips.append(f"Make it longer. It has {len(password)} characters. Aim for 15 or more.")
    if "common password" in kinds:
        tips.append("Part of it is on the list of common passwords, which attackers try first.")
    if "swapped" in kinds:
        tips.append("Swapping letters for symbols, such as @ for a, adds almost nothing.")
    if "sequence" in kinds or "repeated" in kinds:
        tips.append("Avoid runs such as 1234 or qwerty, and repeated parts.")
    if "year" in kinds or "date" in kinds:
        tips.append("Avoid years and dates. Birthdays are easy to find on social media.")
    if "name" in kinds:
        tips.append("Avoid names of people or places that you know.")
    return tips


def check(password):
    guesses, pieces = estimate(password[:64])
    level = next(i for i, (limit, _) in enumerate(LEVELS) if guesses < limit)
    return {"guesses": guesses, "pieces": pieces, "level": level,
            "name": LEVELS[level][1], "time": time_needed(guesses),
            "advice": advice(password, pieces)}


def old_rule(password):
    """The familiar rule: 8 characters with a capital, a small letter, a number and a symbol."""
    return (len(password) >= 8 and any(c.isupper() for c in password)
            and any(c.islower() for c in password) and any(c.isdigit() for c in password)
            and any(not c.isalnum() for c in password))
