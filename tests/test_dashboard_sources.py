"""The dashboard's price chart shows Dutch prices only."""
import re
from pathlib import Path

CONSTANTS = Path(__file__).resolve().parent.parent / "static/js/modules/constants.js"


def test_the_price_chart_has_no_austrian_epex_trace():
    """EDH's `epex` feed is aWATTar Austria (augur#51); removed 2026-12-19."""
    block = re.search(r"forecast: \[(.*?)\n    \]", CONSTANTS.read_text(), re.S).group(1)
    assert re.findall(r"""key:\s*['"](\w+)""", block) == ["entsoe", "elspot"]
