# Phân Tích Bộ Simulator Tiết Kiệm Năng Lượng 5G/RAN Của Viettel Challenge

> **Vai trò trong dự án:** đây là tài liệu reverse-engineering dùng làm bằng
> chứng tham chiếu cho Lớp 1 - Tái triển khai Telecom Core Viettel-like. Tài
> liệu mô tả behavior quan sát được của Viettel Energy Saving Challenge, không
> phải đặc tả của implementation Python hiện tại và không claim dự án đã tái
> hiện đầy đủ các behavior này.
>
> Khi tài liệu này khác với `Simulator_Design.md` hoặc `Environment_spec.md`,
> tài liệu này mô tả **reference behavior**, còn hai tài liệu kia mô tả
> **implementation hiện tại**. Khoảng cách giữa chúng là backlog alignment
> Telecom Core, không phải feature đã hoàn thành.

---

## 1. Kết luận tổng quan sau khi bóc source

Ban đầu có thể nhìn hệ thống như một **5G system-level simulator** có RL interface.
Sau khi đọc được công thức lõi, đánh giá cần chỉnh lại chính xác hơn:

> Đây là một **heuristic telecom simulator / RL environment mang màu sắc RAN**, không phải simulator 5G công nghiệp hoặc simulator 3GPP nghiêm ngặt.

Nó vẫn là một simulator khá tốt cho bối cảnh:

- cuộc thi sinh viên/kỹ sư trẻ;
- đào tạo tư duy tối ưu năng lượng mạng;
- thử nghiệm RL với state/action/reward/KPI rõ ràng;
- minh họa pipeline vận hành RAN ở mức logic.

Nhưng không nên hiểu đây là simulator nội bộ thật của Viettel hay mô hình chính xác mạng 5G ngoài đời.

---

## 2. Kiến trúc tổng thể

Kiến trúc suy luận được:

```text
Scenario JSON
      |
      v
+-----------------------------+
| MATLAB Runtime Simulator    |
| - deployment                |
| - UE mobility               |
| - traffic generation        |
| - signal measurement        |
| - reconnect/disconnect      |
| - handover                  |
| - CPU/PRB usage             |
| - energy calculation        |
| - KPI checking              |
+--------------+--------------+
               |
               | state
               v
+-----------------------------+
| Python RL Agent             |
| - get_action(state)         |
| - update(...)               |
| - PPO / policy logic        |
+--------------+--------------+
               |
               | action: power ratio per cell
               v
+-----------------------------+
| MATLAB applies txPower      |
+-----------------------------+
               |
               v
Logs / KPI / energy output
```

Docker chỉ đóng gói môi trường.
MATLAB Runtime chạy simulator đã compile.
Python agent là plugin được simulator gọi.

---

## 3. Docker + MATLAB

### 3.1 Docker

Docker làm nhiệm vụ:

- cài MATLAB Runtime R2025a;
- cài Python;
- cài NumPy, PyTorch;
- mount folder `energy_agent`;
- mount `scenarios`, `logs`, `visualization`;
- hỗ trợ X11 để chạy animation.

Docker không chứa logic mô phỏng chính.

### 3.2 MATLAB Runtime

Hai executable chính:

```text
runSimulationWithAnimation
main_run_scenarios
```

được build bằng MATLAB Compiler và chạy bằng MATLAB Runtime.

Điều này nghĩa là:

```text
MATLAB source
      |
MATLAB Compiler
      |
Compiled executable
      |
MATLAB Runtime
```

Với người thi, phần MATLAB gần như là black-box nếu không có source.

---

## 4. Hệ thống scenario

Kịch bản JSON mô tả:

- deployment scenario;
- carrier frequency;
- bandwidth;
- layout;
- ISD;
- số sites;
- số sectors;
- antenna height;
- cell radius;
- số UE;
- UE speed;
- traffic lambda;
- peak hour multiplier;
- power bounds;
- base power;
- idle power;
- KPI thresholds.

Ví dụ Dense Urban có:

```text
carrierFrequency = 4 GHz
systemBandwidth = 200 MHz
layout = two_layer
numSites = 7
numSectors = 3
numUEs = 300
minTxPower = 10 dBm
maxTxPower = 46 dBm
basePower = 1000 W
idlePower = 250 W
simTime = 400 s
timeStep = 1 s
```

Lưu ý quan trọng:

> JSON thật đáng tin hơn file markdown mô tả, vì có một số thông số bị lệch giữa hai nơi.

---

## 5. Cấu trúc state

Từ `state_normalizer.py` và `rl_agent.py`, state có dạng:

```text
state_dim = 17 + 14 + n_cells * 12
```

Tức là:

```text
State
├── 17 simulation features
├── 14 network features
└── 12 cell features / cell
```

---

### 5.1 Đặc trưng simulation

Bao gồm:

```text
totalCells
totalUEs
simTime
timeStep
timeProgress
carrierFrequency
isd
minTxPower
maxTxPower
basePower
idlePower
dropCallThreshold
latencyThreshold
cpuThreshold
prbThreshold
trafficLambda
peakHourMultiplier
```

Ý nghĩa:

Agent gần như biết scenario đang chạy là gì, vì các đặc trưng như `carrierFrequency`, `isd`, `basePower`, `trafficLambda` đủ để phân biệt các kịch bản.

---

### 5.2 Đặc trưng toàn mạng

Bao gồm:

```text
totalEnergy
activeCells
avgDropRate
avgLatency
totalTraffic
connectedUEs
connectionRate
cpuViolations
prbViolations
maxCpuUsage
maxPrbUsage
kpiViolations
totalTxPower
avgPowerRatio
```

Ý nghĩa:

Agent nhìn thấy trạng thái toàn mạng, cả mức vi phạm KPI và mức tiêu thụ năng lượng.

---

### 5.3 Đặc trưng từng cell

Mỗi cell có:

```text
cpuUsage
prbUsage
currentLoad
maxCapacity
numConnectedUEs
txPower
energyConsumption
avgRSRP
avgRSRQ
avgSINR
totalTrafficDemand
loadRatio
```

Ý nghĩa:

Bộ mô phỏng cung cấp khá nhiều thông tin vận hành mạng cho agent: tải, tài nguyên, công suất, năng lượng và chất lượng tín hiệu.

---

## 6. Không gian action

Hành động của agent là vector:

