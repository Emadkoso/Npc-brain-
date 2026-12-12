"""Readable, deterministic audit records for high-level Brain decisions."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List


class AuditTrail:
    """Keep ordered decision records without timestamps or hidden state."""

    def __init__(self) -> None:
        self._records: List[Dict[str, Any]] = []

    def record_decision(self, event: str, decision: Dict[str, Any]) -> int:
        record_id = len(self._records) + 1
        self._records.append(
            {
                "id": record_id,
                "event": event,
                "decision": deepcopy(decision),
                "status": "decided",
            }
        )
        return record_id

    def mark_acted(self, record_id: int) -> None:
        record = self._records[record_id - 1]
        if record["id"] != record_id or record["status"] != "decided":
            raise RuntimeError(f"Audit record {record_id} is not awaiting action.")
        record["status"] = "acted"

    def to_list(self) -> List[Dict[str, Any]]:
        return deepcopy(self._records)
