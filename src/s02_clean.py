"""第 2 題：清理資料，另存到 QC/。原始檔只讀不寫。

這裡只做「看單一列就能決定」的修正，不做平均值、中位數或模型推估；
那些推估要等切完 train / test 後，放在模型的 Pipeline 內做。
"""
import pandas as pd

from common import CLEAN, LABELS, RAW, RAW_SHA, ROOT, load_raw, save_json, sha256

CHOL_LIMIT = 600
DETAIL = ROOT / "QC" / "逐格修改明細.csv"
LOG = ROOT / "QC" / "資料修改紀錄.md"


def clean(df):
    """套用兩條規則，回傳清理後資料與逐格明細。"""
    out, changes = df.copy(), []

    def change(mask, col, new, rule, why):
        for i in df.index[mask]:
            old = df.at[i, col]
            changes.append({"原始資料列號": i + 1, "CSV檔案行號": i + 2, "欄位": col,
                            "原值": "NA" if pd.isna(old) else f"{old:g}", "新值": "NA" if pd.isna(new) else f"{new:g}",
                            "規則": rule, "理由": why})
        out.loc[mask, col] = new

    change((df.prevalentHyp == 0) & df.BPMeds.isna(), "BPMeds", 0.0, "R1",
           "定義檔：有接受治療即為高血壓；prevalentHyp=0 表示未受治療，故未服降壓藥")
    change(df.totChol >= CHOL_LIMIT, "totChol", float("nan"), "R2",
           "總膽固醇 ≥600 mg/dL 極罕見，且與次高值 464 有明顯斷層，疑為輸入或檢驗錯誤")
    return out, changes


def write_clean(df):
    """整數欄寫成整數、缺值寫成 NA，格式與原始檔一致。"""
    x = df.copy()
    for c in x.columns:
        if (x[c].dropna() % 1 == 0).all():
            x[c] = x[c].astype("Int64")
    x.to_csv(CLEAN, index=False, na_rep="NA", lineterminator="\n")


def compare(raw, new, changes):
    """清理前後比較。"""
    miss = [{"col": c, "label": LABELS[c], "before": int(raw[c].isna().sum()), "after": int(new[c].isna().sum())}
            for c in raw.columns if raw[c].isna().any() or new[c].isna().any()]
    return {"rows_before": len(raw), "rows_after": len(new),
            "complete_before": int(raw.notna().all(axis=1).sum()), "complete_after": int(new.notna().all(axis=1).sum()),
            "missing_before": int(raw.isna().sum().sum()), "missing_after": int(new.isna().sum().sum()),
            "n_changes": len(changes), "by_rule": pd.Series([c["規則"] for c in changes]).value_counts().sort_index().to_dict(),
            "missing": miss, "clean_sha256": sha256(CLEAN)}


def verify(raw, changes):
    """重新讀檔，逐格比對：不同的格子必須剛好等於明細所列。"""
    new = pd.read_csv(CLEAN)
    diff = ~((raw == new) | (raw.isna() & new.isna()))
    found = {(int(i) + 1, c) for c in raw.columns for i in raw.index[diff[c]]}
    assert found == {(c["原始資料列號"], c["欄位"]) for c in changes}, "明細與實際差異不一致"
    assert sha256(RAW) == RAW_SHA, "原始檔被改動"
    return new


def main():
    raw = load_raw()
    new, changes = clean(raw)
    write_clean(new)
    pd.DataFrame(changes).to_csv(DETAIL, index=False, encoding="utf-8-sig", lineterminator="\n")
    r = compare(raw, verify(raw, changes), changes)
    save_json("clean.json", r)
    rows = "\n".join(f"| {m['col']} | {m['before']} | {m['after']} |" for m in r["missing"])
    LOG.write_text(f"""# 資料修改紀錄

- 原始檔：`data/framingham.csv`（SHA-256 `{RAW_SHA}`，未修改）
- 清理後：`QC/framingham_clean_v1.csv`（SHA-256 `{r['clean_sha256']}`）
- 程式：`src/s02_clean.py`；每一格的修改見 `QC/逐格修改明細.csv`（共 {len(changes)} 格）

## 有修改的值

| 規則 | 條件 | 處理 | 格數 | 理由 |
|---|---|---|---|---|
| R1 | prevalentHyp = 0 且 BPMeds 缺值 | 補 0 | {r['by_rule']['R1']} | 定義檔說「有治療即為高血壓」，所以沒有高血壓就代表沒有服藥。實際資料中 BPMeds=1 且 prevalentHyp=0 為 0 筆，與此一致 |
| R2 | totChol ≥ {CHOL_LIMIT}（600、696） | 改為缺值 | {r['by_rule']['R2']} | 極罕見，且次高值只有 464。這是判斷，不是確定的錯誤；嚴重家族性高膽固醇血症仍有可能出現這種值 |

## 可疑但保留的值

| 可疑值 | 筆數 | 保留理由 |
|---|---|---|
| sysBP = 295 | 1 | 同一人舒張壓 135，兩者一致；嚴重高血壓可能出現，且此人 prevalentHyp=1 |
| diaBP = 142.5 | 1 | 同一人收縮壓 243，兩者一致 |
| BMI = 51.28、56.8 | 2 | 重度肥胖可達到；沒有身高體重可以查證 |
| heartRate = 140、143 | 2 | 心搏過速可達到 |
| glucose 40–44（5 筆）、368–394（5 筆） | 10 | 低血糖與未控制的糖尿病可達到；血糖 ≥200 者全部 diabetes=1 |
| 血壓 ≥140/90 但 prevalentHyp=0 | 318 | 定義檔沒有給血壓門檻，單次偏高不等於診斷，不能擅自改診斷欄 |
| 血壓 <140/90、未服藥但 prevalentHyp=1 | 98 | 可能以其他次量測判定，無法查證 |
| 血糖 126–199 但 diabetes=0 | 22 | 資料沒有註明是否空腹 |

## 維持缺值的欄位

其餘缺值不在這一步補。例如 29 位吸菸者的 cigsPerDay 只知道大於 0，無法推得支數；prevalentHyp=1 且 BPMeds 缺值的 22 人也無法推得。
中位數等推估要「從資料學參數」，必須留到切完 train / test 後，在 Pipeline 內只用訓練資料計算。

## 清理前後比較

| 項目 | 清理前 | 清理後 |
|---|---|---|
| 總列數 | {r['rows_before']} | {r['rows_after']} |
| 完整列數 | {r['complete_before']} | {r['complete_after']} |
| 缺值格數 | {r['missing_before']} | {r['missing_after']} |

| 欄位缺值 | 清理前 | 清理後 |
|---|---|---|
{rows}
""", encoding="utf-8")
    print(f"修改 {len(changes)} 格：{r['by_rule']}")
    print(f"完整列數 {r['complete_before']} → {r['complete_after']}；缺值 {r['missing_before']} → {r['missing_after']}")
    print("已逐格比對：清理檔與原始檔的差異與明細完全一致；原始檔未變。")


if __name__ == "__main__":
    main()
