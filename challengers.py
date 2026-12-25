"""Training-only dependencies stay out of the research server."""
from pathlib import Path
import sys

import numpy as np
import torch
from torch import nn

from model import _fit_weights, _sigmoid

sys.path.insert(0, str(Path(__file__).resolve().parent / '.deps'))
import xgboost as xgb

STEPS, WIDTH, EPOCHS, BATCH = 12, 16, 6, 128
SEEDS = (17, 41)


class SequenceClassifier(nn.Module):
    def __init__(self, architecture, channels):
        super().__init__()
        if architecture == 'lstm':
            self.encoder = nn.LSTM(channels, WIDTH, batch_first=True)
        elif architecture == 'transformer':
            self.input = nn.Linear(channels, WIDTH)
            self.position = nn.Parameter(torch.randn(1, STEPS, WIDTH) * .05)
            self.encoder = nn.TransformerEncoderLayer(
                WIDTH, nhead=4, dim_feedforward=32, dropout=0, activation='gelu', batch_first=True)
        else:
            raise ValueError('Unknown architecture')
        self.output = nn.Linear(WIDTH, 1)

    def forward(self, x):
        if isinstance(self.encoder, nn.LSTM):
            state, _ = self.encoder(x)
        else:
            state = self.encoder(self.input(x) + self.position)
        return self.output(state[:, -1]).squeeze(-1)


def neural(architecture, train, labels, test, seed):
    torch.manual_seed(seed)
    net = SequenceClassifier(architecture, train.size(-1))
    nn.init.constant_(net.output.bias, torch.logit(labels.mean()).item())
    optimizer = torch.optim.AdamW(net.parameters(), lr=.003, weight_decay=.02)
    for _ in range(EPOCHS):
        for batch in torch.randperm(len(train)).split(BATCH):
            optimizer.zero_grad(set_to_none=True)
            loss = nn.functional.binary_cross_entropy_with_logits(net(train[batch]), labels[batch])
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1., error_if_nonfinite=True)
            optimizer.step()
    net.eval()
    with torch.inference_mode():
        return net(test).sigmoid().numpy()


def predict(train, labels, test):
    flat = train.reshape(len(train), -1)
    weights, mean, scale = _fit_weights(flat, labels)
    def scaled(x):
        return np.clip((x.reshape(len(x), -1)-mean)/scale, -4, 4)
    x, z = scaled(train), scaled(test)
    result = {'matched': _sigmoid(z @ weights[1:] + weights[0])}
    booster = xgb.train(dict(objective='binary:logistic', tree_method='hist', max_depth=3,
                             eta=.06, min_child_weight=10, reg_lambda=6, nthread=1, seed=17),
                        xgb.DMatrix(x, label=labels, nthread=1), num_boost_round=40)
    result['xgb'] = booster.inplace_predict(z)
    inputs, future = (torch.tensor(a.reshape(-1, STEPS, train.shape[-1]), dtype=torch.float32)
                      for a in (x, z))
    target = torch.tensor(labels, dtype=torch.float32)
    for arch in ('lstm', 'transformer'):
        runs = [neural(arch, inputs, target, future, seed) for seed in SEEDS]
        result[arch] = np.mean(runs, axis=0)
        result[arch+'Gap'] = np.abs(runs[0]-runs[1])
    if not all(np.isfinite(p).all() and np.all((p>=0)&(p<=1)) for p in result.values()):
        raise ValueError('Invalid model output')
    return result
