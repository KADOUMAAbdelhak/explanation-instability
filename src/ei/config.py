"""Schedules fixed by DESIGN.md v3.1 and approved amendments (DECISIONS.md)."""

# Bitbrains (AMD-1): 91 local days, day 1 = 2013-07-01 Europe/Amsterdam.
BITBRAINS_DAYS = 91
BITBRAINS_HOLDOUT_DAYS = tuple(range(85, 92))
BITBRAINS_R1_REFIT_DAYS = tuple(range(14, 85, 7))  # refit at end of these days -> 11 versions
BITBRAINS_FLOOR_VERSIONS = (1, 6, 11)  # 1-based version numbers
BITBRAINS_WARMUP_DAYS = tuple(range(1, 8))  # AMD-6 static mode, AMD-7 class quintiles

# Azure (DESIGN §6): refits at days 14, 21, 28; floors on all 3.
AZURE_DAYS = 30
AZURE_R1_REFIT_DAYS = (14, 21, 28)
AZURE_FLOOR_VERSIONS = (1, 2, 3)

assert len(BITBRAINS_R1_REFIT_DAYS) == 11
