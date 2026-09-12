# Đặc Tả MDP Chính Thức — V0 / Indoor Hotspot

> **Phạm vi:** đây là contract có thể audit cho implementation V0 hiện tại,
> không phải claim parity đầy đủ với Viettel Challenge. Khi khác với
> `viettel_simulator_analysis_updated.md`, tài liệu này và code mô tả Python
> V0; tài liệu Viettel mô tả reference được reverse-engineer.

## 1. Process được formal hóa

Một episode V0 có \(T=300\) step (Indoor Hotspot) và \(\Delta t=1\) s.
Simulator-level process là MDP hữu hạn-horizon:

\[
\mathcal M=(\mathcal S,\mathcal A,P,R,\rho_0,\gamma),\qquad \gamma=0.99.
\]

Gọi \(C\) là số cell, \(N_{\max}\) là số UE tối đa và \(\theta\) là các tham số
scenario cố định. Full Markov state là

\[
s_t=(t,U_t,\Xi,\bar a_t,\zeta_t)\in
\{0,\ldots,T\}\times\mathcal U\times\mathcal X\times\mathcal A\times\mathcal Z.
\]

- \(U_t=\{(x_{j,t},b_{j,t})\}_{j=1}^{N_{\max}}\) là vị trí 2-D và active mask
  của UE, tức phần mobility cần cho radio transition.
- \(\Xi=(\xi_0,\ldots,\xi_{T-1})\) là traffic series được sinh khi `reset()`;
  mỗi \(\xi_t\) chứa load, demand, UE count và mobility event. Full series phải
  nằm trong state để process Markov khi traffic được sinh trước episode.
- \(\bar a_t\) là action đã áp dụng gần nhất; cần có vì switching penalty phụ
  thuộc action trước đó.
- \(\zeta_t\) là trạng thái nguồn ngẫu nhiên cho fading/shadowing và mobility,
  được include để transition kernel \(P\) xác định đầy đủ.

Layout và \(\theta\) không đổi trong Indoor Hotspot nên là tham số MDP, không
được lặp lại trong từng \(s_t\). Đây là định nghĩa state space toán học, không
phải danh sách feature.

### Observation mà policy nhìn thấy

Gymnasium chỉ trả observation aggregate

\[
o_t=h(s_t)=[\bar u_t^{\rm PRB},\bar u_t^{\rm CPU},\bar r_t^{\rm RSRP},
\bar\eta_t^{\rm SINR},\ell_t,q_t,d_t,P_t^{\odot},\tau_t,
p(\bar a_t),m(\bar a_t)]^\top\in\mathcal O\subset\mathbb R^{11}.
\]

Các đại lượng radio là KPI aggregate; \(\ell_t,q_t,d_t\) lần lượt là latency,
traffic load và drop-call risk; \(P_t^{\odot}\) là solar power available và
\(\tau_t\in[0,1)\) là time-of-day. Hai phần tử cuối là power level và mode
index của control gần nhất. Đây tương ứng với `NetworkMetrics`, `EnergyMetrics`
và `CoreControl` trong Telecom Core; `DecodedAction` chỉ là metadata của
wrapper.

Vì UE positions, full traffic series và RNG không được expose, interface cho
agent **không hoàn toàn Markov**. Chính xác hơn, PPO V0 điều khiển observation
process của MDP này (POMDP); không nên gọi 11-dimensional observation là full
Markov state khi audit khoa học.

## 2. Action space rời rạc 33 phần tử

\[
\mathcal A=\{(p_i,m_j)\mid p_i=i/10,\ i\in\{0,\ldots,10\},
m_j\in\{\mathrm{Performance},\mathrm{Balanced},\mathrm{Green}\}\},
\qquad |\mathcal A|=11\times3=33.
\]

`ActionIndex = 3i + j`; \(j=0,1,2\) lần lượt là Performance, Balanced, Green.
Action là global, nên sau decode \(p_{c,t}=p_i\) với mọi
\(c\in\{1,\ldots,C\}\), và

\[
P^{\rm tx}_{c,t}=P_{\min}+p_i(P_{\max}-P_{\min}).
\]

