"""Calendar features and day indices (DESIGN.md §3 G9; AMD-4, AMD-12).

Bitbrains (AMD-4): Europe/Amsterdam local time; day 1 = 2013-07-01. The whole span (1 Jul – 29 Sep) is in CEST,
so there are no DST transitions inside the trace.
Azure (AMD-12): trace clock; t in seconds from trace start; day 1 = [0, 86,400);
hour = (t mod 86,400) // 3,600; weekday = day index mod 7.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

BITBRAINS_TZ = "Europe/Amsterdam"
BITBRAINS_DAY1 = "2013-07-01"


def bitbrains_calendar(unix_s) -> pd.DataFrame:
    ts = pd.to_datetime(np.asarray(unix_s, dtype="int64"), unit="s", utc=True).tz_convert(BITBRAINS_TZ)
    day1 = pd.Timestamp(BITBRAINS_DAY1, tz=BITBRAINS_TZ)
    day = (ts.normalize() - day1).days + 1
    return pd.DataFrame({"day": np.asarray(day), "hour": np.asarray(ts.hour), "weekday": np.asarray(ts.day_of_week)})


def bitbrains_origin_unix(day: int, hour: int) -> int:
    return int((pd.Timestamp(BITBRAINS_DAY1, tz=BITBRAINS_TZ) + pd.Timedelta(days=day - 1, hours=hour)).timestamp())


def azure_calendar(t) -> pd.DataFrame:
    t = np.asarray(t, dtype="int64")
    day = t // 86_400 + 1
    return pd.DataFrame({"day": day, "hour": (t % 86_400) // 3_600, "weekday": day % 7})


def azure_origin_t(day: int, hour: int) -> int:
    return (day - 1) * 86_400 + hour * 3_600
