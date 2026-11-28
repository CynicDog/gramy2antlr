# SPDX-License-Identifier: Apache-2.0
"""The converted grammar built with ANTLR and run on the JVM: PostgreSQL 18's verdicts and groupings.

Needs java, javac and the ANTLR complete jar (ANTLR_JAR, else ~/.m2's 4.13.2); skipped without them."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import HERE, PG18

from gramy2antlr.cli import main

JAR = Path(
    os.environ.get("ANTLR_JAR", Path.home() / ".m2/repository/org/antlr/antlr4/4.13.2/antlr4-4.13.2-complete.jar")
)
pytestmark = pytest.mark.skipif(
    not (JAR.is_file() and shutil.which("java") and shutil.which("javac")),
    reason="java, javac and the ANTLR jar (ANTLR_JAR) are needed",
)

# each statement as PostgreSQL 18 reads it: a_expr and b_expr nodes of more than one child bracketed; None, refused
CASES = [
    ("SELECT 1 + 2 * 3", "SELECT (1 + (2 * 3))"),
    ("SELECT 2 ^ 3 ^ 2", "SELECT ((2 ^ 3) ^ 2)"),
    ("SELECT -1 ^ 2", "SELECT ((- 1) ^ 2)"),
    ("SELECT -2::int, 3 - -1", "SELECT (- (2 :: int)) , (3 - (- 1))"),
    ("SELECT a FROM t WHERE NOT x = 1 AND y", "SELECT a FROM t WHERE ((NOT (x = 1)) AND y)"),
    (
        "SELECT a FROM t WHERE a IS NOT NULL OR b BETWEEN 1 AND 2 AND c",
        "SELECT a FROM t WHERE ((a IS NOT NULL) OR ((b BETWEEN 1 AND 2) AND c))",
    ),
    ('SELECT a::text COLLATE "C" || b', 'SELECT (((a :: text) COLLATE "C") || b)'),
    ("SELECT x OPERATOR(pg_catalog.+) y", "SELECT (x OPERATOR ( pg_catalog . + ) y)"),
    ("SELECT 1 ++ 2", "SELECT (1 + (+ 2))"),
    ("SELECT a <= b, a <> b, a != b", "SELECT (a <= b) , (a <> b) , (a != b)"),
    (
        "SELECT $$a$$, $f$x$$y$f$, E'\\n', U&\"d\\0061t\" UESCAPE '\\'",
        "SELECT $$a$$ , $f$x$$y$f$ , E'\\n' , U&\"d\\0061t\" UESCAPE '\\'",
    ),
    ("SELECT 1 AS select, 2 select", "SELECT 1 AS select , 2 select"),
    (
        "SELECT f(a => 1) FROM generate_series(1, 3) WITH ORDINALITY",
        "SELECT f ( a => 1 ) FROM generate_series ( 1 , 3 ) WITH ORDINALITY",
    ),
    ("SELECT * FROM a JOIN b USING (k) LEFT JOIN c ON true", "SELECT * FROM a JOIN b USING ( k ) LEFT JOIN c ON true"),
    (
        "MERGE INTO t USING s ON t.k = s.k WHEN MATCHED THEN DELETE",
        "MERGE INTO t USING s ON (t . k = s . k) WHEN MATCHED THEN DELETE",
    ),
    ("SELECT 'x' 'y'", None),  # strings continue only across a newline
    ("SELECT 1..2", None),
    ("SELECT 1e", None),  # trailing junk
    ("SELECT a => b", None),
    ("SELECT FROM", None),
    ("SELEC 1", None),
    ("SELECT $$never closed", None),
]


@pytest.fixture(scope="module")
def parse(tmp_path_factory):
    out = tmp_path_factory.mktemp("antlr")
    assert main(["convert", str(PG18 / "gram.y"), str(PG18 / "kwlist.h"), "-o", str(out), "-q", "--strict"]) == 0
    shutil.copy(HERE / "java" / "Parse.java", out)
    subprocess.run(
        ["java", "-Xmx2g", "-jar", str(JAR), "-no-listener", "-no-visitor", "-Werror", "PgLexer.g4", "PgParser.g4"],
        cwd=out,
        check=True,
    )
    subprocess.run(
        ["javac", "-nowarn", "-cp", str(JAR), "-d", "classes"] + sorted(p.name for p in out.glob("*.java")),
        cwd=out,
        check=True,
    )

    def run(lines):
        r = subprocess.run(
            ["java", "-cp", f"classes{os.pathsep}{JAR}", "Parse"],
            cwd=out,
            check=True,
            text=True,
            encoding="utf-8",
            input="".join(s + "\x1e" for s in lines),
            capture_output=True,
        )
        return r.stdout.split("\x1e")[:-1]

    return run


def test_postgresql_verdicts_and_grouping(parse):
    got = parse([sql for sql, _ in CASES])
    want = ["error" if tree is None else f"ok {tree}" for _, tree in CASES]
    assert list(zip([sql for sql, _ in CASES], got)) == list(zip([sql for sql, _ in CASES], want))


def test_a_string_continues_only_across_a_newline(parse):
    assert parse(["SELECT 'x'\n'y'", "SELECT 'x' -- c\n  'y'", "SELECT 'x' /* c */\n'y'"]) == [
        "ok SELECT 'x'\n'y'",
        "ok SELECT 'x' -- c\n  'y'",
        "error",
    ]


def test_psql_scripts_need_the_flag(parse):
    assert parse(["SELECT 1;\n\\gset\nSELECT 2"]) == ["error"]
