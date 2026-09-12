"""Agent context pack for the 5G-Energy-Aware project.

File nay dung de dua nhanh cho AI/agent khac doc truoc khi sua code.
No khong thay the docs trong `docs/`, chi tom tat ngan gon project hien tai.
"""

PROJECT_SUMMARY = """
5G-Energy-Aware la project Python/Gymnasium mo phong dieu khien tiet kiem
nang luong cho mang 5G BTS, lay cam hung tu Viettel Energy Saving Challenge.
Project hien dang o pha V0: reactive simulator validation, chua phai simulator
RAN day du va chua phai wrapper truc tiep cua simulator Viettel.

Muc tieu hien tai:
- Tai hien core telecom kieu Viettel o muc V0 co kiem soat.
- Dong goi thanh Gymnasium env de train/evaluate RL.
- So sanh policy tiet kiem nang luong voi QoS constraints.
- Scenario chinh: indoor_hotspot.

Trang thai implement:
- Da co V0 simulator core, reward, Gymnasium env, action mapping 33 action.
- Da co static/rule-based baselines.
- Da co M9.1 tiny PPO smoke-training pipeline.
- Da co M9.2 full PPO training runner cho may train/Colab.
- Da co M10 readiness evaluation cho baseline va fixed-action sweep.
- Oracle Forecast, Learned Forecast, multi-scenario validation chinh thuc,
  serving-cell/handover realism day du: chua implement.
"""

PROJECT_BACKGROUND = """
Project nay giai quyet bai toan: lam sao dieu khien BTS/5G cells de giam dien
tieu thu ma khong lam QoS vuot nguong xau. Trong mang that, neu giam cong suat
qua manh thi co the tiet kiem dien nhung lam tang latency, PRB/CPU overload,
SINR/RSRP xau, va drop-call risk. Neu luon chay full power thi QoS tot hon
nhung lang phi nang luong.

Huong di cua project tu dau den dich:
1. Tai hien mot telecom core Viettel-like o muc co kiem soat tu Challenge
   behavior: scenario, traffic, mobility, radio KPI, energy, reward.
2. Dong goi core do thanh Gymnasium environment de policy/RL agent co the
   reset/step nhu mot bai toan control.
3. Tao baseline don gian: fixed Performance/Balanced/Green va rule-based theo
   traffic.
4. Train reactive PPO tren V0 de xem policy chi dua vao hien tai co hoc duoc
   trade-off energy/QoS hay khong.
5. Sau V0 moi mo rong sang Oracle Forecast, Learned Forecast va benchmark AI
   voi policy van hanh truyen thong.

Noi ngan gon: day la nen tang nghien cuu AI dieu khien tiet kiem nang luong cho
5G, nhung buoc hien tai la validate simulator core + reactive RL pipeline truoc.
"""

END_TO_END_FLOW = """
Luồng end-to-end hien tai:
1. Doc scenario JSON, mac dinh `scenarios/indoor_hotspot.json`.
2. Normalize tham so scenario: so cell, layout, bandwidth, power, traffic,
   QoS thresholds, solar/grid/carbon metadata.
3. TrafficGenerator sinh episode traffic theo tung timestep.
4. MobilityModel sinh user positions/active users.
5. Policy hoac RL agent nhan observation 11 scalar va chon action_index.
6. Gymnasium adapter dung ActionMapping decode action_index thanh
   DecodedAction, chuyen thanh CoreControl truoc khi goi V0Simulator.step().
7. RadioModel tinh network KPIs: PRB, CPU, RSRP, SINR, latency, traffic_load,
   drop_call_risk.
8. EnergyModel tinh power consumption, energy saving, solar/grid/carbon va
   switching penalty.
9. RewardModel tinh reward tu energy saving tru QoS penalty va switching
   penalty.
10. V0Simulator tra observation tiep theo, reward, done, info.
11. Training/evaluation scripts ghi metrics, artifacts, checkpoint/report.
"""

INPUT_OUTPUT = """
Input cua project:
- Scenario JSON: deployment, radio, traffic, power, QoS thresholds.
- Config Python: reward weights, network constants, action/observation contract.
- Seed: de reproduce traffic, mobility, radio randomness, train/eval episodes.
- Policy/RL action: action_index trong Discrete(33).
- Khi train: hyperparameters PPO, total_timesteps, eval seeds, output dir.

Output cua simulator/env:
- Observation np.float32 shape (11,).
- Reward float moi timestep.
- Done flag khi het episode.
- Info dict gom action decoded, traffic, network_metrics, energy_metrics,
  reward breakdown.

Output cua scripts:
- Debug/static baseline summary tren terminal.
- M9.1 artifacts: model.zip, vec_normalize.pkl, metrics.csv, manifest.json.
- M9.2 artifacts: train/eval metrics CSV, checkpoints, best/final model,
  vec_normalize, manifest.
- M10 readiness: JSON/CSV report cho baselines va fixed-action sweep.

Output ma project chua nen claim:
- Chua co final official PPO beats baseline conclusion.
- Chua co forecast-agent result.
- Chua co production deployment recommendation.
"""

