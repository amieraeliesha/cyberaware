"""CyberAware password checker. Try it on this computer with:

    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
import html
import secrets

import requests
import streamlit as st

import checker
import experiment
import leaks

st.set_page_config(page_title="How fast can it be guessed?", page_icon="🔑",
                   layout="centered")
state = st.session_state
state.setdefault("password", "")

COLOURS = ["#C62828", "#D9580D", "#B98900", "#2E7D32", "#1F3FD6"]
EXAMPLES = ["P@ssw0rd1!", "Sayang123!", "Aina2003!", "orbit cactus violin maple tundra"]

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400..900&display=swap');
.stApp, .stApp p, .stApp button, .stApp input, .stApp h1, .stApp h2 {
  font-family: Archivo, 'Segoe UI', Arial, sans-serif; color: #14142B; }
.stApp { background: #FFFDF5; }
[data-testid="stHeader"] { display: none; }
[data-testid="stMainBlockContainer"] { padding: 0 1.25rem 5rem; max-width: 780px; }
.hero { background: #FFD02E; margin: 0 -1.25rem; padding: 1.6rem 1.25rem 1.4rem; }
.stApp .hero h1 { font-size: clamp(2.2rem, 9.5vw, 3.4rem); line-height: 1; font-weight: 900;
  letter-spacing: -.02em; padding: 0; margin: 0 0 .7rem; }
.stApp .hero p { font-size: 1.1rem; line-height: 1.45; margin: 0; }
.stApp h2 { font-size: 1.4rem; line-height: 1.25; font-weight: 800; padding: 0; margin: .6rem 0 .4rem; }
.stButton button { background: #14142B; border: 2px solid #14142B; border-radius: 4px;
  min-height: 2.9rem; }
.stButton button p { color: #FFD02E; font-weight: 700; }
.stButton button:hover, .stButton button:focus-visible { background: #1F3FD6; border-color: #1F3FD6; }
.stButton button:hover p { color: #FFF; }
.verdict { border: 2px solid #14142B; background: #FFF; padding: 1rem 1.1rem; }
.stApp .verdict .word { font-size: 2.2rem; font-weight: 900; line-height: 1.1; margin: 0; }
.stApp .verdict p { margin: .3rem 0 0; font-size: 1.05rem; line-height: 1.45; }
.meter { display: grid; grid-template-columns: repeat(5, 1fr); gap: 5px; margin: .8rem 0; }
.meter i { height: 12px; background: #E4E2D6; }
.pieces { display: flex; flex-wrap: wrap; gap: .5rem; }
.piece { border: 2px solid #14142B; background: #FFD02E; padding: .4rem .7rem; max-width: 100%; }
.piece.free { background: #FFF; border-color: #BDBBAF; }
.piece b { display: block; font-family: 'Courier New', monospace; font-size: 1.15rem;
  white-space: pre-wrap; overflow-wrap: anywhere; }
.piece span { font-size: .9rem; }
.stApp .small { font-size: .95rem; line-height: 1.45; margin: 0; }
.stApp li { font-size: 1.05rem; line-height: 1.45; margin-bottom: .35rem; }
.phrase { border: 2px solid #14142B; background: #1F3FD6; color: #FFF; padding: 1.1rem;
  font-size: 1.4rem; font-weight: 800; overflow-wrap: anywhere; }
.bar { margin: 1rem 0; }
.stApp .bar p { margin: 0 0 .3rem; font-weight: 700; }
.bar div { display: flex; align-items: center; gap: .6rem; margin: 3px 0; }
.bar i { height: 16px; min-width: 2px; }
.key { display: flex; flex-wrap: wrap; gap: .3rem 1.2rem; }
.key i { display: inline-block; width: 1rem; height: 1rem; margin-right: .5rem; vertical-align: -2px; }
</style>
"""


def use(password):
    state.password = password


def make_phrase():
    # secrets picks at random in a way that an attacker cannot predict.
    words = checker.read("phrase_words.txt")
    state.phrase = " ".join(secrets.choice(words) for _ in range(5))


# ---------- the three parts of the page ----------
def check_tab():
    st.html('<p class="small"><b>Try an example, not your real password.</b> This page does '
            "not save what you type, but a real password belongs only on its own site.</p>")
    st.text_input("Type a password, then press Enter", key="password", type="password",
                  max_chars=64, autocomplete="off")
    for column, example in zip(st.columns([1, 1, 1, 2]), EXAMPLES):
        column.button(example.replace("@", "\\@"), on_click=use, args=(example,),
                      width="stretch")
    if state.password:
        show_result(state.password)