```text
action = [powerRatio_cell_1, powerRatio_cell_2, ..., powerRatio_cell_n]
```

Mỗi phần tử:

```text
PowerRatio ∈ [0, 1]
```

TxPower được tính:

```text
TxPower = MinTxPower + PowerRatio * (MaxTxPower - MinTxPower)
```

Không có action:

- bật/tắt cell;
- sleep cell;
- shutdown carrier;
- shutdown sector;
- thay handover bias;
- thay scheduler;
- thay association rule.

=> Agent chỉ điều khiển **mức công suất phát** của từng cell.

### 6.1 Validate action và lỗi đầu ra

Hành động được giới hạn ở cả Python và MATLAB:

```text
Python: action = torch.clamp(action, 0, 1)
MATLAB: powerRatio = max(0, min(1, actionValue))
```

Do đó giá trị hữu hạn ngoài `[0, 1]` bị clamp hai lần. Sau đó:

```text
newTxPower = minTxPower + powerRatio * (maxTxPower - minTxPower)
```

Các trường hợp lỗi:

- action đúng length nhưng chứa `NaN`: `NaN` không được thay thế ở action path và có thể làm `txPower`, signal, power và metric phía sau thành `NaN`;
- action chứa `+Inf` hoặc `-Inf`: bị clamp về `1` hoặc `0`;
- action sai length: `convertActionFromRL` cảnh báo, conversion thất bại, `getAction` trả struct rỗng và timestep đó không đổi power cell nào;
- lỗi khi Python agent hoặc conversion chạy: exception bị catch, action rỗng và lượt điều khiển đó trở thành no-op;
- action struct thiếu field khi được convert ngược để train: field thiếu được thay bằng `1.0`, dù action thực tế có thể đã không được áp dụng.

Không có validation riêng kiểm tra `NaN`, finite value hoặc semantic consistency của
action trước khi gán vào cell.

---

## 7. Thứ tự chạy mỗi timestep

Từ `runLoop.m`, mỗi timestep chạy:

1. Di chuyển UE.
2. Sinh traffic.
3. Tính RSRP / RSRQ / SINR.
4. Xử lý disconnect / reconnect.
5. Xử lý drop event.
6. Tính CPU / PRB / energyConsumption.
7. Cộng energy của timestep hiện tại.
8. RL Agent thay đổi txPower.
9. Kiểm tra handover.
10. Mỗi 10 timestep kiểm tra KPI.

Điểm rất quan trọng:

> Energy, CPU, PRB và signal measurement của timestep hiện tại được tính trước khi action mới được áp dụng.

Nghĩa là:

```text
action tại timestep t
ảnh hưởng đầy đủ từ timestep t+1
```

Đây là action delay 1 timestep.

---

## 8. Mô hình radio

### 8.1 Khoảng cách

Bộ mô phỏng dùng khoảng cách 2D:

```text
d = sqrt((x_UE - x_cell)^2 + (y_UE - y_cell)^2)
```

Nếu:

```text
d < 10 m
```

thì ép:

```text
d = 10 m
```

Không dùng chiều cao antenna trong khoảng cách.

---

### 8.2 Xác suất LOS

Tần số đổi sang GHz:

```text
fc = frequency / 1e9
```

Xác suất LOS:

```text
P_LOS = 1, nếu d <= 18

P_LOS = 18/d + exp(-d/36) * (1 - 18/d), nếu d > 18
```

Sau đó random LOS/NLOS.

---

### 8.3 Suy hao đường truyền

LOS:

```text
PL_LOS = 32.4 + 21log10(d) + 20log10(fc)
```

NLOS:

```text
PL_NLOS = 35.3log10(d) + 22.4 + 21.3log10(fc) - 0.3(h_UT - 1.5)
```

Trong code:

```text
h_UT = 1.5
```

nên thành phần cuối bằng 0.

Sau đó cộng shadow fading:

```text
PL = PL_LOS/NLOS + Normal(0, 4^2)
```

`hBS = 25` được khai báo nhưng không dùng.

---

### 8.4 RSRP

Công thức cơ bản:

```text
RSRP = TxPower - PathLoss + Normal(0, 1.5^2)
```

Nếu cell gần min power:

```text
TxPower <= MinTxPower + 2
```

thì có penalty:

```text
PowerPenalty = (MinTxPower + 2 - TxPower) * 8
```

RSRP cuối:

```text
RSRP =
TxPower
- PathLoss
+ Normal(0, 1.5^2)
- PowerPenalty
+ Normal(0, 3^2)
```

Measurement chỉ được lưu nếu:

```text
RSRP >= RSRP_measurementThreshold - 5
```

Nếu serving cell không nằm trong measurement hợp lệ, UE mất serving cell và các giá trị RSRP/RSRQ/SINR thành NaN.

---

### 8.5 RSRQ

RSSI:

```text
RSSI = RSRP + 10log10(12) + Normal(0, 0.5^2)
```

RSRQ raw:

```text
RSRQ_raw = 10log10(12) + RSRP - RSSI
```

Thay RSSI vào:

```text
RSRQ_raw ≈ -Normal(0, 0.5^2)
```

Sau đó clamp:

```text
RSRQ = max(-20, min(-3, RSRQ_raw))
```

Vì RSRQ raw thường gần 0, sau clamp RSRQ gần như luôn:

```text
RSRQ ≈ -3 dB
```

Kết luận:

> RSRQ trong simulator gần như không phản ánh interference hoặc load thật.

---

### 8.6 SINR

Base SINR:

```text
BaseSINR = RSRP - (-110) = RSRP + 110
```

Nếu:

```text
TxPower <= MinTxPower + 2
```

thì:

```text
SINRPenalty = (MinTxPower + 2 - TxPower) * 6
```

SINR cuối:

```text
SINR = BaseSINR - SINRPenalty + Normal(0, 2^2)
```

Kết luận:

> SINR không được tính theo dạng vật lý `Signal / (Interference + Noise)`.
> Nó là biến đổi heuristic trực tiếp từ RSRP.

---

### 8.7 Nhận xét mô hình radio

Radio model có hình thức telecom:

- LOS/NLOS;
- path loss;
- shadow fading;
- RSRP;
- RSRQ;
- SINR;
- measurement threshold.

Nhưng lõi vẫn là heuristic:

