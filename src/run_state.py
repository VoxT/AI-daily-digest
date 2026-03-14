from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import orjson


_STATE_FILE = Path("outputs/run_state.json")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def load_last_run() -> Optional[datetime]:
    if not _STATE_FILE.exists():
        return None
    try:
        data = orjson.loads(_STATE_FILE.read_bytes())
    except Exception:
        return None

    iso = data.get("last_run")
    if not isinstance(iso, str):
        return None

    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt


def save_run(now: Optional[datetime] = None) -> None:
    ts = (now or _utc_now()).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    _STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    _STATE_FILE.write_bytes(orjson.dumps({"last_run": ts}))


