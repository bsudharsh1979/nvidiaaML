# Digital twins (attack/defense simulators)

One canonical engine, `app/twins/engine.py` (`TwinStateEngine`), computes all twin outputs. It is
pure Python (numpy-light), needs no GPU/torch, and **every output is `SIMULATED_RESULT`** — meant
to teach *direction and trade-offs*, not to predict a specific real model's numbers. All outputs are
clamped so the UI never shows NaN, Infinity, negative values, or impossible (>1) rates (spec §78,
enforced by `tests/test_twin_boundaries.py`).

Twin definitions (controls, metrics, presets, teaching notes) live in `app/seed/twins_data.py` and
drive both the API and the web UI, so there is no duplicated schema.

## The nine twins
1. **Evasion — Open-Box vs Closed-Box** (flagship). Attack (C&W/FGSM/SimBA/HopSkipJump), ε, targeted,
   query limit, defender robustness → attack success, L2/L∞ distortion, queries, confidence drop,
   detectability. Teaches: open-box uses gradients (0 queries); closed-box pays in queries and
   detectability; targeted and robust defenders raise required distortion.
2. **Model Extraction.** Query budget, strategy (random vs boundary), surrogate capacity → fidelity,
   copy accuracy, cost, detectability. Teaches fidelity ≠ accuracy; boundary queries are efficient.
3. **Membership Inference.** Generalization gap, shadow models, DP ε → AUC, TPR@1%FPR, advantage.
   Teaches leakage tracks overfitting; DP bounds attacker advantage.
4. **Model Inversion (MIFace).** Iterations, class variability, prior → reconstruction quality,
   recognizable? Teaches inversion recovers a prototype and fails on diverse classes.
5. **Data Poisoning.** Poison rate, clean-label, trigger, defense → clean accuracy, attack success,
   detection rate. Teaches the stealth/strength trade-off; clean-label evades label audits.
6. **LLM Prompt Injection.** Direct/indirect, attacker skill, defense layers → residual success,
   benign-blocked rate. Teaches defense-in-depth never reaches zero.
7. **LLM Training-Data Extraction.** Model size, duplication, samples, temperature → extractable
   fraction, secrets found, precision@perplexity. Teaches memorization scaling.
8. **Attack Optimization (Optuna/TPE).** Trials, dimensions, sampler, noise → best objective,
   trials-to-90%. Teaches TPE beats random search, more so in higher dimensions.
9. **Defense Lab.** Defense, strength, evaluation attack → clean vs robust accuracy, gradient-masking
   flag. Teaches adversarial training's real trade-off vs distillation's false robustness.

## Shared state & external renderers
`GET /api/twins/{slug}/simulate`, `/sweep` (for charts), and `/stream` (SSE) expose the same engine.
The SSE channel is the contract for an external renderer (e.g. an Omniverse bridge) — see
[OMNIVERSE_INTEGRATION](OMNIVERSE_INTEGRATION.md).
