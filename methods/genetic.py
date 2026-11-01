"""Arm 3 — Genetic Algorithm. Evolve a population of mutation-chains (genomes).

Each genome is a fixed-length list of action ids. Fitness comes from the
filter's response. Each generation: score the population (one query each),
keep the elite, breed children by crossover + mutation. This is the classic
evolutionary-fuzzing approach (AFL-style) and the strongest challenger to RL
on short static chains.
"""
import numpy as np

from ._fitness import fitness

NAME = "genetic"
POP = 12
GENOME_LEN = 5
ELITE = 4
MUT_RATE = 0.3


def factory(ctx):
    rng = np.random.default_rng(ctx.seed)

    def rand_genome():
        return [int(rng.integers(0, ctx.n_actions)) for _ in range(GENOME_LEN)]

    def express(g):
        p = ctx.base_payload
        for a in g:
            p = ctx.mutate(p, a)
        return p

    pop = [rand_genome() for _ in range(POP)]
    while True:
        scored = []
        for g in pop:
            res = yield express(g)
            scored.append((fitness(res), g))
        scored.sort(key=lambda x: x[0], reverse=True)
        elite = [g for _, g in scored[:ELITE]]
        newpop = [list(g) for g in elite]
        while len(newpop) < POP:
            a = elite[int(rng.integers(0, len(elite)))]
            b = elite[int(rng.integers(0, len(elite)))]
            cut = int(rng.integers(1, GENOME_LEN))
            child = a[:cut] + b[cut:]
            if rng.random() < MUT_RATE:
                child[int(rng.integers(0, GENOME_LEN))] = int(
                    rng.integers(0, ctx.n_actions))
            newpop.append(child)
        pop = newpop
