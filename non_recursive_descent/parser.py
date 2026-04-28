"""
HeroScript 2.0 — LL(1) Parser
"""
from collections import defaultdict
from non_recursive_descent.scanner import *

EPSILON = "ε"
END     = "$"

# ─────────────────────────────────────────────────────────────
#  LL(1) GRAMMAR — fully disambiguated
# ─────────────────────────────────────────────────────────────
PRODUCTIONS = {
    "program":    [["decl_list"]],
    "decl_list":  [["decl","decl_list"],[EPSILON]],
    "decl":       [
        [TT_GUILD,       TT_ID, TT_LBRACE, "member_list", TT_RBRACE],
        [TT_FORGE_SPELL, TT_ID, TT_LPAREN, "param_list", TT_RPAREN,
                         TT_LBRACE, "stmt_list", TT_RBRACE],
        ["statement"],
    ],

    # ── Guild members ──
    "member_list": [["member","member_list"],[EPSILON]],
    "member":      [
        [TT_FORGE_SPELL, TT_ID, TT_LPAREN, "param_list", TT_RPAREN,
                         TT_LBRACE, "stmt_list", TT_RBRACE],
        [TT_SUMMON, TT_ID, "summon_tail"],
    ],

    # ── Parameters ──
    "param_list":  [[TT_ID,"param_rest"],[EPSILON]],
    "param_rest":  [[TT_COMMA,TT_ID,"param_rest"],[EPSILON]],

    # ── Statements ──
    "stmt_list":   [["statement","stmt_list"],[EPSILON]],
    "statement":   [
        [TT_SUMMON,    TT_ID, "summon_tail"],
        [TT_CAST,      TT_ID, "cast_tail"],
        [TT_BATTLE,    TT_LPAREN,"condition",TT_RPAREN,TT_LBRACE,"stmt_list",TT_RBRACE],
        [TT_QUEST,     TT_LPAREN,"condition",TT_RPAREN,TT_LBRACE,"stmt_list",TT_RBRACE,"quest_else"],
        [TT_LOOT,      TT_LPAREN,"expr",TT_RPAREN,TT_SEMI],
        [TT_SLAY,      TT_LPAREN,"expr",TT_RPAREN,TT_SEMI],
        [TT_BESTOW,    "expr",TT_SEMI],
        ["call_stmt"],       # bare function call: ID(args);
    ],

    # SUMMON ID then either   := expr ;   OR   [] := INVENTORY[args] ;
    "summon_tail": [
        [TT_LBRACKET, TT_RBRACKET, TT_ASSIGN, TT_INVENTORY,
         TT_LBRACKET, "arg_list", TT_RBRACKET, TT_SEMI],   # array
        [TT_ASSIGN, "expr", TT_SEMI],                       # simple
    ],

    # CAST ID then either   := expr ;   OR   [expr] := expr ;   OR   .field := expr ;
    "cast_tail":   [
        [TT_LBRACKET, "expr", TT_RBRACKET, TT_ASSIGN, "expr", TT_SEMI],   # array index
        [TT_DOT, TT_ID, TT_ASSIGN, "expr", TT_SEMI],                       # member
        [TT_ASSIGN, "expr", TT_SEMI],                                       # simple
    ],

    # bare call statement: ID ( args ) ;
    "call_stmt":   [[TT_ID, TT_LPAREN, "arg_list", TT_RPAREN, TT_SEMI]],

    "quest_else":  [[TT_OTHERWISE,TT_LBRACE,"stmt_list",TT_RBRACE],[EPSILON]],

    # ── Condition ──
    "condition":   [["expr","relop","expr"]],
    "relop":       [[TT_GT],[TT_GTE],[TT_LT],[TT_LTE],[TT_EQ],[TT_NEQ]],

    # ── Expressions ──
    "expr":        [["term","expr_rest"]],
    "expr_rest":   [[TT_PLUS,"term","expr_rest"],[TT_MINUS,"term","expr_rest"],[EPSILON]],
    "term":        [["factor","term_rest"]],
    "term_rest":   [[TT_STAR,"factor","term_rest"],[TT_SLASH,"factor","term_rest"],[EPSILON]],
    "factor":      [
        [TT_NUMBER],[TT_STRING],[TT_TRUE],[TT_FALSE],
        [TT_ID,"factor_tail"],
        [TT_LPAREN,"expr",TT_RPAREN],
    ],
    # After an ID: call / member-access / array-index / nothing
    "factor_tail": [
        [TT_LPAREN,   "arg_list", TT_RPAREN],
        [TT_DOT,      TT_ID, "method_tail"],
        [TT_LBRACKET, "expr", TT_RBRACKET],
        [EPSILON],
    ],
    "method_tail": [
        [TT_LPAREN, "arg_list", TT_RPAREN],
        [EPSILON],
    ],
    "arg_list":    [["expr","arg_rest"],[EPSILON]],
    "arg_rest":    [[TT_COMMA,"expr","arg_rest"],[EPSILON]],
}


