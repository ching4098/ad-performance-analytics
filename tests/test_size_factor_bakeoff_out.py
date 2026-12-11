from __future__ import annotations

import json

import numpy as np
from scripts import size_factor_bakeoff


def test_out_json_round_trips_tuple_keys_and_numpy_values():
    results = {
        "shipped": {
            "rows": 3,
            "halves": {
                "age0": {(7, False): 0.8, (30, True): 0.75},
                "strata": {("delay_forecast@7d", "age=0d", True): (12, 0.8)},
                "ages": {(int(np.int64(7)), 2, bool(np.bool_(True))): (5, 0.5)},
                "late_spread": {(7, 1): (0.7, 0.9)},
            },
            "strata": [("delay_forecast@7d", "age=0d", 12, 0.8)],
        }
    }
    loaded = json.loads(size_factor_bakeoff.results_json(results))
    halves = loaded["shipped"]["halves"]
    assert halves["age0"] == {"7|False": 0.8, "30|True": 0.75}
    assert halves["strata"] == {"delay_forecast@7d|age=0d|True": [12, 0.8]}
    assert halves["ages"] == {"7|2|True": [5, 0.5]}
    assert halves["late_spread"] == {"7|1": [0.7, 0.9]}
    assert loaded["shipped"]["strata"] == [["delay_forecast@7d", "age=0d", 12, 0.8]]
    assert loaded["shipped"]["rows"] == 3
