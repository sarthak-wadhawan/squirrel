"""Inference only: original Model-A float32 weights, no training or PyTorch."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np


@lru_cache(maxsize=2)
def load_frozen_model(model_path: Path, scaler_path: Path):
    weights = json.loads(model_path.read_text())
    scaler = json.loads(scaler_path.read_text())
    if (weights['architecture'] != [20, 8, 1] or
            weights['hidden_activation'] != 'tanh' or
            weights['output_activation'] != 'sigmoid' or not scaler['is_fitted']):
        raise ValueError('Unexpected model or scaler configuration')
    tensors = weights['weights']
    arrays = tuple(np.asarray(tensors[k], dtype=np.float32) for k in
                   ('fc1.weight', 'fc1.bias', 'fc2.weight', 'fc2.bias'))
    mean = np.asarray(scaler['mean'], dtype=np.float64)
    scale = np.asarray(scaler['scale'], dtype=np.float64)
    params = (*arrays, mean, scale)
    if tuple(a.shape for a in params) != ((8, 20), (8,), (1, 8), (1,), (20,), (20,)):
        raise ValueError('Unexpected model or scaler shape')
    if not all(np.isfinite(a).all() for a in params) or np.any(scale <= 0):
        raise ValueError('Invalid trained parameters')
    for a in params:
        a.setflags(write=False)
    return params


def predict_with_frozen_model(params, features):
    w1, b1, w2, b2, mean, scale = params
    x = np.asarray(features, dtype=np.float64)
    if x.shape != (20,) or not np.isfinite(x).all():
        raise ValueError('Expected 20 finite features')
    # Original StandardScaler performs float64 subtraction/division, then
    # torch.FloatTensor casts to float32 before Linear -> tanh -> Linear -> sigmoid.
    x = ((x - mean) / scale).astype(np.float32)
    if not np.isfinite(x).all():
        raise ValueError('Scaled features are not finite')
    hidden = np.tanh(w1 @ x + b1)
    logit = (w2 @ hidden + b2)[0]
    p_up = float(np.float32(1) / (np.float32(1) + np.exp(-logit)))
    direction = 'UP' if p_up >= 0.5 else 'DOWN'
    return {'p_up': p_up, 'p_down': 1.0 - p_up, 'direction': direction,
            'prediction': int(direction == 'UP')}
