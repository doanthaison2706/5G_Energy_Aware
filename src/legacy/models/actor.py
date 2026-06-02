import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

class Actor(nn.Module):
    """
    Mạng Actor tùy chỉnh cho PPO Agent - Tối ưu năng lượng trạm 5G
    Đầu ra: Mảng tỷ lệ công suất liên tục cho từng cell [0, 1]
    """
    def __init__(self, state_dim, action_dim, hidden_dim=256, activation='relu'):
        super(Actor, self).__init__()
        
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.hidden_dim = hidden_dim
        
        # Chọn hàm kích hoạt
        if activation == 'relu':
            self.activation_fn = F.relu
        elif activation == 'tanh':
            self.activation_fn = torch.tanh
        elif activation == 'elu':
            self.activation_fn = F.elu
        else:
            self.activation_fn = F.relu
        
        # Các lớp mạng
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.ln1 = nn.LayerNorm(hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.ln2 = nn.LayerNorm(hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.ln3 = nn.LayerNorm(hidden_dim // 2)
        
        # Đầu ra mean hành động
        self.action_mean = nn.Linear(hidden_dim // 2, action_dim)
        
        # Đầu ra log std (học được)
        self.action_logstd = nn.Linear(hidden_dim // 2, action_dim)
        
        # Khởi tạo trọng số
        self.init_weights()
    def init_weights(self):
        """Khởi tạo trọng số trực giao (Orthogonal) giúp PPO hội tụ nhanh hơn"""
        for layer in [self.fc1, self.fc2, self.fc3]:
            nn.init.orthogonal_(layer.weight, gain=np.sqrt(2))
            nn.init.zeros_(layer.bias)
        
        # Khởi tạo action mean với trọng số nhỏ để ổn định ban đầu
        nn.init.orthogonal_(self.action_mean.weight, gain=0.01)
        nn.init.zeros_(self.action_mean.bias)
        
        # Khởi tạo action logstd với trọng số nhỏ
        nn.init.orthogonal_(self.action_logstd.weight, gain=0.01)
        nn.init.zeros_(self.action_logstd.bias)

        
    def forward(self, state):
        """
        Forward pass qua mạng Actor để lấy mean và log std của hành động
        """
        # Đi qua các lớp ẩn với ReLU và Layer Normalization
        x = F.relu(self.ln1(self.fc1(state)))
        x = F.relu(self.ln2(self.fc2(x)))
        x = F.relu(self.ln3(self.fc3(x)))
        
        # Áp dụng Sigmoid để ép tỷ lệ công suất (powerRatio) luôn nằm gọn trong [0, 1]
        action_mean = torch.sigmoid(self.action_mean(x))
        
        # Cho qua Linear layer của logstd và giới hạn (clamp) để tránh lỗi toán học
        action_logstd = self.action_logstd(x)
        action_logstd = torch.clamp(action_logstd, min=-20, max=2)
        
        return action_mean, action_logstd