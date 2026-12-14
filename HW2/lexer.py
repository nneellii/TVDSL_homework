"""Лексер HW2: тот же НКА -> ДКА -> минимизация, что и в HW1."""
from collections import namedtuple
from hw1.build import build_dfa
from hw1.tokens import TOKENS, ASCII

Token = namedtuple('Token', 'kind text line col')
KEYWORDS = set('function returns requires ensures uses invariant length if else while assert assume var int bool true false and or not forall exists'.split())
ALIAS = {'&&': 'and', '||': 'or', '!': 'not', '→': '->'}
EXTRA = [('COLON', ':'), ('MOD', '%'), ('AND', '&&'), ('OR', r'\|\|'),
         ('NOT', '!'), ('IMPLIES', '->'), ('FORMULA', '=>'), ('PIPE', r'\|')]


def make_dfa(legacy):
    rules = [(name, '[A-Za-z][A-Za-z0-9]*' if name == 'IDENT' and not legacy else
              '[0-9]+' if name == 'INT' and not legacy else regex)
             for name, regex in TOKENS]
    return build_dfa(rules + EXTRA)[:4]


DFAS = {False: make_dfa(False), True: make_dfa(True)}


def tokenize(src, legacy=False):
    table, start, accept, trap = DFAS[legacy]
    out, errors = [], []
    i, line, col = 0, 1, 1
    while i < len(src):
        s, j, last = start, i, None
        while j < len(src):
            c = ord(src[j])
            # Unicode допустим в комментариях, но не в идентификаторах.
            if c >= ASCII and accept.get(s) == 'COMMENT': c = ord('a')
            s = table[s][c] if c < ASCII else trap
            if s == trap: break
            j += 1
            if s in accept: last = (j, accept[s])
        if last is None:
            end = i + 1
            if src[i] == '→':
                out.append(Token('->', src[i], line, col))
            else:
                errors.append((line, col, f'лексическая ошибка: недопустимый символ {src[i]!r}'))
        else:
            end, name = last
            text = src[i:end]
            if name not in ('WS', 'COMMENT'):
                kind = 'NUM' if name == 'INT' else text if text in KEYWORDS else 'ID' if name == 'IDENT' else ALIAS.get(text, text)
                if not legacy and text in ('&&', '||', '!', '%'):
                    errors.append((line, col, f'недопустимый оператор Funny: {text}'))
                out.append(Token(kind, text, line, col))
        for k in range(i, end):
            c = src[k]
            if c == '\r': line, col = line + 1, 1
            elif c == '\n':
                if k == 0 or src[k-1] != '\r': line += 1
                col = 1
            else: col += 1
        i = end
    out.append(Token('EOF', '', line, col))
    return out, errors
