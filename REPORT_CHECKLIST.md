# 期末報告清單

更新：2026-12-14 06:30。任務：Toy Blocks Collection。

## 基本規定

- 單一**英文** PDF，檔名 `<group-id>_cp_report.pdf`，上傳 E3。
- **12 月 22 日截止**，繳交後不能修改。
- 最多 **15 頁**（含參考文獻、附錄），章節照老師的順序。
- 配分：報告 50%、海報 50%，排行榜第一名另加 5%。Advanced Level 選做（最多加 10%，要先寄提案給助教）。
- 打不開的連結**不計分**。GitHub 不可放 token、資料集、模型檔。

圖例：✅ 有了　✍️ 只差寫　❌ 還沒做

## 章節清單（規格 6.3）

| 章節 | 要交什麼 | 狀態 | 素材 |
|---|---|---|---|
| 1. Task Description | 任務介紹 | ✍️ | 規格 5.3 |
| 2. Data Collection | 總集數、各收集方法占比 | ✍️ | 全部是 state machine |
| | 自己實作的收集方法和理由（選填） | ✍️ | `DATA_COLLECTION_NOTES.md`（GitHub 上） |
| | 用提供的工具做資料視覺化 | ✅ | `outputs/report_figs/viz_*.png`、`dataset_compare.png` |
| 3. Policy Training | 模型架構、主要設定 | ✍️ | ACT，chunk 100 |
| | 訓練流程、超參數 | ✍️ | 見下方「數字」 |
| 4. Experimental Results | 選的驗證軸、門檻、**理由** | ✍️ | `my_specs/` |
| | 驗證結果：哪些通過、哪些沒有 | ✅ | `stores/*/findings/` |
| | 覆蓋圖 | ✅ | `stores/toyblocks_wide_v2/figures/`、`stores/toyblocks_nodwell_v3/figures/` |
| | 覆蓋內外成功率比較 | ✅ | `outputs/report_figs/coverage_compare_*.txt` |
| | 資料夠不夠、下一輪改了什麼 | ✍️ | 無停頓資料 |
| | 訓練 loss 曲線和收斂分析 | ✍️ | `outputs/report_figs/F4_loss.png` |
| | 成功率、rollout 次數、成功條件 | ✅ | `outputs/eval_act_ft_nodwell/` |
| | rollout 截圖 | ✅ | `outputs/report_figs/F8`、`F9`、`F11` |
| | 其他結果（自由） | ✅ | 推論方式比較、穩健度、對照組 |
| 5. Discussion | 心得、困難、限制、未來改進 | ✍️ | |
| 6. Work Distribution | 每人工作和貢獻百分比（合計 100%） | ❌ | **要組員討論** |
| 7. Resources | HF 資料集、最佳 checkpoint、GitHub 連結 | ❌ | 見下方待辦 |

## 老師提供的工具

| 工具 | 用途 | 狀態 |
|---|---|---|
| state machine、recorder | 收資料 | ✅ |
| `lerobot-dataset-viz` | 資料視覺化 | ✅ |
| `scripts/store.py ingest`、`verify` | 資料驗證 | ✅ |
| `scripts/store.py compare` | 覆蓋內外比較 | ✅ |
| `lerobot-train` | 訓練 | ✅ |
| `scripts/rollout.py` ＋ `eval/toy_blocks_collection_eval.py` | 評估 | ✅ |
| `scripts/store.py explore`、`query` | 查詢驗證結果 | 選用，沒做 |
| `hf upload` | 上傳 | 只有 `wide_v2` |

## 目前可用的數字

### 阻尼 10（合併助教修正後，報告以這一段為準）

公開情境、temporal ensemble、60 秒。結果在 `outputs/eval_damp10/`。

| 模型 | seed 42–45 | 95% 信賴區間 | 只看 seed 43–45 |
|---|---|---|---|
| 新模型（`nodwell_v3` finetune） | 64/64 | 94–100% | 48/48 |
| 基準 75k | 26/64 | 29–53% | 23/48 |
| 對照組 5000 步（`wide_v2` finetune） | 8/64 | 6–23% | 7/48 |

推論步數（新模型，seed 43，各 16 集）：temporal ensemble 16、10 步 11、25 步 16、50 步 16、100 步 4。

注意：75k 和對照組的 5000 步是在舊阻尼下挑的。

### 舊阻尼 4／100（**已被取代**，下面這些不要寫進報告；訓練設定和資料驗證仍有效）

