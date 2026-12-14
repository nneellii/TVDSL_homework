

from tokens import ASCII, SKIP


def step(table, trap, state, ch):
    code = ord(ch)
    if code >= ASCII:
        return trap                 # не ASCII -> сразу в ловушку
    return table[state][code]


def match_full(table, start, accept, trap, text):
    """Проверяет, что ВСЯ строка - один токен. Возвращает имя или None."""
    s = start
    for ch in text:
        s = step(table, trap, s, ch)
        if s == trap:
            return None
    return accept.get(s)


def tokenize(table, start, accept, trap, text, keep_skip=False):
    """
    Режет строку на токены (самое длинное совпадение). WS/COMMENT
    выбрасываются, если keep_skip=False. Непокрытый символ даёт
    ("ERROR", символ), и разбор на этом останавливается.
    """
    tokens = []
    i, n = 0, len(text)
    while i < n:
        s, j = start, i
        last_end, last_name = -1, None

        while j < n:
            s = step(table, trap, s, text[j])
            if s == trap:
                break
            j += 1
            if s in accept:
                last_end, last_name = j, accept[s]

        if last_name is None:
            tokens.append(("ERROR", text[i]))
            break

        if keep_skip or last_name not in SKIP:
            tokens.append((last_name, text[i:last_end]))
        i = last_end

    return tokens