- không có inter-cell interference thật;
- không có noise power thật;
- không có scheduler;
- không có CQI/MCS/BLER;
- RSRQ gần như mất ý nghĩa;
- SINR không phải SINR vật lý.

---

## 9. Mô hình traffic, CPU và PRB

### 9.1 Nhu cầu traffic

Traffic tổng:

```text
lambda = trafficLambda * peakHourMultiplier
```

Mỗi UE đang kết nối nhận traffic Poisson:

```text
TrafficDemand_UE ~ Poisson(lambda / totalUEs)
```

Load của cell:

```text
CurrentLoad = sum(TrafficDemand_UE connected to cell)
```

Load ratio:

```text
LoadRatio = min(1, CurrentLoad / MaxCapacity)
```

---

### 9.2 Dung lượng tối đa theo loại cell

```text
Indoor: 50
Micro: 100
Extreme rural: 100
Rural macro: 150
Macro / Dense urban: 200
Urban macro: 250
High speed / Highway: 300
```

---

### 9.3 Tỷ lệ công suất

```text
PowerRatio = (TxPower - MinTxPower) / (MaxTxPower - MinTxPower)
```

---

### 9.4 Mức sử dụng CPU

```text
BaseCPU = 10 + 5 * PowerRatio
PerUECPU = 2.5 * NumConnectedUE
LoadCPU = 50 * LoadRatio
```

CPU cuối:

```text
CPUUsage = min(95, 10 + 5PowerRatio + 2.5N_UE + 50LoadRatio)
```

CPU bị cap tại 95%.

---

### 9.5 Mức sử dụng PRB

```text
BasePRB = 3 * NumConnectedUE
LoadPRB = 60 * LoadRatio
```

PRB cuối:

```text
PRBUsage = min(95, 3N_UE + 60LoadRatio)
```

PRB không phụ thuộc trực tiếp vào TxPower.

---

### 9.6 Vi phạm KPI

Một cell vi phạm nếu:

```text
CPUUsage > CPUThreshold
```

hoặc:

```text
PRBUsage > PRBThreshold
```

Dùng `>` chứ không phải `>=`.

Vì CPU/PRB bị cap tại 95, với scenario có threshold 95 thì CPU/PRB gần như không bao giờ vi phạm.

Ví dụ:

```text
Dense Urban: threshold 95
High Speed: threshold 95
```

=> CPU/PRB constraint gần như bị vô hiệu hóa.

Rural threshold 90 nên vẫn có thể vi phạm.

---

## 10. Mô hình handover

### 10.1 UE khởi tạo

Tất cả UE bắt đầu với:

```text
servingCell = NaN
RSRP/RSRQ/SINR = NaN
hoTimer = 0
connectionTimer = 0
disconnectionTimer = 0
```

UE chưa kết nối ngay từ đầu.

---

### 10.2 Disconnect

Nếu serving UE có:

```text
RSRP < RSRP_servingThreshold - 3
```

thì bắt đầu timer 5 giây.

Nếu tín hiệu vẫn yếu đến hết timer:

```text
servingCell = NaN
RSRP/RSRQ/SINR = NaN
dropCount += 1
```

---

### 10.3 Reconnect

UE mất kết nối tìm cell có RSRP lớn nhất thỏa:

```text
RSRP >= RSRP_servingThreshold + 3
```

Cell tốt nhất phải ổn định qua timer 2 giây rồi mới kết nối.

---

### 10.4 A3 handover

Với mỗi neighbor:

1. Neighbor không phải serving cell.
2. Neighbor phải thỏa:

```text
RSRP_neighbor >= RSRP_targetThreshold
```

3. Điều kiện A3:

```text
RSRP_neighbor > RSRP_serving + A3Offset_servingCell
```

Nếu đúng, bắt đầu `hoTimer`.

Handover được thử khi:

```text
CurrentTime - HOTimer >= TTT / 1000
```

---

### 10.5 A3 offset và TTT theo loại cell

```text
Indoor: offset 6 dB, TTT 4
Macro/Dense Urban: offset 8 dB, TTT 8
Micro: offset 6 dB, TTT 6
Rural: offset 10 dB, TTT 12
Urban Macro: offset 8 dB, TTT 8
High Speed: offset 3 dB, TTT 0.04
Extreme Rural: offset 12 dB, TTT 16
Highway: offset 3 dB, TTT 0.04
```

Do code chia TTT cho 1000 nhưng timestep thường là 1s, thực tế handover thường được thử ở timestep kế tiếp.

---

### 10.6 Xác suất handover thành công

Xác suất nền:

```text
P_base = 0.98
```

Penalty nếu source phát yếu:

```text
nếu TxPower_source <= MinTxPower_source + 2:
P_base -= (MinTxPower + 2 - TxPower) * 0.15
```

Penalty nếu target phát yếu:

```text
nếu TxPower_target <= MinTxPower_target + 3:
P_base -= (MinTxPower + 3 - TxPower) * 0.10
```

Bonus/penalty theo target RSRP:

```text
>= -75: +0.02
>= -85: +0.01
>= -95: 0
>= -105: -0.05
< -105: -0.15
```

Bonus/penalty theo target SINR:

```text
>= 15: +0.02
>= 5: +0.01
>= 0: 0
>= -5: -0.03
< -5: -0.10
```

Penalty bổ sung:

```text
source và target đều gần min power: -0.20
target CPU > 85 hoặc PRB > 85: -0.05
```

Xác suất cuối:

```text
P_HO = clamp(P_base + RSRPBonus + SINRBonus, 0.25, 0.98)
```

Sau đó:

```text
HOSuccess ~ Bernoulli(P_HO)
```

---

### 10.7 Nhận xét handover

Handover model có nhiều khái niệm đúng màu telecom:

- A3 event;
- target threshold;
- hysteresis;
- TTT;
- source/target power;
- RSRP/SINR;
- load penalty.

Nhưng vẫn có nhiều điểm heuristic:

- TTT gần như mất ý nghĩa vì timestep 1s;
- RSRP/SINR dùng để quyết định handover là measurement trước action;
- CPU/PRB target cũng là giá trị trước action;
- hoTimer có thể bị reset bởi neighbor khác do duyệt tuần tự;
- target cell không có active/inactive thật.

---

## 11. Mô hình năng lượng

### 11.1 Chuyển action thành txPower

Agent trả:

