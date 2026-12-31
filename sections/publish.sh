#!/bin/sh
# publish.sh NAME FILE... : puts finished zips on their own branch build-NAME, with no history
set -e; N=$1; shift; F=$(realpath "$@"); T=$(mktemp -d); git -C /home/claude/beamng-m1 config --get remote.origin.url > $T.url; cd $T; git init -q -b build-$N; git remote add origin "$(cat $T.url)"
git config user.name "$(git -C /home/claude/beamng-m1 log -1 --format=%an)"; git config user.email "$(git -C /home/claude/beamng-m1 log -1 --format=%ae)"; git config core.compression 0
for f in $F; do cp $f .; done; sha256sum *.zip > SHA256SUMS; git add -A; git commit -qm "Built mod files: $N

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Nci2SCMvdeZ76cZGVibfz8"
git push -qf origin build-$N && echo "pushed build-$N $(git rev-parse --short HEAD)"; cd /; rm -rf $T $T.url
