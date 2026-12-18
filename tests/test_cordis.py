import pandas as pd

from eu_impact.pull.cordis import _amount


def test_amount_reads_decimal_comma():
    result = _amount(pd.Series(["5790111,25", "1794380", "", None], dtype="object"))
    assert result.iloc[:2].tolist() == [5790111.25, 1794380.0]
    assert result.iloc[2:].isna().all()
