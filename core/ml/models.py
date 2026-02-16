import torch
import torch.nn as nn


class LSTMModel(nn.Module):
    def __init__(self, input_dim: int, hidden_dim: int = 64, layer_dim: int = 2, output_dim: int = 3, dropout_prob: float = 0.3):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.layer_dim = layer_dim
        self.lstm = nn.LSTM(
            input_dim, hidden_dim, layer_dim,
            batch_first=True,
            dropout=dropout_prob if layer_dim > 1 else 0,
        )
        self.fc = nn.Linear(hidden_dim, output_dim)

    def forward(self, x):
        h0 = torch.zeros(self.layer_dim, x.size(0), self.hidden_dim).to(x.device)
        c0 = torch.zeros(self.layer_dim, x.size(0), self.hidden_dim).to(x.device)
        out, (hn, cn) = self.lstm(x, (h0.detach(), c0.detach()))
        out = self.fc(out[:, -1, :])
        return out
