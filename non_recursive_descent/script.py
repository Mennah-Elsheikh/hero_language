"""
HeroScript 2.0 — Full RPG Programming Language
Fully LL(1) compliant grammar
"""
from collections import defaultdict

# ─────────────────────────────────────────────────────────────
#  TOKEN TYPES
# ─────────────────────────────────────────────────────────────
TT_NUMBER       = "NUMBER"
TT_STRING       = "STRING"
TT_TRUE         = "TRUE"
TT_FALSE        = "FALSE"
TT_ID           = "IDENTIFIER"
TT_ASSIGN       = "ASSIGN"
TT_SEMI         = "SEMI"
TT_COMMA        = "COMMA"
TT_DOT          = "DOT"
TT_LPAREN       = "LPAREN"
TT_RPAREN       = "RPAREN"
TT_LBRACE       = "LBRACE"
TT_RBRACE       = "RBRACE"
TT_LBRACKET     = "LBRACKET"
TT_RBRACKET     = "RBRACKET"
TT_PLUS         = "PLUS"
TT_MINUS        = "MINUS"
TT_STAR         = "STAR"
TT_SLASH        = "SLASH"
TT_GT           = "GT"
TT_GTE          = "GTE"
TT_LT           = "LT"
TT_LTE          = "LTE"
TT_EQ           = "EQ"
TT_NEQ          = "NEQ"
TT_SUMMON       = "SUMMON"
TT_CAST         = "CAST"
TT_BATTLE       = "BATTLE"
TT_QUEST        = "QUEST"
TT_OTHERWISE    = "OTHERWISE"
TT_LOOT         = "LOOT"
TT_SLAY         = "SLAY"
TT_BESTOW       = "BESTOW"
TT_FORGE_SPELL  = "FORGE_SPELL"
TT_GUILD        = "GUILD"
TT_RECRUIT      = "RECRUIT"
TT_INVENTORY    = "INVENTORY"
TT_EOF          = "EOF"

KEYWORDS = {}
for word, tt in [
    ("SUMMON",TT_SUMMON),("CAST",TT_CAST),("BATTLE",TT_BATTLE),
    ("QUEST",TT_QUEST),("OTHERWISE",TT_OTHERWISE),("LOOT",TT_LOOT),
    ("SLAY",TT_SLAY),("BESTOW",TT_BESTOW),("FORGE_SPELL",TT_FORGE_SPELL),
    ("GUILD",TT_GUILD),("RECRUIT",TT_RECRUIT),("INVENTORY",TT_INVENTORY),
    ("TRUE",TT_TRUE),("FALSE",TT_FALSE),
]:
    KEYWORDS[word] = tt
    KEYWORDS[word.lower()] = tt

EPSILON = "ε"
END     = "$"


class Token:
    def __init__(self, ttype, value, position):
        self.ttype = ttype; self.value = value; self.position = position
    def __repr__(self): return f"Token({self.ttype},{self.value!r},pos={self.position})"


class Scanner:
    def __init__(self, source):
        self.source = source + "\0"; self.pos = 0
        self.tokens = []; self.errors = []

    def _peek(self, o=0): return self.source[self.pos+o]
    def _adv(self):
        c = self.source[self.pos]; self.pos += 1; return c

    def _skip(self):
        while True:
            c = self._peek()
            if c in ' \t\r\n': self._adv()
            elif c == '#':
                while self._peek() not in '\n\0': self._adv()
            else: break

    def tokenize(self):
        while True:
            t = self._next(); self.tokens.append(t)
            if t.ttype == TT_EOF: break
        return self.tokens

    def _next(self):
        self._skip(); s = self.pos; c = self._adv()
        if c == '\0': return Token(TT_EOF,"EOF",s)
        if c in '"\'':
            q=c; v=""
            while self._peek()!=q and self._peek()!='\0':
                if self._peek()=='\\':
                    self._adv()
                    v += {'n':'\n','t':'\t','\\':'\\','"':'"',"'":"'"}.get(self._adv(),'')
                else: v+=self._adv()
            if self._peek()=='\0': self.errors.append(f"Unterminated string at {s}")
            else: self._adv()
            return Token(TT_STRING,v,s)
        if c==':':
            if self._peek()=='=': self._adv(); return Token(TT_ASSIGN,":=",s)
            self.errors.append(f"Lone ':' at {s}"); return self._next()
        if c=='<':
            if self._peek()=='=': self._adv(); return Token(TT_LTE,"<=",s)
            return Token(TT_LT,"<",s)
        if c=='>':
            if self._peek()=='=': self._adv(); return Token(TT_GTE,">=",s)
            return Token(TT_GT,">",s)
        if c=='=':
            if self._peek()=='=': self._adv(); return Token(TT_EQ,"==",s)
            self.errors.append(f"Lone '=' at {s}"); return self._next()
        if c=='!':
            if self._peek()=='=': self._adv(); return Token(TT_NEQ,"!=",s)
            self.errors.append(f"Unexpected '!' at {s}"); return self._next()
        MAP = {'+':TT_PLUS,'-':TT_MINUS,'*':TT_STAR,'/':TT_SLASH,
               '(':TT_LPAREN,')':TT_RPAREN,'{':TT_LBRACE,'}':TT_RBRACE,
               '[':TT_LBRACKET,']':TT_RBRACKET,';':TT_SEMI,',':TT_COMMA,'.':TT_DOT}
        if c in MAP: return Token(MAP[c],c,s)
        if c.isdigit():
            n=c
            while self._peek().isdigit(): n+=self._adv()
            if self._peek()=='.': n+=self._adv()
            while self._peek().isdigit(): n+=self._adv()
            return Token(TT_NUMBER,n,s)
        if c.isalpha() or c=='_':
            w=c
            while self._peek().isalnum() or self._peek()=='_': w+=self._adv()
            tt = KEYWORDS.get(w, KEYWORDS.get(w.upper(), TT_ID))
            return Token(tt,w,s)
        self.errors.append(f"Unknown char '{c}' at {s}"); return self._next()


# ─────────────────────────────────────────────────────────────
#  LL(1) GRAMMAR — fully disambiguated
#
#  Key design choices:
#   • decl uses keyword first-sets (GUILD, FORGE_SPELL, or statement keywords)
#   • summon_tail distinguishes  ID := expr  vs  ID[] := INVENTORY[...]
#     by peeking: ASSIGN → simple, LBRACKET → array
#     We encode this as summon_tail → ASSIGN expr SEMI | LBRACKET RBRACKET ASSIGN INVENTORY LBRACKET arg_list RBRACKET SEMI
#   • spell_decl: FORGE_SPELL ID ( params ) { stmts }  — keyword consumed here
#   • guild_decl: GUILD ID { members }
#   • cast_rhs handles  ID := expr  (plain) and  ID[expr] := expr  and  ID.field := expr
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