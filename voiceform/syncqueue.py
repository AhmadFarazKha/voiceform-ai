"""Offline-first capture queue simulation.

Field workers lose signal. Forms are captured on the phone in order,
held in a local queue while offline, and synced in capture order when
connectivity returns. If two queued forms describe the same asset with
different statuses, the later one is flagged as a sync conflict for a
human instead of silently overwriting the earlier report.
"""
from __future__ import annotations


class OfflineQueue:
    def __init__(self) -> None:
        self._queue: list[dict] = []
        self.synced: list[dict] = []

    def capture(self, form_id: str, fields: dict, route: str) -> None:
        self._queue.append({"form_id": form_id, "fields": fields,
                            "route": route, "synced": False,
                            "conflict": None})

    @property
    def pending(self) -> int:
        return len(self._queue)

    def sync(self) -> list[dict]:
        """Sync every queued form in capture order; flag conflicts."""
        seen: dict[str, dict] = {r["fields"]["asset_id"]: r
                                 for r in self.synced
                                 if r["fields"].get("asset_id")}
        results = []
        while self._queue:
            record = self._queue.pop(0)
            asset = record["fields"].get("asset_id")
            prior = seen.get(asset) if asset else None
            if prior is not None and prior["fields"].get("status") \
                    != record["fields"].get("status") \
                    and record["fields"].get("status") is not None \
                    and prior["fields"].get("status") is not None:
                record["conflict"] = (
                    f"asset {asset} already synced as "
                    f"'{prior['fields']['status']}' "
                    f"({prior['form_id']}), this form says "
                    f"'{record['fields']['status']}'")
            record["synced"] = True
            if asset:
                seen[asset] = record
            self.synced.append(record)
            results.append(record)
        return results


def simulate_offline_day(records: list[dict],
                         batch_size: int = 60) -> dict:
    """Capture all forms offline in batches; connectivity returns
    between batches, so each batch syncs in order before the next."""
    queue = OfflineQueue()
    conflicts = []
    synced_count = 0
    order_preserved = True
    expected: list[str] = []
    got: list[str] = []
    for start in range(0, len(records), batch_size):
        batch = records[start:start + batch_size]
        for rec in batch:
            queue.capture(rec["form_id"], rec["fields"], rec["route"])
            expected.append(rec["form_id"])
        for record in queue.sync():
            synced_count += 1
            got.append(record["form_id"])
            if record["conflict"]:
                conflicts.append({"form_id": record["form_id"],
                                  "conflict": record["conflict"]})
    order_preserved = expected == got
    return {"captured": len(records), "synced": synced_count,
            "pending_after": queue.pending,
            "order_preserved": order_preserved,
            "conflicts_flagged": len(conflicts),
            "conflict_examples": conflicts[:5]}
