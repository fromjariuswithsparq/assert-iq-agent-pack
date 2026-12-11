# Assert.IQ Agent Pack

> The capability layer of Assert.IQ. Quality Intelligence-grounded skills,
> instructions, modes, and tools that turn GitHub Copilot Chat, Claude Code
> **and** Kiro into a QI-aware delivery partner inside the IDE.

**Version**: v2.4.0
**Status**: Internal Sparq asset — Intelligence Studio
**Owner**: Jarius Hayes
**Repo**: <https://github.com/fromjariuswithsparq/assert-iq-agent-pack>

**What's New in v2.0**: Multi-agent orchestration (8 specialists), commercial business metrics dashboard (/measure-qi-impact), and quarterly ROI reporting for executive stakeholders.

---

## New here? Start with these words

This page is the deep reference, so it uses a few terms throughout. If any
of them are unfamiliar, read this once and the rest will make sense.

| Term | What it means here |
|---|---|
| **Your project** (also "repo", "codebase", "workspace") | The folder of code you already work in, the one with a `.git` folder inside it. This is where the pack gets installed. |
| **The pack folder** | The copy of Assert.IQ you download with `git clone`. It lives somewhere separate, like your home folder. You install *from* it *into* your project. |
| **Terminal / PowerShell** | The app where you type commands. On a Mac it's **Terminal**. On Windows it's **PowerShell** — not Command Prompt, and not Git Bash. |
| **Trial mode** | An install that git is told to ignore. The files are really there and everything works, but nobody else on your team sees them and nothing gets committed. The safe way to start. |
| **Committed mode** | The opposite: git tracks the pack files, so when you commit and push, your team gets them too. |
| **User-global** | Installed into your home folder instead of into one project, so it's available in *every* project you open. |
| **Symlink** | A shortcut file that points at another folder. The installer uses them so Copilot, Claude Code and Kiro can share a single copy of the skills instead of keeping three. |
| **Surface** | One place the pack writes files that a tool reads — for example `.github/skills/` is the surface Copilot reads skills from. |
| **Skill** | One command you can run in chat, like `/risk-assess-pr`. The pack ships 32. |

Two things worth knowing before you run anything:

1. **Commands run from inside your project**, not from the pack folder. You
   `cd` into your project first, then point at the pack by its full path.
2. **Re-running the installer is safe.** It does not duplicate anything, and
   it leaves your own edits to the config files alone.

---

## What this is

This pack drops into a client codebase and gives the development team an
opinionated, QI-grounded layer over **GitHub Copilot Chat, Claude Code and
Kiro** (and any other `AGENTS.md`-aware tooling: Codex CLI, Cursor,
Aider). It is *not* a SaaS product. It is *not* a runtime. It is a
versioned set of files — markdown, YAML, JSON — that lives in the repo
and is owned by the team.

The pack operationalizes Sparq's Quality Intelligence framework:

- The four-layer signal model (Change → Protection → Trust → Outcome →
  Decision Confidence) is loaded as the agent's reasoning lens on every
  interaction, in all three harnesses.
- 32 skills cover the QE lifecycle: planning, development, review, execution,
  decision, post-incident learning, business impact measurement, and meta (setup/optimization).
- A QI Advisor chat mode provides maturity-aware coaching.
- MCP wiring connects to ADO or Jira and to GitHub for first-class
  bidirectional context.

QI is the operating model. Assert.IQ is the commercialized acceleration.
This pack is one concrete way teams *act* on QI — without ever becoming a
tooling pitch.

---

## Three harnesses: Copilot, Claude Code and Kiro

The pack ships one canonical copy of every asset and exposes it through all
three tools' native config surfaces. There is no duplicated content — only
thin entry-point files (`CLAUDE.md`, `AGENTS.md`, `.claude/agents/*`,
`.kiro/steering/00-assert-iq.md`), generated mirrors, and a short installer
that wires `.claude/settings.json`, `.kiro/hooks/` and the skills symlinks.

| Asset | Canonical location | Copilot reads | Claude reads | Kiro reads |
|---|---|---|---|---|
| Always-on guidance | `.github/copilot-instructions.md` (Copilot-native) + mirrored body in `CLAUDE.md` | `.github/copilot-instructions.md` | `CLAUDE.md` | `.kiro/steering/00-assert-iq.md` + `AGENTS.md` (both always-on) |
| Scoped instructions | `.github/instructions/*.instructions.md` | same (auto via `applyTo`) | same (via `@`-imports in `CLAUDE.md`; "When this applies" prose) | `.kiro/steering/qi-*.md` — **generated** by `scripts/sync-kiro.sh` (`.ps1` on Windows), which maps `applyTo` to Kiro's `inclusion` / `fileMatchPattern` |
| Skills (32) | `.github/skills/*/SKILL.md` | `.github/skills/` directly | `.claude/skills/` (symlink → `.github/skills/`) | `.kiro/skills` (symlink → `.github/skills/`) |
| Chat mode / subagent | `.github/agents/Assert-IQ.agent.md` + `.github/agents/Assert-IQ-PLAN.agent.md` (Copilot) + `.claude/agents/assert-iq.md` + `.claude/agents/assert-iq-plan.md` (Claude) + `.kiro/agents/assert-iq.md` + `.kiro/agents/assert-iq-plan.md` (Kiro) | agent files | subagent files | agent files (hand-authored — the prose is harness-specific) |
| Specialist agents (8) | `.claude/agents/specialists/*.md` is the **single source of truth**; `.github/agents/specialists/*.agent.md` and `.kiro/agents/*.md` are **generated** from it by `scripts/sync-agents.sh` and `scripts/sync-kiro.sh` (`.ps1` on Windows), which map tool names into each schema | generated `.agent.md` files | source `.md` files | generated `.md` files (Claude tool names → Kiro tool *tags*) |
| Dreaming | `.assert-iq/dreaming/` (scripts + optional service) + `.assert-iq/memory/` store | yes (via `chat.hookFilesLocations`) | `.claude/settings.json` (hooks block, synced by installer) | `.kiro/hooks/assert-iq-dreaming.json` (rendered by the installer) |
| MCP wiring | `.vscode/mcp.json` | yes | yes (VS Code MCP is tool-agnostic) | `.kiro/settings/mcp.json` — a **separate** file in Kiro's own schema, not interchangeable; see `.kiro/settings/MCP.md` |
| Per-client config | `.assert-iq/*` | yes | yes | yes |
| Generic agent pointer | `AGENTS.md` | n/a | n/a (read by Codex CLI / Cursor / Aider) | yes — Kiro reads it natively as always-on steering |

**Never edit a generated file.** Its header says so, and the next sync
reverts it. After changing `.github/instructions/*` or
`.claude/agents/specialists/*`, re-run **both** `scripts/sync-agents.sh` and
`scripts/sync-kiro.sh` from the pack checkout. Parity checks **P5**/**P6**
(Copilot) and **P7**/**P8** (Kiro) in
`.assert-iq/tests/_qi/automated/e2e-agent-parity.sh` fail while either
generated side is stale, and **P3** requires every router — all three — to
reach every shipped skill.

**Kiro's schema was verified against the shipped binary, not its public
docs,** which are wrong in three places that would each have shipped a broken
file. `.assert-iq/kiro-harness.md` records the contract and what remains
unverified. Read it before changing anything under `.kiro/`.

**After dropping the pack into a repo, run the installer once.**

On a Mac (or Linux / WSL), in Terminal:

```bash
bash install.sh
```

On Windows, in PowerShell:

```powershell
pwsh -File install.ps1
```

The installer is safe to run as many times as you like — running it twice
changes nothing the second time. It (1) renders and syncs the session-events
wiring into `.claude/settings.json` (merging — it preserves any other settings
keys you have), (2) scaffolds the `.assert-iq/memory/` store, and (3) creates
`.claude/skills` and `.kiro/skills` as symlinks to `../.github/skills`
(falling back to a copy on Windows without Developer Mode — in that case
re-run the installer after editing skills).

If the workspace already has its own `.kiro/skills` directory, the installer
**merges** into it rather than claiming it: it reclaims a directory that is
empty or byte-identical to the canonical tree, copies alongside anything
else, and never deletes what it did not place. Because the merge is per file,
`--uninstall` removes exactly the pack's skills and leaves yours. (Merged
skills are copies, so they do not auto-update — re-run the installer after a
pack upgrade.)

Copilot requires no extra wiring — it reads `.github/*` natively. Kiro reads
`.kiro/*` and `AGENTS.md` natively, but **hooks do not run in an untrusted
workspace**: if Dreaming looks dead on Kiro, trust the folder first
(**Workspaces: Manage Workspace Trust**). Kiro fails this one silently.

> **Note on the `.html` siblings.** The `*.html` files at the repo root
> (`README.html`, `README.assert-iq.html`, `claude-readme.html`,
> `vscode-readme.html`, `kiro-readme.html`, `dreaming-readme.html`,
> `MCP.html`) are rendered
> snapshots of the corresponding `.md` files, intended for offline /
> static-host distribution. They are **not** the source of truth — edit
> the `.md` files only and regenerate the HTMLs from those. If you change
> a doc and don't refresh the HTML, the two will drift.

---

## Installation

The pack supports exactly two install paths. They serve different needs
— pick based on whether you're evaluating Assert.IQ or actually
deploying it into a team's repo.

### Path A — try it on the pack repo itself

Best when you want to play with Assert.IQ without touching your team's
repository. You clone the pack, run the installer, and open the **pack
folder** as your VS Code, Claude Code or Kiro workspace. Everything runs
against the pack's own files.

On a Mac (or Linux / WSL), in Terminal:

```bash
git clone https://github.com/fromjariuswithsparq/assert-iq-agent-pack
cd assert-iq-agent-pack
bash install.sh
```

On Windows, in PowerShell:

```powershell
git clone https://github.com/fromjariuswithsparq/assert-iq-agent-pack
cd assert-iq-agent-pack
pwsh -File install.ps1
```

If Windows says `pwsh` isn't recognized, use `powershell` instead.

What it does (all inside the pack folder):

