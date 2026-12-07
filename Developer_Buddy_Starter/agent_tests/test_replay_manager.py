import json

import pytest

from replay_manager import get_replay, load_replays, save_replay


def genuine_record():
    return {
        "investigation_id": "a" * 32,
        "mode": "live",
        "status": "completed",
        "case_id": "task_counter",
        "model_id": "gemini-test",
        "started_at_utc": "2026-12-06T21:40:00+00:00",
        "task": "Do not persist this potentially private request.",
        "messages": [{"role": "user", "content": "Do not persist this either."}],
        "trace": [{"step": 1, "action": "inspect_case"}],
        "observations": [{"tool": "inspect_case", "result": {"case_id": "task_counter"}}],
        "inspection": {"case_id": "task_counter"},
        "test_observation": {"case_id": "task_counter"},
        "report": {"finding": "Observed tests passed."},
    }


def test_save_and_load_genuine_replay_with_explicit_saved_mode(tmp_path):
    path = save_replay(genuine_record(), tmp_path)
    records = load_replays(tmp_path)
    assert path.exists()
    assert len(records) == 1
    assert records[0]["mode"] == "replay"
    assert records[0]["recorded_at"]
    assert records[0]["status"] == "replay"
    assert records[0]["original_status"] == "completed"
    assert records[0]["original_timestamp"] == genuine_record()["started_at_utc"]
    assert "task" not in records[0]
    assert "messages" not in records[0]
    assert get_replay("a" * 32, tmp_path)["model_id"] == "gemini-test"


@pytest.mark.parametrize("record", [
    {"mode": "live", "report": {"finding": "invented"}},
    {"mode": "replay", "trace": [], "report": {}},
])
def test_refuses_to_save_non_genuine_or_incomplete_records(record, tmp_path):
    with pytest.raises(ValueError):
        save_replay(record, tmp_path)


def test_ignores_invalid_replay_file_names_and_malformed_records(tmp_path):
    (tmp_path / "not-a-valid-id.json").write_text(json.dumps(genuine_record()), encoding="utf-8")
    (tmp_path / ("b" * 32 + ".json")).write_text("{invalid", encoding="utf-8")
    assert load_replays(tmp_path) == []
