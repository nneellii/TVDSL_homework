

from tokens import ASCII
from nfa import eps_closure


def subset_construction(nfa, nfa_start):
    start = eps_closure(nfa, {nfa_start})
    ids = {start: 0}
    sets = [start]
    table = []

    i = 0
    while i < len(sets):
        cur = sets[i]

        # собираем по каждому символу, куда можно уйти из состояний cur
        moves = {}
        for s in cur:
            for sym, t in nfa.edges[s]:
                if sym is not None:
                    moves.setdefault(sym, set()).add(t)

        row = []
        for code in range(ASCII):
            nxt = eps_closure(nfa, moves.get(code, set()))
            if nxt not in ids:                 # новое множество состояний
                ids[nxt] = len(sets)
                sets.append(nxt)
            row.append(ids[nxt])
        table.append(row)
        i += 1

    # какой токен принимает состояние: если их несколько, выигрывает
    # тот, что имеет меньший приоритет (стоит выше в списке токенов)
    accept = {}
    for idx, st in enumerate(sets):
        found = [nfa.accept[s] for s in st if s in nfa.accept]
        if found:
            accept[idx] = min(found)[1]

    trap = ids[frozenset()]      # пустое множество НКА-состояний = ловушка
    return table, 0, accept, trap


def hopcroft(table, accept):
    """Возвращает разбиение состояний на классы эквивалентности."""
    n = len(table)

    # начальное разбиение - по ИМЕНИ токена, а не просто принимающее/нет,
    # иначе состояния разных токенов могут слипнуться в одно
    groups = {}
    for s in range(n):
        groups.setdefault(accept.get(s), set()).add(s)
    P = [frozenset(g) for g in groups.values()]
    W = list(P)

    while W:
        A = W.pop()
        for c in range(ASCII):
            X = {s for s in range(n) if table[s][c] in A}
            newP = []
            for Y in P:
                inter, diff = Y & X, Y - X
                if inter and diff:            # Y делится на две части
                    newP += [inter, diff]
                    if Y in W:
                        W.remove(Y)
                        W += [inter, diff]
                    else:
                        W.append(inter if len(inter) <= len(diff) else diff)
                else:
                    newP.append(Y)
            P = newP
    return P


def minimize(table, start, accept, trap):
    blocks = hopcroft(table, accept)
    block_of = {s: i for i, b in enumerate(blocks) for s in b}
    rep = [next(iter(b)) for b in blocks]     # представитель каждого блока
    trap_block = block_of[trap]

    # нумеруем новые состояния обходом в ширину от старта,
    # ловушку кладём последней для стабильности номеров
    new_id = {block_of[start]: 0}
    queue = [block_of[start]]
    qi = 0
    while qi < len(queue):
        b = queue[qi]; qi += 1
        for c in range(ASCII):
            nb = block_of[table[rep[b]][c]]
            if nb != trap_block and nb not in new_id:
                new_id[nb] = len(new_id)
                queue.append(nb)
    new_id[trap_block] = len(new_id)

    new_table = [None] * len(new_id)
    new_accept = {}
    for b, nid in new_id.items():
        r = rep[b]
        new_table[nid] = [new_id[block_of[table[r][c]]] for c in range(ASCII)]
        if r in accept:
            new_accept[nid] = accept[r]

    return new_table, new_id[block_of[start]], new_accept, new_id[trap_block]
