# 資料收集筆記（給寫期末報告的人）

更新：2026-12-13。任務：Toy Blocks Collection（綠色橋 bridge、藍色圓柱 cylinder、紅色三角柱 triangle 放進收納箱）。截止 12/22，報告為英文 PDF、15 頁內。

**讀法**
- 「已做」「只討論、沒做」分開寫。標 **（不確定）** 的地方沒有證據或沒查過。
- 本檔用到的圖在 `docs/data_collection_notes/`。其他 `figures/`、`影片/`、`改進紀錄.md`、`outputs/`、`datasets/`、`checkpoints/` **只在筆電上**，不在 git 裡。
- **`toyblocks_depause_v2` 用的程式還沒 commit**（見第 7 節），只看 repo 無法重現它。

---

## 1. 收集方法

**全部自製資料都用腳本式 state machine**，沒有遙操作，也沒有用學出來的 policy。
- 檔案：`packages/simulator/src/simulator/datagen/state_machine/toy_blocks_collection.py`
- 環境：Isaac Sim 5.1、Isaac Lab、LeIsaac、LeRobot 0.4.4；Franka；60 Hz
- 控制器直接讀模擬裡積木的真實座標，不看影像，所以燈光不影響它夾不夾得到
- 一集的相位（每個積木一輪）：hover（移到上方）→ approach（下降）→ grasp（合爪）→ lift → 移到箱子上方 → lower → retreat

**前視（左）與手腕（右）相機**

![前視（左）與手腕（右）相機](docs/data_collection_notes/camera_views.png)

### 1.0 哪個資料集用了哪些修改（先看這張表）

| 資料集 | 夾取順序 | 1.1 新抓取動作 | 1.2 新時序 |
|---|---|---|---|
| depause_v2 | 藍→紅→綠 | 有 | **有** |
| depause_v1 | 藍→紅→綠 | 有 | 過渡版本 |
| wide_v2 | 藍→紅→綠 | 有 | 沒有 |
| extremelight v1／v2 | 藍→紅→綠 | 有 | 沒有 |
| wide_v1 | 藍→紅→綠 | 沒有（改動作之前收的） | 沒有 |
| wide_20261208_855 | 綠→藍→紅 | 沒有 **（不確定）** | 沒有 |
| jimmy sm_v1 | **（不確定）** | **（不確定）** | 沒有 |

### 1.1 已做：抓取與放置的修改（已 commit）

| 改了什麼 | 為什麼 |
|---|---|
| 夾取順序改為藍 → 紅 → 綠 | 第一顆夾不到整集就結束，所以把認為最難的綠色放最後（依據見下） |
| 綠色夾取角度 90° → 18.5° | 綠色模型本身斜 18.5°，90° 夾在角上 |
| 瞄準點改成積木中心（各色不同偏移） | 模型原點不在中心；舊偏移讓手指壓在積木上（綠色失敗 25%） |
| 上方停靠點改到瞄準點、水平固定直直下降 | 原本斜切下降 |
| 每色各自的到得了的夾取高度（綠 0.109、藍 0.095、紅 0.115 m） | 目標低於桌面時手被擋住後繼續壓，向旁邊滑 2–4 cm |
| 夾起先垂直抬 0.13 m 再橫移 | 邊抬邊移會撞到旁邊積木 |
| 箱內三個落點沿箱子長邊 y 排開 | 落點太擠，紅壓到藍 |
| 成功判定改成與任務 `toys_in_box` 一致 | 原判定比評分寬鬆 |

#### 「綠色最難、放最後」有沒有證實？

- **順序本身沒有做對照實驗**：沒有比較過「綠先」和「綠後」的成功率。改順序是推論，試跑 3/3 只確認順序執行正確。
- 改順序當下的依據：只有早期少量測試 **（不確定）**。
- 事後的佐證：wide_v1（已是綠色最後、舊抓取動作）收集時，綠色失敗 69/274（25%），藍 4、紅 7。所以**在舊抓取動作下**綠色明顯最容易失敗。
- 修好抓取動作後不再成立：綠色角度測試 15/15；depause_v2 302 次只有紅、綠各 1 次落在箱外。
- 報告建議寫「為了降低第一步失敗的影響而調整順序」，不要寫「實驗證明順序較好」。