Reference Viettel dùng continuous per-cell control
\(\mathbf p_t=(p_{1,t},\ldots,p_{C,t})\in[0,1]^C\). V0 không chỉ quantize
\([0,1]\) theo bước 0.1: nó còn ép \(p_{1,t}=\cdots=p_{C,t}\) và thêm ba mode
energy riêng của V0. Do đó đây là **abstraction có chủ đích**, không phải action
space tương đương reference.

`Discrete(33)` cho PPO action head hữu hạn, mapping ổn định, và cho phép sweep
mọi fixed action. Trade-off là mất độ phân giải dưới 0.1, không điều khiển cell
riêng lẻ, và không biểu diễn phối hợp power không đồng nhất. `OperationMode`
chỉ thay đổi multiplier energy của V0; nó không khẳng định vendor có interface
mode tương ứng.

## 3. Reward function đang chạy

Reward nhận `NetworkMetrics` và `EnergyMetrics` của **chính transition vừa được
đánh giá**. Gọi \(L_t,D_t,U_t^{\rm PRB},U_t^{\rm CPU}\) lần lượt là latency
(ms), drop-call risk, PRB usage và CPU usage do radio model trả về.

Với action \(a_t=(p_t,m_t)\), energy term là

\[
\begin{aligned}
B &= CP_{\max},\\
P_t &= C\min\left\{P_{\rm idle}b_{m_t}+
(P_{\max}-P_{\rm idle})p_t(0.30+0.70q_t)d_{m_t},\ P_{\max}\right\},\\
G_t &= \operatorname{clip}\!\left(
\frac{\max(0,B-P_t)}{C(P_{\max}-P_{\rm idle})},0,1\right).
\end{aligned}
\]

Default \((b_m,d_m)\) lần lượt là Performance \((1.00,1.00)\), Balanced
\((0.95,0.85)\), Green \((0.90,0.70)\). \(G_t\) là normalized power saving
so với baseline Performance/max-power, không phải energy tích lũy kWh.

Với \([x]_+=\max(0,x)\), QoS penalty và switching term là

\[
\begin{aligned}
v_t^L &= [L_t-L_{\rm th}]_+/100, &
v_t^D &= [D_t-D_{\rm th}]_+/\max(D_{\rm th},10^{-6}),\\
v_t^{\rm PRB} &= [U_t^{\rm PRB}-U_{\rm th}^{\rm PRB}]_+/
\max(1-U_{\rm th}^{\rm PRB},10^{-6}), &
v_t^{\rm CPU} &= [U_t^{\rm CPU}-U_{\rm th}^{\rm CPU}]_+/
\max(1-U_{\rm th}^{\rm CPU},10^{-6}),\\
Q_t &= \operatorname{clip}(v_t^L+v_t^D+v_t^{\rm PRB}+v_t^{\rm CPU},0,5),\\
S_t &= |p_t-p(\bar a_t)|+\mathbf1\{m_t\ne m(\bar a_t)\}.
\end{aligned}
\]

Vì vậy công thức V0 mặc định là

\[
\boxed{r_t=1.0G_t-2.0Q_t-0.1S_t.}
\]

Trong Indoor Hotspot: \(L_{\rm th}=50\) ms, \(D_{\rm th}=0.01\),
\(U_{\rm th}^{\rm PRB}=U_{\rm th}^{\rm CPU}=0.90\). Tổng QoS bị cap 5 để
giới hạn reward cliff, trong khi từng violation raw vẫn được log trong
`info["reward"]`.

### Đối chiếu trực tiếp với bug reward index-sai của Viettel

Trong reference, reward agent cũ đọc state vector bằng index: `17` là
instantaneous power, nhưng `5`, `11`, `12` lại trỏ vào carrier frequency,
drop-call threshold, latency threshold thay vì connected UEs, drop rate và
latency. Vì các giá trị này gần như constant theo scenario, reward có thể thành
gần energy-only hoặc chịu latency penalty cố định.

V0 không dùng numerical feature index để tính reward:

| Thành phần | Nguồn runtime | Cơ chế tránh bug |
| --- | --- | --- |
| \(G_t,S_t\) | `EnergyModel.evaluate()` → `EnergyMetrics` | Named attributes `normalized_energy_saving`, `switching_penalty`. |
| \(v_t^L,v_t^D,v_t^{PRB},v_t^{CPU}\) | `RadioModel.evaluate()` → `NetworkMetrics` | Named attributes `latency_ms`, `drop_call_risk`, `prb_usage`, `cpu_usage`. |
| \(r_t\) | `V0RewardFunction.evaluate(network_metrics, energy_metrics)` | Hàm nhận metric objects hiện tại; không nhận observation/state vector hoặc feature index. |

`V0Simulator.step()` gọi radio, energy rồi truyền chính hai kết quả đó vào
reward function trước khi tạo `info`. Ngưỡng scenario chỉ làm threshold trong
positive-margin, không thể thay KPI runtime do lệch vị trí vector. Unit test
`tests/test_reward_v0.py` kiểm tra energy-only, QoS penalty, cap và switching
penalty. Đây là bằng chứng cho code hiện tại; mọi thay đổi sau phải giữ contract
này hoặc cập nhật cả tài liệu và test.

## 4. Transition dynamics và action delay

Với `traffic = \xi_t`, V0 chạy:

\[
\begin{aligned}
M_t &= F_{\rm radio}(\theta,U_t,\xi_t,a_{t-1};\zeta_t),\\
E_t &= F_{\rm energy}(\theta,\xi_t,a_{t-1},\bar a_t),\\
r_t &= R(M_t,E_t),\\
U_{t+1} &= F_{\rm mobility}(U_t,\xi_{t+1};\zeta_t),\\
s_{t+1} &= (t+1,U_{t+1},\Xi,a_t,\zeta_{t+1}).
\end{aligned}
\]

`step()` trả \(o_{t+1}=h(s_{t+1})\), reward \(r_t\), và `terminated=True`
khi \(t+1=T\); `truncated` luôn `False` trong wrapper hiện tại.

Reference Viettel tính KPI/energy của timestep trước rồi mới đổi Tx power, nên
action tại \(t\) có hiệu lực đầy đủ từ \(t+1\): action delay một step.

**Core `p0-delay-v1` tái hiện timing này.** Gymnasium adapter decode request
index thành `DecodedAction`, chuyển thành `CoreControl` \(a_t\), rồi gọi
`V0Simulator.step()`; simulator dùng `pending_control = a_{t-1}` cho
`radio.evaluate(...)`, `energy.evaluate(...)` và reward tại timestep \(t\).
Sau đó request control \(a_t\) được đưa vào buffer để trở thành applied
control ở transition kế tiếp. Reset khởi tạo applied/pending control là
Performance tại power 1.0; vì vậy request đầu episode cũng không có hiệu lực
ngay.

Core `info` tách rõ `requested_control` và `applied_control`. Gymnasium/evaluation
wrapper bổ sung `requested_action` và `applied_action`; trường `action` vẫn là
request để giữ tương thích Gymnasium. Observation \(o_{t+1}\) biểu diễn control
đã được arm cho timestep \(t+1\). Test
`test_step_queues_action_then_applies_it_on_next_transition` là evidence cho
reset, transition đầu, switching cost và action provenance.

Đây là core change: artifact training/evaluation V0 trước `p0-delay-v1` không
được so sánh trực tiếp với artifact mới và phải được retrain sau khi core scope
được freeze.

## 5. Điểm kiểm audit

- Action mapping: `src/simulation_ai/actions/action_mapping.py` và
  `src/simulation_ai/config.py`.
- State/observation assembly và timing: `src/simulation_ai/simulator/control_loop.py`.
- KPI source: `src/simulation_ai/network/radio_model.py`.
- Energy/switching: `src/simulation_ai/energy/energy_model.py`.
- Reward/test: `src/simulation_ai/reward/reward_model.py`, `tests/test_reward_v0.py`.
- Reference delay/index bug: `viettel_simulator_analysis_updated.md`, phần 7 và 12.
