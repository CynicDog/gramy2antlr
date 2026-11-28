# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

HERE = Path(__file__).parent
PG18 = HERE / "data" / "postgresql-18"


@pytest.fixture(scope="session")
def pg18():
    """gram.y's and kwlist.h's text, PostgreSQL REL_18_STABLE."""
    return (PG18 / "gram.y").read_text(encoding="utf-8"), (PG18 / "kwlist.h").read_text(encoding="utf-8")