PROJECT_DOES = """
Project nay lam:
- Mo phong V0 control loop cho energy-aware BTS operation.
- Cho phep policy chon cong suat va operation mode theo timestep.
- Tinh trade-off energy saving vs QoS penalties.
- Cung cap Gymnasium env de train/evaluate PPO bang Stable-Baselines3.
- Cung cap baseline va evaluation readiness co seed/reproducibility.
- Ghi artifacts de so sanh policy sau nay.
"""

PROJECT_DOES_NOT = """
Project nay khong lam, hoac chua lam:
- Khong phai ban sao source code Viettel va khong duoc vendor certify.
- Khong phai wrapper truc tiep cua simulator Viettel.
- Khong phai commercial-grade RAN/digital twin simulator.
- Khong mo phong day du scheduler, handover, persistent association,
  disconnect/reconnect, interference management cap san pham.
- Khong dieu khien mang that, khong co Open RAN/near-RT RIC integration.
- Khong ingest du lieu live tu BTS that.
- Khong toi uu hoa forecast trong V0; forecast la giai doan sau.
- Khong nen dung M9.1 tiny PPO de ket luan model tot/xau.
- Khong nen claim multi-scenario benchmark neu chua validate tung scenario.
"""

ONE_YEAR_TARGET = """
Muc tieu "end-to-end/deployment trong 1 nam" nen hieu la research deployment,
khong phai live production deployment len BTS/5G cells that.

Deployment target kha thi:
- Chay simulator/evaluation system tren local machine hoac cloud.
- Co command reproducible de train/evaluate policy.
- Co dashboard, plots, hoac report hien thi energy saving va QoS metrics.
- Input la synthetic/realistic traces tu traffic generator, scenario JSON, va
  optional public/offline traces neu co.
- Output la metrics/artifacts: energy saving %, latency, drop risk, QoS
  violation rate, action distribution, model checkpoint, CSV/JSON report.

Khong nen claim:
- "Da deploy vao mang 5G that."
- "Se tiet kiem X% neu lap vao real cell."
- "Dung live data Viettel/telco."
- "Production-ready network controller."

Claim dung hon:
- "Trong simulator/evaluation framework da validate trong scope V0, policy tao
  ra potential energy saving X% so voi baseline trong khi QoS metrics nam trong
  nguong da dat."
- "Neu sau nay co telco partner/testbed, system co the duoc mo rong de validate
  bang offline real traces hoac testbed, nhung do la stretch goal."

Demo cuoi nen la code + reproducible run + report/dashboard. Video/live demo la
optional, khong phai dieu kien bat buoc cua scope hien tai.
"""

ARCHITECTURE = {
    "src/simulation_ai/config.py": (
        "Cau hinh V0: observation 11 dims, action 33 dims, reward weights, "
        "operation modes PERFORMANCE/BALANCED/GREEN."
    ),
    "src/simulation_ai/actions/action_mapping.py": (
        "Map action_index <-> (power_level 0.0..1.0 step 0.1, operation_mode)."
    ),
    "src/simulation_ai/simulator/control_loop.py": (
        "V0Simulator reset/step voi CoreControl; noi traffic, mobility, radio, "
        "energy, reward thanh mot control loop."
    ),
    "src/simulation_ai/envs/v0_env.py": (
        "Gymnasium wrapper V0GymEnv dung cho Stable-Baselines3 PPO."
    ),
    "src/simulation_ai/scenarios/scenario_loader.py": (
        "Load JSON scenario tu `scenarios/` hoac package, normalize key/unit."
    ),
    "src/simulation_ai/traffic/traffic_generator.py": (
        "Sinh traffic episode theo scenario, peak hour, UE count, demand."
    ),
    "src/simulation_ai/mobility/user_model.py": (
        "Sinh layout BTS va user positions/mobility cho timestep hien tai."
    ),
    "src/simulation_ai/network/radio_model.py": (
        "Radio KPI model: RSRP, SINR, PRB, CPU, latency, drop_call_risk."
    ),
    "src/simulation_ai/energy/energy_model.py": (
        "Tinh power consumption, saving, solar/grid/carbon va switching penalty."
    ),
    "src/simulation_ai/reward/reward_model.py": (
        "Reward = energy saving - QoS penalty - switching penalty."
    ),
    "src/simulation_ai/baselines/static_policies.py": (
        "Performance/Balanced/Green fixed policies va RuleBasedTrafficPolicy."
    ),
    "src/simulation_ai/training/m9_1_pipeline.py": (
        "Tiny local PPO smoke train, chi de validate training integration."
    ),
    "src/simulation_ai/training/m9_2_pipeline.py": (
        "Full PPO pipeline voi multi-env training, checkpoint, fixed-seed eval."
    ),
    "src/simulation_ai/evaluation/m10_evaluation.py": (
        "M10 readiness: evaluate baselines va 33 fixed actions, chua train PPO."
    ),
    "src/legacy/": "Code cu, giu de tham khao; khong phai path chinh V0 moi.",
    "tests/": "Pytest coverage cho core models, env, reward, baselines, training, M10.",
}

