# 交接：在多 GPU 機器上收集 `toyblocks_wide_v2`

給在另一台電腦（多張 3090）上接手的 Claude session。使用者用繁體中文溝通，請用繁體中文回覆。
這份文件是在筆電（RTX 5060 8 GB）上寫的，**多 GPU 部分都還沒在實機上跑過**，請當成待驗證的假設。

## 0. 不能違反的規則

- **只 push 到使用者自己的 fork**（`origin` = `fangfangirl/physical-ai26-course-project`）。**絕對不要 push 或開 PR 到老師的 `upstream`（HCIS-lab）。** push 由使用者自己做，你沒有 GitHub 憑證，也不要要求使用者把 token 貼到對話裡。
- 不要 commit token、資料集、checkpoint（`datasets/`、`outputs/`、`checkpoints/` 已被 `.gitignore` 排除）。
- 刪除、上傳、push 之前先問使用者。HF 帳號 `fangfang777`，wandb 專案 `toyblocks-smolvla`。
- 資料集上傳：先 `push_to_hub(private=True)`，之後另外問過再 `HfApi().update_repo_settings('fangfang777/toyblocks_wide_v2', repo_type='dataset', gated='manual', private=False)`。只傳資料集資料夾，不傳 `.backup`。收集完成後才傳。
- commit 訊息結尾加 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。

## 1. 任務背景

NYCU/TAICA Physical AI 期末專題，任務 Toy Blocks Collection：把綠色（橋）、藍色（圓柱）、紅色（三角）積木放進收納盒。
規格 PDF 在上層資料夾 `Course Project Spec.pdf`（若這台沒有，問使用者）。期限 12/22，報告是英文 PDF、15 頁內。

資料是用腳本式狀態機（`packages/simulator/src/simulator/datagen/state_machine/toy_blocks_collection.py`）在 Isaac Sim 5.1 / Isaac Lab / LeIsaac / LeRobot 0.4.4 產生，順序固定藍 → 紅 → 綠，使用真實座標，不看影像也不受光線影響。
筆電上已驗證動作；詳細改動與測試結果見上層的 `改進紀錄.md`（若這台沒有，看 git log 與本文件）。

## 2. 目前的設定（已寫進程式）

- 收集範圍：三個積木的原點共用 x 3.21–3.60、y 0.64–1.05，原點間距至少 0.10 m。
- 格子：12×12（每個積木各自一組）。每格目標：內部 12 筆、最外一圈 20 筆，只算成功的 episode。
- 各階段步數 `(250, 150, 30, 100, 350, 50, 30)`（最後兩段與老師預設相同）；第 2、3 顆的懸停 360 步；一集 3100 幀（51.7 秒），成功時提早結束，上限 60 秒。
- 箱內落點（相對箱子中心）：綠 (−0.05, 0.00)、藍 (0.02, −0.04)、紅 (0.03, 0.08)，沿箱子長邊 y 排開。
- 光線每次重設隨機（強度 2500–8000、色溫 3000–6500 K）。
- 多個程序共用計數檔 `outputs/collect/shared_counts_<repo>.json`（`SharedCoverageSampler`，檔案鎖），全部格子滿了會自己停。
- 預期：約 1500 筆成功 / 1660 次嘗試（模擬估計）；每筆約 16 MB，總共約 25 GB。每次嘗試在 3090 上要多久**不知道**，要量（筆電上的實測見 §5）。

## 3. 開始前先確認（請問使用者，不要假設）

1. 這台機器有 4 張卡（btop 看到 GPU0–3）。使用者說要用 3 張 3090，**我猜是 GPU1、2、3，GPU0 可能是顯示用，請確認**。
2. btop 顯示 GPU1–3 各有一個 python 程序（各約 7.5 GB RAM、5.5 GB 顯存）。**不知道是什麼**：問使用者是不是舊的收集。若是別人的工作，不要停它；若是舊收集，先停掉再開新的，否則計數會亂。
3. `collect_toyblocks_multi.sh stop` 會用 `pkill -INT -f '^python scripts/datagen/generate.py'`，**會停掉整台機器上所有 generate.py**，包含別人的。有別的收集在跑時不要用，改自己 `kill -INT <pid>`。
4. 環境：`scripts/sim_env.sh` 會載入模擬環境；確認這台已經裝好、能 `import simulator`、HF 已登入（`HF_LEROBOT_HOME` 的位置要有足夠空間，需要約 70 GB 保留）。

