"""
HeroScript 2.0 — Recursive Descent Parser  (parser2.py)

Each grammar construct maps to one parse_* method.
Produces detailed, context-aware error messages with
actionable hints (e.g. "did you forget SUMMON?").

Log format (parser.log):
  Each entry is a dict:
    "stack"      : depth-indented context name
    "input"      : current token value
    "token_type" : token type string
    "action"     : human-readable action description
    "_tag"       : colour hint for GUI  (enter/exit/match/rule/victory/defeat)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from non_recursive_descent.script import (
    TT_EOF,
    TT_SUMMON, TT_CAST, TT_BATTLE, TT_QUEST, TT_OTHERWISE,
    TT_LOOT, TT_SLAY, TT_BESTOW, TT_FORGE_SPELL, TT_GUILD,
    TT_RECRUIT, TT_INVENTORY,
    TT_ID, TT_NUMBER, TT_STRING, TT_TRUE, TT_FALSE,
    TT_ASSIGN, TT_SEMI, TT_PLUS, TT_MINUS, TT_STAR, TT_SLASH,
    TT_GT, TT_GTE, TT_LT, TT_LTE, TT_EQ, TT_NEQ,
    TT_LPAREN, TT_RPAREN, TT_LBRACE, TT_RBRACE,
    TT_LBRACKET, TT_RBRACKET, TT_COMMA, TT_DOT,
)

RELOPS = (TT_GT, TT_GTE, TT_LT, TT_LTE, TT_EQ, TT_NEQ)

# ── Human-readable names for error messages ───────────────────────
_NAMES = {
    TT_SUMMON:"SUMMON", TT_CAST:"CAST", TT_BATTLE:"BATTLE",
    TT_QUEST:"QUEST",   TT_OTHERWISE:"OTHERWISE",
    TT_LOOT:"LOOT",     TT_SLAY:"SLAY",  TT_BESTOW:"BESTOW",
    TT_FORGE_SPELL:"FORGE_SPELL", TT_GUILD:"GUILD",
    TT_RECRUIT:"RECRUIT",         TT_INVENTORY:"INVENTORY",
    TT_TRUE:"TRUE",     TT_FALSE:"FALSE",
    TT_ASSIGN:":=",     TT_SEMI:";",
    TT_LPAREN:"(",      TT_RPAREN:")",
    TT_LBRACE:"{",      TT_RBRACE:"}",
    TT_LBRACKET:"[",    TT_RBRACKET:"]",
    TT_COMMA:",",       TT_DOT:".",
    TT_PLUS:"+",        TT_MINUS:"-",
    TT_STAR:"*",        TT_SLASH:"/",
    TT_GT:">",          TT_GTE:">=",
    TT_LT:"<",          TT_LTE:"<=",
    TT_EQ:"==",         TT_NEQ:"!=",
    TT_EOF:"EOF",       TT_ID:"identifier",
    TT_NUMBER:"number", TT_STRING:"string",
}

def _name(tt): return _NAMES.get(tt, str(tt))


class ParseError(Exception):
    pass


# ═════════════════════════════════════════════════════════════════
#  RECURSIVE DESCENT PARSER
# ═════════════════════════════════════════════════════════════════
class Parser2:
    """
    Recursive-descent predictive parser for HeroScript 2.0.

    Usage:
        parser = Parser2(tokens)
        ok = parser.parse()
        # parser.log   — list of step dicts
        # parser.error — error string (if not ok)
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos    = 0
        self.log    = []
        self.error  = ""
        self._depth = 0         # call depth  (for tree indent in log)

    # ── Token access ─────────────────────────────────────────────
    def _cur(self):
        return self.tokens[self.pos]

    def _peek(self, n=1):
        i = self.pos + n
        return self.tokens[min(i, len(self.tokens) - 1)]

    # ── Core consume ─────────────────────────────────────────────
    def _eat(self, expected_tt=None):
        """
        Consume the current token.
        If expected_tt given and it doesn't match → raise ParseError
        with a context-rich, actionable message.
        """
        tok = self.tokens[self.pos]
        if expected_tt is not None and tok.ttype != expected_tt:
            raise ParseError(self._mismatch(expected_tt, tok))
        self._log_match(tok)
        self.pos += 1
        return tok

    # ── Logging helpers ───────────────────────────────────────────
    def _ind(self):
        return "  " * self._depth

    def _log(self, action, tag="rule"):
        tok = self._cur()
        self.log.append({
            "stack":      self._ind() + _name(tok.ttype),
            "input":      tok.value,
            "token_type": tok.ttype,
            "action":     self._ind() + action,
            "_tag":       tag,
        })

    def _log_match(self, tok):
        self.log.append({
            "stack":      self._ind() + f"→ {_name(tok.ttype)}",
            "input":      tok.value,
            "token_type": tok.ttype,
            "action":     self._ind() + f"Matched  '{tok.value}'",
            "_tag":       "match",
        })

    def _enter(self, label):
        self._log(f"▶  {label}", "enter")
        self._depth += 1

    def _exit(self, label):
        self._depth = max(0, self._depth - 1)
        self._log(f"◀  {label}  ✓", "exit")

    # ── Error builder ─────────────────────────────────────────────
    def _mismatch(self, expected_tt, got_tok):
        exp  = _name(expected_tt)
        got  = _name(got_tok.ttype)
        val  = got_tok.value
        pos  = got_tok.position

        # Targeted hints for the most common beginner mistakes
        HINTS = {
            # Missing ':='
            (TT_ASSIGN, TT_SEMI):
                f"Did you forget ':=' before the value?",
            (TT_ASSIGN, TT_LBRACE):
                f"Did you forget ':=' before the value?",
            (TT_ASSIGN, TT_ID):
                f"Did you miss ':=' ?",
            # Missing ';'
            (TT_SEMI, TT_LBRACE):
                "Missing ';' — statement not closed before '{'",
            (TT_SEMI, TT_RBRACE):
                "Missing ';' — statement not closed before '}'",
            (TT_SEMI, TT_SUMMON):
                "Missing ';' before next SUMMON",
            (TT_SEMI, TT_CAST):
                "Missing ';' before next CAST",
            # Wrong bracket type
            (TT_LPAREN, TT_LBRACKET):
                "Found '[' — did you mean '(' ?",
            (TT_RPAREN, TT_RBRACKET):
                "Found ']' — did you mean ')' ?",
            (TT_RPAREN, TT_SEMI):
                "Missing closing ')' — did you forget it?",
            # Missing '{' / '}'
            (TT_LBRACE, TT_SEMI):
                "Expected '{' to open a block body",
            (TT_RBRACE, TT_EOF):
                "Unexpected end-of-file — missing closing '}'",
        }
        hint = HINTS.get((expected_tt, got_tok.ttype), "")
        hint_str = f"\n        Hint: {hint}" if hint else ""

        return (
            f"Expected '{exp}' but found '{got}' ('{val}') "
            f"at position {pos}.{hint_str}"
        )

    # ══════════════════════════════════════════════════════════════
    #  ENTRY POINT
    # ══════════════════════════════════════════════════════════════
    def parse(self):
        try:
            self._parse_program()
            return True
        except ParseError as e:
            self.error = str(e)
            self.log.append({
                "stack":      "✗ ERROR",
                "input":      self._cur().value,
                "token_type": self._cur().ttype,
                "action":     f"DEFEAT — {self.error}",
                "_tag":       "defeat",
            })
            return False

    # ── Program ───────────────────────────────────────────────────
    def _parse_program(self):
        self._enter("Program")
        while self._cur().ttype != TT_EOF:
            self._parse_decl()
        self._log("VICTORY — program parsed successfully ✓", "victory")
        self._exit("Program")

    def _parse_decl(self):
        t = self._cur().ttype
        if   t == TT_GUILD:       self._parse_guild()
        elif t == TT_FORGE_SPELL: self._parse_fn_def()
        else:                     self._parse_statement()

    # ── GUILD ─────────────────────────────────────────────────────
    def _parse_guild(self):
        self._enter("GUILD")
        self._eat(TT_GUILD)

        if self._cur().ttype != TT_ID:
            raise ParseError(
                f"GUILD: expected a class name (identifier) after 'GUILD', "
                f"got '{_name(self._cur().ttype)}' ('{self._cur().value}')"
            )
        name = self._eat(TT_ID).value
        self._log(f"Class name: '{name}'")

        if self._cur().ttype != TT_LBRACE:
            raise ParseError(
                f"GUILD '{name}': expected '{{' to open class body, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_LBRACE)

        while self._cur().ttype not in (TT_RBRACE, TT_EOF):
            if self._cur().ttype == TT_FORGE_SPELL:
                self._parse_fn_def()
            elif self._cur().ttype == TT_SUMMON:
                self._parse_summon()
            else:
                t = self._cur()
                raise ParseError(
                    f"GUILD '{name}': unexpected '{t.value}' ({_name(t.ttype)}) "
                    f"inside class body — only SUMMON and FORGE_SPELL are allowed here"
                )

        if self._cur().ttype == TT_EOF:
            raise ParseError(f"GUILD '{name}': reached end-of-file — missing closing '}}'")
        self._eat(TT_RBRACE)
        self._exit("GUILD")

    # ── FORGE_SPELL ───────────────────────────────────────────────
    def _parse_fn_def(self):
        self._enter("FORGE_SPELL")
        self._eat(TT_FORGE_SPELL)

        if self._cur().ttype != TT_ID:
            raise ParseError(
                f"FORGE_SPELL: expected a function name, "
                f"got '{self._cur().value}' ({_name(self._cur().ttype)})"
            )
        name = self._eat(TT_ID).value
        self._log(f"Function: '{name}'")

        if self._cur().ttype != TT_LPAREN:
            raise ParseError(
                f"FORGE_SPELL '{name}': expected '(' after name, "
                f"got '{self._cur().value}' — "
                f"syntax: FORGE_SPELL {name}(params) {{ body }}"
            )
        self._eat(TT_LPAREN)
        self._parse_param_list(name)

        if self._cur().ttype != TT_RPAREN:
            raise ParseError(
                f"FORGE_SPELL '{name}': expected ')' to close parameter list, "
                f"got '{self._cur().value}' — "
                f"did you miss a ',' between parameters?"
            )
        self._eat(TT_RPAREN)

        if self._cur().ttype != TT_LBRACE:
            raise ParseError(
                f"FORGE_SPELL '{name}': expected '{{' to open function body, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_LBRACE)

        while self._cur().ttype not in (TT_RBRACE, TT_EOF):
            self._parse_decl()

        if self._cur().ttype == TT_EOF:
            raise ParseError(
                f"FORGE_SPELL '{name}': reached end-of-file — missing closing '}}'"
            )
        self._eat(TT_RBRACE)
        self._exit("FORGE_SPELL")

    def _parse_param_list(self, fn_name=""):
        if self._cur().ttype == TT_RPAREN:
            self._log("Parameters: (none)")
            return
        if self._cur().ttype != TT_ID:
            raise ParseError(
                f"FORGE_SPELL '{fn_name}': expected parameter name, "
                f"got '{self._cur().value}' ({_name(self._cur().ttype)})"
            )
        self._eat(TT_ID)
        while self._cur().ttype == TT_COMMA:
            self._eat(TT_COMMA)
            if self._cur().ttype != TT_ID:
                raise ParseError(
                    f"FORGE_SPELL '{fn_name}': expected parameter name after ',', "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_ID)

    # ── Statements dispatcher ─────────────────────────────────────
    def _parse_statement(self):
        t  = self._cur().ttype
        v  = self._cur().value
        p  = self._cur().position

        if   t == TT_SUMMON:  self._parse_summon()
        elif t == TT_CAST:    self._parse_cast()
        elif t == TT_LOOT:    self._parse_loot()
        elif t == TT_SLAY:    self._parse_slay()
        elif t == TT_BESTOW:  self._parse_bestow()
        elif t == TT_BATTLE:  self._parse_battle()
        elif t == TT_QUEST:   self._parse_quest()
        elif t == TT_ID:      self._parse_call_stmt()
        else:
            if t == TT_OTHERWISE:
                raise ParseError(
                    f"Unexpected 'OTHERWISE' at position {p} — "
                    f"OTHERWISE must directly follow a closing '}}' of a QUEST block"
                )
            if t in _NAMES:
                raise ParseError(
                    f"Unexpected keyword '{v}' at position {p} — "
                    f"'{v}' cannot start a statement in this position.\n"
                    f"        Valid statement starters: SUMMON CAST BATTLE QUEST "
                    f"LOOT SLAY BESTOW FORGE_SPELL GUILD, or a function name"
                )
            raise ParseError(
                f"Unexpected '{v}' ({_name(t)}) at position {p}"
            )

    # ── SUMMON ────────────────────────────────────────────────────
    def _parse_summon(self):
        self._enter("SUMMON")
        self._eat(TT_SUMMON)

        if self._cur().ttype != TT_ID:
            raise ParseError(
                f"SUMMON: expected a variable name, "
                f"got '{self._cur().value}' ({_name(self._cur().ttype)}) — "
                f"syntax:  SUMMON varName := value;"
            )
        name = self._eat(TT_ID).value

        if self._cur().ttype == TT_LBRACKET:
            # ── Array declaration ─────────────────────────────────
            self._log(f"Array declaration: {name}[]")
            self._eat(TT_LBRACKET)

            if self._cur().ttype != TT_RBRACKET:
                raise ParseError(
                    f"SUMMON {name}[...]: expected empty '[]' — "
                    f"arrays don't take a size here.\n"
                    f"        Correct: SUMMON {name}[] := INVENTORY[v1, v2, ...];"
                )
            self._eat(TT_RBRACKET)

            if self._cur().ttype != TT_ASSIGN:
                raise ParseError(
                    f"SUMMON {name}[]: expected ':=' after '[]', "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_ASSIGN)

            if self._cur().ttype != TT_INVENTORY:
                raise ParseError(
                    f"SUMMON {name}[]: expected INVENTORY[...] after ':=', "
                    f"got '{self._cur().value}' — "
                    f"arrays must be initialised with INVENTORY[v1, v2, ...]"
                )
            self._eat(TT_INVENTORY)

            if self._cur().ttype != TT_LBRACKET:
                raise ParseError(
                    f"SUMMON {name}[]: expected '[' after INVENTORY, "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_LBRACKET)
            self._parse_expr_list()

            if self._cur().ttype != TT_RBRACKET:
                raise ParseError(
                    f"SUMMON {name}[]: expected ']' to close INVENTORY list, "
                    f"got '{self._cur().value}' — did you miss a ',' between items?"
                )
            self._eat(TT_RBRACKET)

        else:
            # ── Scalar declaration ────────────────────────────────
            self._log(f"Scalar declaration: {name}")
            if self._cur().ttype != TT_ASSIGN:
                t = self._cur()
                if t.ttype == TT_SEMI:
                    raise ParseError(
                        f"SUMMON {name}: expected ':= value' before ';' — "
                        f"variables must be initialised.\n"
                        f"        Correct: SUMMON {name} := value;"
                    )
                if t.ttype == TT_LBRACE:
                    raise ParseError(
                        f"SUMMON {name}: unexpected '{{' — "
                        f"did you mean SUMMON {name} := value; ?"
                    )
                raise ParseError(
                    f"SUMMON {name}: expected ':=' but got "
                    f"'{t.value}' ({_name(t.ttype)}) at position {t.position}"
                )
            self._eat(TT_ASSIGN)
            self._parse_expr()

        if self._cur().ttype != TT_SEMI:
            tok = self._cur()
            raise ParseError(
                f"SUMMON {name}: expected ';' at end of declaration, "
                f"got '{tok.value}' ({_name(tok.ttype)}) at position {tok.position}"
            )
        self._eat(TT_SEMI)
        self._exit("SUMMON")

    # ── CAST ──────────────────────────────────────────────────────
    def _parse_cast(self):
        self._enter("CAST")
        self._eat(TT_CAST)

        if self._cur().ttype != TT_ID:
            raise ParseError(
                f"CAST: expected a variable name after 'CAST', "
                f"got '{self._cur().value}' ({_name(self._cur().ttype)})"
            )
        name = self._eat(TT_ID).value

        if self._cur().ttype == TT_LBRACKET:
            # CAST x[i] := expr;
            self._log(f"Array element: {name}[i] := …")
            self._eat(TT_LBRACKET)
            self._parse_expr()
            if self._cur().ttype != TT_RBRACKET:
                raise ParseError(
                    f"CAST {name}[…]: expected ']' after index, "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_RBRACKET)
            if self._cur().ttype != TT_ASSIGN:
                raise ParseError(
                    f"CAST {name}[…]: expected ':=' after ']', "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_ASSIGN)
            self._parse_expr()

        elif self._cur().ttype == TT_DOT:
            # CAST obj.field := expr;
            self._eat(TT_DOT)
            if self._cur().ttype != TT_ID:
                raise ParseError(
                    f"CAST {name}.: expected field name after '.', "
                    f"got '{self._cur().value}'"
                )
            field = self._eat(TT_ID).value
            self._log(f"Member: {name}.{field} := …")
            if self._cur().ttype != TT_ASSIGN:
                raise ParseError(
                    f"CAST {name}.{field}: expected ':=', "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_ASSIGN)
            self._parse_expr()

        else:
            # CAST x := expr;
            self._log(f"Variable: {name} := …")
            if self._cur().ttype != TT_ASSIGN:
                t = self._cur()
                if t.ttype == TT_LBRACKET:
                    raise ParseError(
                        f"CAST {name}: found '[' — for array element use: "
                        f"CAST {name}[index] := value;"
                    )
                raise ParseError(
                    f"CAST {name}: expected ':=' but got "
                    f"'{t.value}' ({_name(t.ttype)}) at position {t.position}"
                )
            self._eat(TT_ASSIGN)
            self._parse_expr()

        if self._cur().ttype != TT_SEMI:
            raise ParseError(
                f"CAST {name}: missing ';' at end of assignment"
            )
        self._eat(TT_SEMI)
        self._exit("CAST")

    # ── LOOT ──────────────────────────────────────────────────────
    def _parse_loot(self):
        self._enter("LOOT")
        self._eat(TT_LOOT)
        if self._cur().ttype != TT_LPAREN:
            raise ParseError(
                f"LOOT: expected '(' but got '{self._cur().value}' — "
                f"correct syntax: LOOT(expr);"
            )
        self._eat(TT_LPAREN)
        self._parse_expr()
        if self._cur().ttype != TT_RPAREN:
            raise ParseError(
                f"LOOT: expected ')' to close expression, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_RPAREN)
        if self._cur().ttype != TT_SEMI:
            raise ParseError("LOOT: missing ';' after statement")
        self._eat(TT_SEMI)
        self._exit("LOOT")

    # ── SLAY ──────────────────────────────────────────────────────
    def _parse_slay(self):
        self._enter("SLAY")
        self._eat(TT_SLAY)
        if self._cur().ttype != TT_LPAREN:
            raise ParseError(
                f"SLAY: expected '(' but got '{self._cur().value}' — "
                f"correct syntax: SLAY(expr);"
            )
        self._eat(TT_LPAREN)
        self._parse_expr()
        if self._cur().ttype != TT_RPAREN:
            raise ParseError(
                f"SLAY: expected ')' to close expression, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_RPAREN)
        if self._cur().ttype != TT_SEMI:
            raise ParseError("SLAY: missing ';' after statement")
        self._eat(TT_SEMI)
        self._exit("SLAY")

    # ── BESTOW ────────────────────────────────────────────────────
    def _parse_bestow(self):
        self._enter("BESTOW")
        self._eat(TT_BESTOW)
        self._parse_expr()
        if self._cur().ttype != TT_SEMI:
            raise ParseError("BESTOW: missing ';' after return value")
        self._eat(TT_SEMI)
        self._exit("BESTOW")

    # ── BATTLE ────────────────────────────────────────────────────
    def _parse_battle(self):
        self._enter("BATTLE loop")
        self._eat(TT_BATTLE)

        if self._cur().ttype != TT_LPAREN:
            raise ParseError(
                f"BATTLE: expected '(' before condition, "
                f"got '{self._cur().value}' — "
                f"correct syntax: BATTLE (condition) {{ body }}"
            )
        self._eat(TT_LPAREN)
        self._parse_condition("BATTLE")

        if self._cur().ttype != TT_RPAREN:
            raise ParseError(
                f"BATTLE condition: expected ')' after condition, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_RPAREN)

        if self._cur().ttype != TT_LBRACE:
            raise ParseError(
                f"BATTLE: expected '{{' to open loop body, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_LBRACE)
        count = 0
        while self._cur().ttype not in (TT_RBRACE, TT_EOF):
            self._parse_decl(); count += 1
        if self._cur().ttype == TT_EOF:
            raise ParseError("BATTLE: missing closing '}' — loop body not closed")
        self._eat(TT_RBRACE)
        self._log(f"Loop body: {count} statement(s)")
        self._exit("BATTLE loop")

    # ── QUEST / OTHERWISE ─────────────────────────────────────────
    def _parse_quest(self):
        self._enter("QUEST if-statement")
        self._eat(TT_QUEST)

        if self._cur().ttype != TT_LPAREN:
            raise ParseError(
                f"QUEST: expected '(' before condition, "
                f"got '{self._cur().value}' — "
                f"correct syntax: QUEST (condition) {{ body }}"
            )
        self._eat(TT_LPAREN)
        self._parse_condition("QUEST")

        if self._cur().ttype != TT_RPAREN:
            raise ParseError(
                f"QUEST condition: expected ')' after condition, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_RPAREN)

        if self._cur().ttype != TT_LBRACE:
            raise ParseError(
                f"QUEST: expected '{{' to open if-body, "
                f"got '{self._cur().value}'"
            )
        self._eat(TT_LBRACE)
        while self._cur().ttype not in (TT_RBRACE, TT_EOF):
            self._parse_decl()
        if self._cur().ttype == TT_EOF:
            raise ParseError("QUEST: missing closing '}'")
        self._eat(TT_RBRACE)

        if self._cur().ttype == TT_OTHERWISE:
            self._eat(TT_OTHERWISE)
            if self._cur().ttype != TT_LBRACE:
                raise ParseError(
                    f"OTHERWISE: expected '{{' to open else-body, "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_LBRACE)
            while self._cur().ttype not in (TT_RBRACE, TT_EOF):
                self._parse_decl()
            if self._cur().ttype == TT_EOF:
                raise ParseError("OTHERWISE: missing closing '}'")
            self._eat(TT_RBRACE)

        self._exit("QUEST if-statement")

    # ── Bare function call statement ──────────────────────────────
    def _parse_call_stmt(self):
        self._enter("call statement")
        name = self._eat(TT_ID).value

        if self._cur().ttype != TT_LPAREN:
            t = self._cur()
            if t.ttype == TT_LBRACKET:
                raise ParseError(
                    f"'{name}[': unexpected — to declare an array:\n"
                    f"        SUMMON {name}[] := INVENTORY[...];\n"
                    f"        To assign an element:\n"
                    f"        CAST {name}[index] := value;"
                )
            if t.ttype == TT_ASSIGN:
                raise ParseError(
                    f"'{name} :=': cannot assign without a keyword — \n"
                    f"        To re-assign an existing variable: CAST {name} := expr;\n"
                    f"        To declare a new variable:         SUMMON {name} := expr;"
                )
            if t.ttype == TT_DOT:
                raise ParseError(
                    f"'{name}.': member assignment as bare statement — \n"
                    f"        Use: CAST {name}.field := value;"
                )
            raise ParseError(
                f"'{name}' is not a valid statement — "
                f"did you mean to call a function?  Syntax: {name}(args);\n"
                f"        Or prefix with SUMMON / CAST / BATTLE / QUEST"
            )

        self._eat(TT_LPAREN)
        self._parse_arg_list()

        if self._cur().ttype != TT_RPAREN:
            raise ParseError(
                f"Call '{name}(…)': expected ')' to close argument list, "
                f"got '{self._cur().value}' — did you miss a ','?"
            )
        self._eat(TT_RPAREN)

        if self._cur().ttype != TT_SEMI:
            raise ParseError(
                f"Call '{name}(…)': missing ';' after function call"
            )
        self._eat(TT_SEMI)
        self._exit("call statement")

    # ── Condition ─────────────────────────────────────────────────
    def _parse_condition(self, parent=""):
        self._enter(f"condition")
        self._parse_expr()

        if self._cur().ttype not in RELOPS:
            t = self._cur()
            raise ParseError(
                f"{parent} condition: expected a relational operator "
                f"(>, >=, <, <=, ==, !=) but got "
                f"'{t.value}' ({_name(t.ttype)}) at position {t.position}\n"
                f"        Example: {parent} (hp > 0) {{ }}"
            )
        op = self._eat()
        self._log(f"Relop: '{op.value}'")
        self._parse_expr()
        self._exit(f"condition")

    # ── Expressions ───────────────────────────────────────────────
    def _parse_expr_list(self):
        if self._cur().ttype == TT_RBRACKET: return
        self._parse_expr()
        while self._cur().ttype == TT_COMMA:
            self._eat(TT_COMMA)
            self._parse_expr()

    def _parse_arg_list(self):
        if self._cur().ttype == TT_RPAREN: return
        self._parse_expr()
        while self._cur().ttype == TT_COMMA:
            self._eat(TT_COMMA)
            self._parse_expr()

    def _parse_expr(self):
        """expr → term (('+' | '-') term)*"""
        self._parse_term()
        while self._cur().ttype in (TT_PLUS, TT_MINUS):
            self._eat()
            self._parse_term()

    def _parse_term(self):
        """term → factor (('*' | '/') factor)*"""
        self._parse_factor()
        while self._cur().ttype in (TT_STAR, TT_SLASH):
            self._eat()
            self._parse_factor()

    def _parse_factor(self):
        """factor → NUMBER | STRING | TRUE | FALSE | '-' factor | '(' expr ')' | id…"""
        t  = self._cur()
        tt = t.ttype

        if tt in (TT_NUMBER, TT_STRING, TT_TRUE, TT_FALSE):
            self._eat(); return

        if tt == TT_MINUS:
            self._eat(); self._parse_factor(); return

        if tt == TT_LPAREN:
            self._eat(TT_LPAREN)
            self._parse_expr()
            if self._cur().ttype != TT_RPAREN:
                raise ParseError(
                    f"Expression: expected ')' to close grouped expression, "
                    f"got '{self._cur().value}'"
                )
            self._eat(TT_RPAREN); return

        if tt == TT_ID:
            name = self._eat(TT_ID).value
            if self._cur().ttype == TT_LPAREN:
                self._eat(TT_LPAREN)
                self._parse_arg_list()
                if self._cur().ttype != TT_RPAREN:
                    raise ParseError(f"Call '{name}(…)': missing closing ')'")
                self._eat(TT_RPAREN)
            elif self._cur().ttype == TT_LBRACKET:
                self._eat(TT_LBRACKET)
                self._parse_expr()
                if self._cur().ttype != TT_RBRACKET:
                    raise ParseError(f"'{name}[…]': missing closing ']'")
                self._eat(TT_RBRACKET)
            elif self._cur().ttype == TT_DOT:
                self._eat(TT_DOT)
                if self._cur().ttype != TT_ID:
                    raise ParseError(
                        f"'{name}.': expected field name after '.', "
                        f"got '{self._cur().value}'"
                    )
                self._eat(TT_ID)
            return

        raise ParseError(
            f"Invalid expression: unexpected '{t.value}' ({_name(tt)}) "
            f"at position {t.position} — "
            f"expected a number, string, TRUE/FALSE, variable name, or '(expr)'"
        )