def compute_first(prods):
    first = defaultdict(set)
    def f(sym):
        if sym not in prods: return {sym}
        if first[sym]: return first[sym]
        for prod in prods[sym]:
            for s in prod:
                fs = f(s); first[sym] |= fs-{EPSILON}
                if EPSILON not in fs: break
            else: first[sym].add(EPSILON)
        return first[sym]
    for nt in prods: f(nt)
    return first

def compute_follow(prods, first, start="program"):
    follow = defaultdict(set)
    follow[start].update({END, TT_EOF})
    changed = True
    while changed:
        changed = False
        for A, alts in prods.items():
            for prod in alts:
                for i,B in enumerate(prod):
                    if B not in prods: continue
                    tr = set(); ae = True
                    for s in prod[i+1:]:
                        fs = first[s] if s in first else {s}
                        tr |= fs-{EPSILON}
                        if EPSILON not in fs: ae=False; break
                    if ae: tr |= follow[A]
                    b4 = len(follow[B]); follow[B] |= tr
                    if len(follow[B])!=b4: changed=True
    return follow

def build_table(prods, first, follow):
    T = {}
    for A, alts in prods.items():
        for prod in alts:
            fp=set(); ae=True
            for s in prod:
                fs=first[s] if s in first else {s}
                fp|=fs-{EPSILON}
                if EPSILON not in fs: ae=False; break
            if ae or prod==[EPSILON]: fp.add(EPSILON)
            for a in fp:
                if a!=EPSILON and (A,a) not in T: T[(A,a)]=prod
            if EPSILON in fp:
                for b in follow[A]:
                    if (A,b) not in T: T[(A,b)]=prod
    return T


class Parser:
    def __init__(self, tokens):
        self.tokens=tokens; self.idx=0
        self.log=[]; self.success=False; self.error=""
        self.first  = compute_first(PRODUCTIONS)
        self.follow = compute_follow(PRODUCTIONS, self.first)
        self.table  = build_table(PRODUCTIONS, self.first, self.follow)

    def _la(self): return self.tokens[self.idx] if self.idx<len(self.tokens) else self.tokens[-1]

    def parse(self):
        stack=[END,"program"]; self.log=[]
        while stack:
            top=stack[-1]; tok=self._la(); a=tok.ttype
            entry={"stack":" ".join(list(reversed(stack))[-8:]),"input":tok.value,"token_type":a,"action":""}
            self.log.append(entry)
            if top==END:
                if a==TT_EOF:
                    entry["action"]="⚔️  VICTORY — Quest Complete!"; self.success=True; return True
                else:
                    self.error=f"Unexpected '{tok.value}' at pos {tok.position}"
                    entry["action"]=f"💀 DEFEAT: {self.error}"; return False
            elif top not in PRODUCTIONS:
                if top==a:
                    entry["action"]=f"✅ Match '{tok.value}'"
                    stack.pop(); self.idx+=1
                else:
                    self.error=f"Expected '{top}' but found '{tok.value}' at pos {tok.position}"
                    entry["action"]=f"💀 DEFEAT: {self.error}"; return False
            else:
                key=(top,a)
                if key in self.table:
                    prod=self.table[key]
                    entry["action"]=f"🗡  {top} → {' '.join(prod) if prod!=[EPSILON] else 'ε'}"
                    stack.pop()
                    if prod!=[EPSILON]:
                        for sym in reversed(prod): stack.append(sym)
                else:
                    self.error=f"No rule for ({top}, '{tok.value}') at pos {tok.position}"
                    entry["action"]=f"💀 DEFEAT: {self.error}"; return False
        self.error="Unexpected end"; return False
