# SPDX-License-Identifier: Apache-2.0
"""PostgreSQL 18's grammar, converted, is the grammar checked in under golden/: a change to the output is seen, and
accepted by writing golden/ again (python tests/regolden.py)."""

from conftest import HERE

from gramy2antlr import convert


def test_parser_and_lexer_are_the_golden_ones(pg18):
    r = convert(*pg18)
    assert r.parser == (HERE / "golden" / "PgParser.g4").read_text(encoding="utf-8")
    assert r.lexer == (HERE / "golden" / "PgLexer.g4").read_text(encoding="utf-8")


def test_counts_and_inlining(pg18):
    r = convert(*pg18)
    assert (r.rules, r.left_recursive, r.nullable) == (733, 111, 207)
    assert r.inlined == [("joined_table", "table_ref"), ("simple_select", "select_clause")]
    assert r.warnings == []


def test_psql_meta_commands_add_one_rule_and_nothing_else(pg18):
    plain, psql = convert(*pg18).lexer, convert(*pg18, psql_meta_commands=True).lexer
    assert "META_COMMAND" not in plain
    extra = [line for line in psql.splitlines() if line not in plain.splitlines()]
    assert any(line.startswith("META_COMMAND : '\\\\'") for line in extra)
    assert len(extra) == 3


def test_no_placeholder_is_left(pg18):
    r = convert(*pg18, psql_meta_commands=True)
    assert "@@" not in r.lexer and "@@" not in r.parser


def test_the_javascript_target_changes_only_the_lexers_actions(pg18):
    java, js = convert(*pg18), convert(*pg18, target="javascript")
    assert js.parser == java.parser
    changed = [(a, b) for a, b in zip(java.lexer.splitlines(), js.lexer.splitlines()) if a != b]
    assert len(changed) == 6 and all("this." in b and b.replace("this.", "") == a for a, b in changed)
