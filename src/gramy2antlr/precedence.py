# SPDX-License-Identifier: Apache-2.0
"""Bison's precedence carried into ANTLR's: bison resolves conflicts by %left/%right/%nonassoc levels, ANTLR by the
order of a left-recursive rule's alternatives (the first binds tightest) and <assoc=right>."""

from collections import defaultdict


def of_alternative(rule, alt, table, nonterminals):
    """The precedence (level, assoc) of one bison alternative, or None.

    %prec wins. Otherwise the operator's: the first terminal with a level after a leading self reference (a binary
    or suffix operator), or the first such terminal (a prefix operator). Bison's own default, the last terminal, decides
    its shift/reduce conflicts; it is the first that places an operator among ANTLR's alternatives."""
    for s in alt:
        if isinstance(s, tuple):
            return table.get(s[1])
    body = alt[1:] if alt and alt[0] == rule else alt
    for x in body:
        if x not in nonterminals:
            t = x.strip("'") if x.startswith("'") else x
            if t in table:
                return table[t]
    return None


def order(rule, alts):
    """The alternatives of a left-recursive rule as ANTLR text, in the order that reproduces bison's precedence.

    Primaries come first, then the levels from the tightest to the loosest. At one level the binary alternatives
    (rule ... rule) are merged into one, rule (mid | mid) rule, so that operators of equal precedence associate together
    (to the right under <assoc=right>); the level's suffix and prefix alternatives follow it. Alternatives with no level
    (list rules and the like) keep their order at the end."""
    primaries, levels, unleveled = [], defaultdict(lambda: ([], [], [])), []
    for syms, p in alts:
        lr = bool(syms) and syms[0] == rule
        ends = bool(syms) and syms[-1] == rule and len(syms) > 1
        if not lr and not ends:
            primaries.append(" ".join(syms))
        elif p is None:
            unleveled.append(" ".join(syms))
        else:
            binary, suffix, prefix = levels[p]
            if lr and ends:
                binary.append(syms[1:-1])
            elif lr:
                suffix.append(" ".join(syms))
            else:
                prefix.append(" ".join(syms))
    out = list(primaries)
    for level, assoc in sorted(levels, key=lambda k: -k[0]):
        binary, suffix, prefix = levels[(level, assoc)]
        if binary:
            mid = " ".join(binary[0]) if len(binary) == 1 else "(" + " | ".join(" ".join(m) for m in binary) + ")"
            out.append(("<assoc=right> " if assoc == "right" else "") + f"{rule} {mid} {rule}")
        out.extend(suffix)
        out.extend(prefix)
    return out + unleveled
