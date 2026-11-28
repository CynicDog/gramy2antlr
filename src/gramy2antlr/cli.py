# SPDX-License-Identifier: Apache-2.0
"""gramy2antlr convert GRAM_Y KWLIST_H -o DIR [-t TARGET], and gramy2antlr keywords KWLIST_H -o FILE."""

import argparse
import os
import sys

from . import __version__, bison, kwlist
from .convert import TARGETS, convert, lexer_base


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _convert(args):
    if args.package and args.target != "java":
        raise ValueError(f"--package is Java's; the {args.target} target has none")
    result = convert(
        _read(args.gram_y), _read(args.kwlist_h), psql_meta_commands=args.psql_meta_commands, target=args.target
    )
    os.makedirs(args.out, exist_ok=True)
    _write(os.path.join(args.out, "PgParser.g4"), result.parser)
    _write(os.path.join(args.out, "PgLexer.g4"), result.lexer)
    name, text = lexer_base(args.target, args.package)
    base = os.path.join(args.out, name)
    if args.base and (args.overwrite_base or not os.path.exists(base)):
        _write(base, text)
    if not args.quiet:
        print(f"rules={result.rules} left-recursive={result.left_recursive} nullable={result.nullable}")
        for b, a in result.inlined:
            print(f"   inlined {b} into {a}")
    for w in result.warnings:
        print(f"warning: {w}", file=sys.stderr)
    return 1 if result.warnings and args.strict else 0


def _keywords(args):
    words = kwlist.read(_read(args.kwlist_h))
    stem, ext = os.path.splitext(os.path.basename(args.out))
    if ext == ".java":
        text = kwlist.java_class(words, args.package, stem)
    elif ext in (".js", ".mjs"):
        if args.package:
            raise ValueError("--package is Java's; a JavaScript module has none")
        text = kwlist.javascript_module(words)
    else:
        raise ValueError(f"{args.out}: write a .java, .js or .mjs file")
    _write(args.out, text)
    if not args.quiet:
        print(f"{len(kwlist.reserved(words))} reserved words")
    return 0


def parser():
    p = argparse.ArgumentParser(prog="gramy2antlr", description="PostgreSQL's gram.y and kwlist.h as ANTLR 4 grammars.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("convert", help="write PgParser.g4, PgLexer.g4 and PgLexerBase")
    c.add_argument("gram_y", help="src/backend/parser/gram.y of a PostgreSQL release")
    c.add_argument("kwlist_h", help="src/include/parser/kwlist.h of the same release")
    c.add_argument("-o", "--out", required=True, help="the directory to write into")
    c.add_argument("--package", default="", help="the Java package of PgLexerBase (give ANTLR the same -package)")
    c.add_argument("-t", "--target", default="java", choices=list(TARGETS), help="ANTLR's -Dlanguage (default java)")
    c.add_argument("--no-base", "--no-java", dest="base", action="store_false", help="do not write PgLexerBase")
    c.add_argument("--overwrite-base", action="store_true", help="replace an existing PgLexerBase")
    c.add_argument(
        "--psql-meta-commands",
        action="store_true",
        help="read a psql meta-command (\\set, \\copy ..) as the end of a statement, for .psql scripts",
    )
    c.add_argument("--strict", action="store_true", help="exit 1 on a warning")
    c.add_argument("-q", "--quiet", action="store_true")
    c.set_defaults(run=_convert)

    k = sub.add_parser("keywords", help="write the reserved words as a Java class or a JavaScript module")
    k.add_argument("kwlist_h")
    k.add_argument("-o", "--out", required=True, help="a .java file (its name is the class's) or a .js/.mjs module")
    k.add_argument("--package", default="")
    k.add_argument("-q", "--quiet", action="store_true")
    k.set_defaults(run=_keywords)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except (bison.GrammarError, ValueError, OSError) as e:
        print(f"gramy2antlr: {e}", file=sys.stderr)
        return 2
