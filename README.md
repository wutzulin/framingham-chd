# Framingham 心臟研究：10 年冠心病風險預測

從描述性統計、資料清理到預測模型的完整流程，最後整理成互動網頁報告。

## 主要結果

- 最終模型（L2 logistic regression）在 test set（848 人）的 **AUC 為 0.723，95% CI 0.676–0.769**。
- autoresearch 跑 8 輪，5-fold CV AUC 由 0.723 到 0.728。五折都上升，但每折只多 0.001–0.008，而且模型就是依這五折挑選的，實質改善有限。
- 清理時修改 33 格、沒有刪除任何人，完整列由 3,658 增為 3,686。

這是課堂練習，沒有外部驗證，不可用於臨床決策。

## 報告

**線上版：<https://wutzulin.github.io/framingham-chd/>**

- 最終互動報告：[`reports/final_report_v2.html`](reports/final_report_v2.html)（v1 保留供對照，v2 更正了 CV 增幅的解讀）
- 描述性統計報告：[`reports/descriptive_report_v1.html`](reports/descriptive_report_v1.html)
- 文字回答：[`answers.md`](answers.md)；執行紀錄：[`logs/執行紀錄.md`](logs/執行紀錄.md)

GitHub 上點 HTML 只會看到原始碼。請下載後用瀏覽器打開，或使用 GitHub Pages。

## 資料來源

- 資料：[framingham.csv](https://raw.githubusercontent.com/GauravPadawe/Framingham-Heart-Study/43cda49873de043c4f155e7cde17d6be9a196d0a/framingham.csv)（4,240 筆 × 16 欄）
- 欄位定義：[FraminghamHeartStudy-description.pdf](https://pengdsci.github.io/datasets/FraminghamHeartStudy/FraminghamHeartStudy-description.pdf)
- 原始檔 `data/framingham.csv` 未修改，SHA-256 `2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018`

## 重跑

使用 Python 3.14.7，套件版本鎖在 `requirements.txt`。

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/s01_describe.py                  # 第 1 題
.venv/bin/python src/s02_clean.py                     # 第 2 題
.venv/bin/python src/s03_split.py                     # 切分
.venv/bin/python evaluate.py                          # 最終模型 CV AUC：0.728162
.venv/bin/python src/s04b_cv_folds.py                 # 基準與最終模型逐折比較
.venv/bin/python src/s04_final_test.py --reproduce    # 重算 test AUC 並與已存結果比對
.venv/bin/python src/s05_final_report.py              # 第 4 題
```

- 基準的 CV AUC（0.723108）：`git checkout 910c04b -- model.py` 後執行 `evaluate.py`，看完用 `git checkout HEAD -- model.py` 還原。
- `guard.py` 只供 autoresearch 期間使用。test 用過之後它會故意回報失敗，防止再調模型。
- 報告的 GitHub 連結取自 `repo_url.txt`。

## 結構

| 路徑 | 內容 |
|---|---|
| `src/` | 各題程式 |
| `QC/` | 清理後資料、修改紀錄、逐格明細 |
| `model.py`、`evaluate.py`、`guard.py` | 模型、評分、守門 |
| `autoresearch/` | 各輪紀錄 |
| `outputs/` | 程式輸出的數字（報告由此產生） |
