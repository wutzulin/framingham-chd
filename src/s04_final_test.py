"""第 3 題：最終模型在 test set 的唯一一次評估。

正式執行：python src/s04_final_test.py            （結果已存在就拒絕再跑）
流程試跑：python src/s04_final_test.py --dry-run   （只用 train 內部切分，不碰 test）
老師重現：python src/s04_final_test.py --reproduce （重算並與已存結果比對，不覆寫）
"""
import argparse
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

from common import OUT, ROOT, TARGET, load_json, save_json, sha256

sys.path.insert(0, str(ROOT))
from model import build_model  # noqa: E402

N_BOOT, SEED = 5000, 20261230


def bootstrap_ci(y, p):
    """分層 bootstrap（有／無 CHD 各自重抽）的 AUC 95% 百分位信賴區間。"""
    rng = np.random.default_rng(SEED)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    aucs = []
    for _ in range(N_BOOT):
        i = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
        aucs.append(roc_auc_score(y[i], p[i]))
    return [float(v) for v in np.percentile(aucs, [2.5, 97.5])]


def assess(train, test):
    """用全部 train 訓練，對 test 預測一次，計算 AUC、95% CI、ROC 與校準。"""
    model = build_model().fit(train.drop(columns=TARGET), train[TARGET])
    p = model.predict_proba(test.drop(columns=TARGET))[:, 1]
    y = test[TARGET].to_numpy()
    fpr, tpr, _ = roc_curve(y, p)
    group = pd.qcut(p, 5, labels=False)
    cal = [{"n": int((group == g).sum()), "pred": float(p[group == g].mean()), "obs": float(y[group == g].mean())} for g in range(5)]
    res = {"n": len(y), "chd": int(y.sum()), "auc": float(roc_auc_score(y, p)), "ci95": bootstrap_ci(y, p),
           "ci_method": f"分層 bootstrap {N_BOOT} 次，百分位法，種子 {SEED}", "model_sha256": sha256(ROOT / "model.py"),
           "roc": [[round(float(a), 5), round(float(b), 5)] for a, b in zip(fpr, tpr)], "calibration": cal}
    return res, pd.DataFrame({"row": test.index, TARGET: y, "pred": p})


def main():
    a = argparse.ArgumentParser(description="最終模型的 test 評估")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--reproduce", action="store_true")
    a = a.parse_args()
    read = lambda n: pd.read_csv(ROOT / "model_data" / f"{n}.csv", index_col="row")
    train, done = read("train"), (OUT / "test_result.json").exists()
    if a.dry_run:
        tr, te = train_test_split(train, test_size=.2, stratify=train[TARGET], random_state=1)
        r, _ = assess(tr, te)
        print(f"試跑（只用 train）：n={r['n']}，AUC {r['auc']:.4f}，流程正常")
        return
    if done != a.reproduce:
        raise SystemExit("拒絕執行：test set 已用過一次。要重現請加 --reproduce。" if done else "還沒有正式結果可以比對。")
    r, pred = assess(train, read("test"))
    if a.reproduce:
        old = load_json("test_result.json")
        same = abs(old["auc"] - r["auc"]) < 1e-9 and np.allclose(old["ci95"], r["ci95"])
        print(f"重現 AUC {r['auc']:.6f}；與已存結果{'一致' if same else '不一致'}")
        sys.exit(not same)
    save_json("test_result.json", r)
    pred.to_csv(OUT / "test_predictions.csv", index=False, lineterminator="\n")
    print(f"test n={r['n']}（CHD {r['chd']}）；AUC {r['auc']:.4f}；95% CI {r['ci95'][0]:.4f}–{r['ci95'][1]:.4f}")


if __name__ == "__main__":
    main()