```text
PowerRatio ∈ [0, 1]
```

Bộ mô phỏng chuyển thành:

```text
TxPower = MinTxPower + PowerRatio * (MaxTxPower - MinTxPower)
```

Không có action cell sleep/off.

---

### 11.2 Công suất tiêu thụ từng cell

Base energy:

```text
BaseEnergy = BasePower
```

TxPower đổi từ dBm sang Watt:

```text
TxPowerConsumption = 10^((TxPower - 30) / 10)
```

Phần tiêu thụ theo UE:

```text
PerUEEnergy = 15 * NumConnectedUE
```

Phần tiêu thụ theo load:

```text
LoadEnergy = 200 * LoadRatio
```

Tổng công suất cell:

```text
P_cell =
BasePower
+ 10^((TxPower - 30) / 10)
+ 15N_UE
+ 200LoadRatio
```

Đơn vị: Watt.

---

### 11.3 Công suất toàn mạng

```text
P_network = sum(P_cell)
```

---

### 11.4 Năng lượng từng timestep

```text
TimeHours = TimeStep / 3600
```

```text
EnergyStep_kWh = (P_network / 1000) * (TimeStep / 3600)
```

Năng lượng tích lũy:

```text
E_total = sum(EnergyStep_kWh)
```

---

### 11.5 Điểm quan trọng của mô hình năng lượng

1. `idlePower` được đọc từ JSON nhưng không được dùng.
2. Không có cell off/sleep/idle thật.
3. `activeCells` luôn bằng tổng số cell.
4. Cell không có UE vẫn tiêu thụ ít nhất:

```text
BasePower + 10^((TxPower - 30) / 10)
```

5. Base power chiếm phần lớn tổng năng lượng.
6. Action tại timestep `t` ảnh hưởng năng lượng từ timestep `t+1`.
7. `systemBandwidth`, antenna height, azimuth và cell radius không tham gia energy model.
8. `metrics.totalEnergy` có lúc mang nghĩa công suất tức thời W, có lúc bị ghi đè thành năng lượng tích lũy kWh.

---

## 12. Reward

Reward được Python agent tự tính từ `state` và `next_state`. Bộ mô phỏng không truyền
một reward riêng vào agent.

### 12.1 Công thức reward được viết trong source

```text
energyReward       = (prevEnergy - currentEnergy) * 0.1
dropPenalty        = max(0, currentDropRate - 5) * -10
latencyPenalty     = max(0, (currentLatency - 50) / 10) * -8
connectionReward   = (currentConnectedUEs - prevConnectedUEs) * 0.5
dropImprovement    = (prevDropRate - currentDropRate) * 2
latencyImprovement = (prevLatency - currentLatency) * 0.1

reward = clip(
    energyReward
    + dropPenalty
    + latencyPenalty
    + connectionReward
    + dropImprovement
    + latencyImprovement,
    -100,
    50
)
```

`action` được truyền vào `calculate_reward`, nhưng không được dùng trực tiếp.

### 12.2 Reward đang đọc sai state

State vector bắt đầu bằng 17 simulation features, sau đó mới tới network features.
Phần thưởng hiện đọc:

| Đại lượng muốn đọc | Index đang đọc | Giá trị thực tế tại index đó |
|---|---:|---|
| Energy | 17 | `totalEnergy` tức thời, đúng |
| Connected UEs | 5 | `carrierFrequency` |
| Drop rate | 11 | `dropCallThreshold` |
| Latency | 12 | `latencyThreshold` |

Vì các giá trị scenario-level gần như cố định, reward thực tế chủ yếu trở thành:

```text
reward ≈ 0.1 * (prevInstantaneousPower - currentInstantaneousPower)
```

Riêng scenario có `latencyThreshold = 100`, reward nhận penalty cố định:

```text
latencyPenalty = ((100 - 50) / 10) * -8 = -40
```

### 12.3 Các vấn đề reward/training khác

- Reward dùng tổng công suất tức thời W, không phải năng lượng tích lũy kWh.
- Reward chỉ phạt drop từ 5%, trong khi KPI scenario có thể yêu cầu 1%.
- `done` bị MATLAB interface ép thành `false`, kể cả transition cuối.
- Reward component dùng `print()`, chỉ ra console, không vào `rl_agent.log`.
- Reward PPO và scoring benchmark là hai hệ thống độc lập.

Do đó agent có thể học reward tốt nhưng vẫn fail KPI hoặc học sai mục tiêu.

---

## 13. KPI và scoring

### 13.1 Công thức latency

Với từng cell:

```text
loadRatio  = min(1, currentLoad / maxCapacity)
powerRatio = (txPower - minTxPower) / (maxTxPower - minTxPower)
numUEs     = số UE đang kết nối vào cell

baseLatency = 10
loadLatency = loadRatio * 25
ueLatency   = min(15, numUEs * 0.8)
```

Đặt:

```text
Q = minTxPower + (maxTxPower - minTxPower) / 4
H = minTxPower + (maxTxPower - minTxPower) / 2
```

Power latency penalty:

```text
txPower <= Q:
    powerLatencyPenalty = (maxTxPower - Q + 1) * 15

Q < txPower <= H:
    powerLatencyPenalty = (maxTxPower - H + 1) * 8

txPower > H:
    powerLatencyPenalty = (1 - powerRatio) * 3
```

Latency cell:

```text
cell.avgLatency =
    10
    + loadRatio * 25
    + min(15, numUEs * 0.8)
    + powerLatencyPenalty
```

Latency toàn mạng là trung bình không trọng số trên tất cả cell:

```text
avgLatency = sum(cell.avgLatency) / totalCells
```

Cell không có UE vẫn tham gia trung bình. Trường `UE.qosLatency` được khởi tạo nhưng
không bao giờ được cập nhật hoặc sử dụng.

Thứ tự trong mỗi timestep cũng quan trọng:

- latency được tính sau khi xử lý drop và cập nhật lại resource usage;
- latency được tính trước khi RL agent chọn action mới;
- thay đổi `txPower` ở timestep hiện tại chỉ tác động lên latency từ timestep kế tiếp;
- do lấy trung bình không trọng số, cell rỗng vẫn đóng góp base latency và power penalty.

### 13.2 Xác suất drop và drop rate

Bộ mô phỏng có hai khái niệm khác nhau:

- `dropProb`: xác suất một UE active bị drop trong timestep hiện tại.
- `dropRate`: tỷ lệ drop của cell dùng để kiểm tra KPI.

Xác suất drop bắt đầu từ:

```text
dropProb = 0.001
```

Đặt:

```text
Q = minTxPower + (maxTxPower - minTxPower) / 4
H = minTxPower + (maxTxPower - minTxPower) / 2
```

Power penalty:

```text
txPower <= Q:
    dropProb += (maxTxPower - Q + 1) * 0.08

Q < txPower <= H:
    dropProb += (maxTxPower - H + 1) * 0.03
```

SINR penalty:

```text
SINR < -10: dropProb += 0.15 + abs(SINR + 10) * 0.02
SINR < -5:  dropProb += 0.08 + abs(SINR + 5) * 0.015
SINR < 0:   dropProb += 0.04
SINR < 5:   dropProb += 0.01
```

RSRP penalty:

```text
RSRP < -120: dropProb += 0.12 + abs(RSRP + 120) * 0.01
RSRP < -115: dropProb += 0.06 + abs(RSRP + 115) * 0.008
RSRP < -110: dropProb += 0.03
```

CPU/PRB penalty:

```text
CPU > 95: dropProb += (CPU - 95) * 0.015
CPU > 90: dropProb += (CPU - 90) * 0.01

PRB > 95: dropProb += (PRB - 95) * 0.012
PRB > 90: dropProb += (PRB - 90) * 0.008
```

Do CPU và PRB bị cap tại 95, hai nhánh `> 95` không thể xảy ra.

Load penalty:

```text
loadRatio > 0.98: dropProb += (loadRatio - 0.98) * 1.0
loadRatio > 0.95: dropProb += (loadRatio - 0.95) * 0.6
loadRatio > 0.90: dropProb += (loadRatio - 0.90) * 0.2
```

Nếu `RSRP < -110` hoặc `SINR < -5`, simulator cộng thêm:

```text
dropProb += 0.25
```

Xác suất cuối bị cap:

```text
actualDropProbability = min(0.45, dropProb)
```

UE chỉ được kiểm tra drop nếu đang kết nối và `sessionActive = true`.

Mỗi timestep, với từng cell:

```text
totalConnectionTime += numConnectedUEs
actualDropRate = actualDropCount / totalConnectionTime * 100
```

Theoretical drop rate:

```text
theoreticalDropRate =
    min(25, 0.1 + powerDropPenalty + congestionFactor + signalFactor)
```

Drop rate dùng để chấm:

```text
totalConnectionTime <= 10:
    cell.dropRate = theoreticalDropRate

totalConnectionTime > 10:
    cell.dropRate = actualDropRate
```

Network drop rate:

```text
avgDropRate = sum(cell.dropRate) / totalCells
```

Các trường hợp disconnect timeout, mất serving measurement, handover thất bại hoặc
serving cell không tồn tại không tăng `cell.actualDropCount`. Vì vậy KPI drop rate
không phản ánh toàn bộ số lần UE mất kết nối.

Chi tiết về thời điểm và cách tổng hợp:

- `updateUEDropEvents` chạy trước `updateCellResourceUsage`;
- xác suất drop dùng traffic/current load, RSRP và SINR hiện tại, nhưng CPU/PRB từ timestep trước;
- sau khi loại UE bị drop, resource usage mới được tính lại;
- `totalConnectionTime += numConnectedUEs` là số UE-timestep exposure, không phải số call/session;
- khi `totalConnectionTime > 1000`, numerator và denominator được nhân `0.9` rồi làm tròn xuống, tạo lịch sử có decay;
- network `avgDropRate` là trung bình không trọng số trên tất cả cell;
- giai đoạn `totalConnectionTime <= 10` dùng theoretical rate; violation sớm vẫn bị cộng vĩnh viễn.

### 13.3 Vi phạm KPI và cách chấm

KPI chính:

```text
Drop Rate
Latency
CPU Usage
PRB Usage
```

Mỗi 10 timestep và thêm một lần cuối simulation, hệ thống cộng violation:

```text
avgDropRate > dropCallThreshold:       +1
avgLatency > latencyThreshold:         +1
mỗi cell CPU > cpuThreshold:           +1
mỗi cell PRB > prbThreshold:           +1
maxCPU == 0:                           +1
maxPRB == 0:                           +1
```

Output của từng scenario:

```text
kpiViolations > 0:
    energies_output = 0

kpiViolations == 0:
    energies_output = finalEnergyConsumption_kWh
```

Không tìm thấy công thức tổng điểm, energy-saving ratio, baseline comparison,
normalization hay ranking giữa các scenario trong source được cung cấp.

`energies.txt` chỉ chứa một số thực sáu chữ số thập phân trên mỗi dòng, theo thứ tự
các JSON trong folder `scenarios`.

Do CPU/PRB bị cap tại 95, threshold bằng 95 và check bằng `>`, Dense Urban và
High Speed không thể vi phạm CPU/PRB.

### 13.4 Định dạng log

Các file simulator dùng timestamp tên file dạng:

```text
YYYYMMDD_HHMMSS
```

Agent log:

```text
[time.000] Step current/total: RL Agent: Adjusting cell ID power from OLD to NEW dBm
[time.000] Step current/total: RL Agent: Setting cell ID to minimum power (POWER dBm)
```

UE log:

```text
[time.000] Drop Event: UE ID dropped from Cell ID (Total drops: COUNT)
[time.000] Step TIMESTEP/SIMTIME: UE ID disconnected from cell ID (RSRP: VALUE dBm)
```

Handover log:

```text
TIMESTAMP: ..., UE_ID: ..., CELL_SOURCE_ID: ..., CELL_TARGET_ID: ...,
RSRP_SOURCE: ..., RSRP_TARGET: ..., RSRQ_SOURCE: ..., RSRQ_TARGET: ...,
SINR_SOURCE: ..., SINR_TARGET: ..., TIME_TO_TRIGGER: ..., A3_OFFSET: ..., HOF: ...
```

`HOF` thực tế lưu `hoSuccess`: `1` là thành công, `0` là thất bại.

Energy-saving log:

```text
Simulation started: ...
[time.000] Step current/total: Total Energy: ... kWh,
Total Current Power: ... kW, Drop Rate: ...%%
```

