# SPDX-License-Identifier: Apache-2.0
import pytest

from gramy2antlr import leftrec


def g(**rules):
    return {r: [(alt.split(), None) for alt in alts] for r, alts in rules.items()}


def test_nullable_is_a_fixed_point():
    grammar = g(a=["b c"], b=["", "X"], c=["b"], d=["X d"])
    assert leftrec.nullable(grammar) == {"a", "b", "c"}


def test_indirect_recursion_becomes_direct():
    grammar = g(a=["b X", "Y"], b=["a Z", "W"])
    done = leftrec.inline_indirect(grammar, leftrec.nullable(grammar))
    assert done == [("b", "a")]
    assert [s for s, _ in grammar["a"]] == [["a", "Z", "X"], ["W", "X"], ["Y"]]
    assert leftrec.direct(grammar) == ["a"]
    assert leftrec.hidden(grammar, leftrec.nullable(grammar)) == []


def test_an_inlined_alternative_keeps_its_own_precedence_else_takes_the_inlined_one():
    grammar = {"a": [(["b", "X"], (2, "left")), (["Y"], None)], "b": [(["a", "Z"], (5, "left")), (["W"], None)]}
    leftrec.inline_indirect(grammar, leftrec.nullable(grammar))
    assert [p for _, p in grammar["a"]] == [(2, "left"), (2, "left"), None]
    grammar = {"a": [(["b", "X"], None)], "b": [(["a", "Z"], (5, "left")), (["W"], None)]}
    leftrec.inline_indirect(grammar, leftrec.nullable(grammar))
    assert [p for _, p in grammar["a"]] == [(5, "left"), None]


def test_recursion_through_a_nullable_prefix_is_reported():
    grammar = g(a=["opt a X", "Y"], opt=["", "Z"])
    assert leftrec.hidden(grammar, leftrec.nullable(grammar)) == ["a"]


def test_direct_recursion_is_not_hidden():
    grammar = g(a=["a X", "Y"])
    assert leftrec.hidden(grammar, leftrec.nullable(grammar)) == []


def test_substitution_that_never_settles_is_refused():
    # b is left recursive itself, so substituting b into a brings b back at a's left edge each time
    grammar = g(a=["b X"], b=["a Y", "b Z", "W"])
    with pytest.raises(ValueError, match="does not resolve"):
        leftrec.inline_indirect(grammar, leftrec.nullable(grammar))
