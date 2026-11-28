# SPDX-License-Identifier: Apache-2.0
import pytest

from gramy2antlr.bison import GrammarError, parse_rules, precedence_table, read, strip_code


def test_actions_and_comments_are_blanked():
    text = "a: B { if (x) { y = '}'; s = \"{\"; /* } */ } } C // tail\n ;"
    assert strip_code(text).split() == ["a:", "B", "C", ";"]


def test_char_literals_are_kept_even_when_they_are_braces_or_quotes():
    assert strip_code("a: '{' | '\\'' | '}' ;").split() == ["a:", "'{'", "|", "'\\''", "|", "'}'", ";"]


@pytest.mark.parametrize(
    "text, what",
    [
        ("a: B {\n x = 1;\n", "line 1: action never closed"),
        ("a: B\n/* never", "line 2: comment never closed"),
        ('a: B { s = "x; }', "line 1: literal in an action never closed"),
    ],
)
def test_an_unclosed_construct_is_reported_with_its_line(text, what):
    with pytest.raises(GrammarError, match=what):
        strip_code(text)


def test_rules_alternatives_prec_and_empty():
    rules = parse_rules("e: e '+' e | '-' e %prec UMINUS | %empty | ; e: X ;")
    assert rules["e"] == [["e", "'+'", "e"], ["'-'", "e", ("%prec", "UMINUS")], [], [], ["X"]]


@pytest.mark.parametrize(
    "body, what",
    [
        ("a: B", "the rules end inside rule a"),
        ("a B ;", "rule a: expected ':'"),
        ("a: B | C d: E ;", "unexpected ':'"),
        ("", "no rules"),
    ],
)
def test_malformed_rules_are_refused(body, what):
    with pytest.raises(GrammarError, match=what):
        parse_rules(body)


def test_later_precedence_lines_bind_tighter():
    table = precedence_table("%token X\n%left '+' '-'\n%left '*'\n%right UMINUS /* unary */\n%nonassoc LT\n")
    assert table == {
        "+": (1, "left"),
        "-": (1, "left"),
        "*": (2, "left"),
        "UMINUS": (3, "right"),
        "LT": (4, "nonassoc"),
    }


def test_a_file_without_a_rules_section_is_refused():
    with pytest.raises(GrammarError, match="no '%%' line"):
        read("int main(void) { return 0; }")


def test_the_epilogue_is_ignored():
    g = read("%token A\n%%\ns: A ;\n%%\nint f(void) { return 1; }\n")
    assert list(g.rules) == ["s"]