Energy records bị nối thành một dòng dài do message không có newline và drop rate
hiển thị `%%`. File này không log latency, CPU, PRB hoặc KPI violations.

Python PPO log:

```text
YYYY-MM-DD HH:MM:SS,mmm - PPOAgent - LEVEL - message
```

`cellLogFile` được khai báo nhưng không có code ghi cell log.

### 13.5 `calculateScore` và `checkKPI` thực tế

Không có function tên `calculateScore`, `calculate_score` hoặc `checkKPI` trong
source được cung cấp. Hai logic này được viết inline.

#### Logic tương đương `calculateScore`

Trong `runBenchmarkSuite.m`:

```text
energies_output[i] = 0
chạy scenario

if simResults.kpiViolations > 0:
    energies_output[i] = 0
else:
    energies_output[i] = simResults.finalEnergyConsumption

nếu scenario phát sinh exception:
    giữ output = 0
```

Mỗi output được ghi vào `energies.txt` bằng format `%.6f`.

Source hiện tại không có công thức score tổng hợp, ranking, baseline normalization,
energy-saving ratio hoặc phép cộng score giữa các scenario. Scenario có ít nhất
một KPI violation hoặc bị lỗi xuất `0`; scenario pass KPI xuất trực tiếp cumulative
energy consumption đơn vị kWh. Nếu hệ thống chấm còn biến đổi energy thành điểm,
bước đó nằm ngoài source được cung cấp.

#### Logic tương đương `checkKPI`

Trong `computeEnergySavingMetrics`, `metrics.kpiViolations` cục bộ chỉ đếm:

```text
avgDropRate > dropCallThreshold: +1
avgLatency > latencyThreshold:   +1
```

Trong `runLoop`, mỗi 10 timestep và thêm một lần ở trạng thái cuối:

```text
avgDropRate > dropCallThreshold: +1
avgLatency > latencyThreshold:   +1
mỗi cell CPU > cpuThreshold:     +1
mỗi cell PRB > prbThreshold:     +1
maxCpuUsage == 0:                +1
maxPrbUsage == 0:                +1
```

Violation được cộng dồn và không được xóa nếu KPI phục hồi. Cùng một điều kiện có
thể bị tính nhiều lần, kể cả thêm một lần tại final check. Benchmark cuối cùng chỉ
kiểm tra `simResults.kpiViolations > 0`.

### 13.6 `computeEnergySavingMetrics` đầy đủ

Function thực tế là:

```matlab
computeEnergySavingMetrics(ues, cells, simParams)
```

Không có function tên chính xác `energySavingMetrics`.

Với mỗi cell, function tích lũy:

```text
cpuViolations += 1 nếu cpuUsage > cpuThreshold
prbViolations += 1 nếu prbUsage > prbThreshold
maxCpuUsage = max(maxCpuUsage, cpuUsage)
maxPrbUsage = max(maxPrbUsage, prbUsage)
totalEnergy += energyConsumption
activeCells += 1
totalDropRate += dropRate
totalLatency += avgLatency
totalTraffic += currentLoad
```

Sau đó function đếm UE có `servingCell` hợp lệ và trả về:

```text
avgDropRate     = totalDropRate / activeCells
avgLatency      = totalLatency / activeCells
connectionRate  = connectedUEs / numberOfUEs * 100

totalEnergy, activeCells, avgDropRate, avgLatency, totalTraffic,
connectedUEs, connectionRate, cpuViolations, prbViolations,
maxCpuUsage, maxPrbUsage, kpiViolations
```

Các điểm dễ gây hiểu nhầm:

- `activeCells` tăng cho mọi cell, không kiểm tra active/sleep, nên luôn bằng tổng số cell;
- ngay trong function, `totalEnergy` là tổng `cell.energyConsumption`, tức instantaneous power đơn vị W;
- trong `runLoop`, field `totalEnergy` sau đó bị overwrite bằng cumulative energy đơn vị kWh;
- `runLoop` thêm `instantaneousPower` để lưu tổng power hiện tại;
- khi dùng bởi `createRLState`, `totalEnergy` vẫn mang nghĩa instantaneous power đơn vị W;
- cùng tên field `totalEnergy` có hai nghĩa và hai đơn vị tùy call site;
- `metrics.kpiViolations` nội bộ chỉ gồm drop và latency, khác tổng violation trong `runLoop`.

### 13.7 RNG, seed và khả năng tái lập

#### Seed mặc định

- `main_run_scenarios.m` gán seed `42` cho mọi scenario;
- `runBenchmarkSuite.m` dùng `42` nếu scenario thiếu seed;
- `runSimulationWithAnimation.m` dùng seed `42`;
- `run5GSimulation.m` mặc định seed `42`, sau đó gọi `rng(seed, 'twister')`.

MATLAB simulation dùng Twister/MT19937.

#### Các random stream cục bộ

| Thành phần | Seed |
|---|---|
| Layout | `seed + 1000` |
| Khởi tạo UE | `seed + 2000` |
| RNG gốc lưu trên từng UE | `seed + ueId * 100` |
| Mobility từng UE/timestep | `ue.rngS + floor(currentTime * 1000)` |
| Path loss | `seed + 5000 + ueId + floor(currentTime * 100)` |
| Signal measurement noise | `seed + 6000 + ueId + cellId + floor(currentTime * 100)` |
| Handover success | `seed + ueId + targetCellId + floor(currentTime)` |

Các function dùng stream cục bộ thường lưu rồi restore global RNG. Vì seed phụ
thuộc UE/time/cell, phần lớn radio và mobility có thể tái lập mà ít phụ thuộc số
lần gọi random trước đó.

Hai chi tiết quan trọng:

- path-loss seed không chứa `cellId`, nên tại cùng UE và thời điểm, các cell dùng cùng LOS random draw và shadow-fading random sample;
- handover-success seed không chứa source cell, nên cùng UE, target cell và giây mô phỏng nhận cùng random draw.

#### Các random call dùng global RNG

- `updateTrafficGeneration`: `poissrnd`;
- `updateUEDropEvents`: `rand`.

Hai luồng này bắt đầu từ global seed của `run5GSimulation`, nhưng sequence phụ thuộc
số lượng và thứ tự call. Policy làm thay đổi connectivity/session/drop condition
có thể làm thay đổi sequence random về sau.