## 4. 取得程式

使用者會把程式 push 到自己的 fork 的 `main`。在這台：

```
git clone https://github.com/fangfangirl/physical-ai26-course-project.git   # 或 git pull
cd physical-ai26-course-project
git remote -v        # 確認沒有誤設推到 upstream
.venv-sim/bin/python -m pytest tests/test_balanced_sampling.py -q     # 應該 10 passed
bash -n scripts/datagen/collect_toyblocks_multi.sh
```

## 5. GPU 怎麼用、能加速多少

### 5.1 三種用法（在這台機器上）

| 用法 | 指令 | 狀態 |
|---|---|---|
| A：每張卡 1 個程序 | `scripts/datagen/collect_toyblocks_multi.sh REPO "1 2 3" 12 20` | 邏輯已測，**多 GPU 未實測** |
| B：每張卡 2 個程序 | 同上，GPU 清單寫 `"1 1 2 2 3 3"`（同一個數字出現兩次 = 同卡兩個程序） | **未實測**，我推薦先試這個 |
| C：每個程序多個環境 | `MULTI_EXTRA="--num_envs 2" scripts/datagen/collect_toyblocks_multi.sh REPO "1 2 3" 12 20` | 筆電上測過，加速很小（見下） |

說明：
- GPU 清單的每個數字是一個程序（worker），依序命名資料集 `_w0, _w1, …`，記錄在 `outputs/collect/w0/…`，終端輸出 `outputs/collect/worker_w*.log`。
- 所有程序共用同一個計數檔，所以**總目標只算一次**（不是每個程序各 12/20 筆）。
- `--num_envs N` 是老師 `generate.py` 的功能：N 個環境同步各跑一集，一輪（N 集）結束再下一輪。
- **這台有 4 張卡**（GPU0–3），**請先問使用者哪幾張是 3090**，不要預設 `0 1 2`。

### 5.2 筆電上的實測數字（RTX 5060 Laptop 8 GB，單一次量測，誤差未知）

| 設定 | 每集總時間 | 組成 | 顯存 |
|---|---|---|---|
| 單環境（`--num_envs 1`） | **約 220 秒** | 模擬 164–174 秒 + **存檔（影片編碼、寫資料）約 54 秒** + 啟動約 17 秒（每次分段重啟一次） | 沒量（推測約為雙環境的一半） |
| 雙環境（`--num_envs 2`） | **約 191 秒**（4 集共 13 分 06 秒，扣啟動約 20 秒） | 沒有分開計時 | 約 4.6 GB |

- 雙環境比單環境每集只快約 **13%**，**不是 2 倍**。原因推測：存檔是 CPU 工作，兩個環境的集數一起存，沒有「一個在存檔、另一個在跑模擬」的重疊。
- 雙環境跑模擬時 GPU 使用率約 17%，GPU 沒有滿載，推測常在等 CPU（沒有量單環境的值）。
- 筆電上量的是**一次**單環境（2 集）和**一次**雙環境（4 集），所以 13% 只能當「沒有大幅加速」，不是精確數字。
- **多程序（B）在筆電上還沒量。** 我的推測（未驗證）：存檔那 54 秒是 CPU 工作，多個程序可以讓一個在存檔時另一個在模擬，所以 B 可能比 C 好。

### 5.3 這台機器上要自己量的（必做）

用**不同的資料集名稱**試收，不要污染正式的 `_v2`（計數檔依名稱分開）：

```
# A：每卡 1 個程序
scripts/datagen/collect_toyblocks_multi.sh fangfang777/toyblocks_trial_a "<GPU>" 12 20
# B：每卡 2 個程序
scripts/datagen/collect_toyblocks_multi.sh fangfang777/toyblocks_trial_b "<GPU 各兩次>" 12 20
```
每個程序存了約 5 筆就停（`kill -INT` 各 generate.py，或見 §3 第 3 點 stop 的警告）。