1. Renders `.assert-iq/dreaming/session-events.json` from its template
   with the pack root absolute path baked in (VS Code Copilot has no env
   var equivalent of `CLAUDE_PLUGIN_ROOT`, so the path is resolved at
   install time), and scaffolds the `.assert-iq/memory/` store.
2. Merges the rendered `hooks` block into `.claude/settings.json`,
   preserving any other keys you already have.
3. Creates `.claude/skills` as a symlink to `../.github/skills` so
   Claude Code discovers the same skills Copilot does (falls back to a
   copy on Windows without Developer Mode — re-run after edits in that
   case).

Safe to re-run any time, on every platform: running it again does not
duplicate or damage anything. Reverse it
cleanly with `bash install.sh --uninstall` (or `pwsh ./install.ps1
-Uninstall`).

### Path B — install it into your codebase

This is the real deployment path. Bootstrap copies the full set of
workspace-loaded surfaces into a target repo so Copilot Chat, Claude Code
and Kiro can discover the skills, agents, instructions, Dreaming machinery,
and config from that codebase.

**Run the bootstrap script from a terminal in your target repo.** No
editor required, nothing to install in chat first:

On a Mac (or Linux / WSL), in Terminal:

```bash
# 1. Download the pack. Once, anywhere on your machine.
git clone https://github.com/fromjariuswithsparq/assert-iq-agent-pack ~/assert-iq-agent-pack

# 2. Go to YOUR project.
cd ~/code/my-app

# 3. Check your machine is ready (run from inside your project).
bash ~/assert-iq-agent-pack/scripts/check-environment.sh

# 4. Install into your project.
bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --mode=trial
```

On Windows, in PowerShell:

```powershell
# 1. Download the pack. Once, anywhere on your machine.
git clone https://github.com/fromjariuswithsparq/assert-iq-agent-pack $HOME\assert-iq-agent-pack

# 2. Go to YOUR project.
cd $HOME\code\my-app

# 3. Check your machine is ready (run from inside your project).
pwsh -File $HOME\assert-iq-agent-pack\scripts\check-environment.ps1

# 4. Install into your project.
pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Mode trial
```

**Every bootstrap command runs from inside your project, not from the pack
folder.** The script acts on whatever directory you are standing in, so `cd`
to your project first and point at the pack by its full path — the way every
example here does.

The script is fully standalone — it accepts `--preset=solo|pod`,
asks you questions when you run it by hand in a terminal, and writes
everything Copilot and Claude need into your workspace. **You do not need
Assert.IQ already working in order to install it.**
You do not need to open VS Code or Claude Code first, and the
`/assert-iq-bootstrap` skill does not need to be loaded — the script
is what the skill calls under the hood.

