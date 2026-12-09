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
- 預期：約 1500 筆成功 / 1660 次嘗試（模擬估計）；每筆約 16 MB，總共約 25 GB。每次嘗試在 3090 上要多久**不知道**，要量。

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
.venv-sim/bin/python -m pytest tests/test_balanced_sampling.py -q     # 應該 8 passed
bash -n scripts/datagen/collect_toyblocks_multi.sh
```

## 5. 先試收（必做，約每個程序 5 集）

用**不同的資料集名稱**，不要污染正式的 `_v2`，計數檔也是依名稱分開：

```
# A：每卡 1 個程序
scripts/datagen/collect_toyblocks_multi.sh fangfang777/toyblocks_trial_a "1 2 3" 12 20
# 看到每個程序存了約 5 筆就停（kill -INT 各 generate.py，或 stop，見 §3 第 3 點）

# B：每卡 2 個程序
scripts/datagen/collect_toyblocks_multi.sh fangfang777/toyblocks_trial_b "1 1 2 2 3 3" 12 20
```

要量與確認的事：
- `--device cuda:N` 真的用到指定的卡（`nvidia-smi`）；每個程序資料集 `_w0, _w1…` 是否各自成立。
- 每集（含嘗試）花多久、A 與 B 每小時成功筆數各是多少；B 有沒有明顯比 A 快，CPU（10 核 20 緒）、顯存有沒有爆。
- 共用計數檔有沒有增加、有沒有兩個程序抽到同一格的怪事。
- 成功率是否正常（預期約 90%）；失敗集中在哪裡（預期靠近 x 3.60、y 1.05 的遠角落，約 0.76 m 離底座，是搆得到的邊緣）。
- 試收的資料可以刪（刪前先問使用者）。

把結果整理給使用者，**由使用者決定 A 或 B**。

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
- 多 GPU 啟動、同卡 2 程序、資料集合併、單集在 3090 上的時間：**全部未驗證**。
