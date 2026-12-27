"""CyberAware on the web. Try it on this computer with:

    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
import base64
import html
import random
import uuid

import requests
import streamlit as st

import analysis
import storage
from questions import FORM_A, FORM_B, LESSON, TOPICS

st.set_page_config(page_title="Is it real, or is it bait?", page_icon="🎣",
                   layout="centered")
state = st.session_state
state.setdefault("screen", "home")

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400..900&display=swap');
.stApp, .stApp p, .stApp button, .stApp h1, .stApp h2 {
  font-family: Archivo, 'Segoe UI', Arial, sans-serif; color: #14142B; }
.stApp { background: BACKGROUND; }
[data-testid="stHeader"] { display: none; }
[data-testid="stMainBlockContainer"] { padding: 1.25rem 1.25rem 5rem; max-width: 780px; }
.stApp h1 { font-size: clamp(2.4rem, 12vw, 3.4rem); line-height: 1; font-weight: 900;
  letter-spacing: -.02em; padding: 1rem 0; margin: 0; }
.stApp h2 { font-size: 1.55rem; line-height: 1.25; font-weight: 800; padding: 0; margin: .2rem 0 0; }
.stApp .big { font-size: 1.2rem; line-height: 1.45; margin: 0; }
.stApp .small { font-size: .95rem; line-height: 1.45; margin: 0; }
.top { display: flex; justify-content: space-between; gap: 1rem; background: #14142B;
  padding: .8rem 1rem; }
.stApp .top b { color: #FFD02E; font-weight: 900; }
.top span { color: #FFF; font-weight: 600; }
.track { height: 8px; background: #DAD8CC; margin-bottom: 1.2rem; }
.track div { height: 8px; background: #1F3FD6; }
.stApp .topic { color: #1F3FD6; font-weight: 700; margin: 0; }
.bait { display: block; width: 100%; max-width: 290px; margin: auto; }
/* Buttons */
.stButton button { background: #14142B; border: 2px solid #14142B; border-radius: 4px;
  min-height: 3.2rem; padding: .5rem 1.8rem; }
.stButton button p { color: #FFD02E; font-weight: 700; font-size: 1.1rem; }
.stButton button:hover, .stButton button:focus-visible { background: #1F3FD6; border-color: #1F3FD6; }
.stButton button:hover p { color: #FFF; }
/* Answers, drawn as cards */
[data-testid="stRadio"], [data-testid="stRadio"] > div { width: 100%; }
[data-testid="stRadio"] [role="radiogroup"] { gap: .7rem; width: 100%;
  align-items: stretch; }
[data-testid="stRadio"] [role="radiogroup"] label { width: 100%; margin: 0; padding: .85rem 1rem;
  background: #FFF; border: 2px solid #DAD8CC; border-radius: 4px; cursor: pointer; }
[data-testid="stRadio"] [role="radiogroup"] label:hover { border-color: #1F3FD6; }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) { background: #FFD02E; border-color: #14142B; }
[data-testid="stRadio"] [role="radiogroup"] label p { font-size: 1.1rem; line-height: 1.35;
  overflow-wrap: anywhere; }
/* Lesson and scores */
.point { display: flex; gap: .9rem; margin: 1rem 0; }
.point b { flex: none; width: 2.1rem; height: 2.1rem; line-height: 2.1rem; text-align: center;
  background: #14142B; color: #FFD02E; }
.point p { margin: .2rem 0 0; font-size: 1.1rem; line-height: 1.4; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: .7rem; margin: 1rem 0; }
.tile { border: 2px solid #14142B; background: #FFF; padding: .7rem 1rem; }
.tile p { margin: 0; font-weight: 600; font-size: .95rem; }
.tile b { font-size: 2rem; font-weight: 900; }
@media (max-width: 480px) { .tile:last-child:nth-child(odd) { grid-column: 1 / -1; } }
.stApp .before { background: #FFD02E; } .stApp .after { background: #1F3FD6; }
.stApp .tile.after p, .stApp .tile.after b { color: #FFF; }
.key { display: flex; flex-wrap: wrap; gap: .4rem 1.2rem; font-size: .95rem; margin-bottom: .6rem; }
.key i { display: inline-block; width: 1rem; height: 1rem; margin-right: .5rem; vertical-align: -2px; }
.bar { margin: .7rem 0; }
.bar p { display: flex; justify-content: space-between; margin: 0 0 .25rem; }
.bar div { background: #EFEDE2; }
.bar div div { height: 13px; }
</style>
"""

