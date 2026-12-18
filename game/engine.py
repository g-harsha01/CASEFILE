
from dataclasses import dataclass, field



@dataclass(frozen=True)
class Puzzle:
    id: str
    title: str
    description: str
    answer: str
    lead: str
    hint: str = ""
    unlocks: tuple[str, ...] = ()


@dataclass(frozen=True)
class Case:
    title: str
    initial_clue: str
    starting_puzzle_id: str
    puzzles: dict[str, Puzzle]


@dataclass
class GameState:
    available_puzzle_ids: set[str] = field(default_factory=set)
    solved_puzzle_ids: set[str] = field(default_factory=set)
    discovered_leads: list[str] = field(default_factory=list)
    hinted_puzzle_ids: set[str] = field(default_factory=set)

    attempts: int = 0
    hints_used: int = 0
    score: int = 0

    completed: bool = False


def start_case(case: Case) -> GameState:
    if case.starting_puzzle_id not in case.puzzles:
        raise ValueError("Starting puzzle does not exist.")

    return GameState(
        available_puzzle_ids={case.starting_puzzle_id}
    )

def request_hint(
    case: Case,
    state: GameState,
    puzzle_id: str
) -> str:

    if puzzle_id not in case.puzzles:
        raise ValueError("Puzzle does not exist.")

    if state.completed:
        return "case_completed"

    if puzzle_id not in state.available_puzzle_ids:
        return "locked"

    if puzzle_id in state.solved_puzzle_ids:
        return "already_solved"

    if state.hints_used > 0 and puzzle_id in state.hinted_puzzle_ids:
        return "hint_already_used"

    puzzle = case.puzzles[puzzle_id]

    if not puzzle.hint:
        return "no_hint_available"

    state.hints_used += 1
    state.hinted_puzzle_ids.add(puzzle_id)
    state.score = max(0, state.score - 25)

    return puzzle.hint

def submit_answer(
    case: Case,
    state: GameState,
    puzzle_id: str,
    answer: str
) -> str:

    if puzzle_id not in case.puzzles:
        raise ValueError("Puzzle does not exist.")

    if state.completed:
        return "case_completed"

    if puzzle_id not in state.available_puzzle_ids:
        return "locked"

    if puzzle_id in state.solved_puzzle_ids:
        return "already_solved"

    puzzle = case.puzzles[puzzle_id]
    state.attempts += 1

    if answer.strip().casefold() != puzzle.answer.casefold():
        state.score = max(0, state.score - 10)
        return "incorrect"

    state.score += 100
    state.solved_puzzle_ids.add(puzzle_id)
    state.discovered_leads.append(puzzle.lead)
    state.available_puzzle_ids.update(puzzle.unlocks)

    if len(state.solved_puzzle_ids) == len(case.puzzles):
        state.completed = True
        return "case_completed"

    return "correct"
