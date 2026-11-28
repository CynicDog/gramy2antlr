// SPDX-License-Identifier: Apache-2.0
// Reads statements from stdin, each ended by U+001E; for each prints "ok" and the statement with each expression
// operator's operands bracketed, or "error", ended by U+001E. The JavaScript twin of tests/java/Parse.java.
import { readFileSync } from 'node:fs';
import antlr4 from 'antlr4';
import PgLexer from './PgLexer.js';
import PgParser from './PgParser.js';

class Failed extends Error {}

class Fail extends antlr4.error.ErrorListener {
    syntaxError() {
        throw new Failed();
    }
}

function bracketed(t) {
    if (t.symbol !== undefined) {
        return t.symbol.type === antlr4.Token.EOF ? '' : t.getText();
    }
    const parts = [];
    for (let i = 0; i < t.getChildCount(); i++) {
        const part = bracketed(t.getChild(i));
        if (part !== '') {
            parts.push(part);
        }
    }
    const s = parts.join(' ');
    const expression = t.ruleIndex === PgParser.RULE_a_expr || t.ruleIndex === PgParser.RULE_b_expr;
    return expression && t.getChildCount() > 1 ? `(${s})` : s;
}

let out = '';
for (const statement of readFileSync(0, 'utf8').split('\u001e')) {
    if (statement === '') {
        continue;
    }
    try {
        const lexer = new PgLexer(antlr4.CharStreams.fromString(statement));
        lexer.removeErrorListeners();
        lexer.addErrorListener(new Fail());
        const tokens = new antlr4.CommonTokenStream(lexer);
        tokens.fill();
        if (tokens.tokens.some((k) => k.type === PgLexer.ERROR_CHAR)) {
            throw new Failed();
        }
        const parser = new PgParser(tokens);
        parser.removeErrorListeners();
        parser.addErrorListener(new Fail());
        out += `ok ${bracketed(parser.root())}`;
    } catch (e) {
        if (!(e instanceof Failed)) {
            throw e;
        }
        out += 'error';
    }
    out += '\u001e';
}
process.stdout.write(out);
