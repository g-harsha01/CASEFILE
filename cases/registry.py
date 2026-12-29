from game.engine import Case
from cases.first_case import first_case
from cases.second_case import second_case


CASES: dict[str, Case] = {
    first_case.id: first_case,
    second_case.id: second_case,
}

# Both current investigations remain playable immediately. Finishing the first
# also records a progression unlock for the second, without gating access.
CASE_UNLOCKS: dict[str, tuple[str, ...]] = {
    first_case.id: (second_case.id,),
}


def progression_unlocks(completed_case_ids: set[str]) -> set[str]:
    return {
        unlocked_id
        for completed_id in completed_case_ids
        for unlocked_id in CASE_UNLOCKS.get(completed_id, ())
    }


def validate_cases(cases: dict[str, Case]) -> list[str]:
    """Return readable structural problems found in a case registry."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    required_case_fields = (
        "id", "title", "description", "briefing", "difficulty",
        "estimated_minutes", "initial_clue", "starting_puzzle_id",
        "puzzles", "final_solution",
    )

    for registry_key, case in cases.items():
        missing = [name for name in required_case_fields if not getattr(case, name, None)]
        if missing:
            errors.append(f"Case {registry_key!r} is missing: {', '.join(missing)}.")
        if case.id in seen_ids:
            errors.append(f"Duplicate case ID: {case.id!r}.")
        seen_ids.add(case.id)
        if registry_key != case.id:
            errors.append(f"Registry key {registry_key!r} does not match case ID {case.id!r}.")
        if case.starting_puzzle_id not in case.puzzles:
            errors.append(f"Case {case.id!r} has an invalid starting puzzle ID.")
        if not isinstance(case.estimated_minutes, int) or case.estimated_minutes <= 0:
            errors.append(f"Case {case.id!r} has an invalid estimated completion time.")
        if not isinstance(case.time_limit_seconds, int) or case.time_limit_seconds <= 0:
            errors.append(f"Case {case.id!r} has an invalid time limit.")
        puzzle_ids = set(case.puzzles)
        for puzzle_key, puzzle in case.puzzles.items():
            if puzzle_key != puzzle.id:
                errors.append(f"Case {case.id!r} puzzle key {puzzle_key!r} does not match its ID.")
            if not all((puzzle.title, puzzle.description, puzzle.answer, puzzle.lead)):
                errors.append(f"Case {case.id!r} puzzle {puzzle_key!r} is missing required content.")
            for unlocked_id in puzzle.unlocks:
                if unlocked_id not in puzzle_ids:
                    errors.append(f"Case {case.id!r} puzzle {puzzle_key!r} unlocks unknown puzzle {unlocked_id!r}.")
        if case.starting_puzzle_id in case.puzzles:
            incoming = {unlocked for puzzle in case.puzzles.values() for unlocked in puzzle.unlocks}
            if case.starting_puzzle_id in incoming:
                errors.append(f"Case {case.id!r} starting puzzle is also unlocked by another puzzle.")
            reachable = {case.starting_puzzle_id}
            pending = [case.starting_puzzle_id]
            while pending:
                current_id = pending.pop()
                for unlocked_id in case.puzzles[current_id].unlocks:
                    if unlocked_id not in reachable:
                        reachable.add(unlocked_id)
                        pending.append(unlocked_id)
            unreachable = puzzle_ids - reachable
            if unreachable:
                errors.append(f"Case {case.id!r} has unreachable puzzles: {', '.join(sorted(unreachable))}.")

    return errors


def validate_registry() -> None:
    errors = validate_cases(CASES)
    if errors:
        raise ValueError("Invalid case registry:\n" + "\n".join(errors))


validate_registry()
