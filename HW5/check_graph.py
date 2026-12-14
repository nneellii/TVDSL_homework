"""Independent explicit-state check of the six formulas for this small model.
Reads the transition table from the SMV files (not a general SMV parser).
"""
from collections import deque
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
STATES = {'s0', 's1', 's2', 's3'}


def load_model(path):
    text = path.read_text(encoding='utf-8')
    graph = {}
    for state, targets in re.findall(r'(?:state = (s\d)|TRUE)\s*:\s*([^;]+);', text):
        graph[state or 's3'] = set(re.findall(r's\d', targets))
    assert set(graph) == STATES and all(graph.values())
    return graph


def reachable(graph, start):
    paths = {start: [start]}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        for nxt in sorted(graph[state]):
            if nxt not in paths:
                paths[nxt] = paths[state] + [nxt]
                queue.append(nxt)
    return paths


def eventually(graph, target, universal=False):
    """Least fixed point for EF/AF, including all intermediate sets."""
    current = set(target)
    history = [current]
    while True:
        new = current | {s for s, successors in graph.items()
                         if (successors <= current if universal
                             else bool(successors & current))}
        if new == current:
            return current, history
        current = new
        history.append(current)


def show_set(states):
    return '{' + ', '.join(sorted(states)) + '}'


def check(path):
    graph = load_model(path)
    paths = reachable(graph, 's0')
    reach = set(paths)
    ef_ack, ef_steps = eventually(graph, {'s2'})
    af_ack, af_steps = eventually(graph, {'s2'}, universal=True)
    ef_error, err_steps = eventually(graph, {'s3'})
    results = {
        'S1': 's3' not in reach,
        'S2': 's1' not in reach or graph['s1'] <= {'s1', 's2'},
        'S3': 's2' not in reach or graph['s2'] <= {'s0'},
        'L1': (reach & {'s1'}) <= af_ack,
        'C1': 's0' in ef_ack,
        'C2': 's0' in ef_error,
    }
    print(path.name)
    print('Reachable:', show_set(reach))
    for name, steps in [('EF ack', ef_steps), ('AF ack', af_steps), ('EF error', err_steps)]:
        print(name + ':', ' -> '.join(map(show_set, steps)), '(fixed point)')
    for name, value in results.items():
        print(name, str(value).upper())
    if not results['L1']:
        # For this particular graph the bad cycle is the waiting self-loop.
        assert 's1' in graph['s1']
        print('L1 counterexample:', ' -> '.join(paths['s1']), '-> (s1)^omega')
    if results['C1']:
        print('C1 witness:', ' -> '.join(paths['s2']))
    if not results['C2']:
        print('C2: initial state is outside EF error =', show_set(ef_error))
    print()
    return results


if __name__ == '__main__':
    buggy = check(ROOT / 'model_buggy.smv')
    fixed = check(ROOT / 'model_fixed.smv')
    assert buggy == dict(S1=True, S2=True, S3=True, L1=False, C1=True, C2=False)
    assert fixed == dict(buggy, L1=True)
    print('Regression checks passed.')
