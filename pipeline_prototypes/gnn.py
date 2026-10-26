"""A small GraphSAGE candidate, never trained without observed snapshots.

Pure PyTorch implementation: optional torch_geometric not required. Comparison
must use the same snapshots, temporal/repository holdout and pre-decision features.
"""


def make_graphsage(input_features, hidden=32):
    import torch
    from torch import nn
    class GraphSAGE(nn.Module):
        def __init__(self):
            super().__init__()
            self.first = nn.Linear(2 * input_features, hidden)
            self.second = nn.Linear(2 * hidden, 1)

        @staticmethod
        def neighbors(x, edge_index):
            source, destination = edge_index
            aggregate = torch.zeros_like(x)
            aggregate.index_add_(0, destination, x[source])
            counts = torch.zeros(x.shape[0], 1, device=x.device, dtype=x.dtype)
            counts.index_add_(0, destination, torch.ones(len(destination), 1, device=x.device, dtype=x.dtype))
            return aggregate / counts.clamp(min=1)

        def forward(self, x, edge_index):
            hidden = torch.relu(self.first(torch.cat([x, self.neighbors(x, edge_index)], dim=1)))
            return self.second(torch.cat([hidden, self.neighbors(hidden, edge_index)], dim=1)).squeeze(-1)
    return GraphSAGE()


def campaign_admissible(rows):
    from .observed_data import validate_rows
    valid, rejected = validate_rows(rows, 'risk_propagation')
    if len(valid) < 200:
        return {'status': 'needs_data', 'observed_rows': len(valid), 'rejected': rejected,
                'missing': ['at_least_200_observed_snapshots', 'disjoint_project_and_temporal_holdouts'],
                'gnn_trained': False, 'classical_comparison_executed': False}
    return {'status': 'requires_partition_audit', 'observed_rows': len(valid), 'rejected': rejected,
            'gnn_trained': False, 'classical_comparison_executed': False}
