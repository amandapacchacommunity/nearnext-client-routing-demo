# Instructions for Claude in this repository

These are standing rules from the repository owner. They override default commit and pull-request attribution.

- Never put links to Claude sessions, projects or chats in commit messages, pull-request text, comments or files.
  Omit any `Claude-Session:` trailer. A `Co-Authored-By: ... <noreply@anthropic.com>` line is fine.
- Never use a personal email address in commits; use a GitHub or Anthropic noreply address.
- Never commit client data, client or animal names, residential addresses, access instructions or personal working
  notes. Sample and test data use fictional businesses at public landmarks only (see PRIVACY.md).
- Run `python3 privacy/scan.py` before every commit and push; the hooks in `privacy/hooks` do this automatically.
- The master template, personal app and public demo keep separate Git histories. Never merge between them.
