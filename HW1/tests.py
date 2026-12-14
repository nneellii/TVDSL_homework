

import sys

from build import build_dfa, save
from runtime import match_full, tokenize

table, start, accept, trap, sizes = build_dfa()
save("out/dfa.json", table, start, accept, trap)   # тесты гоняем на том, что реально экспортировали

passed = failed = 0


def full(text):
    return match_full(table, start, accept, trap, text)


def toks(text):
    return tokenize(table, start, accept, trap, text)


def check(name, got, expected):
    global passed, failed
    if got == expected:
        passed += 1
    else:
        failed += 1
        print(f"[FAIL] {name}: ожидали {expected!r}, получили {got!r}")


# ---------------------------------------------------------------
# 1. Полное совпадение: ДКА должен принять всю строку как один токен
# ---------------------------------------------------------------

FULL_CASES = [
    ("", None),                      # пустая строка
    (" ", "WS"), ("\t", "WS"), ("\r\n", "WS"), ("   \t\r\n", "WS"),
    ("0", "INT"), ("00", None), ("01", None), ("7", "INT"), ("123", "INT"),
    ("x", "IDENT"), ("_", "IDENT"), ("_x1", "IDENT"), ("a_b_c", "IDENT"),
    ("1x", None), ("a-b", None),
    ("function", "FUNCTION"), ("returns", "RETURNS"), ("while", "WHILE"),
    ("if", "IF"), ("else", "ELSE"), ("assert", "ASSERT"), ("assume", "ASSUME"),
    ("invariant", "INVARIANT"), ("length", "LENGTH"),
    ("functions", "IDENT"), ("iff", "IDENT"), ("Function", "IDENT"), ("i", "IDENT"),
    ("(", "LPAREN"), (")", "RPAREN"), ("[", "LBRACKET"), ("]", "RBRACKET"),
    ("{", "LBRACE"), ("}", "RBRACE"), (",", "COMMA"), (";", "SEMI"),
    ("+", "PLUS"), ("-", "MINUS"), ("*", "STAR"), ("/", "SLASH"),
    ("==", "EQ"), ("!=", "NEQ"), ("<=", "LE"), (">=", "GE"),
    ("<", "LT"), (">", "GT"), ("=", "ASSIGN"),
    ("!", None), ("===", None), ("=<", None), ("<<", None),
    ("//", "COMMENT"), ("// hi", "COMMENT"), ("// a b c ; , ( )", "COMMENT"),
    ("// abc\n", None),               # \n уже не в комментарии
    ("/*", None),
    ("é", None), ("я", None), ("\x80", None), ("\x00", None), ("$", None), ("@", None),
]

for text, expected in FULL_CASES:
    check(f"full {text!r}", full(text), expected)


# ---------------------------------------------------------------
# 2. Разбиение на токены (самое длинное совпадение)
# ---------------------------------------------------------------

TOKENIZE_CASES = [
    ("", []),
    ("   \t\r\n", []),
    ("0 1 10", [("INT", "0"), ("INT", "1"), ("INT", "10")]),
    ("00", [("INT", "0"), ("INT", "0")]),          # два токена подряд, не один
    ("01", [("INT", "0"), ("INT", "1")]),
    ("-1", [("MINUS", "-"), ("INT", "1")]),
    ("x_1 _y", [("IDENT", "x_1"), ("IDENT", "_y")]),
    ("if(x)", [("IF", "if"), ("LPAREN", "("), ("IDENT", "x"), ("RPAREN", ")")]),
    ("ifx", [("IDENT", "ifx")]),                   # не разбивается на if+x
    ("while while", [("WHILE", "while"), ("WHILE", "while")]),
    ("a==b", [("IDENT", "a"), ("EQ", "=="), ("IDENT", "b")]),
    ("===", [("EQ", "=="), ("ASSIGN", "=")]),       # максимальное совпадение
    ("!", [("ERROR", "!")]),
    ("a!b", [("IDENT", "a"), ("ERROR", "!")]),
    ("()[]{},;", [("LPAREN", "("), ("RPAREN", ")"), ("LBRACKET", "["), ("RBRACKET", "]"),
                  ("LBRACE", "{"), ("RBRACE", "}"), ("COMMA", ","), ("SEMI", ";")]),
    ("a // comment\nb", [("IDENT", "a"), ("IDENT", "b")]),
    ("a/b", [("IDENT", "a"), ("SLASH", "/"), ("IDENT", "b")]),
    ("$", [("ERROR", "$")]),
    ("x = 5 $", [("IDENT", "x"), ("ASSIGN", "="), ("INT", "5"), ("ERROR", "$")]),
    ("é", [("ERROR", "é")]),
    ("привет", [("ERROR", "п")]),
    ("function f(x) returns y { assert x >= 0; }",
     [("FUNCTION", "function"), ("IDENT", "f"), ("LPAREN", "("), ("IDENT", "x"),
      ("RPAREN", ")"), ("RETURNS", "returns"), ("IDENT", "y"), ("LBRACE", "{"),
      ("ASSERT", "assert"), ("IDENT", "x"), ("GE", ">="), ("INT", "0"), ("SEMI", ";"),
      ("RBRACE", "}")]),
]

for text, expected in TOKENIZE_CASES:
    check(f"tok {text!r}", toks(text), expected)


# ---------------------------------------------------------------
# 3. Все 128 ASCII символов по отдельности + ловушка для non-ASCII
# ---------------------------------------------------------------

SINGLE = {
    "(": "LPAREN", ")": "RPAREN", "[": "LBRACKET", "]": "RBRACKET",
    "{": "LBRACE", "}": "RBRACE", ",": "COMMA", ";": "SEMI",
    "+": "PLUS", "-": "MINUS", "*": "STAR", "/": "SLASH",
    "<": "LT", ">": "GT", "=": "ASSIGN",
    " ": "WS", "\t": "WS", "\r": "WS", "\n": "WS",
}


def expected_single(ch):
    if ch in SINGLE:
        return SINGLE[ch]
    if ch.isalpha() or ch == "_":
        return "IDENT"
    if ch in "0123456789":
        return "INT"
    return None


bad = [c for c in range(128) if full(chr(c)) != expected_single(chr(c))]
check("все 128 ASCII символов", bad, [])

bad = [c for c in [128, 200, 255, 0x4e2d, 0x1f600] if full(chr(c)) is not None]
check("символы с кодом >= 128 (ловушка)", bad, [])

check("из ловушки некуда выйти", all(c == trap for c in table[trap]), True)
check("ловушка не принимающая", trap in accept, False)


# ---------------------------------------------------------------
# итог
# ---------------------------------------------------------------

print(f"\nНКА={sizes['nfa']} ДКА={sizes['dfa']} min_ДКА={sizes['min_dfa']} ловушка={trap}")
print(f"ИТОГО: {passed} из {passed + failed} проверок прошло, упало: {failed}")
sys.exit(1 if failed else 0)
