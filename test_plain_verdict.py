#!/usr/bin/env python3
"""Fixture proof for plain-line bounds (2026-12-11).

First live plain lines had three defects: GOOGL called 240 the ceiling with
spot 266 (biggest call gamma below price), SPX copied SPY's unscaled line
(ceiling 720 on a 7073 index), and MU's stale snapshot had no plain line.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import compute_gex
gv = compute_gex.generate_verdict

# A: call wall below spot (GOOGL shape) — never "ceiling 240"
p = gv("GOOGL", 266.64, -49.4, 240.0, 265.0, 240.0, intraday_floor=265.0)["plain"]
assert "ceiling 240" not in p and "no ceiling overhead" in p.lower() and "floor 265" in p, p
print("PASS A:", p)

# B: normal bounds unchanged (AMZN shape)
p = gv("AMZN", 254.92, 70.1, 260.0, 240.0, 257.5, intraday_floor=252.5)["plain"]
assert p == ("Below the 257.5 flip — rips get sold, pinned/glued. "
             "Ceiling 260, floor 252.5. Bullish only on a hold above 257.5."), p
print("PASS B:", p)

# C: put level above spot (QQQ aggregate shape, no intraday floor)
p = gv("QQQ", 638.99, -230.1, 639.0, 640.0, None)["plain"]
assert "floor 640" not in p and "no floor under price" in p, p
print("PASS C:", p)

# D: main() — SPX plain at SPX scale; stale ticker missing plain backfilled
spy = {"spot": 707.35, "net_gex": -188.1, "call_wall": {"strike": 720.0, "gex": 17.5},
       "put_wall": {"strike": 700.0, "gex": -65.8}, "flip": None,
       "intraday_floor": 700.0, "max_pain": 707.0, "expected_move": 14.1,
       "expiries": [], "rows": [], "timestamp": "2026-12-11T15:53:45+00:00",
       "verdict": {"label": "x", "detail": "y", "plain": "SPY line"}}
mu_stale = {"spot": 748.91, "net_gex": 41.8, "call_wall": {"strike": 750.0, "gex": 7.3},
            "put_wall": {"strike": 722.5, "gex": -0.0}, "flip": None,
            "verdict": {"label": "No flip in range", "detail": "z"}}
orig = compute_gex.compute_gex_for_ticker
compute_gex.compute_gex_for_ticker = lambda s: spy if s == "SPY" else None
tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
json.dump({"tickers": {"MU": mu_stale}}, tmp); tmp.close()
compute_gex.DATA_JSON = Path(tmp.name)
compute_gex.main()
w = json.loads(Path(tmp.name).read_text())["tickers"]
assert "Ceiling 7200, floor 7000" in w["SPX"]["verdict"]["plain"], w["SPX"]["verdict"]
assert w["MU"]["verdict"]["plain"].startswith("No flip in range"), w["MU"]["verdict"]
print("PASS D: SPX plain:", w["SPX"]["verdict"]["plain"])
print("PASS D: MU backfilled:", w["MU"]["verdict"]["plain"])
compute_gex.compute_gex_for_ticker = orig
print("\nAll plain-verdict fixture checks passed.")
