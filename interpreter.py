"""
HeroScript 2.0 — Simple Tree-Walking Interpreter
Runs HeroScript source after successful lex+parse and
collects output from LOOT / SLAY statements.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from non_recursive_descent.scanner import (
    TT_EOF, TT_SUMMON, TT_CAST, TT_BATTLE, TT_QUEST,
    TT_OTHERWISE, TT_LOOT, TT_SLAY, TT_BESTOW,
    TT_FORGE_SPELL, TT_GUILD, TT_INVENTORY,
    TT_ID, TT_NUMBER, TT_STRING, TT_TRUE, TT_FALSE,
    TT_ASSIGN, TT_SEMI, TT_PLUS, TT_MINUS,
    TT_STAR, TT_SLASH, TT_GT, TT_GTE,
    TT_LT, TT_LTE, TT_EQ, TT_NEQ,
    TT_LPAREN, TT_RPAREN, TT_LBRACE, TT_RBRACE,
    TT_LBRACKET, TT_RBRACKET, TT_COMMA, TT_DOT,
)

MAX_ITER = 500          # loop guard


# ── Signal exceptions ─────────────────────────────────────────────
class _Return(Exception):
    def __init__(self, value): self.value = value

class _Break(Exception): pass


# ═════════════════════════════════════════════════════════════════
#  INTERPRETER
# ═════════════════════════════════════════════════════════════════
class Interpreter:
    """
    Shared-state interpreter.  Sub-interpreters created by _sub()
    reference the same output list, scope stack, and function table
    so nested calls / loops see the same environment.
    """

    def __init__(self, tokens):
        self._eof  = tokens[-1]        # TT_EOF sentinel token
        self._toks = tokens
        self._pos  = 0
        # Shared mutable state
        self.output = []               # list of output lines
        self._env   = [{}]             # scope stack  (list of dicts)
        self._fns   = {}               # name → (params, body_toks)

    # ── Sub-interpreter (shares state) ───────────────────────────
    def _sub(self, toks):
        s = object.__new__(Interpreter)
        s._eof    = self._eof
        s._toks   = toks + [self._eof]
        s._pos    = 0
        s.output  = self.output        # shared
        s._env    = self._env          # shared
        s._fns    = self._fns          # shared
        return s

    # ── Scope helpers ─────────────────────────────────────────────
    def _push(self): self._env.append({})
    def _pop(self):  self._env.pop()

    def _read(self, name):
        for scope in reversed(self._env):
            if name in scope:
                return scope[name]
        raise RuntimeError(f"Undefined variable '{name}'")

    def _write(self, name, val):
        for scope in reversed(self._env):
            if name in scope:
                scope[name] = val
                return
        self._env[-1][name] = val      # create in current scope

    def _define(self, name, val):
        self._env[-1][name] = val

    # ── Token helpers ─────────────────────────────────────────────
    def _cur(self):
        return self._toks[self._pos]

    def _eat(self, tt=None):
        tok = self._toks[self._pos]
        if tt and tok.ttype != tt:
            raise RuntimeError(
                f"Expected {tt!r}, got {tok.ttype!r} ({tok.value!r})")
        self._pos += 1
        return tok

    # ── Block capture helpers ────────────────────────────────────
    def _capture_paren(self):
        """Eat '(' ... ')' and return token slice of interior."""
        self._eat(TT_LPAREN)
        start, depth = self._pos, 1
        while self._cur().ttype != TT_EOF:
            if self._cur().ttype == TT_LPAREN:  depth += 1
            elif self._cur().ttype == TT_RPAREN:
                depth -= 1
                if depth == 0: break
            self._pos += 1
        inner = self._toks[start:self._pos]
        self._eat(TT_RPAREN)
        return inner

    def _capture_brace(self):
        """Eat '{' ... '}' and return token slice of body."""
        self._eat(TT_LBRACE)
        start, depth = self._pos, 1
        while self._cur().ttype != TT_EOF:
            if self._cur().ttype == TT_LBRACE:  depth += 1
            elif self._cur().ttype == TT_RBRACE:
                depth -= 1
                if depth == 0: break
            self._pos += 1
        inner = self._toks[start:self._pos]
        self._eat(TT_RBRACE)
        return inner

    # ── Value formatting ─────────────────────────────────────────
    def _fmt(self, v):
        if v is None:                        return "NULL"
        if isinstance(v, bool):              return "TRUE" if v else "FALSE"
        if isinstance(v, float) and v == int(v): return str(int(v))
        if isinstance(v, list):
            return "[" + ", ".join(self._fmt(x) for x in v) + "]"
        return str(v)

    # ══════════════════════════════════════════════════════════════
    #  ENTRY POINT
    # ══════════════════════════════════════════════════════════════
    def run(self):
        """
        Returns (success: bool, output: list[str]).
        success is False only on a runtime error.
        """
        try:
            while self._cur().ttype != TT_EOF:
                self._exec_decl()
            return True, self.output
        except RuntimeError as e:
            self.output.append(("error", f"⚠  Runtime Error: {e}"))
            return False, self.output

    # ── Declarations ─────────────────────────────────────────────
    def _exec_decl(self):
        t = self._cur().ttype
        if   t == TT_GUILD:      self._exec_guild()
        elif t == TT_FORGE_SPELL:self._exec_fn_def()
        else:                    self._exec_stmt()

    def _exec_guild(self):
        """Parse a GUILD block — just captures it (no instantiation)."""
        self._eat(TT_GUILD)
        self._eat(TT_ID)          # guild name (ignored at top level)
        body = self._capture_brace()
        # Register any FORGE_SPELLs inside the guild
        sub = self._sub(body)
        while sub._cur().ttype != TT_EOF:
            if sub._cur().ttype == TT_FORGE_SPELL:
                sub._exec_fn_def()
            elif sub._cur().ttype == TT_SUMMON:
                # member variable — evaluate and define in global scope
                sub._exec_summon()
            else:
                # skip unknown guild member tokens
                while sub._cur().ttype not in (TT_SEMI, TT_RBRACE, TT_EOF):
                    sub._pos += 1
                if sub._cur().ttype == TT_SEMI:
                    sub._pos += 1

    def _exec_fn_def(self):
        self._eat(TT_FORGE_SPELL)
        name   = self._eat(TT_ID).value
        self._eat(TT_LPAREN)
        params = self._parse_params()
        self._eat(TT_RPAREN)
        body   = self._capture_brace()
        self._fns[name] = (params, body)

    def _parse_params(self):
        params = []
        if self._cur().ttype != TT_RPAREN:
            params.append(self._eat(TT_ID).value)
            while self._cur().ttype == TT_COMMA:
                self._eat(TT_COMMA)
                params.append(self._eat(TT_ID).value)
        return params

    # ── Statements ───────────────────────────────────────────────
    def _exec_stmt(self):
        t = self._cur().ttype
        if   t == TT_SUMMON:      self._exec_summon()
        elif t == TT_CAST:        self._exec_cast()
        elif t == TT_LOOT:        self._exec_loot()
        elif t == TT_SLAY:        self._exec_slay()
        elif t == TT_BESTOW:      self._exec_bestow()
        elif t == TT_BATTLE:      self._exec_battle()
        elif t == TT_QUEST:       self._exec_quest()
        elif t == TT_FORGE_SPELL: self._exec_fn_def()
        elif t == TT_ID:          self._exec_id_stmt()
        else:
            # skip unknown statement to next semicolon
            while self._cur().ttype not in (TT_SEMI, TT_EOF, TT_RBRACE):
                self._pos += 1
            if self._cur().ttype == TT_SEMI:
                self._pos += 1

    def _exec_summon(self):
        self._eat(TT_SUMMON)
        name = self._eat(TT_ID).value
        if self._cur().ttype == TT_LBRACKET:
            # SUMMON x[] := INVENTORY[a, b, c];
            self._eat(TT_LBRACKET); self._eat(TT_RBRACKET)
            self._eat(TT_ASSIGN);   self._eat(TT_INVENTORY)
            self._eat(TT_LBRACKET)
            vals = []
            if self._cur().ttype != TT_RBRACKET:
                vals.append(self._eval_expr())
                while self._cur().ttype == TT_COMMA:
                    self._eat(TT_COMMA)
                    vals.append(self._eval_expr())
            self._eat(TT_RBRACKET); self._eat(TT_SEMI)
            self._define(name, vals)
        else:
            self._eat(TT_ASSIGN)
            val = self._eval_expr()
            self._eat(TT_SEMI)
            self._define(name, val)

    def _exec_cast(self):
        self._eat(TT_CAST)
        name = self._eat(TT_ID).value
        if self._cur().ttype == TT_LBRACKET:
            self._eat(TT_LBRACKET)
            idx = self._eval_expr()
            self._eat(TT_RBRACKET); self._eat(TT_ASSIGN)
            val = self._eval_expr(); self._eat(TT_SEMI)
            arr = self._read(name)
            if isinstance(arr, list): arr[int(idx)] = val
        elif self._cur().ttype == TT_DOT:
            self._eat(TT_DOT)
            field = self._eat(TT_ID).value
            self._eat(TT_ASSIGN)
            val = self._eval_expr(); self._eat(TT_SEMI)
            obj = self._read(name)
            if isinstance(obj, dict): obj[field] = val
        else:
            self._eat(TT_ASSIGN)
            val = self._eval_expr(); self._eat(TT_SEMI)
            self._write(name, val)

    def _exec_loot(self):
        self._eat(TT_LOOT); self._eat(TT_LPAREN)
        val = self._eval_expr()
        self._eat(TT_RPAREN); self._eat(TT_SEMI)
        self.output.append(("loot", f"🎁  LOOT  →  {self._fmt(val)}"))

    def _exec_slay(self):
        self._eat(TT_SLAY); self._eat(TT_LPAREN)
        val = self._eval_expr()
        self._eat(TT_RPAREN); self._eat(TT_SEMI)
        self.output.append(("slay", f"💀  SLAY  →  {self._fmt(val)}"))

    def _exec_bestow(self):
        self._eat(TT_BESTOW)
        val = self._eval_expr()
        self._eat(TT_SEMI)
        raise _Return(val)

    def _exec_battle(self):
        self._eat(TT_BATTLE)
        cond_toks = self._capture_paren()
        body_toks = self._capture_brace()
        iters = 0
        while self._eval_cond(cond_toks) and iters < MAX_ITER:
            self._push()
            try:
                sub = self._sub(body_toks)
                while sub._cur().ttype != TT_EOF:
                    sub._exec_decl()
            except _Break:
                self._pop()
                break
            except _Return:
                self._pop()
                raise
            else:
                self._pop()
            iters += 1
        if iters >= MAX_ITER:
            self.output.append(
                ("warn", f"⚠   Loop stopped after {MAX_ITER} iterations"))

    def _exec_quest(self):
        self._eat(TT_QUEST)
        cond_toks = self._capture_paren()
        body_toks = self._capture_brace()
        else_toks = None
        if self._cur().ttype == TT_OTHERWISE:
            self._eat(TT_OTHERWISE)
            else_toks = self._capture_brace()

        branch = body_toks if self._eval_cond(cond_toks) else else_toks
        if branch is not None:
            self._push()
            try:
                sub = self._sub(branch)
                while sub._cur().ttype != TT_EOF:
                    sub._exec_decl()
            except _Return:
                self._pop()
                raise
            else:
                self._pop()

    def _exec_id_stmt(self):
        name = self._eat(TT_ID).value
        if self._cur().ttype == TT_LPAREN:
            self._eat(TT_LPAREN)
            args = self._parse_args()
            self._eat(TT_RPAREN); self._eat(TT_SEMI)
            self._call(name, args)
        else:
            while self._cur().ttype not in (TT_SEMI, TT_EOF): self._pos += 1
            if self._cur().ttype == TT_SEMI: self._pos += 1

    def _parse_args(self):
        args = []
        if self._cur().ttype != TT_RPAREN:
            args.append(self._eval_expr())
            while self._cur().ttype == TT_COMMA:
                self._eat(TT_COMMA)
                args.append(self._eval_expr())
        return args

    def _call(self, name, args):
        if name not in self._fns:
            return None
        params, body = self._fns[name]
        self._push()
        for p, a in zip(params, args):
            self._define(p, a)
        try:
            sub = self._sub(body)
            while sub._cur().ttype != TT_EOF:
                sub._exec_decl()
        except _Return as r:
            self._pop()
            return r.value
        self._pop()
        return None

    # ── Condition evaluation ──────────────────────────────────────
    def _eval_cond(self, cond_toks):
        sub   = self._sub(cond_toks)
        left  = sub._eval_expr()
        op    = sub._cur().ttype
        sub._pos += 1
        right = sub._eval_expr()
        if op == TT_GT:  return left >  right
        if op == TT_GTE: return left >= right
        if op == TT_LT:  return left <  right
        if op == TT_LTE: return left <= right
        if op == TT_EQ:  return left == right
        if op == TT_NEQ: return left != right
        raise RuntimeError(f"Unknown relop token: {op!r}")

    # ── Expression evaluation ────────────────────────────────────
    def _eval_expr(self):
        left = self._eval_term()
        while self._cur().ttype in (TT_PLUS, TT_MINUS):
            op = self._eat()
            right = self._eval_term()
            if op.ttype == TT_PLUS:
                left = (str(left) + str(right)
                        if isinstance(left, str) or isinstance(right, str)
                        else left + right)
            else:
                left = left - right
        return left

    def _eval_term(self):
        left = self._eval_factor()
        while self._cur().ttype in (TT_STAR, TT_SLASH):
            op = self._eat()
            right = self._eval_factor()
            if op.ttype == TT_STAR:
                left = left * right
            else:
                if right == 0: raise RuntimeError("Division by zero")
                left = left / right
        return left

    def _eval_factor(self):
        tok = self._cur()
        tt  = tok.ttype

        if tt == TT_NUMBER:
            self._pos += 1
            return float(tok.value) if '.' in tok.value else int(tok.value)

        if tt == TT_STRING:
            self._pos += 1
            return tok.value.strip('"\'')

        if tt == TT_TRUE:
            self._pos += 1; return True

        if tt == TT_FALSE:
            self._pos += 1; return False

        if tt == TT_MINUS:
            self._pos += 1
            return -self._eval_factor()

        if tt == TT_LPAREN:
            self._pos += 1
            val = self._eval_expr()
            self._eat(TT_RPAREN)
            return val

        if tt == TT_ID:
            self._pos += 1
            name = tok.value
            # function call
            if self._cur().ttype == TT_LPAREN:
                self._eat(TT_LPAREN)
                args = self._parse_args()
                self._eat(TT_RPAREN)
                return self._call(name, args)
            # array index
            if self._cur().ttype == TT_LBRACKET:
                self._eat(TT_LBRACKET)
                idx = self._eval_expr()
                self._eat(TT_RBRACKET)
                arr = self._read(name)
                return arr[int(idx)] if isinstance(arr, list) else None
            # member access
            if self._cur().ttype == TT_DOT:
                self._eat(TT_DOT)
                field = self._eat(TT_ID).value
                obj = self._read(name)
                return obj.get(field, None) if isinstance(obj, dict) else None
            return self._read(name)

        raise RuntimeError(
            f"Unexpected token in expression: {tt!r} ({tok.value!r})")
