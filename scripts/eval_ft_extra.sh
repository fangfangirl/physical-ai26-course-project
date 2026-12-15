#!/bin/bash
# finetune 40k 的情境評估：和 75k 做過的情境、seed、集數一樣，方便同開局比較。GPU 0、1、3 各一個工作者。
#   setsid nohup scripts/eval_ft_extra.sh > outputs/eval_ft_extra.log 2>&1 &
set -u
cd "$(dirname "$0")/.." || exit 1
CK=outputs/train/act_nodwell_ft75k/checkpoints/040000/pretrained_model; OUT=outputs/eval_act_ft_nodwell
source scripts/sim_env.sh >/dev/null 2>&1
# 情境 seed 集數
JOBS=("near_8_10 42 16" "far_10 42 16" "near_8_10 43 16" "far_10 43 16" "full_space 42 16" "full_space 43 16" "full_space 44 16"
      "wide_pos 42 12" "hard_combo 42 12" "dark_ood 42 12" "ct_warm_ood 42 12" "ct_cool_ood 42 12" "ct_3000 42 12" "ext_dark 42 16")
worker() { # <第幾個> <gpu>
  sleep $((3 + $1 * 7))   # 錯開啟動，避免 rollout 記錄檔撞名
  local i sc seed n d
  for ((i = $1; i < ${#JOBS[@]}; i += 3)); do
    read -r sc seed n <<< "${JOBS[$i]}"; d=$OUT/x040000__${sc}_seed$seed
    [ -f $d/done ] && continue
    mkdir -p $d; cp -r $CK $d/
    python - $d/pretrained_model/config.json <<'P'
import json,sys;p=sys.argv[1];c=json.load(open(p));c['n_action_steps']=1;c['temporal_ensemble_coeff']=0.01;json.dump(c,open(p,'w'),indent=2)
P
    SCENARIO=$sc OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PRIVACY_CONSENT=Y CUDA_VISIBLE_DEVICES=$2 python scripts/rollout.py \
      --task eval/toy_blocks_scenarios_eval.py --policy_type lerobot-act --policy_checkpoint_path $d/pretrained_model \
      --eval_rounds $n --seed $seed --device cuda --enable_cameras --headless --video_dir $d/videos > $d/rollout.log 2>&1 && touch $d/done
    echo "$(date +%H:%M) GPU$2 $sc seed$seed 成功/集數=$(python -c "
import csv;e={r['episode']:r['status'] for r in csv.DictReader(open('$d/videos/analysis.csv'))};print(sum(v=='succeeded' for v in e.values()),'/',len(e))")"
  done; }
worker 0 3 & worker 1 0 & worker 2 1 &
wait; echo EXTRA_DONE
