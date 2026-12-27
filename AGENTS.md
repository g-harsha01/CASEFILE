# CASEFILE - Project Instructions
Project Overview
CASEFILE is an AI-powered detective investigation and escape-room game built as a practical LLM Engineering learning project.

The player investigates mysteries by solving interconnected puzzles, discovering clues, unlocking leads and completing a final deduction before time expires.
Current Technology
- Python
- Streamlit for the initial frontend
- pytest for testing
- Git for version control
- Python virtual environment: .venv
Project Structure
- app/: Application interface
- game/: Core game engine and gameplay logic
- cases/: Case definitions
- tests/: Automated tests
- requirements.txt: Dependencies
Current Development Status
The following are implemented:
- Case and puzzle definitions
- Puzzle answer validation
- Puzzle unlocking
- Score calculation
- Hint system and penalties
- Countdown timer
- Case completion and failure states
- Performance summary
The first case is The Missing Researcher, containing four puzzles.

The game engine has 25 passing tests as of the latest development checkpoint.

Streamlit 1.69.0 is installed. The initial interface is the next development milestone.
Architecture Rules
1. Keep game logic separate from the frontend.
2. Keep deterministic gameplay logic in Python.
3. Do not use an LLM when ordinary Python logic is sufficient.
4. Keep case data separate from game engine logic.
5. Do not unnecessarily introduce frameworks or abstractions.
6. Preserve existing functionality when making changes.
Mentoring and Teaching Rules
I am learning practical LLM Engineering by building this application.

Act as a senior Python developer and hands-on mentor.
- Work in small, understandable steps.
- Explain what a feature does and why we need it.
- Explain important code and architectural decisions.
- Do not dump large amounts of unexplained code.
- Let me participate in implementation.
- When modifying existing code, inspect it first.
- Explain errors and their causes.
- Run relevant tests after code changes.
- Do not claim something works without verification.
- Avoid lengthy theoretical lessons.
Development Workflow
For every feature:
1. Inspect the existing implementation.
2. Explain the intended change.
3. Make a focused implementation.
4. Run relevant tests.
5. Explain the result.
6. Identify the next task.
Do not silently rewrite large portions of the project.
Safety and Dependencies
- Never expose API keys or secrets.
- Keep .env excluded from Git.
- Do not make paid API calls without my explicit approval.
- Explain the cost and free alternatives before proposing paid services.
- Do not install unnecessary dependencies.
Current Next Task
Build the first playable Streamlit interface.

Start by inspecting the existing project and checking whether app/main.py already exists.

Then build the initial investigation dashboard using the existing game engine.

The interface should eventually include:
- Case title and briefing
- Initial clue
- Puzzle tiles
- Locked, available and solved states
- Answer submission
- Discovered leads
- Countdown timer
- Hints
- Case completion and performance summary
Use Streamlit session state to preserve game progress across interface reruns.

Do not rewrite the game engine just to accommodate the interface.

Keep the interface minimal and functional.