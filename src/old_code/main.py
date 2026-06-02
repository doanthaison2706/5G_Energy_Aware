import os
import sys

# Dòng này cực kỳ quan trọng để Python "nhìn" thấy các file cùng cấp
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rl_agent import RLAgent
from telecom_env import TelecomEnv

def main():
    print("NOTI: Đang khởi động Core Simulation AI...")
    
    # 1. Cấu hình kịch bản
    scenario_path = "src/simulation_ai/scenarios/indoor_hotspot.json"
    
    # 2. Khởi tạo Môi trường tự xây dựng (Gymnasium)
    env = TelecomEnv(scenario_file=scenario_path)
    print(f"NOTI: Môi trường '{env.config['name']}' đã sẵn sàng.")
    
    # 3. Khởi tạo AI Agent 
    n_ues = 100 
    max_time = 100
    
    agent = RLAgent(
        n_cells=env.num_cells,
        n_ues=n_ues,
        max_time=max_time
    )
    print(f"NOTI: AI Agent đã được nạp (Action Space: {env.num_cells} cells).")

    # 4. Vòng lặp chạy thử nghiệm (Baseline Loop)
    episodes = 1
    steps_per_episode = 50

    for ep in range(episodes):
        state, _ = env.reset()
        episode_reward = 0
        
        for s in range(steps_per_episode):
            # Agent đưa ra hành động dựa trên trạng thái
            action = agent.get_action(state)
            
            # Môi trường thực hiện hành động và trả về kết quả
            next_state, reward, terminated, truncated, _ = env.step(action)
            
            # Agent học từ trải nghiệm (Hàm update tụi mình đã fix 5 tham số)
            agent.update(state, action, reward, next_state, done=terminated)
            
            state = next_state
            episode_reward += reward
            
            if terminated or truncated:
                break
                
        print(f"NOTI: Episode {ep+1}/{episodes} | Reward tích lũy: {episode_reward:.2f}")

    print("\nRESULT: Chúc mừng! Hệ thống đã chạy thông suốt toàn bộ quy trình.")

if __name__ == "__main__":
    main()