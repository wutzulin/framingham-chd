# 實作題文字回答

- GitHub repo：<https://github.com/wutzulin/framingham-chd>
- 最終互動報告：<https://wutzulin.github.io/framingham-chd/reports/final_report_v2.html>
- 描述性統計報告：<https://wutzulin.github.io/framingham-chd/reports/descriptive_report_v1.html>
- 加分題 draft PR：<https://github.com/wutzulin/framingham-chd/pull/1>（講義 `docs/講義.md`，在 `handout` 分支）

## 第 1 題：發現了哪些資料問題

資料 4,240 列 × 16 欄，沒有重複列。

- **缺值**：7 欄共 645 格，以 glucose 最多（388 筆，9.15%），其次是 education 105、BPMeds 53、totChol 50、cigsPerDay 29、BMI 19、heartRate 1。16 欄都有值的有 3,658 列。缺值都以 `NA` 表示，沒有發現用 0、−9、999 等代碼代表缺值。
- **缺值不是隨機的**：cigsPerDay 的 29 筆缺值全部是吸菸者。補值時如果用整體中位數 0，會把吸菸者補成「每天 0 支」。
- **極端值**：8 格超出自訂的篩查範圍，分別是 totChol 600、696；sysBP 295；diaBP 142.5；BMI 51.28、56.8；heartRate 140、143。
- **欄位矛盾**：沒有收縮壓 ≤ 舒張壓、不吸菸卻有支數、服降壓藥卻沒有高血壓等明確矛盾。疑似矛盾有三種：血壓 ≥140/90 但 prevalentHyp=0（318 筆）、血壓正常且未服藥但 prevalentHyp=1（98 筆）、血糖 126–199 但 diabetes=0（22 筆）。定義檔沒有給診斷門檻，也沒有註明是否空腹，所以不能判定為錯。
- **檔案格式**：原始檔用 CR 換行，`wc -l` 會顯示 0 行，但檔案沒有壞。

## 第 2 題：清理的取捨

只改 33 格，沒有刪除任何一列。

- BPMeds 補 0（31 格）：定義是「有治療即為高血壓」，所以 prevalentHyp=0 的人沒有服藥。
- totChol 600、696 改為缺值（2 格）：極罕見，且次高值只有 464。這是判斷，是否真為輸入錯誤**未驗證**。

其他極端值在生理上可能出現，予以保留。完整列由 3,658 增為 3,686。理由全文見 `QC/資料修改紀錄.md`，逐格明細見 `QC/逐格修改明細.csv`。

## 第 3 題：autoresearch

| 設定 | 內容 |
|---|---|
| Goal | 提高預測 TenYearCHD 的 5-fold CV AUC |
| Scope | `model.py` |
| Metric | 5-fold CV AUC（越高越好） |
| Verify | `.venv/bin/python evaluate.py` |
| Guard | `.venv/bin/python guard.py`（評分程式與 train.csv 未變、model.py 不碰 test） |
| Iterations | 8（`--no-fork`） |

外掛沒有安裝進 Claude Code，而是下載 v2.3.1 原始碼，依它的 `/autoresearch` 流程執行，由外掛的 `scorekeeper.cjs` 計分並決定保留或撤回。

結果：CV AUC 0.7231 → 0.7282，保留 4 輪、放棄 4 輪。用相同五折逐折比較，五折都上升，每折多 0.0007–0.0082，平均 0.0051。但幅度很小，而且模型就是看這五折的分數挑出來的，增幅會偏樂觀，所以只能說改善有限。最終模型在 test set 只評估一次：**AUC 0.7230，95% CI 0.6763–0.7693**（n=848，分層 bootstrap 5,000 次）。選定模型並得到這個結果之後，另用 `--reproduce` 重算一次核對重現性，結果一致，沒有再調整模型。基準模型沒有在 test 上評估，所以不知道最終模型在 test 上是否勝過基準。

### CV 分數和 test 分數，哪一個適合對外報告？

**Test 分數，並附上 95% CI。** 我們看著 CV 分數選了 8 輪模型，留下來的自然是在這幾折上運氣較好的版本，所以 CV 分數會偏樂觀。Test set 沒有參與任何選擇，而且只用一次，比較能反映模型遇到新資料的表現。本次 CV 是 0.728，test 是 0.723。CV 分數適合用來在開發過程中比較模型。Test 也來自同一個世代，要推論到其他族群仍需要外部驗證。

### 缺值推估為什麼不能在切 train / test 之前做？

推估要先從資料算出東西，例如中位數或鄰近的人。如果切分前就用全部資料計算，test 的資訊會混進訓練資料（資料洩漏），test 就不再是模型沒看過的資料，分數可能虛高。正確做法是先切分，只用 train 學推估規則，再套用到 test；CV 的每一折也一樣。本專案把推估放在 sklearn Pipeline 內，每折只用訓練部分 fit。

第 2 題補 BPMeds 不受此限，因為它只依同一個人的 prevalentHyp 和欄位定義推得，沒有用到其他人的資料。

## 加分題：為什麼不直接推到 main？

main 是老師和其他人會直接使用的版本。先推到分支並開 draft PR，可以在合併前看清楚改了什麼、討論和修正；draft 狀態也表示還沒準備好合併。萬一有錯，main 不受影響。

## 反思：Claude 做錯的例子

這次我讓 Claude 做大部分的實作，印象最深的錯誤是補缺值。

它一開始寫的基準模型，所有欄位都用中位數補。每天吸菸支數（cigsPerDay）的中位數是 0，可是這欄缺的 29 筆全部是吸菸者，等於把吸菸的人補成每天抽 0 支。程式沒有報錯，分數看起來也正常。這個問題是 Claude 後來對照第 1 題的缺值檢查時自己發現的，不是我先看出來的。它在第 8 輪改用 KNN 補值，CV AUC 只多了 0.0003。所以分數沒什麼變，不代表資料處理就是對的，還是要看缺的是誰、補進去的值合不合理。

我自己做的是交卷前請 Claude 照繳交清單和評分原則逐項確認。這一查才看到，README 裡重現 test 結果的指令其實還沒跑過，紀錄上寫的是「未驗證」。我決定讓它執行，結果 AUC 是 0.7230，和原本的一致。以後我不會只問「做完了沒」，還會問哪些真的跑過、哪些還沒驗證。
