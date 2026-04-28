# ⚔️ HeroScript 2.0 — RPG Compiler Project 2026
**Mansoura University · Custom Language · Dual Parser Engine (LL(1) & Recursive Descent) + Interpreter**

## ▶ How to Run

To run the latest version with the improved Recursive Descent Parser and advanced IDE:
```bash
python recursive_descent/gui2.py
```

To run the legacy LL(1) Table-Driven IDE:
```bash
python non_recursive_descent/gui.py
```

Python 3.8+ only. No third-party libraries needed. (Note: `winsound` used in `gui2.py` requires Windows).

---

## 🗡 The Language: HeroScript 2.0

### Keywords

| Keyword | Meaning | Example |
|---------|---------|---------|
| `SUMMON` | Declare a variable | `SUMMON hp := 100;` |
| `SUMMON x[] := INVENTORY[…]` | Declare an array | `SUMMON items[] := INVENTORY[10, 20, 30];` |
| `CAST` | Re-assign a variable | `CAST hp := hp - 10;` |
| `CAST x[i] := v` | Assign array element | `CAST items[0] := 99;` |
| `CAST obj.field := v` | Assign member field | `CAST dragon.health := 500;` |
| `BATTLE` | While loop | `BATTLE (hp > 0) { ... }` |
| `QUEST` | If statement | `QUEST (gold >= 50) { ... }` |
| `OTHERWISE` | Else clause | `QUEST (x > 0) { ... } OTHERWISE { ... }` |
| `LOOT` | Print a value | `LOOT(gold);` |
| `SLAY` | Dramatic print | `SLAY(bossHp);` |
| `BESTOW` | Return a value from a spell | `BESTOW result;` |
| `FORGE_SPELL` | Define a function/spell | `FORGE_SPELL heal(target, amount) { ... }` |
| `GUILD` | Define a class/guild | `GUILD Dragon { ... }` |
| `RECRUIT` | Instantiate a guild | `RECRUIT d := Dragon();` |
| `TRUE` / `FALSE` | Boolean literals | `SUMMON alive := TRUE;` |
| `#` | Comment | `# this is a comment` |

> **⚠ Reserved words are case-insensitive.** You cannot use `loot`, `cast`, `quest` etc. as variable names.

### Operators
- **Math:** `+` `-` `*` `/`
- **Relational:** `>` `>=` `<` `<=` `==` `!=`
- **Assignment:** `:=`

---

### Sample Program
```
SUMMON hp     := 100;
SUMMON attack := 25;
SUMMON bossHp := 300;
SUMMON items[] := INVENTORY[10, 20, 30];

BATTLE (hp > 0) {
    CAST bossHp := bossHp - attack;
    QUEST (bossHp <= 0) {
        SLAY(bossHp);
    } OTHERWISE {
        LOOT(hp);
    }
    CAST hp := hp - 15;
}

QUEST (hp > 0) {
    BESTOW hp;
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
```

---

## 🏗 Architecture

The project has recently been refactored and now supports two different parser implementations alongside an active interpreter.

### 1. `recursive_descent/` — Modern Engine
- **`scanner.py`**: The Lexer for the recursive descent engine.
- **`parser.py`**: A fully functional Recursive Descent Parser. Provides context-aware, actionable error messages and precise syntax validation.
- **`gui2.py`**: The modernized IDE. Features a more spacious output viewing experience, enhanced syntax highlighting, and an **8-bit auditory feedback system** (`winsound`) that provides clear success/failure cues during the compilation process.

### 2. `non_recursive_descent/` — Legacy Engine
- **`scanner.py`**: Contains the Lexer (Scanner) and keyword definitions.
- **`parser.py`**: Contains the LL(1) Non-Recursive Table-Driven Parser. Computes FIRST and FOLLOW sets automatically and builds the Parse Table dynamically.
- **`gui.py`**: The legacy IDE showing the LL(1) stack, Parse Log, Parse Table, and Grammar details.

### 3. Core Execution (`/`)
- **`interpreter.py`**: A tree-walking interpreter that executes HeroScript source code after a successful lex/parse phase, capturing runtime output from `LOOT` and `SLAY` statements.
- **`test_runner.py`**: A diagnostic CLI tool that runs the lexer and parser on a sample code snippet without invoking the GUI. Prints the exact lex/parse trace.

---

## 📁 Project Structure

| File / Directory | Purpose |
|------------------|---------|
| `recursive_descent/` | Directory for the modern parser engine |
| ├── `scanner.py` | Lexer for the recursive descent engine |
| ├── `parser.py`  | Context-aware recursive descent parser |
| └── `gui2.py`    | Enhanced IDE with auditory feedback |
| `non_recursive_descent/` | Directory for the legacy LL(1) engine |
| ├── `scanner.py` | Lexer for the LL(1) engine |
| ├── `parser.py`  | LL(1) table-driven parser |
| └── `gui.py`     | Legacy Tkinter IDE showing parse tables |
| `interpreter.py` | Tree-walking interpreter |
| `test_runner.py` | CLI diagnostic / test runner |
| `readme.md` | This documentation file |

---

## 🎨 IDE Features

**Common GUI Features:**
- Animated particle header (floating glowing orbs)
- Full syntax highlighting — all 14 keywords, strings, numbers, comments, operators, brackets
- Line numbers with live character/line count stats bar
- Animated result screen (rings + slide-in text on Victory/Defeat)
- Pulsing header status label
- RPG-themed dark fantasy colour palette with glow hover effects
- Four action buttons: Compile, Clear, Sample Quest, Full Demo
- Built-in cheat sheet panel

**New in `gui2.py` (Recursive Descent):**
- **Auditory Cues**: 8-bit sound effects for compile success and failure.
- **Spacious Layout**: Optimized layout for a better output viewing experience.
- **Actionable Diagnostics**: Improved context-aware error highlighting.