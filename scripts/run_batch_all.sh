#!/usr/bin/env bash
# Regenerates every precomputed dataset shipped with the lab (configurations, G(r) tables),
# the conformal figures and the validation report.  About 20 minutes on a 64-core workstation;
# the correlation tables dominate and scale with the number of cores (hours on a laptop).
#
# Usage: bash scripts/run_batch_all.sh          (logs in data/logs/)
#        PYTHON=/path/to/python bash scripts/run_batch_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python}
mkdir -p data/logs
run() { local log=$1; shift; echo "[$(date +%H:%M:%S)] $* > data/logs/$log"; "$PY" -u "$@" > "data/logs/$log" 2>&1; }

run sample_configs.log          scripts/sample_configs.py --L 512 1024 --T 1.5 1.2 1.1 1.05 1.0 0.95 0.9
run sample_configs_balanced.log scripts/sample_configs.py --L 512 1024 --T 1.0 --max-abs-m 0.05
run correlation_L512.log        scripts/measure_correlation.py --L 512 --T 1.5 1.3 1.2 1.1 1.05 1.02 1.0 0.95 0.9 --samples 400
run correlation_L64.log         scripts/measure_correlation.py --L 64 --T 1.5 1.2 1.1 1.0 --samples 400
run correlation_L128.log        scripts/measure_correlation.py --L 128 --T 1.0 --samples 400
run correlation_L256.log        scripts/measure_correlation.py --L 256 --T 1.0 --samples 400
run correlation_L1024.log       scripts/measure_correlation.py --L 1024 --T 1.0 1.1 --samples 200
run figures_inversion.log       scripts/make_conformal_figures.py --L 1024
run figures_balanced.log        scripts/make_conformal_figures.py --L 1024 --critical-name L1024_T1.000Tc_seed1_balanced --suffix _balanced
run figures_power.log           scripts/make_conformal_figures.py --L 1024 --map power --a 0.5 --p 2
run validate.log                scripts/validate.py
echo "[$(date +%H:%M:%S)] done"