記錄下表，給使用者決定 A / B / C：

| 項目 | 怎麼量 |
|---|---|
| 每集總時間（秒） | 看各程序 log 的時間，或 `datasets/<repo>_w*/meta/info.json` 的 `total_episodes` 隨時間的變化 |
| 每小時成功筆數（所有程序加總） | 兩種設定各量，**這是最後比較的數字** |
| 存檔時間佔比 | 筆電上是 54 / 220 ≈ 25%，看 3090 機器上是否相同 |
| CPU 使用率（10 核 20 緒） | `btop`；若 6 個程序把 CPU 吃滿，就不要再加 |
| 顯存、RAM | 筆電上雙環境約 4.6 GB 顯存；使用者那台 btop 上看到的既有程序各約 5.5 GB 顯存、7.5 GB RAM（不確定那些程序是什麼），可當上限參考 |
| 成功率 | 預期約 90%；失敗集中在哪 |
| `--device cuda:N` 有用到指定的卡 | `nvidia-smi` |

**總時間估算：** 約 1660 次嘗試 × 每次嘗試秒數 ÷ 有效平行度。以筆電單環境 220 秒推：單程序約 100 小時（只是參考，3090 機器的每集時間要自己量）。

### 5.4 其他要知道的

- **每個程序每次重啟（每 50 次嘗試）的第一集，手臂的起步動作和之後的集不同**（同樣的指令，第 1 步手的位置差約 4 cm；原因不明，試過提早設關節阻尼、多做一次環境重設都沒用）。我們十次測試的第一集都成功，影響估計約 2%，**不處理**。想降低比例可以加大分段（`collect_toyblocks.sh REPO TARGET CHUNK` 的第三個參數）。
- 計數檔會留下少量「暫存位置」（程序結束前最後一次重設抽的），15 分鐘後自動過期，是正常現象。
- 取樣器對 `--num_envs 2` 的計數已用單元測試與一次端到端驗證（資料集第 0 幀位置換成格子，與計數檔逐格一致）確認正確；**4 集太少，長時間收集的覆蓋收斂要看 `[balance]` 進度**。

## 6. 正式收集

```
scripts/datagen/collect_toyblocks_multi.sh fangfang777/toyblocks_wide_v2 "<使用者決定的 GPU 清單>" 12 20
```

- 啟動後每個程序 20 秒錯開。進度：`grep -a '\[balance\]' outputs/collect/w*/*.log | tail`。
- 程序每 50 次嘗試會重啟模擬並備份資料集到 `<資料集>.backup`（崩潰後資料集可能壞掉，壞了就從備份還原）。
- 中途停止後再跑同一個指令即可續收（會從已存的 episode 繼續，計數檔保留總數）。
- 每個格子到目標後程序會自己結束（log 出現 "every cell reached its target"）。

## 7. 收完之後

1. **合併** `_w0, _w1, …` 成 `fangfang777/toyblocks_wide_v2`。預計用 `lerobot-edit-dataset merge`，**還沒實測過**；先在副本上試，確認 episode 總數與各 episode 的 `lighting.rect_light`、`object_position.*` 欄位都在。
2. **覆蓋檢查**：`uv run python scripts/store.py verify --store stores/toyblocks_wide_v2 --spec my_specs/toyblocks_area_12x12.ttl`（規格是自訂的診斷標準，每格至少 3 筆；不是老師指定門檻）。
3. 檢查指令比例（顏色指令 vs 名稱指令；舊資料幾乎全是名稱指令，導致模型遇到顏色指令偏很遠）。
4. 先問使用者，再依 §0 的方式上傳（先 private，後 gated manual）。
5. 之後：訓練（ACT / Diffusion / SmolVLA 比較）、public eval 加 `--video_dir`、用 `scripts/rollout_analysis.py` 分析失敗、英文報告。

## 8. 已知問題

