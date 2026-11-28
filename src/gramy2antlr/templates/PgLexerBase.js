// SPDX-License-Identifier: Apache-2.0
import antlr4 from 'antlr4';

const INT_MAX = 2147483647;
const SPECIAL = '~!@#^&|`?%';
const OPERATORS = {
    '+': 'PLUS', '-': 'MINUS', '*': 'STAR', '/': 'SLASH', '%': 'PERCENT', '^': 'CARET', '<': 'LT', '>': 'GT',
    '=': 'EQUAL', '=>': 'EQUALS_GREATER', '>=': 'GREATER_EQUALS', '<=': 'LESS_EQUALS', '<>': 'NOT_EQUALS',
    '!=': 'NOT_EQUALS',
};

/**
 * What PostgreSQL's scanner (scan.l) does that an ANTLR lexer rule cannot say: an operator trimmed as scan.l trims it,
 * a dollar-quoted body read to its tag, a parameter number too large, `1..2` read as an integer and `..`.
 * The superclass of PgLexer. Written by gramy2antlr beside the grammar; it may be edited, and is not overwritten.
 * Token types are read from the generated lexer (this.constructor), which imports this class.
 */
export default class PgLexerBase extends antlr4.Lexer {
    constructor(input) {
        super(input);
        /** The server's standard_conforming_strings: on (a stock server's), a backslash in a plain string is itself;
         *  off, it escapes, as in an E'' string. */
        this.standardConformingStrings = true;
    }

    /** The token taken back to its first `length` characters. */
    shrinkTo(length) {
        const start = this._tokenStartCharIndex;
        const end = this._input.index;
        if (start + length < end) {
            this._input.seek(start + length);
            this.column = this.column - (end - start - length);
        }
    }

    /**
     * scan.l's {operator} action: the operator stops where a comment starts, and loses a trailing `+` or `-` unless
     * it holds one of ~!@#^&|`?%; one character or a known pair is its own token.
     */
    handleOperator() {
        const s = this.text;
        let n = s.length;
        const block = s.indexOf('/*');
        const line = s.indexOf('--');
        n = Math.max(1, Math.min(block < 0 ? n : block, line < 0 ? n : line));
        if (n > 1 && (s[n - 1] === '+' || s[n - 1] === '-')) {
            let special = false;
            for (let i = 0; i < n - 1 && !special; i++) {
                special = SPECIAL.includes(s[i]);
            }
            while (!special && n > 1 && (s[n - 1] === '+' || s[n - 1] === '-')) {
                n--;
            }
        }
        this.shrinkTo(n);
        const op = s.substring(0, n);
        this.text = op;
        this._type = this.constructor[OPERATORS[op] ?? 'Op'];
    }

    /** scan.l refuses a parameter number above INT_MAX ("parameter number too large"). */
    checkParam() {
        if (Number(this.text.substring(1)) > INT_MAX) {
            this._type = this.constructor.ERROR_CHAR;
        }
    }

    /** {numericfail}: `1..2` is an integer, then `..`. */
    numericFail() {
        this.shrinkTo(this.text.length - 2);
        this._type = this.constructor.ICONST;
    }

    /** A dollar-quoted body read up to the tag it opened with: one string constant, or an error where none closes it. */
    dollarString() {
        const tag = this.text;
        let window = '';
        for (;;) {
            const c = this._input.LA(1);
            if (c === antlr4.Token.EOF) {
                this._type = this.constructor.ERROR_CHAR;
                return;
            }
            this._interp.consume(this._input);
            window += String.fromCodePoint(c);
            if (c === 36 && window.endsWith(tag)) {
                break;
            }
        }
        this._type = this.constructor.SCONST;
    }
}
