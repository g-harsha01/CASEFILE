
from game.engine import start_case, submit_answer, request_hint
from cases.first_case import first_case


def test_only_starting_puzzle_is_available():
    state = start_case(first_case)

    assert state.available_puzzle_ids == {"research_notes"}
    assert state.solved_puzzle_ids == set()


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