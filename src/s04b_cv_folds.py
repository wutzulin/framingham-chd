"""第 3 題補充：基準與最終模型在相同五折上逐折比較。只用 train，不碰 test。"""
import sys

import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from common import ROOT, save_json

sys.path.insert(0, str(ROOT))
import evaluate  # noqa: E402

LOOP = ROOT / "autoresearch" / "loop-261230-2100" / "loop-results.tsv"


def baseline():
    """與 commit 910c04b 的 model.py 相同的基準模型。"""
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000))


def compare_folds():
    """用鎖定的 evaluate.py 評分，並確認平均值與 autoresearch 紀錄相符。"""
    final = evaluate.cv_auc()
    evaluate.build_model = baseline
    base = evaluate.cv_auc()
    log = pd.read_csv(LOOP, sep="\t", comment="#").metric
    assert abs(base.mean() - log.iloc[0]) < 1e-6 and abs(final.mean() - log.iloc[-1]) < 1e-6, "與紀錄不符"
    d = final - base
    save_json("cv_folds.json", {"baseline": base.tolist(), "final": final.tolist(), "diff": d.tolist(), "mean_diff": float(d.mean()),
                                "n_up": int((d > 0).sum()), "sd_final": float(final.std(ddof=1))})
    for i, (b, f) in enumerate(zip(base, final), 1):
        print(f"第 {i} 折：基準 {b:.4f}，最終 {f:.4f}，差 {f - b:+.4f}")
    print(f"平均差 {d.mean():+.4f}；{(d > 0).sum()}/5 折上升")


if __name__ == "__main__":
    compare_folds()
