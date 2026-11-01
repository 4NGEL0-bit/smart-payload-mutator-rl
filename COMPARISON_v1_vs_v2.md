# A-to-Z Comparison — v1 vs v2

Two projects, same roots, different ambition.
- **v1** = `smart-api-payload-mutator` — the cahier-faithful RL fuzzer (+ the
  shaped-reward fix). Your safe, subject-compliant backup.
- **v2** = `smart-payload-mutator-v2` — the research-grade methods study.

---

## A. What each project IS

| | v1 | v2 |
|---|---|---|
| Question | "Can RL bypass a WAF?" | "Which *method* is best, and does learning help?" |
| Methods | Random + RL (2 reward designs) | Random + RL + Genetic + MCTS |
| Target | Static mock WAF | Static **and adaptive** WAF |
| Core finding | shaped reward works, cahier reward fails (0%) | RL best on static, **brittle on adaptive**; search wins there |
| Role | subject-compliant backup | the standout / differentiator |

## B. What was REUSED (v2 built on v1, not from zero)

- `apifuzzer/mutations/engine.py` — 10 SQLi mutations — **unchanged**
- `apifuzzer/env/apifuzzer_env.py` — Gymnasium env — **unchanged** (shaped reward)
- `apifuzzer/filters/mock.py`, `live.py`, `interfaces.py` — **unchanged**
- `eval/common.py`, pinned `requirements.txt`, `targets/docker-compose.yml`

Reuse was deliberate: the Gymnasium env and mutation engine were already correct
and validated (`check_env` passed), so v2 inherits them verbatim.

## C. What CHANGED / was ADDED in v2

| Added | Why |
|---|---|
| `apifuzzer/filters/adaptive.py` | WAF that learns a signature per bypass — a moving target |
| `methods/genetic.py` | evolutionary search arm |
| `methods/mcts.py` | tree-search arm (no training) |
| `methods/random_method.py`, `rl_method.py` | wrapped as uniform arms |
| `methods/harness.py` | **fair-comparison core**: equal query budget, two modes (first / campaign) |
| `eval/benchmark.py`, `eval/compare.py` | run all arms, generate table + charts |

Dropped from the v1 framing: the explicit `cahier.yaml` 3-tier arm (its lesson —
shaping matters — is already banked in v1; v2 uses only the reward that works).

## D. The results side by side

**v1:** shaped RL 100% vs random 21% vs cahier-reward 0% (static only).
**v2 static:** RL 100% @ 3 queries, MCTS 96%, random 92%, GA 86%.
**v2 adaptive:** MCTS 1.36 > GA 1.31 > random 1.24 > **RL 0.33** distinct bypasses.

v1 proves RL *can* learn. v2 proves *when* it's the right tool — and when it isn't.

## E. What's GOOD about v2

- **Falsifiable, surprising finding.** "RL is efficient but brittle" is a real
  thesis, not a demo. Juries reward nuance over "my agent works."
- **Fair methodology.** Equal query budget across methods is the correct way to
  compare — defensible under questioning.
- **The adaptive filter** is a genuine novelty few student projects attempt.
- **Four methods** = a comparison table, the backbone of a research report.

## F. What's NOT good yet / weaknesses (be honest at defense)

1. **Low absolute distinct-bypass counts (~1.3).** The adaptive signature
   generalizes hard (digits/whitespace), closing many holes per bypass. The
   *ranking* is sound; the magnitudes are sensitive to that setting. → Fix: a
   sweep over signature-generalization strength.
2. **Mock WAF only.** No real ModSecurity numbers yet. `live.py` + the Docker
   stack are built but unrun (needs RAM; kept off while CyberAgent's kali runs).
3. **Single paranoia level (2) and one base payload.** Should sweep both to show
   the finding holds beyond one setting.
4. **RL not tuned for diversity.** The brittleness is partly expected from a
   low-entropy PPO policy. An entropy-bonus / curiosity variant might rescue RL
   on the adaptive target — itself a follow-up experiment.
5. **Both still SQLi-only.** XSS extension is wiring, not research.

## G. Which to submit where

- **Official / team deliverable → v1.** The subject says "via Reinforcement
  Learning"; v1 is RL + Gymnasium, compliant, and done.
- **Your personal standout / PFE talking point → v2.** The methods study is the
  one that makes examiners lean in. Present it as "I went beyond the brief."
- **If they only want one and it must be RL:** lead with v1, show v2's adaptive
  result as the "limits of RL" section. That single slide is the most
  sophisticated thing in the room.

## Bottom line

v1 answers the assignment. v2 answers the *interesting* question and admits its
own limits — which is what separates a project from research. Keep both; they
reinforce each other.