IMPORTANT_CONTRACTS = """
Observation V0 co 11 scalar:
1. prb_usage
2. cpu_usage
3. rsrp_dbm
4. sinr_linear
5. latency_ms
6. traffic_load
7. drop_call_risk
8. solar_power_available_w
9. time_of_day
10. previous_power_level
11. previous_operation_mode

Action V0 la Discrete(33):
- 11 power levels: 0.0, 0.1, ..., 1.0
- 3 operation modes: PERFORMANCE=0, BALANCED=1, GREEN=2
- index = power_index * 3 + mode_index

Reward V0:
r = alpha * normalized_energy_saving
    - beta * qos_violation_penalty
    - gamma * switching_penalty

Scenario JSON la source chinh cho deployment/radio/traffic/power/QoS params.
Mac dinh quan trong nhat la `scenarios/indoor_hotspot.json`.
"""

COMMON_COMMANDS = {
    "debug_simulator": "python3 scripts/debug_v0.py",
    "run_static_baselines": "python3 scripts/run_static_baselines.py",
    "tiny_train_m9_1": "python3 scripts/smoke_train_m9_1.py",
    "m10_readiness": "python3 scripts/evaluate_m10.py",
    "validate_m9_2_config": "python3 scripts/train_m9_2.py",
    "full_m9_2_training": (
        "python3 scripts/train_m9_2.py --confirm-full-training"
    ),
    "tests": "pytest -v",
}

DEPENDENCIES = [
    "numpy",
    "torch",
    "gymnasium",
    "stable-baselines3",
    "pytest",
]

CURRENT_LIMITS = """
Dung claim qua muc:
- V0 chua hoan thanh simulator RAN thuc te.
- Chua co Oracle Forecast / Learned Forecast.
- Chua co official M10 Reactive PPO vs baseline final result.
- Multi-scenario files co ton tai, nhung validation chinh thuc dang tap trung
  vao indoor_hotspot.
- Operation mode hien la energy abstraction; QoS realism chu yeu den tu power,
  traffic, radio model va penalty.
"""

AGENT_RULES = """
Neu AI/agent tiep theo sua project:
- Uu tien doc README.md va docs/README.md neu can claim/documentation rules.
- Path chinh la `src/simulation_ai`, tranh sua `src/legacy` neu khong duoc yeu cau.
- Sau khi sua simulator/env/reward/action, chay pytest lien quan hoac `pytest -v`.
- Khong dung M9.1 tiny train de ket luan model quality; no chi la smoke test.
- M10 readiness khong train PPO; no chi tao evidence cho baseline/fixed actions.
- Giu V0 contracts on dinh tru khi co y dinh migration ro rang.
"""


def print_agent_context() -> None:
    """Print a compact text version for terminal copy/paste."""

    print(PROJECT_SUMMARY.strip())
    print("\nBackground:")
    print(PROJECT_BACKGROUND.strip())
    print("\nEnd-to-end flow:")
    print(END_TO_END_FLOW.strip())
    print("\nInput / Output:")
    print(INPUT_OUTPUT.strip())
    print("\nWhat this project does:")
    print(PROJECT_DOES.strip())
    print("\nWhat this project does NOT do:")
    print(PROJECT_DOES_NOT.strip())
    print("\nOne-year target / deployment meaning:")
    print(ONE_YEAR_TARGET.strip())
    print("\nArchitecture:")
    for path, note in ARCHITECTURE.items():
        print(f"- {path}: {note}")
    print("\nImportant contracts:")
    print(IMPORTANT_CONTRACTS.strip())
    print("\nCommon commands:")
    for name, command in COMMON_COMMANDS.items():
        print(f"- {name}: {command}")
    print("\nCurrent limits:")
    print(CURRENT_LIMITS.strip())
    print("\nAgent rules:")
    print(AGENT_RULES.strip())


if __name__ == "__main__":
    print_agent_context()
