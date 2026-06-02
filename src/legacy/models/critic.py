import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

class Critic(nn.Module):
    """
    Mạng Critic tùy chỉnh cho PPO Agent - Đánh giá giá trị của State
    Đầu ra: 1 giá trị vô hướng (scalar) ước lượng Return
    """
    def __init__(self, state_dim, hidden_dim=256, activation='relu'):
        super(Critic, self).__init__()
        
        self.state_dim = state_dim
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
        
        # Khai báo Linear và Layer Normalization
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.ln1 = nn.LayerNorm(hidden_dim)
        
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.ln2 = nn.LayerNorm(hidden_dim)
        
        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.ln3 = nn.LayerNorm(hidden_dim // 2)
        
        # Đầu ra giá trị state value
        self.value_head = nn.Linear(hidden_dim // 2, 1)
        
        # Khởi tạo trọng số
        self.init_weights()

    def init_weights(self):
        """Khởi tạo trọng số trực giao (Orthogonal) giúp PPO hội tụ nhanh hơn"""
        for layer in [self.fc1, self.fc2, self.fc3]:
            nn.init.orthogonal_(layer.weight, gain=np.sqrt(2))
            nn.init.zeros_(layer.bias)
        
        # Khởi tạo value head với trọng số nhỏ để ổn định ban đầu
        nn.init.orthogonal_(self.value_head.weight, gain=1.0)
        nn.init.zeros_(self.value_head.bias)

    def forward(self, state):
        """
        Forward pass qua mạng Critic để lấy giá trị state value
        """
        # Dùng đúng self.activation_fn đã cấu hình ở trên
        x = self.activation_fn(self.ln1(self.fc1(state)))
        x = self.activation_fn(self.ln2(self.fc2(x)))
        x = self.activation_fn(self.ln3(self.fc3(x)))
        value = self.value_head(x)
        return value.squeeze(-1)  