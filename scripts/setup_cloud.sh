#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv-cloud
.venv-cloud/bin/python -m pip install --upgrade pip
.venv-cloud/bin/python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
.venv-cloud/bin/python -m pip install -r requirements-cloud.txt
.venv-cloud/bin/python -m pip check
.venv-cloud/bin/python -m unittest discover -s sawit_biometrik -p test_pipeline.py -v
