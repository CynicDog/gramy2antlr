// SPDX-License-Identifier: Apache-2.0
@@PACKAGE@@import org.antlr.v4.runtime.CharStream;
import org.antlr.v4.runtime.Lexer;

/**
 * What PostgreSQL's scanner (scan.l) does that an ANTLR lexer rule cannot say: an operator trimmed as scan.l trims it,
 * a dollar-quoted body read to its tag, a parameter number too large, {@code 1..2} read as an integer and {@code ..}.
 * The superclass of PgLexer. Written by gramy2antlr beside the grammar; it may be edited, and is not overwritten.
 */
public abstract class PgLexerBase extends Lexer {
    /** The server's standard_conforming_strings: on (a stock server's), a backslash in a plain string is itself; off, it
     *  escapes, as in an E'' string. */
    public boolean standardConformingStrings = true;

    protected PgLexerBase(CharStream input) {
        super(input);
    }

    /** The token taken back to its first `length` characters. */
    private void shrinkTo(int length) {
        int start = _tokenStartCharIndex;
        int end = getInputStream().index();
        if (start + length < end) {
            getInputStream().seek(start + length);
            getInterpreter().setCharPositionInLine(getInterpreter().getCharPositionInLine() - (end - start - length));
        }
    }

    /**
     * scan.l's {operator} action: the operator stops where a comment starts, and loses a trailing {@code +} or
     * {@code -} unless it holds one of {@code ~!@#^&|`?%}; one character or a known pair is its own token.
     */
    protected void handleOperator() {
        String s = getText();
        int n = s.length();
        int block = s.indexOf("/*");
        int line = s.indexOf("--");
        n = Math.max(1, Math.min(block < 0 ? n : block, line < 0 ? n : line));
        if (n > 1 && (s.charAt(n - 1) == '+' || s.charAt(n - 1) == '-')) {
            boolean special = false;
            for (int i = 0; i < n - 1 && !special; i++) {
                special = "~!@#^&|`?%".indexOf(s.charAt(i)) >= 0;
            }
            while (!special && n > 1 && (s.charAt(n - 1) == '+' || s.charAt(n - 1) == '-')) {
                n--;
            }
        }
        shrinkTo(n);
        String op = s.substring(0, n);
        setText(op);
        setType(switch (op) {
            case "+" -> PgLexer.PLUS;
            case "-" -> PgLexer.MINUS;
            case "*" -> PgLexer.STAR;
            case "/" -> PgLexer.SLASH;
            case "%" -> PgLexer.PERCENT;
            case "^" -> PgLexer.CARET;
            case "<" -> PgLexer.LT;
            case ">" -> PgLexer.GT;
            case "=" -> PgLexer.EQUAL;
            case "=>" -> PgLexer.EQUALS_GREATER;
            case ">=" -> PgLexer.GREATER_EQUALS;
            case "<=" -> PgLexer.LESS_EQUALS;
            case "<>", "!=" -> PgLexer.NOT_EQUALS;
            default -> PgLexer.Op;
        });
    }

    /** scan.l refuses a parameter number above INT_MAX ("parameter number too large"). */
    protected void checkParam() {
        try {
            Integer.parseInt(getText().substring(1));
        } catch (NumberFormatException e) {
            setType(PgLexer.ERROR_CHAR);
        }
    }

    /** {numericfail}: {@code 1..2} is an integer, then {@code ..}. */
    protected void numericFail() {
        shrinkTo(getText().length() - 2);
        setType(PgLexer.ICONST);
    }

    /** A dollar-quoted body read up to the tag it opened with: one string constant, or an error where none closes it. */
    protected void dollarString() {
        String tag = getText();
        CharStream in = getInputStream();
        StringBuilder window = new StringBuilder();
        while (true) {
            int c = in.LA(1);
            if (c == CharStream.EOF) {
                setType(PgLexer.ERROR_CHAR);
                return;
            }
            getInterpreter().consume(in);
            window.append((char) c);
            if (c == '$' && window.length() >= tag.length()
                && window.substring(window.length() - tag.length()).equals(tag)) {
                break;
            }
        }
        setType(PgLexer.SCONST);
    }
}
