"""評分程式：只用 train.csv 做 5-fold 分層交叉驗證，最後一行輸出平均 AUC。

寫好後不可再改（guard.py 會檢查雜湊值）。
"""
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_score

from model import build_model

TARGET = "TenYearCHD"


def cv_auc():
    df = pd.read_csv(Path(__file__).parent / "model_data" / "train.csv", index_col="row")
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    return cross_val_score(build_model(), df.drop(columns=TARGET), df[TARGET], cv=folds, scoring="roc_auc", error_score="raise")


if __name__ == "__main__":
    s = cv_auc()
    print("各折 AUC：" + "、".join(f"{v:.4f}" for v in s) + f"；標準差 {s.std(ddof=1):.4f}")
    print(f"{s.mean():.6f}")
