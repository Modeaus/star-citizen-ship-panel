#!/bin/sh
# Publish the tested, approved state of a branch to the public mirror as ONE squashed commit.
#
#   tools/publish_public.sh "what changed"          # publishes main
#   tools/publish_public.sh "what changed" <ref>    # publishes another commit/branch
#
# The private repo (remote "origin") keeps the full history. The public repo (remote "public") gets only these
# snapshots on its main, built on the local branch "public", which shares no history with main, so no old
# commit, author e-mail or file version from the private history is ever published.
#
# Setup on a machine (once; none of this is in the repo):
#   git remote add public https://github.com/<you>/<public repo>.git
#   git config sc.publicname  "<name to publish as>"
#   git config sc.publicemail "<id>+<user>@users.noreply.github.com"
#   .git/info/publish-deny: one extended regex per line (your user name, e-mail, host names, home paths…);
#   the publish stops if any tracked file matches one.
set -eu
msg=${1:?usage: tools/publish_public.sh "message" [ref]}
ref=${2:-main}
cd "$(git rev-parse --show-toplevel)"

name=$(git config sc.publicname) || { echo "set git config sc.publicname" >&2; exit 1; }
email=$(git config sc.publicemail) || { echo "set git config sc.publicemail" >&2; exit 1; }
git remote get-url public >/dev/null 2>&1 || { echo "no 'public' remote" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "working tree not clean: commit or stash first" >&2; exit 1; }

deny=.git/info/publish-deny
if [ -s "$deny" ]; then
  if git grep -n -I -i -E -f "$deny" "$ref" -- . ':!ui/fonts'; then
    echo "personal data found (patterns in $deny): not published" >&2; exit 1
  fi
else
  echo "warning: no $deny, skipping the personal-data check" >&2
fi

tree=$(git rev-parse "$ref^{tree}")
parent=$(git rev-parse -q --verify refs/heads/public || true)
if [ -n "$parent" ] && [ "$(git rev-parse "$parent^{tree}")" = "$tree" ]; then
  echo "public is already at this tree: nothing to publish"; exit 0
fi
c=$(GIT_AUTHOR_NAME="$name" GIT_AUTHOR_EMAIL="$email" GIT_COMMITTER_NAME="$name" GIT_COMMITTER_EMAIL="$email" \
    git commit-tree "$tree" ${parent:+-p "$parent"} -m "$msg")
git update-ref refs/heads/public "$c"
git push public public:main
echo "published $(git rev-parse --short "$c") (= $ref $(git rev-parse --short "$ref"))"
