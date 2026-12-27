
from game.engine import (
    check_time_expiry,
    get_elapsed_time,
    get_performance_summary,
    get_remaining_time,
    is_time_expired,
    request_hint,
    start_case,
    submit_answer,
)
from cases.first_case import first_case


def test_only_starting_puzzle_is_available():
    state = start_case(first_case)

    assert state.available_puzzle_ids == {"research_notes"}
    assert state.solved_puzzle_ids == set()


def test_starting_a_case_again_creates_fresh_state(monkeypatch):
    timestamps = iter((100.0, 250.0))
    monkeypatch.setattr("game.engine.time.monotonic", lambda: next(timestamps))

    old_state = start_case(first_case)
    old_state.score = 250
    old_state.attempts = 4
    old_state.hints_used = 2
    old_state.solved_puzzle_ids.add("research_notes")

    new_state = start_case(first_case)

    assert new_state is not old_state
    assert new_state.started_at == 250.0
    assert new_state.time_limit_seconds == 600
    assert new_state.available_puzzle_ids == {"research_notes"}
    assert new_state.solved_puzzle_ids == set()
    assert new_state.score == 0
    assert new_state.attempts == 0
    assert new_state.hints_used == 0


def test_incorrect_answer_does_not_unlock_puzzle():
    state = start_case(first_case)

    result = submit_answer(
        first_case,
        state,
        "research_notes",
        "WRONG"
    )

    assert result == "incorrect"
    assert state.solved_puzzle_ids == set()
    assert state.available_puzzle_ids == {"research_notes"}


def test_blank_answer_is_counted_as_incorrect_by_engine():
    state = start_case(first_case)

    result = submit_answer(first_case, state, "research_notes", "   ")

    assert result == "incorrect"
    assert state.attempts == 1
    assert state.score == 0
    assert state.solved_puzzle_ids == set()


def test_correct_answer_unlocks_next_puzzle():
    state = start_case(first_case)

    result = submit_answer(
        first_case,
        state,
        "research_notes",
        "MIRA"
    )

    assert result == "correct"
    assert "research_notes" in state.solved_puzzle_ids
    assert "security_records" in state.available_puzzle_ids


def test_duplicate_submission_for_solved_puzzle_has_no_side_effects():
    state = start_case(first_case)
    submit_answer(first_case, state, "research_notes", "MIRA")
    score_after_first_answer = state.score
    attempts_after_first_answer = state.attempts
    leads_after_first_answer = list(state.discovered_leads)

    result = submit_answer(first_case, state, "research_notes", "MIRA")

    assert result == "already_solved"
    assert state.score == score_after_first_answer
    assert state.attempts == attempts_after_first_answer
    assert state.discovered_leads == leads_after_first_answer


def test_locked_puzzle_cannot_be_accessed():
    state = start_case(first_case)

    result = submit_answer(
        first_case,
        state,
        "security_records",
        "0427"
    )

    assert result == "locked"
    assert state.solved_puzzle_ids == set()


def test_complete_case():
    state = start_case(first_case)

    answers = {
        "research_notes": "MIRA",
        "security_records": "0427",
        "archived_messages": "NORTH",
        "final_deduction": "MIRA SEN"
    }

    for puzzle_id, answer in answers.items():
        result = submit_answer(
            first_case,
            state,
            puzzle_id,
            answer
        )

    assert result == "case_completed"
    assert state.completed is True
    assert len(state.solved_puzzle_ids) == 4

def test_correct_answer_awards_points():
    state = start_case(first_case)

    result = submit_answer(
        first_case,
        state,
        "research_notes",
        "MIRA"
    )

    assert result == "correct"
    assert state.score == 100


def test_incorrect_answer_deducts_points():
    state = start_case(first_case)
    state.score = 100

    result = submit_answer(
        first_case,
        state,
        "research_notes",
        "WRONG"
    )

    assert result == "incorrect"
    assert state.score == 90


def test_score_cannot_be_negative():
    state = start_case(first_case)

    submit_answer(
        first_case,
        state,
        "research_notes",
        "WRONG"
    )

    assert state.score == 0


def test_hint_reduces_score():
    state = start_case(first_case)
    state.score = 100

    hint = request_hint(
        first_case,
        state,
        "research_notes"
    )

    assert hint == "Think about how the alphabet is numbered, starting with A."
    assert state.score == 75
    assert state.hints_used == 1


def test_score_attempts_and_hint_totals_accumulate_correctly():
    state = start_case(first_case)
    state.score = 60

    assert submit_answer(first_case, state, "research_notes", "WRONG") == "incorrect"
    assert request_hint(first_case, state, "research_notes") == (
        "Think about how the alphabet is numbered, starting with A."
    )
    assert submit_answer(first_case, state, "research_notes", "MIRA") == "correct"

    assert state.score == 125
    assert state.attempts == 2
    assert state.hints_used == 1


def test_hint_can_only_be_used_once_per_puzzle():
    state = start_case(first_case)
    state.score = 100

    request_hint(first_case, state, "research_notes")

    result = request_hint(
        first_case,
        state,
        "research_notes"
    )

    assert result == "hint_already_used"
    assert state.score == 75
    assert state.hints_used == 1


