# src/train_mlm.py
from __future__ import annotations
from pathlib import Path
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForMaskedLM,
    Trainer,
    TrainingArguments,
    DataCollatorForLanguageModeling
)
from .hf_datasets import LineByLineTextDataset

def train_mlm_encoder(
    corpus_lines: list[str],
    base_model: str,
    out_encoder_dir: Path,
    max_length: int,
    batch_size: int,
    epochs: int,
    seed: int
) -> Path:
    out_encoder_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir = out_encoder_dir.parent / "mlm_ckpt"
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(base_model)
    model = AutoModelForMaskedLM.from_pretrained(base_model)

    ds = LineByLineTextDataset(corpus_lines, tokenizer, max_length=max_length)
    collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=True, mlm_probability=0.15)

    args = TrainingArguments(
        output_dir=str(ckpt_dir),
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        fp16=torch.cuda.is_available(),
        logging_steps=100,
        save_steps=500,
        save_total_limit=2,
        report_to="none",
        seed=seed,
        dataloader_num_workers=4,
        dataloader_pin_memory=True
    )

    trainer = Trainer(model=model, args=args, train_dataset=ds, data_collator=collator)
    trainer.train()

    # 保存 encoder（base_model）
    model.base_model.save_pretrained(str(out_encoder_dir))
    tokenizer.save_pretrained(str(out_encoder_dir))
    return out_encoder_dir
