# SPDX-License-Identifier: Apache-2.0
from gramy2antlr import precedence

TABLE = {"+": (1, "left"), "*": (2, "left"), "^": (3, "right"), "UMINUS": (4, "right"), "IS": (5, "nonassoc")}
NONTERMINALS = {"e"}


def p(alt):
    return precedence.of_alternative("e", alt, TABLE, NONTERMINALS)


def test_an_operator_takes_its_terminals_level():
    assert p(["e", "'+'", "e"]) == (1, "left")
    assert p(["'-'", "e", ("%prec", "UMINUS")]) == (4, "right")
    assert p(["e", "IS", "NULL"]) == (5, "nonassoc")
    assert p(["X"]) is None


def test_the_first_terminal_after_the_left_operand_decides():
    assert p(["e", "'*'", "e", "'+'"]) == (2, "left")


def test_order_puts_tighter_levels_first_and_merges_a_levels_binaries():
    alts = [
        (["e", "PLUS", "e"], (1, "left")),
        (["e", "MINUS", "e"], (1, "left")),
        (["e", "STAR", "e"], (2, "left")),
        (["e", "CARET", "e"], (3, "right")),
        (["MINUS", "e"], (4, "right")),
        (["e", "IS", "NULL"], (5, "nonassoc")),
        (["X"], None),
        (["e", "COMMA", "e"], None),
    ]
    assert precedence.order("e", alts) == [
        "X",
        "e IS NULL",
        "MINUS e",
        "<assoc=right> e CARET e",
        "e STAR e",
        "e (PLUS | MINUS) e",
        "e COMMA e",
    ]
