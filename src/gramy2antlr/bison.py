# SPDX-License-Identifier: Apache-2.0
"""Reading a bison grammar: its precedence declarations and its rules, without the C."""

import re
from collections import OrderedDict
from dataclasses import dataclass


class GrammarError(Exception):
    """The input is not a bison grammar this reader understands."""


@dataclass
class Grammar:
    precedence: dict  # terminal -> (level, "left" | "right" | "nonassoc"), level 1 the lowest
    rules: OrderedDict  # nonterminal -> list of alternatives; a symbol, or ("%prec", terminal)


def _line(text, i):
    return text.count("\n", 0, i) + 1


def _close(text, i, end, what):
    j = text.find(end, i)
    if j < 0:
        raise GrammarError(f"line {_line(text, i)}: {what} never closed")
    return j


def _quoted_end(text, i, quote, what):
    """The index of the quote that closes the literal opening at i."""
    j, n = i + 1, len(text)
    while j < n and text[j] != quote:
        if text[j] == "\n" and quote == "'":
            break
        j += 2 if text[j] == "\\" else 1
    if j >= n or text[j] != quote:
        raise GrammarError(f"line {_line(text, i)}: {what} never closed")
    return j


def strip_code(text):
    """The text with /* */ and // comments and { } actions blanked; char literals kept.

    Braces are matched, and braces inside the action's own strings, chars and comments are skipped."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("/*", i):
            i = _close(text, i + 2, "*/", "comment") + 2
            out.append(" ")
        elif text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif c == "'":
            j = _quoted_end(text, i, "'", "character literal")
            out.append(text[i : j + 1])
            i = j + 1
        elif c == "{":
            depth, j = 0, i
            while True:
                if j >= n:
                    raise GrammarError(f"line {_line(text, i)}: action never closed")
                ch = text[j]
                if text.startswith("/*", j):
                    j = _close(text, j + 2, "*/", "comment in an action") + 2
                    continue
                if text.startswith("//", j):
                    k = text.find("\n", j)
                    j = n if k < 0 else k
                    continue
                if ch in "\"'":
                    j = _quoted_end(text, j, ch, "literal in an action") + 1
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            out.append(" ")
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


_RULE_TOKEN = re.compile(r"'(?:\\.|[^'])'|%prec|%empty|[A-Za-z_][A-Za-z_0-9.]*|[:|;]|\S")


def parse_rules(body):
    """The rules section (between the first and second %%), comments and actions already stripped."""
    toks = _RULE_TOKEN.findall(body)
    rules, i, n = OrderedDict(), 0, len(toks)

    def need(k, what):
        if k >= n:
            raise GrammarError(f"the rules end inside {what}")
        return toks[k]

    while i < n:
        name = toks[i]
        if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9.]*", name):
            raise GrammarError(f"expected a rule name, found {name!r} (rule {len(rules) + 1})")
        if need(i + 1, f"rule {name}") != ":":
            raise GrammarError(f"rule {name}: expected ':', found {toks[i + 1]!r}")
        i += 2
        alts, cur = [], []
        while need(i, f"rule {name}") != ";":
            t = toks[i]
            if t == "|":
                alts.append(cur)
                cur = []
            elif t == "%prec":
                cur.append(("%prec", need(i + 1, f"rule {name}'s %prec").strip("'")))
                i += 1
            elif t == "%empty":
                pass
            elif t == ":" or not (t[0] == "'" or t[0].isalpha() or t[0] == "_"):
                raise GrammarError(f"rule {name}: unexpected {t!r} (a rule not ended by ';'?)")
            else:
                cur.append(t)
            i += 1
        alts.append(cur)
        i += 1
        rules.setdefault(name, []).extend(alts)
    if not rules:
        raise GrammarError("no rules")
    return rules


def precedence_table(decl):
    """%left, %right and %nonassoc of the declarations section; later lines bind tighter."""
    table = {}
    found = re.finditer(r"^%(left|right|nonassoc)\s+(.*?)(?=^%|\Z)", decl, re.MULTILINE | re.DOTALL)
    for level, m in enumerate(found, 1):
        for t in re.findall(r"'.'|[A-Za-z_][A-Za-z_0-9]*", strip_code(m.group(2))):
            table[t.strip("'") if t.startswith("'") else t] = (level, m.group(1))
    return table


def read(text):
    """The grammar of a bison file's text."""
    parts = re.split(r"^%%\s*$", text, flags=re.MULTILINE)
    if len(parts) < 2:
        raise GrammarError("no '%%' line: not a bison grammar")
    return Grammar(precedence_table(parts[0]), parse_rules(strip_code(parts[1])))
