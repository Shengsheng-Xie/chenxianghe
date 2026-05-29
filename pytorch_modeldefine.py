import torch
from torch import nn
import torch.nn.functional as F
#from torch_geometric.nn import GraphConvolution
import math
from torch.nn.parameter import Parameter
from torch.nn.modules.module import Module
from scipy.fftpack import fft,ifft
import numpy as np

CUDA = True if torch.cuda.is_available() else False
print(f'CUDA :{CUDA}')

def knn(x, k):
    inner = -2*torch.matmul(x.transpose(2, 1), x)
    xx = torch.sum(x**2, dim=1, keepdim=True)
    pairwise_distance = -xx - inner - xx.transpose(2, 1)
 
    idx = pairwise_distance.topk(k=k, dim=-1)[1]   # (batch_size, num_points, k)
    return idx


def get_graph_feature(x, k=20, idx=None):
    batch_size = x.size(0)
    num_points = x.size(2)
    x = x.view(batch_size, -1, num_points)
    if idx is None:
        idx = knn(x, k=k)   # (batch_size, num_points, k)
    if CUDA: device = torch.device('cuda')
    else: device = torch.device('cpu')

    idx_base = torch.arange(0, batch_size, device=device).view(-1, 1, 1)*num_points

    idx = idx + idx_base

    idx = idx.view(-1)
 
    _, num_dims, _ = x.size()

    x = x.transpose(2, 1).contiguous()   # (batch_size, num_points, num_dims)  -> (batch_size*num_points, num_dims) #   batch_size * num_points * k + range(0, batch_size*num_points)
    feature = x.view(batch_size*num_points, -1)[idx, :]
    feature = feature.view(batch_size, num_points, k, num_dims) 
    x = x.view(batch_size, num_points, 1, num_dims).repeat(1, 1, k, 1)
    
    feature = torch.cat((feature-x, x), dim=3).permute(0, 3, 1, 2).contiguous()
  
    return feature

# Define model
class NeuralNetwork(nn.Module):
    def __init__(self):
        super().__init__()
        self.model = nn.Sequential(
            nn.Conv1d(in_channels=12, out_channels=12, kernel_size=5, padding=10),
            nn.ReLU()
        )

        self.model2 = nn.Sequential(
          nn.Conv2d(in_channels=1, out_channels=4, kernel_size=3),
          nn.ReLU(),
          nn.Conv2d(in_channels=4, out_channels=16, kernel_size=3),
          nn.ReLU(),
          nn.Conv2d(in_channels=16, out_channels=64, kernel_size=3),
          nn.ReLU(),
          nn.Flatten(),
          nn.Linear(234240, 1024),
          nn.ReLU(),
          nn.Linear(1024, 256),
          nn.ReLU(),
          nn.Linear(256, 17)
        )

    def forward(self, x):
        #x = self.flatten(x)
        #logits = self.linear_relu_stack(x)
        x = x.permute(0, 2, 1)
        x = self.model(x)
        x = torch.unsqueeze(x, 1)
        x = self.model2(x)
        return x
    
class LSTMModel(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, output_size):
        super(LSTMModel, self).__init__()
        
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=0.2)
        self.flatten = nn.Flatten()
        self.fc1 = nn.Linear(hidden_size * hidden_size, 128)
        self.dropout1 = nn.Dropout(0.5)
        self.fc2 = nn.Linear(128, 64)
        self.dropout2 = nn.Dropout(0.5)
        self.fc3 = nn.Linear(64, output_size)
    
    def forward(self, x):
        output, _ = self.lstm(x)
        output = self.flatten(output)
        output = self.fc1(output)
        output = self.dropout1(output)
        output = self.fc2(output)
        output = self.dropout2(output)
        output = self.fc3(output)
        return output
    
