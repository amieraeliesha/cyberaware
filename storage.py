"""Where the web version keeps scores.

On the internet, scores go to a Google Sheet through the script in
google_sheet_script.txt. Without that set up, they go to results.csv on this
computer, which is only suitable for trying the program out.
"""
import random
import threading

import requests
import streamlit as st

import analysis
from questions import TOPICS

lock = threading.Lock()
started = 0


def settings():
    """Return the sheet's address and key, or None if they are not set up."""
    try:
        return st.secrets["SHEET_URL"], st.secrets["SHEET_KEY"]
    except (KeyError, FileNotFoundError):
        return None


def ask_sheet(**message):
    url, key = settings()
    reply = requests.post(url, json={"key": key, **message}, timeout=25)
    reply.raise_for_status()
    data = reply.json()
    if "error" in data:
        raise ValueError(data["error"])
    return data


def next_form():
    """Alternate the forms, even when several people start together."""
    global started
    if settings():
        try:
            return ask_sheet(action="start")["form"]
        except (requests.RequestException, ValueError, KeyError):
            return random.choice("AB")
    with lock:
        started += 1
        return "A" if started % 2 else "B"


def save(person, form, pre, post):
    """Save one participant and return their number, such as P07.

    `person` is a random code. The sheet uses it to ignore a repeated save.
    """
    if settings():
        marks = [pre[t] for t in TOPICS] + [post[t] for t in TOPICS]
        return ask_sheet(action="save", person=person, form=form,
                         fields=analysis.FIELDS, marks=marks)["number"]
    with lock:
        return analysis.save(form, pre, post)


@st.cache_data(ttl=20, show_spinner="Loading results...")
def load():
    if not settings():
        return analysis.load()
    rows = ask_sheet(action="load")["rows"]
    for row in rows:
        for field in analysis.FIELDS[2:]:
            row[field] = int(row[field])
    return rows
