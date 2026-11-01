# Smart Payload Mutator v2 — WAF-Evasion Methods Study

Research-grade follow-up to the v1 RL fuzzer. Instead of "build one RL agent,"
this asks the real question: **what is the best *way* to search for WAF
bypasses, and does learning actually help — especially when the WAF fights
back?** Four methods compete on an equal query budget, against a static filter
and an adaptive one.

Standalone project. **Not** CyberAgent. Reuses v1's mutation engine, Gymnasium
env, and mock filter; adds an adaptive filter and three non-RL methods.

## The four methods (equal budget: 60 filter queries/trial, 300 trials)

| Method | Idea | Training |
|---|---|---|
| **Random** | blind random mutation chains (control) | none |
| **RL / PPO** | trained Gymnasium policy picks mutations | yes (SB3) |
| **Genetic (GA)** | evolve a population of mutation-chains | none |
| **MCTS** | UCT tree-search over mutation chains | none |

## Two experiments

- **STATIC filter** — "find a bypass, how fast?" Metric: bypass rate +
  queries-to-first-bypass.
- **ADAPTIVE filter** — the WAF learns a signature from every bypass and closes
  that hole, so the attacker must keep finding *new* ones. Metric: distinct
  bypasses sustained per campaign.

## Results (measured)

### Static filter — find a bypass
| Method | Bypass rate | Queries to bypass (lower=better) |
|---|---|---|
| Random | 92% | 17.5 |
| **RL/PPO** | **100%** | **3.0** |
| Genetic | 86% | 10.5 |
| MCTS | 96% | 15.0 |

**On a fixed target, RL wins decisively on efficiency** — 3 queries vs 10–17.
The trained policy drives straight to the known bypass chain.

### Adaptive filter — sustain evasion as holes close
| Method | Bypass rate | Distinct bypasses / campaign (higher=better) |
|---|---|---|
| Random | 92% | 1.24 |
| **RL/PPO** | **33%** | **0.33** |
| Genetic | 86% | 1.31 |
| **MCTS** | 96% | **1.36** |

**On an adaptive target, RL collapses and search wins.** RL's strength —
converging on one optimal chain — becomes its weakness: its payloads are
homogeneous, so one generalized signature blocks them all. GA and MCTS produce
structurally diverse payloads and keep finding new holes.

## The thesis (honest, nuanced — the contribution)

> RL is the *most efficient* method against a fixed WAF, but the *most brittle*
> against an adaptive one. A converged policy exploits a known weakness fast; it
> does not diversify. Search methods (MCTS/GA) are slower on a fixed target but
> far more robust when the defender adapts.

This is the opposite of the naive "RL beats everything" claim — and that's what
makes it a real finding.

## Quickstart

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .

python train\run.py --filter static
python train\run.py --filter adaptive
python -m eval.benchmark      # runs all 4 methods on both filters
python -m eval.compare        # writes comparison.csv + comparison.png
```

## Caveats (state these at defense)

- Adaptive "distinct bypasses" are low in absolute terms (~1.3) because the
  learned signature generalizes (collapses digits/whitespace), closing many
  holes at once. The *ranking* is the finding; the magnitudes depend on that
  generalization setting.
- All results are on the in-process mock WAF. `apifuzzer/filters/live.py` +
  `targets/docker-compose.yml` enable a transfer test against real ModSecurity
  — built, not yet run.
- Equal-budget (60 queries, 300 trials, paranoia 2). Larger budgets would narrow
  gaps on the static filter.

## Layout

```
apifuzzer/        reused from v1 (engine, env, mock + live filters) + adaptive.py (NEW)
methods/          harness.py + random/genetic/mcts/rl_method + _fitness
config/study.yaml single config
train/run.py      PPO on static or adaptive
eval/benchmark.py all 4 methods, both filters   -> results/benchmark.json
eval/compare.py   table + charts                -> results/comparison.{csv,png}
```