**資料與訓練**
- `toyblocks_wide_v2`：2085 集。ACT 訓練 270k 步（學習率 2e-5、batch 8），選 75k。
- `toyblocks_nodwell_v3`：443 集，訓練用 431 集。從 75k finetune 40000 步（學習率 1e-5、batch 8、3 張 GPU）。

**公開情境（temporal ensemble，seed 42–45）**：75k 為 34/64，finetune 後 64/64。
seed 42 用來挑 checkpoint；只看 seed 43–45 是 27/48 對 48/48。

**其他情境（舊 → 新）**：近距離 10/32 → 32/32；整個桌面 28/48 → 48/48；偏暗燈光 3/12 → 12/12；暖色燈光 3/12 → 12/12。這些情境是**我們自己定義的**，不是老師的評分條件。

**推論方式（新模型，seed 43，每組 16 集）**：temporal ensemble 16/16、25 步 16/16、50 步 16/16、10 步 1/16、100 步 1/16。

**對照組（同樣的 finetune 設定，只用 `wide_v2`；公開情境、temporal ensemble）**
- seed 42：8 個 checkpoint 只有 0–4/16，最好的是 5000 步。
- seed 43–45：75k 27/48（42–69%）、對照組 13/48（17–41%）、新模型 48/48（93–100%）。

**資料驗證**

| 要求 | wide_v2 | nodwell_v3 |
|---|---|---|
| 位置 10×10 格，每格 ≥ 3 集 | 100/100 通過 | 藍 93、綠 93、紅 91，未通過 |
| 燈光 5×5 格，每格 ≥ 5 集 | 通過 | 通過 |
| 每種指令說法 ≥ 100 集 | 通過 | 通過 |

**覆蓋內外（95% 信賴區間）**

| 模型 | 判斷基準 | 覆蓋內 | 覆蓋外 |
|---|---|---|---|
| 基準 75k | wide_v2 | 57/119 = 48%（39–57%） | 20/55 = 36%（25–50%） |
| Finetune | wide_v2 | 199/199 | 65/65 |
| Finetune | nodwell_v3 | 187/187 | 77/77 |

## 寫的時候要注意

- 覆蓋內外比較、各自訂情境、失敗分析、閉爪偏差、F7–F11 都是舊阻尼的結果，要用新結果重做。
- 收資料用阻尼 10；之前評估用 4／100，助教已修正。

- 對照組證明進步不是來自 finetune 本身。可以寫「進步來自新資料」；「停頓是原因」要寫成推論，因為兩個資料集還有集數和分布的差別，而且同樣步數的 epoch 數不同（0.15 對 0.77）。
- 覆蓋外較低但信賴區間重疊，寫「略低」，不要寫「顯著」。覆蓋外幾乎都是燈光超出範圍。
- 滿分不要寫「完美」，要附次數和信賴區間。現有測試已經分不出 checkpoint 好壞，而且只有模擬。
- 舊模型有部分 rollout 紀錄損壞，覆蓋比較的總集數（174）和其他表格不同。
- `nodwell_v3`（這台）和 `depause_v2`（筆電）是兩件事，不要混在一起。
- `DATA_COLLECTION_NOTES.md` 寫「新資料集還沒訓練任何模型」，已過時。

## 待辦

**規格另外要求（第 4、5 節）**
- 報告裡每個資料集和 checkpoint 都要附 **Hugging Face commit hash**（4.5）。
- 改過的 state machine、隨機範圍要當作收集設計寫出來（5.4.3）。
- `compare` 的覆蓋圖（`stores/*/figures/compare/`，依成功率上色）應放進報告（5.8）。

**Claude 可以做**
- [x] 重跑 `compare` 產生覆蓋圖
- [x] loss 曲線 `outputs/report_figs/F4_loss.png`
- [x] rollout 截圖 `outputs/report_figs/F8`、`F9`、`F11`
- [ ] 提交版 checkpoint（config 改成 `n_action_steps=1`、`temporal_ensemble_coeff=0.01`），用預設指令測一次
- [ ] 合併 GitHub 兩邊的修改（兩邊都改了 `toy_blocks_collection.py`）

**要你們做**
- [ ] 組員分工百分比
- [ ] 問助教：排行榜是否用 checkpoint 的 config、是否接受 temporal ensemble
- [ ] 上傳 `nodwell_v3` 和最佳 checkpoint（上傳前先確認）
- [ ] HF 資料集改成不需手動審核
- [ ] `git push`

**已完成**
- [x] 對照組，結果在 `outputs/eval_act_ft_wide_ctrl/RESULT.md`
