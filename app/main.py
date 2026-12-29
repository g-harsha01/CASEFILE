import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cases.registry import CASES, progression_unlocks
from game.engine import (
    get_performance_summary,
    get_remaining_time,
    pause_case,
    request_hint,
    resume_case,
    start_case,
    submit_answer,
)
from game.persistence import (
    PersistenceError,
    SavedDataError,
    best_scores,
    delete_saved_investigation,
    initialize_database,
    list_history,
    list_saved_investigations,
    load_saved_investigation,
    record_finished_investigation,
    save_investigation,
)


st.set_page_config(page_title="CASEFILE | Investigation", layout="wide")

try:
    initialize_database()
    storage_available = True
    storage_startup_error = None
except PersistenceError as error:
    storage_available = False
    storage_startup_error = str(error)


def start_new_case(case_id: str) -> None:
    """Create a fresh game and clear interface state from the previous run."""
    case = CASES[case_id]
    st.session_state.active_case_id = case_id
    st.session_state.game_state = start_case(case)
    st.session_state.selected_puzzle_id = case.starting_puzzle_id
    st.session_state.puzzle_feedback = {}
    st.session_state.puzzle_hints = {}
    st.session_state.last_discovered_lead_id = None
    st.session_state.scroll_to_workspace = False

    for registered_case in CASES.values():
        for puzzle_id in registered_case.puzzles:
            st.session_state.pop(f"answer_{puzzle_id}", None)


def resume_saved_case(case_id: str, run_id: str) -> None:
    case = CASES[case_id]
    saved_state = load_saved_investigation(case, run_id=run_id)
    if not resume_case(saved_state):
        raise SavedDataError("This saved investigation cannot be resumed.")
    st.session_state.active_case_id = case_id
    st.session_state.game_state = saved_state
    st.session_state.selected_puzzle_id = next(
        (
            puzzle_id
            for puzzle_id in case.puzzles
            if puzzle_id in saved_state.available_puzzle_ids
            and puzzle_id not in saved_state.solved_puzzle_ids
        ),
        case.starting_puzzle_id,
    )
    st.session_state.puzzle_feedback = {}
    st.session_state.puzzle_hints = {}
    st.session_state.last_discovered_lead_id = None
    st.session_state.scroll_to_workspace = False


def return_to_case_selection() -> None:
    st.session_state.game_state = None
    st.session_state.active_case_id = None
    st.session_state.selected_puzzle_id = None


def render_saved_investigations() -> None:
    st.subheader("Saved investigations")
    if not storage_available:
        st.info("Saved investigations are unavailable until local storage can be opened.")
        return
    try:
        saved_runs = list_saved_investigations()
    except PersistenceError as error:
        st.error(f"Could not read saved investigations: {error}")
        return

    if not saved_runs:
        st.info("No saved investigations yet.")
        return

    if st.session_state.get("confirm_delete_run_id") not in {
        saved["run_id"] for saved in saved_runs
    }:
        st.session_state.confirm_delete_run_id = None

    for saved in saved_runs:
        case = CASES.get(saved["case_id"])
        with st.container(border=True):
            st.markdown(f"**{saved['case_title']}**")
            st.caption(f"Saved {saved['saved_at']}")
            if case is None:
                st.warning("This case is no longer available. Delete this incompatible save to remove it.")
            elif st.button(
                "Resume investigation",
                key=f"resume_{saved['run_id']}",
                disabled=not storage_available,
            ):
                try:
                    resume_saved_case(saved["case_id"], saved["run_id"])
                    st.rerun()
                except (PersistenceError, KeyError) as error:
                    st.error(f"Could not resume this investigation: {error}")

            if st.session_state.get("confirm_delete_run_id") == saved["run_id"]:
                st.warning("Delete this saved investigation? This cannot be undone.")
                with st.container(horizontal=True):
                    if st.button("Confirm delete", key=f"confirm_delete_{saved['run_id']}"):
                        try:
                            delete_saved_investigation(saved["run_id"])
                            st.session_state.confirm_delete_run_id = None
                            st.rerun()
                        except PersistenceError as error:
                            st.error(f"Could not delete this save: {error}")
                    if st.button("Keep save", key=f"cancel_delete_{saved['run_id']}"):
                        st.session_state.confirm_delete_run_id = None
                        st.rerun()
            elif st.button("Delete saved investigation", key=f"delete_{saved['run_id']}"):
                st.session_state.confirm_delete_run_id = saved["run_id"]
                st.rerun()


def render_player_history(history: list[dict], saved_count: int = 0) -> None:
    st.subheader("Player history")
    completed_count = sum(row["status"] == "completed" for row in history)
    st.caption(
        f"Cases attempted: {len(history) + saved_count} · "
        f"Cases completed: {completed_count}"
    )
    if not history:
        st.info("Finished investigations will appear here.")
        return

    for record in history:
        minutes, seconds = divmod(record["time_taken_seconds"], 60)
        with st.container(border=True):
            st.markdown(f"**{record['case_title']}** — {record['status'].replace('_', ' ').title()}")
            st.caption(
                f"Score: {record['score']} · Time: {minutes:02}:{seconds:02} · "
                f"Attempts: {record['attempts']} · Hints: {record['hints_used']} · "
                f"Finished: {record['finished_at']}"
            )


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


