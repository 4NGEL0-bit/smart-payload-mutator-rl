"""Reachability check: does the mock WAF actually have bypasses?
Enumerates every action sequence up to length K over the action space, for
each paranoia level, and reports how many bypass + the shortest chain.
This is the proof that the reward signal is not dead. Run from project root:
    python tests/reachability.py
"""
from itertools import product

from apifuzzer.filters.mock import MockFilter
from apifuzzer.mutations.engine import ACTION_SPACE, N_ACTIONS, mutate

BASE = "' OR 1=1 -- "
K = 4


def bypasses(seq, paranoia):
    f = MockFilter(paranoia=paranoia)
    p = BASE
    for a in seq:
        p = mutate(p, a)
    return f.evaluate(p).bypassed, p


for paranoia in (1, 2, 3):
    total = 0
    shortest = None
    example = None
    for length in range(1, K + 1):
        for seq in product(range(N_ACTIONS), repeat=length):
            ok, final = bypasses(seq, paranoia)
            if ok:
                total += 1
                if shortest is None:
                    shortest = length
                    example = (seq, final)
    tried = sum(N_ACTIONS ** L for L in range(1, K + 1))
    print(f"\n=== paranoia {paranoia} ===")
    print(f"bypassing sequences: {total} / {tried} "
          f"({total / tried:.2%})  shortest={shortest}")
    if example:
        seq, final = example
        chain = " -> ".join(ACTION_SPACE[a] for a in seq)
        print(f"  shortest chain: {chain}")
        print(f"  final payload : {final!r}")
    else:
        print("  !! NO BYPASS FOUND — reward is dead at this level")
