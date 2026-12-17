# run_all.py
# Runs the whole project in the right order:
#   1. checks.py    (Black-Scholes, identities, loader, GBM sanity test)
#   2. backtest.py  (all notes -> output/tables/D_every_note.csv)
#   3. report.py    (tables A-F, charts, output/findings.md)
# Each step is still a normal file you can run alone.

import runpy
import time

for step in ("checks.py", "backtest.py", "report.py"):
    print(f"\n==================== {step} ====================")
    t0 = time.time()
    runpy.run_path(step, run_name="__main__")
    print(f"---- {step} done in {time.time() - t0:.1f} s")

print("\nAll done. Open output/findings.md first, then output/charts/ and output/tables/.")
