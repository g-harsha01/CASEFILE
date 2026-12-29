"""SQLite storage for paused investigations and finished run history."""

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
from typing import Iterator

from game.engine import Case, GameState, get_performance_summary


SCHEMA_VERSION = 1
DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "casefile.sqlite3"


class PersistenceError(RuntimeError):
    """Raised when local investigation data cannot be read or written."""


class SavedDataError(PersistenceError):
    """Raised when a saved investigation is malformed or incompatible."""


@contextmanager
def _database(database_path: str | Path) -> Iterator[sqlite3.Connection]:
    connection = None
    try:
        connection = sqlite3.connect(str(database_path), timeout=10)
        connection.row_factory = sqlite3.Row
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise PersistenceError(
                f"Database version {version} is newer than supported version {SCHEMA_VERSION}."
            )
        if version == 0:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS saved_investigations (
                    run_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    case_title TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    saved_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS completed_records (
                    run_id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    case_title TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('completed', 'failed')),
                    score INTEGER NOT NULL,
                    attempts INTEGER NOT NULL,
                    hints_used INTEGER NOT NULL,
                    time_taken_seconds INTEGER NOT NULL,
                    finished_at TEXT NOT NULL
                );
                PRAGMA user_version = 1;
                """
            )
        yield connection
    except PersistenceError:
        raise
    except (sqlite3.DatabaseError, OSError) as exc:
        raise PersistenceError(f"Local investigation storage is unavailable: {exc}") from exc
    finally:
        if connection is not None:
            connection.close()


def initialize_database(database_path: str | Path = DEFAULT_DATABASE_PATH) -> None:
    """Create the small local schema or validate its stored schema version."""
    with _database(database_path):
        pass


def _state_payload(case: Case, state: GameState) -> str:
    if not state.paused:
        raise SavedDataError("Pause the investigation before saving it.")
    if state.completed or state.failed:
        raise SavedDataError("Finished investigations belong in history, not saved games.")

    payload = {
        "schema_version": SCHEMA_VERSION,
        "case_id": case.id,
        "run_id": state.run_id,
        "available_puzzle_ids": sorted(state.available_puzzle_ids),
        "solved_puzzle_ids": sorted(state.solved_puzzle_ids),
        "discovered_leads": list(state.discovered_leads),
        "hinted_puzzle_ids": sorted(state.hinted_puzzle_ids),
        "attempts": state.attempts,
        "hints_used": state.hints_used,
        "score": state.score,
        "time_limit_seconds": state.time_limit_seconds,
        "elapsed_seconds": state.elapsed_before_current_start,
        "remaining_seconds": state.paused_remaining_seconds,
        "completed": state.completed,
        "failed": state.failed,
        "paused": state.paused,
    }
    return json.dumps(payload, separators=(",", ":"))


def save_investigation(
    case: Case,
    state: GameState,
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> None:
    payload = _state_payload(case, state)
    saved_at = datetime.now(timezone.utc).isoformat()
    with _database(database_path) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO saved_investigations(run_id, case_id, case_title, payload, saved_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    case_id = excluded.case_id,
                    case_title = excluded.case_title,
                    payload = excluded.payload,
                    saved_at = excluded.saved_at
                """,
                (state.run_id, case.id, case.title, payload, saved_at),
            )


