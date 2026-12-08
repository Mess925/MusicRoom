# Get dev into main during the day without splitting the two branches. main only ever
# fast-forwards, so the release check and the nightly release keep working.
#
# Run from MusicRoomBackend/:  make sync-main      (DRY_RUN=1 only shows what it would do)
# Your checked-out branch and files are not touched. It does not run any tests.
set -euo pipefail

git fetch --quiet origin main dev
main="$(git rev-parse origin/main)"
dev="$(git rev-parse origin/dev)"

if [ "$main" = "$dev" ]; then
  echo "main and dev are already the same."
  exit 0
fi

# The commit both branches should end up on.
if git merge-base --is-ancestor "$main" "$dev"; then
  new="$dev"
elif git merge-base --is-ancestor "$dev" "$main"; then
  new="$main"
else
  echo "main has commits that dev doesn't, so they are merged back into dev as well."
  if ! tree="$(git merge-tree --write-tree "$dev" "$main")"; then
    echo "They conflict. Merge origin/main into dev yourself, then run this again." >&2
    exit 1
  fi
  new="$(git commit-tree "$tree" -p "$dev" -p "$main" -m "Merge main back into dev")"
fi

if [ "$new" != "$main" ]; then
  echo "Going to main:"
  git log --oneline --no-merges "$main..$new"
fi
if [ "$new" != "$dev" ]; then
  echo "Going to dev:"
  git log --oneline "$dev..$new"
fi

if [ -n "${DRY_RUN:-}" ]; then
  echo "Dry run: nothing was pushed."
  exit 0
fi
answer=""
read -r -p "Push? [y/N] " answer || true
if [[ "$answer" != [yY] ]]; then
  echo "Nothing was pushed."
  exit 1
fi

# Plain pushes: Git rejects them if either branch has moved since the fetch above.
if [ "$new" != "$dev" ]; then
  git push origin "$new:refs/heads/dev"
fi
if [ "$new" != "$main" ]; then
  git push origin "$new:refs/heads/main"
fi
echo "main and dev are now at $(git rev-parse --short "$new")."
