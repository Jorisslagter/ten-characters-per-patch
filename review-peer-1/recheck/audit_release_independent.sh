#!/bin/zsh
# Independent privacy/dependency audit of a release folder.
# Usage: AUDIT_PRIVATE='name1|name2|...' audit_release_independent.sh <release dir>
# AUDIT_PRIVATE holds the private names to look for (username, hosts, company, internal projects); it is kept out of this file on purpose.
R=${1:?release dir}; cd $R
echo "## files by type"; find . -type f | sed -E 's/.*\.([A-Za-z0-9]+)$/\1/' | sort | uniq -c | sort -rn
echo "## hidden files / binaries / caches"; find . -name '.*' -o -name '__pycache__' -o -name '*.pyc' -o -name '*.bak*' -o -name 'target' | head
echo "## text grep: user paths, usernames, hosts"
grep -rnI -E '/Use[r]s/|/hom[e]/|/priv[a]te/tmp|scratchp[a]d' . | cut -c1-200
echo "## private names (company, account, internal projects)"
grep -rnIi -E "${AUDIT_PRIVATE:?set AUDIT_PRIVATE}" . | cut -c1-200
echo "## emails"; grep -rnIoE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' . | sort | uniq -c
echo "## secrets"; grep -rnIoE 'sk-ant-[A-Za-z0-9_-]{4}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{8}|xox[bp]-|AKIA[0-9A-Z]{12}|BEGI[N] [A-Z ]*PRIVATE KEY|api[_-]?ke[y]|beare[r] [A-Za-z0-9]' . | cut -c1-120 | sort | uniq -c
echo "## session ids (uuid) and claude session urls"; grep -rnIoE '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|claude\.ai/code/session' . | cut -d: -f1 | sort | uniq -c
echo "## usd / account fields"; grep -rnI -E '"u[s]d"|"acc[o]unt"' . | cut -c1-160 | head
echo "## binaries/pdf/png/svg: strings"
for f in $(find . -type f \( -name '*.pdf' -o -name '*.png' -o -name '*.svg' -o -name '*.jpg' -o -name '*.gz' -o -perm +111 \) ); do
  h=$(strings -a "$f" | grep -iE "/Use[r]s/|${AUDIT_PRIVATE}|@[a-z0-9-]+\.(com|nl|io)|Author|Creator|Producer|Software" | sort -u | head -4 | tr '\n' ' | ')
  [ -n "$h" ] && echo "$f: $h"
done
echo "## references to files outside the package (.. paths, absolute paths, env-located binaries)"
grep -rnI -E "\.\./\.\.|os\.path\.expanduser|/System/Library|KRIMP_BIN|${AUDIT_PRIVATE}" --include='*.py' --include='*.sh' --include='*.rs' --include='*.typ' --include='*.toml' . | cut -c1-200
