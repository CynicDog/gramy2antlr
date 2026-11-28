#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Converts a PostgreSQL branch's gram.y and kwlist.h, fetched from GitHub, for each target, and builds the result with
# ANTLR, warnings as errors: Java compiled by javac, JavaScript imported by node.
# usage: scripts/check_release.sh REL_18_STABLE [work dir]
# needs ANTLR_JAR, java, javac; and for JavaScript node and ANTLR4_JS_MODULES (a node_modules holding antlr4).
set -eu
branch="$1"
work="${2:-$(mktemp -d)}"
jar="${ANTLR_JAR:?set ANTLR_JAR to the ANTLR complete jar}"
raw="https://raw.githubusercontent.com/postgres/postgres/$branch/src"
mkdir -p "$work/in"
curl -sSfL --retry 3 -o "$work/in/gram.y" "$raw/backend/parser/gram.y"
curl -sSfL --retry 3 -o "$work/in/kwlist.h" "$raw/include/parser/kwlist.h"

gramy2antlr convert "$work/in/gram.y" "$work/in/kwlist.h" -o "$work/java" --strict -q
(cd "$work/java" && java -Xmx2g -jar "$jar" -no-listener -no-visitor -Werror PgLexer.g4 PgParser.g4 &&
    javac -nowarn -cp "$jar" -d classes ./*.java)
echo "$branch: java converted and built"

gramy2antlr convert "$work/in/gram.y" "$work/in/kwlist.h" -o "$work/javascript" --strict -q -t javascript
cd "$work/javascript"
java -Xmx2g -jar "$jar" -Dlanguage=JavaScript -no-listener -no-visitor -Werror PgLexer.g4 PgParser.g4
if [ -n "${ANTLR4_JS_MODULES:-}" ]; then
    echo '{"type": "module"}' > package.json
    ln -sfn "$ANTLR4_JS_MODULES" node_modules
    node --input-type=module -e "
        import antlr4 from 'antlr4';
        const { default: PgLexer } = await import('$work/javascript/PgLexer.js');
        const { default: PgParser } = await import('$work/javascript/PgParser.js');
        const parser = new PgParser(new antlr4.CommonTokenStream(new PgLexer(antlr4.CharStreams.fromString('SELECT 1'))));
        parser.root();
        if (parser.syntaxErrorsCount !== 0) process.exit(1);"
    echo "$branch: javascript converted, built and run"
else
    echo "$branch: javascript converted and built (ANTLR4_JS_MODULES unset: not run)"
fi