class LSTMModel_change(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, output_size):
        super(LSTMModel_change, self).__init__()
        
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=0.2)
        self.pooling = nn.AdaptiveAvgPool1d(1)
        self.fc1 = nn.Linear(hidden_size, 128)
        self.dropout1 = nn.Dropout(0.2)
        self.fc2 = nn.Linear(128, output_size)
    
    def forward(self, x):
        output, _ = self.lstm(x)
        output = output.permute(0, 2, 1)  # 调整维度顺序以适应池化层
        output = self.pooling(output).squeeze(2)
        output = self.fc1(output)
        output = self.dropout1(output)
        output = self.fc2(output)
        return output
    
class MyModel(nn.Module):
    def __init__(self):
        super(MyModel, self).__init__()
        self.conv = nn.Conv1d(in_channels=12, out_channels=64, kernel_size=3)
        self.fc = nn.Linear(64 * 598, 17)  # 这里的输入维度根据实际情况进行调整

    def forward(self, x):
        # 输入x的形状：(batch_size, 12, 600)
        x = x.permute(0, 2, 1)
        x = self.conv(x)  # 卷积操作，输出形状：(batch_size, 64, 598)
        x = x.view(x.size(0), -1)  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = self.fc(x)  # 全连接层，输出形状：(batch_size, 17)
        return x
    
class MyModel_diy(nn.Module):
    def __init__(self):
        super(MyModel_diy, self).__init__()
        self.conv = nn.Conv1d(in_channels=8, out_channels=64, kernel_size=3)
        self.fc = nn.Linear(64 * 498, 5)  # 这里的输入维度根据实际情况进行调整

    def forward(self, x):
        # 输入x的形状：(batch_size, 12, 600)
        x = x.permute(0, 2, 1)
        x = self.conv(x)  # 卷积操作，输出形状：(batch_size, 64, 598)
        x = x.view(x.size(0), -1)  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = self.fc(x)  # 全连接层，输出形状：(batch_size, 17)
        return x

class GraphConvNet(nn.Module):
    def __init__(self, in_channels, hidden_channels, out_channels):
        super(GraphConvNet, self).__init__()
        self.conv1 = GraphConvolution(in_channels, hidden_channels)
        self.conv2 = GraphConvolution(hidden_channels, hidden_channels)
        self.conv3 = GraphConvolution(hidden_channels, out_channels)
        self.pool = nn.AdaptiveMaxPool1d(1)
        self.fc = nn.Linear(out_channels, out_channels)

    def forward(self, data, edge_index):
        x = data.permute(0, 2, 1)

        x = F.relu(self.conv1(x, edge_index))
        x = F.relu(self.conv2(x, edge_index))
        x = F.relu(self.conv3(x, edge_index))

        # Global pooling (max pooling in this case)
        x = self.pool(x.transpose(1, 2)).squeeze(-1)

        x = self.fc(x)
        return F.log_softmax(x, dim=1)
    
class GraphConvNet_withCNN(nn.Module):
    def __init__(self, in_channels, hidden_channels, out_channels):
        super(GraphConvNet_withCNN, self).__init__()
        self.conv1 = GraphConvolution(in_channels, hidden_channels)
        self.conv2 = GraphConvolution(hidden_channels, hidden_channels)
        self.conv3 = GraphConvolution(hidden_channels, hidden_channels)
        self.conv = nn.Conv1d(in_channels=12, out_channels=64, kernel_size=3)
        self.fc = nn.Linear(64 * (hidden_channels - 2), out_channels)  # 这里的输入维度根据实际情况进行调整

    def forward(self, data, edge_index):
        x = data.permute(0, 2, 1)

        x = F.relu(self.conv1(x, edge_index))
        x = F.relu(self.conv2(x, edge_index))
        x = F.relu(self.conv3(x, edge_index))
        x = self.conv(x)  # 卷积操作，输出形状：(batch_size, 64, 598)
        x = x.view(x.size(0), -1)  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = self.fc(x)  # 全连接层，输出形状：(batch_size, 17)
        
        return F.log_softmax(x, dim=1)

