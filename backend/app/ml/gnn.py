import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Tuple

# The 11 districts of Vidarbha
DISTRICTS = [
    "Nagpur", "Wardha", "Chandrapur", "Gadchiroli", "Bhandara",
    "Gondia", "Amravati", "Akola", "Washim", "Buldhana", "Yavatmal"
]

# District Adjacency List for Vidarbha
ADJACENCY_LIST = {
    "Nagpur": ["Wardha", "Bhandara", "Chandrapur", "Amravati"],
    "Wardha": ["Nagpur", "Amravati", "Yavatmal", "Chandrapur"],
    "Chandrapur": ["Wardha", "Nagpur", "Bhandara", "Gadchiroli", "Yavatmal"],
    "Gadchiroli": ["Chandrapur", "Bhandara", "Gondia"],
    "Bhandara": ["Nagpur", "Gondia", "Gadchiroli", "Chandrapur"],
    "Gondia": ["Bhandara", "Gadchiroli"],
    "Amravati": ["Buldhana", "Akola", "Washim", "Yavatmal", "Wardha", "Nagpur"],
    "Akola": ["Buldhana", "Amravati", "Washim"],
    "Washim": ["Buldhana", "Akola", "Amravati", "Yavatmal"],
    "Buldhana": ["Akola", "Washim", "Amravati"],
    "Yavatmal": ["Washim", "Amravati", "Wardha", "Chandrapur"]
}

# -----------------------------------------------------------------
# 1. GCN (Graph Convolutional Network) Layer in PyTorch
# -----------------------------------------------------------------
class GCNLayer(nn.Module):
    """
    Standard GCN Layer: H^(l+1) = ReLU( D~^-0.5 * A~ * D~^-0.5 * H^l * W^l )
    """
    def __init__(self, in_features: int, out_features: int):
        super().__init__()
        self.weight = nn.Parameter(torch.FloatTensor(in_features, out_features))
        nn.init.xavier_uniform_(self.weight)

    def forward(self, x: torch.Tensor, norm_adj: torch.Tensor) -> torch.Tensor:
        # x: [num_nodes, in_features]
        # norm_adj: [num_nodes, num_nodes]
        support = torch.mm(x, self.weight)  # [num_nodes, out_features]
        out = torch.spmm(norm_adj, support) # [num_nodes, out_features]
        return out


# -----------------------------------------------------------------
# 2. GraphSAGE Layer in PyTorch
# -----------------------------------------------------------------
class GraphSAGELayer(nn.Module):
    """
    GraphSAGE Layer (Mean Aggregator): 
    H_i^(l+1) = ReLU( W_self * H_i^l + W_neigh * Mean_{j in N(i)}(H_j^l) )
    """
    def __init__(self, in_features: int, out_features: int):
        super().__init__()
        self.w_self = nn.Linear(in_features, out_features, bias=False)
        self.w_neigh = nn.Linear(in_features, out_features, bias=False)
        self.bias = nn.Parameter(torch.zeros(out_features))
        nn.init.xavier_uniform_(self.w_self.weight)
        nn.init.xavier_uniform_(self.w_neigh.weight)

    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        # Calculate degree matrix D to compute means
        # adj: [num_nodes, num_nodes], values are 1 if connected, 0 otherwise
        degrees = adj.sum(dim=1, keepdim=True).clamp(min=1.0)
        
        # Mean neighbor aggregation: D^-1 * A * X
        neigh_feats = torch.mm(adj, x) / degrees
        
        out = self.w_self(x) + self.w_neigh(neigh_feats) + self.bias
        return out


# -----------------------------------------------------------------
# 3. GAT (Graph Attention Network) Layer in PyTorch
# -----------------------------------------------------------------
class GATLayer(nn.Module):
    """
    GAT Layer with dynamic masked attention over neighboring nodes.
    Supports single or multi-head attention.
    """
    def __init__(self, in_features: int, out_features: int, alpha: float = 0.2):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.alpha = alpha

        # Node projection weight
        self.W = nn.Parameter(torch.FloatTensor(in_features, out_features))
        # Attention parameter
        self.a = nn.Parameter(torch.FloatTensor(2 * out_features, 1))

        nn.init.xavier_uniform_(self.W)
        nn.init.xavier_uniform_(self.a)
        
        self.leakyrelu = nn.LeakyReLU(self.alpha)

    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        num_nodes = x.size(0)
        
        # Project node features
        h = torch.mm(x, self.W)  # [num_nodes, out_features]
        
        # Self-attention score calculation
        # Project node features into pair shapes for concatenation
        h_repeated_1 = h.repeat_interleave(num_nodes, dim=0) # [num_nodes * num_nodes, out_features]
        h_repeated_2 = h.repeat(num_nodes, 1)                # [num_nodes * num_nodes, out_features]
        
        all_combinations = torch.cat([h_repeated_1, h_repeated_2], dim=1) # [num_nodes*num_nodes, 2*out_features]
        e = self.leakyrelu(torch.matmul(all_combinations, self.a)).squeeze() # [num_nodes*num_nodes]
        e = e.view(num_nodes, num_nodes) # [num_nodes, num_nodes]
        
        # Mask out non-neighbors
        zero_vec = -9e15 * torch.ones_like(e)
        attention = torch.where(adj > 0, e, zero_vec)
        
        # Softmax over neighbors
        attention = F.softmax(attention, dim=1) # [num_nodes, num_nodes]
        
        # Aggregate features
        h_prime = torch.matmul(attention, h) # [num_nodes, out_features]
        return h_prime


