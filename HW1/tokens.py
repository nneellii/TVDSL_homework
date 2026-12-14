

ASCII = 128     # алфавит - ASCII, коды 0..127

TOKENS = [
    ("FUNCTION", "function"), ("RETURNS", "returns"), ("WHILE", "while"),
    ("IF", "if"), ("ELSE", "else"), ("ASSERT", "assert"), ("ASSUME", "assume"),
    ("INVARIANT", "invariant"), ("LENGTH", "length"),

    ("IDENT", "[A-Za-z_][A-Za-z0-9_]*"),
    ("INT", "0|[1-9][0-9]*"),

    ("EQ", "=="), ("NEQ", "!="), ("LE", "<="), ("GE", ">="),
    ("LT", "<"), ("GT", ">"), ("ASSIGN", "="),
    ("PLUS", "\\+"), ("MINUS", "-"), ("STAR", "\\*"), ("SLASH", "/"),

    ("LPAREN", "\\("), ("RPAREN", "\\)"),
    ("LBRACKET", "\\["), ("RBRACKET", "\\]"),
    ("LBRACE", "\\{"), ("RBRACE", "\\}"),
    ("COMMA", ","), ("SEMI", ";"),

    ("WS", "[ \\t\\r\\n]+"),
    ("COMMENT", "//[^\\r\\n]*"),
]

SKIP = {"WS", "COMMENT"}