class GraphConvolution(Module):
    """
    simple GCN layer
    """

    def __init__(self, in_features, out_features, bias=True):
        super(GraphConvolution, self).__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.weight = Parameter(torch.FloatTensor(in_features, out_features))
        torch.nn.init.xavier_uniform_(self.weight, gain=1.414)
        if bias:
            self.bias = Parameter(torch.zeros((1, 1, out_features), dtype=torch.float32))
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
    sliced_data_np = input_data.cpu().numpy()  # Convert to NumPy array on CPU
    complex_spectrum = fft(sliced_data_np, axis=2)
    amplitude_spectrum = np.abs(complex_spectrum)
    x_mid = torch.from_numpy(amplitude_spectrum)
    if CUDA: return x_mid.cuda()
    else: return x_mid

class GraphNeuralNetwork_short(Module):
    def __init__(self, input_dim, hidden_dim, output_dim, in_channels, batch_size):
        super(GraphNeuralNetwork_short, self).__init__()
        self.hidden_dims = hidden_dim
        self.batch_size = batch_size
        #self.conv_1 = nn.Conv1d(in_channels=in_channels, out_channels=in_channels, kernel_size=3)
        #self.conv1_1 = GraphConvolution(input_dim, hidden_dim)
        #self.conv1_2 = GraphConvolution(input_dim, hidden_dim)
        #self.conv2_1 = GraphConvolution(hidden_dim, hidden_dim)
        #self.conv2_2 = GraphConvolution(hidden_dim, hidden_dim)
        self.fc1 = nn.Linear(in_channels * input_dim, 4 * in_channels * input_dim)
        self.fc2 = nn.Linear(4 * in_channels * input_dim, 2 * in_channels * input_dim)
        self.fc3 = nn.Linear(2 * in_channels * input_dim, output_dim)

        self.bn6 = nn.BatchNorm1d(4 * in_channels * input_dim)
        self.bn7 = nn.BatchNorm1d(2 * in_channels * input_dim)

        self.dp1 = nn.Dropout(p=0.4)
        self.dp2 = nn.Dropout(p=0.4)

        self.adj_flag = False

    def forward(self, x, adj_matrix):
        x = x.permute(0, 2, 1)
        x = process_signal(x)

        #adj_temp1 = cosine_similarity_adjacency_matrix(x)
        #x1 = F.relu(self.conv1_1(x, adj_matrix))
        #x3 = F.relu(self.conv1_2(x, adj_temp1))
        #adj_temp2 = cosine_similarity_adjacency_matrix(x1)
        #x2 = F.relu(self.conv2_1(x1, adj_matrix))
        #x4 = F.relu(self.conv2_2(x1, adj_temp2))

        #x = torch.cat((x1, x2, x3, x4), dim=1)

        #print("jklyui" + str(x.shape))
        #x1 = F.adaptive_max_pool1d(x, int(self.hidden_dims / 2))
        #x2 = F.adaptive_avg_pool1d(x, int(self.hidden_dims / 2))
        #x = torch.cat((x1, x2), 2)
        #print("jklyui" + str(x.shape))

        #x = F.adaptive_avg_pool1d(x, int(self.hidden_dims))

        x = x.reshape(x.size(0), x.size(1)*x.size(2))  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = F.leaky_relu(self.bn6(self.fc1(x)), negative_slope=0.2)
        x = self.dp1(x)
        x = F.leaky_relu(self.bn7(self.fc2(x)), negative_slope=0.2)
        x = self.dp2(x)
        x = self.fc3(x)

        if self.adj_flag:
            return F.log_softmax(x, dim=1), "_"#adj_temp2
        #x = self.fc1(x)
        #x = self.fc2(x)
        #x = self.fc3(x)
        return F.log_softmax(x, dim=1)
    
    def start_get_adj(self, val):
        self.adj_flag = val

    