- 手臂距底座約 0.80 m 是搆得到的極限（x 3.76 在桌邊會失敗並可能撞掉箱子）；右上角 (3.60, 1.05) 約 0.76 m，預期失敗率較高。
- 低 y（0.60–0.64）靠近底座的物體，下降開始時水平誤差 6–10 cm，之後會收斂，沒看到失敗。
- 下降階段刻意不壓縮（150 步）：手速上限約 13 cm/s，壓成 100 步時夾取會偏高。
- 放下／退回不能縮短：曾縮成 30／15 步，極端測試 2/10 失敗（紅色壓到藍色、輕的箱子被掀翻）；改回 50／30 後同一組 10 個極端擺放 10/10 成功。放開時積木離箱底仍約 12–18 cm，若正式收集出現失敗，先看箱子有沒有被掀翻。
- **生成間距只看中心點，藍色圓柱會和鄰居重疊**（2026-12-10 發現，wide_v2 收集中，**未修**）：
  - `randomize_objects_apart(min_distance=0.10)` 只比兩個積木原點的距離。但藍色圓柱是橫躺的，從原點往 −x 延伸 7.2 cm。當紅色（或綠色）落在藍色的 −x 側、|dy| 又小時，中心雖然相距超過 10 cm，形狀仍然重疊。物理引擎會在開場把藍色推開。
  - 淺的重疊只會推一下就停住。例如 w1 第 2 集：紅色在 dx −9.9 cm、dy +3.2 cm，藍色在 0.25 秒內被推了 1.4 cm 後停住，夾取仍成功，這集有存進資料集。
  - 深的重疊會讓藍色一路滑將近 4 秒，夾爪到位時位置已經偏掉，只夾到圓柱一端，圓柱掉落後滾下桌。例如 w2 的失敗：綠 (3.452, 0.673)、藍 (3.340, 0.816)、紅 (3.224, 0.838)，紅色在 dx −11.6 cm、dy +2.2 cm。起點沒有旋轉隨機，所以這組重播一定會重現失敗。
  - 頻率：讀了約 600 集已存資料的 `object_position`，比較第 0 幀和第 200 幀，只有 1 集藍色在夾取前被推動超過 5 mm，其餘都只有約 2 mm 的正常沉降。失敗只有上面那 1 次（全部失敗 2/645）。
  - 本輪不改，避免前後半段的起點分布不一致。**下一輪再修**：藍色與其他積木在 x 方向要另外拉開，例如 |dy| < 5 cm 時 |dx| 至少 14 cm；或改成用外形（bounding box）判斷是否重疊。
  - 其他失敗（第 1 段 log 20261210-003224、第 2 段 log 20261210-032458、w0 20261210-003919）用同樣起點重播都成功，屬於偶發失敗，跟起點無關。
  - 第 3 次失敗（w0 `20261210-094942`，11:45 時是 3/718）：起點綠 (3.463, 1.043)、藍 (3.242, 0.777)、紅 (3.404, 0.829)，紅色在藍色 +x 側 16 cm，不會重疊。只有綠色進盒子：
    - 藍色停在 (3.079, 0.665)，在盒子外。
    - 紅色停在 (3.025, 0.858)，水平位置跟成功時幾乎一樣，但 dz 是 −0.025，比成功時（+0.005）低了 3 cm。
    - 成功判定是用相對於盒子的位置算的，所以推測是盒子被推動或傾斜了，藍色才落到外面（未證實）。
    - 用同樣起點重播成功（`E_w0_094942_success.mp4`），屬於偶發失敗。
    - 失敗的集數不會存影片，所以看不到當時的畫面。之後如果要查偶發失敗，可以讓 `generate.py` 在失敗時也錄影。
  - 影片（未 commit）：`outputs/replay_failures/`。`D_w2_FAILED.mp4` 是重現的失敗，`w1_ep2_blue_pushed.mp4` 是被推了但仍成功的那集。
- **全部未驗證：** 多 GPU 啟動、同卡 2 程序（B）、資料集合併、單集在 3090 機器上的時間與每小時筆數。
