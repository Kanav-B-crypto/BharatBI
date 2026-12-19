from src.ai.evaluate import results_match
import pandas as pd


def test_ignores_order_names_and_units():
    expected = pd.DataFrame({"revenue": [1984905302.15]})
    assert results_match(expected, pd.DataFrame({"revenue_crore": [198.49]}))
    assert results_match(pd.DataFrame({"x": [0.434]}), pd.DataFrame({"late_pct": [43.4]}))
    assert results_match(pd.DataFrame({"c": ["Footwear"]}),
                         pd.DataFrame({"category": ["footwear"], "rate": [9.4]}))


def test_detects_wrong_answers():
    assert not results_match(pd.DataFrame({"c": ["Footwear"]}), pd.DataFrame({"c": ["Fashion"]}))
    assert not results_match(pd.DataFrame({"v": [100.0]}), pd.DataFrame({"v": [120.0]}))
    assert not results_match(pd.DataFrame({"v": [1, 2]}), pd.DataFrame({"v": [1]}))
