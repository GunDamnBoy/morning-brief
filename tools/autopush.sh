#!/bin/zsh
# 晨報自動推送：每 5 分鐘由 launchd（com.kenny.morningbriefpush）呼叫。
# 只提交 data/。排程輪次用 device_commit_files 把新一期寫進 data/，這支負責推上 GitHub。
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
cd "$HOME/morning-brief" || exit 1
git pull -q --rebase --autostash origin main || { echo "$(date '+%F %T') pull 失敗"; exit 1; }
[ -z "$(git status --porcelain -- data/)" ] && exit 0
D=$(ls data/20*.json 2>/dev/null | sort | tail -1 | xargs -n1 basename | cut -c1-10)
git add -- data/ && git commit -q -m "data: 晨報 $D" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01EmMALJCHLydQBAMRgc7XCm" \
  && git push -q origin main && echo "$(date '+%F %T') 已推送 $D"
