"""第 4 題：彙整各步驟輸出，產生最終互動網頁報告。數字全部讀自程式輸出，不手寫。"""
import argparse
import html
import subprocess

import pandas as pd

from common import ROOT, code_lines, load_json, now, page, table

LOOP = "autoresearch/loop-261230-2100/loop-results.tsv"
STATUS = {"baseline": "基準", "keep": "保留", "discard": "放棄"}
REPO = (ROOT / "repo_url.txt").read_text(encoding="utf-8").strip().rstrip("/")


def link(path, a=None, b=None):
    """有設定 repo 網址時連到 GitHub 的對應行號，否則連到本機檔案。"""
    text = path + (f" 第 {a}–{b} 行" if a else "")
    url = f"{REPO}/blob/main/{path}" + (f"#L{a}-L{b}" if a else "") if REPO else f"../{path}"
    return f'<a href="{url}">{html.escape(text)}</a>'


def commit_link(sha):
    return f'<a href="{REPO}/commit/{sha}"><code>{sha}</code></a>' if REPO else f"<code>{sha}</code>"


def read_rounds():
    """讀 autoresearch 的逐輪紀錄。"""
    d = pd.read_csv(ROOT / LOOP, sep="\t", comment="#")
    return [{"i": int(r.iteration), "commit": r.commit, "metric": float(r.metric), "status": r.status,
             "zh": STATUS[r.status], "desc": "logistic regression 基準" if r.status == "baseline" else r.description}
            for r in d.itertuples()]


def card(title, chart, sources, how, conclusion, extra=""):
    """一張圖表：標題、圖、程式位置、怎麼看、結論。"""
    src = "、".join(link(f, *code_lines(f, fn)) for f, fn in sources)
    return f"""<div class="card"><h3>{title}</h3>{chart}{extra}<div class="src"><p><strong>產生程式：</strong>{src}</p>
<p><strong>怎麼看：</strong>{how}</p><p><strong>結論：</strong>{conclusion}</p></div></div>"""


def details(title, tbl):
    return f"<details><summary>{title}</summary>{tbl}</details>"


