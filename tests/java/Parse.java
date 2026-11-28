// SPDX-License-Identifier: Apache-2.0
import java.nio.charset.StandardCharsets;

import org.antlr.v4.runtime.BaseErrorListener;
import org.antlr.v4.runtime.CharStreams;
import org.antlr.v4.runtime.CommonTokenStream;
import org.antlr.v4.runtime.ParserRuleContext;
import org.antlr.v4.runtime.RecognitionException;
import org.antlr.v4.runtime.Recognizer;
import org.antlr.v4.runtime.Token;
import org.antlr.v4.runtime.atn.PredictionMode;
import org.antlr.v4.runtime.tree.ParseTree;
import org.antlr.v4.runtime.tree.TerminalNode;

/** Reads statements from stdin, each ended by U+001E; for each prints "ok" and the statement with each expression
 *  operator's operands bracketed, or "error", ended by U+001E. */
public final class Parse {
    private static final class Failed extends RuntimeException {
    }

    private static final BaseErrorListener FAIL = new BaseErrorListener() {
        @Override
        public void syntaxError(Recognizer<?, ?> r, Object symbol, int line, int col, String msg, RecognitionException e) {
            throw new Failed();
        }
    };

    private static String bracketed(ParseTree t) {
        if (t instanceof TerminalNode n) {
            return n.getSymbol().getType() == Token.EOF ? "" : n.getText();
        }
        ParserRuleContext c = (ParserRuleContext) t;
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < c.getChildCount(); i++) {
            String part = bracketed(c.getChild(i));
            if (!part.isEmpty()) {
                s.append(s.length() > 0 ? " " : "").append(part);
            }
        }
        boolean expression = c.getRuleIndex() == PgParser.RULE_a_expr || c.getRuleIndex() == PgParser.RULE_b_expr;
        return expression && c.getChildCount() > 1 ? "(" + s + ")" : s.toString();
    }

    public static void main(String[] args) throws Exception {
        String input = new String(System.in.readAllBytes(), StandardCharsets.UTF_8);
        StringBuilder out = new StringBuilder();
        for (String line : input.split("\u001e", -1)) {
            if (line.isEmpty()) {
                continue;
            }
            try {
                PgLexer lexer = new PgLexer(CharStreams.fromString(line));
                lexer.removeErrorListeners();
                lexer.addErrorListener(FAIL);
                CommonTokenStream tokens = new CommonTokenStream(lexer);
                tokens.fill();
                for (Token k : tokens.getTokens()) {
                    if (k.getType() == PgLexer.ERROR_CHAR) {
                        throw new Failed();
                    }
                }
                PgParser parser = new PgParser(tokens);
                parser.getInterpreter().setPredictionMode(PredictionMode.LL);
                parser.removeErrorListeners();
                parser.addErrorListener(FAIL);
                String tree = bracketed(parser.root());
                out.append("ok ").append(tree);
            } catch (Failed e) {
                out.append("error");
            }
            out.append('\u001e');
        }
        System.out.write(out.toString().getBytes(StandardCharsets.UTF_8));
        System.out.flush();
    }
}
