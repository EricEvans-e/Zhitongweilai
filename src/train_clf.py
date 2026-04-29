# src/train_clf.py
from __future__ import annotations
from pathlib import Path
import numpy as np
import torch
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments
)

from .hf_datasets import TextClsDataset

def _compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        "accuracy": accuracy_score(labels, preds),
        "f1": f1_score(labels, preds),
        "precision": precision_score(labels, preds),
        "recall": recall_score(labels, preds),
    }

def train_classifier(
    train_texts: list[str], train_labels: list[int],
    val_texts: list[str], val_labels: list[int],
    base_model_or_dir: str,
    out_dir: Path,
    max_length: int,
    batch_size: int,
    epochs: int,
    lr: float,
    seed: int
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(base_model_or_dir)
    model = AutoModelForSequenceClassification.from_pretrained(base_model_or_dir, num_labels=2)

    train_ds = TextClsDataset(train_texts, train_labels, tokenizer, max_length=max_length)
    val_ds = TextClsDataset(val_texts, val_labels, tokenizer, max_length=max_length)

    args = TrainingArguments(
        output_dir=str(out_dir),
        num_train_epochs=epochs,
        learning_rate=lr,

        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size * 2,

        fp16=torch.cuda.is_available(),
        gradient_accumulation_steps=1,

        eval_strategy="steps",
        eval_steps=500,
        logging_steps=100,

        save_steps=500,
        save_total_limit=2,

        load_best_model_at_end=True,
        metric_for_best_model="f1",

        report_to="none",
        seed=seed,
        dataloader_num_workers=4,
        dataloader_pin_memory=True
    )

    print("CUDA available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        compute_metrics=_compute_metrics
    )
    trainer.train()
    trainer.save_model(str(out_dir))
    tokenizer.save_pretrained(str(out_dir))
    return out_dir

def evaluate_classifier(
    model_dir: Path,
    test_texts: list[str],
    test_labels: list[int],
    max_length: int
) -> dict:
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
    model = AutoModelForSequenceClassification.from_pretrained(str(model_dir))

    test_ds = TextClsDataset(test_texts, test_labels, tokenizer, max_length=max_length)

    args = TrainingArguments(
        output_dir=str(model_dir / "_eval_tmp"),
        per_device_eval_batch_size=64,
        fp16=torch.cuda.is_available(),
        report_to="none"
    )

    trainer = Trainer(model=model, args=args, eval_dataset=test_ds, compute_metrics=_compute_metrics)
    metrics = trainer.evaluate()
    return metrics
