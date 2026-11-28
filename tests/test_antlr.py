# SPDX-License-Identifier: Apache-2.0
"""The converted grammar built with ANTLR for each target and run: PostgreSQL 18's verdicts and groupings.

Every target needs java and the ANTLR complete jar (ANTLR_JAR, else ~/.m2's 4.13.2). Java needs javac; JavaScript
needs node and a node_modules folder holding the antlr4 package, 4.13.2 (ANTLR4_JS_MODULES). A target without its
tools is skipped."""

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
JS_MODULES = os.environ.get("ANTLR4_JS_MODULES", "")
LANGUAGE = {"java": "Java", "javascript": "JavaScript"}
READY = {
    "java": JAR.is_file() and bool(shutil.which("java") and shutil.which("javac")),
    "javascript": JAR.is_file()
    and bool(shutil.which("java") and shutil.which("node"))
    and bool(JS_MODULES)
    and (Path(JS_MODULES) / "antlr4").is_dir(),
}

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
    ("SELECT $2147483647", "SELECT $2147483647"),
    ("SELECT $2147483648", None),  # parameter number too large
]


def _build_java(out):
    shutil.copy(HERE / "java" / "Parse.java", out)
    sources = sorted(p.name for p in out.glob("*.java"))
    subprocess.run(["javac", "-nowarn", "-cp", str(JAR), "-d", "classes", *sources], cwd=out, check=True)
    return ["java", "-cp", f"classes{os.pathsep}{JAR}", "Parse"]


def _build_javascript(out):
    shutil.copy(HERE / "javascript" / "parse.mjs", out)
    (out / "package.json").write_text('{"type": "module"}\n')  # ANTLR writes ES modules with a .js extension
    (out / "node_modules").symlink_to(Path(JS_MODULES).resolve(), target_is_directory=True)
    return ["node", "parse.mjs"]


@pytest.fixture(scope="module", params=list(LANGUAGE))
def parse(request, tmp_path_factory):
    target = request.param
    if not READY[target]:
        pytest.skip(f"the {target} target's tools are missing")
    out = tmp_path_factory.mktemp(target)
    args = ["convert", str(PG18 / "gram.y"), str(PG18 / "kwlist.h"), "-o", str(out), "-q", "--strict", "-t", target]
    assert main(args) == 0
    antlr = ["java", "-Xmx2g", "-jar", str(JAR), f"-Dlanguage={LANGUAGE[target]}", "-no-listener", "-no-visitor"]
    subprocess.run([*antlr, "-Werror", "PgLexer.g4", "PgParser.g4"], cwd=out, check=True)
    command = _build_java(out) if target == "java" else _build_javascript(out)

    def run(statements):
        stdin = "".join(s + "\x1e" for s in statements)
        r = subprocess.run(command, cwd=out, check=True, encoding="utf-8", capture_output=True, input=stdin)
        return r.stdout.split("\x1e")[:-1]

    return run


def test_postgresql_verdicts_and_grouping(parse):
    statements = [sql for sql, _ in CASES]
    want = ["error" if tree is None else f"ok {tree}" for _, tree in CASES]
    assert list(zip(statements, parse(statements))) == list(zip(statements, want))


def test_a_string_continues_only_across_a_newline(parse):
    assert parse(["SELECT 'x'\n'y'", "SELECT 'x' -- c\n  'y'", "SELECT 'x' /* c */\n'y'"]) == [
        "ok SELECT 'x'\n'y'",
        "ok SELECT 'x' -- c\n  'y'",
        "error",
    ]


def test_psql_scripts_need_the_flag(parse):
    assert parse(["SELECT 1;\n\\gset\nSELECT 2"]) == ["error"]
