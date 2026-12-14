
from regex_parser import parse_regex


class NFA:
    def __init__(self):
        self.edges = []
        self.accept = {}     # состояние -> (приоритет, имя токена)

    def new(self):
        self.edges.append([])
        return len(self.edges) - 1

    def add(self, a, sym, b):
        self.edges[a].append((sym, b))


def thompson(nfa, tree):
    """Строит кусок НКА для дерева, возвращает (вход, выход)."""
    kind = tree[0]

    if kind == "eps":
        s, e = nfa.new(), nfa.new()
        nfa.add(s, None, e)
        return s, e

    if kind == "chars":
        s, e = nfa.new(), nfa.new()
        for code in tree[1]:
            nfa.add(s, code, e)
        return s, e

    if kind == "cat":
        s1, e1 = thompson(nfa, tree[1])
        s2, e2 = thompson(nfa, tree[2])
        nfa.add(e1, None, s2)
        return s1, e2

    if kind == "alt":
        s1, e1 = thompson(nfa, tree[1])
        s2, e2 = thompson(nfa, tree[2])
        s, e = nfa.new(), nfa.new()
        nfa.add(s, None, s1); nfa.add(s, None, s2)
        nfa.add(e1, None, e); nfa.add(e2, None, e)
        return s, e

    if kind in ("star", "plus", "opt"):
        s1, e1 = thompson(nfa, tree[1])
        s, e = nfa.new(), nfa.new()
        nfa.add(s, None, s1)
        nfa.add(e1, None, e)
        if kind != "plus":
            nfa.add(s, None, e)        # * и ? можно пропустить совсем
        if kind != "opt":
            nfa.add(e1, None, s1)      # * и + можно повторять
        return s, e

    raise ValueError(f"неизвестный узел дерева: {kind}")


def build_nfa(tokens):
    """tokens = [(имя, регулярка), ...] -> (nfa, стартовое_состояние)."""
    nfa = NFA()
    start = nfa.new()
    for priority, (name, regex) in enumerate(tokens):
        s, e = thompson(nfa, parse_regex(regex))
        nfa.add(start, None, s)
        nfa.accept[e] = (priority, name)
    return nfa, start


def eps_closure(nfa, states):
    """Все состояния, достижимые по эпсилон-переходам (включая сами states)."""
    out = set(states)
    stack = list(states)
    while stack:
        s = stack.pop()
        for sym, t in nfa.edges[s]:
            if sym is None and t not in out:
                out.add(t)
                stack.append(t)
    return frozenset(out)
