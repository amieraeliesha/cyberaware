# CyberAware password checker

Shows how quickly a password could be guessed, why, and how to improve it (CSC662 project).

    pip install -r requirements.txt
    streamlit run streamlit_app.py     start the page
    python experiment.py               print the test results and save chart.png
    python -m unittest                 run the automatic checks

The chart needs matplotlib: `pip install matplotlib`

- `checker.py`: estimates the number of guesses and gives advice
- `leaks.py`: asks Have I Been Pwned about known leaks
- `experiment.py`: compares the checker with the 8-character rule
- `data/`: word lists, with their sources in `SOURCES.txt`