class GraphNeuralNetwork(Module):
    def __init__(self, input_dim, hidden_dim, output_dim, in_channels, batch_size):
        super(GraphNeuralNetwork, self).__init__()
        self.hidden_dims = hidden_dim
        self.batch_size = batch_size
        #self.conv_1 = nn.Conv1d(in_channels=in_channels, out_channels=in_channels, kernel_size=3)
        self.conv1_1 = GraphConvolution(input_dim, hidden_dim)
        self.conv1_2 = GraphConvolution(input_dim, hidden_dim)
        self.conv2_1 = GraphConvolution(hidden_dim, hidden_dim)
        self.conv2_2 = GraphConvolution(hidden_dim, hidden_dim)
        self.fc1 = nn.Linear(4 * in_channels * hidden_dim, 2 * in_channels * hidden_dim)
        self.fc2 = nn.Linear(2 * in_channels * hidden_dim, 2 * in_channels * hidden_dim)
        self.fc3 = nn.Linear(2 * in_channels * hidden_dim, output_dim)

        self.bn6 = nn.BatchNorm1d(2 * in_channels * hidden_dim)
        self.bn7 = nn.BatchNorm1d(2 * in_channels * hidden_dim)

        self.dp1 = nn.Dropout(p=0.4)
        self.dp2 = nn.Dropout(p=0.4)

        self.adj_flag = False

    def forward(self, x, adj_matrix):
        x = x.permute(0, 2, 1)

        adj_temp1 = cosine_similarity_adjacency_matrix(x)
        x1 = F.relu(self.conv1_1(x, adj_matrix))
        x3 = F.relu(self.conv1_2(x, adj_temp1))
        adj_temp2 = cosine_similarity_adjacency_matrix(x1)
        x2 = F.relu(self.conv2_1(x1, adj_matrix))
        x4 = F.relu(self.conv2_2(x1, adj_temp2))

        x = torch.cat((x1, x2, x3, x4), dim=1)

        #print("jklyui" + str(x.shape))
        x1 = F.adaptive_max_pool1d(x, int(self.hidden_dims / 2))
        x2 = F.adaptive_avg_pool1d(x, int(self.hidden_dims / 2))
        x = torch.cat((x1, x2), 2)
        #print("jklyui" + str(x.shape))

        #x = F.adaptive_avg_pool1d(x, int(self.hidden_dims))

        x = x.view(x.size(0), -1)  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = F.leaky_relu(self.bn6(self.fc1(x)), negative_slope=0.2)
        x = self.dp1(x)
        x = F.leaky_relu(self.bn7(self.fc2(x)), negative_slope=0.2)
        x = self.dp2(x)
        x = self.fc3(x)

        if self.adj_flag:
            return F.log_softmax(x, dim=1), adj_temp2
        #x = self.fc1(x)
        #x = self.fc2(x)
        #x = self.fc3(x)
        return F.log_softmax(x, dim=1)
    
    def start_get_adj(self, val):
        self.adj_flag = val

def split_and_overlap_tensor(tensor, chunk_size, overlap_ratio):
    # 计算重叠的行数
    overlap_rows = int(chunk_size * overlap_ratio)
    # 计算切分后的总块数
    total_chunks = (tensor.size(0) - overlap_rows) // (chunk_size - overlap_rows)
    
    # 切分并创建小tensor列表
    chunks = []
    for i in range(total_chunks):
        start_idx = i * (chunk_size - overlap_rows)
        end_idx = start_idx + chunk_size
        chunks.append(tensor[start_idx:end_idx, :])
    
    # 将小tensor列表堆叠成三维的torch.Tensor
    result_tensor = torch.stack(chunks, dim=0)
    return result_tensor

def get_prod_tensor(temp_ans, edge_index, chunk_size = 60, overlap_ratio = 0.25):
    global my_net
    input_data = split_and_overlap_tensor(temp_ans, chunk_size, overlap_ratio)
    answer = my_net(input_data, edge_index)
    return answer

