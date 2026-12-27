import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cases.first_case import first_case
from game.engine import (
    get_performance_summary,
    get_remaining_time,
    request_hint,
    start_case,
    submit_answer,
)


st.set_page_config(page_title="CASEFILE | Investigation", layout="wide")


def start_new_case() -> None:
    """Create a fresh game and clear interface state from the previous run."""
    st.session_state.game_state = start_case(first_case)
    st.session_state.selected_puzzle_id = first_case.starting_puzzle_id
    st.session_state.puzzle_feedback = {}
    st.session_state.puzzle_hints = {}
    st.session_state.last_discovered_lead_id = None
    st.session_state.scroll_to_workspace = False

    for puzzle_id in first_case.puzzles:
        st.session_state.pop(f"answer_{puzzle_id}", None)


def select_puzzle(puzzle_id: str) -> None:
    if st.session_state.get("last_discovered_lead_id") != puzzle_id:
        st.session_state.last_discovered_lead_id = None
    st.session_state.selected_puzzle_id = puzzle_id
    st.session_state.scroll_to_workspace = True


@st.fragment(run_every="1s")
def render_countdown(game_state) -> None:
    """Refresh the display while the engine owns countdown calculations."""
    remaining_seconds = get_remaining_time(game_state)
    minutes, seconds = divmod(remaining_seconds, 60)
    st.metric("Time remaining", f"{minutes:02}:{seconds:02}", border=True)

    if remaining_seconds == 0:
        st.rerun()


def render_performance_summary(game_state) -> None:
    summary = get_performance_summary(game_state)
    minutes, seconds = divmod(summary["time_taken_seconds"], 60)

    st.subheader("Performance summary")
    with st.container(horizontal=True):
        st.metric("Final score", summary["score"], border=True)
        st.metric("Attempts", summary["attempts"], border=True)
        st.metric("Hints used", summary["hints_used"], border=True)
        st.metric("Time taken", f"{minutes:02}:{seconds:02}", border=True)


def render_leads(leads: list[str]) -> None:
    st.subheader("Discovered leads")
    if not leads:
        st.info("No leads have been discovered yet.")
        return

    for lead_number, lead in enumerate(leads, start=1):
        with st.container(border=True):
            st.markdown(f"**Lead {lead_number}**")
            st.write(lead)


def render_puzzle_grid(game_state) -> None:
    st.subheader("Investigation files")
    puzzle_grid = st.grid(2, min_column_width=250)

    for puzzle in first_case.puzzles.values():
        if puzzle.id in game_state.solved_puzzle_ids:
            status = "Solved"
            button_disabled = False
        elif puzzle.id in game_state.available_puzzle_ids:
            status = "Available"
            button_disabled = False
        else:
            status = "Locked"
            button_disabled = True

        status_color = {
            "Available": "green",
            "Locked": "gray",
            "Solved": "blue",
        }[status]

        with puzzle_grid:
            with st.container(border=True):
                st.markdown(f"**{puzzle.title}**")
                st.badge(status, color=status_color)
                st.button(
                    f"Inspect {puzzle.title}",
                    key=f"inspect_{puzzle.id}",
                    disabled=button_disabled,
                    on_click=select_puzzle,
                    args=(puzzle.id,),
                    width="stretch",
                )


