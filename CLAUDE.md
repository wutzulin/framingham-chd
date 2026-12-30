# Framingham 心臟研究分析專案

## 必守規則
1. **不改原始資料**：`data/framingham.csv` 只能讀。清理結果一律另存到 `QC/`。
   SHA-256 必須是 `2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018`，每支程式讀檔時都會檢查。
2. **留紀錄**：每完成一題，在 `logs/執行紀錄.md` 附加一筆（做了什麼、指令、結果、核對方式），然後 commit。只附加，不改寫舊紀錄。
3. 數字與說法要核對；沒有驗證的寫「未驗證」，不可編造。
4. 程式註解與輸出訊息使用繁體中文。
5. `.env`、金鑰與密碼不可進版控。
6. 報告改版時另存新檔（v1、v2…），不覆蓋已交付的版本。

## 建模規則
- 推估、標準化等會「學參數」的步驟，一律放在 sklearn Pipeline 內，只用訓練折 fit。
- `evaluate.py` 與 `guard.py` 完成後不可再改；autoresearch 只能改 `model.py`。
- `model_data/test.csv` 只有 `src/s04_final_test.py` 可以讀，而且只跑一次。

## 執行
Python 套件版本見 `requirements.txt`，重跑步驟見 `README.md`。
