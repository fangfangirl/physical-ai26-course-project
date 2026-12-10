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
- 舊的 ACT（wandb `5mhsn8rk`，現在在團隊 `toyblocks-act`）只訓練了 20k 步 × batch 8 = 0.38 epoch，資料是舊的 `jimmy0214/toyblocks_sm_v1`。
- jimmy 的 ACT（HF `jimmy0214/act_fangfang777_bs32x2`）：資料 `toyblocks_wide_20261208_855`（855 集、先夾綠色），LeRobot 預設架構，batch 32 × 2 卡 = 64、32.4k 步（剛好 1 epoch）、lr 1e-5，最後 loss 0.043。public eval 0/4，「伸到積木附近但夾不到、動作抖」。2026-12-10 的診斷見 §7。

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
| 驗證集 | 隨機留約 5%（約 100 集）不訓練，固定 seed，清單存檔。用來看模型是學會了還是背下訓練資料（§7：jimmy 的模型在訓練資料上很準，換資料誤差大 4–6 倍） |

開跑前先做：
1. 收集結束後，合併 w0–w5 成 `fangfang777/toyblocks_wide_v2`（`lerobot-edit-dataset --operation.type merge`，已驗證可用），確認總集數，跳過 `.backup`。
2. 切驗證集（N 換成合併後的總集數）：
   ```bash
   python3 -c "
   import random; N=2080; ids=list(range(N)); random.Random(42).shuffle(ids); val=sorted(ids[:N//20])
   open('outputs/train/act_wide_v2_val_episodes.txt','w').write(str(val))
   open('outputs/train/act_wide_v2_train_episodes.txt','w').write(str(sorted(set(range(N))-set(val))).replace(' ',''))"
   ```
3. **試跑 1000 步**：把 `--steps` 改成 1000、`--output_dir` 改成別的。確認 log 有 `Effective batch size: 8 x 3 = 24`，記下每秒幾步，用它算出正式的時間。如果 CPU 解碼跟不上，就調 `num_workers`。
4. 照實際的集數修正 `--steps`（訓練集的幀數 ÷ 24，扣掉驗證集）。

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
  --dataset.episodes="$(cat outputs/train/act_wide_v2_train_episodes.txt)" \
  --steps=270000 --batch_size=8 --save_freq=25000 --num_workers=8 --seed=42 \
  --output_dir=outputs/train/act_wide_v2_base --job_name=act_wide_v2_base \
  --wandb.enable=true --wandb.entity=Physical_AI_G7_EE817LAB \
  --wandb.project=toyblocks-act --wandb.disable_artifact=true \
  > outputs/train/act_wide_v2_base.log 2>&1 &