**wide_v1：綠色在哪裡失敗（舊抓取動作）**

![wide_v1：綠色在哪裡失敗（舊抓取動作）](docs/data_collection_notes/green_fail_positions.png)

#### 瞄準點改成積木中心：長什麼樣

程式拿到的是模型的「原點」，不是積木中心。三色的偏移不同（world 座標，cm）：

| 積木 | 中心相對原點（x, y） |
|---|---|
| 綠 | −0.6, +1.55 |
| 藍 | −3.6, 0 |
| 紅 | +1.05, 0 |

**改之前（179 筆實際資料中位數，俯視）：瞄準點 × 沒有對到積木中心 +**

![改之前（179 筆實際資料中位數，俯視）：瞄準點 × 沒有對到積木中心 +](docs/data_collection_notes/aim_before_fix.png)

**綠色改前改後示意：改前手指壓到積木**

![綠色改前改後示意：改前手指壓到積木](docs/data_collection_notes/green_aim_before_after.png)

**改之後的實際下降路線（depause_v1 2 集，沿 x 看；閉合時偏中心約 0–0.3 cm）**

![改之後的實際下降路線（depause_v1 2 集，沿 x 看；閉合時偏中心約 0–0.3 cm）](docs/data_collection_notes/aim_after_fix_side.png)

**綠色三種夾取角度：原版 22°、舊收集 90°、改後 18.5°**

![綠色三種夾取角度：原版 22°、舊收集 90°、改後 18.5°](docs/data_collection_notes/green_grasp_angles.png)

### 1.2 已做：時序修改（**未 commit**，只有 `depause_v1`、`depause_v2` 使用）

適用範圍見 1.0：**只有 depause_v2**（depause_v1 是過渡版本）。wide_v2、extremelight 等大部分資料**沒有**用到。

起因：舊示範有長時間不動或幾乎不動的片段，擔心 policy 學成「停著」。

| 項目 | 舊（wide_v2、extremelight） | 新（depause_v2） |
|---|---|---|
| hover 時間 | 固定 250（第 1 顆）／360 步 | 依距離：max(60, 距離 ÷ 0.0018 m) 步 |
| 第 2、3 顆 hover | **沒有內插**，手直接衝向目標再停著等（舊程式的 bug，已在 HEAD 程式碼確認） | 從各自起點等速移動 |
| approach | 150 步，末 30 步固定停住 | 100 步，不固定停 |
| 下降前、合爪前 | 時間到就做 | 手離目標 < 1 cm 且每步移動 < 0.2 mm 才做；最多等 60 步後**強制放行** |
| 每相位時長 | 固定 | 每集每相位 × 隨機 0.9–1.1（grasp、lower、retreat 為 1.0–1.1） |
| 其他相位 | grasp 30、lift 100、移到箱上 350、lower 50、retreat 30 | 同左 |
| 一集長度 | 3095 幀（51.6 秒） | 平均 2781（46.4 秒），範圍 2504–3073 |

- **條件式放行要設環境變數 `TOYBLOCKS_SETTLE=1`**，預設是關的。
- `depause_v2` 收集時的實際情況（含最後沒存的嘗試，各 906 次）：

| 判斷點 | 平均等待 | 等滿 60 步 | 放行時仍差 ≥ 1 cm |
|---|---|---|---|
| 下降前 | 37.6 步 | 297（33%） | 78（9%） |
| 合爪前 | 24.2 步 | 6 | 14（1.5%） |

所以報告**不能寫「一定到位才下降」**。

**兩個停頓判斷點：① 下降前、② 合爪前**

![兩個停頓判斷點：① 下降前、② 合爪前](docs/data_collection_notes/settle_points.png)

