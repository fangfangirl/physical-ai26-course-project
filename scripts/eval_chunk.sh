#!/usr/bin/env bash
# 新模型在公開情境用非 temporal ensemble 推論。用法：eval_chunk.sh <gpu> <seed> [每次執行步數，預設用 checkpoint 的 100]
cd "$(dirname "$0")/.."
source scripts/sim_env.sh >/dev/null 2>&1
d=outputs/eval_act_ft_nodwell/chunk${3:-}_s040000_seed$2; mkdir -p "$d"
OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PRIVACY_CONSENT=Y CUDA_VISIBLE_DEVICES=$1 python scripts/rollout.py \
    --task eval/toy_blocks_collection_eval.py --policy_type lerobot-act \
    --policy_checkpoint_path outputs/train/act_nodwell_ft75k/checkpoints/040000/pretrained_model ${3:+--policy_action_horizon $3} \
    --eval_rounds 16 --seed "$2" --device cuda --enable_cameras --headless --video_dir "$d/videos" > "$d/rollout.log" 2>&1
