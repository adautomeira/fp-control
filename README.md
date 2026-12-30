# fp-control

Two vendor-agnostic AI skills for planning software systems using **Function Point Analysis (IFPUG)**: one that runs the full FPA session and saves results to a structured YAML file, and one that reads that file and generates a self-contained HTML report.

## Why Function Points still matter in an AI world

AI can generate code faster than ever, but it cannot tell you **how much** of something you are building. Function Points answer exactly that — they measure the functional size of a system independent of technology, team, or tooling.

This matters more, not less, in an AI-assisted development context:

- **Scope is still the main cost driver.** AI accelerates implementation but does not shrink requirements. A system with 300 FP has the same functional complexity whether it is built by ten developers or one developer with an AI assistant.
- **Estimates need a baseline.** Productivity benchmarks (hours per FP) can now be recalibrated for AI-assisted teams, giving you a defensible, auditable estimate instead of a gut feeling.
- **Contracts and procurement still require sizing.** Fixed-price contracts, government projects, and outsourcing agreements often mandate a functional size metric. FPA is an ISO standard (ISO/IEC 20926) recognized across industries.
- **AI-generated code still needs to be scoped before it is written.** Knowing what you are asking the AI to build — and how much of it — prevents runaway scope and helps you prioritize features objectively.
- **Comparison across projects remains valid.** Because FP counts are technology-agnostic, you can compare velocity, defect density, and cost across projects built with completely different stacks or AI tools.

In short: AI changes how fast you build, not how much you need to build. FPA measures the latter.

## Project files for AI agents

This repository includes two files that help AI agents understand how to work with the skills without manual setup:

- **`agents.md`** — vendor-agnostic instructions: what the skills do, how to invoke them, and how to install them (always visibly — the agent reports the status and asks before installing). Any agent on any platform can read this file.
- **`CLAUDE.md`** — Claude Code's project context file. Claude Code loads it automatically whenever you open this directory, which causes it to also load `agents.md` via the `@agents.md` import. `agents.md` then tells Claude Code to check the install status and report whether the skills are installed and current; once installed, `/fp-control` and `/fp-control-html` are available as commands in every Claude Code session.

Other platforms (Cursor, Windsurf) do not auto-load `CLAUDE.md`: ask the agent to read `agents.md`.

## Installing

Installing is a plain file copy, so it works on Windows, macOS, and Linux with any agent that can write files. Clone this repository, open it in your agent, and ask:

> Read agents.md and install fp-control.

The agent tells you what is installed and what is out of date, and asks before it copies anything. It keeps files you edited unless you agree to replace them, and records what it installed in `~/.fp-control/INSTALLED`. Ask it to uninstall and it removes only those files.

