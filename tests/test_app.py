from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
PAGES = [str(ROOT / "app/Home.py"), *sorted(str(p) for p in (ROOT / "app/pages").glob("*.py"))]


@pytest.mark.parametrize("page", PAGES)
def test_page_runs(page):
    assert not AppTest.from_file(page, default_timeout=60).run().exception


def test_every_company_renders():
    at = AppTest.from_file(str(ROOT / "app/pages/1_Companies.py"), default_timeout=60).run()
    for i, label in enumerate(at.selectbox[0].options):
        assert not at.selectbox[0].select_index(i).run().exception, label
