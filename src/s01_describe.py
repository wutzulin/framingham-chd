"""第 1 題：用原始資料產生描述性統計與資料問題報告。"""
import argparse
import html

from common import LABELS, NUMERIC, RAW, RAW_SHA, ROOT, TARGET, group_dist, load_raw, now, page, save_json, table

# 合理範圍：用來「標出要人工看的值」，不是自動刪除的標準。
# 這是本專案依生理常識訂的篩查界線，並非欄位定義檔提供。
RANGES = {"age": (18, 110), "cigsPerDay": (0, 80), "totChol": (80, 500), "sysBP": (70, 260),
          "diaBP": (40, 140), "BMI": (13, 50), "heartRate": (35, 130), "glucose": (40, 400)}
CODES = {"male": {0, 1}, "education": {1, 2, 3, 4}, "currentSmoker": {0, 1}, "BPMeds": {0, 1},
         "prevalentStroke": {0, 1}, "prevalentHyp": {0, 1}, "diabetes": {0, 1}, TARGET: {0, 1}}


def summary_rows(df):
    """各欄摘要統計。"""
    rows = []
    for c in df.columns:
        s = df[c]
        rows.append({"col": c, "label": LABELS[c], "n": int(s.notna().sum()), "missing": int(s.isna().sum()),
                     "mean": round(float(s.mean()), 2), "sd": round(float(s.std()), 2), "min": float(s.min()),
                     "q1": float(s.quantile(.25)), "median": float(s.median()), "q3": float(s.quantile(.75)),
                     "max": float(s.max())})
    return rows


def missing_rows(df):
    """各欄缺值筆數與百分比（由多到少）。"""
    m = df.isna().sum().sort_values(ascending=False)
    return [{"col": c, "label": LABELS[c], "n": int(v), "pct": round(v / len(df) * 100, 2)} for c, v in m.items() if v]


def find_problems(df):
    """檢查特殊代碼、超出範圍與欄位矛盾；回傳每項的筆數與說明。"""
    p = []

    def add(kind, rule, mask, note):
        p.append({"kind": kind, "rule": rule, "n": int(mask.sum()), "note": note})

    for c, ok in CODES.items():
        bad = df[c].notna() & ~df[c].isin(ok)
        if bad.any():
            add("代碼", f"{c} 不在定義的代碼內", bad, "")
    add("代碼", "任一類別欄出現定義外的代碼", df[list(CODES)].apply(lambda s: s.notna() & ~s.isin(CODES[s.name])).any(axis=1),
        "類別欄都只有定義內的值")
    add("代碼", "任一欄出現 −9、−1、99、999、9999（特殊缺值碼）",
        (df.drop(columns=["totChol", "sysBP", "diaBP", "heartRate", "glucose"]).isin([-9, -1, 99, 999, 9999]).any(axis=1)
         | df.isin([-9, -1, 999, 9999]).any(axis=1)),
        "血壓、心率、血糖、膽固醇的 99 是正常值，不當代碼；缺值只以字串 NA 表示")
    add("代碼", "生理量測為 0", (df[["totChol", "sysBP", "diaBP", "BMI", "heartRate", "glucose"]] == 0).any(axis=1), "沒有用 0 代表缺值")
    for c in NUMERIC:
        lo, hi = RANGES[c]
        bad = (df[c] < lo) | (df[c] > hi)
        add("範圍", f"{c} 超出 {lo}–{hi}", bad, "值：" + "、".join(f"{v:g}" for v in sorted(df.loc[bad, c])) if bad.any() else "")
    add("矛盾", "收縮壓 ≤ 舒張壓", df.sysBP <= df.diaBP, "")
    add("矛盾", "不吸菸但每日支數 > 0", (df.currentSmoker == 0) & (df.cigsPerDay > 0), "")
    add("矛盾", "吸菸但每日支數 = 0", (df.currentSmoker == 1) & (df.cigsPerDay == 0), "")
    add("不完整", "吸菸但每日支數缺值", (df.currentSmoker == 1) & df.cigsPerDay.isna(), "cigsPerDay 的缺值全都發生在吸菸者")
    add("矛盾", "服降壓藥但高血壓 = 0", (df.BPMeds == 1) & (df.prevalentHyp == 0), "定義：有治療即為高血壓")
    add("不完整", "高血壓 = 0 但 BPMeds 缺值", (df.prevalentHyp == 0) & df.BPMeds.isna(), "依定義可推得未服藥")
    high = (df.sysBP >= 140) | (df.diaBP >= 90)
    add("疑似矛盾", "血壓 ≥ 140/90 但高血壓 = 0", high & (df.prevalentHyp == 0), "定義檔未給血壓門檻，單次血壓偏高也不等於診斷")
    add("疑似矛盾", "血壓 < 140/90、確定未服藥，但高血壓 = 1", ~high & (df.prevalentHyp == 1) & (df.BPMeds == 0), "可能以其他次量測判定")
    add("矛盾", "血糖 ≥ 200 但糖尿病 = 0", (df.glucose >= 200) & (df.diabetes == 0), "")
    add("疑似矛盾", "血糖 126–199 但糖尿病 = 0", df.glucose.between(126, 199.99) & (df.diabetes == 0), "資料未註明是否空腹，不能判定")
    add("重複", "整列完全重複", df.duplicated(), "")
    return p


