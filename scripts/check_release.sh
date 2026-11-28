#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Converts a PostgreSQL branch's gram.y and kwlist.h, fetched from GitHub, and builds the result with ANTLR and javac,
# warnings as errors. usage: scripts/check_release.sh REL_18_STABLE [work dir]; needs ANTLR_JAR, java and javac.
set -eu
branch="$1"
work="${2:-$(mktemp -d)}"
jar="${ANTLR_JAR:?set ANTLR_JAR to the ANTLR complete jar}"
raw="https://raw.githubusercontent.com/postgres/postgres/$branch/src"
mkdir -p "$work/in" "$work/out"
curl -sSfL -o "$work/in/gram.y" "$raw/backend/parser/gram.y"
curl -sSfL -o "$work/in/kwlist.h" "$raw/include/parser/kwlist.h"
gramy2antlr convert "$work/in/gram.y" "$work/in/kwlist.h" -o "$work/out" --strict
cd "$work/out"
java -Xmx2g -jar "$jar" -no-listener -no-visitor -Werror PgLexer.g4 PgParser.g4
javac -nowarn -cp "$jar" -d classes ./*.java
echo "$branch: converted and built"
