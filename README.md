# Predictive Energy-aware Reinforcement Learning for Sustainable 5G Base Station Operation

Research project exploring energy-efficient 5G BTS operation using Reinforcement Learning.

## Current Status

V0 Reactive Baseline

### Implemented

- Scenario Configuration
- Traffic Generator
- Mobility Model
- Radio Model
- Energy Model
- Action Mapping
- Reward Function
- Simulator Control Loop
- Gymnasium Environment
- Environment Validation
- Smoke Test

### Roadmap

- Static Baseline Policies
- PPO Baseline
- Oracle Forecast
- Predictive RL

## Development Workflow

Use `scripts/` for operational scripts, smoke runs, quick debug reports, and
experiments. Use `tests/` for regression tests that should run in CI.

### Local Debug

```bash
python3 scripts/debug_v0.py
```

### Static Baselines

```bash
python3 scripts/run_static_baselines.py
```

Runs the M8 performance, balanced, green, and traffic-aware rule-based
baselines for later RL comparison.

### Test Suite

```bash
pytest -v
```

GitHub Actions runs the pytest suite automatically on every push and pull
request.
