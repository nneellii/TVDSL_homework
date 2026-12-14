

import json
import os

from tokens import TOKENS, SKIP
from nfa import build_nfa
from dfa import subset_construction, minimize


def build_dfa(tokens=TOKENS):
    nfa, nfa_start = build_nfa(tokens)
    table, start, accept, trap = subset_construction(nfa, nfa_start)
    sizes = {"nfa": len(nfa.edges), "dfa": len(table)}

    table, start, accept, trap = minimize(table, start, accept, trap)
    sizes["min_dfa"] = len(table)

    return table, start, accept, trap, sizes


def save(path, table, start, accept, trap):
    data = {
        "start": start,
        "trap": trap,
        "num_states": len(table),
        "table": table,                               # table[state][ascii code] -> state
        "accepting": {str(s): name for s, name in sorted(accept.items())},
        "skip": sorted(SKIP),
    }
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return data


if __name__ == "__main__":
    table, start, accept, trap, sizes = build_dfa()
    save("out/dfa.json", table, start, accept, trap)

    print(f"токенов:                {len(TOKENS)}")
    print(f"НКА, состояний:         {sizes['nfa']}")
    print(f"ДКА до минимизации:     {sizes['dfa']}")
    print(f"ДКА после минимизации:  {sizes['min_dfa']}")
    print(f"ловушка:                состояние {trap}")
    print("записано в out/dfa.json")
