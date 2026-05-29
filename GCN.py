import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.utils.checkpoint as checkpoint
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.init import xavier_uniform_
import torch
import torch.nn.functional as F
import math
from scipy.fftpack import fft

class GraphConvolution(nn.Module):
    """
    simple GCN layer
    """

    def __init__(self, in_features, out_features, bias=True):
        super(GraphConvolution, self).__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.weight = nn.Parameter(torch.FloatTensor(in_features, out_features))
        torch.nn.init.xavier_uniform_(self.weight, gain=1.414)
        if bias:
            self.bias = nn.Parameter(torch.zeros((1, 1, out_features), dtype=torch.float32))
        else:
            self.register_parameter('bias', None)

    def reset_parameters(self):
        stdv = 1. / math.sqrt(self.weight.size(1))
        self.weight.data.uniform_(-stdv, stdv)
        if self.bias is not None:
            self.bias.data.uniform_(-stdv, stdv)

    def forward(self, x, adj):
        output = torch.matmul(x, self.weight)-self.bias
        output = F.relu(torch.matmul(adj, output))
        return output

def cosine_similarity_adjacency_matrix(batch_data):
    # 计算余弦相似性矩阵
    batch_data_normalized = torch.nn.functional.normalize(batch_data, dim=2)  # 单位化处理
    similarity_matrix = torch.matmul(batch_data_normalized, batch_data_normalized.transpose(2, 1))  # 计算余弦相似度

    # 将对角线上的元素置为0，即每个节点与自己的相似性为0
    diag_idx = torch.arange(batch_data.shape[1], device=batch_data.device).view(1, -1)
    similarity_matrix = similarity_matrix.clone()  # Make a copy to avoid modifying the original data
    similarity_matrix[:, diag_idx, diag_idx] = 0.0

    # 取绝对值
    #similarity_matrix = torch.abs(similarity_matrix)

    # 构建带权重的邻接矩阵
    adjacency_matrix = similarity_matrix

    return adjacency_matrix


def process_signal(input_data):
    # Step 1: Reshape the input data into desired shape
    sliced_data = input_data.reshape(input_data.size(0), 8, 16, 250)
    sliced_data = sliced_data.permute(0, 2, 1, 3)

    # Step 2: Apply Fourier transform along the time dimension
    sliced_data_np = sliced_data.cpu().numpy()  # Convert to NumPy array on CPU
    complex_spectrum = fft(sliced_data_np, axis=3)
    amplitude_spectrum = np.abs(complex_spectrum)
    x_mid = torch.from_numpy(amplitude_spectrum[:, :, :, :125])
    #print(f"complex_spectrum:{complex_spectrum.shape}")
    #print(f"x_mid:{x_mid.shape}")

    # Step 3: Concatenate along time and channel dimensions
    #x_time = x_mid.reshape(input_data.size(0), 16, -1)  # Reshape to (32, 16, 1000)
    x_channel = x_mid.permute(0, 2, 1, 3).contiguous().reshape(input_data.size(0), 8, -1)  # Reshape to (32, 8, 2000)
    #print(f"x_channel:{x_channel.shape}")

    # Step 4: Return the processed data
    return x_channel


class GraphConvNet(nn.Module):
    def __init__(self, input_dim, in_channels, hidden_channels, output_dim):
        super(GraphConvNet, self).__init__()
        self.conv = GraphConvolution(input_dim, hidden_channels)
        self.fc = nn.Linear(in_channels*hidden_channels, output_dim)
        self.bn = nn.BatchNorm1d(output_dim)

    def forward(self, data, edge_index):
        x = data.permute(0, 2, 1)
        x = process_signal(x) # B*C*(T/2)
        x = F.relu(self.conv(x, edge_index)) # B*C*1024
        x = x.view(x.size(0), -1)
        x = self.fc(x)
        x = F.leaky_relu(self.bn(x))

        return F.log_softmax(x, dim=1)