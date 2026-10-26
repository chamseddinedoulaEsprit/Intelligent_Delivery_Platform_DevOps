"""Exact inference attention in query blocks, without quadratic peak storage."""


def bounded_attention(module, query, key, value, attention_mask, dropout=0.0,
                      scaling=None, is_causal=None, **kwargs):
    import torch
    if dropout:
        raise ValueError('Inference-only attention requires zero dropout')
    groups = query.shape[1] // key.shape[1]
    if groups > 1:
        key = key.repeat_interleave(groups, dim=1)
        value = value.repeat_interleave(groups, dim=1)
    qlen, klen = query.shape[-2], key.shape[-2]
    scale = scaling if scaling is not None else query.shape[-1] ** -0.5
    if is_causal is None:
        is_causal = qlen > 1 and attention_mask is None and getattr(module,'is_causal',True)
    output = torch.empty_like(query)
    for start in range(0, qlen, 128):
        end = min(start+128, qlen)
        scores = torch.matmul(query[:,:,start:end,:], key.transpose(-2,-1)) * scale
        if attention_mask is not None:
            mask = attention_mask[..., :klen]
            if mask.shape[-2] != 1:
                mask = mask[..., start:end, :]
            if mask.dtype == torch.bool:
                scores = scores.masked_fill(~mask, float('-inf'))
            else:
                scores = scores + mask
        elif is_causal:
            qpos = torch.arange(start,end,device=query.device) + klen-qlen
            kpos = torch.arange(klen,device=query.device)
            scores = scores.masked_fill(kpos[None,:] > qpos[:,None], float('-inf'))
        weights = torch.softmax(scores, dim=-1, dtype=torch.float32).to(query.dtype)
        weights = torch.nan_to_num(weights, nan=0.0)
        output[:,:,start:end,:] = torch.matmul(weights, value)
        del scores, weights
    return output.transpose(1,2).contiguous(), None
