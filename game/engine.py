
from dataclasses import dataclass, field
import time
import uuid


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
    id: str
    title: str
    description: str
    briefing: str
    difficulty: str
    estimated_minutes: int
    initial_clue: str
    starting_puzzle_id: str
    puzzles: dict[str, Puzzle]
    final_solution: str
    time_limit_seconds: int = 600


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
    elapsed_before_current_start: float = 0.0
    paused: bool = False
    paused_remaining_seconds: float | None = None
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    completed: bool = False
    failed: bool = False


def start_case(case: Case) -> GameState:
    if case.starting_puzzle_id not in case.puzzles:
        raise ValueError("Starting puzzle does not exist.")

    return GameState(
        available_puzzle_ids={case.starting_puzzle_id},
        started_at=time.monotonic(),
        time_limit_seconds=case.time_limit_seconds,
    )

def check_time_expiry(state: GameState) -> bool:
    if state.completed or state.failed:
        return state.failed

    if state.paused or state.started_at is None:
        return False

    now = time.monotonic()

    elapsed = state.elapsed_before_current_start + now - state.started_at
    if elapsed >= state.time_limit_seconds:
        state.failed = True
        state.completed_at = now
        return True

    return False

def get_elapsed_time(state: GameState) -> float:
    check_time_expiry(state)

    if state.started_at is None:
        return state.elapsed_before_current_start

    end_time = (
        state.completed_at
        if state.completed_at is not None
        else time.monotonic()
    )

    return state.elapsed_before_current_start + max(0.0, end_time - state.started_at)


def pause_case(state: GameState) -> bool:
    """Freeze an active timer and keep its exact remaining fractional seconds."""
    if state.completed or state.failed or state.paused:
        return False

    if check_time_expiry(state):
        return False

    if state.started_at is None:
        return False

    now = time.monotonic()
    elapsed_this_segment = max(0.0, now - state.started_at)
    state.elapsed_before_current_start += elapsed_this_segment
    state.paused_remaining_seconds = max(
        0.0, state.time_limit_seconds - state.elapsed_before_current_start
    )
    state.started_at = None
    state.paused = True
    return True


def resume_case(state: GameState) -> bool:
    """Restart an active timer segment without charging time spent paused."""
    if state.completed or state.failed or not state.paused:
        return False

    state.started_at = time.monotonic()
    state.paused = False
    state.paused_remaining_seconds = None
    return True


def get_remaining_time(state: GameState) -> int:
    if state.paused and state.paused_remaining_seconds is not None:
        return max(0, int(state.paused_remaining_seconds))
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

    if state.paused:
        return "paused"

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

    if state.paused:
        return "paused"
    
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