def test_locked_puzzle_hint_cannot_be_requested():
    state = start_case(first_case)

    result = request_hint(
        first_case,
        state,
        "security_records"
    )

    assert result == "locked"
    assert state.hints_used == 0


def test_puzzle_without_hint_returns_no_hint_available():
    state = start_case(first_case)

    # First solve the starting puzzle to unlock security_records.
    submit_answer(
        first_case,
        state,
        "research_notes",
        "MIRA"
    )

    result = request_hint(
        first_case,
        state,
        "security_records"
    )

    assert result == "no_hint_available"
    assert state.hints_used == 0


def test_timer_starts_when_case_begins():
    state = start_case(first_case)

    assert state.started_at is not None
    assert state.completed_at is None


def test_elapsed_time_is_calculated(monkeypatch):
    state = start_case(first_case)

    state.started_at = 100.0

    # Simulate the current time as 150 seconds.
    monkeypatch.setattr("game.engine.time.monotonic", lambda: 150.0)

    assert get_elapsed_time(state) == 50.0


def test_remaining_time_is_calculated(monkeypatch):
    state = start_case(first_case)

    state.started_at = 100.0
    state.time_limit_seconds = 600

    monkeypatch.setattr("game.engine.time.monotonic", lambda: 250.0)

    assert get_remaining_time(state) == 450


def test_timer_expires(monkeypatch):
    state = start_case(first_case)

    state.started_at = 100.0
    state.time_limit_seconds = 600

    monkeypatch.setattr("game.engine.time.monotonic", lambda: 700.0)

    assert is_time_expired(state) is True


def test_remaining_time_reaches_zero_and_marks_case_failed(monkeypatch):
    state = start_case(first_case)
    state.started_at = 100.0
    state.time_limit_seconds = 600
    monkeypatch.setattr("game.engine.time.monotonic", lambda: 700.0)

    assert get_remaining_time(state) == 0
    assert state.failed is True
    assert state.completed_at == 700.0


def test_expired_case_rejects_answer(monkeypatch):
    state = start_case(first_case)

    state.started_at = 100.0
    state.time_limit_seconds = 600

    monkeypatch.setattr("game.engine.time.monotonic", lambda: 700.0)

    result = submit_answer(
        first_case,
        state,
        "research_notes",
        "MIRA"
    )

    assert result == "time_expired"
    assert state.solved_puzzle_ids == set()


def test_completed_case_timer_stops(monkeypatch):
    state = start_case(first_case)

    state.started_at = 100.0
    state.completed_at = 250.0

    monkeypatch.setattr("game.engine.time.monotonic", lambda: 500.0)

    assert get_elapsed_time(state) == 150.0

def test_expired_case_is_marked_failed(monkeypatch):
    state = start_case(first_case)

    monkeypatch.setattr(
        "game.engine.time.monotonic",
        lambda: state.started_at + state.time_limit_seconds + 1
    )

    assert check_time_expiry(state) is True
    assert state.failed is True


def test_timer_freezes_after_case_failure(monkeypatch):
    state = start_case(first_case)

    expiry_time = state.started_at + state.time_limit_seconds + 1
    monkeypatch.setattr(
        "game.engine.time.monotonic",
        lambda: expiry_time
    )

    get_elapsed_time(state)
    elapsed_at_failure = get_elapsed_time(state)

    monkeypatch.setattr(
        "game.engine.time.monotonic",
        lambda: expiry_time + 100
    )

    assert get_elapsed_time(state) == elapsed_at_failure


def test_failed_case_rejects_answers(monkeypatch):
    state = start_case(first_case)
    state.failed = True

    assert submit_answer(
        first_case, state, "research_notes", "MIRA"
    ) == "time_expired"


def test_failed_case_rejects_hints(monkeypatch):
    state = start_case(first_case)
    state.failed = True

    assert request_hint(
        first_case, state, "research_notes"
    ) == "time_expired"


def test_completed_case_rejects_additional_answers_and_hints():
    state = start_case(first_case)
    state.completed = True

    assert submit_answer(
        first_case, state, "research_notes", "MIRA"
    ) == "case_completed"
    assert request_hint(first_case, state, "research_notes") == "case_completed"
    assert state.attempts == 0
    assert state.hints_used == 0

def test_performance_summary_for_active_case():
    state = start_case(first_case)

    state.score = 150
    state.attempts = 3
    state.hints_used = 1

    summary = get_performance_summary(state)

    assert summary["status"] == "in_progress"
    assert summary["score"] == 150
    assert summary["attempts"] == 3
    assert summary["hints_used"] == 1


def test_performance_summary_for_completed_case():
    state = start_case(first_case)

    state.completed = True
    state.completed_at = state.started_at + 120
    state.score = 300
    state.attempts = 4
    state.hints_used = 1

    summary = get_performance_summary(state)

    assert summary["status"] == "completed"
    assert summary["score"] == 300
    assert summary["time_taken_seconds"] == 120


def test_performance_summary_for_failed_case():
    state = start_case(first_case)

    state.failed = True
    state.completed_at = state.started_at + 600
    state.score = 50
    state.attempts = 5

    summary = get_performance_summary(state)

    assert summary["status"] == "failed"
    assert summary["score"] == 50
    assert summary["time_taken_seconds"] == 600
