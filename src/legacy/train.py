import os
import sys
import json
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback

# Thêm đường dẫn để import được TelecomEnv nếu file chạy từ nơi khác
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from telecom_env import TelecomEnv

class HeadlessLoggingCallback(BaseCallback):
    """
    Hệ thống Nhả Log (Headless Logging) kết nối luồng Microservices.
    Callback này lấy dữ liệu QoS và Năng lượng từ info dict của môi trường
    và liên tục thả vào file txt/log trong quá trình PPO training.
    """
    def __init__(self, verbose=0):
        super(HeadlessLoggingCallback, self).__init__(verbose)
        self.energies_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "logs", "energies.txt")
        self.agent_log_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "logs", "agent.log")
        
        # Đảm bảo thư mục logs được tạo
        os.makedirs(os.path.dirname(self.energies_file), exist_ok=True)
        
        # Chỉ tạo file mới và ghi Header (w) nếu file CHƯA tồn tại
        if not os.path.exists(self.energies_file):
            with open(self.energies_file, "w") as f:
                f.write("TimeStep,Total_Power_W\n")
                
        if not os.path.exists(self.agent_log_file):
            with open(self.agent_log_file, "w") as f:
                f.write("TimeStep,Latency_ms,Drop_Rate\n")

    def _on_step(self) -> bool:
        # PPO khi dùng dummy/vec env sẽ wrap info trong self.locals["infos"]
        infos = self.locals.get("infos", [])
        
        for info in infos:
            if 'total_power' in info:
                # Ghi tổng công suất vào energies.txt
                with open(self.energies_file, "a") as f:
                    f.write(f"{self.num_timesteps},{info['total_power']:.2f}\n")
                
                # Ghi các chỉ số QoS vào agent.log
                with open(self.agent_log_file, "a") as f:
                    f.write(f"{self.num_timesteps},{info['latency']:.2f},{info['drop_rate']:.4f}\n")
                    
        return True

def main():
    scenario_path = os.path.join(os.path.dirname(__file__), "scenarios", "indoor_hotspot.json")
    
    # Tạo sẵn file kịch bản giả nếu nó chưa được tạo (để chống sập code)
    if not os.path.exists(scenario_path):
        os.makedirs(os.path.dirname(scenario_path), exist_ok=True)
        with open(scenario_path, 'w') as f:
            json.dump({"numSites": 1, "numSectors": 12, "numUEs": 100, "L": 120, "W": 50, "scenario": "indoor_hotspot"}, f)

    # 1. Khởi tạo môi trường viễn thông
    env = TelecomEnv(scenario_file=scenario_path)

    # 2. Khởi tạo thuật toán PPO (Deep Reinforcement Learning)
    save_path = os.path.join(os.path.dirname(__file__), "models", "ppo_indoor_hotspot")
    
    if os.path.exists(save_path + ".zip"):
        print(f"NOTI: Tìm thấy model cũ tại {save_path}. Tiến hành nạp (load) để học tiếp...")
        model = PPO.load(save_path, env=env)
    else:
        print("NOTI: Không tìm thấy model cũ. Khởi tạo PPO Agent mới...")
        # MLP Policy (Mạng Nơ-ron đa tầng tiến) rất hợp với mảng Input dẹt của state_dim
        # Không gian hành động liên tục được PPO nội suy bằng dạng Continuous Distribution
        model = PPO("MlpPolicy", env, verbose=1, learning_rate=3e-4, n_steps=2048, batch_size=64)

    # 3. Kích hoạt Callback Nhả log
    callback = HeadlessLoggingCallback()

    print("NOTI: Bắt đầu quá trình huấn luyện PPO trong môi trường Indoor Hotspot...")
    
    # Vòng lặp giao tiếp (Training Loop)
    model.learn(total_timesteps=200000, callback=callback, reset_num_timesteps=False)
    
    # 4. Lưu lại trí tuệ (Weights) sau khi huấn luyện xong
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    model.save(save_path)
    print(f"RESULT: Huấn luyện hoàn tất! Model đã được lưu tại {save_path}")

if __name__ == "__main__":
    main()
