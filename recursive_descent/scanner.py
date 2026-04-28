"""
HeroScript 2.0 — Lexer (Scanner)
"""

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