> **Where does `--preset=solo` put the QI instructions?** Solo is
> designed for a single developer who wants the QI rules to apply to
> *every* repo they open, not just this one. The instruction files
> (`qi-foundation`, `qi-test-design`, etc.) and `CLAUDE.md` install to
> your VS Code user prompts folder
> (`~/Library/Application Support/Code/User/prompts/` on macOS,
> `~/.config/Code/User/prompts/` on Linux,
> `%APPDATA%\Code\User\prompts\` on Windows) and `~/.claude/CLAUDE.md`
> respectively — **not** to `.github/instructions/` in the workspace.
> Use `--preset=pod` if you want the instructions checked into this
> repo for the whole team.

> **Already have the pack loaded** (the cloned pack opened in your
> editor, or the skills installed user-globally to
> `~/.agents/skills/`)? You can also run `/assert-iq-bootstrap` from
> chat — same outcome, chat-driven prompts.

`--mode=trial` is the safe default: every pack file lands in your
workspace, and each path is added to `.git/info/exclude` so your team
sees nothing. **Your codebase's `.gitignore` is never touched.** When
you're ready for the team to see it, run
`bash scripts/bootstrap.sh --graduate` (or use `--mode=committed` from
the start).

#### Portable mode — skills user-globally, minimal workspace footprint

If you'd rather not put the full pack into your workspace (not even in
trial mode), use `--preset=portable`. Skills install to
`~/.agents/skills/` (VS Code Copilot Chat) and `~/.claude/skills/`
(Claude Code) so every workspace you open has the 32 QI skills
available. Workspace footprint shrinks to just the Assert-IQ chat
agent files (`.github/agents/`, `.claude/agents/`) and the install
manifest — no instructions, dreaming, settings, MCP config, or `CLAUDE.md`
are written into the repo.

On a Mac (or Linux / WSL):

```bash
cd ~/code/my-app
bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --preset=portable
```

On Windows:

```powershell
cd $HOME\code\my-app
pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Preset portable
```

To reverse it, add `--uninstall --user` (Mac) or `-Uninstall -User`
(Windows) — the `user` part is what removes the copies from your home
folder, not just from the project.

You can also pick this one behavior on its own with `--skills-scope=user` (default is
`workspace`; `both` puts skills in both places).

### Presets vs modes — placement vs git visibility

These two flags are easy to confuse. They answer different questions and
you mix and match them:

- **Presets (`--preset`) control _placement_** — where do the files
  physically land? Global OS directories, or this workspace?
- **Modes (`--mode`) control _git visibility_** — for the files that
  *do* land in the workspace, how does git treat them?

For example, `--preset=pod --mode=trial` means *"put everything in my
workspace, but hide it in `.git/info/exclude` so I can evaluate it
without bothering my team."* When you're ready to share, switch to
`--mode=committed` (or run `--graduate`): *"keep the files where they
are, but let git track them so my team sees them."*

The three presets, side by side:

| Preset | Instructions & rules | Skills / commands | Workspace footprint | Best used for |
|---|---|---|---|---|
| `--preset=pod` (default) | **Workspace** (`.github/instructions/`) | **Workspace** (`.github/skills/`) | Full (12 configuration surfaces) | A whole team adopting Assert.IQ at once in a shared repo. |
| `--preset=solo` | **User-global** (OS config dir) | **Workspace** (`.github/skills/`) | High (skills & config, no instructions) | One developer who wants the QI reasoning rules active *everywhere*, but skills scoped to this project. |
| `--preset=portable` | *(not installed)* | **User-global** (`~/.agents/skills/`) | Minimal (chat agents & manifest only) | A developer who wants the 32 QI skills in *any* repo without writing config into the codebase. |

Where `--preset=solo` puts the instructions: the instruction files
(`qi-foundation`, `qi-test-design`, etc.) go to your VS Code user
prompts folder — `~/Library/Application Support/Code/User/prompts/` on
macOS, `~/.config/Code/User/prompts/` on Linux,
`%APPDATA%\Code\User\prompts\` on Windows — and `CLAUDE.md` goes to
`~/.claude/CLAUDE.md`. Neither lands in `.github/instructions/` in the
workspace. Use `--preset=pod` if you want them checked into the repo for
the whole team.

### Pinning to a tag

Use `git checkout v2.4.0` (or `git clone --branch v2.4.0`) on the cloned
copy. Use any stable tag from the
[Releases page](https://github.com/fromjariuswithsparq/assert-iq-agent-pack/releases).
The pack is on the stable `1.x` line — bootstrap CLI flags, manifest
schema, skill names, and workspace surface layout will not change in
incompatible ways without a major-version bump.

### What bootstrap delivers (Path B)

The bootstrap copies the **complete workspace surface** into the target
repo. Copilot, Claude Code and Kiro can't auto-discover skills or agents
that aren't physically present in the workspace, so all of them ship in.

| Surface | Why it's per-repo |
|---|---|
| `.assert-iq/config.yaml` | Maturity tier, tracker, framework, signal sink — varies by repo. |
| `.assert-iq/governance.md` | Compliance posture — varies by client / regulatory regime. |
| `.assert-iq/maturity-profile.md` | Tier rationale — team-specific. |
| `.github/copilot-instructions.md` + `.github/instructions/qi-*.instructions.md` | Copilot reads these only from the workspace; their `applyTo` globs scope to repo files. |
| `.github/skills/` | All 32 QI skills — Copilot Chat reads them from this workspace path. |
| `.github/agents/` | `Assert-IQ.agent.md` (front door; delegates via `agent/runSubagent`) and `Assert-IQ-PLAN.agent.md` custom chat modes, plus `specialists/` — 8 **generated** specialist agents. Do not hand-edit `specialists/`; edit the Claude sources and re-run `scripts/sync-agents.sh`. |
| `.claude/agents/` | Claude Code subagent counterparts (`assert-iq.md`, `assert-iq-plan.md`, `grader.md`) plus `specialists/` — 8 v2.0 orchestration specialists (risk-scorer, coverage-analyst, flake-adjudicator, hotspot-analyzer, oracle-grader, calibration-specialist, memory-curator, traceability-auditor). |
| `.claude/skills` | Symlink to `../.github/skills` (copy fallback on Windows without Developer Mode) so Claude Code discovers the same skills. |
| `.kiro/steering/` | `00-assert-iq.md` (hand-authored entrypoint — Kiro has no `CLAUDE.md` equivalent) plus `qi-*.md`, **generated** from `.github/instructions/` by `scripts/sync-kiro.sh`. Do not hand-edit the generated files. |
| `.kiro/agents/` | `assert-iq.md` and `assert-iq-plan.md` (hand-authored) plus the 8 **generated** specialists. Kiro agents do **not** inherit steering or skills — they load only what their `resources` globs name, and invalid entries are dropped without error, so every agent the pack ships declares both globs and a test enforces it. |
| `.kiro/skills` | Symlink to `../.github/skills` (copy fallback on Windows without Developer Mode), merged rather than claimed if the directory already exists. |
| `.kiro/hooks/assert-iq-dreaming.json` | Dreaming for Kiro, rendered at bootstrap time. Three hooks: the `SessionStart` gate, the `Stop` recorder, and a `Stop` **agent** hook that captures the turn's facts — Kiro's Stop payload carries no `transcript_path`, so on Kiro the agent is the capture layer. |
| `.kiro/settings/mcp.json` + `.kiro/settings/MCP.md` | The same 20 servers in Kiro's own schema. Not interchangeable with `.vscode/mcp.json`. |
| `CLAUDE.md` / `AGENTS.md` | Claude and other agent runners read these from the repo root. Kiro reads `AGENTS.md` natively as always-on steering. |
| `.vscode/settings.json` + `.vscode/mcp.json` | Wires VS Code Copilot to read instructions, prompts, and **Dreaming session events** from the workspace; declares optional GitHub / ADO / Jira MCP servers. JSON deep-merged into any pre-existing settings (additive; your values win on conflicts). |
| `.assert-iq/dreaming/` (`scripts/`, `service/`, `session-events.template.json`) + `.assert-iq/memory/` | The Dreaming machinery that fires on `SessionStart` / `Stop`, plus the markdown memory store. `session-events.json` is rendered at bootstrap time so the script paths resolve to the workspace copies. |
| `.claude/settings.json` | Claude Code reads the `hooks` block from here. Bootstrap merges only the `hooks` key, preserving any other settings you have. |

### Trial vs Committed (Path B)

Three install modes, all driven by the bootstrap script
(`scripts/bootstrap.sh` / `scripts/bootstrap.ps1`):

| Mode | What happens | Reverse with |
|---|---|---|
| `--mode=trial` | Files land in workspace; their paths added to `.git/info/exclude` (local-only). `.gitignore` untouched. | `--graduate` (promote) or `--uninstall` (remove) |
| `--mode=committed` | Files land in workspace and are visible to git — except the Dreaming runtime (`.assert-iq/memory/logs/`, `.assert-iq/memory/.dream/`), which is local-only in every mode. | `--uninstall` |
| `--mode=ask` (the default when you run it by hand) | Asks you which mode you want. When run by a script or CI, where nobody can answer, it falls back to `committed`. | — |

**Pre-existing files are preserved.** The script SHA256-compares each
file. If the destination matches the pack version, it's silently
recorded as `unchanged_owned`. If the user has a different file at that
path, the script falls back to an interactive resolver:
`[k]eep` / `[o]verwrite` / `[m]erge` / `[s]idecar (writes .assert-iq-new)` /
`[d]iff` / `[K/O/M/S]all` / `[a]bort`. When run by a script or CI, where
nobody can answer, it keeps your existing files automatically.

For the three Markdown allowlist files — `.github/copilot-instructions.md`,
`CLAUDE.md`, and `AGENTS.md` — the resolver shows `[m]erge (recommended)`
as an extra choice. Merge wraps the pack content in HTML-comment
markers (`<!-- assert-iq:begin v=... -->` / `<!-- assert-iq:end -->`) at the
top of the file, leaving everything below untouched. Re-installing replaces
only the marker block in place, so re-running is always safe and your
team-authored content outside the markers is never rewritten. Other files
(JSON settings, session events, skills, etc.) keep the existing K / O / S behavior
— the `m` option is hidden for them, and a JSON deep-merge still applies
to `.vscode/settings.json` and `.claude/settings.json`. To force one mode
non-interactively, pass `CONFLICT_BULK_CHOICE=K|O|M|S` as an environment
variable.

**Pre-install backups for safe uninstall.** Whenever the bootstrap
overwrites or merges into a file you already had, it first snapshots the
original to `<file>.assert-iq.pre-install`. A later
`scripts/bootstrap.sh --uninstall` restores from that snapshot
byte-for-byte; if the file changed since install, the post-install copy
is preserved at `<file>.assert-iq.uninstall-saved` so nothing is silently
lost.

Every install writes `.assert-iq/.install-manifest.json` recording
`{version, installed_at, mode, paths[]}`. Trial mode uses this manifest
to know which paths to add to `.git/info/exclude` (and which to remove
on `--graduate`). Uninstall reads the same manifest.

#### Graduating from trial → committed

Run this from inside your project, not from the pack folder.

On a Mac (or Linux / WSL):

```bash
cd ~/code/my-app
bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --graduate
```

On Windows:

```powershell
cd $HOME\code\my-app
pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Graduate
```

Then, on either platform, commit the pack files when you're ready for the
team to see them:

```bash
git add .assert-iq .claude .github .kiro CLAUDE.md AGENTS.md
git commit -m "chore: adopt Assert.IQ agent pack"
```

Two things stay local no matter what. `--graduate` does **not** expose
`.assert-iq/memory/logs/` (one daily note per session — your own chat
activity) or `.assert-iq/memory/.dream/` (a per-machine dream counter and
lock files). Your teammates would be pulling each other's session logs and
fighting over the counter on every merge, for no signal. What the team *does*
get is the output of dreaming: `.assert-iq/memory/MEMORY.md` and
`.assert-iq/memory/topics/*.md`. If an older install already committed the
runtime, `--graduate` stages its removal from the index and leaves the files
on disk — commit that alongside the rest.

#### Removing the pack

Run this from inside your project, not from the pack folder.

On a Mac (or Linux / WSL):

```bash
cd ~/code/my-app

# See what would be removed, without changing anything.
bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --uninstall --dry-run

# Actually remove it.
bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --uninstall

# Add --user to also remove copies installed outside this project
# (the ones a portable or solo install put in your home folder).
bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --uninstall --user
```

On Windows:

```powershell
cd $HOME\code\my-app

# See what would be removed, without changing anything.
pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Uninstall -DryRun

# Actually remove it.
pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Uninstall

# Add -User to also remove copies installed outside this project.
pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Uninstall -User
```

Doing a dry run first is a good habit: it prints every file it would touch
so there are no surprises.

### Upgrading to a new release

Upgrades are an explicit, intentional act. You do **not** need to
uninstall first. Upgrading in place keeps your edits. To move to a later
tag:

1. Read the release notes on the
   [Releases page](https://github.com/fromjariuswithsparq/assert-iq-agent-pack/releases).
2. Update your pack clone to the new tag:

   ```bash
   cd ~/assert-iq-agent-pack
   git pull
   ```

3. Refresh the path you installed with.

   **Path A** (you work inside the pack clone): re-run the installer. It
   is idempotent.

   ```bash
   bash install.sh
   ```

   ```powershell
   .\install.ps1
   ```

   **Path B** (you installed into a target repo): run bootstrap with
   `--upgrade` from inside **each** target repo.

   ```bash
   cd ~/code/my-app
   bash ~/assert-iq-agent-pack/scripts/bootstrap.sh --upgrade
   ```

   ```powershell
   cd $HOME\code\my-app
   pwsh -File $HOME\assert-iq-agent-pack\scripts\bootstrap.ps1 -Upgrade
   ```

What `--upgrade` does:

- It reads `.assert-iq/.install-manifest.json` to find what you
  installed and where.
- It keeps your original install mode. A trial install stays trial and
  a committed install stays committed.
- It three-way merges every file you edited against the version you
  originally installed, so your changes survive:
  - When your edits and the pack's changes don't overlap, the merge
    applies cleanly.
  - When they overlap, you are asked what to do. In a non-interactive
    run, or with `--yes` / `-Yes`, the pack's version is written beside
    yours as `<file>.assert-iq-new` and your file is left untouched.
- It lists files that the new version no longer ships. An interactive
  run asks whether to remove each one. A non-interactive run keeps them.
- The bash script needs `jq`. The PowerShell script does not.
- It stops with an error if the target repo has no install manifest.
  That means the repo was never installed with bootstrap, so install it
  without `--upgrade`, or use Path A if you work in the pack clone.

`--dry-run` previews `--uninstall` only. It does **not** preview an
upgrade. Before upgrading, commit or stash your work so `git diff` shows
exactly what changed in a committed install. Afterwards, search for any
`*.assert-iq-new` files and reconcile them.

Uninstalling and reinstalling is only for a clean reset. It discards
your edits to pack files.

### Platform notes (the skills symlinks)

The installer creates `.claude/skills` and `.kiro/skills` as **directory
symlinks** pointing at `../.github/skills/`, so Copilot, Claude and Kiro
share one canonical copy of the 32 skills. Behavior varies by platform:

| Platform | What happens | What you need to do |
|---|---|---|
| **macOS / Linux** | Symlink created normally. | Nothing — edits to either path reflect instantly. |
| **Windows + Developer Mode, PowerShell 7+** | Symlink created normally. | Enable Developer Mode once: `Settings → Privacy & security → For developers → Developer Mode On`. Then run `install.ps1`. |
| **Windows + Developer Mode, Windows PowerShell 5.1** | 5.1 often still requires the `SeCreateSymbolicLink` privilege, so the installer **falls back to copying** even with Developer Mode on. | Run the installer under `pwsh` (PowerShell 7+) if you want a live link; otherwise treat it as the copy case below. `scripts\check-environment.ps1` reports which you'll get. |
| **Windows without Developer Mode / admin** | Installer **falls back to copying** `.github/skills/` → `.claude/skills/` and `.kiro/skills/`, and logs the fallback. | **Re-run `install.ps1` after editing any skill** so Claude and Kiro see the change. There is real drift risk here — prefer Developer Mode. |
| **CI runners, Docker `COPY`, manual zip downloads** | Symlinks may not be preserved — you may get a broken link or a copy. | Prefer the GitHub-generated source tarball (preserves symlinks), or run `install.sh` / `install.ps1` after checkout to repair the link. |

The installer is safe to re-run on every platform — running it again is always
safe.

---

## The four layers of the pack

```
LAYER          PRIMITIVE                                  ROLE
─────────      ─────────────────────────────────          ──────────────────────────
Foundation     .github/copilot-instructions.md            Always-on QI guidance
               .github/instructions/*.instructions.md     (loaded automatically;
               CLAUDE.md                                   Claude reads CLAUDE.md,
               .kiro/steering/*.md                         Kiro reads steering +
               AGENTS.md                                   AGENTS.md; qi-*.md are
                                                           GENERATED by sync-kiro)

Skills         .github/skills/<name>/SKILL.md             Invokable workflows
               (mirrored read-only at .claude/skills/     (called via /skill-name)
                and .kiro/skills/)

Modes          .github/agents/Assert-IQ.agent.md          Default front-door agent
               .github/agents/Assert-IQ-PLAN.agent.md     Read-only planning sibling
               .github/agents/specialists/*.agent.md      8 specialists (GENERATED
                                                          by scripts/sync-agents.sh)
               .claude/agents/assert-iq{,-plan}.md        Claude Code subagents
               .claude/agents/grader.md                   Oracle-layer grader
               .claude/agents/specialists/*.md            8 orchestration specialists
                                                          (source of truth for all 3)
               .kiro/agents/assert-iq{,-plan}.md          Kiro agents (hand-authored)
               .kiro/agents/<specialist>.md               8 specialists (GENERATED
                                                          by scripts/sync-kiro.sh)

Tools          .vscode/mcp.json                           External integrations
               .kiro/settings/mcp.json                    (ADO, Jira, GitHub);
                                                          Kiro has its own schema

Dreaming       .assert-iq/dreaming/ + .assert-iq/memory/  Markdown memory
               (wired via .vscode/settings.json,           consolidation via
               .claude/settings.json and                   the /dream skill
               .kiro/hooks/)
```

---

## Quick start

### 1. Drop the pack into the client repo

Copy these directories into the repo root:
- `MANIFEST.md` (root-level inventory of all files in the pack)
- `README.assert-iq.md`
- `CLAUDE.md` + `AGENTS.md`       ← always-on guidance for Claude Code and other `AGENTS.md`-aware tooling
- `.github/copilot-instructions.md`
- `.github/instructions/`
- `.github/skills/`               ← each skill is a folder with a `SKILL.md`
- `.github/agents/`               ← `Assert-IQ.agent.md` + `Assert-IQ-PLAN.agent.md` + `specialists/` (generated)
- `.claude/`                      ← `agents/`, `settings.json`; `.claude/skills/` is created as a symlink by the installer
- `.kiro/`                        ← `steering/`, `agents/`, `settings/`; `.kiro/skills/` and `.kiro/hooks/` are created by the installer
- `.vscode/mcp.json`
- `.vscode/settings.json`         ← wires `.github/skills/` into Copilot prompt-file loading and points `chat.hookFilesLocations` at `.claude/settings.json` (the Dreaming session-event hooks, read natively by both VS Code Copilot and Claude Code)
- `.assert-iq/dreaming/`          ← `scripts/`, `service/`, and `session-events.template.json` (the Dreaming machinery; `.assert-iq/memory/` is scaffolded alongside)
- `.assert-iq/`
- `tests/_qi/` (if not already present)

> **Note on hidden directories.** `.github/`, `.vscode/`, `.claude/`, and `.assert-iq/` are dot-prefixed
> and hidden by default in macOS Finder and Windows Explorer. Show hidden files
> (`Cmd+Shift+.` on macOS; View → Hidden items on Windows) to see them, or open
> the folder in VS Code which shows all files. The `MANIFEST.md` at the root
> lists every file in the pack so you can verify the extraction is complete.

### 2. Configure for the client context

Open `.assert-iq/config.yaml` and set:
- `client.name`
- `maturity.tier` — `early`, `mid`, or `higher` based on the QI Diagnostic
- `tracker.type` — `ado` or `jira`, plus the connection details
- `vcs.type` — `github`, `ado-repos`, `gitlab`, or `bitbucket`
- `test_framework` — primary framework, language, test command
- `manual_test_management.tool` — `ado_test_plans`, `xray`, `testrail`,
  `zephyr`, or `markdown`

Open `.assert-iq/maturity-profile.md` and document the rationale for the
chosen tier.

### 3. Wire MCP

Open `.vscode/mcp.json` and confirm the servers for the configured tracker
and VCS are enabled. Provide the required PATs / API tokens at the input
prompts.

### 4. Validate

In Copilot Chat, type:

```
/risk-assess-pr
```

The agent should respond with a four-layer scaffolded assessment of the
current branch. If MCP is wired correctly, it will pull live work item
data; if not, it will ask for it.

### 5. Pick a starter skill for the team

Recommended first invocations:
- Plan phase: `/review-acceptance-criteria` on a recent work item
- Develop phase: `/generate-tests-from-ac` on the same work item
- PR phase: `/code-review` on the current branch

---

## The skill registry

Skills are organized by QE lifecycle phase. All skills are invoked in
Copilot Chat with `/skill-name`. Maturity gating is enforced by each skill
that requires it.

### Plan

| Skill | Purpose |
|---|---|
| `/review-acceptance-criteria` | Review ACs for testability before generation. |
| `/generate-test-plan` | Generate a one-page operating test plan. |
| `/generate-tests-from-ac` | Router — classify each AC and dispatch to automation, manual, or exploratory. |
| `/estimate-story` | Size a story through the four layers: a team-relative point range with confidence, plus a team-fit view (roles, elapsed-time band per level, bus-factor) from a role-slot team profile. The human picks the final number; tracker write-back is tier-capped and confirmed per item. |

### Develop

| Skill | Purpose |
|---|---|
| `/generate-automated-unit-test` | Generate unit tests for a function, class, or module. |
| `/generate-automated-api-test` | Generate API tests with schema validation and error envelopes. |
| `/generate-automated-ui-test` | Generate UI tests using Page Object Model and stable selectors. |
| `/generate-manual-test-case` | Generate scripted manual test cases for ADO Test Plans / Xray / TestRail / markdown. |
| `/generate-exploratory-charter` | Generate a session-based exploratory test charter. |
| `/generate-test-data` | Generate deterministic, PII-safe test data using the project's factory pattern. |

### Code Review / PR

| Skill | Purpose |
|---|---|
| `/code-review` | Review changes through the QI four-layer lens. |
| `/check-test-coverage` | Risk-weighted coverage analysis on changed surfaces. |
| `/check-merge` | Pre-merge quality gate aggregating all signals into a verdict. |
| `/new-pull-request` | Open a PR with a QI-aware body — risk band, AC linkage, traceability. |
| `/review-test-quality` | Review existing tests for design quality (independence, determinism, brittle patterns). |

### Execute / Debug

| Skill | Purpose |
|---|---|
| `/debug-ui-tests` | Diagnose a failing UI test — flaky vs brittle vs broken vs regression. |
| `/analyze-flaky-test` | Pattern analysis over historical run data to identify flake root causes. |
| `/agentic-heal` | Autonomously diagnose, repair, and re-execute failing tests within bounded retries. (Mid+ maturity) |

### Decision

| Skill | Purpose |
|---|---|
| `/risk-assess-pr` | Score a PR across all four QI layers and post a structured comment. |
| `/release-confidence` | Aggregate signals across an upcoming release into a go/no-go report. (Mid+ maturity) |

### Learn

| Skill | Purpose |
|---|---|
| `/dream` | Dreaming — offline memory consolidation. Read recent session logs + transcripts, resolve contradictions, prune stale entries. |
| `/analyze-escaped-defect` | Post-incident analysis — which signal layer should have caught it. |
| `/generate-bug-report` | Convert a failure into a tracker-ready defect. |

### Cross-cutting

| Skill | Purpose |
|---|---|
| `/generate-traceability-matrix` | Build a req↔code↔test matrix from `@qi-trace` headers. |
| `/generate-hotspot-map` | Audit code volatility, structural complexity, and defect density for risk prioritization. |
| `/eval-optimizer` | Evaluate and automatically optimize any AI instruction artifact (Skill, system prompt, custom instructions). |

### Setup & Meta

| Skill | Purpose |
|---|---|
| `/assert-iq-bootstrap` | Onboard the Assert.IQ pack into a codebase. |
| `/assert-iq-tailor` | Customize the pack to your repository — discover the stack, tailor config.yaml, governance.md, and instruction files. |

### Oracle & Verification

| Skill | Purpose |
|---|---|
| `/define-quality-rubric` | Author versioned quality rubrics (acceptance contracts) via guided interview. |
| `/grade-with-rubric` | Grade artifacts independently against a rubric in isolated grader context. |

### Business Impact & Instrumentation (v2.0)

| Skill | Purpose |
|---|---|
| `/measure-qi-impact` | Convert QI verdicts + baseline metrics into VP-ready quarterly HTML dashboards — escape reduction %, triage hours reclaimed, cycle-time acceleration, and total economic ROI in dollars. |
| `/calibration-report` | Longitudinal verdict accuracy from the verdict archive — Brier score per band, confusion matrix, per-layer signal fidelity, and rolling-window drift, read against real escapes. Answers "are our verdicts actually right?" Pairs with `/measure-qi-impact` for the quarterly review. |

---

## Multi-agent orchestration (v2.0)

When you invoke a quality or release decision skill, the lead agent (`Assert-IQ`
or `Assert-IQ-PLAN`) delegates to **8 isolated specialist agents** that run as a
parallel batch, then a serial chain. Each returns structured JSON; the lead
synthesizes findings into one narrative + decision, preserving the audit trail in
`.assert-iq/agent-runs/`.

| Execution | Specialist | Responsibility |
|---|---|---|
| Parallel batch | `risk-scorer` | PR risk assessment (change + protection layers). |
| | `coverage-analyst` | Test protection gap analysis. |
| | `flake-adjudicator` | Test failure root-cause classification. |
| | `hotspot-analyzer` | Fragile module identification (churn + complexity + escapes). |
| Serial chain | `oracle-grader` | Rubric-based quality scoring. |
| | `calibration-specialist` | Verdict accuracy measurement (Brier score, layer fidelity, drift). |
| | `memory-curator` | Memory store health checks (cycles, staleness, contradictions). |
| | `traceability-auditor` | AC↔code↔test linkage validation. |

All three harnesses run this tier. `.claude/agents/specialists/*.md` is the
single source of truth; the Copilot copies in `.github/agents/specialists/`
and the Kiro copies in `.kiro/agents/` are generated from it by
`scripts/sync-agents.sh` and `scripts/sync-kiro.sh` (`.ps1` on Windows), so
edit the Claude sources and re-run **both** syncs rather than editing the
generated files.

---

## How to use

### Invoking a skill

Open Copilot Chat in VS Code. Type `/` to see available skills. Type the
skill name to invoke. Provide inputs when prompted, or skip if the skill
can resolve them from context (work item from branch name, scope from current
diff, etc.).

### Using the Assert-IQ agents

Pick **`Assert-IQ`** from the agent dropdown for default behavior — it
routes to the right skill and has full tools to act. Pick
**`Assert-IQ-PLAN`** when you want plan-first behavior on a larger or
riskier task; it produces a plan and surfaces a **Start Implementation**
handoff button that switches back to `Assert-IQ` for execution. Both
agents are maturity-aware: they adjust recommendations based on
`maturity.tier` and proactively raise traceability gaps, coverage gaps
on changed surfaces, flaky tests near touched code, and governance
concerns when AI is being applied to high-risk areas.

### Combining skills

Skills compose. A typical PR-time workflow:

```
/review-acceptance-criteria PROJ-123
/generate-tests-from-ac PROJ-123
   → routes to /generate-automated-unit-test, /generate-manual-test-case, etc.
/code-review
/check-test-coverage
/check-merge
/new-pull-request
```

A typical post-incident workflow:

```
/analyze-escaped-defect PROJ-456
   → produces gap analysis + recommended regression test
/generate-tests-from-ac     (for the recommended regression)
/generate-bug-report          (if the analysis surfaces additional issues)
```

---

## Maturity awareness

The pack reads `.assert-iq/maturity-profile.md` and adjusts behavior:

| Tier | Behavior |
|---|---|
| **Early** | Foundation + traceability + manual generation only. Agentic Healing disabled. Risk assessment and release confidence operate in advisory mode without strong opinions. Manual fallback produced even when ACs route to automation. |
| **Mid** | Add risk assessment, automated test generation, healing in suggest-only mode. Routing classifier operates as designed. |
| **Higher** | Full pack including autonomous healing within configured retry bounds. Predictive release confidence enabled. Routing classifier flags manual ACs that could be automated. |

Maturity is set during the QI Diagnostic and re-evaluated quarterly.

---

## Governance & guardrails

The pack enforces governance at multiple layers:

| Concern | Control |
|---|---|
| AI-generated tests merged without review | `@qi-review-required true` header + branch protection |
| Healing patches production code | `allowed_scope: test-only` default, regression escalation |
| Secrets in prompts or signals | Mask rule in foundation instructions, secret scanning in CI |
| Premature acceleration on low-maturity | Maturity tier gate in every applicable skill |
| Vendor lock-in | Markdown / YAML / JSON only — portable to other LLM IDE tools |
| Signal payload drift | JSON schema in `.assert-iq/signal-schema.json` |
| IP leakage via MCP tool calls | Scoped PATs, audit logging |
| Hallucinated traceability | Trace must reference a real work item resolvable via MCP |
| Compliance violations | `governance.md` defines client compliance posture |
| Auto-creating defects without review | `bug_reporter.auto_create_threshold` |

Every skill includes an explicit Governance section. Read it before
delegating the skill to a less-experienced engineer.

---

## Customization

### Common customizations

| Need | Where |
|---|---|
| Switch test framework | `.assert-iq/config.yaml` → `test_framework.primary` |
| Switch tracker (ADO ↔ Jira) | `.assert-iq/config.yaml` → `tracker.type` and `.vscode/mcp.json` |
| Adjust maturity tier | `.assert-iq/config.yaml` → `maturity.tier` and `.assert-iq/maturity-profile.md` |
| Change healing retry bound | `.assert-iq/config.yaml` → `agentic_healing.retry_bound` |
| Add a domain skill (e.g., performance, accessibility) | New folder under `.github/skills/<name>/` with a `SKILL.md` |
| Adjust client-specific code patterns | `.github/instructions/qi-test-design.instructions.md` |
| Change telemetry sink | `.assert-iq/config.yaml` → `signals.sink` |

### Adding a new skill

1. Create a folder at `.github/skills/your-skill/` containing `SKILL.md` with:
   - YAML frontmatter with `name`, `description`, and `mode: agent`
   - `# Title`
   - `## Inputs`
   - `## Procedure`
   - `## Governance`
2. If the skill needs supporting templates (XML, CSV, schemas, examples), drop
   them in the same folder. Reference them from `SKILL.md` by relative path.
3. If the skill needs new instructions, add a corresponding
   `.instructions.md` file in `.github/instructions/` with an `applyTo` glob.
4. Update this README's skill registry and the root `MANIFEST.md`. Because
   `.claude/skills/` is a symlink to `.github/skills/`, Claude Code picks
   the new skill up automatically — no second copy needed.

---

## Troubleshooting

### Install problems, by platform

**Windows — "pwsh is not recognized."**
You have Windows PowerShell 5.1 rather than PowerShell 7. Swap `pwsh` for
`powershell` in the command and it will work. Everything in the pack is
tested on both.

**Windows — "python3 is not recognized."**
On Windows the python.org installer gives you `python.exe` but no
`python3.exe`, so `python3` genuinely does not exist. Use `python`, or
`py -3` if that also fails. (The pack's own scripts already handle this
for you; it only comes up when you run a Python command by hand.)

**Windows — I edited a skill but the change doesn't show up.**
Your `.claude/skills` is a copy rather than a shortcut. Windows only allows
the shortcut if Developer Mode is on, and PowerShell 5.1 often cannot create
one even then — PowerShell 7 usually can. Until you switch, just re-run the
installer after editing a skill and the copy refreshes. The installer tells
you which of the two you got.

**Mac or Linux — `$'\r': command not found`, or `/usr/bin/env: 'bash\r'`.**
Your copy of the pack has Windows line endings, usually because the files
came from a Windows machine, a shared drive, or a zip. Fix the copy in
place:

```bash
cd ~/assert-iq-agent-pack
git add --renormalize .
git checkout -- .
```

**Either platform — "not inside a git repo", or the pack installed somewhere
unexpected.**
You ran the command from the wrong folder. Every bootstrap command acts on
the directory you are standing in, so `cd` into your project first, then
point at the pack by its full path.

**Either platform — the skills don't appear in chat after installing.**
Reload your editor. In VS Code press `Cmd/Ctrl + Shift + P` and choose
**Developer: Reload Window**; in Claude Code, restart the session. Nothing
loads the new files until you do.

**Not sure whether your machine is set up correctly?**
Run the environment check from inside your project. It lists every
requirement with the exact fix for anything missing — see
[Installation](#installation).

### Skill behavior problems

**The skill says it can't find the work item.**
Confirm MCP is wired up (`.vscode/mcp.json`) and that your access token has
permission to read. A personal access token, or PAT, is the credential the
tracker gives you so tools can read your tickets. Test by running a small
MCP query on its own first.

**Generated tests don't match our framework conventions.**
Update `.github/instructions/qi-test-design.instructions.md` with explicit
examples of your project's pattern. The agent reads instructions before
generating.

**Healing keeps escalating regressions but the test is wrong.**
This is by design — healing never patches production code. If the test
expectation is genuinely outdated, fix the test directly or use
`/debug-ui-tests` with the `broken` classification path.

**Risk assessment scores feel off.**
Adjust the weighting heuristics in
`.github/skills/risk-assess-pr/SKILL.md`. Each layer is independently
tunable.

**The router sends too many ACs to manual.**
Tighten `routing.automation_threshold` in `config.yaml`, or adjust the
classification heuristics in
`.github/skills/generate-tests-from-ac/SKILL.md`.

**Skill outputs feel generic.**
The pack relies on instructions files for project-specific shape. Update
`qi-test-design.instructions.md`, `qi-manual-test-design.instructions.md`,
or `qi-traceability.instructions.md` with examples drawn from your codebase.

---

## What this pack is not

- It is not a runtime. There is no service to deploy.
- It is not a SaaS. The client owns the files; if Sparq rotates off the
  account, the pack stays.
- It is not a replacement for QE judgment. Every output is a draft;
  human review is required.
- It is not a tooling pitch for Assert.IQ. Use it where the maturity
  supports it. Lead with QI thinking, not with this pack.

---

## Versioning

| Version | Notes |
|---|---|
| 0.1.0 | Foundation, instructions, MCP, 9 starter skills (as `.prompt.md` files). |
| 0.1.5 | Manual & Exploratory addendum — router, manual test design, charter generator. |
| 0.2.0 | Renamed to Agent Pack. Added 9 lifecycle skills. |
| 0.3.0 | Added 8 high-leverage skills. README, governance template, maturity-profile template. 22 skills total. |
| 0.4.0 | Skills refactored to `.github/skills/<name>/SKILL.md` directory structure. Added `MANIFEST.md`, `.vscode/settings.json`. README updated. |
| 0.5.0 | Dual-target support: works with both GitHub Copilot Chat and Claude Code from the same pack folder. Added `CLAUDE.md`, `AGENTS.md`, `.claude/agents/`, `.claude/settings.json`, `.claude/skills/` symlink, `install.sh` / `install.ps1`. Added "When this applies" prose to all five instruction files. Hooks integrated under `hooks/`. |
| 0.6.x | Bootstrap rewrite: `scripts/bootstrap.sh` / `.ps1` with `trial` / `committed` / `ask` modes, `solo` / `pod` presets, interactive conflict resolver, `.git/info/exclude` for trial mode (codebase `.gitignore` untouched), and `--graduate` to flip trial → committed. `.assert-iq/.install-manifest.json` written on every install. |
| 0.7.0-rc.1 | Claude plugin format: `.claude-plugin/plugin.json`, `hooks/hooks.json` with portable `${CLAUDE_PLUGIN_ROOT}` paths. Single install path for both VS Code Copilot and Claude Code. |
| 0.7.0-rc.2 | Added `.claude-plugin/marketplace.json` so VS Code Copilot's `Chat: Install Plugin From Source` accepts the repo. README install instructions clarified (no `@ref` pinning on the Copilot side). |
| 0.7.0-rc.3 | Bootstrap surfaces three more workspace artifacts: `.vscode/` (settings + mcp), `hooks/` (scripts + rendered `hooks.json`), and `.claude/settings.json`. Additive JSON deep-merge for settings files — user's scalar values win on conflicts, object keys union from both sides — so pre-existing user config is never clobbered. Hook scripts now actually fire after a plugin install. |
| 0.7.0-rc.4 | Bootstrap now also surfaces the Hindsight Hooks runtime directories — `hooks/state/` (seed JSON for `dismissed-lessons` and `edit-frequency`), `hooks/logs/` (writable log sink), and an empty `hooks/sessions/` directory for per-session scratch. Without these, hooks fired but had no state to read or anywhere to write. Trial-mode `.git/info/exclude` now records 38 paths (was 35). |
| 0.7.0-rc.5 | Hardened bootstrap manifest and hook path rendering (PR #3). Validated apply-selection tokens in `skill-improve-apply` so invalid selections no longer silently dismiss candidates (PR #4). |
| **0.7.0** | **First official release. Windows verified end-to-end. Fixes since rc.5: escaped `$manifestPath` interpolation in the bootstrap graduate log (PR #5); trial-mode unignore guidance added to README (PR #6); Windows hook commands switched to `pwsh -File` so PS1 hooks fire correctly on Windows (PR #7).** |
| **0.8.0** | **Expanded MCP server catalog.** `.vscode/mcp.json` now wires 20 MCP servers (was 3): adds `git`, `gitlab`, `bitbucket`, `filesystem`, `postgres`, `sqlite`, `aws`, `sentry`, `grafana`, `datadog`, `honeycomb`, `playwright`, `puppeteer`, `notion`, `confluence`, `slack`, `teams`. All secrets routed through `${input:…}` prompts so the file stays safe to commit. New `.vscode/MCP.md` is a per-server setup guide covering prereqs (`uv`, `node`), VS Code quick start, Claude Code / Claude Desktop equivalents, credential sourcing, and troubleshooting. |
| **0.9.0** | **Workspace topology + Five Whys discipline + install-model rework.** New `workspace.role` config (`monorepo` default, `prod`, `tests`) plus optional `companion_repo` (`path` / `remote` / `fetch: mcp \| local_path \| manual_paste`) wires split-repo teams whose tests live separate from prod code. Topology contract centralized in `qi-foundation.instructions.md` § Workspace topology with fetch fallback (MCP → local path → manual paste) and UNGRADED degradation (`reason: companion_repo_unset \| companion_repo_unreachable`) per the v0.2 signal-schema `partial_signal_mode` contract — never fabricated. Seven cross-repo skills (`risk-assess-pr`, `check-merge`, `release-confidence`, `code-review`, `check-test-coverage`, `generate-traceability-matrix`, `analyze-escaped-defect`) carry short pointers to the rule. Five Whys discipline added to `debug-ui-tests`, `analyze-flaky-test`, and `analyze-escaped-defect`: mandatory evidence-per-link chains, `max_depth` runaway guard, user-gated Anti-Patterns appendix. Install model reworked into **two paths**: Path A pack-as-workspace (`install.sh` / `install.ps1` at the cloned pack root) and Path B codebase install (`/assert-iq-bootstrap` or `bash scripts/bootstrap.sh --mode=trial`); the `.claude-plugin/` directory is removed. Both installers gain `--uninstall` with `--user` / `--yes` / `--dry-run`; bootstrap snapshots pre-existing user files to `<file>.assert-iq.pre-install` for byte-for-byte restore. Four new workspace surfaces (`.github/skills/`, `.github/agents/`, `.claude/agents/`, `.claude/skills` symlink with copy fallback on Windows without Developer Mode) bring the total to twelve. Skill count 23 → 24. Version centralized in a new `VERSION` file. Backward-compatible: single-repo users see zero behavioral change. |
| **1.0.0** | **First stable release.** API-stable surface: bootstrap CLI flags, manifest schema, skill names, and workspace surface layout will not change incompatibly without a major-version bump. Adds the `assert-iq-bootstrap` skill (the `/assert-iq-bootstrap` slash command itself), the `generate-hotspot-map` skill (churn × complexity × defect-density audit producing a Hotspot Risk Index registry), HTML snapshots of the README family for offline / static-host distribution, and the `e2e-bootstrap.sh` regression suite (23 cases covering pod / solo / portable presets, committed / trial / ask modes, skills-scope variants, idempotent reinstall, conflict + backup + restore, dry-run, invalid-arg rejection — all isolated under mktemp `$HOME` so it's safe to run on a developer machine). |
| **1.1.0** | **Hindsight Hooks: scope-aware install + double-fire dedup.** New `--hooks=user` / `-Hooks user` install mode in `scripts/bootstrap.{sh,ps1}` lets power users install hooks once at `~/.agents/hooks/` and have them fire across every VS Code workspace; the per-workspace install path is unchanged and remains the default. New `si_dedup_or_exit` / `Invoke-SiDedupOrExit` helpers suppress duplicate fires of the same `(session_id, event)` pair within `SKILL_IMPROVE_DEDUP_WINDOW_SECONDS` (default 5; set to 0 to disable) via atomic `set -o noclobber` (bash) / `FileMode.CreateNew` (PowerShell) marker claims under `hooks/state/.dedup-<sha256>`; wired into SessionStart and Stop only — PostToolUse legitimately fires once per tool call. Hook scripts now resolve `SKILL_IMPROVE_ROOT` from the environment (set by the wrapper template) so workspace and user installs route to their own roots deterministically. Janitor sweep prunes stale `.dedup-*` markers older than 1 hour. New `e2e-hooks.sh` suite (15 cases) verifies workspace + user layouts, SessionStart routing, PostToolUse telemetry + detect, Stop log entry, `config.enabled=false` and `SKILL_IMPROVE_DISABLED=1` no-ops, dedup behavior, and user uninstall. |
| **1.1.1** | **Patch.** Hides Hindsight Hooks runtime artifacts from git so workspaces don't see hook state files appear as untracked changes. Per-directory `.gitignore` files now ship inside `hooks/state/`, `hooks/logs/`, and `hooks/sessions/` at the pack source; `copy_tree()` already copies dotfiles, so the rules propagate verbatim into every workspace install — no mutation of the workspace `.gitignore` required (consistent with the design rule that bootstrap never touches the user's `.gitignore`). Untracks the previously-committed runtime seeds `hooks/logs/skill-improve.log` and `hooks/state/.last-janitor`; structural seeds `dismissed-lessons.json` and `edit-frequency.json` remain tracked. Also enables GitHub Pages at `https://fromjariuswithsparq.github.io/assert-iq-agent-pack/` with `README.assert-iq.html` as the landing page, and refreshes stale current-version banners across the README family. |
| **1.2.0** | **Token economy: ~15–20% lighter always-on stack.** Shared rules (Core principles, Maturity awareness, Governance, Output standards) consolidated into `.github/instructions/qi-foundation.instructions.md`; `.github/copilot-instructions.md`, `CLAUDE.md`, and `AGENTS.md` rewritten as thin pointers (Copilot path: 6,617 → 5,128 chars; Claude path: 9,630 → 7,977 chars per turn). Workspace-topology mechanics (fetch fallback chain, UNGRADED contract) moved out of the always-on `qi-foundation.instructions.md` into a new lazy-loaded reference doc `.assert-iq/workspace-topology.md` that only gets pulled when `workspace.role != monorepo` — monorepo users (the default) no longer carry split-repo prose on every prompt. Two heaviest skill descriptions trimmed: `code-review` (1,147 → 520 chars), `eval-optimizer` (1,023 → 584 chars), `generate-hotspot-map` (435 → 292 chars); skill bodies untouched. Net always-on savings: roughly **670 tokens/turn (Copilot)** and **715 tokens/turn (Claude)** plus **~300 tokens** off the skill-routing block — zero behavior change, every rule that loaded before still loads, just from a new home. The seven cross-repo skills (`risk-assess-pr`, `check-merge`, `release-confidence`, `code-review`, `check-test-coverage`, `generate-traceability-matrix`, `analyze-escaped-defect`) plus `generate-hotspot-map` now point to `.assert-iq/workspace-topology.md` for the full contract. |
| **1.3.0–1.4.x** | Internal releases. Upgrade engine foundation, workspace topology refinement, trial-mode uninstall, base-cache tagging. |
| **1.5.0** | **Dreaming — offline memory consolidation.** Replaces the retired Hindsight Hooks feature. New `/dream` skill (phases: Orient → Gather → Consolidate → Prune & Index) with on-demand + optional cron invoke. Three-tier memory: Rules tier (`.github/instructions/*`; immutable) / Long-term (`.assert-iq/memory/MEMORY.md` index ≤200 lines + `topics/`) / Short-term (session logs + transcripts). Waking loop (session recorder + dual gate: 24h AND 5 sessions). Memory store is git-ignored in committed mode; pristine seed pruned on uninstall (dreamt content preserved). |
| **1.5.1–1.5.4** | Incremental fixes: base-cache tag backfill (v1.2.0–v1.4.0), trial-mode surface discovery, hook-wiring cleanup, MEMORY.md git-ignore. |
| **1.5.5** | **Dreaming fires in VS Code Copilot.** Pack now wires both harnesses (Copilot + Claude) to `.claude/settings.json`. Hook fallback pack-root fixed (off-by-one: 3 levels → 4 levels). Fragile `dreaming.enabled` check fixed. |
| **1.5.6** | **Uninstall after upgrade no longer leaves files behind.** Upgrade backup mechanism removed. Dropped `.pyc` build artifact. Memory store intentionally preserved on uninstall when it holds real consolidated content. |
| **1.5.7** | **Documentation integrity.** Added high-level "Why Dreaming & token savings" section to `dreaming-readme.html` with worked token-economics model. Fixed stale hook references. **Credibility checkpoint:** signals and docs fully reconciled. |
| **1.6.0** | **Oracle Layer — defensible quality verification via rubric-based grading.** New `/define-quality-rubric` skill (interview-driven rubric authorship), `/grade-with-rubric` skill (independent artifact grading in isolated context), `.claude/agents/grader.md` (grader agent with Anthropic outcomes wiring), `.assert-iq/oracles/` registry (schemas, rubric templates, verdict lineage), oracle integration in `/check-merge` and `/release-confidence` (Outcome layer, maturity-gated weighting), new `qi-oracle.instructions.md` governance rules. Oracle positioning: rubric authorship (not generation) is the defensible differentiator. Grader has zero access to generator reasoning. Rubrics are immutable, versioned, evidence-driven. **29 skills total** (was 27). |
| **1.7.0** | **Decision Confidence Calibration — proving verdict accuracy over time.** Every PR risk assessment and release confidence judgment is recorded as an immutable verdict (band, score, per-layer states, assumptions, memory hash) in `.assert-iq/verdicts/`. Escapes link back to their original verdict; over time the pack computes Brier score, confusion matrix, per-layer fidelity, and memory-drift alerts (`.assert-iq/analysis/calibration.py`). Memory versioning via SHA256 hashing gives a reproducibility contract (restore snapshot → re-run assessment → identical verdict). Memory sanity checks (cycle, staleness, contradiction, granularity) guard the `/dream` consolidation pass. Verdict recording is mandatory in `/risk-assess-pr`, `/release-confidence`, and `/analyze-escaped-defect`. |
| **2.0.0** | **Multi-agent orchestration + commercial instrumentation.** Lead agents (`Assert-IQ`, `Assert-IQ-PLAN`) now orchestrate **8 isolated specialist agents** under `.claude/agents/specialists/` — `risk-scorer`, `coverage-analyst`, `flake-adjudicator`, `hotspot-analyzer` (parallel batch) then `oracle-grader`, `calibration-specialist`, `memory-curator`, `traceability-auditor` (serial chain). Each returns structured JSON; the lead synthesizes findings into one narrative + decision, with the audit trail in `.assert-iq/agent-runs/`. New `/measure-qi-impact` skill converts QI verdicts + baseline metrics (`.assert-iq/business-metrics/baseline.json`) into VP-ready quarterly HTML dashboards: escape reduction %, triage hours reclaimed, cycle-time acceleration, and total economic ROI in dollars. Configured via `.assert-iq/config.yaml` → `business_metrics`. **30 skills total** (was 29). Strict superset of 1.7.0 — zero breaking changes. |
| **2.1.0** | **Windows verified as a first-class platform for both harnesses.** All four variations (Windows/macOS × Copilot/Claude Code) are now covered, with the PowerShell suites run under **both** Windows PowerShell 5.1 and PowerShell 7 — a green run on one says nothing about the other, and four 5.1-only defects were hiding behind a fully passing 7 run. **Fixed:** Copilot session hooks never fired on Windows (every `$`-prefixed token was stripped before PowerShell parsed the command, so Dreaming recorded nothing and only a `ParserError` surfaced); `bootstrap.ps1 -Upgrade` silently dropped the pack update whenever the baseline came from a git tag; uninstall left `business-metrics/` behind on both platforms and `verdicts/` on Windows; the memory store was preserved on activity rather than consolidated knowledge, so a working hook meant every uninstall orphaned an empty store; `install.ps1` / `bootstrap.ps1` failed to *parse* under 5.1 (non-ASCII, no BOM); trial mode left the pack visible to git; every PowerShell-written JSON carried a BOM the Python tooling rejects; `.claude/skills` was silently a copy rather than a symlink; `install.sh` worked exactly once without `jq` on stock macOS; `validate-documentation-integrity.sh` ran 1 of 10 checks on every platform. **Added:** `scripts/check-environment.sh` / `.ps1` environment doctors, a `.gitattributes` (the pack never had one), and ~16 test files weighted toward executing behaviour over inspecting shape — including hook execution that asserts observable state. **Cross-harness parity:** the 8 specialist agents are now generated for Copilot from the Claude sources by `scripts/sync-agents.sh` / `.ps1`, so the two harnesses cannot drift; `Assert-IQ` gained `agent/runSubagent` and an `agents:` allowlist so Copilot can actually delegate; new parity checks P5 (generated agents stale) and P6 (bash vs PowerShell tool-map divergence). `jq` is no longer a dependency — JSON assertions moved to Python helpers — and the suite resolves `python3` → `python` → `py -3` by execution, because Windows ships a `python3` stub and no `python3.exe`. PowerShell 7 is now the documented Windows default; 5.1 remains supported and tested on every run. |
| **2.2.0** | **Story sizing joins the pack, and the upgrade instructions match the real upgrade path.** **Added:** `/estimate-story` sizes a story through the four signal layers. It returns a team-relative point range with confidence, computed without the team profile so points stay comparable across assignees. Separately, it returns a team-fit view: roles needed, an elapsed-time band per level, bus-factor and capacity flags. That view is drawn from a new role-slot team profile (`.assert-iq/team-profile.template.yaml`, no names). The human picks the final number. Tracker write-back is tier-capped: report or comment at `early`, plus the Story Points field at `mid` and above, confirmed per item. Estimates are logged to `.assert-iq/estimates/archive/` (local-only) for later calibration. New `story_estimation:` config section, `estimate.generated` signal, and a governance clause on the team profile. **32 skills total** (was 31). **Docs:** the upgrade steps told users to uninstall and reinstall, which discards their edits. They now use `bootstrap --upgrade` / `-Upgrade` (a three-way merge that keeps the install mode) for target repos, and a plain re-run of the installer for the pack clone. |
| **Unreleased** | **Escape analysis becomes a validated signal with root-cause categories, and a check on the release record itself.** **Added:** `unit-changelog-integrity.py` — six checks that `e2e-version-consistency.sh` could not make, because it only ever compares `VERSION` against the newest CHANGELOG heading. A released section must now be **frozen** against its own tag (the direct guard for the Kiro changelog that sat inside released `[2.1.3]` for three commits); the markdown and HTML version-history tables must agree (the HTML table silently had no 2.3.0 row); every released section must have a link reference (the block had stopped at `[2.2.1]`) and a git tag; every table row must have a section behind it; and the newest version must agree across all four sources, compared by version order rather than row position. Each check is verified to fail on a reconstruction of the original defect. Pack checkout only — reports NOT APPLICABLE in an installed workspace, where `git tag` would return the user's tags. **Fixed:** a stray `---` left inside released `[2.1.3]` by the rescue that pulled the Kiro changelog out of it, and missing link references for `[2.0.0]`, `[2.0.1]` and `[2.0.2]`. **Also added:** the `escape.analysis` signal that `/analyze-escaped-defect` always claimed to emit is now defined, in schema `version` 0.3.0 (additive): an `escape_analysis` object of identifiers, enums, counts and dates that rejects undeclared fields, and a typed `verdict.linked_escape`. An optional, per-team root-cause (RCA) taxonomy (`.assert-iq/rca-taxonomy.yaml`, from a nine-category template) lets the skill propose a category for the bug owner to confirm in the tracker; the "not a defect" category takes a short path. New `unit-escape-analysis-schema.py` validates payloads and pins the skill's field list to the schema. `/measure-qi-impact` gains an "Escapes by root-cause category" section (counts, share and a four-quarter trend per category), computed by the new stdlib `.assert-iq/analysis/escape-categories.py`; it says what is missing rather than showing zeros. |
| **2.4.0** | **Documentation and test coverage; no behaviour change.** **Fixed:** `unit-legacy-exclude-strip.sh` drove `bootstrap.sh` only and reported NOT APPLICABLE on Windows, so `Remove-LegacyBlockLines` — the half Windows users actually run — shipped unguarded; the test now drives both installers and runs its native half per platform (11/11 against `bootstrap.ps1`). *Correction to the 2.3.0 notes: the **fix** always had a PowerShell twin — the **test** did not.* Every installer-driving test now has both halves, stated as policy in `run-all.sh`. **Changed:** the docs name Kiro everywhere they name Copilot and Claude Code — `README.md`'s file tree, MCP step, skill-invocation step and reference list; `README.assert-iq.md`'s harness section (now *Three harnesses*, with a **Kiro reads** column), bootstrap-delivers table, four-layer map and graduate `git add`; plus `FEATURES.md` and both per-harness readmes. HTML sisters updated in step; doc parity 8/8. **Also fixed:** a stale skill count (31 → 32) and a stale branch name in the unreleased-branch install example. |
| **2.3.0** | **Kiro joins Claude Code and GitHub Copilot as a fully supported harness, and four defects it surfaced are fixed for all three.** **Added:** the `.kiro/` surface — steering, 8 specialist agents plus a lead and planner, a skills symlink to the one canonical tree, Dreaming hooks and `settings/mcp.json` — generated from the same sources Copilot uses by `scripts/sync-kiro.{sh,ps1}`, so the three harnesses cannot drift. Parity checks **P7**/**P8** guard the generated files and the two sync implementations, and **P3** now requires the Kiro router to reach every shipped skill. Install, upgrade and uninstall are wired on both platforms (`--kiro=workspace|skip`). The schema was verified against the shipped Kiro binary rather than its docs, which are wrong about the agent file format, about `allowedTools`/`toolsSettings`, and about the hook schema; `.assert-iq/kiro-harness.md` records the contract and what remains unverified. **Fixed (all harnesses):** a full install could report success while writing a **0-byte manifest** on Windows, leaving uninstall with nothing to remove; installing into a workspace that already had its own skills made every Assert.IQ skill unreachable — the skills directory is now **merged, not claimed**, and uninstall removes only the pack's files; `install.sh`/`install.ps1` **deleted pre-existing user skills outright**; and three skills shipped with no YAML frontmatter, invisible to any strict reader. **Fixed (Kiro):** Dreaming recorded only heartbeats because Kiro's Stop hook carries no `transcript_path` — capture is now agent-driven. |
| **2.2.1** | **Hotfix: back-to-back upgrades no longer wipe `/assert-iq-tailor` choices, and the Dreaming runtime stays out of git.** **Fixed:** `.assert-iq/memory/logs/` and `.assert-iq/memory/.dream/` are local-only in every install mode, including after `--graduate`, via a new `.assert-iq/memory/.gitignore`. A second `--upgrade` / `-Upgrade` in a row treated a file the first upgrade had merged as unedited and copied the pack template over it, silently resetting `config.yaml`, `governance.md`, `maturity-profile.md` and `business-metrics/baseline.json`. "Unedited" now means matching the pristine pack copy in the install-time base cache. Every overwrite now saves your version to `<file>.assert-iq.pre-overwrite-<timestamp>` first (kept out of git, left alone by uninstall). Client config merges three-way on a plain re-run too, and `[O]all` / `CONFLICT_BULK_CHOICE=O` never overwrite it. New regression test `unit-overwrite-snapshot.sh` covers both installers. |
| **2.1.3** | **A feature guide ships, the `/dream` safety procedure is implemented, `/calibration-report` exists, and two stale work logs stopped shipping.** **Docs:** New `FEATURES.md` and its HTML sister `FEATURES.html` — the eight features and all 31 skills, each with what it is, how to use it, when to use it and why it matters, written for a first-year engineer and a non-technical reader at once. The README's eight feature cards are now links into it, every feature and skill is individually addressable, and the guide adds 86 headings to site search (all 31 skills by command name). Wiring it in exposed three tooling gaps, now fixed: `build-search-index.py` emitted `<h3id="…">` when injecting an id into a heading that already had attributes; `make-release.sh` did not bump the new pair's version banners; and `unit-doc-parity.py` did not guard the new pair — it now does, with zero declared exceptions. **Fixed:** `qi-foundation.instructions.md` promised four things around `/dream` — sanity checks, a memory snapshot, an append-only provenance record, and a post-dream regression check — and none existed; nothing wrote `provenance.json`, `.snapshots/` stayed empty, and the reproducibility contract's `tar xzf .snapshots/mem-<version>.tar.gz` step could never work because no snapshot was ever taken. `integration-dream-provenance.sh` passed throughout, because it only checked the file existed and parsed. New `.assert-iq/analysis/dream-safety.py` implements the deterministic half (`pre`, `post`, `regression`), gated by maturity tier — `higher` enforces, `early`/`mid` warn — with a blocked run still taking its snapshot. The judgement half stays with the model: `/dream` re-runs the corpus, the script does the divergence maths and the gate. **Added:** `/calibration-report`, tracked as "Phase 6, not yet created" since v1.7.0 — `calibration.py` already computed the metrics but nothing could run and interpret them from chat. **31 skills total** (was 30). **Changed:** `IMPLEMENTATION_SUMMARY.md` and `README_REVIEW_SUMMARY.md` installed into every consumer workspace carrying claims already false ("57/57 tests passing", "No commits made", a Known Limitations table marking three shipped items pending); both are now excluded from the install payload in both installers and stay in the pack repo as bannered history. |
| **2.1.2** | **Install documentation rewritten for a first-time reader, and split by operating system.** **Changed:** the landing page's Getting Started now covers install, update, and uninstall as separate **On a Mac** / **On Windows** paths, and surfaces trial mode only — `--graduate`, `--mode=committed`, the three presets and Path A moved into this document, along with the *Presets vs modes* explainer and preset table that had existed only on the landing page. The environment check is now an explicit step 3 of 4 rather than a passing mention, placed *after* `cd`-ing into the target project because `check-environment` inspects the directory it runs from and otherwise reports on the wrong one. Every code block in this document mixed both platforms, so copying one ran the macOS command *and* the Windows command; all eight are split. Added a glossary of the terms this page leans on and replaced jargon in place (*idempotent*, *TTY*, *chicken-and-egg*, *à la carte*, *PAT*). **Fixed:** `--uninstall` and `--graduate` were documented as `scripts/bootstrap.sh --uninstall`, a relative path implying you stand in the pack folder — `bootstrap.sh` sets `WORKSPACE="$PWD"`, so run that way it targets the pack folder rather than your project, and following the docs literally did not uninstall the thing you meant; PowerShell paths used `~\…` here but `$HOME\…` on the landing page, now `$HOME\` everywhere; Troubleshooting had no platform entries at all, now six drawn from the codebase (pwsh vs powershell, `python3` absent on Windows, the Developer Mode symlink/copy fallback, the CRLF `$'\r': command not found` error, running from the wrong folder, skills not appearing until reload); and a duplicate `id="get-started"` in `README.html` that would have made the search index emit `get-started-2`. |
| **2.1.1** | **Patch release — the verdict and calibration tooling was inert, and the traceability rule only worked on .NET.** **Fixed:** `verdict-recorder.py` imported PyYAML at module scope, a dependency the pack declares and installs nowhere, so on a stock Python 3 the whole module — including `compute_memory_hash` — failed to import and verdict recording was dead on every platform and both harnesses (YAML load is now lazy, with a stdlib fallback reader for the config subset it needs); `compute_memory_hash` produced a different `memory_version` for an *unchanged* store depending on host case-collation, checkout line endings, a stray `.DS_Store` or `Thumbs.db`, and unframed concatenation that let distinct stores collide and hid the topic renames `/dream` performs — now length-prefixed `(path, content)` records over NFC-normalized POSIX paths, tagged `sha256-v2` so pre-fix verdicts stay distinguishable; `calibration.py` compared offset-aware `issued_at` values against a naive `utcnow()` and swallowed the resulting `TypeError`, so `--window-days` filtering never applied and drift detection could never fire at all; `bootstrap.ps1` wrote a BOM into every JSON it merged under Windows PowerShell 5.1 (`-Encoding UTF8` means *with* BOM there), which `json.load` and a strict `JSON.parse` both reject — silently un-wiring the Dreaming hooks the installer had just written; `/assert-iq-tailor` never asked about several setup steps, and config shipped two wrong grader/dreaming model IDs (one not a valid ID at all), now `claude-opus-5`. **Changed:** `qi-traceability.instructions.md` is language-agnostic and config-driven — its `applyTo` was `**/*.{cs,xaml}`, the narrowest glob of the six instruction files, so on most stacks it never loaded and the pack's traceability rule silently did not apply. It now covers 21 source extensions (deliberately inclusive; `/assert-iq-tailor` narrows it), names all ten `marker_style` values from `config.yaml`, and states what does *not* carry a marker. **Release tooling:** `make-release.sh` now promotes the version-history **Unreleased** row automatically — 2.1.0 shipped with it unpromoted. |

Tag releases. Keep a CHANGELOG in `.assert-iq/CHANGELOG.md`.

---

## Calibration & Reproducibility (v1.7.0+)

### The Moat: Your Client-Specific Verdict Accuracy

Assert.IQ v1.7.0 introduces **Decision Confidence Calibration** — a longitudinal
measurement system that reveals how accurate YOUR verdicts are over time, against
real escapes in production.

#### What Gets Recorded

Every PR risk assessment and release confidence judgment is recorded immutably:
- Verdict band (green/amber/red) + numeric confidence (0.0–1.0)
- Layer scores (Change, Protection, Trust, Outcome each with STRONG/WEAK state)
- Assumptions baked into the verdict
- SHA256 hash of memory used (enables reproducibility from any date)
- When an escape is discovered, it's linked back to the original verdict

#### Why This Matters

1. **For vendors:** After 60 days, you have escape correlation data that competitors can't replicate.
   You can show regulated clients: "Our verdicts had 94% precision on green-band PRs in your environment."
2. **For regulated clients:** Verdicts are auditable end-to-end. SOX audits can ask "Why did we ship PR #4521?"
   and get: memory state snapshot → reproducible assessment → linked escape (if any).
3. **For teams:** Brier score trending reveals if your memory is drifting (old patterns becoming stale).
   Regression tests prevent dreams from degrading accuracy.

#### Using Calibration Metrics

Run it whenever you want a report. Do this from inside your project.

On a Mac (or Linux / WSL):

```bash
python3 .assert-iq/analysis/calibration.py --window-days 90 --output report.json
```

On Windows:

```powershell
python .assert-iq\analysis\calibration.py --window-days 90 --output report.json
```

Why the different command? The installer from python.org gives you
`python.exe` but no `python3.exe`, so `python3` will not be found on a
typical Windows machine. If `python` doesn't work either, try `py -3`
instead — that launcher ships with the same installer.

Generates:
- **Brier Score** — mean squared error between predicted confidence and actual outcome
- **Confusion Matrix** — TP/FP per verdict band
- **Per-Layer Fidelity** — which layers are predictive vs. noisy
- **Drift Alerts** — Brier score degradation over rolling windows

#### Reproducibility Contract

For regulated clients, the reproducibility chain is:
1. Restore memory to date X: `tar xzf .snapshots/mem-20260801T100000Z.tar.gz -C .assert-iq`
2. Re-run assessment: `/risk-assess-pr --pr-id 4521 --memory-version sha256:abc...`
3. Get same verdict: Same band, score, and layer states

This satisfies audit requirements for SOX, ISO 27001, FedRAMP.

#### Configuration

Enable/disable in `.assert-iq/config.yaml`:
```yaml
verdicts:
  enabled: true
  track_in_git: false  # Set to true for regulated clients (must commit to git)
  retention_days: 730

calibration:
  enabled: true
  window_days: 90
  drift_alarm_threshold: 0.15

regression_testing:
  block_dream_on_regression: false  # Set to true at higher maturity tiers
  max_verdict_divergence_pct: 5
```

---

## Ownership

| Role | Responsibility |
|---|---|
| Pack technical owner/QI Sponsor | Jarius Hayes |
| Assert.IQ commercial owner | Intelligence Studio leadership |
| Pilot account leads | Embedded QE pod leads |
| Governance review | QI sponsor + Sparq InfoSec |
| Versioning and release | Jarius Hayes |

---

## Where to learn more

- Quality Intelligence Kit (Sparq internal) — the operating model behind every skill in this pack
- QI Diagnostic Guide — how to set the right maturity tier (See Jarius)
- QI Facilitator Guide and Playbook — how to talk about this pack with clients without making it the headline (Sparq internal)
- Assert.IQ and the Quality Intelligence Vision — positioning between the operating model and the commercial offering (See Jarius)
