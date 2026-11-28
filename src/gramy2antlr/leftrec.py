# SPDX-License-Identifier: Apache-2.0
"""Left recursion: ANTLR 4 rewrites a rule that refers to itself first, and refuses one that reaches itself through
another rule. Such indirect recursion is removed here by substituting the rule in the left corner.

A grammar is a dict of rule -> list of (symbols, precedence); a symbol that is a key is a nonterminal."""


def nullable(grammar):
    """The rules that can derive the empty string: a fixed point, since a rule is nullable when an alternative is made
    of nullable rules only, and the set only grows within the finite set of rules."""
    found, changed = set(), True
    while changed:
        changed = False
        for r, alts in grammar.items():
            if r not in found and any(all(s in found for s in syms) for syms, _ in alts):
                found.add(r)
                changed = True
    return found


def _corners(grammar, empty, alts, skip_self=None):
    """The rules an alternative of `alts` can start with: its first symbol, and the next while those before are
    nullable. With skip_self, a leading reference to that rule (direct recursion, which ANTLR handles) is passed over."""
    res = set()
    for syms, _ in alts:
        for k, s in enumerate(syms):
            if not (k == 0 and s == skip_self) and s in grammar:
                res.add(s)
            if s not in empty:
                break
    return res


def reaches(grammar, empty, start, target):
    """Whether target is a left corner of start, through any chain of left corners."""
    seen, todo = set(), [start]
    while todo:
        for b in _corners(grammar, empty, grammar[todo.pop()]):
            if b == target:
                return True
            if b not in seen:
                seen.add(b)
                todo.append(b)
    return False


def inline_indirect(grammar, empty):
    """Substitutes B into each alternative of A that starts with B, when B reaches A through its left corners, until no
    such alternative is left. Changes grammar in place; returns the (B, A) pairs inlined.

    The precedence of an inlined alternative is A's alternative's, else B's."""
    done = []
    for _ in range(len(grammar) + 1):
        changed = False
        for a in list(grammar):
            new_alts = []
            for syms, p in grammar[a]:
                b = syms[0] if syms else None
                if b in grammar and b != a and reaches(grammar, empty, b, a):
                    new_alts.extend((bsyms + syms[1:], p if p else bp) for bsyms, bp in grammar[b])
                    changed = True
                    done.append((b, a))
                else:
                    new_alts.append((syms, p))
            grammar[a] = new_alts
        if not changed:
            return done
    raise ValueError(
        "indirect left recursion does not resolve by substitution; rules involved: "
        + ", ".join(sorted({a for _, a in done}))
    )


def direct(grammar):
    """The rules with an alternative that starts with the rule itself."""
    return [r for r, alts in grammar.items() if any(syms and syms[0] == r for syms, _ in alts)]


def hidden(grammar, empty):
    """The rules still left recursive in a way ANTLR refuses: through a nullable prefix, or through another rule."""
    out = []
    for r, alts in grammar.items():
        corners = _corners(grammar, empty, alts, skip_self=r)
        if r in corners or any(reaches(grammar, empty, c, r) for c in corners):
            out.append(r)
    return out
