"""GME 30 architecture excerpt. Requires PyTorch, CUDA and prepared tensors."""
import torch
from torch import nn
import torch.nn.functional as F


class Student(nn.Module):
    """Inputs are 2,848 student features, including two projected expert outputs."""

    def __init__(self):
        super().__init__()
        self.enc = nn.Sequential(
            nn.Linear(2848, 512), nn.LayerNorm(512), nn.GELU(),
            nn.Linear(512, 384), nn.LayerNorm(384),
        )
        self.layers = nn.Linear(384, 40 * 96)
        self.merge = nn.Linear(40 * 96, 384, bias=False)
        self.read = nn.Sequential(nn.LayerNorm(384), nn.Linear(384, 5120, bias=False))
        self.initial = nn.Sequential(
            nn.Linear(384, 256), nn.GELU(), nn.Linear(256, 5120, bias=False)
        )
        self.feedback = nn.Linear(5120, 384, bias=False)

    def forward(self, x, first, age, head, birth):
        """head contains 129,280 frozen unit rows in float16. age starts at zero."""
        b = self.enc(x)
        anchor = F.normalize(self.initial(self.enc(first)), dim=1)
        if birth:
            b = b + self.feedback(anchor * 70) * torch.exp(-age[:, None] / 6)
        states = self.layers(b)
        y = F.normalize(self.read(b + self.merge(states)), dim=-1)
        return (y.half() @ head.T).float() * 70, states.view(-1, 40, 96), anchor


def training_input(clean, corrupted, captured, age, epoch, repair):
    """corrupted holds features recomputed after replacing token zero with ID 42."""
    result = clean.clone()
    if repair and epoch % 2:
        mask = captured & (age >= 1) & (age <= 4)
        result[mask] = corrupted[mask]
    return result


def objective(output, ids, age, mask, soft, projected, first_target, birth):
    """Only soft, projected and first_target are sliced to captured rows beforehand."""
    logits, states, anchor = output
    ce = F.cross_entropy(logits, ids, reduction="none")
    if birth:
        ce = ce * (1 + 2 * (age == 0).float())
    loss = ce.mean()
    if mask.any():
        logp = F.log_softmax(logits[mask] / 1.5, dim=1)
        loss = loss - 0.25 * (logp * soft).sum(1).mean()
        loss = loss + 2 * (1 - F.cosine_similarity(states[mask], projected, dim=-1).mean())
        if birth:
            loss = loss + 2 * (1 - (anchor[mask] * first_target).sum(1).mean())
    return loss