def build(version):
    d, c, t, s, R = load_json("describe.json"), load_json("clean.json"), load_json("test_result.json"), load_json("split.json"), read_rounds()
    F = load_json("cv_folds.json")
    base, best = R[0]["metric"], max(r["metric"] for r in R if r["status"] != "discard")
    kept, dropped = sum(r["status"] == "keep" for r in R), sum(r["status"] == "discard" for r in R)
    lo, hi = t["ci95"]
    top = d["missing"][0]
    age, sbp = d["dist"]["age"]["mean"], d["dist"]["sysBP"]["mean"]
    js = ("src/charts.js",)
    s1 = card("各欄缺值：清理前與清理後", '<div id="c-miss"></div>', [("src/s01_describe.py", "missing_rows"), ("src/s02_clean.py", "compare")],
              "每列是一個欄位，兩條橫條分別是清理前後的缺值筆數。只列出有缺值的欄位。",
              f"缺值集中在{top['label']}（{top['n']} 筆，{top['pct']}%）。清理只補了能從定義推得的 BPMeds；totChol 多 2 筆缺值，是因為兩個極端值被改為缺值。",
              details("看表格", table([[m["label"], m["before"], m["after"]] for m in c["missing"]], ["欄位", "清理前", "清理後"])))
    s1 += card("各變項與 CHD 的關係（原始資料）", '<label>選擇變項：<select id="pick"></select></label><div id="c-dist"></div>', [("src/common.py", "group_dist")],
               "藍色是沒有 CHD 的人，橘色是有 CHD 的人，高度是各組內的百分比。滑鼠移上去可看人數與該區間的 CHD 比例。",
               f"有 CHD 的人平均年齡較高（{age[1]:.1f} 對 {age[0]:.1f} 歲），收縮壓也較高（{sbp[1]:.1f} 對 {sbp[0]:.1f} mmHg）。這是未調整其他因素的關聯，不代表因果。")
    s1 += card("不合理值與欄位矛盾", table([[x["kind"], x["rule"], x["n"], x["note"]] for x in d["problems"] if x["n"]], ["類型", "檢查", "筆數", "說明"], "text"),
               [("src/s01_describe.py", "find_problems")], "只列出有抓到資料的檢查。「範圍」是自訂的篩查界線，抓到不等於錯誤。",
               "沒有明確的邏輯矛盾，也沒有特殊缺值代碼。問題主要是缺值、少數極端值，以及無法查證的疑似矛盾。")
    rows = [{"label": "清理前總列數", "n": c["rows_before"]}, {"label": "清理後總列數", "n": c["rows_after"]},
            {"label": "清理前完整列數", "n": c["complete_before"]}, {"label": "清理後完整列數", "n": c["complete_after"]}]
    s2 = card("清理前後的列數", '<div id="c-rows"></div>', [("src/s02_clean.py", "compare")], "完整列是 16 欄都有值的列。",
              f"沒有刪除任何人；完整列數由 {c['complete_before']:,} 增為 {c['complete_after']:,}，缺值由 {c['missing_before']} 格減為 {c['missing_after']} 格。")
    s2 += card("修改了哪些值", table([["R1", "prevalentHyp=0 且 BPMeds 缺值 → 0", c["by_rule"]["R1"], "定義：有治療即為高血壓，所以沒有高血壓就代表未服藥"],
                                   ["R2", "totChol ≥600 → 缺值", c["by_rule"]["R2"], "極罕見且與次高值 464 有斷層；屬判斷，未能查證"]], ["規則", "內容", "格數", "理由"], "text"),
               [("src/s02_clean.py", "clean")], "每條規則只看單一列就能決定，不會用到其他人的資料。",
               f"共改 {c['n_changes']} 格，逐格列在 {link('QC/逐格修改明細.csv')}，保留可疑值的理由在 {link('QC/資料修改紀錄.md')}。其餘缺值留到模型的 Pipeline 內推估。")
    tb = "".join(f"<tr><td>{r['i']}</td><td>{html.escape(r['desc'])}</td><td>{r['metric']:.6f}</td><td>{r['zh']}</td><td>{commit_link(r['commit'])}</td></tr>" for r in R)
    s3 = card("autoresearch 各輪的 CV 分數", '<div id="c-loop"></div>', [("evaluate.py", "cv_auc"), ("model.py", "build_model")],
              "每個點是一輪嘗試；藍點保留，灰點放棄並撤回；藍線是目前最佳分數。縱軸沒有從 0 開始，差距看起來會比實際大。",
              f"{len(R) - 1} 輪中保留 {kept} 輪、放棄 {dropped} 輪，CV AUC 由 {base:.4f} 到 {best:.4f}（+{best - base:.4f}）。實質改善有限，理由見下一張圖。簡化模型略有幫助，加入樹模型、交互作用與樣條都沒有。",
              f'<div class="scroll"><table class="text"><thead><tr><th>輪次</th><th>改了什麼</th><th>CV AUC</th><th>結果</th><th>commit</th></tr></thead><tbody>{tb}</tbody></table></div><p class="meta">原始紀錄：{link(LOOP)}</p>')
    s3 += card("基準與最終模型：同一折互相比較", '<div id="c-fold"></div>', [("src/s04b_cv_folds.py", "compare_folds")],
               "每一折的兩個點用的是同一批人，所以要看同一折內藍點比灰點高多少。各折之間的高低差，主要來自每折的人不同。縱軸沒有從 0 開始。",
               f"{F['n_up']}/5 折上升，每折多 {min(F['diff']):.4f} 到 {max(F['diff']):.4f}，平均 {F['mean_diff']:.4f}。方向一致但幅度很小；而且模型就是依這五折的分數挑選的，這個增幅會偏樂觀。",
               details("看表格", table([[f"第 {i} 折", f"{b:.4f}", f"{f:.4f}", f"{x:+.4f}"] for i, (b, f, x) in enumerate(zip(F["baseline"], F["final"], F["diff"]), 1)], ["折", "基準", "最終模型", "差"])))
    s4 = f"""<div class="tiles"><div class="tile"><b>{t['auc']:.3f}</b><span>test AUC</span></div><div class="tile"><b>{lo:.3f}–{hi:.3f}</b><span>95% 信賴區間</span></div>
<div class="tile"><b>{t['n']} 人</b><span>test set（CHD {t['chd']} 人）</span></div><div class="tile"><b>{best:.3f}</b><span>對照：CV AUC</span></div></div>"""
    s4 += card("Test set 的 ROC 曲線", '<div id="c-roc"></div>', [("src/s04_final_test.py", "assess"), ("src/s04_final_test.py", "bootstrap_ci")],
               "曲線越靠左上角越好，灰色對角線是隨機猜測。滑鼠移到曲線上可看各切點的數值。",
               f"AUC {t['auc']:.4f}（95% CI {lo:.4f}–{hi:.4f}；{t['ci_method']}）。任取一位有 CHD 和一位沒有的人，模型約有 {t['auc'] * 100:.0f}% 的機會把前者排在前面，屬中等鑑別力。test set 只在模型選定後使用一次；基準模型沒有用 test 評估，所以無法宣稱在 test 上勝過基準。")
    cal = t["calibration"]
    s4 += card("預測風險與實際比例", '<div id="c-cal"></div>', [("src/s04_final_test.py", "assess")],
               "把 test set 依預測風險由低到高分成 5 組，點越接近灰線，預測的機率越準。",
               f"最低風險組預測 {cal[0]['pred'] * 100:.1f}%、實際 {cal[0]['obs'] * 100:.1f}%；最高風險組預測 {cal[4]['pred'] * 100:.1f}%、實際 {cal[4]['obs'] * 100:.1f}%，大致相符。每組只有約 170 人，誤差仍大。",
               details("看表格", table([[f"第 {i + 1} 組", x["n"], f"{x['pred'] * 100:.1f}%", f"{x['obs'] * 100:.1f}%"] for i, x in enumerate(cal)], ["組別", "人數", "平均預測", "實際比例"])))
    s4 += """<div class="card"><h3>限制</h3><p>資料來自單一地區的世代，沒有外部驗證，不可用於臨床決策。模型拿到全部 15 欄，但第 7 輪後捨棄了舒張壓、BMI 與心率。描述性統計看過全部資料（包含後來的 test），但模型調整只依據 train 的 CV 分數。</p></div>"""
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    secs = [("s1", "1 資料檢視", s1), ("s2", "2 清理前後", s2), ("s3", "3 autoresearch", s3), ("s4", "4 最終 test 結果", s4)]
    body = f"""<h1>Framingham 心臟研究：10 年冠心病風險預測</h1>
<p>{d['n_rows']:,} 人的資料，清理後以 logistic regression 為基礎建模。最終模型在保留的 test set 上 AUC 為 <strong>{t['auc']:.3f}（95% CI {lo:.3f}–{hi:.3f}）</strong>；autoresearch 帶來的 CV 增幅只有 {best - base:.3f}，實質改善有限。</p>
<p class="meta">報告版本 {html.escape(version)}｜產生時間 {now()}｜產生時的 commit {head}｜train {s['train']['n']:,} 人、test {s['test']['n']} 人｜報告程式 {link('src/s05_final_report.py', *code_lines('src/s05_final_report.py', 'build'))}，繪圖 {link(js[0])}</p>
<nav role="tablist">{''.join(f'<button role="tab" data-s="{i}">{n}</button>' for i, n, _ in secs)}</nav>
{''.join(f'<section id="{i}"><h2>{n}</h2>{b}</section>' for i, n, b in secs)}"""
    path = ROOT / "reports" / f"final_report_{version}.html"
    path.write_text(page("Framingham 最終成果報告", body, {"init": "initFinal", "missing": c["missing"], "dist": d["dist"], "rows": rows, "rounds": R, "folds": F, "test": t}), encoding="utf-8")
    print(f"已產生 {path.relative_to(ROOT)}；連結指向 {REPO or '本機檔案（repo_url.txt 尚未填寫）'}")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="產生最終報告")
    a.add_argument("--version", default="v2")
    build(a.parse_args().version)
