#!/bin/sh
# Turn on NearNext's privacy hooks for this clone. Run once after every fresh clone:
#   sh privacy/install-hooks.sh
set -e
root="$(git rev-parse --show-toplevel)"
cd "$root"
chmod +x privacy/hooks/pre-commit privacy/hooks/pre-push
git config core.hooksPath privacy/hooks
echo "Privacy hooks on: every commit and push is scanned first."

email="$(git config user.email || true)"
case "$email" in
  *@users.noreply.github.com|noreply@anthropic.com) echo "Commit email OK: $email" ;;
  *) echo "WARNING: commits here would use '$email'."
     echo "  Set your GitHub noreply address (GitHub > Settings > Emails), e.g.:"
     echo "  git config user.email 'ID+username@users.noreply.github.com'" ;;
esac

list="${NEARNEXT_DENYLIST:-$HOME/.config/nearnext/denylist.txt}"
if [ -f "$list" ]; then
  echo "Private denylist found: $list"
else
  echo "WARNING: no private denylist at $list (see PRIVACY.md). Pushes to the public demo are blocked without it."
fi
