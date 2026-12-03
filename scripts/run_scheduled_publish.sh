#!/usr/bin/env zsh
# 本機精準排程腳本（供 macOS launchd 呼叫，秒級準時發出，徹底避開 GitHub Actions 排隊延遲）
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

if [[ -f .env ]]; then
  set -a
  source .env
  set +a
fi

# 先同步遠端最新佇列狀態，避免與雲端排程衝突
git pull --rebase --autostash origin main >/dev/null 2>&1 || true

# 庫存不足時自動補稿（若未設定 LLM 金鑰則略過）
if [[ -n "${LLM_API_KEY:-}" || -n "${GEMINI_API_KEY:-}" ]]; then
  .venv/bin/python -m autopost generate --min-queue 6 --target-queue 12 --ratio 2 --status approved || true
fi

# 正式發文（啟用凌晨禁發與 180 分鐘最小間隔保護，與 GitHub Actions 雙保險不重發）
.venv/bin/python -m autopost publish --live --quiet-hours "00:30-07:00" --min-interval-minutes 180

# 寫回狀態並推送到 GitHub
git add posts.csv
if ! git diff --cached --quiet; then
  git commit -m "chore: 本機準時排程更新發文狀態"
  git push origin main || true
fi
