"""Write deck/deck_data.json from the committed outputs, so the deck script needs no Python."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
res = pd.read_csv(ROOT / "outputs" / "screen_results.csv")
wdi = pd.read_csv(ROOT / "data" / "wirecard_ratios.csv")
out = {
    "results": json.loads(res.to_json(orient="records")),  # NaN becomes null
    "summary": json.loads((ROOT / "outputs" / "backtest_summary.json").read_text()),
    "love": json.loads((ROOT / "outputs" / "analysis" / "LOVE.json").read_text()),
    "wdi": json.loads((ROOT / "outputs" / "analysis" / "WDI.json").read_text()),
    "wdi_ratios": json.loads(wdi[["fy_end", "m_score", "dso", "cash_conversion"]].to_json(orient="records")),
}
(ROOT / "deck" / "deck_data.json").write_text(json.dumps(out, indent=1))
print("wrote deck/deck_data.json")
