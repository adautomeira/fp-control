# fp-control — Agent Instructions

## Installation — always visible to the user

The two skills work best installed as global commands, with the report assets and reference files in `~/.fp-control/`. You do the installing, with whatever file tools or shell you have: it is a plain file copy and needs no script. It writes files outside this repository, so it is **never silent**: always tell the user what the status is and what you are about to do.

`~` is the user's home directory (`%USERPROFILE%` on Windows).

### Where the files go

| Platform | Skill locations |
|----------|-----------------------|
| Claude Code | `~/.claude/commands/fp-control.md` and `~/.claude/commands/fp-control-html.md` |
| Cursor | `~/.cursor/rules/fp-control.mdc` and `~/.cursor/rules/fp-control-html.mdc` |
| Windsurf | `~/.codeium/windsurf/memories/fp-control.md` and `~/.codeium/windsurf/memories/fp-control-html.md` |
| Any other agent | Both files in the platform's global instructions or memories directory |
| All platforms (report assets and references) | `~/.fp-control/` — every file in `assets/` (`fp-report.html`, `fpa.sh`, `fpa.ps1`, `fpa.py`, `LICENSE-js-yaml`), and `references/` as `~/.fp-control/references/` (`yaml-schema.md`, `enhancement-mode.md`, `design-advisor.md`) |

### The install record

`~/.fp-control/INSTALLED` is a text file listing what was installed and from which commit:

```
commit=<full hash of the checkout, or unknown>
repository=<web address of the origin remote, e.g. https://github.com/adautomeira/fp-control>
installed_at=<UTC time, e.g. 2026-12-30T22:00:00Z>
source=<path of this repository>
file <full path of an installed file>
```

There is one `file` line per installed file. The installed skills read `commit` and `repository` to tell whether they are outdated, from any folder and without this checkout. Keep the hash here only: do not write it into the skill files (they would no longer match their source) or into an agent's memory (other agents cannot read it). Records written by the former `install.sh` also have `platforms=` and `dests=` lines and a checksum between `file` and the path; ignore those. `source` is informational: the clone may have been moved or deleted since, so never rely on that path.

### Check the status (read-only)

When you read this file inside this repository:

1. If git and the network are available, run `git fetch` and see whether the checkout is behind `origin/main`.
2. Compare each installed file with its source in this checkout. Take the installed files from the record; without a record, look in the locations above for the platforms this user has. Ignore line-ending differences (CRLF/LF) in every comparison. Each file is one of:
   - **up to date** — same as the source.
   - **not installed** — the file is missing.
   - **update available** — differs from the source, but matches the version in the recorded commit (`git show <commit>:<source path>`).
   - **edited** — differs from both. If you cannot make the second comparison (no git, no record, unknown commit), treat the file as edited.
3. Tell the user the result in one or two lines, e.g. *"fp-control: in sync with origin/main (2b7b307); installed copies up to date"* or *"fp-control is 2 commits behind origin/main — run `git pull`"*. If everything is up to date, there is nothing else to do.
4. Otherwise say which files are missing or outdated, and ask whether to install or update, unless the user already asked you to. If the checkout is behind, suggest `git pull` first.

### Install or update

On the user's go-ahead:

1. If this clone is in a temporary folder, tell the user that updating needs a clone, and suggest keeping one in a permanent place. Installed files work without it.
2. Pick the platforms: those in the record, else the ones the user has. Name them before you copy.
3. Copy the files unchanged; do not retype, summarize, or reformat them. **Never overwrite an edited file without asking about that file**: show what differs and let the user choose.
4. Compare every copied file with its source.
5. Write the install record. Keep listing edited files the user chose to keep.
6. Report which files you installed, updated, or kept, and remind the user to restart open agent sessions.

**If you cannot write outside the workspace**, say so plainly and give the user the list of files to copy and where. Do not claim the skills are installed when they are not.

### Uninstall

On request, show the files in the record, ask about any that were edited, then delete those files and the record. Remove `~/.fp-control/references/` and `~/.fp-control/` only if they are empty. Delete nothing that is not in the record.

### Leftover git hooks from `install.sh`

The former `install.sh` added `post-merge` and `post-rewrite` hooks to this checkout. They call a script that no longer exists, so every `git pull` prints an error. If a hook in the directory given by `git rev-parse --git-path hooks` contains `added by install.sh`, offer to delete it. Leave any other hook alone.

## How to use

This repository provides two skills:

- **`fp-control`** — runs an FPA session (counting, AFP, enhancement mode) and saves results to a `.fpa.yaml` file
- **`fp-control-html`** — reads a `.fpa.yaml` file and generates a self-contained HTML report

**Claude Code** — use `/fp-control` and `/fp-control-html` as slash commands once installed (see above).

**Other agents** — read `fp-control.md` or `fp-control-html.md` directly. `fp-control.md` loads `references/design-advisor.md` (boundary and summary steps), `references/yaml-schema.md` (save step) and `references/enhancement-mode.md` (Enhancement Project Mode) when it needs them; give the agent those files too (or install them).

## What the skills do

**`fp-control`** supports two counting modes:

*Development Project* — counting a new system from scratch:
1. Define the system boundary
2. Identify and weight data functions (ILF, EIF)
3. Identify and weight transaction functions (EI, EO, EIQ)
4. Calculate Unadjusted Function Points (UFP)
5. Rate the 14 General System Characteristics and calculate Adjusted Function Points (AFP) (optional)
6. Produce an effort estimate (optional)
7. Produce a planning summary — including scope tracking: deferred items, rejected items, and dated negotiation notes
8. Save the analysis as a `.fpa.yaml` file

*Enhancement Project* — measuring changes to a deployed system:
1. Load a baseline `.fpa.yaml` (or a known baseline UFP)
2. Classify existing functions as Unchanged / Changed / Deleted
3. Count new functions (ADD) and one-time conversion functions (CFP)
4. Calculate EFP (size of the enhancement: ADD + CHG after + CFP + DEL) and Updated UFP (new application baseline)
5. Recalculate AFP on the updated baseline (optional)
6. Produce an effort estimate based on EFP (optional)
7. Save as a new `.fpa.yaml` with `project_type: enhancement`

**`fp-control-html`** — reads any `.fpa.yaml` (development or enhancement, single-file or split) and generates a self-contained HTML report from a fixed template (`assets/fp-report.html`) — with tabs, charts, dark/light mode, print support, and a **Scope tab** (when present) surfacing deferred items, rejected scope, and stakeholder notes.