def build(version):
    df = load_raw()
    res = {"n_rows": len(df), "n_cols": df.shape[1], "complete_rows": int(df.notna().all(axis=1).sum()),
           "missing_cells": int(df.isna().sum().sum()), "chd": int(df[TARGET].sum()),
           "chd_pct": round(float(df[TARGET].mean() * 100), 2), "summary": summary_rows(df),
           "missing": missing_rows(df), "problems": find_problems(df), "dist": group_dist(df)}
    save_json("describe.json", res)
    n_range = sum(x["n"] for x in res["problems"] if x["kind"] == "範圍")
    f = lambda v: f"{v:g}"
    body = f"""<h1>Framingham 心臟研究：描述性統計與資料檢視</h1>
<p class="meta">報告版本 {html.escape(version)}｜資料：原始檔 data/framingham.csv（SHA-256 前 12 碼 {RAW_SHA[:12]}）｜產生時間 {now()}｜程式 src/s01_describe.py</p>
<div class="tiles"><div class="tile"><b>{len(df):,} × {df.shape[1]}</b><span>列 × 欄</span></div>
<div class="tile"><b>{res['chd']} 人</b><span>有 CHD（{res['chd_pct']}%）</span></div>
<div class="tile"><b>{res['missing_cells']} 格</b><span>缺值，分布在 {len(res['missing'])} 欄</span></div>
<div class="tile"><b>{res['complete_rows']:,} 列</b><span>16 欄都有值</span></div>
<div class="tile"><b>{n_range} 格</b><span>超出篩查範圍，待人工判斷</span></div></div>
<h2>依 TenYearCHD 分組的分布</h2><div class="card"><label>選擇變項：<select id="pick"></select></label><div id="c-dist"></div></div>
<h2>遺漏值</h2><div class="card"><div id="c-miss"></div><p class="meta">其餘 9 欄沒有缺值。</p></div>
<h2>不合理值與欄位矛盾</h2><div class="card">{table([[x['kind'], x['rule'], x['n'], x['note']] for x in res['problems']], ['類型', '檢查', '筆數', '說明'], 'text')}
<p class="meta">篩查範圍是本專案自訂的界線，超出只代表需要人工看，不等於錯誤。處理方式見 QC/資料修改紀錄.md。</p></div>
<h2>各欄摘要統計</h2><div class="card">{table([[f"{r['col']}｜{r['label']}", r['n'], r['missing'], r['mean'], r['sd'], f(r['min']), f(r['q1']), f(r['median']), f(r['q3']), f(r['max'])] for r in res['summary']], ['欄位', '有效', '缺值', '平均', '標準差', '最小', 'Q1', '中位數', 'Q3', '最大'])}
<p class="meta">0/1 欄位的平均就是「1」的比例。</p></div>"""
    path = ROOT / "reports" / f"descriptive_report_{version}.html"
    if path.exists():
        print(f"提醒：{path.name} 已存在，將以相同版本重新產生；內容有改動時請換版本號。")
    path.write_text(page("Framingham 描述性統計報告", body, {"init": "initDescribe", "missing": res["missing"], "dist": res["dist"]}), encoding="utf-8")
    print(f"已產生 {path.relative_to(ROOT)}")
    for x in res["problems"]:
        print(f"  [{x['kind']}] {x['rule']}：{x['n']} 筆 {x['note']}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="產生描述性統計報告")
    a.add_argument("--version", default="v1")
    build(a.parse_args().version)
