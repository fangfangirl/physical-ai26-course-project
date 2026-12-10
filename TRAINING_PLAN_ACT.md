# ACT 訓練計畫：`toyblocks_wide_v2`

最後更新：2026-12-10。這份記錄的是已經決定的事和它們的依據；數字標了「估」的都還沒在這台機器上量過。

## 0. 規則（同 HANDOFF_COLLECTION.md §0）

- 只 push 到 `origin`（fangfangirl），不碰 upstream HCIS-lab。不 commit 資料集、checkpoint、token。
- wandb 一律記在團隊：`--wandb.entity=Physical_AI_G7_EE817LAB --wandb.project=toyblocks-act`。
- 一律加 `--wandb.disable_artifact=true`：不然每個 checkpoint 都會上傳成 artifact（上次 SmolVLA + ACT 佔了雲端 4.5 GB、本機快取 4.2 GB，已刪）。
- GPU 0 給顯示用；訓練最多用 GPU 1、2、3。

## 1. 現況

- 資料：`fangfang777/toyblocks_wide_v2` 收集中，6 個 worker（w0–w5），預計 2026-12-11 早上約 9 點每格都到目標後自動停。預計約 2080 集 × 3095 幀（60 Hz、每集 51.6 秒）≈ 640 萬幀。
- 輸入：`observation.state`（9：7 關節 + 2 指）、`front`、`wrist` 兩支相機 480×640。輸出：`action`（8：7 關節目標角 + 夾爪 ±1）。
- 舊的 ACT（wandb `5mhsn8rk`，現在在團隊 `toyblocks-act`）只訓練了 20k 步 × batch 8 = 0.38 epoch，資料是舊的 `jimmy0214/toyblocks_sm_v1`。**主要的問題是訓練量不夠，不是架構。**

## 2. 依據（文獻）

