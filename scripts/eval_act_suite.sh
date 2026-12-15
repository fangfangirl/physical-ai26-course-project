#!/bin/bash
# 訓練結束後自動評估：3 張 GPU（0、1、3；GPU 2 留給顯示） 從同一個工作清單搶工作（mkdir 當鎖），清單前面的先做。
# 用法：scripts/eval_act_suite.sh <訓練 accelerate 的 pid>
set -u
cd /home/ai/Fang/physical-ai26-course-project
TRAIN_PID=$1; CK=outputs/train/act_wide_v2_base/checkpoints; OUT=outputs/eval_act_wide_v2; SEED=42
until [ -f $CK/270000/pretrained_model/model.safetensors ] && ! kill -0 $TRAIN_PID 2>/dev/null; do
  if ! kill -0 $TRAIN_PID 2>/dev/null; then echo "TRAIN EXITED WITHOUT 270000"; exit 1; fi; sleep 60; done
sleep 30; free -g | sed -n 2p; df -h . | tail -1
source scripts/sim_env.sh >/dev/null 2>&1
rm -rf $OUT/.claims; mkdir -p $OUT/.claims
# 工作格式：名稱|checkpoint(k)|模式 te/chunk|情境|集數|時限秒(空=預設 60)
JOBS=(
 "s270_te|270|te|public|16|"          "s270_chunk|270|chunk|public|16|"
 "s200_te|200|te|public|16|"          "s270_te_120s|270|te|public|16|120"
 "s270_te__wide_pos|270|te|wide_pos|12|"      "s270_te__hard_combo|270|te|hard_combo|12|"
 "s270_te__ct_3000|270|te|ct_3000|12|"        "s270_te__ct_6500|270|te|ct_6500|12|"
 "s270_te__ct_warm_ood|270|te|ct_warm_ood|12|" "s270_te__ct_cool_ood|270|te|ct_cool_ood|12|"
 "s270_te__dark_ood|270|te|dark_ood|12|"      "s270_te__bright_ood|270|te|bright_ood|12|"
 "s270_te__yaw_big|270|te|yaw_big|12|"
 "s100_te|100|te|public|16|"  "s150_te|150|te|public|16|"  "s250_te|250|te|public|16|"  "s260_te|260|te|public|16|"
 "s50_te|50|te|public|16|"    "s75_te|75|te|public|16|"    "s125_te|125|te|public|16|"  "s175_te|175|te|public|16|"
 "s225_te|225|te|public|16|"  "s25_te|25|te|public|16|"    "s200_chunk|200|chunk|public|16|"
)
prep() { # <名稱> <ckpt k> <模式>
  local d=$OUT/$1; mkdir -p $d; cp -r $CK/$(printf %03d $2)000/pretrained_model $d/ 2>/dev/null || cp -r $CK/$(printf %06d $(( $2 * 1000 )))/pretrained_model $d/
  if [ $3 = te ]; then python3 - $d/pretrained_model/config.json <<'P'
import json,sys;p=sys.argv[1];c=json.load(open(p));c['n_action_steps']=1;c['temporal_ensemble_coeff']=0.01;json.dump(c,open(p,'w'),indent=2)
P
  fi; }
worker() { # <gpu>
  for job in "${JOBS[@]}"; do
    IFS='|' read -r name ck mode scen n tl <<< "$job"
    mkdir $OUT/.claims/$name 2>/dev/null || continue
    [ -d $CK/$(printf %06d $(( ck * 1000 )))/pretrained_model ] || { echo "$name: 沒有 checkpoint ${ck}k，略過"; continue; }
    prep $name $ck $mode; d=$OUT/$name
    printf '{"name":"%s","ckpt_k":%s,"mode":"%s","scenario":"%s","episodes":%s,"timeout_s":"%s"}\n' $name $ck $mode $scen $n "${tl:-60}" > $d/meta.json
    local task=eval/toy_blocks_collection_eval.py; [ $scen != public ] && task=eval/toy_blocks_scenarios_eval.py
    local extra=(); [ -n "$tl" ] && extra=(--episode_length_s $tl)
    SCENARIO=$scen OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PRIVACY_CONSENT=Y CUDA_VISIBLE_DEVICES=$1 python scripts/rollout.py \
      --task $task --policy_type lerobot-act --policy_checkpoint_path $d/pretrained_model \
      --eval_rounds $n --seed $SEED --device cuda --enable_cameras --headless --video_dir $d/videos "${extra[@]}" > $d/rollout.log 2>&1
    echo "$(date +%H:%M) GPU$1 $name done exit=$?"
  done; }
for g in 0 1 3; do worker $g & done
wait; echo SUITE_DONE; .venv/bin/python scripts/eval_summary.py > $OUT/EVAL_TABLE.log 2>&1
