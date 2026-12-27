# CASEFILE

CASEFILE is a small detective investigation game and a practical project for learning Python and LLM engineering. The Phase 1 MVP uses deterministic Python rules for puzzle answers and game state; it does not require an AI service or API key.

## Current MVP

- Play **The Missing Researcher**, a four-puzzle investigation.
- Solve puzzles to unlock later investigation files.
- Collect leads and inspect available or solved files.
- Request available hints, with the engine applying the score penalty.
- Track score, attempts, hints, and a ten-minute countdown.
- See a completion or timeout summary and restart the case.
- Keep progress during normal Streamlit reruns.

## Technology

- Python
- Streamlit 1.69.0
- pytest

## Project structure

```text
CASEFILE/
├── app/
│   └── main.py             # Streamlit interface and session state
├── cases/
│   └── first_case.py       # The Missing Researcher case content
├── game/
│   └── engine.py           # Deterministic game rules and state
├── tests/
│   └── test_engine.py      # Game engine tests
├── requirements.txt        # Pinned Python dependencies
└── README.md
```

The game engine owns answer checking, puzzle unlocking, scoring, hints, timing, and case status. The Streamlit app displays that state and passes player actions to the engine. Case descriptions, answers, hints, and leads stay in `cases/first_case.py`.

## Windows setup

Open PowerShell in the project directory. Make sure Python is installed, then create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use the environment's Python directly with the commands shown below, without changing the machine's execution policy.

Install the pinned dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run the application

With the virtual environment active:

```powershell
python -m streamlit run app/main.py
```

Then open the local address Streamlit prints in the terminal, usually `http://localhost:8501`.

Without activating the environment, run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/main.py
```

## Run tests

Run the engine test suite with:

```powershell
python -m pytest -p no:cacheprovider
```

The cache provider is disabled in this command so pytest does not need to write its optional cache files.
