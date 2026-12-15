#!/bin/bash
# 針對單一 checkpoint 的補充評估：多個 seed、120 秒、chunk、各情境、前後相鄰 checkpoint。3 張 GPU（0、1、3）搶工作。
# 用法：scripts/eval_extra.sh <ckpt k，例如 75>   （會先等目前所有 rollout 結束）
set -u
cd /home/ai/Fang/physical-ai26-course-project
K=$1; CK=outputs/train/act_wide_v2_base/checkpoints; OUT=outputs/eval_act_wide_v2
while ps -eo args | grep -q '^python scripts/rollout'; do sleep 30; done
free -g | sed -n 2p; df -h . | tail -1
source scripts/sim_env.sh >/dev/null 2>&1
rm -rf $OUT/.claims_q_k$K; mkdir -p $OUT/.claims_q_k$K
# 名稱|checkpoint k|模式 te/chunk|情境|集數|時限(空=60)|seed|腳本 rollout/rollout_unstall
JOBS=(
 "s${K}_te__near_8_10|$K|te|near_8_10|16||42|rollout"
 "s${K}_te__far_10|$K|te|far_10|16||42|rollout"
 "s${K}_te__near_8_10_seed43|$K|te|near_8_10|16||43|rollout"
 "s${K}_te__far_10_seed43|$K|te|far_10|16||43|rollout"
 "s${K}_te_cm0.05|$K|te:-0.05|public|16||42|rollout"
 "s${K}_te__wide_pos|$K|te|wide_pos|12||42|rollout"  "s${K}_te__hard_combo|$K|te|hard_combo|12||42|rollout"  "s${K}_te__dark_ood|$K|te|dark_ood|12||42|rollout"
 "s${K}_te__ct_warm_ood|$K|te|ct_warm_ood|12||42|rollout"  "s${K}_te__ct_cool_ood|$K|te|ct_cool_ood|12||42|rollout"  "s${K}_te__ct_3000|$K|te|ct_3000|12||42|rollout"
 "s$((K-5))_te|$((K-5))|te|public|16||42|rollout"  "s$((K+5))_te|$((K+5))|te|public|16||42|rollout"
 "s${K}_te__ext_dark|$K|te|ext_dark|16||42|rollout"
 "s${K}_te__ext_bright|$K|te|ext_bright|16||42|rollout"
 "s${K}_te__ct_1500|$K|te|ct_1500|16||42|rollout"
 "s${K}_te__ct_15000|$K|te|ct_15000|16||42|rollout"
 "s${K}_te__color_light|$K|te|color_light|16||42|rollout"
 "s${K}_te__pos_out|$K|te|pos_out|16||42|rollout"
 "s${K}_te__yaw_ext|$K|te|yaw_ext|16||42|rollout"
)
prep() { local d=$OUT/$1; mkdir -p $d; cp -r $CK/$(printf %06d $(( $2 * 1000 )))/pretrained_model $d/
  case $3 in te*) local co=0.01; [[ $3 == te:* ]] && co=${3#te:}; python3 - $d/pretrained_model/config.json $co <<'P'
import json,sys;p=sys.argv[1];c=json.load(open(p));c['n_action_steps']=1;c['temporal_ensemble_coeff']=float(sys.argv[2]);json.dump(c,open(p,'w'),indent=2)
P
  ;; esac; }
worker() {
  sleep $(( $1 * 3 ))  # 錯開啟動，避免 rollout 記錄檔撞名
  for job in "${JOBS[@]}"; do
    IFS='|' read -r name ck mode scen n tl seed script <<< "$job"
    [ -d $OUT/$name ] && continue
    mkdir $OUT/.claims_q_k$K/$name 2>/dev/null || continue
    [ -d $CK/$(printf %06d $(( ck * 1000 )))/pretrained_model ] || { echo "$name: 沒有 ${ck}k，略過"; continue; }
    prep $name $ck $mode; d=$OUT/$name
    m="$mode"; [ "$seed" != 42 ] && m="$mode seed$seed"; [[ $name == *unstall* ]] && m="te+unstall0.03"
    printf '{"name":"%s","ckpt_k":%s,"mode":"%s","scenario":"%s","episodes":%s,"timeout_s":"%s"}\n' $name $ck "$m" $scen $n "${tl:-60}" > $d/meta.json
    local task=eval/toy_blocks_collection_eval.py; [ $scen != public ] && task=eval/toy_blocks_scenarios_eval.py
    local extra=(); [ -n "$tl" ] && extra+=(--episode_length_s $tl); [ $script = rollout_unstall ] && extra+=(--unstall_noise 0.03); [[ $mode == chunk[0-9]* ]] && extra+=(--policy_action_horizon ${mode#chunk})
    SCENARIO=$scen OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PRIVACY_CONSENT=Y CUDA_VISIBLE_DEVICES=$1 python scripts/$script.py \
      --task $task --policy_type lerobot-act --policy_checkpoint_path $d/pretrained_model \
      --eval_rounds $n --seed $seed --device cuda --enable_cameras --headless --video_dir $d/videos "${extra[@]}" > $d/rollout.log 2>&1
    echo "$(date +%H:%M) GPU$1 $name done exit=$?"
  done; }
for g in 0 1 3; do worker $g & done
wait; echo EXTRA_DONE; .venv/bin/python scripts/eval_summary.py > $OUT/EVAL_TABLE.log 2>&1
