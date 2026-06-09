from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

LOG_PATH = Path("/Users/zay/Desktop/LLM projects/.cursor/debug-21cca4.log")


def debug_log(location: str, message: str, data: dict[str, Any], hypothesis_id: str) -> None:
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "sessionId": "21cca4",
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data,
            "timestamp": int(time.time() * 1000),
        }
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
    except OSError:
        pass