class GraphNeuralNetwork_LSTM(Module):                                                          #可用
    def __init__(self, input_dim, hidden_dim, output_dim, in_channels, batch_size):
        super(GraphNeuralNetwork_LSTM, self).__init__()
        self.hidden_dims = hidden_dim
        
        self.lstm_layers = nn.ModuleList()
        for _ in range(in_channels):
            lstm_layer = nn.LSTM(input_dim, hidden_dim, 4, batch_first=True, dropout=0.2)
            self.lstm_layers.append(lstm_layer)

        self.conv1_1 = GraphConvolution(hidden_dim, hidden_dim)
        self.conv1_2 = GraphConvolution(hidden_dim, hidden_dim)
        self.conv2_1 = GraphConvolution(hidden_dim, hidden_dim)
        self.conv2_2 = GraphConvolution(hidden_dim, hidden_dim)
        self.fc1 = nn.Linear(2 * in_channels * hidden_dim, in_channels * hidden_dim)
        self.fc2 = nn.Linear(in_channels * hidden_dim, in_channels * hidden_dim)
        self.fc3 = nn.Linear(in_channels * hidden_dim, output_dim)

        self.bn6 = nn.BatchNorm1d(in_channels * hidden_dim)
        self.bn7 = nn.BatchNorm1d(in_channels * hidden_dim)

        self.dp1 = nn.Dropout(p=0.4)
        self.dp2 = nn.Dropout(p=0.4)

        self.adj_flag = False

    def forward(self, x_in, adj_matrix):
        x = x_in.permute(0, 2, 1)

        outputs = []
        for i in range(x.size(1)):  # Iterate over each channel
            lstm_out, _ = self.lstm_layers[i](x[:, i, :].unsqueeze(1))
            outputs.append(lstm_out)
        x = torch.cat(outputs, dim=1)
        adj_temp1 = cosine_similarity_adjacency_matrix(x)
        x1 = F.relu(self.conv1_1(x, adj_matrix))
        x3 = F.relu(self.conv1_2(x, adj_temp1))
        adj_temp2 = cosine_similarity_adjacency_matrix(x1)
        x2 = F.relu(self.conv2_1(x1, adj_matrix))
        x4 = F.relu(self.conv2_2(x1, adj_temp2))

        x = torch.cat((x1, x2, x3, x4), dim=1)

        #print("jklyui" + str(x.shape))
        x1 = F.adaptive_max_pool1d(x, int(self.hidden_dims / 4))
        x2 = F.adaptive_avg_pool1d(x, int(self.hidden_dims / 4))
        x = torch.cat((x1, x2), 2)      
        
        x_transfer = get_prod_tensor(x_in, adj_matrix)
        
        x = x_transfer

        x = x.view(x.size(0), -1)  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = F.leaky_relu(self.bn6(self.fc1(x)), negative_slope=0.2)
        x = self.dp1(x)
        x = F.leaky_relu(self.bn7(self.fc2(x)), negative_slope=0.2)
        x = self.dp2(x)
        x = self.fc3(x)

        if self.adj_flag:
            return F.log_softmax(x, dim=1), None #adj_temp2
        #x = self.fc1(x)
        #x = self.fc2(x)
        #x = self.fc3(x)
        return F.log_softmax(x, dim=1)
    
    def start_get_adj(self, val):
        self.adj_flag = val

