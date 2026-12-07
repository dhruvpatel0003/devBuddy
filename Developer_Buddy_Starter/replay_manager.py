"""Persistence and loading for genuine, locally saved investigation records."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional


ROOT = Path(__file__).resolve().parent
REPLAY_DIR = ROOT / "replays"
REPLAY_ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")


def save_replay(record: Mapping[str, Any], replay_dir: Optional[Path] = None) -> Path:
    if (
        record.get("mode") != "live"
        or record.get("status") != "completed"
        or not record.get("model_id")
        or not record.get("started_at_utc")
        or not record.get("trace")
        or not record.get("report")
        or not record.get("inspection")
        or not record.get("test_observation")
    ):
        raise ValueError("Only a genuine live investigation with a report can be saved.")
    target_dir = replay_dir or REPLAY_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    replay_id = str(record.get("investigation_id", ""))
    if not REPLAY_ID_PATTERN.fullmatch(replay_id):
        raise ValueError("The investigation ID is invalid.")
    payload = dict(record)
    payload.pop("task", None)
    payload.pop("messages", None)
    payload["original_timestamp"] = payload["started_at_utc"]
    payload["recorded_at"] = datetime.now(timezone.utc).isoformat()
    payload["mode"] = "replay"
    payload["original_status"] = payload.get("status")
    payload["status"] = "replay"
    target = target_dir / (replay_id + ".json")
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def load_replays(replay_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    target_dir = replay_dir or REPLAY_DIR
    if not target_dir.exists():
        return []
    records = []
    for path in sorted(target_dir.glob("*.json")):
        if not REPLAY_ID_PATTERN.fullmatch(path.stem):
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if (
            isinstance(record, dict)
            and record.get("mode") == "replay"
            and record.get("status") == "replay"
            and isinstance(record.get("trace"), list)
            and bool(record["trace"])
            and isinstance(record.get("observations"), list)
            and bool(record["observations"])
            and isinstance(record.get("report"), dict)
            and record.get("case_id")
            and record.get("model_id")
            and record.get("original_timestamp")
            and record.get("recorded_at")
            and isinstance(record.get("inspection"), dict)
            and isinstance(record.get("test_observation"), dict)
        ):
            records.append(record)
    return records


def get_replay(replay_id: str, replay_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    if not REPLAY_ID_PATTERN.fullmatch(replay_id):
        return None
    return next(
        (
            record
            for record in load_replays(replay_dir)
            if record.get("investigation_id") == replay_id
        ),
        None,
    )