---

## 2. 資料集

方法占比：下表「筆電／3090 自製」的資料集都是 **100% 腳本式 state machine**。HF 狀態與 hash 是 2026-12-13 查詢結果。

| 資料集 | 集數 | 用途／差異 | HF commit hash | HF 狀態 |
|---|---|---|---|---|
| [fangfang777/toyblocks_wide_v2](https://huggingface.co/datasets/fangfang777/toyblocks_wide_v2) | 2085 | 主要大資料集，舊時序 | `5a003429513ab63989c3c46a1315bcc9da37cf48` | public、gated（手動審核） |
| [fangfang777/toyblocks_extremelight_v1](https://huggingface.co/datasets/fangfang777/toyblocks_extremelight_v1) | 300 | 極端燈光，舊時序 | `6f4ae0e4e39df51b3992241e6d736c006ab97bf4` | public、gated（手動） |
| [fangfang777/toyblocks_extremelight_v2](https://huggingface.co/datasets/fangfang777/toyblocks_extremelight_v2) | 194 | 更極端燈光，舊時序 | `6053dff84a29a5cab0c1899e8e149691fa323d10` | public、gated（手動） |
| [fangfang777/toyblocks_wide_20261208_855](https://huggingface.co/datasets/fangfang777/toyblocks_wide_20261208_855) | 855 | 12/08 夜間收集，**夾取順序綠→藍→紅**（舊動作） | `5bf00b6606151e56d1cfe6993e5e4f3c9521f600` | public、gated（手動） |
| `toyblocks_depause_v2` | 300 | 新時序（第 1.2 節） | 無 | **只在筆電，未上傳** |
| `toyblocks_wide_v1` | 201 | 較早版本，y 上限 1.00 | 無 | 只在筆電 |
| `toyblocks_depause_v1` | 2 | 過渡版本的時序，不要用 | 無 | 只在筆電 |
| `toyblocks_test_*`（3 個） | 2–4 | 管線測試，不要用 | 無 | 只在筆電 |
| [jimmy0214/toyblocks_sm_v1](https://huggingface.co/datasets/jimmy0214/toyblocks_sm_v1) | 175 | 兩個舊模型的訓練資料 | `0687dd44956d7d0f69738d0e9e501487e665a498` | public、gated（手動） |

- `jimmy0214/toyblocks_sm_v1` 由誰收、用什麼方法、什麼範圍：**（不確定）**，名稱的 `sm` 推測是 state machine。
- `wide_20261208_855` 由誰跑：**（不確定）**。它的 HF README 有說明（3 個 worker、SQLite 覆蓋資料庫、x 3.21–3.60、y 0.66–1.00、1004 次嘗試 855 成功）。
- 上傳時是設 private；目前查到是 public gated，誰改的、何時改的 **（不確定）**。

### 指令文字比例（每集隨機用一句）

| 資料集 | 形狀名稱（bridge/cylinder/triangle） | 顏色（green/blue/red） |
|---|---|---|
| wide_v2 | 1016 | 1069 |
| wide_20261208_855 | 410 | 445 |
| depause_v2 | 146 | 154 |
| extremelight v1 | 161 | 139 |
| extremelight v2 | 92 | 102 |
| wide_v1 | 107 | 94 |
| jimmy sm_v1 | **174** | **1** |

### 收集分佈與燈光

**wide_v2：每格起點集數**

![wide_v2：每格起點集數](docs/data_collection_notes/wide_v2_start_coverage.png)

**wide_v2：每集燈光**

![wide_v2：每集燈光](docs/data_collection_notes/wide_v2_lighting.png)

**depause_v2：起始位置（300 成功、2 失敗）**

![depause_v2：起始位置（300 成功、2 失敗）](docs/data_collection_notes/depause_v2_scatter.png)

**depause_v2：每格集數與失敗位置**

![depause_v2：每格集數與失敗位置](docs/data_collection_notes/depause_v2_heatmap.png)

**wide_v1：201 筆分佈**

![wide_v1：201 筆分佈](docs/data_collection_notes/coverage_wide_v1.png)

### 資料內容
- 前視＋手腕 RGB 640×480、60 fps；`observation.state` 9 維；`action` 8 維
- 自製資料集另有欄位 `lighting.rect_light`（強度、色溫）、`object_position.*`、`object_color.*`
- 只存成功的集；失敗集的燈光沒有記錄

---

## 3. 收集設定與理由

### 3.1 位置範圍：x 3.21–3.60、y 0.64–1.05 m（三色共用）

| 邊界 | 理由 |
|---|---|
| x 下限 3.21 | 箱子右緣約 3.11，x ≤ 3.19 時手會被箱子擋住（移除箱子驗證過） |
| y 下限 0.64 | 更靠近底座時關節碰極限（0.56 失敗；0.60、0.64 各試 1 次成功） |
| x 上限 3.60 | 3.64、3.70 成功，3.76 在桌邊失敗（少量測試） |
| 涵蓋公開評估 | 公開評估起點約 x 3.33–3.45、y 0.72–0.82（±3 cm），在範圍中間 |


**收集範圍與 12×12 格子（wide_v2）**

![收集範圍與 12×12 格子（wide_v2）](docs/data_collection_notes/area_grid_12x12.png)

### 3.2 方塊間距
- 收集：積木原點至少相距 **0.10 m**（避免重疊與手掌碰到鄰塊）
- 公開評估：最小 0.08 m。所以 8–10 cm 的擺法**收集資料沒有涵蓋**
- 選 0.10 這個數字的量化依據：**（不確定）**

### 3.3 覆蓋目標（平衡抽樣：只算成功的集，優先補少的格子）

| 資料集 | 格子 | 每格目標 |
|---|---|---|
| wide_v2 | 12×12 | 內部 12、最外圈 20（邊緣加密）；6 個 worker、3×RTX 3090 |
| depause_v2 | 10×10 | 3（剛好 300 集，全部格子已滿） |
| extremelight v1／v2 | 見 log **（不確定格數）** | 目標收不滿時平均分散即可（組內決定） |
| wide_v1、855 | 10×10 | 見上 |

- 夾取角度另加隨機 ±0.15 rad

### 3.4 燈光（rect light：強度、色溫 K）

| 用途 | 強度 | 色溫 | 備註 |
|---|---|---|---|
| 公開評估 | 2500–8000 | 3000–6500 | 依此決定收集範圍 |
| wide_v2、855、wide_v1、depause_v2 | 2500–8000 | 3000–6500 | 同公開評估 |
| extremelight v1（`TOYBLOCKS_LIGHT=extreme`） | 1500–10000 | 2200–8000 | **排除**公開範圍內的組合 |
| extremelight v2（`TOYBLOCKS_LIGHT=extreme2`） | 1000–12500 | 1000–10000 | **排除** v1 的框 |

- 渲染觀察：強度 500／1000／1500 看起來幾乎一樣（其他光源主導）；≥ 10000 漸白、15000 洗掉顏色；1000 K 全場偏紅、藍色變紫
- 燈光排除功能（`TOYBLOCKS_LIGHT`、`domain_randomization.py`）**未 commit**

**extremelight v1＋v2 的燈光分佈**

![extremelight v1＋v2 的燈光分佈](docs/data_collection_notes/light_extremelight.png)

**邊界燈光的渲染畫面**

![邊界燈光的渲染畫面](docs/data_collection_notes/light_boundary_front.png)

---

## 4. 試過但失敗或放棄的做法

樣本都很小（多為 10 集以內），只能說方向。

| 做法 | 結果 | 原因／推測 |
|---|---|---|
| 綠色 90° 夾取 | 放棄；瞄準點偏 2 cm 時 12/15（18.5° 15/15） | 夾在角上 |
| 放下／退回縮短成 30／15 步 | 8/10 | 高處丟下，紅壓藍、箱子被掀翻；改回 50／30 後 10/10 |
| 下降 150 → 100 步（早期版本） | 不採用（雖 4/4） | 手速上限約 13 cm/s，追不上，夾取偏高 |
| 時長倍率 ×1.0–1.2 | 10/10 但約 3400 步 | 離 60 秒時限太近 |
| hover 縮到 170、approach 100（無條件放行） | 4/7 | 藍色抓空或撞飛：手沒到就下降 |
| 上者＋條件式放行 | 10/10 | 後來改成依距離計算取代 |
| 條件式等待上限 15 步、拿掉末端 30 步 | 3/5 | 手離目標遠就合爪 |
| 強制放行要 < 3 cm，否則最多等 4 秒 | 10/10 但停頓變長（單次 3 秒） | 有些位置手**到不了**懸停點，多等沒用；30 次中 6 次超時 |
| 依距離 hover＋60 步放行（**最終採用**） | 10 個極端佈局 10/10 | 停頓合計 0–1.7 秒／集 |
| 每個程序開 2 個環境加速 | 只快約 13% | 存檔是 CPU 瓶頸 |
| 8 GB 筆電同時開兩個模擬 | 記憶體不足被系統砍掉 | 一個 Isaac Sim 約 7 GB RAM |

### 只討論、沒做
- **重試／恢復示範**（夾空後退回重夾，或加雜訊＋修正動作）：沒做
- 放寬停穩速度門檻（0.2 → 0.5 mm/步）：沒做
- 降低懸停高度，解決「到不了」：沒做
- 合併 extremelight v1＋v2：沒做（刻意分開上傳）
- 訓練 Diffusion Policy：沒做
- 備註：查過的理解是 LeRobot 的 Diffusion Policy、ACT 不吃語言指令；預設裁切對此場景是否太小 **（不確定，沒查 0.4.4 參數）**

---

## 5. 訓練與評估

### 5.1 模型（兩個都用舊的 175 集訓練；**新資料集還沒訓練任何模型**）

| 模型 | HF commit hash | 訓練設定 | 評估 |
|---|---|---|---|
| [fangfang777/smolvla_toyblocks_v1](https://huggingface.co/fangfang777/smolvla_toyblocks_v1) | `594e194ec4f0ecddaf5a95c958b6815b8692cf62` | base `lerobot/smolvla_base`、20000 步、batch 8、seed 42、影像增強關、約 0.38 epoch | 見下 |
| [fangfang777/act_toyblocks_decoder1_v1](https://huggingface.co/fangfang777/act_toyblocks_decoder1_v1) | `84ef91a2213213dd13c1b28433562ea275cc2f70` | 20000 步、batch 8、seed 42、chunk 100、`n_action_steps` 1、temporal ensemble 0.01、decoder 1 層 | **沒有評估紀錄** |

兩個模型在 HF 上是 public gated。

### 5.2 SmolVLA rollout（全部 seed = 42、1 env、時限 60 秒）

| 評估環境 | rollout 數 | 成功 | 備註 |
|---|---|---|---|
| 公開評估 `Public-ToyBlocksCollection-Eval-v0` | 完成 1 次 | 0/1 | 中途中斷，**不能當成功率** |
| 自訂訓練範圍版 `My-ToyBlocksCollection-TrainRangeEval-v0` | 3 | 0/3 | 1 次放進兩顆 |
| 同上（看是否跟指令） | 10 | 1/10 | 多數是手根本沒到積木（never_reached） |

- 名稱指令時綠色平均差 2.3 cm、顏色指令 11.9 cm。訓練資料 175 集只有 1 集顏色指令。「指令是原因」**（不確定）**：同 seed 全用名稱指令的對照沒做
- 這些評估**早於** rollout 第一幀過期畫面的修正（commit `99327bf`，上游 12/09 合併），修正後沒有重測
- 自訂訓練範圍版只用於診斷，**分數不能當考試成績**
- 紀錄：筆電 `outputs/模型評估/`、`outputs/rollout/*.jsonl`

### 5.3 別人回報、我們沒驗證的觀察 **（不確定）**
- 有人回報：卡住的集手臂停 30 秒以上，時限放寬到 120 秒成功率只從 12% 到 25%；temporal ensemble 實驗當時進行中。是哪個模型、哪份資料、幾次 rollout：**不知道**，不要寫進報告
- 組內觀察：目前的 ACT 抖動嚴重（沒有量化紀錄）

### 5.4 腳本示範者本身的測試（**不是 policy 成功率**）

| 測試 | 版本 | 結果 |
|---|---|---|
| 10 個固定極端佈局（角落、貼邊） | 舊時序 | 10/10 |
| 同上 | 最終版（depause_v2 用） | 10/10 |
| 公開評估環境，隨機起點 | 中間版（hover 170＋條件式），**非最終版** | 10/10 |
| 上列影片量夾取偏移（手腕畫面寬 640 px） | 同上 | 夾住後平均：藍 +7.7、紅 −2.0、綠 −1.7 px |

### 5.5 收集時的成功率

| 資料集 | 成功／嘗試 |
|---|---|
| wide_v2 | 2085／2091 |
| wide_20261208_855 | 855／1004 |
| depause_v2 | 300／302（失敗：1 次紅、1 次綠落在箱外） |
| extremelight v1 | 300／302 |
| extremelight v2 | 194／195 |

v2 那次失敗的同一佈局重跑 3 次都成功，原因 **（不確定）**。

---

## 6. 組員分工

**（不確定）——對話與 repo 裡沒有分工紀錄，請組員自己填。** 只能確定：

| 帳號／機器 | 看得到的事 |
|---|---|
| fangfang777（本組 fork 擁有者） | 主導腳本修改、筆電收集、SmolVLA 評估、上傳資料集與模型 |
| jimmy0214 | HF 上 175 集資料集在其帳號下 |
| 另一台 3×RTX 3090 機器 | 收 wide_v2（依 `HANDOFF_COLLECTION.md`），操作者是誰未記錄 |

程式修改、測試與畫圖有使用 AI 工具（Claude Code）協助；報告是否需要揭露請依課程規定。

---

## 7. 還沒解決的問題

**最重要**
1. 新時序是否讓 policy 變好：**沒有任何訓練或評估證據**。停頓會害 policy 卡住目前只是假設
2. 沒有完整的公開評估成功率（需要重新訓練後，用固定 seed 跑足夠次數）
3. `depause_v2` 與其他資料集時序不同，混合訓練的影響未知
4. 時序、燈光排除、畫圖腳本、新測試**未 commit**：
   `toy_blocks_collection.py`、`toy_blocks_collection_env_cfg.py`、`domain_randomization.py`、`scripts/datagen/plot_*.py`、`tests/test_toy_blocks_{phase_durations,settle}.py`

**示範品質**
- 懸停點在某些位置到不了（推測是關節極限或推力不足，沒驗證），強制放行後斜著下降
- 停穩速度門檻偏嚴，下降前仍有約三成等滿 1 秒
- 舊資料集（wide_v2、extremelight）有固定等待與第 2、3 顆 hover 的 bug
- 兩句指令意思相同、順序固定，資料**教不出**「依指令改變行為」
- 只有成功示範，沒有從錯誤恢復的資料
- 8–10 cm 的積木間距沒有涵蓋
- 只有模擬，沒有真機

**整理與授權**
- `改進紀錄.md`（停在 12/09）、`HANDOFF_COLLECTION.md`（舊時序 250／360 步、3100 幀）已過時，寫報告以本檔為準
- extremelight 兩個資料卡的草稿（筆電 `dataset_cards/`）沒上傳；授權寫 apache-2.0 **尚未確認**
- 多 GPU 資料合併流程在本筆電沒驗證過（wide_v2 在 HF 上是合併好的單一資料集）
