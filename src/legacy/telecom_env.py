import gymnasium as gym
from gymnasium import spaces
import numpy as np
import json

class TelecomEnv(gym.Env):
    """Môi trường giả lập mạng viễn thông chuẩn Gymnasium.
    Kịch bản: Indoor Hotspot (theo tài liệu toán học quy định).
    """
    def __init__(self, scenario_file):
        super(TelecomEnv, self).__init__()
        # 1. Đọc file kịch bản (ví dụ: indoor_hotspot.json)
        with open(scenario_file, 'r') as f:
            self.config = json.load(f)
            
        self.num_cells = self.config.get('numSites', 1) * self.config.get('numSectors', 12)
        self.num_ues = self.config.get('numUEs', 100) # Giả sử có một số lượng UE nhất định
        self.L = self.config.get('L', 120)  # Chiều dài tòa nhà (m)
        self.W = self.config.get('W', 50)   # Chiều rộng tòa nhà (m)
        
        # 1.1 Khởi tạo các hằng số vật lý (Công thức 16)
        Kb = 1.38064852e-23  # Hằng số Boltzmann (J/K)
        T = 290  # Nhiệt độ môi trường (K)
        self.B = 200e6  # Băng thông (Hz)
        NF = 9  # Hệ số nhiễu thiết bị (dB)
        
        # Tính N0 tính bằng dBm
        self.N0_dBm = 10 * np.log10(Kb * T * 1000) + 10 * np.log10(self.B) + NF  # Khoảng -82 dBm
        # Chuyển đổi nhiễu nền N0 sang mW
        self.N0_mW = 10 ** (self.N0_dBm / 10.0)
        
        # 2. Định nghĩa Không gian hành động (Action Space)
        # Giá trị từ 0.0 đến 1.0 cho mỗi Cell
        self.action_space = spaces.Box(low=0.0, high=1.0, shape=(self.num_cells,), dtype=np.float32)
        
        # 3. Định nghĩa Không gian trạng thái (State Space)
        # Dựa trên công thức (28): [PRB_t, RSRP_avg_t, UE_Count_t, p_eff_{t-1}] -> kích thước 4 * num_cells
        self.state_dim = 4 * self.num_cells
        
        # Thiết lập low và high cụ thể để tránh lỗi dải giá trị
        low_bound = np.concatenate([
            np.zeros(self.num_cells),         # PRB: 0
            np.full(self.num_cells, -140.0),  # RSRP: -140
            np.zeros(self.num_cells),         # UE_Count: 0
            np.zeros(self.num_cells)          # peff_prev: 0
        ]).astype(np.float32)
        
        high_bound = np.concatenate([
            np.ones(self.num_cells),          # PRB: 1.0
            np.zeros(self.num_cells),         # RSRP: 0
            np.full(self.num_cells, 1000.0),  # UE_Count: 1000
            np.ones(self.num_cells)           # peff_prev: 1.0
        ]).astype(np.float32)
        
        self.observation_space = spaces.Box(low=low_bound, high=high_bound, dtype=np.float32)
        
        # Khởi tạo các mảng nhớ trạng thái cho t-1
        self.peff_prev = np.zeros(self.num_cells)
        # Vị trí BS giả định (trong thực tế sẽ đọc từ config)
        self.bs_positions = np.random.uniform(0, min(self.L, self.W), size=(self.num_cells, 2))

    def reset(self, seed=None, options=None):
        """Khởi tạo lại môi trường khi bắt đầu một Episode mới"""
        super().reset(seed=seed)
        
        # Khởi tạo vị trí UEs ngẫu nhiên trong tòa nhà
        self.ue_positions = np.zeros((self.num_ues, 2))
        self.ue_positions[:, 0] = np.random.uniform(0, self.L, self.num_ues)
        self.ue_positions[:, 1] = np.random.uniform(0, self.W, self.num_ues)
        
        self.peff_prev = np.zeros(self.num_cells)
        
        # Bơm "Tín hiệu rác" cho trạng thái ban đầu: khởi tạo RSRP_avg bằng -120 
        self.current_state = np.concatenate([
            np.zeros(self.num_cells),          # PRB_usage = 0
            np.full(self.num_cells, -120.0),   # RSRP_avg = -120 để Agent biết sợ
            np.zeros(self.num_cells),          # UE_Count = 0
            np.zeros(self.num_cells)           # peff_prev = 0
        ]).astype(np.float32)
        # Khởi tạo trạng thái ban đầu (Zero)
        self.current_state = np.zeros(self.state_dim, dtype=np.float32)
        
        self.current_step = 0 # <--- Bổ sung dòng này
        
        return self.current_state, {}

    def step(self, action):
        """
        Dây chuyền hoạt động chính của mô phỏng mạng viễn thông.
        Luồng dữ liệu được chia nhỏ thành các bước rõ ràng.
        """
        # Bước 2.1: Cập nhật Môi trường (1.9 Mobility)
        self._update_mobility()
        
        # Bước 2.2: Xử lý Hành động & Tính Điện (1.1 Action & 1.3 Energy)
        peff, E_saved = self._calculate_energy(action)
        
        # Bước 2.3: Tính toán Vô tuyến (1.2 Radio & 1.10 Fast Fading)
        # Tính ma trận P_mW lưu mức công suất thu (mW) của từng UE với từng Cell
        P_mW, RSRP_dBm = self._calculate_radio_metrics(peff)
        
        # Bước 2.4: Phân bổ Tài nguyên & Tính Nhiễu (1.7 Association & 1.2 SINR)
        # s_j: Mảng chứa index của BS phục vụ cho mỗi UE
        # SINR_j: Mảng SINR hiện tại của từng UE
        # UE_Count: Số lượng UE dùng mỗi BS
        s_j, SINR_linear, UE_Count = self._allocate_resources(P_mW)
        
        # Bước 2.5: Đánh giá Chất lượng mạng (1.4 QoS & 1.11 Drop Rate)
        # Tính PRB usage, Latency, DropRate dựa vào SINR và số UE truy cập
        PRB_usage, Latency, DropRate = self._evaluate_qos(s_j, SINR_linear, UE_Count)
        
        # Bước 2.6: Chốt Thưởng & Trạng thái mới (1.5 Reward & 1.12 State)
        next_state, reward = self._calculate_reward_and_state(E_saved, Latency, DropRate, PRB_usage, RSRP_dBm, UE_Count, s_j, peff)
        self.current_state = next_state
        
        # Bổ sung logic hết giờ (100 bước / 1 Episode)
        self.current_step += 1
        terminated = False 
        truncated = self.current_step >= 100
        
        total_power = np.sum(15 + peff * (50 - 15)) 

        # Đóng gói dữ liệu vào info
        info = {
            'total_power': total_power,
            'latency': Latency,
            'drop_rate': DropRate
        }

        return next_state, reward, terminated, truncated, info
    
    # ==========================
    # CÁC HÀM PHỤ TRỢ (HELPERS)
    # ==========================
    
    def _update_mobility(self):
        """Bước 2.1: Cập nhật tọa độ (x,y) mới cho các UEs dùng mô hình Random Walk (Công thức 24, 25)."""
        v_j = 0.83  # 3 km/h tương đương 0.83 m/s
        theta_j = np.random.uniform(0, 2 * np.pi, self.num_ues)
        delta_t = 1.0
        
        self.ue_positions[:, 0] += v_j * np.cos(theta_j) * delta_t
        self.ue_positions[:, 1] += v_j * np.sin(theta_j) * delta_t
        
        # Boundary: Giới hạn người dùng trong phạm vi tòa nhà
        self.ue_positions[:, 0] = np.clip(self.ue_positions[:, 0], 0, self.L)
        self.ue_positions[:, 1] = np.clip(self.ue_positions[:, 1], 0, self.W)

    def _calculate_energy(self, action):
        """Bước 2.2: Tính Deadzone (Công thức 1) và Năng lượng (Công thức 7, 8)."""
        # Công thức 1: Deadzone
        peff = np.where(action <= 0.05, 0.0, (action - 0.05) / 0.95)
        
        # Công thức 7: Công suất tiêu thụ của trạm i (Watt)
        # Nếu peff = 0 => 15W, nếu > 0 => 15 + peff * (50 - 15)
        P_total_i = 15 + peff * (50 - 15)
        # Note: Dù là Idle, ta vẫn dùng 15W nhưng đã được tính ngầm ở cụm peff*0=0
        
        # Công thức 8: Tổng năng lượng tiết kiệm (giả sử tối đa 50W/cell)
        E_saved = (50 * self.num_cells) - np.sum(P_total_i)
        
        return peff, E_saved

    def _calculate_radio_metrics(self, peff):
        """Bước 2.3: Quét qua tất cả UEs, dùng mô hình suy hao (Công thức 3, 26) để tính RSRP."""
        # Khởi tạo mảng lưu công suất thu (tính bằng mW) của kích thước (num_cells, num_ues)
        P_mW = np.zeros((self.num_cells, self.num_ues))
        RSRP_dBm = np.zeros((self.num_cells, self.num_ues))
        
        # Công thức 2: Công suất phát TxPower (dBm)
        tx_power_dBm = 10 + peff * (23 - 10)
        
        scenario = self.config.get('scenario', 'indoor_hotspot')
        
        for i in range(self.num_cells):
            bs_pos = self.bs_positions[i]
            # Tính khoảng cách d_{i,j} tới tất cả các user
            d_ij = np.sqrt(np.sum((self.ue_positions - bs_pos)**2, axis=1))
            d_ij = np.maximum(d_ij, 1.0) # Tránh chia cho 0
            
            # Tính Pathloss + Shadowing
            if scenario == 'indoor_hotspot':
                PL = 32.4 + 17.3 * np.log10(d_ij) + 20 * np.log10(4.0) + np.random.normal(0, 3, self.num_ues)
            elif scenario == 'urban_macro':
                PL = 22.7 * np.log10(d_ij) + 27.0 * np.log10(4.0) + 20 * np.log10(4.0) + np.random.normal(0, 3, self.num_ues)
            else:
                PL = 32.4 + 17.3 * np.log10(d_ij) + 20 * np.log10(4.0) # Default fallout
                
            # Suy hao nhanh do Multipath (Rayleigh / Exponential trong miền tuyến tính)
            h_ij_squared = np.random.exponential(1.0, self.num_ues) # Công thức 26
            
            # Công thức 4: Tính RSRP ban đầu
            RSRP_ij = tx_power_dBm[i] - PL
            
            # Trạm nào bị tắt (peff = 0) coi như bị tắt tín hiệu cực kỳ thấp
            RSRP_ij[peff[i] <= 0] = -140.0
            RSRP_dBm[i, :] = RSRP_ij
            
            # Công thức 5 & 26: Qui đổi tuyến tính và nhân với Fast Fading
            P_mW_ij = (10 ** (RSRP_ij / 10.0)) * h_ij_squared
            # Chèn thêm np.nan_to_num để ép nó về 0 an toàn nếu giá trị là NaN
            P_mW_ij = np.nan_to_num(P_mW_ij, nan=0.0, posinf=0.0, neginf=0.0)
            P_mW[i, :] = P_mW_ij
            
        return P_mW, RSRP_dBm

    def _allocate_resources(self, P_mW):
        """Bước 2.4: Gán UE vào trạm (Association) và tính SINR (Công thức 18, 6)."""
        # Công thức 18: Kết nối UE tới BS có công suất thu RSRP mạnh nhất
        # Trả về chỉ số trạm phục vụ s_j cho từng UE (mảng 1D dài num_ues)
        s_j = np.argmax(P_mW, axis=0)
        
        # Đếm số lượng UE ở từng trạm để chia sẻ băng thông
        UE_Count = np.bincount(s_j, minlength=self.num_cells)
        
        # Công thức 6: Tính SINR
        SINR_linear = np.zeros(self.num_ues)
        for j in range(self.num_ues):
            serving_bs = s_j[j]
            P_serving = P_mW[serving_bs, j]
            
            # Tính tổng nhiễu của các BS không phục vụ
            P_interference = np.sum(P_mW[:, j]) - P_serving
            
            # Tính SINR 
            if P_serving <= 1e-15:
                # Nếu trạm phát bị tắt và không có tín hiệu, SINR = 0
                SINR_linear[j] = 0
            else:
                SINR_linear[j] = P_serving / (P_interference + self.N0_mW)
                
        return s_j, SINR_linear, UE_Count

    def _evaluate_qos(self, s_j, SINR_linear, UE_Count):
        """Bước 2.5: Đánh giá Capacity (19), PRB usage (10), Latency (11), và DropRate (27)."""
        alpha = 0.6
        C_j = np.zeros(self.num_ues)
        
        for j in range(self.num_ues):
            serving_bs = s_j[j]
            N_s = UE_Count[serving_bs]
            
            if N_s > 0:
                # Công thức 19: Dung lượng kênh truyền (Shannon) có xét chia sẻ băng thông
                # Xử lý logarit an toàn cho giá trị âm hoặc NaN
                sinh_val = max(0.0, SINR_linear[j])
                C_j[j] = alpha * (self.B / N_s) * np.nan_to_num(np.log2(1 + sinh_val), nan=0.0)
                
        # Công thức 10: Tỷ lệ tải tài nguyên vô tuyến (PRB Usage) - Tính trung bình của hệ thống 
        # (Để mượt mà, giả định Traffic Demand ngẫu nhiên cho mỗi user khoảng 5Mbps = 5e6 bps)
        traffic_demand = 5e6
        PRB_usage = np.zeros(self.num_cells)
        for i in range(self.num_cells):
            total_capacity_i = np.sum(C_j[s_j == i])
            # Mô phỏng tổng cầu của các user trong BS i
            total_demand_i = traffic_demand * UE_Count[i]
            if total_capacity_i > 0:
                PRB_usage[i] = min(0.999, total_demand_i / total_capacity_i)
            else:
                PRB_usage[i] = 0.0 if UE_Count[i] == 0 else 0.999
                
        # Công thức 11: Độ trễ (Giả sử T_base = 5ms)
        T_base = 5.0 
        sys_prb_usage = np.mean(PRB_usage)
        Latency = T_base / (1 - sys_prb_usage)
        
        # Công thức 27: Phân định Tỷ lệ rớt mạng bằng SINR_th
        # Ngưỡng đứt gãy kết nối: -3dB tương đương khoảng 0.5 trong tuyến tính
        SINR_th = 0.5 
        DropRate = np.mean(SINR_linear < SINR_th)
        
        return PRB_usage, Latency, DropRate
        
    def _calculate_reward_and_state(self, E_saved, Latency, DropRate, PRB_usage, RSRP_dBm, UE_Count, s_j, peff):
        """Bước 2.6: Ráp các chỉ số QoS vào hàm chuẩn hóa Reward và nối State."""
        # Công thức 12, 13, 14: Chuẩn hóa
        NormE = E_saved / (self.num_cells * (50 - 15))
        NormL = min(1.0, max(0, Latency - 50) / 100.0)
        Penalty_drop = max(0, DropRate - 0.01)
        
        # Công thức 15: Reward
        w1, w2, w3 = 1.0, 0.5, 2.0
        reward = w1 * NormE - w2 * NormL - w3 * Penalty_drop
        
        # Công thức 28: Tạo không gian trạng thái s_t = [PRB_t, RSRP^avg_t, UE_Count_t, p_eff_{t-1}]
        # Lấy RSRP trung bình của các UEs nằm trong từng trạm
        # RSRP_avg = 120 mảng lưu RSRP trung bình của từng cell, kích thước num_cells
        RSRP_avg = [120.0] * self.num_cells
        for i in range(self.num_cells):
            users_in_cell = (s_j == i)
            if np.any(users_in_cell):
                RSRP_avg[i] = np.mean(RSRP_dBm[i, users_in_cell])
            else:
                RSRP_avg[i] = -120 # Gần như tắt, không có user
                
        # Thu thập state    
        next_state = np.concatenate([
            PRB_usage,
            RSRP_avg,
            UE_Count,
            self.peff_prev
        ]).astype(np.float32)
        
        # Tiêm vắc-xin dứt điểm NaN/Inf trước khi đẩy vào Mạng Neural
        next_state = np.nan_to_num(next_state, nan=0.0, posinf=1e6, neginf=-1e6)
        
        # Cập nhật state cũ cho bước sau
        self.peff_prev = peff.copy()
        
        return next_state, float(reward)
