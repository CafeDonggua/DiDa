#!/usr/bin/env bash
set -euo pipefail

# 簡易 smoke 測試，確認 CLI 可執行。
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  echo "請在虛擬環境中執行此腳本" >&2
  exit 1
fi

python -m dida.cli.main --help >/tmp/dida_cli_help.txt
echo "Dida CLI help captured於 /tmp/dida_cli_help.txt"
