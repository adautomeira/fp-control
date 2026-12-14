# Changelog

Schema versions of the `.fpa.yaml` format (the `fp_control` key). Both skills read every version listed here; `/fp-control` always saves with the current one.

## Plugin 1.0.0 — Claude Code plugin — 2026-12-14

Not a schema change — `.fpa.yaml` files are unaffected.

- The repository is now a Claude Code plugin and its own marketplace (`.claude-plugin/`): `/plugin marketplace add adautomeira/fp-control`, then `/plugin install fp-control@fp-control`. Updates come through `/plugin marketplace update fp-control` and are offered only when `version` in `.claude-plugin/plugin.json` is bumped on the `release` branch, which the marketplace installs from.
- The skills moved to `skills/fp-control/SKILL.md` and `skills/fp-control-html/SKILL.md`. Both look for assets and references in the plugin first (`${CLAUDE_PLUGIN_ROOT}`), then in the repository, then in `~/.fp-control/`.
- `install.sh` reads the skills from their new location; what it installs and where is unchanged.

## Skill structure — 2026-11-07

Not a schema change — `.fpa.yaml` files are unaffected.

- `fp-control.md` is split to load less context per run (710 → ~300 lines): the YAML file formats moved to `references/yaml-schema.md` and Enhancement Project Mode (Steps E1–E9) to `references/enhancement-mode.md`. The skill reads each only when it reaches that point. `install.sh` installs them to `~/.fp-control/references/`; run `bash install.sh install` to update.
- New `references/design-advisor.md`: at the boundary step the skill may ask one "why" question when the answer changes the boundary, the size or the design; the summary adds up to three observations (citing function IDs, ending as questions or trade-offs) in a section labelled as not affecting the count. Chat only — nothing is added to the `.fpa.yaml`.
- Both skills gained a `name` field and broader trigger descriptions (function points, IFPUG, sizing for contracts, change requests, report requests).

## Tooling — 2026-09-23

Not a schema change — `.fpa.yaml` files are unaffected.

- Reports are built by `assets/fpa.sh` (bash only): the template now bundles a YAML parser (js-yaml 4.1.0, MIT) and reads the `.fpa.yaml` files appended to it unchanged, so no conversion step and no Python are needed.
- `fpa.py` is optional: `check` for terminal/CI validation, `report` produces the same file as `fpa.sh`.
- The report also flags file-format problems (e.g. a trailing `---`).
- Reports built with the earlier JSON data block still open.
- `install.sh` replaces the silent auto-install: `status` shows what is installed and whether the checkout is in sync with `origin/main`; `install` records checksums (so copies edited by the user are kept), and adds `post-merge` and `post-rewrite` hooks that report the status after every `git pull`, merging or rebasing. Agents reading `agents.md` report the status and ask before installing.

## 1.2 — 2026-09-23

### Counting fixes
- **EIQ complexity uses the EO/EQ matrix** (FTR 0–1 / 2–3 / 4+, DET 1–5 / 6–19 / 20+). 1.1 used the EI matrix, which rates some inquiries one level too high (e.g. FTR 3, DET 12 was High/6 instead of Avg/4). Re-check EIQs in 1.1 files with `fpa.py check`.
- **Enhancement size follows IFPUG**: `efp = ADD + CHG_after + CFP + DEL`. 1.1 stored `defp = ADD + CHG_after`, which left out deletions. `defp` is replaced by `efp`; effort is based on `efp`.
- **Rounding**: VAF has 2 decimals; AFP and `efp_adjusted` are whole numbers (half up).

### New fields
- `id` on every function (`ilf-01`, `ei-07`, `cfp-ei-01`) — stable, never renumbered or reused; enhancements match baseline functions by `id`. Renames keep the id (`renamed_from` on a CHG when the rename comes with a real change).
- Enhancement files: `updated_functions` (the application *after* the enhancement — what the next enhancement loads), `cfp` (one-time conversion functions: counted in EFP, not in the application), `baseline_vaf`, `afp.efp_adjusted`.
- `status: partial` and `counted_types` for mid-session checkpoints (1.1 used an assumption string).
- `effort.source` — `team`, `default`, or a short citation. The 8/14/20 hours-per-FP defaults are illustrative, not a published benchmark.
- `report_style` (`accent`, `accent_dark`, `theme`) — saved report preferences, reused by `/fp-control-html`.

### Removed
- `function_counts` in split index files — it repeated totals already derivable from `baseline_functions`. Readers still accept it in 1.1 files.

### Format
- Files start with `---` and no longer end with `---` (the trailing marker made `yaml.safe_load` reject the file).
- Empty lists are written as `[]` or omitted, never as a bare key.

### Migrating a 1.1 file
Load it with `/fp-control` and save it again. The skill assigns IDs in list order, recomputes `efp` including deletions, derives `updated_functions` from `baseline_functions − del − chg(before) + chg(after) + add`, and drops `function_counts`. Run `python3 assets/fpa.py check <file>` afterwards.

## 1.1 — 2026-06-06

First versioned schema: development and enhancement files, split format for more than 50 functions, AFP block, effort, `assumptions`, `deferred`, `rejected`, `notes`.
