# Changelog

## 0.2.0

- `convert -t javascript` writes the lexer's actions for ANTLR's JavaScript target and a `PgLexerBase.js` for the
  `antlr4` package. The parser grammar is the same for every target.
- `keywords -o FILE.mjs` (or `.js`) writes the reserved words as a JavaScript module.
- `--no-base` names what `--no-java` did; `--no-java` still works.
- The end-to-end tests and the release check run on Node as well as the JVM.

## 0.1.0

- `gramy2antlr convert` writes PgParser.g4, PgLexer.g4 and PgLexerBase.java from a release's gram.y and kwlist.h.
- `gramy2antlr keywords` writes the reserved words as a Java class.
- A malformed input is refused with its line: an action, comment or literal never closed, a rule not ended by `;`.
- Recursion ANTLR would refuse, and tokens no lexer rule defines, are reported; `--strict` fails on them.
- `--psql-meta-commands` reads psql's backslash commands as statement ends, for `.psql` scripts.
- PostgreSQL 14 to 19 and `master` convert and build with warnings as errors.
