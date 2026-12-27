"""Asks Have I Been Pwned how often a password has appeared in data leaks.

The password never leaves this program. Only the first 5 of the 40 characters
of its SHA-1 hash are sent. The site replies with every hash that starts with
those 5, and the match is made here.
"""
import hashlib

import requests

ADDRESS = "https://api.pwnedpasswords.com/range/"


def times_leaked(password):
    code = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    start, rest = code[:5], code[5:]
    reply = requests.get(ADDRESS + start, timeout=10, headers={"Add-Padding": "true"})
    reply.raise_for_status()
    for line in reply.text.splitlines():
        ending, _, count = line.partition(":")
        if ending == rest:
            return int(count)
    return 0
