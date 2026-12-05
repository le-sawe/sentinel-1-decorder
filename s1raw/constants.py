"""Constants transcribed from S1-IF-ASD-PL-0007 issue 13 (22.06.2015),
"Sentinel-1 SAR Space Packet Protocol Data Unit".

Every table here is cited by its source table number so a value can be
spot-checked against ESA-DOCS/S1-IF-ASD-PL-0007 ... .pdf directly.
"""

from __future__ import annotations

import numpy as np

# Reference sampling frequency used throughout the secondary header's
# engineering-value formulas (section 3.2.5), in MHz.
F_REF_MHZ = 37.53472224


# --- Table 3.2-5 (3.2.5.4): Range Decimation filter bank --------------------
# RGDEC code -> (decimation ratio L, decimation ratio M, filter length N_F, swath)
RANGE_DECIMATION = {
    0: (3, 4, 28, "Full Bandwidth"),
    1: (2, 3, 28, "S1, WV1"),
    3: (5, 9, 32, "S2"),
    4: (4, 9, 40, "S3"),
    5: (3, 8, 48, "S4"),
    6: (1, 3, 52, "S5"),
    7: (1, 6, 92, "EW1"),
    8: (3, 7, 36, "IW1"),
    9: (5, 16, 68, "S6, IW3"),
    10: (3, 26, 120, "EW2, EW3, EW4, EW5"),
    11: (4, 11, 44, "IW2, WV2"),
}



# --- Table 3.2-2 / BAQ Mode (BAQMOD) ----------------------------------------
BAQ_MODE_NAMES = {
    0: "Bypass", 3: "BAQ 3-bit", 4: "BAQ 4-bit", 5: "BAQ 5-bit",
    12: "FDBAQ Mode 0", 13: "FDBAQ Mode 1", 14: "FDBAQ Mode 2",
}

# User Data Field format type, keyed by (baq_mode, test_mode); see Table 3.3-2.
# TSTMOD 0/4/6 => measurement-mode operation; 5/7 => test-mode-only Format A.
FORMAT_TYPE_BY_BAQ_MODE = {0: "B", 3: "C", 4: "C", 5: "C", 12: "D", 13: "D", 14: "D"}


def determine_format_type(baq_mode: int, test_mode: int) -> str | None:
    """User Data Field format type ('A', 'B', 'C' or 'D'), per Table 3.3-2.

    Returns None for BAQ modes not listed in the table.
    """
    if baq_mode == 0 and test_mode in (5, 7):
        return "A"
    return FORMAT_TYPE_BY_BAQ_MODE.get(baq_mode)