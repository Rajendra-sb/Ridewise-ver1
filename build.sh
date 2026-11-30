#!/usr/bin/env bash
set -euo pipefail
pip install -r requirements.txt
streamlit run app.py --server.address 0.0.0.0 --server.port "${PORT:-8501}"
