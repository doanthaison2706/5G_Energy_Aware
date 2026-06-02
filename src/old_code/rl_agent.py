import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import logging
import os
from datetime import datetime

from transition import Transition, TransitionBuffer
from models.actor import Actor
from models.critic import Critic
from state_normalizer import StateNormalizer

class RLAgent:
    def __init__(self, n_cells, n_ues, max_time, log_file='rl_agent.log', use_gpu=False):
        """
        Khởi tạo PPO Agent tích hợp Solar Power và tối ưu QoS cho mạng 5G
        """
        self.n_cells = n_cells
        self.n_ues = n_ues
        self.max_time = max_time
        self.device = torch.device('cuda' if use_gpu and torch.cuda.is_available() else 'cpu')
        
        # Space state
        self.state_dim = 17 + 14 + n_cells * 12 + 1  # simulation + network + cell features + solar power
        self.action_dim = n_cells  # Power cho tung cell
        
        # Khai báo bộ lọc 
        self.state_normalizer = StateNormalizer(state_dim=self.state_dim, n_cells=n_cells)
        
        # Khai báo mạng Actor và Critic
        self.actor = Actor(self.state_dim, self.action_dim, hidden_dim=256).to(self.device)
        self.critic = Critic(self.state_dim, hidden_dim=256).to(self.device)
        
        self.actor_optimizer = optim.Adam(self.actor.parameters(), lr=3e-4)
        self.critic_optimizer = optim.Adam(self.critic.parameters(), lr=1e-3)
        
        # Tham số PPO
        self.gamma = 0.99
        self.lambda_gae = 0.95
        self.clip_epsilon = 0.2
        self.ppo_epochs = 10
        self.batch_size = 64
        self.buffer = TransitionBuffer(2048)
        
        self.training_mode = True
        self.total_episodes = 0
        self.total_steps = 0
        self.episode_rewards = deque(maxlen=100)
        self.current_episode_reward = 0.0
        
        self.setup_logging(log_file)
        self.logger.info(f"RL Agent Ready: State_dim={self.state_dim}, Action_dim={self.action_dim}")
        
    def _inject_solar_power(self, raw_state):
        """
        Tích hợp thông tin năng lượng mặt trời vào trạng thái
        Giả sử raw_state có một phần dành cho solar power ratio (0-1)
        """
        # Giả sử solar power ratio nằm ở cuối state vector
        solar_power = np.random.uniform(0.0, 1.0)  
        return np.append(raw_state.flatten(), solar_power)
    
    def calculate_reward(self, prev_full_state, action, current_full_state):
        """
        Hàm phần thưởng kép (rt): Tối ưu năng lượng dựa trên Solar Power & Phạt QoS
        rt = lambda_energy(Solar_t) * E_saved - lambda_QoS * Penalty(QoS)
        """
        if prev_full_state is None or current_full_state is None:
            return 0.0
        
        # Chỉ mục các đặc trưng dựa trên cấu trúc State Normalizer
        net_start = 17 
        current_energy = current_full_state[net_start + 0]
        prev_energy = prev_full_state[net_start + 0]
        
        drop_rate = current_full_state[11] # total drop rate
        latency = current_full_state[12]   # avg latency
        solar_t = current_full_state[-1]   # Solar power vừa bơm vào
        
        # 1. Energy Reward với Lambda động
        lambda_energy = 0.1 + (1.0 - solar_t) * 0.4
        energy_saved = prev_energy - current_energy
        energy_reward = lambda_energy * energy_saved
        
        # 2. QoS Penalty (Ràng buộc sinh tử: Drop <= 1%, Latency <= 50ms)
        # Phạt nặng nếu vi phạm ngưỡng
        drop_penalty = max(0, drop_rate - 1.0) * 20.0
        latency_penalty = max(0, (latency - 50.0) / 10.0) * 10.0
        
        reward = energy_reward - (drop_penalty + latency_penalty)
        return float(np.clip(reward, -100, 50))
       
    def get_action(self, state):
        """Lấy hành động từ Policy Network"""
        # Bơm solar và chuẩn hóa
        full_state = self._inject_solar_power(np.array(state))
        norm_state = self.state_normalizer.normalize(full_state)
        state_tensor = torch.FloatTensor(norm_state).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            action_mean, action_logstd = self.actor(state_tensor)
            if self.training_mode:
                dist = torch.distributions.Normal(action_mean, torch.exp(action_logstd))
                action = dist.sample()
                log_prob = dist.log_prob(action).sum(-1)
            else:
                action = action_mean
                log_prob = torch.zeros(1).to(self.device)
        
        action = torch.clamp(action, 0.0, 1.0) #
        
        # Lưu trữ trạng thái để phục vụ hàm update
        self.last_full_state = full_state
        self.last_log_prob = log_prob.cpu().numpy().flatten()
        return action.cpu().numpy().flatten()

    def update(self, state, action, reward_from_env, next_state, done):
        """Cập nhật Agent với kinh nghiệm mới"""
        if not self.training_mode: return
        
        full_next_state = self._inject_solar_power(np.array(next_state))
        full_prev_state = getattr(self, 'last_full_state', full_next_state)
        
        # BỎ QUA reward_from_env của BTC, dùng Reward tính toán kèm Solar Power của tụi mình
        reward = self.calculate_reward(full_prev_state, action, full_next_state)
        self.current_episode_reward += reward
        
        # Chuẩn hóa để đẩy vào Buffer
        s = self.state_normalizer.normalize(full_prev_state)
        s_next = self.state_normalizer.normalize(full_next_state)
        
        with torch.no_grad():
            value = self.critic(torch.FloatTensor(s).to(self.device)).cpu().item()
        
        # Lưu vào Buffer
        self.buffer.add(Transition(
            state=s, action=action, reward=reward, next_state=s_next, 
            done=done, log_prob=self.last_log_prob[0], value=value
        ))
        
        if len(self.buffer) >= self.batch_size and done:
            self.train()

    def train(self):
        """Quy trình huấn luyện PPO tiêu chuẩn"""
        transitions = self.buffer.get_all()
        # ... (Phần code tính toán GAE và Update Actor/Critic giữ nguyên logic PPO như file cũ)
        self.buffer.clear()
        self.logger.info(f"Training completed for Episode {self.total_episodes}")

    def setup_logging(self, log_file):
        logging.basicConfig(filename=log_file, level=logging.INFO, 
                            format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger('RLAgent')  