#### Giới hạn reproducibility của RL/Python

Không tìm thấy chỗ seed Python, NumPy hoặc PyTorch trong `rl_agent.py`. Khi
`training_mode = true`, toàn bộ pipeline không bảo đảm tái lập chỉ bằng MATLAB seed
`42`, vì:

- actor/critic weight initialization và sampled action dùng PyTorch RNG;
- PPO shuffle dùng `torch.randperm`;
- `TransitionBuffer.sample` dùng NumPy RNG, dù luồng train hiện tại chủ yếu dùng `get_all`.

Timestamp trong log dùng wall-clock time nên không tái lập, dù không làm thay đổi
simulation behavior.

Ngoài ra, `updateUEMobility.m` nhận tham số `simParams`, nhưng `runLoop` gọi function
này với 4 tham số. Vì vậy nhánh enforce scenario boundary dựa trên `simParams`
không chạy. Tham số `seed` truyền vào mobility cũng không được dùng trực tiếp;
function dùng `ue.rngS`.

---

## 14. Những điểm có thể exploit hoặc cần chú ý

### 14.1 Khả năng khai thác cap CPU/PRB

Nếu threshold = 95 và CPU/PRB bị cap ở 95, check `>`:

```text
95 > 95 = false
```

=> Không vi phạm.

Điều này làm CPU/PRB constraint yếu đi mạnh.

---

### 14.2 RSRQ gần như vô nghĩa

Vì RSRQ gần như luôn bị clamp về -3 dB, agent không nên phụ thuộc nhiều vào RSRQ.

---

### 14.3 SINR phụ thuộc RSRP

SINR gần như là biến đổi của RSRP.
Không nên xem RSRP và SINR là hai nguồn thông tin độc lập hoàn toàn.

---

### 14.4 Ảnh hưởng chi phối của base power

Vì base power rất lớn, giảm TxPower không làm giảm quá nhiều tổng năng lượng.

Điều này giới hạn trần energy saving.

---

### 14.5 Độ trễ action

Hành động tại `t` ảnh hưởng từ `t+1`.

Agent/training logic cần tính tới độ trễ này.

---

### 14.6 TxPower quá thấp dễ gây drop/handover fail

Khi gần min power:

- RSRP bị penalty;
- SINR bị penalty;
- handover success probability bị giảm;
- reconnect/disconnect dễ xấu đi.

Vì vậy policy luôn chọn powerRatio = 0 có thể tiết kiệm điện ngắn hạn nhưng rủi ro drop cao.

---

### 14.7 Rural là scenario khó đặc biệt

Rural có:

- nhiều cell;
- base power cao;
- threshold CPU/PRB = 90;
- coverage rộng;
- mobility cao hơn.

Nó có thể là scenario làm lộ weakness của policy.

---

## 15. Đánh giá độ “cao” của simulator

### So với đồ án sinh viên

Rất cao.

Vì có:

- scenario engine;
- UE mobility;
- traffic;
- RSRP/RSRQ/SINR;
- reconnect/disconnect;
- handover;
- CPU/PRB;
- energy;
- KPI;
- visualization;
- Docker;
- RL interface.

### So với kỹ sư mới vào telecom

Khá tốt.

Vì mô phỏng được nhiều khái niệm RAN quan trọng dưới dạng dễ chạy.

### So với simulator nghiên cứu hoặc công nghiệp

Còn đơn giản hóa mạnh.

Vì thiếu:

- interference thật;
- noise power thật;
- CQI;
- MCS;
- BLER;
- scheduler;
- beamforming;
- carrier shutdown;
- sector shutdown;
- cell sleep/off thật;
- traffic class;
- QoS class;
- topology/traffic calibration thật.

Kết luận:

```text
Đây là simulator tốt cho challenge/education,
nhưng không phải simulator RAN production-grade.
```

---

## 16. Điều thực sự đáng học từ họ

### 16.1 Thiết kế environment quan trọng hơn thuật toán

RL agent chỉ là một phần.
Giá trị lớn nằm ở environment:

```text
state
action
reward
transition
KPI
scenario
logs
visualization
```

---

### 16.2 Domain knowledge được encode vào simulator

Dù công thức heuristic, nó vẫn encode nhiều khái niệm telecom:

- path loss;
- LOS/NLOS;
- RSRP;
- SINR;
- A3 handover;
- resource usage;
- energy model;
- KPI violation.

---

### 16.3 Hard constraint khác reward

Bài toán vận hành mạng không chỉ maximize reward.

Nó là:

```text
maximize energy saving
subject to QoS constraints
```

Nếu reward không khớp constraint, agent có thể học sai mục tiêu.

---

### 16.4 Challenge simulator ưu tiên tốc độ hơn độ chính xác tuyệt đối

Một simulator dùng cho thi RL cần:

- đủ giống thật;
- chạy nhanh;
- dễ đóng gói;
- dễ chấm;
- deterministic/controllable vừa đủ;
- không quá nặng như simulator RAN thật.

Viettel có vẻ chọn đúng trade-off này.

---

## 17. Kết luận các điểm từng bỏ ngỏ

Sau khi đối chiếu source, tài liệu hướng dẫn, entrypoint và log có sẵn, không còn
câu hỏi nội bộ nào trong package chưa được truy vết. Hai giới hạn còn lại là thông
tin không tồn tại trong package, không phải logic source chưa được đọc.

### 17.1 Ranh giới scoring bên ngoài package

Source và tài liệu `docs/thiSinh.md` chỉ xác nhận:

```text
có bất kỳ KPI violation nào: scenario được 0 điểm
không có KPI violation: energies.txt nhận finalEnergyConsumption
```

Không có công thức chuyển kWh thành điểm, baseline comparison, ranking hoặc tổng
điểm trong source, executable wrapper, Docker config hay tài liệu được cung cấp.
Vì vậy có thể kết luận chắc chắn rằng mọi phép chuyển đổi tiếp theo, nếu cuộc thi
có dùng, thuộc evaluator bên ngoài package và không thể suy ra từ dữ liệu hiện có.

### 17.2 Chế độ training/evaluation thực tế

`RLAgent` khởi tạo với:

```python
self.training_mode = True
```

Không có call site nào trong package gọi `setTrainingMode(false)` hoặc
`set_training_mode(false)`. Do đó khi chạy bằng `main_run_scenarios` hoặc
`runSimulationWithAnimation` được cung cấp:

