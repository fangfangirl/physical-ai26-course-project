#!/usr/bin/env bash
# Host simulator worker. Pass generate.py flags unchanged.
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/sim_env.sh
# Fabric camera views require logical cuda:0 in Isaac Sim 5.1.
# Vulkan renderer selection uses the physical index, so set both explicitly.
COLLECT_GPU="${COLLECT_GPU:-0}"
export CUDA_DEVICE_ORDER=PCI_BUS_ID
export CUDA_VISIBLE_DEVICES="$COLLECT_GPU"
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 PXR_WORK_THREAD_LIMIT=8
exec python scripts/datagen/generate.py "$@" \
  --kit_args "--/renderer/activeGpu=${COLLECT_GPU} --/renderer/multiGpu/enabled=false --/plugins/carb.tasking.plugin/threadCount=8"
