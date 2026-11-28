# gramy2antlr

PostgreSQL's parser is written in bison: `src/backend/parser/gram.y`, with its keywords in
`src/include/parser/kwlist.h`. gramy2antlr converts those two files into an ANTLR 4 grammar, so a program outside the
server can parse SQL exactly as PostgreSQL does, in Java or JavaScript. The grammar is converted mechanically, not written by hand, so a new
release is a new conversion.

Measured on PostgreSQL 18, with the server deciding what parses: 52,798 unique statements from its regression suite,
PL/pgSQL tests, contrib tests and documentation examples.

| Grammar | statements PostgreSQL accepts, read | documentation examples |
|---|---|---|
| grammars-v4 `sql/postgresql` | 97.72 % | 98.10 % |
| gram.y converted by gramy2antlr | 99.998 % | 100 % |

The one statement it refuses is valid only with `standard_conforming_strings` off. It also reads 47 statements that
PostgreSQL refuses. Those are refused by checks in the C actions of gram.y and scan.l (`ereport()` calls, Unicode
escape checks), not by the grammar. On 20,000 random expressions without parentheses, the trees group exactly as
PostgreSQL evaluates them.

## Install and run

```sh
pip install git+https://github.com/CynicDog/gramy2antlr
gramy2antlr convert gram.y kwlist.h -o grammar/ --package com.example.pg
java -jar antlr-4.13.2-complete.jar -package com.example.pg -visitor grammar/PgLexer.g4 grammar/PgParser.g4
```

For JavaScript, give `-t javascript` and generate with ANTLR's JavaScript target. The generated files are ES modules
that import the `antlr4` package (4.13.2), so the folder needs `"type": "module"` in its `package.json`:

```sh
gramy2antlr convert gram.y kwlist.h -o grammar/ -t javascript
java -jar antlr-4.13.2-complete.jar -Dlanguage=JavaScript -visitor grammar/PgLexer.g4 grammar/PgParser.g4
npm install antlr4@4.13.2
```

```js
import antlr4 from 'antlr4';
import PgLexer from './grammar/PgLexer.js';
import PgParser from './grammar/PgParser.js';

const lexer = new PgLexer(antlr4.CharStreams.fromString('SELECT 1 + 2 * 3'));
const tree = new PgParser(new antlr4.CommonTokenStream(lexer)).root();
```

`convert` writes three files:

- `PgParser.g4`: gram.y's 700-odd rules, with `root : stmtmulti EOF` as the entry. It is the same for every target.
- `PgLexer.g4`: scan.l as lexer rules, plus one rule for each keyword in kwlist.h. Its few actions are written for the
  target: `handleOperator()` for Java, `this.handleOperator()` for JavaScript.
- `PgLexerBase.java` or `PgLexerBase.js`: what a lexer rule cannot express. That is scan.l's operator trimming,
  dollar-quoted strings, a parameter number above `INT_MAX`, and `1..2` read as an integer followed by `..`. It is
  written once and then left alone, so you can edit it. `--overwrite-base` replaces it, and `--no-base` skips it.
  `--package` sets the Java class's package and is refused for JavaScript.

Other options:

- `--psql-meta-commands`: reads a psql meta-command (`\set`, `\copy`, `\gset`) as the end of the statement before it,
  for `.psql` scripts.
- `--strict`: exits 1 on a warning, for example a token the parser uses that no lexer rule defines.

`gramy2antlr keywords kwlist.h -o PgKeywords.java --package p` writes the reserved words as a Java `Set`;
`-o keywords.mjs` writes them as a JavaScript module exporting `RESERVED`. Use it for code that must decide when a name
needs quoting.

## What the conversion does

1. It reads gram.y's rules and drops the C actions, comments and `%prec` markers.
2. It maps the terminals:
   - Character literals become named tokens (`'('` becomes `OPEN_PAREN`).
   - parser.c's lookahead tokens (`NOT_LA`, `NULLS_LA`, `WITH_LA`, `WITHOUT_LA`, `FORMAT_LA`) become their keyword,
     since ANTLR's ALL(*) prediction needs no lookahead filter.
   - `IDENT` and `SCONST` become small rules that also accept the `U&` forms with `UESCAPE`, which parser.c folds in.
3. It lower-cases the rule names, as ANTLR requires for parser rules.
4. It removes indirect left recursion by substituting the rule in the left corner. ANTLR 4 rewrites only direct left
   recursion. Recursion hidden behind a nullable prefix is reported as a warning.
5. It orders the alternatives of each left-recursive rule by bison precedence, tightest first, with `<assoc=right>` for
   `%right` levels. Operators of one level are merged into one alternative, so they associate together.

## Which releases

The tests hold the conversion of REL_18_STABLE, vendored under `tests/data`, to the golden grammar in `tests/golden`.
They also build that grammar with ANTLR for Java and for JavaScript, and parse the same statements on the JVM and on
Node: each statement's verdict and grouping are PostgreSQL's, on both. CI converts and builds REL_14_STABLE to
REL_19_STABLE and `master` every week for both targets, with warnings as errors (`scripts/check_release.sh`).

The lexer template follows PostgreSQL 18's scan.l with `standard_conforming_strings` on; the
`standardConformingStrings` field of the lexer turns it off. For releases before 16, the lexer accepts slightly more
than the server does: underscores in numbers, and `0x`, `0o` and `0b` integers. The parser is always the release's own.

## Development

```sh
python3 -m venv .venv && .venv/bin/pip install -e . pytest ruff
npm install --prefix .js --no-save antlr4@4.13.2
ANTLR4_JS_MODULES=$PWD/.js/node_modules .venv/bin/pytest -q -rs   # also ANTLR_JAR, java, javac and node
.venv/bin/ruff check . && .venv/bin/ruff format .
.venv/bin/python tests/regolden.py           # when a change to the output is meant
```

## Licence

gramy2antlr is under the Apache License 2.0 (`LICENSE`). The PostgreSQL files in `tests/data` and the grammars
converted from them are PostgreSQL's, under the PostgreSQL Licence (`tests/data/postgresql-18/COPYRIGHT`).
