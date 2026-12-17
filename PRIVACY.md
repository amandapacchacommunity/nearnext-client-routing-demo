# Privacy rules for NearNext

NearNext handles client schedules and locations, so this repository follows a few fixed rules.
They apply to every NearNext repository, private ones included.

## What never goes into Git

- **Client data:** schedules, CSV or calendar exports, spreadsheets, "Save my work" files. `.gitignore` blocks
  the common file types, and the privacy check fails if one is added anyway.
- **Client identities:** real client, household or business names, and any animal names.
- **Homes:** residential street addresses, and any instructions for getting in.
- **Personal working notes** about clients or your own business.
- **Personal contact details:** personal email addresses or phone numbers, in files or in commit metadata.
- **Links to Claude sessions, projects or chats** in files, commit messages or pull requests of any NearNext
  repository, private ones included.
- **Secrets:** `.streamlit/secrets.toml`, `.env` files, keys or tokens. Use the host's secrets settings instead.

Keep real data in a private, access-controlled folder outside every repository (for example an encrypted folder on
your computer or your private cloud drive), and import it into the app when you need it.

## Sample, example and test data

Only **fictional businesses** placed at **public landmarks** are allowed:

- Cross streets near public institutions, e.g. `E 82nd St & 5th Ave` (The Met) or `E 79th St & 3rd Ave` (a library).
- Street addresses with a house number only if listed in [`privacy/approved-locations.txt`](privacy/approved-locations.txt),
  which holds public buildings only (libraries, museums, a theatre).
- Notes describe the kind of work ("Consultation", "Project review"), never how to get in or who the client is.

The business names in the sample data are invented. Any resemblance to a real business is coincidental.

## The privacy check

`privacy/scan.py` is plain Python with no extra packages. It fails on client data files, secrets files,
house-number addresses that aren't approved, email addresses other than GitHub or Anthropic `noreply`
addresses, phone numbers, access instructions, service-platform or animal-care wording, Claude links,
and anything on your private denylist.

```
python3 privacy/scan.py                   # all files in the working folder
python3 privacy/scan.py --commits HEAD    # every commit on this branch (contents, emails, messages)
```

### Turn on the hooks (once per clone)

```
sh privacy/install-hooks.sh
```

- **pre-commit** scans what you are about to commit.
- **pre-push** scans every commit the push destination doesn't already have, **before anything is sent**: file
  contents, author and committer emails, and commit messages. It asks the destination itself which commits it
  has, so commits on other remotes, in bundles or in another clone are still scanned. If it can't reach the
  destination it scans the whole history being pushed, and it refuses a push that would send new commits with
  nothing scanned.
- `python3 privacy/test_scan.py` checks the pre-push logic itself (multiple remotes, bundles, new branches,
  unrelated histories) using throwaway repositories.
- The GitHub Actions workflow runs the same check again, with findings redacted from public logs. It is a
  second line of defence only, because it runs after a push has already reached GitHub.

Do not skip the hooks with `--no-verify`.

### Your private denylist (outside Git)

Real names you never want published go into a file that is **not** in any repository:
`~/.config/nearnext/denylist.txt` (or the path in `NEARNEXT_DENYLIST`). One entry per line, either plain text or
a hash, so the file itself doesn't hold the name in plain text:

```
python3 privacy/scan.py --hash "Name To Block" >> ~/.config/nearnext/denylist.txt
```

The hash only hides the name from a casual look; keep the file private all the same. In the public demo,
commits and pushes are refused until this file exists.

### Commit email

Use your GitHub noreply address in every NearNext repository (GitHub › Settings › Emails shows it), and turn on
"Keep my email addresses private" and "Block command line pushes that expose my email":

```
git config user.email "ID+username@users.noreply.github.com"
```

## Which repository holds what

| Repository | Visibility | `privacy/policy.json` |
|---|---|---|
| Master template | Private | `private` |
| Personal app | Private | `private` |
| Public demo | Public | `public`: personal commit emails are errors, not warnings |

Claude links in files or commit messages are errors in every repository.

The three repositories keep separate Git histories. Shared files move between them only as reviewed copies,
never by merging histories.
