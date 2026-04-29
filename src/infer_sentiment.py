# src/infer_sentiment.py
from __future__ import annotations
from pathlib import Path
from typing import List
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

class SentimentInfer:
    def __init__(self, model_dir: str | Path, device: str | None = None):
        self.model_dir = str(model_dir)
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_dir)
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = device
        self.model.to(self.device)
        self.model.eval()

    @torch.no_grad()
    def predict_neg_prob(self, texts: List[str], max_length: int = 128, batch_size: int = 64) -> np.ndarray:
        """
        返回每条文本属于 label=0(负面) 的概率（假设你的训练中 0=neg, 1=pos）
        如果你训练标签相反，可在这里交换 probs[:,1]/probs[:,0]
        """
        probs_all = []
        n = len(texts)
        for i in range(0, n, batch_size):
            batch = texts[i:i+batch_size]
            enc = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt"
            )
            enc = {k: v.to(self.device) for k, v in enc.items()}
            logits = self.model(**enc).logits
            probs = torch.softmax(logits, dim=-1).detach().cpu().numpy()  # (B,2)
            neg_prob = probs[:, 0]  # label=0
            probs_all.append(neg_prob)
        return np.concatenate(probs_all, axis=0)
