# SPDX-License-Identifier: Apache-2.0
from conftest import PG18

from gramy2antlr.cli import main

GRAM, KW = str(PG18 / "gram.y"), str(PG18 / "kwlist.h")


def test_convert_writes_three_files(tmp_path, capsys):
    assert main(["convert", GRAM, KW, "-o", str(tmp_path / "out"), "--package", "com.example.pg"]) == 0
    out = tmp_path / "out"
    assert sorted(p.name for p in out.iterdir()) == ["PgLexer.g4", "PgLexerBase.java", "PgParser.g4"]
    assert (out / "PgLexerBase.java").read_text().splitlines()[1] == "package com.example.pg;"
    assert "rules=733" in capsys.readouterr().out


def test_the_lexer_base_is_kept_unless_asked(tmp_path):
    base = tmp_path / "PgLexerBase.java"
    base.write_text("// mine\n")
    assert main(["convert", GRAM, KW, "-o", str(tmp_path), "-q"]) == 0
    assert base.read_text() == "// mine\n"
    assert main(["convert", GRAM, KW, "-o", str(tmp_path), "-q", "--overwrite-base"]) == 0
    assert "class PgLexerBase" in base.read_text() and base.read_text().splitlines()[1].startswith("import ")


def test_no_java(tmp_path):
    assert main(["convert", GRAM, KW, "-o", str(tmp_path), "-q", "--no-java"]) == 0
    assert not (tmp_path / "PgLexerBase.java").exists()


def test_bad_input_exits_2_with_a_message(tmp_path, capsys):
    bad = tmp_path / "gram.y"
    bad.write_text("%%\na: B {\n")
    assert main(["convert", str(bad), KW, "-o", str(tmp_path)]) == 2
    assert "gramy2antlr: line 2: action never closed" in capsys.readouterr().err
    assert main(["convert", str(tmp_path / "missing.y"), KW, "-o", str(tmp_path)]) == 2


def test_strict_fails_on_a_warning(tmp_path, capsys):
    hidden = tmp_path / "gram.y"
    hidden.write_text("%%\nstmtmulti: opt stmtmulti X | Y ;\nopt: | Z ;\n")
    assert main(["convert", str(hidden), KW, "-o", str(tmp_path), "-q"]) == 0
    assert main(["convert", str(hidden), KW, "-o", str(tmp_path), "-q", "--strict"]) == 1
    assert "stmtmulti: left recursive through a nullable prefix" in capsys.readouterr().err


def test_keywords(tmp_path, capsys):
    out = tmp_path / "PgKeywords.java"
    assert main(["keywords", KW, "-o", str(out), "--package", "p"]) == 0
    assert "public final class PgKeywords" in out.read_text()
    assert "101 reserved words" in capsys.readouterr().out


def test_javascript_target(tmp_path):
    assert main(["convert", GRAM, KW, "-o", str(tmp_path), "-q", "-t", "javascript"]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["PgLexer.g4", "PgLexerBase.js", "PgParser.g4"]
    lexer = (tmp_path / "PgLexer.g4").read_text()
    assert "{ this.handleOperator(); }" in lexer and "{!this.standardConformingStrings}?" in lexer
    assert "export default class PgLexerBase extends antlr4.Lexer" in (tmp_path / "PgLexerBase.js").read_text()


def test_a_package_is_javas_only(tmp_path, capsys):
    assert main(["convert", GRAM, KW, "-o", str(tmp_path), "-t", "javascript", "--package", "p"]) == 2
    assert "--package is Java's" in capsys.readouterr().err


def test_keywords_as_a_javascript_module(tmp_path, capsys):
    out = tmp_path / "keywords.mjs"
    assert main(["keywords", KW, "-o", str(out)]) == 0
    text = out.read_text()
    assert "export const RESERVED = new Set([" in text and "'select'" in text
    assert main(["keywords", KW, "-o", str(tmp_path / "keywords.txt")]) == 2