# -----------------------------------------------------------------
# 4. GNN Network Wrapper
# -----------------------------------------------------------------
class VidarbhaGNN(nn.Module):
    """
    A PyTorch-based GNN engine modeling spatial risk diffusion across Vidarbha districts.
    Supports GCN, GraphSAGE, and GAT architectures.
    """
    def __init__(self, in_channels: int = 4, hidden_channels: int = 8, out_channels: int = 2, model_type: str = "GAT"):
        super().__init__()
        self.districts = DISTRICTS
        self.num_nodes = len(DISTRICTS)
        self.district_to_idx = {name: idx for idx, name in enumerate(DISTRICTS)}
        self.idx_to_district = {idx: name for idx, name in enumerate(DISTRICTS)}
        self.model_type = model_type.upper()
        
        # Adjacency matrices
        self.A = torch.zeros((self.num_nodes, self.num_nodes), dtype=torch.float32)
        for u, neighbors in ADJACENCY_LIST.items():
            u_idx = self.district_to_idx[u]
            for v in neighbors:
                v_idx = self.district_to_idx[v]
                self.A[u_idx, v_idx] = 1.0
                
        # Self-loop adjacency
        self.A_tilde = self.A + torch.eye(self.num_nodes)
        
        # Compute normalized adjacency matrix for GCN: D^-0.5 * A_tilde * D^-0.5
        degrees = self.A_tilde.sum(dim=1)
        deg_inv_sqrt = torch.diag(1.0 / torch.sqrt(degrees.clamp(min=1.0)))
        self.norm_A = torch.mm(torch.mm(deg_inv_sqrt, self.A_tilde), deg_inv_sqrt)
        
        # Layers configuration
        if self.model_type == "GCN":
            self.conv1 = GCNLayer(in_channels, hidden_channels)
            self.conv2 = GCNLayer(hidden_channels, out_channels)
        elif self.model_type == "GRAPHSAGE":
            self.conv1 = GraphSAGELayer(in_channels, hidden_channels)
            self.conv2 = GraphSAGELayer(hidden_channels, out_channels)
        else: # GAT (Default)
            self.conv1 = GATLayer(in_channels, hidden_channels)
            self.conv2 = GATLayer(hidden_channels, out_channels)
            
        self.relu = nn.ReLU()
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass for the select architecture.
        """
        if self.model_type == "GCN":
            h = self.relu(self.conv1(x, self.norm_A))
            out = self.conv2(h, self.norm_A)
        elif self.model_type == "GRAPHSAGE":
            h = self.relu(self.conv1(x, self.A_tilde))
            out = self.conv2(h, self.A_tilde)
        else: # GAT
            h = self.relu(self.conv1(x, self.A_tilde))
            out = self.conv2(h, self.A_tilde)
            
        return out

    def propagate_risk(self, base_risks: Dict[str, float]) -> Dict[str, float]:
        """
        Propagate climate risk (e.g. drought/flood indices) from highly impacted districts
        to adjacent districts using the PyTorch GNN layers.
        Keeps interface backwards-compatible.
        """
        # Prepare input features: [drought_risk, temperature, moisture, rainfall_deficit]
        features = []
        for d in self.districts:
            r = base_risks.get(d, 0.0)
            features.append([r, r * 1.2, 1.0 - r, max(0.0, 0.8 - r)])
            
        x_tensor = torch.tensor(features, dtype=torch.float32) # [11, 4]
        
        # Run model forward pass under no_grad to act as fast inference
        self.eval()
        with torch.no_grad():
            embeddings = self.forward(x_tensor) # [11, 2]
            magnitudes = torch.norm(embeddings, dim=1).numpy()
            
        # Scale to 0-1 range based on input risks
        propagated_scores = {}
        max_mag = np.max(magnitudes) if np.max(magnitudes) > 0 else 1.0
        
        for idx, name in enumerate(self.districts):
            spatial_influence = float(magnitudes[idx] / max_mag)
            
            # Combine original risk with spatial neighbors
            original = base_risks.get(name, 0.0)
            neighbor_idxs = [self.district_to_idx[n] for n in ADJACENCY_LIST[name]]
            neighbor_mean_original = np.mean([base_risks.get(self.idx_to_district[ni], 0.0) for ni in neighbor_idxs])
            
            # GNN spatial weight adds 15% diffusion linkage
            propagated_scores[name] = float(np.clip(original * 0.65 + neighbor_mean_original * 0.2 + spatial_influence * 0.15, 0.0, 1.0))
            
        return propagated_scores