BAIT = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="20 0 330 450" width="330" height="450"
     font-family="Segoe UI, Roboto, Arial, sans-serif">
<rect x="42" y="222" width="300" height="220" fill="#14142B"/>
<rect x="30" y="210" width="300" height="220" fill="#FFF" stroke="#14142B" stroke-width="3"/>
<text x="54" y="281" font-size="16" font-weight="700" fill="#5B5B70">Unknown number</text>
<text x="54" y="316" font-size="22" font-weight="800" fill="#14142B">Congratulations!</text>
<text x="54" y="344" font-size="22" font-weight="800" fill="#14142B">You won a new phone.</text>
<rect x="54" y="364" width="252" height="44" fill="#1F3FD6"/>
<text x="180" y="392" font-size="18" font-weight="700" fill="#FFF" text-anchor="middle">Claim it now</text>
<g fill="none" stroke="#14142B"><path d="M230 0V92" stroke-width="4"/><circle cx="230" cy="104" r="12" stroke-width="7"/>
<path d="M230 116V200A36 36 0 0 1 158 200V180" stroke-width="12"/></g>
<path d="M158 140L138 204L158 192L178 204Z" fill="#14142B"/>
</svg>
"""


# ---------- small helpers ----------
def go(screen, **values):
    state.screen = screen
    state.update(values)


def top_bar(right, progress=None):
    track = "" if progress is None else (
        f'<div class="track"><div style="width:{100 * progress:.0f}%"></div></div>')
    st.html(f'<div class="top"><b>CyberAware</b><span>{right}</span></div>{track}')


def back_to_top(place):
    """Scroll up when the screen changes, because phones keep their position."""
    st.html(f"<script>/* {place} */ document.querySelector"
            "('[data-testid=\"stMain\"]')?.scrollTo(0, 0);</script>",
            unsafe_allow_javascript=True)


def tiles(items):
    st.html('<div class="tiles">' + "".join(
        f'<div class="tile {kind}"><p>{title}</p><b>{value}</b></div>'
        for title, value, kind in items) + "</div>")


def topic_bars(topics, ending):
    """Draw a before bar and an after bar for each topic, from 0 to 100%."""
    rows = "".join(
        f'<div class="bar"><p><b>{topic}</b><span>{ending(a, b)}</span></p>'
        f'<div><div class="before" style="width:{a:.1f}%"></div>'
        f'<div class="after" style="width:{b:.1f}%"></div></div></div>'
        for topic, (a, b) in topics.items())
    st.html('<div class="key"><span><i class="before"></i>Before the lesson</span>'
            f'<span><i class="after"></i>After the lesson</span></div>{rows}')


# ---------- actions ----------
def start():
    first = storage.next_form()
    forms = [FORM_A, FORM_B] if first == "A" else [FORM_B, FORM_A]
    state.update(first=first, person=uuid.uuid4().hex, saved=None,
                 pre_form=forms[0], post_form=forms[1])
    start_test("Pre-test", forms[0])


def start_test(name, form):
    # Mix the order of the answers once, so it stays still while they choose.
    orders = [random.sample([q[2]] + q[3], 4) for q in form]
    go("question", name=name, form=form, orders=orders, answers=[])


def answer(number, key):
    choice = state.get(key)
    if choice is None:
        state.reminder = True
        return
    if number != len(state.answers):  # a second tap on the same button
        return
    state.answers.append(choice)
    if len(state.answers) == len(state.form):
        marks = analysis.score(state.form, state.answers)
        if state.name == "Pre-test":
            go("lesson", pre=marks, lesson=0)
        else:
            go("finish", post=marks)


# ---------- screens ----------
def home():
    left, right = st.columns([1.5, 1], vertical_alignment="center", gap="large")
    with left:
        st.html("<h1>Is it real,<br>or is it bait?</h1>"
                '<p class="big">Can you spot a scam before it catches you? Answer 12 '
                "questions, read a short lesson, then try 12 new ones.</p>")
        st.button("I agree, start", on_click=start)
        st.html('<p class="small">This is a student project for CSC662. Taking part is '
                "voluntary, and you can close the page at any time. Only your scores are "
                "saved, under a number. Your name is never asked for.</p>")
    with right:
        picture = base64.b64encode(BAIT.encode()).decode()
        st.html(f'<img class="bait" src="data:image/svg+xml;base64,{picture}" '
                'alt="A message saying you won a phone, hanging from a fish hook">')
    if not storage.settings():
        st.warning("Test mode: scores are not going to the Google Sheet yet.")


def question():
    number, total = len(state.answers), len(state.form)
    topic, words, _, _ = state.form[number]
    top_bar(f"{state.name}: {number + 1} of {total}", (number + 1) / total)
    st.html(f'<p class="topic">{topic}</p><h2>{html.escape(words)}</h2>')
    key = f"{state.person}-{state.name}-{number}"
    st.radio(words, state.orders[number], index=None, key=key,
             label_visibility="collapsed", format_func=plain, width="stretch")
    if state.pop("reminder", False):
        st.warning("Please choose an answer first.")
    st.button("Next", key=f"next-{key}", on_click=answer, args=(number, key))
    back_to_top(key)


def plain(words):
    """Stop web addresses from turning into links, with an invisible character."""
    return words.replace("https", "http\u2060s")


def lesson():
    index = state.lesson
    topic, points = LESSON[index]
    top_bar(f"Lesson {index + 1} of {len(LESSON)}", (index + 1) / len(LESSON))
    st.html(f"<h2>{topic}</h2>" + "".join(
        f'<div class="point"><b>{i}</b><p>{html.escape(point)}</p></div>'
        for i, point in enumerate(points, 1)))
    if index + 1 < len(LESSON):
        st.button("Next", key=f"lesson-{index}", on_click=go, args=("lesson",),
                  kwargs={"lesson": index + 1})
    else:
        st.button("Start the post-test", on_click=start_test,
                  args=("Post-test", state.post_form))
    back_to_top(f"lesson {index}")


def finish():
    pre, post = state.pre, state.post
    if not state.saved:
        try:
            with st.spinner("Saving your score..."):
                state.saved = storage.save(state.person, state.first, pre, post)
        except (requests.RequestException, ValueError, KeyError) as problem:
            print("Could not save:", problem)  # shown in Streamlit's log
    top_bar(f"Participant {state.saved}" if state.saved else "Not saved yet")
    if not state.saved:
        st.error("Your score could not be saved. Please check your internet and try again.")
        st.button("Try saving again")
    before, after = sum(pre.values()), sum(post.values())
    st.html("<h2>Thank you for taking part!</h2>")
    tiles([("Before the lesson", f"{before} / {analysis.TOTAL}", "before"),
           ("After the lesson", f"{after} / {analysis.TOTAL}", "after"),
           ("Change", f"{after - before:+d}" if after != before else "0", "")])
    most = analysis.PER_TOPIC
    topic_bars({t: (100 * pre[t] / most, 100 * post[t] / most) for t in TOPICS},
               lambda a, b: f"{a * most / 100:.0f} to {b * most / 100:.0f} of {most}")
    weakest = min(TOPICS, key=lambda t: post[t])
    if post[weakest] < most:
        st.html(f'<p class="topic">Topic to review: {weakest}</p>')
    if state.saved:
        st.html('<p class="big">You can close this page now.</p>')
    back_to_top("finish")


def results():
    """The group's results, at the app's address followed by ?page=results"""
    top_bar("Group results")
    try:
        rows = storage.load()
    except (requests.RequestException, ValueError, KeyError) as problem:
        print("Could not load:", problem)
        st.error("The results could not be loaded. Check the Google Sheet set-up.")
        return
    if not rows:
        st.html("<h2>No participants yet</h2>")
        return
    s = analysis.summarise(rows)
    tiles([("Participants", s["n"], ""),
           (f"Mean before, of {analysis.TOTAL}", f"{s['pre_mean']:.2f}", "before"),
           (f"Mean after, of {analysis.TOTAL}", f"{s['post_mean']:.2f}", "after"),
           ("Mean gain", f"{s['gain_mean']:+.2f}", "")])
    topic_bars(s["topics"], lambda a, b: f"{a:.0f}% to {b:.0f}%")
    st.code(analysis.report_text(s), language=None)


showing_results = st.query_params.get("page") == "results"
yellow = state.screen == "home" and not showing_results
st.html(STYLE.replace("BACKGROUND", "#FFD02E" if yellow else "#FFFDF5"))
if showing_results:
    results()
else:
    {"home": home, "question": question, "lesson": lesson, "finish": finish}[state.screen]()
