# Smart API Payload Mutator — RL WAF-Bypass Fuzzer (V1 / optimized)

RL agent that learns **ordered mutation chains** to bypass a WAF/regex filter on
an API endpoint. Gymnasium + Stable-Baselines3. Standalone project — **not**
part of CyberAgent.

> **Thesis.** WAF bypass is short-horizon and low-dimensional; a single-shot
> fuzzer explores it fine. RL only earns its place if the episode is multi-step
> and the agent learns *which mutations to chain and in what order*. This repo
> is built to make that claim measurable — and it holds (see Results).

## Result (headline)

Paranoia-2 mock WAF, 500 eval episodes, PPO, 80k training steps:

| Metric | Random fuzzer | RL (shaped) | RL (cahier 3-tier) |
|---|---|---|---|
| Bypass rate | 21.4% | **100%** | 0.0% |
| Mean steps to bypass | 5.03 | **2.0** | — |
| Sample efficiency (bypass/step) | 0.029 | **0.50 (~17×)** | 0.0 |
| Unique bypasses | 65 | 1 | 0 |

Two findings:
1. **Shaped RL crushes random** — 100% vs 21%, in 2 steps vs 5, ~17× sample
   efficiency. It converges to the optimal minimal chain.
2. **The cahier's 3-tier reward fails** — it rewards HTTP 400/500 ("structure
   passed"), which the agent farms by *destroying* the payload into a harmless
   500. It never learns to bypass (0%, worse than random). This is why reward
   **shaping** is not optional. Same target, same budget — only the reward
   differs. That comparison is the research contribution.

## Architecture

```
mutations/engine.py   atomic SQLi transforms + ACTION_SPACE   (framework-free)
filters/mock.py       in-process WAF — FAST training target (no network)
filters/live.py       HTTP adapter — live ModSec/DVWA validation (same interface)
env/apifuzzer_env.py  APIFuzzerEnv-v0: feature-vector obs + shaped/3-tier reward
train/run.py          SB3 PPO/DQN training (CPU)
eval/evaluate.py      RL vs random baseline -> JSON + plot
eval/validate.py      learned policy vs live target behind ModSecurity
interfaces.py         FilterResult contract — everything reads only this
```

Two run modes, one `FilterResult` contract so they swap in one line:
- **FAST** — RL ↔ in-process mock filter (thousands of eps/sec) → **training**
- **REAL** — RL ↔ Docker targets (DVWA / Juice+ModSec) → **validation**

### Two experiment arms, one codebase
`config/optimized.yaml` (shaped reward) vs `config/cahier.yaml` (spec's 3-tier),
identical target/paranoia. The Phase-5 comparison **is** the thesis evidence.

## Observation & reward (the parts the cahier left blank)

- **Observation** = 18-d vector: payload features (length, encoding/comment/quote
  density, null-byte flag, digit/alpha ratio, step depth, last action) + response
  features (status, blocked, reflected, bypassed, body-len, waf-rule). A bare
  status code makes the agent blind.
- **Shaped reward ladder**: −1 blocked · −0.3 payload destroyed (500) · +0.3
  reflected · +10 bypass (+2 if ≤3 steps, +0.5 novelty) · −0.05/step.

## Quickstart

```powershell
# Python 3.12 venv (SB3/torch do NOT support 3.14)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .

python tests\smoke.py                                   # sanity
python tests\reachability.py                            # prove bypasses exist
python train\run.py  --config config\optimized.yaml --n-envs 8
python -m eval.evaluate --config config\optimized.yaml --model models\optimized_PPO.zip

# live validation (optional — needs Docker)
docker compose -f targets\docker-compose.yml up -d
python -m eval.validate --config config\optimized.yaml --model models\optimized_PPO.zip ^
    --target http://localhost:8080 --endpoint /rest/products/search --param q
```

## Scope & honesty

- SQLi first (clean reward signal). XSS is a straightforward action-space
  extension.
- Results above are an **80k-step, equal-budget** comparison on the mock WAF.
  The sparse arm might improve with far more training, but the local-optimum
  trap is real; report it as "under equal budget."
- `paranoia` (1–3) is a difficulty dial: bypassable-chain density 23% → 6.5%.
  Train on one level, test transfer to another for a generalization experiment.

## Stack

Python 3.12 · gymnasium 0.29.1 · stable-baselines3 2.3.2 · torch 2.3.1 (CPU).
Pinned in `requirements.txt`. CPU-only by design — discrete actions + tiny MLP,
bottleneck is env throughput not compute.