**By hand:** copy the files to the locations in [`agents.md`](agents.md#where-the-files-go). For an agent that is not listed, paste each skill file's contents as a system prompt or custom skill.

## Staying up to date

Installed skills are copies, so they do not change by themselves. To check, ask your agent "is fp-control up to date?" from any folder: it compares the commit recorded in `~/.fp-control/INSTALLED` with GitHub. To update, run `git pull` in your clone and ask your agent there to update fp-control.

**Installed with the former `install.sh`?** Your installed files keep working, and your agent can update them. The script also added git hooks to your checkout that now print an error after `git pull`: ask your agent to remove them, or delete `post-merge` and `post-rewrite` from `.git/hooks/` if they contain `added by install.sh`.

After updating, check the schema changes in [`CHANGELOG.md`](CHANGELOG.md): saved `.fpa.yaml` files from older versions still load, and re-saving them with `/fp-control` upgrades them.

## What the skills cover

**`/fp-control`** — FPA session (Development and Enhancement Project modes):

| Step | Description |
|------|-------------|
| 1 | Define system boundary |
| 2 | Count data functions — ILF and EIF |
| 3 | Count transaction functions — EI, EO, EIQ |
| 4 | Calculate Unadjusted Function Points (UFP) — every function gets a stable ID (`ilf-01`, `ei-07`); large sessions can save a partial checkpoint (`status: partial`) and resume later |
| 5 | Rate 14 General System Characteristics and calculate Adjusted Function Points (AFP) (optional) |
| 6 | Estimate effort — UFP and AFP based (optional). Asks for the team's own hours-per-FP data first; the built-in 8/14/20 rates are illustrative defaults, not a benchmark, and the file records which was used |
| 7 | Produce planning summary — including scope tracking: deferred items (future phase), rejected items (explicitly excluded), and dated negotiation notes |
| 8 | Save as `.fpa.yaml` (schema 1.2) — compact YAML for future sessions, enhancement baseline loading, and HTML generation; files over 50 functions are split into an index plus one file per type. The skill then runs `fpa.sh check` (`fpa.ps1 check` on Windows), which needs Python (see [Tools](#tools)); without it, the skill checks by hand and the report shows the same checks |

Enhancement Project mode (reference an existing `.fpa.yaml` and say you want to measure changes to the deployed system; referencing a file alone opens it for review or editing): baseline functions are matched by ID and classified as ADD / CHG / DEL, plus one-time conversion functions (CFP). The skill computes EFP (IFPUG enhancement size: ADD + CHG after + CFP + DEL) and Updated UFP, optionally recalculates AFP and EFP adjusted, and saves a new `.fpa.yaml` that includes `updated_functions`, the application after the enhancement, which the next enhancement loads. Without a saved baseline file, it asks for the baseline UFP and you list the affected functions.

**`/fp-control-html`** — HTML report generator:

Reads any `.fpa.yaml` (development or enhancement, single-file or split) and produces a self-contained `.html` report. The agent does not write the HTML or convert any data: it copies a fixed template (`assets/fp-report.html`) and appends the `.fpa.yaml` file(s) unchanged — `assets/fpa.sh` (bash) or `assets/fpa.ps1` (Windows PowerShell) does this with nothing else to install. The template parses the YAML in the browser, renders the report, and recomputes every total and complexity from the raw counts — any stored value that disagrees with the IFPUG tables is listed in a **Consistency checks** box. The report has tabbed navigation, SVG charts, dark/light mode, and print support. Includes a **Scope tab** (when present) that surfaces deferred items, rejected scope, and stakeholder notes. The HTML filename matches the YAML filename with `.fpa.yaml` replaced by `.html`.

- **Style**: the skill asks about accent color and starting theme unless the file has a `report_style` block, and offers to save your choice there so later reports reuse it without asking.
- **Languages**: labels for English and Brazilian Portuguese (`en`, `pt-BR`) are built in; for other languages the agent passes a small JSON file of translated labels. Numbers and dates follow the chosen language.
- **No shell?** Agents without a shell build the same report with their file tools: copy the template and append the YAML verbatim, as described in `fp-control-html.md`.

The entire session is conducted in the language the user writes in. The HTML report is generated in the same language.

## Tools

`assets/fpa.sh` (Linux, macOS, WSL, Git Bash) and `assets/fpa.ps1` (Windows) are the main tools. They take the same options and produce identical reports. `fpa.sh` needs only bash and standard Unix tools; `fpa.ps1` needs only PowerShell 5.1, which is part of Windows, or later.

**Linux, macOS, WSL, Git Bash:**

```sh
bash assets/fpa.sh report examples/bookshop.fpa.yaml               # → examples/bookshop.html
bash assets/fpa.sh report my-system.fpa.yaml --lang pt-BR --theme dark --accent '#0f766e'
bash assets/fpa.sh check  my-system.fpa.yaml                       # optional, see below
```

**Windows** (PowerShell):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File assets\fpa.ps1 report examples\bookshop.fpa.yaml   # → examples\bookshop.html
powershell -NoProfile -ExecutionPolicy Bypass -File assets\fpa.ps1 report my-system.fpa.yaml --lang pt-BR --theme dark --accent "#0f766e"
powershell -NoProfile -ExecutionPolicy Bypass -File assets\fpa.ps1 check  my-system.fpa.yaml            # optional, see below
```

`-ExecutionPolicy Bypass` applies to that one run only; Windows often blocks scripts without it. Put colors in double quotes, which work in both PowerShell and Command Prompt.

The report is the validator: it re-applies the IFPUG complexity tables to every item and checks stored totals (UFP, EFP, Updated UFP, AFP, EFP adjusted), duplicate IDs and names, enhancement cross-references (every CHG/DEL must exist in the baseline), and file format, listing any problem in a **Consistency checks** box.

**Optional: terminal validation.** `check` runs `assets/fpa.py check`, which needs **python3 + PyYAML** (`pip install pyyaml`). It prints the same checks plus a few more (stored effort hours, a missing `effort.source`, an outdated schema version) and exits with status 1 on errors (`--strict`: warnings too) — useful for CI, pre-commit hooks, and for agents checking a file right after saving it. Nothing in the skills requires Python; without it, `check` says so and exits with status 2.

`fpa.py report` produces the same report as the two scripts. The IFPUG tables live in both `fpa.py` and `fp-report.html`; the test suite fails if they differ. The template bundles [js-yaml](https://github.com/nodeca/js-yaml) 4.1.0 (MIT, see `assets/LICENSE-js-yaml`).

## Repository layout

| Path | Contents |
|------|----------|
| `fp-control.md`, `fp-control-html.md` | The two skills |
| `agents.md`, `CLAUDE.md` | Instructions for AI agents (see [Project files for AI agents](#project-files-for-ai-agents)) |
| `references/` | `yaml-schema.md` (Step 8 file formats), `enhancement-mode.md` (Steps E1–E9) and `design-advisor.md` (when to ask "why" and how to give architecture observations without touching the count) — read by `fp-control.md` only when needed, installed to `~/.fp-control/references/` |
| `assets/` | Report template, `fpa.sh` and `fpa.ps1` (builders), `fpa.py` (optional validator) — installed to `~/.fp-control/` |
| `examples/` | A small development count and an enhancement of it (schema 1.2) — valid inputs for trying the report |
| `tests/` | Regression tests for `fpa.py`, `fpa.sh` and `fpa.ps1` (python3 + PyYAML; each script is tested where its shell is available): `python3 -m unittest discover tests` |
| `CHANGELOG.md` | Schema versions, tooling changes, and migration notes |
| `LICENSE` | MIT, with a request to reference this repository in forks |

## Contributing

fp-control is vendor-agnostic and OS-agnostic, and contributions must keep it that way:

- The skills and reference files must not depend on any one agent's features, variables, or paths.
- Everything the skills need must be possible on Windows, macOS, and Linux without installing a shell or a language runtime. Scripts are welcome as shortcuts, not as the only way.
- Packaging for a specific vendor (plugins, marketplaces, extensions) belongs in a fork or a separate repository.

## License

MIT — free to use, copy, modify, and distribute. If you fork or derive a project from this work, include a visible reference to the [original repository](https://github.com/adautomeira/fp-control) in your README or documentation.

## Reference

IFPUG Counting Practices Manual (CPM) — [ifpug.org](https://www.ifpug.org)
