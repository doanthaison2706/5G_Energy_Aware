# 5G Energy Aware

Python/Gymnasium reimplementation of Viettel-like core behavior
reverse-engineered from the Viettel Energy Saving Challenge, with an
independent AI research layer for energy-aware network operation.

This project is not a toy simulator invented from scratch and is not a direct
wrapper around Viettel's simulator. The current V0 is a controlled validation
phase, not the final simulator.

## Three Layers

1. **Viettel-like Telecom Core Reimplementation**
2. **Python/Gymnasium Engineering Platform**
3. **AI Research Extension:** Reactive RL, Oracle Forecast, Learned Forecast

## Current Status

Indoor Hotspot is the controlled first scenario.

### Implemented

- V0 simulator core, reward, and Gymnasium environment.
- Discrete 33-action power/mode abstraction.
- Static and rule-based baselines.
- M9.1 tiny PPO pipeline.
- M9.2 runner and one completed calibration run.
- M10 readiness framework for baseline and fixed-action evaluation.

### In Progress

- M9.2 tuning and independent multi-seed training.
- Viettel-like core alignment and documentation.

### Planned Within V0

- Official M10 Reactive PPO versus baseline evaluation.
- Additional scenario validation before claiming multi-scenario support.
- Staged serving-cell, association, disconnect/reconnect, and handover
  behavior.

V0 is not complete. Oracle Forecast, Learned Forecast, validated
multi-scenario evaluation, and broad RAN realism are not implemented.

See [docs/README.md](docs/README.md) for the canonical documentation order and
claim rules.

## Development Workflow

### Local Debug

```bash
python3 scripts/debug_v0.py
```

### Static Baselines

```bash
python3 scripts/run_static_baselines.py
```

### M9.1 Tiny PPO Pipeline

```bash
python3 scripts/smoke_train_m9_1.py
```

This is a smoke-train only and must not be used to evaluate model quality.

### M10 Evaluation Readiness

```bash
python3 scripts/evaluate_m10.py
```

This evaluates baselines and fixed actions only. It does not run M9.2 or
complete the official PPO comparison.

### M9.2 Full PPO Training

Validate configuration without starting full training:

```bash
python3 scripts/train_m9_2.py
```

Explicitly run the complete calibration, tuning, and five-seed pipeline on a
training machine:

```bash
python3 scripts/train_m9_2.py --confirm-full-training
```

Run only one phase when continuing work on Colab:

```bash
python3 scripts/train_m9_2.py --phase tuning --confirm-full-training
python3 scripts/train_m9_2.py --phase full \
  --selected-config-manifest artifacts/m9_2/m9_2_full_study/<study_id>/study_manifest.json \
  --confirm-full-training
```

### Test Suite

```bash
pytest -v
```
