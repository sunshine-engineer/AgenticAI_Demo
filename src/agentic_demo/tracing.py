"""Small JSON tracer used to make agent trajectories inspectable."""

from __future__ import annotations

import json
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Trace:
    trace_id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def event(self, name: str, **attributes: Any) -> None:
        safe_attributes = {
            key: value
            for key, value in attributes.items()
            if key not in {"secret", "password", "api_key", "raw_private_content"}
        }
        record = {
            "timestamp": time.time(),
            "trace_id": self.trace_id,
            "event": name,
            **safe_attributes,
        }
        print(json.dumps(record, ensure_ascii=False, default=str), file=sys.stderr)