def render_puzzle_grid(case, game_state) -> None:
    st.subheader("Investigation files")
    puzzle_grid = st.grid(2, min_column_width=250)

    for puzzle in case.puzzles.values():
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


def render_workspace(case, game_state, selected_puzzle_id: str | None) -> None:
    with st.container(border=True):
        st.subheader("Investigation workspace")
        if selected_puzzle_id is None:
            st.info("Select an available or solved investigation file to inspect it.")
            return

        selected_puzzle = case.puzzles[selected_puzzle_id]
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
                        case,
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
                    case,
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

st.session_state.setdefault("game_state", None)
st.session_state.setdefault("active_case_id", None)
st.session_state.setdefault("selected_puzzle_id", None)
if storage_startup_error:
    st.error(f"Local storage is unavailable: {storage_startup_error}")

game_state = st.session_state.game_state

if game_state is None:
    if st.session_state.pop("storage_message", None):
        st.success("Investigation saved and paused. You can resume it from this screen.")
    st.session_state.pop("storage_error", None)
    st.header("Choose an investigation")
    st.write("Select a case to review its briefing and begin a fresh investigation.")
    try:
        history = list_history() if storage_available else []
        saved_runs = list_saved_investigations() if storage_available else []
        scores = best_scores() if storage_available else {}
    except PersistenceError as error:
        history, saved_runs, scores = [], [], {}
        st.error(f"Local player data could not be loaded: {error}")

    with st.expander("Saved investigations", expanded=bool(saved_runs)):
        render_saved_investigations()

    completed_case_ids = {row["case_id"] for row in history if row["status"] == "completed"}
    unlocked_case_ids = progression_unlocks(completed_case_ids)
    for case in CASES.values():
        with st.container(border=True):
            st.subheader(case.title)
            st.write(case.description)
            if case.id in unlocked_case_ids:
                availability = "Available · progression unlocked"
            elif case.id == "missing_researcher":
                availability = "Available · starter case"
            else:
                availability = "Available now · also unlocked by completing The Missing Researcher"
            best_score = scores.get(case.id)
            best_text = str(best_score) if best_score is not None else "No finished runs"
            st.caption(
                f"Difficulty: {case.difficulty} · Estimated time: {case.estimated_minutes} minutes · "
                f"{availability} · Best score: {best_text}"
            )
            st.button(
                f"Start {case.title}",
                key=f"start_{case.id}",
                on_click=start_new_case,
                args=(case.id,),
                type="primary",
            )
    with st.expander("Player history", expanded=bool(history)):
        render_player_history(history, len(saved_runs))
else:
    case = CASES[st.session_state.active_case_id]
    if game_state.completed or game_state.failed:
        if storage_available:
            try:
                record_finished_investigation(case, game_state)
                delete_saved_investigation(game_state.run_id)
            except PersistenceError as error:
                st.error(f"Could not save this run to player history: {error}")

    st.header(case.title)
    with st.container(border=True):
        st.markdown(f"**Case briefing:** {case.briefing}")
        st.markdown(f"**Initial clue:** {case.initial_clue}")

    get_remaining_time(game_state)

    if game_state.completed:
        st.success(f"Case solved. {case.final_solution}")
        render_performance_summary(game_state)
        render_leads(game_state.discovered_leads)
        st.button("Play again", on_click=start_new_case, args=(case.id,), key="replay_completed")
        st.button(
            "Choose another case",
            key="choose_after_completion",
            on_click=return_to_case_selection,
        )
    elif game_state.failed:
        st.error("Case failed. Time expired before the investigation was complete.")
        render_performance_summary(game_state)
        render_leads(game_state.discovered_leads)
        st.button("Try again", on_click=start_new_case, args=(case.id,), key="replay_failed")
        st.button(
            "Choose another case",
            key="choose_after_failure",
            on_click=return_to_case_selection,
        )
    elif game_state.paused:
        st.info("This investigation is paused.")
        if error := st.session_state.get("storage_error"):
            st.error(error)
        if st.button("Resume investigation", key="resume_after_save_error"):
            if resume_case(game_state):
                st.session_state.storage_error = None
                st.rerun()
    else:
        with st.container(horizontal=True):
            render_countdown(game_state)
            st.metric("Score", game_state.score, border=True)
            st.metric("Attempts", game_state.attempts, border=True)
            st.metric("Hints used", game_state.hints_used, border=True)

        if st.button(
            "Save and exit investigation",
            key="save_and_exit",
            disabled=not storage_available,
        ):
            if pause_case(game_state):
                try:
                    save_investigation(case, game_state)
                    st.session_state.game_state = None
                    st.session_state.active_case_id = None
                    st.session_state.selected_puzzle_id = None
                    st.session_state.storage_message = True
                except PersistenceError as error:
                    st.session_state.storage_error = (
                        f"The timer is paused, but the save failed: {error}"
                    )
                st.rerun()
            else:
                st.rerun()

        render_puzzle_grid(case, game_state)

        selected_puzzle_id = st.session_state.get("selected_puzzle_id")
        if selected_puzzle_id not in game_state.available_puzzle_ids:
            selected_puzzle_id = None
            st.session_state.selected_puzzle_id = None

        st.html('<div id="investigation-workspace"></div>')
        render_workspace(case, game_state, selected_puzzle_id)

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
