"""共用工具：路徑、讀檔（含原始檔檢查）、程式碼位置、網頁外殼。"""
import ast
import hashlib
import html
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "framingham.csv"
RAW_SHA = "2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018"
CLEAN = ROOT / "QC" / "framingham_clean_v1.csv"
OUT = ROOT / "outputs"
TARGET = "TenYearCHD"

LABELS = {
    "male": "性別（1=男）", "age": "年齡（歲）", "education": "教育程度（1–4）",
    "currentSmoker": "目前吸菸", "cigsPerDay": "每日吸菸支數", "BPMeds": "服用降血壓藥",
    "prevalentStroke": "曾中風", "prevalentHyp": "高血壓", "diabetes": "糖尿病",
    "totChol": "總膽固醇（mg/dL）", "sysBP": "收縮壓（mmHg）", "diaBP": "舒張壓（mmHg）",
    "BMI": "BMI（kg/m²）", "heartRate": "心率（次/分）", "glucose": "血糖（mg/dL）",
    TARGET: "10 年冠心病風險",
}
CATEGORICAL = ["male", "education", "currentSmoker", "BPMeds", "prevalentStroke", "prevalentHyp", "diabetes"]
NUMERIC = ["age", "cigsPerDay", "totChol", "sysBP", "diaBP", "BMI", "heartRate", "glucose"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_raw():
    """讀原始檔；雜湊值不符就停止，避免用到被改過的資料。"""
    if sha256(RAW) != RAW_SHA:
        raise SystemExit("錯誤：data/framingham.csv 的 SHA-256 與下載時不同，原始檔可能被改過。")
    return pd.read_csv(RAW)


def save_json(name, obj):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_json(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def now():
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def code_lines(file, func):
    """用 ast 找出函式的起訖行號，避免手寫行號過期。"""
    for node in ast.walk(ast.parse((ROOT / file).read_text(encoding="utf-8"))):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == func:
            return node.lineno, node.end_lineno
    raise SystemExit(f"錯誤：在 {file} 找不到 {func}")


def page(title, body, data):
    """組成單一 HTML 檔；圖表程式與資料都內嵌，離線也能開。"""
    src = Path(__file__).parent
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{(src / 'report.css').read_text(encoding='utf-8')}</style></head>
<body><main>{body}</main><div id="tip" role="status"></div>
<script>const DATA={payload};
{(src / 'charts.js').read_text(encoding='utf-8')}</script></body></html>
"""


def table(rows, head, cls=""):
    """產生 HTML 表格；數字欄靠右由 CSS 處理。"""
    th = "".join(f"<th>{html.escape(str(h))}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def group_dist(df):
    """各變項依 TenYearCHD 分組的分布：數值欄用等寬分箱，類別欄用各類別占比。"""
    import numpy as np
    out = {}
    for c in NUMERIC + CATEGORICAL:
        s = df[[c, TARGET]].dropna()
        if c in CATEGORICAL:
            keys = sorted(s[c].unique())
            cats = [f"{k:g}" for k in keys]
            counts = [[int(((s[TARGET] == g) & (s[c] == k)).sum()) for k in keys] for g in (0, 1)]
        else:
            edges = np.histogram_bin_edges(s[c], bins=16)
            cats = [f"{a:.4g}–{b:.4g}" for a, b in zip(edges[:-1], edges[1:])]
            counts = [np.histogram(s.loc[s[TARGET] == g, c], bins=edges)[0].tolist() for g in (0, 1)]
        out[c] = {"label": LABELS[c], "cats": cats, "counts": counts,
                  "n": [sum(x) for x in counts], "missing": int(df[c].isna().sum()),
                  "mean": [round(float(s.loc[s[TARGET] == g, c].mean()), 3) for g in (0, 1)]}
    return out
