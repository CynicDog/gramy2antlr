# SPDX-License-Identifier: Apache-2.0
"""Writes tests/golden/ from tests/data/postgresql-18: run when a change to the output is meant."""

from pathlib import Path

from gramy2antlr import convert

here = Path(__file__).parent
data = here / "data" / "postgresql-18"
r = convert((data / "gram.y").read_text(encoding="utf-8"), (data / "kwlist.h").read_text(encoding="utf-8"))
(here / "golden" / "PgParser.g4").write_text(r.parser, encoding="utf-8")
(here / "golden" / "PgLexer.g4").write_text(r.lexer, encoding="utf-8")
print(f"rules={r.rules} left-recursive={r.left_recursive} nullable={r.nullable}")
