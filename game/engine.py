
from dataclasses import dataclass, field
import time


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

    started_at: float | None = None
    completed_at: float | None = None
    time_limit_seconds: int = 600

    completed: bool = False
    failed: bool = False


def start_case(case: Case) -> GameState:
    if case.starting_puzzle_id not in case.puzzles:
        raise ValueError("Starting puzzle does not exist.")

    return GameState(
        available_puzzle_ids={case.starting_puzzle_id},
        started_at=time.monotonic()
    )

def check_time_expiry(state: GameState) -> bool:
    if state.completed or state.failed:
        return state.failed

    if state.started_at is None:
        return False

    now = time.monotonic()

    if now - state.started_at >= state.time_limit_seconds:
        state.failed = True
        state.completed_at = now
        return True

    return False

def get_elapsed_time(state: GameState) -> float:
    check_time_expiry(state)

    if state.started_at is None:
        return 0.0

    end_time = (
        state.completed_at
        if state.completed_at is not None
        else time.monotonic()
    )

    return end_time - state.started_at


def get_remaining_time(state: GameState) -> int:
    remaining = state.time_limit_seconds - get_elapsed_time(state)
    return max(0, int(remaining))

def is_time_expired(state: GameState) -> bool:

    return get_remaining_time(state) <= 0

def request_hint(
    case: Case,
    state: GameState,
    puzzle_id: str
) -> str:

    if check_time_expiry(state):
        return "time_expired"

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

    if check_time_expiry(state):
        return "time_expired"
    
    if puzzle_id not in case.puzzles:
        raise ValueError("Puzzle does not exist.")

    if state.completed:
        return "case_completed"

    if is_time_expired(state):
        return "time_expired"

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
        state.completed_at = time.monotonic()
        return "case_completed"
    
    return "correct"


def get_performance_summary(state: GameState) -> dict:
    return {
        "status": (
            "completed" if state.completed
            else "failed" if state.failed
            else "in_progress"
        ),
        "score": state.score,
        "attempts": state.attempts,
        "hints_used": state.hints_used,
        "time_taken_seconds": round(get_elapsed_time(state)),
    }