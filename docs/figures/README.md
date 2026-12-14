# 圖片與影片索引

圖片分三個資料夾；影片在 `../影片/`。

## 1_收集範圍

| 檔案 | 內容 |
|---|---|
| 最終格子_12x12.png | **最終收集範圍與 12×12 格子**（x 3.21–3.60、y 0.64–1.05，外圈 20 筆、內部 12 筆） |
| coverage_201.png | **最新**：201 筆的起點分佈與每格筆數（藍／紅／綠） |
| coverage_now.png | 179 筆時的分佈（較早版本） |
| green_fail.png | 綠色在哪裡失敗：每次嘗試的起點與分區失敗率（最右一欄 75%） |
| first_episode.png | 第 1 筆示範的時間序拼圖（藍→紅→綠，左前方相機、右手腕相機） |
| dataset_v1_all.png | 舊資料集（175 筆）所有起點 |
| dataset_v1_first6.png | 舊資料集前 6 筆的起點 |
| toyblocks_range.png | 收集範圍示意 |
| toyblocks_simulated_300.png | 依抽樣邏輯模擬收滿 300 筆的樣子 |
| toyblocks_examples.png | 起點範例 |
| toyblocks_test20_result.png | 早期 20 次測試的成功／失敗位置 |
| toyblocks_edges.png | 範圍邊緣的檢查 |

## 2_手臂與夾取

手臂能到哪裡：

| 檔案 | 內容 |
|---|---|
| toyblocks_reach.png、toyblocks_reach_measured.png | 手臂可達範圍（估計與實測） |
| toyblocks_why_green.png | 為何綠色在某些位置到不了 |
| toyblocks_side.png | 側視圖 |

綠色的夾取與失敗：

| 檔案 | 內容 |
|---|---|
| green_shape.png | 綠色模型三視圖（C 形缺口、斜 18.5°） |
| green_3d.png | 綠色立體圖，含手指（現在 vs 改後） |
| green_angle.png | 90° 與 18.5° 夾法的寬度與空隙 |
| green_three.png | 三種夾法俯視：老師原版 22°、舊收集 90°、改後 18.5° |
| green_aim.png | 瞄準點偏掉 2.5 cm，手指壓到積木 |
| green_fail_grasp.png | 失敗影片放大：手指壓到積木、推歪、夾空 |
| green_descent_side.png | 下降過程側視（現在 vs 想要） |
| green_descent_error.png | 179 筆資料的下降水平偏差（中位數） |
| green_depth.png | 指墊貼的那一面（C 形）與夾取高度 |
| new_run3_green.png | 新版第 1 版綠色失敗：手掌頂到積木後滑開 |

三顆積木一起看：

| 檔案 | 內容 |
|---|---|
| three_blocks_aim.png | 三顆的積木原點、中心、瞄準點、實際夾取位置（俯視） |
| actual_new_runs.png | **實際跑出來的樣子**：新版（加停止高度）3 個極端位置，積木照真實高度與形狀，兩個方向 |
| now_vs_wanted.png | 現在 vs 想要，俯視與下降路線 |
| side_with_blocks.png | 沿 y 方向看，積木照實際高度 |
| side_with_blocks_x.png | 沿 x 方向看 |
| red_triangle_x.png | 紅色三角柱：夾在尖頂 vs 偏開 |
| all_grasps.png | 三顆的夾爪實際樣子與夾取高度（含模擬畫面） |

早期比較：

| 檔案 | 內容 |
|---|---|
| toyblocks_22_vs_90.png | 綠色 22° 與 90° 夾取比較 |
| toyblocks_grasp_compare.png | 夾取方式比較 |
| toyblocks_rotation.png | 積木旋轉與夾取角度 |
| toyblocks_old_vs_new.png | 舊 vs 新夾取 |

## 3_模型評估

| 檔案 | 內容 |
|---|---|
| toyblocks_model_follow.png | 舊 SmolVLA 的夾爪是否跟著指令走（名稱 vs 顏色） |

---

## 影片（`../影片/`）

| 檔案 | 內容 |
|---|---|
| 01_第一筆示範_藍紅綠.mp4 | 第 1 筆正式示範，左前方相機＋右手腕相機 |
| 02_舊版_綠色在右側失敗.mp4 | 舊版綠色在右側（3.58, 0.84）夾空，約 31–35 秒 |
| 03_新版第1版_未加停止高度_run1～3.mp4 | run1 成功；run2、run3 綠色夾空（手往下壓到滑開） |
| 04_新版_加停止高度_run1～3.mp4 | 同樣三個極端位置，全部成功 |
| 05_低位置_y0.64／y0.60／y0.56.mp4 | 三顆排成一排、越來越靠近底座；0.56 失敗（藍色被推下桌） |

其他影片（在專案資料夾）：

- `physical-ai26-course-project/outputs/早期測試/video/`：綠色 22° 與 90° 各 5 次
- `physical-ai26-course-project/outputs/模型評估/eval_smolvla_v1*/`：舊 SmolVLA 的評估影片（前方＋手腕）

## 4_光線

| 檔案 | 內容 |
|---|---|
| 光線分佈_v1.png | 舊資料集 201 筆的光線強度與色溫分佈 |
| 四個極端光線.png | 光線範圍四個極端組合的畫面 |
