"""
Diagnostic runner — prints exact lex/parse result for the sample.
"""
import sys, os, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(__file__))
from non_recursive_descent.script import Scanner
from recursive_descent.parser2 import Parser2 as Parser

SAMPLE = """\
# HeroScript 2.0 - The Dragon's Gauntlet
SUMMON hp := 100;
SUMMON attack := 25;
SUMMON gold := 0;
SUMMON bossHp := 300;

SUMMON items[] := INVENTORY[10, 20, 30];

BATTLE (hp > 0) {
    CAST bossHp := bossHp - attack;
    CAST gold := gold + 10;
    LOOT(gold);
    QUEST (bossHp <= 0) {
        SLAY(bossHp);
    } OTHERWISE {
        LOOT(hp);
    }
    CAST hp := hp - 15;
}

QUEST (hp > 0) {
    BESTOW gold;
} OTHERWISE {
    SLAY(hp);
}

FORGE_SPELL fireball(target, power) {
    CAST target := target - power;
    LOOT(target);
    BESTOW target;
}

GUILD Dragon {
    SUMMON health := 500;
    FORGE_SPELL breathFire(damage) {
        CAST health := health - damage;
        LOOT(health);
    }
}
"""

print("=" * 60)
print("PHASE 1: LEXER")
print("=" * 60)
scanner = Scanner(SAMPLE)
tokens  = scanner.tokenize()

if scanner.errors:
    print("LEXICAL ERRORS:")
    for e in scanner.errors:
        print(f"  ⚠  {e}")
    sys.exit(1)
else:
    print(f"OK — {len(tokens)} tokens produced")
    for t in tokens[:20]:
        print(f"  {t}")
    if len(tokens) > 20:
        print(f"  ... ({len(tokens)-20} more)")

print()
print("=" * 60)
print("PHASE 2: PARSER")
print("=" * 60)
parser = Parser(tokens)
ok     = parser.parse()

if ok:
    print(f"SUCCESS ✓  ({len(parser.log)} steps)")
else:
    print(f"PARSE ERROR: {parser.error}")
    print()
    print("Last 10 parse steps leading to failure:")
    print("-" * 60)
    for step in parser.log[-10:]:
        print(f"  Stack : {step['stack']}")
        print(f"  Input : {step['input']}  ({step['token_type']})")
        print(f"  Action: {step['action']}")
        print()