def render_workspace(game_state, selected_puzzle_id: str | None) -> None:
    with st.container(border=True):
        st.subheader("Investigation workspace")
        if selected_puzzle_id is None:
            st.info("Select an available or solved investigation file to inspect it.")
            return

        selected_puzzle = first_case.puzzles[selected_puzzle_id]
        st.markdown(f"### {selected_puzzle.title}")
        st.write(selected_puzzle.description)

        puzzle_feedback = st.session_state.setdefault("puzzle_feedback", {})
        puzzle_hints = st.session_state.setdefault("puzzle_hints", {})
        feedback = puzzle_feedback.get(selected_puzzle_id)

        if selected_puzzle_id in game_state.solved_puzzle_ids:
            if feedback:
                message_type, message = feedback
                getattr(st, message_type)(message)
            else:
                st.success("This investigation file is solved.")
        else:
            with st.form(f"answer_form_{selected_puzzle_id}"):
                answer = st.text_input(
                    "Your answer",
                    key=f"answer_{selected_puzzle_id}",
                )
                submitted = st.form_submit_button(
                    "Submit answer",
                    type="primary",
                )

            if submitted:
                if not answer.strip():
                    puzzle_feedback[selected_puzzle_id] = (
                        "info",
                        "Enter an answer before submitting.",
                    )
                else:
                    result = submit_answer(
                        first_case,
                        game_state,
                        selected_puzzle_id,
                        answer,
                    )

                    if result in {"correct", "case_completed"}:
                        puzzle_feedback[selected_puzzle_id] = (
                            "success",
                            "Correct. This file is solved and new evidence is available.",
                        )
                        st.session_state.last_discovered_lead_id = (
                            selected_puzzle_id
                        )
                    elif result == "incorrect":
                        puzzle_feedback[selected_puzzle_id] = (
                            "error",
                            "That answer is incorrect. Review the evidence and try again.",
                        )
                    elif result == "time_expired":
                        puzzle_feedback[selected_puzzle_id] = (
                            "error",
                            "Time has expired. The case is closed.",
                        )
                    elif result == "already_solved":
                        puzzle_feedback[selected_puzzle_id] = (
                            "info",
                            "This investigation file is already solved.",
                        )
                    else:
                        puzzle_feedback[selected_puzzle_id] = (
                            "warning",
                            "This investigation file is locked.",
                        )
                st.rerun()

            feedback = puzzle_feedback.get(selected_puzzle_id)
            if feedback:
                message_type, message = feedback
                getattr(st, message_type)(message)

            if st.button("Request hint", key=f"hint_{selected_puzzle_id}"):
                hint_result = request_hint(
                    first_case,
                    game_state,
                    selected_puzzle_id,
                )
                hint_messages = {
                    "locked": ("warning", "This investigation file is locked."),
                    "already_solved": ("info", "This file is already solved."),
                    "hint_already_used": ("info", "You have already used this hint."),
                    "no_hint_available": ("info", "No hint is available for this file."),
                    "case_completed": ("info", "The case has already been completed."),
                    "time_expired": ("error", "Time has expired. The case is closed."),
                }
                if hint_result in hint_messages:
                    puzzle_hints[selected_puzzle_id] = hint_messages[hint_result]
                else:
                    puzzle_hints[selected_puzzle_id] = ("info", hint_result)
                st.rerun()

            hint_feedback = puzzle_hints.get(selected_puzzle_id)
            if hint_feedback:
                message_type, message = hint_feedback
                getattr(st, message_type)(message)

        if st.session_state.get("last_discovered_lead_id") == selected_puzzle_id:
            st.info(f"Newly discovered lead: {selected_puzzle.lead}")


st.title("CASEFILE")
st.write("Examine the evidence, follow the leads, and solve the case.")

st.header(first_case.title)
with st.container(border=True):
    st.markdown(
        "**Case briefing:** Dr. Elias Voss has disappeared from the facility. "
        "Examine the investigation files and follow the evidence."
    )
    st.markdown(f"**Initial clue:** {first_case.initial_clue}")

if "game_state" not in st.session_state:
    st.session_state.game_state = None

game_state = st.session_state.game_state

if game_state is None:
    st.button("Start Case", on_click=start_new_case, key="start_case")
    st.info("No case is currently active. Start the case to begin.")
else:
    get_remaining_time(game_state)

    if game_state.completed:
        st.success("Case solved. Dr. Voss's disappearance has been explained.")
        render_performance_summary(game_state)
        render_leads(game_state.discovered_leads)
        st.button("Play again", on_click=start_new_case, key="replay_completed")
    elif game_state.failed:
        st.error("Case failed. Time expired before the investigation was complete.")
        render_performance_summary(game_state)
        render_leads(game_state.discovered_leads)
        st.button("Try again", on_click=start_new_case, key="replay_failed")
    else:
        with st.container(horizontal=True):
            render_countdown(game_state)
            st.metric("Score", game_state.score, border=True)
            st.metric("Attempts", game_state.attempts, border=True)
            st.metric("Hints used", game_state.hints_used, border=True)

        render_puzzle_grid(game_state)

        selected_puzzle_id = st.session_state.get("selected_puzzle_id")
        if selected_puzzle_id not in game_state.available_puzzle_ids:
            selected_puzzle_id = None
            st.session_state.selected_puzzle_id = None

        st.html('<div id="investigation-workspace"></div>')
        render_workspace(game_state, selected_puzzle_id)

        if st.session_state.pop("scroll_to_workspace", False):
            st.html(
                """<script>
                document.getElementById("investigation-workspace")?.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
                </script>""",
                unsafe_allow_javascript=True,
            )

        render_leads(game_state.discovered_leads)