- action được sample từ Normal distribution, không dùng deterministic mean;
- transition được thêm vào buffer;
- agent có thể train ở cuối scenario nếu buffer có ít nhất 64 transition;
- mỗi scenario tạo một `ESAgent` mới, nên model vừa train bị bỏ khi scenario kết thúc và không tiếp tục học xuyên benchmark suite;
- không có model nào được tự động load hoặc save;
- Python/NumPy/PyTorch không được seed.

Evaluator ngoài package vẫn có thể thay đổi các hành vi này, nhưng package không
chứa code hoặc cấu hình để xác định evaluator đó.

### 17.3 Giới hạn action và clipping

Cách xử lý action đã được kết luận đầy đủ ở phần 6.1:

- giá trị hữu hạn ngoài `[0, 1]` bị clamp;
- `Inf` bị clamp;
- `NaN` có thể lan vào simulator;
- sai length hoặc exception làm timestep điều khiển đó thành no-op.

### 17.4 State ban đầu và warm-up

Không có warm-up period riêng.

UE được khởi tạo với:

```text
servingCell = NaN
connectionTimer = 0
sessionActive = false
trafficDemand = 0
```

Ngay timestep 1, simulator chạy mobility, traffic, signal measurement rồi mới xử
lý reconnect. UE có best cell sẽ chỉ được đặt `connectionTimer = 2`, chưa kết nối.
Với `timeStep = 1`, kết nối sớm nhất xảy ra ở timestep 3:

```text
t=1: connectionTimer 0 -> 2
t=2: connectionTimer 2 -> 1
t=3: connectionTimer 1 -> 0, kết nối
```

Traffic của timestep 3 vẫn đã được sinh trước reconnect, nên UE vừa kết nối chỉ bắt
đầu có traffic từ timestep 4. Tuy vậy RL action chạy ngay từ timestep 1 và KPI được
kiểm tra lần đầu ở timestep 10. Không có logic bỏ qua giai đoạn khởi động.

### 17.5 Phân tích định lượng các log có sẵn

Ba run hoàn chỉnh đều dài 500 timestep và có 50 energy record:

| Timestamp run | Final energy | Final power | Final drop | Power range | Drop range |
|---|---:|---:|---:|---:|---:|
| `20251026_084328` | 3.452 kWh | 24.5 kW | 1.53% | 24.3-25.5 kW | 1.27-5.40% |
| `20251026_084706` | 2.782 kWh | 18.0 kW | 2.38% | 17.1-21.4 kW | 2.23-7.50% |
| `20251026_084928` | 9.738 kWh | 70.0 kW | 2.17% | 69.7-70.7 kW | 1.81-8.20% |

Handover:

| Timestamp run | Events | Success | Failure | Success rate |
|---|---:|---:|---:|---:|
| `20251026_084328` | 2,627 | 2,255 | 372 | 85.84% |
| `20251026_084706` | 7,830 | 6,651 | 1,179 | 84.94% |
| `20251026_084928` | 103 | 84 | 19 | 81.55% |

UE drop-event log lần lượt có `2,110`, `2,874` và `735` event. Không có disconnect
timeout record trong ba UE log hoàn chỉnh.

Run `20251026_085305` bị dừng gần đầu: energy log chỉ có dòng start, không có
handover log, UE log có 7 drop event và agent log có 82 dòng.

Các log không đủ để tính tương quan chính xác theo cell giữa action và KPI vì:

- energy log chỉ có metric toàn mạng mỗi 10 timestep;
- agent log có action theo cell nhưng không có CPU/PRB/signal/drop-rate cùng cell;
- UE/handover log chỉ ghi khi event xảy ra;
- không có cell log dù `cellLogFile` đã được khai báo.

---

## 18. Chiến lược agent có thể hợp lý trong environment này

Do environment là heuristic, policy tốt không nhất thiết cần PPO phức tạp.

Một heuristic mạnh có thể là:

### 18.1 Baseline rule-based an toàn

Giữ powerRatio trung bình/cao cho cell có:

```text
numConnectedUEs cao
loadRatio cao
avgRSRP thấp
avgSINR thấp
handover/drop risk cao
```

Giảm powerRatio cho cell có:

```text
numConnectedUEs thấp
loadRatio thấp
avgRSRP dư cao
avgSINR dư cao
```

---

### 18.2 Không giảm quá sát min power

Vì gần min power bị penalty trực tiếp vào:

- RSRP;
- SINR;
- handover success.

Nên powerRatio quá thấp có thể hại QoS nhiều hơn lợi energy.

---

### 18.3 Ưu tiên giữ coverage hơn giảm energy cực đoan

Vì base power chiếm phần lớn, giảm TxPower quá mạnh không tiết kiệm được quá nhiều, nhưng có thể gây drop.

---

### 18.4 Policy nhận biết scenario

Vì state chứa scenario-level features, agent có thể học policy khác nhau cho:

- Indoor;
- Dense Urban;
- Rural;
- High Speed.

---

### 18.5 Rural cần conservative hơn

Rural nhiều cell, coverage rộng, threshold thấp hơn.
Không nên áp dụng cùng mức giảm công suất như Dense Urban.

---

## 19. Kết luận cuối

Bộ simulator này không phải bí quyết mạng thật của Viettel.

Nó là một challenge environment được thiết kế để:

```text
biến bài toán tiết kiệm năng lượng RAN
thành một bài toán RL có thể chạy, train, visualize và chấm điểm.
```

Giá trị lớn nhất không nằm ở công thức vật lý, vì nhiều công thức đã được giản lược mạnh.

Giá trị lớn nhất nằm ở:

```text
kiến trúc hệ thống
+
state/action interface
+
scenario design
+
KPI hard constraint
+
visualization/logging
+
cách đóng gói bằng Docker + MATLAB Runtime
```

Bài học quan trọng nhất:

> Đọc tài liệu mô tả chưa đủ.
> Nhìn thấy state cũng chưa đủ.
> Muốn hiểu simulator thật sự, phải đọc công thức sinh state, timing của action, reward, KPI và scoring.

Sau khi bóc source, có thể xem simulator này là:

```text
Educational / Competition-grade RAN Energy Optimization Environment
```

chứ không phải:

```text
Production-grade Viettel RAN Digital Twin
```