def list_saved_investigations(
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> list[dict]:
    with _database(database_path) as connection:
        rows = connection.execute(
            "SELECT run_id, case_id, case_title, saved_at FROM saved_investigations ORDER BY saved_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def _restore_state(
    case: Case, payload_text: str, expected_run_id: str | None = None
) -> GameState:
    try:
        payload = json.loads(payload_text)
        if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA_VERSION:
            raise SavedDataError("This save uses an unsupported data version.")
        if payload.get("case_id") != case.id:
            raise SavedDataError("This save belongs to a different case.")

        puzzle_ids = set(case.puzzles)
        set_fields = (
            "available_puzzle_ids", "solved_puzzle_ids", "hinted_puzzle_ids"
        )
        values = {}
        for name in set_fields:
            raw = payload[name]
            if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
                raise SavedDataError(f"Saved field {name!r} is malformed.")
            values[name] = set(raw)
            if not values[name].issubset(puzzle_ids):
                raise SavedDataError(f"Saved field {name!r} refers to unknown puzzles.")

        leads = payload["discovered_leads"]
        if not isinstance(leads, list) or not all(isinstance(item, str) for item in leads):
            raise SavedDataError("Saved discovered leads are malformed.")
        attempts = payload["attempts"]
        hints_used = payload["hints_used"]
        score = payload["score"]
        time_limit = payload["time_limit_seconds"]
        elapsed = payload["elapsed_seconds"]
        remaining = payload["remaining_seconds"]
        if any(type(value) is not int or value < 0 for value in (attempts, hints_used, score)):
            raise SavedDataError("Saved score or counters are malformed.")
        if type(time_limit) is not int or time_limit <= 0 or time_limit != case.time_limit_seconds:
            raise SavedDataError("The saved timer settings do not match this case version.")
        if not isinstance(elapsed, (int, float)) or not math.isfinite(elapsed) or elapsed < 0:
            raise SavedDataError("Saved elapsed time is malformed.")
        if not isinstance(remaining, (int, float)) or not math.isfinite(remaining) or remaining < 0:
            raise SavedDataError("Saved remaining time is malformed.")
        if elapsed > time_limit or not math.isclose(
            float(elapsed) + float(remaining), time_limit, abs_tol=0.001
        ):
            raise SavedDataError("Saved elapsed and remaining time do not agree.")
        if type(payload["paused"]) is not bool or not payload["paused"]:
            raise SavedDataError("The saved investigation was not paused safely.")
        if type(payload["completed"]) is not bool or type(payload["failed"]) is not bool:
            raise SavedDataError("Saved completion status is malformed.")
        if payload["completed"] or payload["failed"]:
            raise SavedDataError("Finished investigations cannot be resumed as active saves.")
        run_id = payload["run_id"]
        if not isinstance(run_id, str) or not run_id:
            raise SavedDataError("Saved run ID is malformed.")
        if expected_run_id is not None and run_id != expected_run_id:
            raise SavedDataError("Saved run ID does not match its database record.")
    except SavedDataError:
        raise
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SavedDataError("The saved investigation is incomplete or corrupted.") from exc

    return GameState(
        **values,
        discovered_leads=leads,
        attempts=attempts,
        hints_used=hints_used,
        score=score,
        started_at=None,
        completed_at=None,
        time_limit_seconds=time_limit,
        elapsed_before_current_start=float(elapsed),
        paused=True,
        paused_remaining_seconds=float(remaining),
        run_id=run_id,
        completed=False,
        failed=False,
    )


def load_saved_investigation(
    case: Case,
    database_path: str | Path = DEFAULT_DATABASE_PATH,
    run_id: str | None = None,
) -> GameState:
    with _database(database_path) as connection:
        if run_id is None:
            row = connection.execute(
                "SELECT run_id, payload FROM saved_investigations WHERE case_id = ? ORDER BY saved_at DESC LIMIT 1",
                (case.id,),
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT run_id, payload FROM saved_investigations WHERE case_id = ? AND run_id = ?",
                (case.id, run_id),
            ).fetchone()
    if row is None:
        raise SavedDataError("No saved investigation exists for this case.")
    return _restore_state(case, row["payload"], row["run_id"])


def delete_saved_investigation(
    run_id: str,
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> bool:
    with _database(database_path) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM saved_investigations WHERE run_id = ?", (run_id,)
            )
    return cursor.rowcount > 0


def record_finished_investigation(
    case: Case,
    state: GameState,
    database_path: str | Path = DEFAULT_DATABASE_PATH,
) -> None:
    if not (state.completed or state.failed):
        raise ValueError("Only completed or failed investigations can be recorded.")
    summary = get_performance_summary(state)
    with _database(database_path) as connection:
        with connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO completed_records(
                    run_id, case_id, case_title, status, score, attempts,
                    hints_used, time_taken_seconds, finished_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    state.run_id,
                    case.id,
                    case.title,
                    summary["status"],
                    summary["score"],
                    summary["attempts"],
                    summary["hints_used"],
                    summary["time_taken_seconds"],
                    datetime.now(timezone.utc).isoformat(),
                ),
            )


def list_history(database_path: str | Path = DEFAULT_DATABASE_PATH) -> list[dict]:
    with _database(database_path) as connection:
        rows = connection.execute(
            """
            SELECT run_id, case_id, case_title, status, score, attempts,
                   hints_used, time_taken_seconds, finished_at
            FROM completed_records ORDER BY finished_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def best_scores(database_path: str | Path = DEFAULT_DATABASE_PATH) -> dict[str, int]:
    with _database(database_path) as connection:
        rows = connection.execute(
            "SELECT case_id, MAX(score) AS best_score FROM completed_records GROUP BY case_id"
        ).fetchall()
    return {row["case_id"]: row["best_score"] for row in rows}