- [From 12 to 200 Demonstrations (arXiv 2610.37170)](https://arxiv.org/abs/2610.37170)：
  - 任務：綠球放進籃子、旁邊有紅球干擾。
  - ACT 用 LeRobot 預設架構、100k 步 × batch 8、lr 1e-5 固定：100 集 93%、200 集 88%。
  - SmolVLA、Diffusion Policy 約停在 50%。π0.5 在資料少時最好，約 70%。
  - 結論：示範在 100 集以上時，從頭訓練的 ACT 至少跟其他模型一樣好。**我們有約 2000 集，落在這個區間。**
- ACT 原論文（Zhao 2023）的架構就是 LeRobot 的預設：ResNet18（ImageNet）、dim 512、8 heads、FFN 3200、encoder 4 層、VAE（latent 32、KL 10）、chunk 100、lr 1e-5、batch 8。
- decoder 層數：
  - 原程式的 `imitate_episodes.py` 寫 `dec_layers = 7`，但 `detr_vae.py` 取 `transformer(...)[0]`，只用到第 1 層，第 2–7 層拿不到梯度（[issue #25](https://github.com/tonyzhaozh/act/issues/25)，至今未修）。
  - 所以原論文的成功率實際上是 1 層的結果。LeRobot 預設 1 層，官方的 `lerobot/act_aloha_sim_*` checkpoint 也都是 1 層。
  - 真正用滿 7 層從沒有人報告過成功率。
- 參數量（本機建模型實算）：decoder 1 層是 51.6M；7 層是 83.9M；1 層且關 VAE 是 34.2M（VAE 編碼器只在訓練時用）。

## 3. 資料分析得到的設定依據

- **靜止片段 → `chunk_size`**：在 599 集裡，手臂完全不動（每幀 < 1e-6 rad）的最長片段：p90 是 88 幀，最長 158 幀（2.6 秒）。都在第 2、3 顆積木的懸停階段（狀態機懸停 360 步、最後停 60 步）。`chunk_size=100` 能涵蓋 90% 的集數，要涵蓋最長的那段需要約 160。
- **燈光**：收集時燈光強度 2500–8000、色溫 3000–6500 K，跟評測檔一樣。所以第一版不開影像增強。
- **已知資料問題**：生成時藍色圓柱可能和鄰近積木重疊（見 HANDOFF_COLLECTION.md §8），影響約 0.2% 的集數，不處理。

## 4. 第一個模型 `act_wide_v2_base`

原則：照有成功數據的論文設定，只把訓練量拉夠。

| 項目 | 設定 |
|---|---|
| 架構 | LeRobot 預設（同 §2），decoder 1 層，VAE 開 |
| `chunk_size` / 推論 | 100；訓練時用 LeRobot 預設 `n_action_steps=100`、不開 temporal ensemble（理由見下方） |
| GPU | 1、2、3，每卡 batch 8 → 總 batch 24（LeRobot 自動乘，**lr 不會自動調**） |
| lr | 2e-5（backbone 同），固定不衰減。batch 從 8 變 24，所以 lr 調高；這個值未驗證 |
| 訓練量 | **約 270k 步 = 1 epoch**（640 萬幀 ÷ 24），估約 11 小時。每 25k 步存一次 |
| 影像增強 | 關 |

開跑前先做：
1. 收集結束後，合併 w0–w5 成 `fangfang777/toyblocks_wide_v2`（`lerobot-edit-dataset --operation.type merge`，已驗證可用），確認總集數，跳過 `.backup`。
2. **試跑 1000 步**：把 `--steps` 改成 1000、`--output_dir` 改成別的。確認 log 有 `Effective batch size: 8 x 3 = 24`，記下每秒幾步，用它算出正式的時間。如果 CPU 解碼跟不上，就調 `num_workers`。
3. 照實際的集數修正 `--steps`（總幀數 ÷ 24）。

指令（尚未實測）：

```bash
cd /home/ai/Fang/physical-ai26-course-project && source scripts/sim_env.sh
cd /home/ai/Fang/physical-ai26-course-project
CUDA_VISIBLE_DEVICES=1,2,3 setsid nohup accelerate launch --multi_gpu --num_processes=3 \
  $(which lerobot-train) \
  --policy.type=act --policy.device=cuda --policy.push_to_hub=false \
  --policy.chunk_size=100 --policy.n_action_steps=100 \
  --policy.optimizer_lr=2e-5 --policy.optimizer_lr_backbone=2e-5 \
  --dataset.repo_id=fangfang777/toyblocks_wide_v2 \
  --steps=270000 --batch_size=8 --save_freq=25000 --num_workers=8 --seed=42 \
  --output_dir=outputs/train/act_wide_v2_base --job_name=act_wide_v2_base \
  --wandb.enable=true --wandb.entity=Physical_AI_G7_EE817LAB \
  --wandb.project=toyblocks-act --wandb.disable_artifact=true \
  > outputs/train/act_wide_v2_base.log 2>&1 &
```

**為什麼訓練時不開 temporal ensemble：** `n_action_steps` 和 `temporal_ensemble_coeff` 只影響推論，訓練的 loss 和權重完全一樣。但 `scripts/rollout.py` 遇到開了 ensemble 的 checkpoint，`--policy_action_horizon` 只能用 1。所以訓練時用 LeRobot 預設，之後同一個 checkpoint 可以測兩種推論方式：
- 每次執行幾步：`--policy_action_horizon` 測 1、16、32、50、100。PickOrange 的 ACT 用 16 會卡住，用 32 才正常。
- ACT 原論文的 temporal ensemble：複製一份 checkpoint，把 `pretrained_model/config.json` 裡的 `n_action_steps` 改成 1、`temporal_ensemble_coeff` 改成 0.01。

參考：原論文評估時開 ensemble（k=0.01）；LeRobot 官方的 `lerobot/act_aloha_sim_*` 是 100 步、不開 ensemble；示範集數比較那篇沒寫 ACT 的推論設定。

訓練完：用 100k、200k、270k 的 checkpoint 各做 public eval rollout（加 `--video_dir`），看成功率有沒有隨訓練量上升。還在上升就接著跑第 2 個 epoch。

## 5. 之後的對照實驗（每次只改一個參數）

可以三張卡各跑一個，同時進行。

| 順序 | 改動 | 想回答的問題 |
|---|---|---|
| 1 | `--policy.n_decoder_layers=7` | 用滿原本設計的 7 層（83.9M），會不會比 1 層好 |
| 2 | `--policy.use_vae=false` | 腳本產生的示範沒有多樣性，CVAE 是不是多餘（上次 KL 只有 0.001） |
| 3 | `--policy.chunk_size=150` | 涵蓋最長的靜止片段，會不會比較少卡住 |
| 4 | 開影像增強：只開亮度、對比、飽和度、銳利度；關色相（要靠顏色分辨積木）、關仿射（會讓看到的位置和動作對不上） | 對評測時的燈光變化會不會更穩 |
| 5 | 看 rollout 的失敗類型再決定：夾不準 → 換 resnet34 或開 dilation；抖動 → 調 temporal ensemble | |

SmolVLA 當對照組：batch 拉到 64 左右（論文用 20k 步 × 64、lr 1e-4 cosine），不要再用 batch 8。

## 6. 還沒確定的

- 3 卡 accelerate 在這台機器上能不能跑、速度多少（§4 第 2 步）。
- 上次的瓶頸是 GPU 還是影片解碼（CPU）。
- batch 24 用 lr 2e-5 是否合適。
