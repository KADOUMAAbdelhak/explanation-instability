"""Primary fixed probe origins (DESIGN.md §5; AMD-8 (ii)).

Rule (IMP-10): per VM, rank the candidate days (days 8–13) by int(SHA-256(f"{corpus}:{vm}:probe-day:{d}")) and the
hours {02, 08, 14, 20} by int(SHA-256(f"{corpus}:{vm}:probe-hour:{h}")). Hours are processed in hash order; each
takes the lowest-ranked unused day whose origin is admissible (AMD-8 (ii): zero imputed input hours and a scored
horizon). Without exclusions the i-th hour gets the i-th day, so the 4 probes fall on 4 different days, hence 4
different weekdays. A skipped (day, hour) is logged as a replacement. The same rule with the hold-out days gives the
hold-out probe set (§5 [v3.1]).
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable

PROBE_DAYS = tuple(range(8, 14))
PROBE_HOURS = (2, 8, 14, 20)


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


def select_probes(corpus: str, vm: str, admissible: Callable[[int, int], bool],
                  days: Iterable[int] = PROBE_DAYS, hours: Iterable[int] = PROBE_HOURS) -> tuple[list, list]:
    """Returns ([(day, hour), ...] in hour-hash order, replacement log)."""
    day_rank = sorted(days, key=lambda d: _h(f"{corpus}:{vm}:probe-day:{d}"))
    hour_rank = sorted(hours, key=lambda h: _h(f"{corpus}:{vm}:probe-hour:{h}"))
    used: set[int] = set()
    probes, log = [], []
    for h in hour_rank:
        for d in day_rank:
            if d in used:
                continue
            if admissible(d, h):
                used.add(d)
                probes.append((d, h))
                break
            log.append({"vm": vm, "skipped_day": d, "hour": h})
        else:
            log.append({"vm": vm, "hour": h, "no_admissible_day": True})
    return probes, log
