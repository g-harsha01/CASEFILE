from dataclasses import replace

from cases.first_case import first_case
from cases.registry import CASES, progression_unlocks, validate_cases
from cases.second_case import second_case
from game.engine import start_case, submit_answer


def test_registered_cases_are_valid_and_have_distinct_ids():
    assert validate_cases(CASES) == []
    assert len({case.id for case in CASES.values()}) == len(CASES)


def test_progression_records_second_case_unlock_without_gating_it():
    assert set(CASES) == {first_case.id, second_case.id}
    assert progression_unlocks(set()) == set()
    assert progression_unlocks({first_case.id}) == {second_case.id}


def test_validator_reports_invalid_start_and_unknown_unlock():
    invalid = replace(
        second_case,
        starting_puzzle_id="missing",
        puzzles={
            **second_case.puzzles,
            "foundry_receipt": replace(
                second_case.puzzles["foundry_receipt"],
                unlocks=("unknown_puzzle",),
            ),
        },
    )
    errors = validate_cases({invalid.id: invalid})

    assert any("invalid starting puzzle" in error for error in errors)
    assert any("unknown puzzle" in error for error in errors)


def test_validator_reports_duplicate_case_ids():
    duplicate = replace(second_case, id=first_case.id)

    errors = validate_cases({first_case.id: first_case, "duplicate": duplicate})

    assert any("Duplicate case ID" in error for error in errors)


def test_second_case_is_playable_to_completion():
    state = start_case(second_case)
    answers = {
        "foundry_receipt": "318",
        "workshop_log": "NIA",
        "ferry_manifest": "23:50",
        "final_deduction": "MAINLAND FOUNDRY",
    }

    for puzzle_id, answer in answers.items():
        result = submit_answer(second_case, state, puzzle_id, answer)

    assert result == "case_completed"
    assert len(state.discovered_leads) == 4


def test_starting_another_case_uses_its_own_fresh_state():
    first_state = start_case(first_case)
    first_state.score = 100
    first_state.discovered_leads.append("old lead")
    second_state = start_case(second_case)

    assert second_state.available_puzzle_ids == {"foundry_receipt"}
    assert second_state.score == 0
    assert second_state.discovered_leads == []
    assert second_state.time_limit_seconds == second_case.time_limit_seconds
