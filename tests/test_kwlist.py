# SPDX-License-Identifier: Apache-2.0
import pytest

from gramy2antlr import kwlist


def test_both_forms_of_the_entry():
    words = kwlist.read(
        'PG_KEYWORD("abort", ABORT_P, UNRESERVED_KEYWORD, BARE_LABEL)\nPG_KEYWORD("all", ALL, RESERVED_KEYWORD)\n'
    )
    assert words == [
        kwlist.Keyword("abort", "ABORT_P", "UNRESERVED_KEYWORD", True),
        kwlist.Keyword("all", "ALL", "RESERVED_KEYWORD", False),
    ]


def test_an_unknown_category_and_an_empty_list_are_refused():
    with pytest.raises(ValueError, match="unknown category"):
        kwlist.read('PG_KEYWORD("x", X, SOMETIMES_KEYWORD, BARE_LABEL)')
    with pytest.raises(ValueError, match="no PG_KEYWORD"):
        kwlist.read("/* nothing */")


def test_postgresql_18_reserved_words(pg18):
    words = kwlist.read(pg18[1])
    assert len(words) == 494
    reserved = kwlist.reserved(words)
    assert len(reserved) == 101
    assert {"select", "join", "authorization"} <= set(reserved) and "abort" not in reserved


def test_java_class():
    words = kwlist.read('PG_KEYWORD("all", ALL, RESERVED_KEYWORD, BARE_LABEL)')
    text = kwlist.java_class(words, "com.example", "Reserved")
    assert text.startswith("package com.example;\n")
    assert 'Set.of(\n        "all");' in text and "private Reserved()" in text
