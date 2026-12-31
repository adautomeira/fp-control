# Changelog

Schema versions of the `.fpa.yaml` format (the `fp_control` key). Both skills read every version listed here; `/fp-control` always saves with the current one.

## Filenames — 2026-12-30

Not a schema change — existing files keep their names and stay valid.

- Filenames are now the user's choice. `/fp-control` follows the standard the user gives or the pattern of the counts already in the folder, and only suggests a name when there is neither. The `.fpa.yaml` ending is still required, and detail files must be in the same folder as their index.
- The suggested name for an enhancement count includes the time (`<system>-enhancement-2026-12-30-2132.fpa.yaml`), so two counts from the same day do not clash.
- `/fp-control` never overwrites a different count.

## Bug fixes in enhancements — 2026-12-30

Not a schema change — `.fpa.yaml` files are unaffected.

- Enhancement counts now have a rule for bug fixes: restoring behavior that was already required is not a CHG. Before, "any processing change is a CHG" would have counted them.

## Type changes in enhancements — 2026-12-30

Schema 1.2 gains one optional field; existing files stay valid.

- `type_changed_from` on a `chg` entry records a function whose type changed (e.g. an EIQ that starts showing a calculated value becomes an EO). It is one CHG under the new type and keeps its ID. Until now it had to be DEL + ADD, which overstated EFP by the function's old size.
- `check` and the report verify that the function existed under the old type and is listed under the new one in `updated_functions`. The report shows the old type next to the name. Copies installed before this change report such a function as missing from the baseline.
- The report's Changed tab now shows function IDs, as the other tabs do.

## Leaner skills and tools — 2026-12-30

Not a schema change — `.fpa.yaml` files are unaffected.

- `fpa.py report` is removed. `fpa.sh` and `fpa.ps1` build the same report without Python; `fpa.py` now only runs `check`.
- The skills and references no longer repeat lists that the agent has already read (GSC names, the EO/EIQ matrix, the shared part of the split format), so each session loads less text.
- The template no longer reads the JSON data block used before 2026-09-23. Reports already built with it still open: each one carries its own copy of the template.

## Windows report builder — 2026-12-30

Not a schema change — `.fpa.yaml` files are unaffected.

- New `assets/fpa.ps1`: `report` and `check` for Windows PowerShell 5.1 or later, with the same options and output as `fpa.sh`.
- `.gitattributes` keeps LF line endings on every OS.

## Installation — 2026-12-30

Not a schema change — `.fpa.yaml` files are unaffected.

- `install.sh` is removed, because it needed bash and so left out Windows users without WSL or Git Bash. Agents now install, update, and uninstall with their own file tools, following `agents.md`. Edited copies are still kept unless you agree to replace them.
- The install record now includes the repository address, and both skills can use it to tell you whether they are up to date, from any folder.
- **If you used `install.sh`:** installed files keep working, and agents can read the existing `~/.fp-control/INSTALLED`. The git hooks it added now print an error after `git pull`; delete `post-merge` and `post-rewrite` from `.git/hooks/` if they contain `added by install.sh`, or ask your agent to.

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
