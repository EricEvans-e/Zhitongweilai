# src/semantic_embedder.py
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer


@dataclass
class EmbedderConfig:
    model_dir_or_name: str = "BAAI/bge-small-zh-v1.5"
    device: Optional[str] = None  # None -> auto
    fp16: bool = True            # use fp16 on cuda
    trust_remote_code: bool = False  # keep False for safety
    default_max_length: int = 64


class SentenceEmbedder:
    """
    BGE embedding wrapper.
    - For BGE v1.5, it is recommended to use prefixes:
        query: <text>   (for query side)
        passage: <text> (for passage/document side)
    - Use CLS pooling and L2 normalize.
    """
    def __init__(self, model_dir_or_name: str, device: Optional[str] = None, fp16: bool = True):
        self.cfg = EmbedderConfig(model_dir_or_name=model_dir_or_name, device=device, fp16=fp16)

        if self.cfg.device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = self.cfg.device

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.cfg.model_dir_or_name,
            use_fast=True,
            trust_remote_code=self.cfg.trust_remote_code,
        )
        self.model = AutoModel.from_pretrained(
            self.cfg.model_dir_or_name,
            trust_remote_code=self.cfg.trust_remote_code,
        )

        self.model.eval()
        self.model.to(self.device)

        # fp16 is helpful on RTX 40xx
        self.use_amp = (self.device.startswith("cuda") and self.cfg.fp16)
        if self.use_amp:
            # keep model in fp16 for speed (optional)
            self.model.half()

    def encode_query(self, texts: List[str], max_length: int = 64, batch_size: int = 64, normalize: bool = True) -> np.ndarray:
        return self._encode(texts, prefix="query: ", max_length=max_length, batch_size=batch_size, normalize=normalize)

    def encode_passage(self, texts: List[str], max_length: int = 64, batch_size: int = 128, normalize: bool = True) -> np.ndarray:
        return self._encode(texts, prefix="passage: ", max_length=max_length, batch_size=batch_size, normalize=normalize)

    def encode(self, texts: List[str], max_length: int = 64, batch_size: int = 64, normalize: bool = True, role: Optional[str] = None) -> np.ndarray:
        # backward-compatible interface
        if role == "query":
            return self.encode_query(texts, max_length=max_length, batch_size=batch_size, normalize=normalize)
        if role == "passage":
            return self.encode_passage(texts, max_length=max_length, batch_size=batch_size, normalize=normalize)
        return self._encode(texts, prefix="", max_length=max_length, batch_size=batch_size, normalize=normalize)

    @torch.inference_mode()
    def _encode(self, texts: List[str], prefix: str, max_length: int, batch_size: int, normalize: bool) -> np.ndarray:
        if not texts:
            return np.zeros((0, 768), dtype=np.float32)

        # clean + prefix
        inputs = [(prefix + str(t).strip()) for t in texts]

        all_vecs: List[np.ndarray] = []
        for i in range(0, len(inputs), batch_size):
            batch = inputs[i:i + batch_size]
            tok = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            tok = {k: v.to(self.device) for k, v in tok.items()}

            if self.use_amp:
                    # 'cuda' 指定设备类型
                    with torch.amp.autocast('cuda', dtype=torch.float16):                    out = self.model(**tok)
                    vec = out.last_hidden_state[:, 0]  # CLS
            else:
                out = self.model(**tok)
                vec = out.last_hidden_state[:, 0]  # CLS

            if normalize:
                vec = F.normalize(vec, p=2, dim=1)

            all_vecs.append(vec.detach().float().cpu().numpy())

        return np.concatenate(all_vecs, axis=0).astype(np.float32)
