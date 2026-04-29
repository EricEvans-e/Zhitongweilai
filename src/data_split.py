# src/data_split.py
import pandas as pd
from sklearn.model_selection import train_test_split

def stratified_split(df: pd.DataFrame, seed: int = 42):
    """
    分层划分 8/1/1
    """
    train_df, temp_df = train_test_split(
        df, test_size=0.2, random_state=seed, stratify=df["label"]
    )
    val_df, test_df = train_test_split(
        temp_df, test_size=0.5, random_state=seed, stratify=temp_df["label"]
    )
    return train_df.reset_index(drop=True), val_df.reset_index(drop=True), test_df.reset_index(drop=True)