class GraphNeuralNetwork_nina(Module):
    def __init__(self, input_dim, hidden_dim, output_dim, in_channels, batch_size):
        super(GraphNeuralNetwork_nina, self).__init__()
        self.hidden_dims = hidden_dim
        self.batch_size = batch_size
        #self.conv_1 = nn.Conv1d(in_channels=in_channels, out_channels=in_channels, kernel_size=3)
        self.conv1 = GraphConvolution(input_dim, hidden_dim)
        self.conv2 = GraphConvolution(hidden_dim, hidden_dim)
        self.fc1 = nn.Linear(4 * in_channels * hidden_dim, in_channels * hidden_dim)
        self.fc2 = nn.Linear(in_channels * hidden_dim, in_channels * hidden_dim)
        self.fc3 = nn.Linear(in_channels * hidden_dim, output_dim)

        self.bn6 = nn.BatchNorm1d(in_channels * hidden_dim)
        self.bn7 = nn.BatchNorm1d(in_channels * hidden_dim)

        self.dp1 = nn.Dropout(p=0.4)
        self.dp2 = nn.Dropout(p=0.4)

        self.adj_flag = False

    def forward(self, x, adj_matrix):
        x = x.permute(0, 2, 1)

        adj_temp1 = cosine_similarity_adjacency_matrix(x)
        x1 = F.relu(self.conv1(x, adj_matrix))
        x3 = F.relu(self.conv1(x, adj_temp1))
        adj_temp2 = cosine_similarity_adjacency_matrix(x)
        x2 = F.relu(self.conv2(x1, adj_matrix))
        x4 = F.relu(self.conv2(x1, adj_temp2))

        x = torch.cat((x1, x2, x3, x4), dim=1)

        #print("jklyui" + str(x.shape))
        x1 = F.adaptive_max_pool1d(x, int(self.hidden_dims / 2))
        x2 = F.adaptive_avg_pool1d(x, int(self.hidden_dims / 2))
        x = torch.cat((x1, x2), 2)
        #print("jklyui" + str(x.shape))

        x = x.view(x.size(0), -1)  # 将卷积输出展平，形状：(batch_size, 64 * 598)
        x = F.leaky_relu(self.bn6(self.fc1(x)), negative_slope=0.2)
        x = self.dp1(x)
        x = F.leaky_relu(self.bn7(self.fc2(x)), negative_slope=0.2)
        x = self.dp2(x)
        x = self.fc3(x)

        if self.adj_flag:
            return F.log_softmax(x, dim=1), adj_temp2
        #x = self.fc1(x)
        #x = self.fc2(x)
        #x = self.fc3(x)
        return F.log_softmax(x, dim=1)
    
    def start_get_adj(self, val):
        self.adj_flag = val


def get_model(type = "easy"):
    print(type)
    if (type == "LSTM"):
        input_size = 12
        hidden_size = 600
        num_layers = 4
        output_size = 17
        model = LSTMModel(input_size, hidden_size, num_layers, output_size)

    elif (type == "easy"):
        model = MyModel()

    elif (type == "easy_diy"):
        model = MyModel_diy()

    elif (type == "GCNtest"):
        input_dim = 600
        hidden_dim = 512
        output_dim = 17
        model = GraphConvNet(input_dim, hidden_dim, output_dim)

    elif (type == "GCNtest_CNN"):
        input_dim = 600
        hidden_dim = 512
        output_dim = 17
        model = GraphConvNet_withCNN(input_dim, hidden_dim, output_dim)

    elif (type == "GCN_zlx"):
        input_dim = 300
        hidden_dim = 512
        output_dim = 8
        batch_size = 64
        model = GraphNeuralNetwork_short(input_dim, hidden_dim, output_dim, 12, batch_size)

    elif (type == "GCN_diy_zlx"):
        input_dim = 300
        hidden_dim = 512
        output_dim = 5
        batch_size = 64
        model = GraphNeuralNetwork(input_dim, hidden_dim, output_dim, 8, batch_size)

    elif (type == "GCN_diy_zlx_short"):         #  static模型接口
        input_dim = 300
        hidden_dim = 512
        output_dim = 5
        batch_size = 64
        model = GraphNeuralNetwork_short(input_dim, hidden_dim, output_dim, 8, batch_size)

    elif (type == "GCN_diy_zlx_long"):
        input_dim = 4000
        hidden_dim = 1024
        output_dim = 10
        batch_size = 16
        model = GraphNeuralNetwork_LSTM(input_dim, hidden_dim, output_dim, 8, batch_size)

    

    elif (type == "myCNN"):
        model = NeuralNetwork()

    elif (type == "LSTMpro"):
        input_size = 12
        hidden_size = 600
        num_layers = 1
        output_size = 17
        model = LSTMModel_change(input_size, hidden_size, num_layers, output_size)
    else:
        model = None

    print(model)
    return model