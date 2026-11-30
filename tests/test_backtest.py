import pandas as pd
import pytest

from fsad.backtest import auc, window_return


def test_window_return_uses_first_close_after_start_and_last_before_end():
    px = pd.Series([100.0, 110.0, 121.0, 999.0],
                   index=pd.to_datetime(["2024-06-28", "2024-07-01", "2025-06-30", "2025-07-02"]))
    assert window_return(px, pd.Timestamp("2024-07-01"), pd.Timestamp("2025-06-30")) == pytest.approx(0.1)


def test_auc_counts_ties_half():
    scores = pd.Series([9.0, 5.0, 5.0, 1.0])
    labels = pd.Series([True, True, False, False])
    # pairs: 9>5, 9>1, 5=5 (half), 5>1 -> 3.5 of 4
    assert auc(scores, labels) == pytest.approx(0.875)
