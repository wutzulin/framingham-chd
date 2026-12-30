"""第 3 題：切出 20% test set（依 TenYearCHD 分層，固定種子）。切分前不做任何推估。"""
import pandas as pd
from sklearn.model_selection import train_test_split

from common import CLEAN, ROOT, TARGET, save_json, sha256

SEED = 20261230


def split():
    df = pd.read_csv(CLEAN)
    tr, te = train_test_split(df, test_size=0.2, stratify=df[TARGET], random_state=SEED)
    info = {"seed": SEED}
    for name, part in (("train", tr), ("test", te)):
        path = ROOT / "model_data" / f"{name}.csv"
        part.sort_index().to_csv(path, index_label="row", na_rep="NA", lineterminator="\n")
        info[name] = {"n": len(part), "chd": int(part[TARGET].sum()), "sha256": sha256(path)}
    assert not set(tr.index) & set(te.index), "train 與 test 有重疊"
    save_json("split.json", info)
    print(f"train {info['train']['n']} 筆（CHD {info['train']['chd']}）；test {info['test']['n']} 筆（CHD {info['test']['chd']}）；無重疊")


if __name__ == "__main__":
    split()