```

**為什麼訓練時不開 temporal ensemble：** `n_action_steps` 和 `temporal_ensemble_coeff` 只影響推論，訓練的 loss 和權重完全一樣。但 `scripts/rollout.py` 遇到開了 ensemble 的 checkpoint，`--policy_action_horizon` 只能用 1。所以訓練時用 LeRobot 預設，之後同一個 checkpoint 可以測兩種推論方式：
- 每次執行幾步：`--policy_action_horizon` 測 32 和 100（基準）。16 不用再測：jimmy 的模型用 16 時 4 集有 3 集連綠色都沒碰到（§7），PickOrange 的 ACT 也是 16 會卡住、32 才正常。
- ACT 原論文的 temporal ensemble：複製一份 checkpoint，把 `pretrained_model/config.json` 裡的 `n_action_steps` 改成 1、`temporal_ensemble_coeff` 改成 0.01。

參考：原論文評估時開 ensemble（k=0.01）；LeRobot 官方的 `lerobot/act_aloha_sim_*` 是 100 步、不開 ensemble；示範集數比較那篇沒寫 ACT 的推論設定。

**訓練中的檢查（用 GPU 0，不影響訓練）：** 從 50k 步開始，每 50k 步（50k、100k、150k、200k、250k、270k）做兩件事：
1. **離線檢查**：在驗證集約 10 集上算下一步誤差、夾取前 1 秒誤差、夾爪正確率，跟訓練集的幾集比較（方法同 §7 第 1 點，腳本目前在 scratchpad 的 `jimmy_act/offline_check.py`，用之前要整理進 repo）。訓練集和驗證集的差距越拉越大 → 開始背資料。
2. **閉迴路評估**：public eval，seed 42，temporal ensemble 和每次 32 步各 4–8 集（加 `--video_dir`），記錄成功率和手離每顆積木的最近距離（`analysis.csv` 的 `closest_cm`）。

什麼時候停：
- 最近距離還在縮小 → 繼續跑。到 270k 還在進步就接著跑第 2 個 epoch。
- 連續兩次（100k 步）最近距離和成功率都沒進步 → 停下來，看 rollout 影片的失敗類型，換 §5 的對照實驗，不用等到 270k。

## 5. 之後的對照實驗（每次只改一個參數）

可以三張卡各跑一個，同時進行。

| 順序 | 改動 | 想回答的問題 |
|---|---|---|
| 1 | `--policy.n_decoder_layers=7` | 用滿原本設計的 7 層（83.9M），會不會比 1 層好 |
| 2（優先） | `--policy.use_vae=false` | 腳本產生的示範沒有多樣性，CVAE 是不是多餘（上次 KL 只有 0.001；jimmy 的模型最後 KL 只有 0.00016，VAE 幾乎沒在用） |
| 3 | `--policy.chunk_size=150` | 涵蓋最長的靜止片段，會不會比較少卡住 |
| 4 | 開影像增強：只開亮度、對比、飽和度、銳利度；關色相（要靠顏色分辨積木）、關仿射（會讓看到的位置和動作對不上） | 對評測時的燈光變化會不會更穩 |
| 5 | 看 rollout 的失敗類型再決定：夾不準 → 換 resnet34 或開 dilation；抖動 → 調 temporal ensemble | |

SmolVLA 當對照組：batch 拉到 64 左右（論文用 20k 步 × 64、lr 1e-4 cosine），不要再用 batch 8。

## 6. 還沒確定的

- 3 卡 accelerate 在這台機器上能不能跑、速度多少（§4 第 2 步）。
- 上次的瓶頸是 GPU 還是影片解碼（CPU）。
- batch 24 用 lr 2e-5 是否合適。

## 7. jimmy 的 ACT 失敗診斷（2026-12-10，GPU 0）

checkpoint 每 5.4k 步一個（5.4k–32.4k）。所有 rollout 都用 `scripts/rollout.py`（跟老師 upstream 最新版相同，只多了 `--video_dir`）。腳本與影片：`outputs/rollout_damping/`、`outputs/rollout_train_starts/`、`outputs/rollout_horizon/`（未 commit）。

**1. 離線檢查（拿資料集的畫面給模型預測，不跑模擬）**

| checkpoint | 下一步誤差（rad） | 夾取前 1 秒誤差 | 夾爪正確率 | 每步重新預測時每幀變化（示範 0.0026） |
|---|---|---|---|---|
| 5.4k | 0.020 | 0.017 | 97.8% | 0.0049 |
| 16.2k | 0.014 | 0.012 | 98.6% | 0.0034 |
| 32.4k | 0.008 | 0.006 | 99.2% | 0.0030 |

- 在訓練資料上很準，誤差到最後還在下降（還沒訓練完）。離線預測的動作幾乎跟示範一樣平滑，所以抖動不是模型本身輸出雜訊。
- 在 wide_v2 上誤差大 4–6 倍，但 wide_v2 的狀態機時間不同（每集 3095 幀 vs 2425 幀），不是乾淨的對照。

**2. 排除的原因**

- **阻尼不一致**：狀態機每步把 9 個關節的阻尼設成 10（`toy_blocks_collection.py` 的 `write_joint_damping_to_sim`），rollout 用 Franka 預設（手臂 4、手指 100）。但把示範動作在評估環境直接重播，阻尼 10 和 4 都成功（訓練第 0、300 集各 2 次）；模型在阻尼 10 下也一樣 0/4。**不影響成敗，下一輪不用改。**
- **光線、相機、場景**：評估檔和收集設定只差積木擺法；855 集的燈光範圍（2506–7996、3004–6498 K）跟評估一樣。
- **沒看過評估的擺法**：用訓練資料的起點跑（第 0、300、600、1 集），4 集也都失敗；擺法最像評估的第 1 集反而最好（綠、藍放進盒子，紅夾起但沒放進去）。

**3. 主因：閉迴路下手的動作不夠準**

在評估環境記錄每一步的手部位置和夾爪指令，跟示範重播比較（訓練第 0、300 集，圖：`outputs/rollout_train_starts/trace_grasp_compare.png`）：

| | 示範重播 | 模型 |
|---|---|---|
| 開始下降 | 約 4 秒，慢慢降到 5.6 秒 | 約 3.3 秒，4.6 秒就到底 |
| 最低手高 | 0.497–0.506 m | 0.530–0.535 m（高 3 cm） |
| 合起夾爪 | 第 345 步 | 第 310、275 步（早 35–70 步） |
| 合起前綠色 | 沒被碰到 | 被推偏約 2 cm、被壓高約 1.5 cm |
| 抬起時指距 | 約 1.6 cm × 2（夾住） | 0.35–0.5 cm（空夾） |

手下降得太早、太快，手指壓在積木頂部，被頂住降不下去，夾爪又在之前某次推論就排好時間合起（第 300 集的合起來自第 200 步那次推論，提前 1.25 秒決定）。離線 0.5 cm 的誤差，閉迴路下變成 2–3 cm。

**4. 推論方式比較（public eval，seed 42，同樣 4 個起點）**

| 方式 | 成功 | 手離綠色最近距離的平均 |
|---|---|---|
| 每次 100 步 | 0/4 | 5.3 cm |
| 每次 32 步 | 0/4 | 3.7 cm |
| 每次 16 步 | 0/4 | 9.9 cm（3 集連綠色都沒碰到） |
| temporal ensemble（k=0.01） | 0/4 | 3.4 cm |

ensemble 和 32 步比 100 步近約 2 cm，但都還差 3 cm 以上。推論設定能補的有限，要靠模型本身更準。

**對這份計畫的影響**：資料（wide_v2）和環境不用改，照 §4 訓練。評估新模型時測 temporal ensemble 和 32 步，100 步當基準。訓練中每個 checkpoint 先做離線檢查，誤差明顯下降後再跑 rollout。

## 8. 下一輪資料（wide_v2 收完後，綠 → 藍 → 紅）：加雜訊注入

§7 的主因是誤差累積：示範的手永遠走在完美軌跡上，模型沒看過「偏掉之後怎麼修回來」，離線 0.5 cm 的誤差到閉迴路變成 2–3 cm。訓練更久能改善，但不能根治。

做法（DART，Laskey et al. 2017）：
- 收集時在手臂**實際執行**的關節目標上加一點隨機偏移，讓手稍微偏離軌跡。
- **記錄的動作標籤**用狀態機沒加雜訊的輸出，也就是「從偏掉的位置修回去」的動作。
- 狀態機每一步都從手的目前位置重算 IK，本來就會自己修回來，適合這個方法。

開跑前要確認：
- 雜訊大小（例如每步幾 mm 的等效偏移）不能讓腳本自己失敗：先在 GPU 0 收 20 集，看成功率和夾取時手的高度。
- 雜訊只加在移動中；夾取和放下的最後幾步要不要關掉，用重播測。
- 同時改：順序綠 → 藍 → 紅（HANDOFF_COLLECTION.md §8）。阻尼不用改（§7）。
