import sqlite3

import pytest

from cases.first_case import first_case
from game.engine import (
    get_elapsed_time,
    get_remaining_time,
    pause_case,
    resume_case,
    start_case,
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


def test_save_and_restore_preserves_all_game_state_fields(tmp_path, monkeypatch):
    now = [100.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    state = start_case(first_case)
    state.available_puzzle_ids.add("security_records")
    state.solved_puzzle_ids.add("research_notes")
    state.discovered_leads.append(first_case.puzzles["research_notes"].lead)
    state.hinted_puzzle_ids.add("security_records")
    state.attempts = 5
    state.hints_used = 1
    state.score = 375
    state.completed = False
    state.failed = False
    now[0] = 142.25
    assert pause_case(state) is True

    database_path = tmp_path / "casefile.sqlite3"
    save_investigation(first_case, state, database_path)
    restored = load_saved_investigation(first_case, database_path)

    assert restored.run_id == state.run_id
    assert restored.available_puzzle_ids == state.available_puzzle_ids
    assert restored.solved_puzzle_ids == state.solved_puzzle_ids
    assert restored.discovered_leads == state.discovered_leads
    assert restored.hinted_puzzle_ids == state.hinted_puzzle_ids
    assert restored.attempts == 5
    assert restored.hints_used == 1
    assert restored.score == 375
    assert restored.completed is False
    assert restored.failed is False
    assert restored.paused is True
    assert restored.paused_remaining_seconds == pytest.approx(557.75)


def test_paused_timer_resumes_from_same_remaining_time(tmp_path, monkeypatch):
    now = [100.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    state = start_case(first_case)
    now[0] = 145.25
    assert pause_case(state)
    saved_remaining = state.paused_remaining_seconds

    database_path = tmp_path / "casefile.sqlite3"
    save_investigation(first_case, state, database_path)
    now[0] += 10_000
    restored = load_saved_investigation(first_case, database_path)
    assert get_remaining_time(restored) == int(saved_remaining)
    assert resume_case(restored)
    assert get_remaining_time(restored) == int(saved_remaining)

    now[0] += 9.5
    assert get_remaining_time(restored) == int(saved_remaining - 9.5)


def test_repeated_pause_and_resume_cycles_do_not_charge_away_time(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    state = start_case(first_case)

    now[0] = 143.25
    assert pause_case(state)
    first_remaining = state.paused_remaining_seconds
    now[0] = 5_000
    assert get_remaining_time(state) == int(first_remaining)
    assert resume_case(state)

    now[0] = 5_017.5
    assert pause_case(state)
    second_remaining = state.paused_remaining_seconds
    assert second_remaining == pytest.approx(first_remaining - 17.5)
    now[0] = 25_000
    assert get_remaining_time(state) == int(second_remaining)
    assert resume_case(state)

    now[0] = 25_022.5
    assert get_elapsed_time(state) == pytest.approx(83.25)


def test_saved_investigation_survives_database_reinitialization(tmp_path, monkeypatch):
    now = [10.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    state = start_case(first_case)
    now[0] = 24.0
    pause_case(state)
    database_path = tmp_path / "casefile.sqlite3"

    initialize_database(database_path)
    save_investigation(first_case, state, database_path)
    initialize_database(database_path)

    saved = list_saved_investigations(database_path)
    restored = load_saved_investigation(first_case, database_path)
    assert len(saved) == 1
    assert saved[0]["case_id"] == first_case.id
    assert restored.run_id == state.run_id
    assert restored.paused_remaining_seconds == pytest.approx(586.0)


def test_multiple_database_save_resume_cycles_keep_exact_remaining_time(
    tmp_path, monkeypatch
):
    now = [100.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    database_path = tmp_path / "casefile.sqlite3"
    state = start_case(first_case)
    now[0] = 112.25
    pause_case(state)
    first_remaining = state.paused_remaining_seconds
    save_investigation(first_case, state, database_path)

    now[0] = 10_000.0
    state = load_saved_investigation(first_case, database_path, state.run_id)
    resume_case(state)
    now[0] = 10_007.5
    pause_case(state)
    second_remaining = state.paused_remaining_seconds
    save_investigation(first_case, state, database_path)

    now[0] = 20_000.0
    restored_again = load_saved_investigation(first_case, database_path, state.run_id)
    assert second_remaining == pytest.approx(first_remaining - 7.5)
    assert restored_again.paused_remaining_seconds == pytest.approx(second_remaining)
    assert len(list_saved_investigations(database_path)) == 1
    resume_case(restored_again)
    now[0] = 20_012.5
    assert get_remaining_time(restored_again) == int(second_remaining - 12.5)


def test_completed_history_is_idempotent_and_tracks_best_score(tmp_path):
    database_path = tmp_path / "casefile.sqlite3"
    completed = start_case(first_case)
    completed.started_at = 100.0
    completed.completed_at = 145.0
    completed.completed = True
    completed.score = 340
    completed.attempts = 6
    completed.hints_used = 2

    record_finished_investigation(first_case, completed, database_path)
    record_finished_investigation(first_case, completed, database_path)

    history = list_history(database_path)
    assert len(history) == 1
    assert history[0]["status"] == "completed"
    assert history[0]["score"] == 340
    assert history[0]["attempts"] == 6
    assert history[0]["hints_used"] == 2
    assert history[0]["time_taken_seconds"] == 45
    assert best_scores(database_path) == {first_case.id: 340}


def test_failed_history_is_stored_and_best_score_uses_highest_run(tmp_path):
    database_path = tmp_path / "casefile.sqlite3"
    failed = start_case(first_case)
    failed.started_at = 50.0
    failed.completed_at = 650.0
    failed.failed = True
    failed.score = 90
    record_finished_investigation(first_case, failed, database_path)

    completed = start_case(first_case)
    completed.completed = True
    completed.completed_at = completed.started_at + 100
    completed.score = 180
    record_finished_investigation(first_case, completed, database_path)

    assert [row["status"] for row in list_history(database_path)] == ["completed", "failed"]
    assert best_scores(database_path)[first_case.id] == 180


def test_replay_starts_a_fresh_run_after_a_saved_or_finished_run():
    old_state = start_case(first_case)
    old_state.solved_puzzle_ids.add("research_notes")
    old_state.discovered_leads.append("previous lead")
    old_state.score = 200
    old_state.attempts = 4
    old_state.hints_used = 1

    replay = start_case(first_case)

    assert replay.run_id != old_state.run_id
    assert replay.solved_puzzle_ids == set()
    assert replay.discovered_leads == []
    assert replay.score == replay.attempts == replay.hints_used == 0


def test_delete_saved_investigation_removes_only_the_save(tmp_path, monkeypatch):
    now = [0.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    state = start_case(first_case)
    pause_case(state)
    database_path = tmp_path / "casefile.sqlite3"
    save_investigation(first_case, state, database_path)
    record_finished = start_case(first_case)
    record_finished.completed = True
    record_finished.completed_at = record_finished.started_at
    record_finished.score = 25
    record_finished_investigation(first_case, record_finished, database_path)

    assert delete_saved_investigation(state.run_id, database_path) is True
    assert list_saved_investigations(database_path) == []
    assert len(list_history(database_path)) == 1
    assert delete_saved_investigation(state.run_id, database_path) is False


def test_multiple_saved_runs_of_one_case_remain_independent(tmp_path, monkeypatch):
    now = [10.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    database_path = tmp_path / "casefile.sqlite3"
    earlier = start_case(first_case)
    now[0] = 15.0
    pause_case(earlier)
    save_investigation(first_case, earlier, database_path)

    now[0] = 20.0
    later = start_case(first_case)
    now[0] = 27.0
    pause_case(later)
    save_investigation(first_case, later, database_path)

    assert len(list_saved_investigations(database_path)) == 2
    assert load_saved_investigation(first_case, database_path, earlier.run_id).run_id == earlier.run_id
    assert delete_saved_investigation(earlier.run_id, database_path)
    remaining = list_saved_investigations(database_path)
    assert [item["run_id"] for item in remaining] == [later.run_id]


def test_completed_and_failed_states_cannot_be_resumed(monkeypatch):
    now = [100.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    completed = start_case(first_case)
    completed.completed = True
    completed.completed_at = 130.0
    failed = start_case(first_case)
    failed.failed = True
    failed.completed_at = 140.0

    now[0] = 10_000.0
    assert resume_case(completed) is False
    assert resume_case(failed) is False
    assert completed.started_at == 100.0
    assert failed.started_at == 100.0


def test_corrupted_or_incompatible_saved_data_is_reported(tmp_path, monkeypatch):
    now = [100.0]
    monkeypatch.setattr("game.engine.time.monotonic", lambda: now[0])
    state = start_case(first_case)
    pause_case(state)
    database_path = tmp_path / "casefile.sqlite3"
    save_investigation(first_case, state, database_path)

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "UPDATE saved_investigations SET payload = ? WHERE case_id = ?",
            ("{not-json", first_case.id),
        )
    with pytest.raises(SavedDataError, match="corrupted"):
        load_saved_investigation(first_case, database_path)

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "UPDATE saved_investigations SET payload = ? WHERE case_id = ?",
            ('{"schema_version": 999}', first_case.id),
        )
    with pytest.raises(SavedDataError, match="unsupported"):
        load_saved_investigation(first_case, database_path)


def test_newer_database_schema_is_reported(tmp_path):
    database_path = tmp_path / "future.sqlite3"
    with sqlite3.connect(database_path) as connection:
        connection.execute("PRAGMA user_version = 999")

    with pytest.raises(PersistenceError, match="newer"):
        initialize_database(database_path)