def show_result(password):
    result = checker.check(password)
    level, colour = result["level"], COLOURS[result["level"]]
    meter = "".join(f'<i style="background:{colour}"></i>' if i <= level else "<i></i>"
                    for i in range(5))
    rule = "passes" if checker.old_rule(password) else "fails"
    st.html(f'<div class="verdict"><p class="word" style="color:{colour}">{result["name"]}</p>'
            f'<div class="meter">{meter}</div>'
            f'<p>Time to guess it after a data leak: <b>{result["time"]}</b></p>'
            f'<p>The usual rule (8 characters with a capital, small letter, number and '
            f'symbol): <b>{rule}</b></p></div>')

    st.html("<h2>What an attacker sees</h2>" + '<div class="pieces">' + "".join(
        f'<div class="piece {"" if kind else "free"}"><b>{html.escape(text)}</b>'
        f'<span>{kind or "no pattern found"}</span></div>'
        for text, kind in result["pieces"]) + "</div>")

    if level == 4:
        st.html("<h2>What to do next</h2><p>Use it for one account only, and turn on "
                "multi-factor authentication.</p>")
    elif result["advice"]:
        st.html("<h2>How to fix it</h2><ul>" + "".join(
            f"<li>{tip}</li>" for tip in result["advice"]) + "</ul>")

    if st.button("Has it been leaked before?"):
        try:
            with st.spinner("Asking Have I Been Pwned..."):
                count = leaks.times_leaked(password)
        except requests.RequestException as problem:
            print("Leak check failed:", problem)  # shown in Streamlit's log
            st.warning("The leak check is not available right now. Please try again later.")
        else:
            if count:
                st.error(f"Yes. It appears {count:,} times in known data leaks. Never use it.")
            else:
                st.success("Not found in known leaks. That alone does not make it strong.")
    st.html('<p class="small">The leak check sends only the first 5 of 40 characters of a '
            "scrambled code (a hash), never the password.</p>")


def make_tab():
    st.html("<h2>Five random words beat one clever word</h2>"
            "<p>A computer must pick the words. Words that you choose yourself, such as a "
            "song title, are easier to guess.</p>")
    if "phrase" not in state:
        make_phrase()
    st.html(f'<div class="phrase">{state.phrase}</div>')
    st.button("Make another", on_click=make_phrase)
    size = len(checker.read("phrase_words.txt"))
    st.html(f'<p class="small">Each word is one of {size:,}, so there are about '
            f"{size ** 5 / 1e18:.0f} billion billion possible phrases. Better still, let a "
            "password manager make and remember a different password for every account.</p>")


@st.cache_data
def results():
    return experiment.run()


def test_tab():
    st.html("<h2>The usual rule accepts weak passwords</h2>"
            "<p>We gave the same passwords to the usual 8-character rule and to this "
            "checker. The leaked ones are real, and are not in the checker's own list. That list "
            "is in small letters, so the rule rejects it too.</p>"
            '<div class="key"><span><i style="background:#FFD02E"></i>Passes the rule</span>'
            '<span><i style="background:#1F3FD6"></i>Rated Good or Strong here</span></div>')
    bars = ""
    for row in results():
        bars += f'<div class="bar"><p>{row["group"]} ({row["n"]:,})</p>'
        for share, colour in ((row["rule"], "#FFD02E"), (sum(row["levels"][3:]), "#1F3FD6")):
            bars += (f'<div><i style="width:{0.85 * share:.1f}%;background:{colour}"></i>'
                     f"<span>{share:.0f}%</span></div>")
        bars += "</div>"
    st.html(bars)


st.html(STYLE)
st.html('<div class="hero"><h1>How fast can it be guessed?</h1><p>See a password the way an '
        "attacker does, then learn how to make a better one.</p></div>")
one, two, three = st.tabs(["Check a password", "Make a strong one", "Our test"])
with one:
    check_tab()
with two:
    make_tab()
with three:
    test_tab()
st.html('<p class="small">CSC662 student project. Estimates assume 10,000 guesses a second. '
        "A site that stores passwords badly can be broken far faster.</p>")
