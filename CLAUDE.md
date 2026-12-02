# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Teaching macros for ANSA (pre) and META (post) that walk students through setting up a sheet
metal forming simulation for LS-DYNA, plus the springback pass that follows it. The point is that
students get correct pre-set values instead of having to know them.

There is **no build, no test suite, no package manager, and no version control**. The code only
runs inside ANSA's and META's embedded Python interpreters. "Running it" means clicking a button
in ANSA, or pressing F5 on a script in ANSA's script editor (every script has an
`if __name__ == '__main__'` guard for exactly that).

Target: ANSA / META **v25.1.1**, LS-DYNA (Student edition is installed at
`C:\Program Files\LS-DYNA Suite R16.1 Student`).

## Where the project is right now

**Last updated 2026-12-02.** Update this section when the situation changes; it is what a new
session reads first.

### Status

The ANSA setup pipeline works end to end and produces a forming model that solves cleanly in
LS-DYNA. Getting there took 16 solve runs and 9 meshing iterations over three weeks, all recorded
in `docs/test-log.md`. That log is the single most useful thing to read before changing anything
— it records what was tried, what failed, and several conclusions that were **wrong and later
retracted**.

The reference configuration is **run 14** (`docs/test-log.md`, "Run 14 is the new reference"):
normal termination, zero errors, exact force balance, ~90 min, and 47% added mass as `glstat`
reports it — which is **1.2x the blank's own mass**, because `glstat` divides by the whole model
including the rigid tools (found 2026-09-14; "Run 18" in the test log).

**Solve levels were built on 2026-09-11** — a dialog on step 2, with step 7 generating the deck.
See "Solve levels — built 2026-09-11" in `docs/test-log.md`. **Tested in ANSA by the user on
2026-09-14**, Custom included: the level carries from step 2 to step 7 and survives saving, closing
and reopening the model. **Since 2026-12-02 there is no level drop-down** (see below): the fields
open on Standard, a Lecture button fills in Lecture, Reset restores Standard, and any other values
are recorded as Custom.

| Level | blank | `MAXLVL` | finest | `DT2MS` | runtime |
|---|---|---|---|---|---|
| **Standard** | 2.0 mm | 2 | 1.0 mm | `-2.5E-7` | 90 min; 47% in `glstat` = 1.2x blank mass (run 14) |
| **Lecture** | 4.0 mm | 2 | 2.0 mm | `-1.0E-6` | ~14 min (estimated — run 17 is open) |
| **Custom** | 1–8 mm | 1–5 | — | 4 choices | not shown — the estimate was removed 2026-12-02 |

### What is being worked on next

**Run 17 — validating the Lecture level.** It has never been run. Three things to judge: normal
termination, whether the shape looks right around the punch radii (2 mm elements cross a 1–3 mm
fillet in ~1.5 elements), and runtime against the estimated 14 min. Large added mass is expected
and accepted. Fallback if the shape is wrong: a 3 mm blank base, same time step.

~~It is also the first run of a deck written by step 7 rather than by hand~~ — run 18 was first
(2026-09-14), and its deck matched the choices exactly. Still check run 17's generated
`explicit-main.k` against the level before solving.

**Run 18 (2026-09-14)** — s_rail under Custom: 6 mm blank, `MAXLVL 2`, `-1.0E-6`, 0.01 s punch time.
Normal termination in 3.7 min, fine for a demo by eye (user). A data point for something faster than
Lecture, not a validated level; ~37 min projected at the default 0.1 s. Analysing it turned up the
first four items below.

**Several blankholders and punches — built 2026-09-16. Steps 1 and 2 are tested and work on s_rail;
steps 5, 6 and 7 are deployed but have not been run in ANSA.** One STEP file is
one part now, and blankholders and punches are numbered as they are imported (`blankholder1`,
`punch2`). Step 1 imports one part per file and names it; step 2 orients every tool by one rule
with the `die` as its reference; step 5 offers punches only; step 6 has a blankholder drop-down and
re-reads the free direction per selection; step 7 reports a blankholder with no clamp force or a
punch with no motion. Deployed to this machine with `install.ps1 -Backup` on 2026-09-16 for the
user to test. **Nothing here has been through LS-DYNA.**

**Step 1 tested by the user on 2026-09-16 and it works.** Measured, from the console: a
`blankholder.STEP` of two surfaces came in as **one** property named `blankholder1`, with no merge
line and no translator error — so **ANSA does honour the translator setting from a script**, and
`ReplaceProperty` stays as the fallback it was meant to be. Numbering held across two blankholder
files. One fault found: a second `die` was imported and only *then* refused, leaving an unnamed
part behind. Fixed the same day — the function is now chosen before the file browser opens, the
duplicate check runs before the import, and the refusal is a dialog rather than a console line.
**Re-tested by the user on 2026-09-16: all of step 1 works**, the refusal included.

It all came out of a bug the user hit: a blankholder file with two bodies became two rigid parts,
and only one of them was named, oriented and clamped.

**Springback end time — built 2026-09-17, not yet run in ANSA.** The springback export dialog now
asks for the end time, defaults to 0.5 s, and writes it into `implicit-main.k`'s `ENDTIM` as a
right-justified 10-character field, so the card keeps its columns whatever number of digits a
student types. Checked offline against the real deck for eight values between 0.001 and
1.2346E+12, with the other five fields of `*CONTROL_TERMINATION` landing in their original columns
every time. **The springback pass has still never been solved in LS-DYNA**, so the 0.5 s default is
a starting point, not a validated value.

**Step 1's thickness is locale-safe too (2026-09-17).** It is read as a number rather than as the
field's raw text, takes `1.5` or `1,5`, and reaches `T1` with a period. That field is where `MST`
comes from: `CreateContacts._master_thickness` reads it with `float()`, so a comma used to stop
step 4 with "Blank has no thickness" — two steps after the value was typed, pointing the student at
a field they had filled in.

**Steps 2, 5 and 6 read their numbers the same way (2026-09-17).** Writing those tests turned up two
more faults in step 5: a stroke of exactly 1 ms made the velocity a division by zero, and a zero
distance was accepted as a punch that never moves. Step 6 refuses a zero force but allows a negative
one on purpose — the sign chooses which way along the DOF the blankholder pushes, which a die-side
blankholder needs.

**Deployed 2026-09-17 16:12** with `install.ps1 -Backup`, which hash-verified every file afterwards;
backups are at `.bak-20260917-161219`. The repo and `~/.BETA/.../3D-teknik/` match again. **None of
the 2026-09-17 batch has been exercised in ANSA yet** — it is checked offline only — and the
springback pass has still never been solved in LS-DYNA.

**Tested by the user on 2026-09-17, after that push:** steps 1, 2, 5, 6 and the springback export
all work, commas included. One thing came back — a refusal printed only to the console is invisible
to a student — so every blocking refusal now shows a dialog too, and step 7, whose missing clamp
force or missing motion does **not** block the export, **asks whether to export anyway** (the
user's choice of the three options put to them, 2026-09-17). **Both deployed 2026-09-17 16:40** with
`install.ps1 -Backup`, hash-verified, backups at `.bak-20260917-164027`; the repo and
`~/.BETA/.../3D-teknik/` match. **Tested by the user the same day: both work**, the export
confirmation included.

**Parts joined at step 2 — fixed 2026-12-02, tested by the user in ANSA the same day: it works.**
Reported by the user on Uppgift_2: after step 2 the blank shared nodes with the die along one edge
and at its corner. The cause was the bare `base.Topo()` that opened step 2. It joins CONS lying
within ANSA's 0.2 mm matching distance **across parts too**, and Uppgift_2's die flange lies 0.15 mm
under the blank (measured from the STEP files). Meshing one part at a time with the rest hidden
cannot help, and step 2 already meshes that way. Step 2 now releases any CONS or hot point two
parts share, runs `Topo` within each part only, and checks again
(`FixGeoAndMesh._keep_parts_apart`). **The first model's 2026-08-27 export has the blank sharing 34
nodes with the blankholder**, so run 14 very likely carried the same join. Details in
`docs/test-log.md`, "Parts joined by topology at step 2". **Deployed 2026-12-02 18:39** with
`install.ps1 -Backup`, hash-verified, backups at `.bak-20261202-183942`; the repo and
`~/.BETA/.../3D-teknik/` match, and `FixGeoAndMesh.py` was the only script that changed.
**Tested by the user on Uppgift_2 the same day: "that solved it".** Committed and pushed to `main`
2026-12-02, so students get it by running `install.bat` again — nothing about the installer had to
change, since it fetches `main` afresh on every run.

**Step 2 dialog simplified — built 2026-12-02, checked offline, not yet run in ANSA.** At the
user's request (students were confused by the estimates and the warning): no Lecture / Standard /
Custom drop-down and no readout. Three always-editable fields — blank size, `MAXLVL`, `DT2MS` —
open on the values saved on the model, or Standard's; a **Lecture** button and a **Reset** button
(back to Standard) only fill them in. The name recorded on the blank is worked out from the values
(`FixGeoAndMesh._level_name`): Standard or Lecture when they match exactly, otherwise Custom, so
step 7 and the four attributes are unchanged. `MAXLVL` now offers 1–5, the first labelled
"1 (no refinement)" because that is what 1 means (R16 Vol I: 1 shell per original shell). **The
deck limits the new levels:** `ADPSIZE = 1.0` stops refinement at about 0.5–1 mm whatever `MAXLVL`
allows, so 4 and 5 mainly help from a coarse blank — `docs/open-decisions.md` item 8, not changed,
a decision for the user. No run has used `MAXLVL` 1, 4 or 5. Details in `docs/test-log.md`, "Step 2
dialog: three fields and two buttons". **Deployed 2026-12-02 23:26** with `install.ps1 -Backup`
(ANSA and META closed first), hash-verified, backups at `.bak-20261202-232651`; the repo and
`~/.BETA/.../3D-teknik/` match, and `FixGeoAndMesh.py` was the only script that changed. **Not yet
tried in ANSA.** Committed and pushed to `main` 2026-12-02 at the user's request, so a student's
next `install.bat` installs it. The blank size limits (1–8 mm) were discussed the same day and kept
as they are.

~~**Ready for a session to pick up: recalibrate the step 2 added-mass estimate.**~~ **Done 2026-09-14**,
to the brief in `docs/open-decisions.md` item 7. What remains from it is the optional LS-DYNA test
that would explain the factor of two, and the runtime estimate's own calibration — both listed
there under "Not part of this change". Since 2026-12-02 neither blocks anything: the estimate is no
longer shown.

### Open and unresolved

- **Earlier runs may have had the blank fastened to a tool.** Every model set up before 2026-12-02
  went through a step 2 that joins parts lying within 0.2 mm of each other. The first model's
  2026-08-27 export shares 34 nodes between blank and blankholder (counted). Run 14's model is gone,
  so whether the reference run carried the join, and what it did to the result, is inferred, not
  measured. Re-running today's step 2 on an old model releases the joins by design; the user's test
  of the fix (2026-12-02, "that solved it") did not say whether that path was among what was checked.
- **`glstat`'s added-mass percentage includes the rigid tools**, whose mass is only their area times
  a nominal 1.0 mm. Per blank mass, run 14 carried 1.2x and run 15 43x. Read added mass as `glstat`'s
  absolute value ÷ the blank's mass in `d3hsp`; the rule of thumb in `docs/solver-settings.md` still
  needs restating on that basis.
- ~~**The step 2 dialog underestimates added mass about 3x**~~ **Fixed 2026-09-14.** The wave speed is
  now the blank's plate speed (5.37e6), `TSSFAC` is out of the threshold, and an empirical
  `ADDED_MASS_CALIBRATION = 2.0` covers the factor of two LS-DYNA adds beyond the arithmetic — which
  is measured on both models but **unexplained**; `docs/open-decisions.md` item 7 has the test that
  would settle it. Lecture now reads x13.4 and Standard x2.6, and the readout shows the blank-mass
  range as well as the finest element. **The readout was removed on 2026-12-02** at the user's
  request; the measurements stand, but nothing in the tool shows them now.
- ~~**Step 2's blankholder rule assumes the blankholder is on `punch1`'s side of the sheet.**~~
  ~~**Decided 2026-09-14 (user): no change.**~~ **Rewritten 2026-09-16 and measured on s_rail —
  fixed.** Every tool now follows one rule: its own off-plane geometry, then opposite the `die`,
  then opposite the most offset tool. s_rail's blankholder reports `sits below the blank
  (-1.00 mm)`, the same side as its die, so it places itself from its own geometry and never
  reaches the assumption that used to get it wrong. **The first model has not been re-run since the
  rewrite** (user's choice — s_rail was the awkward case); that is the one check still outstanding.
  The `ORIEN = 3` objection in open-decisions 2 was that ANSA's orientation was wrong on s_rail — it
  no longer is, though `ORIEN = 3` itself remains untested.
- **Two diagnostics meant less than the log claimed**: the recorded ke/ie values were read after the
  punch stopped, and `glstat`'s energy ratio prints 1.000000 on these models whatever the energy
  terms are. Use the blank's own KE/IE from `matsum` during the stroke.
- **Validation on a second CAD model** is in progress. Run 16 (s_rail) terminated normally at
  Lecture's time step. ~~Showing 855.8% added mass against 1685% for the first part at the same
  setting — so the second geometry adapts less aggressively.~~ **Retracted 2026-09-14:** that gap was
  the tools' mass in `glstat`'s denominator; per blank mass the two runs carried about the same
  (41x vs 43x, assuming run 16's blank was also 1.0 mm). **Standard has still not been run on
  s_rail**; judge it on added mass ÷ blank mass near 1.2, not on `glstat` near 47%.
- **Sliding interface energy goes negative** from about t = 0.066, reaching -1.6e5 against an
  internal energy of ~5.9e5. It has survived a 4x finer blank, a 4x finer tool and a different
  tool mesher, so it is not discretisation. Unexplained, not destabilising anything. Run 16 on
  s_rail showed it **positive throughout**, so it is specific to the first geometry.
- **Four solver settings** in `docs/open-decisions.md` have never been tested, two of them
  (`ORIENT`, `ORIEN`) load-bearing for tool orientation.
- **Scaffolding cleanup**: the switchable constants in `CreateContacts.py` are settled values
  now and were agreed to be hard-coded once the springback half is proven.
- **The ANSA version is hard-coded in about fifteen places** — `ANSA_TRANSL.py` once per
  button, the `SCRIPT_DIR` line in every script under `Ansa/3D-teknik/`, and both `.ses`
  triggers. The student installer assumes **25.1.1** as well. On any other version the install
  reports success and then every button fails at run time, which is the worst way for it to
  break. Raised by the user 2026-09-14 when the installer was written, on the basis that the
  class is on 25.1.1 for now: worth removing the hard-coding before this reaches a group with
  mixed installations.
- **The student installer always pulls `main`.** Whatever is pushed is live to the class at once
  — useful for fixing something mid-lab, bad for pushing half-finished work during one. Worth
  pointing `download.ps1` at a tag or a GitHub release instead and moving it deliberately when a
  version is ready; the URL is one variable at the top of that script. Raised 2026-09-14, to be
  picked up later. Also note `raw.githubusercontent.com` caches for roughly five minutes, so a
  student re-running straight after a push can still fetch the previous `download.ps1`.
- **`install.ps1` overlays, it does not replace.** Measured 2026-09-14: changed files are
  overwritten and new files are added, but anything deleted or renamed in the repo stays behind in
  the student's `3D-teknik` folder permanently. Mostly inert, because scripts are loaded by exact
  filename — the case that would bite is a renamed `.ansa_mpar` sitting next to its replacement.
  Clearing the destination before copying would fix it, at the cost of the folder no longer being
  safe to keep anything else in.
- **The repo's `Ansa/ANSA.xml` carries ANSA's recent-files list from this machine** — 22 entries
  from August 2025, into Dropbox, `KallesDyna` and other folders here (counted 2026-12-02). ANSA
  rewrites `ANSA.xml` on closing, so every install puts that 2025 list back over the user's current
  one, and every student install shows them paths that do not exist on their machine. Harmless, but
  worth stripping the `recent_file` entries from the repo copy. Not changed.

### What has NOT been touched

The META post-processing half of the pipeline. The springback half has had four changes, **none of
them run in LS-DYNA**: three on 2026-09-11 — it copies `implicit-main.k` beside the exported model
and points its `*INCLUDE` at it, it imports materials without a file browser, and its export dialog
asks for a folder instead of deriving one from the database — and one on 2026-09-17, where that
dialog also asks for the springback end time and writes it into the deck's `ENDTIM`. Every other
springback solver setting is untouched. Everything else above concerns the forming setup only.

## How to document your work

The project has no version control, so these documents are the only record of why anything is the
way it is. Several settings here look arbitrary and are not; several obvious-looking changes have
already been tried and failed.

**Where things go:**

| File | Contents |
|---|---|
| `CLAUDE.md` | How the project works, and the "Where the project is right now" section above. Durable facts. |
| `docs/test-log.md` | Every run and meshing iteration, with settings and outcome. Also the change history for reverting. |
| `docs/solver-settings.md` | What each `*CONTROL_*` and contact field does, quoting the LS-DYNA manual. |
| `docs/open-decisions.md` | Settings that look wrong but have not been changed, with a recommendation. |

**Rules:**

1. **Log the attempt before the result.** Add the row when starting a run, not after. The point
   is to know afterwards which combination produced which outcome.
2. **Record failures and keep them.** Most of the value in `test-log.md` is what did not work.
   Deleting a failed attempt means someone repeats it.
3. **Retract wrong conclusions explicitly** rather than editing them away. Several entries are
   marked as superseded and say what replaced them. "ANSA's STL mesher produces zero elements"
   stood for two weeks and was wrong; it is left in place with the correction attached, because
   the reasoning that produced it is instructive.
4. **State what is measured and what is inferred.** If a number came from an output file, say so.
   If it is reasoning, say that instead. Inference has been wrong here repeatedly.
5. **Record the why, not just the what.** `MST = -(t + 0.1)` is meaningless without remark 10.
6. **Update the change history** in `docs/test-log.md` for anything that alters a setting —
   field address, old value, new value, reason. There is no other way to revert.
7. **Keep "Where the project is right now" current.** A stale status section is worse than none;
   two sections of this file had drifted into contradicting each other before 2026-09-11.

## Editing here does not change what runs

This is the single most important operational fact. Every script loads its siblings from a
hard-coded absolute path, so the copies under `Ansa/3D-teknik/` are **source**, not runtime:

| Source in this repo | Deployed to (what actually runs) |
|---|---|
| `Ansa/3D-teknik/` | `~/.BETA/ANSA/version_25.1.1/3D-teknik/` |
| `Ansa/Translators/` | `~/.BETA/Translators/` |
| `Ansa/ANSA_TRANSL.py` | `<ansa_install>/ansa_v25.1.1/config/` |
| `Ansa/ANSA.xml`, `ANSA.defaults`, `launcher.txt` | `~/.BETA/ANSA/version_25.1.1/` |
| `explicit-main.k`, `implicit-main.k`, `forming_materials.k` | `~/.BETA/ANSA/version_25.1.1/3D-teknik/` |
| `Meta/3D-teknik/` | `~/.BETA/META/version_25.1.1/3D-teknik/` |
| `Meta/default/` | `~/.BETA/META/version_25.1.1/default/` |

Those three `.k` files stay at the repo root — the docs and `make_deck_variants.py` reference
them there — but they are **deployed next to the scripts**, because the scripts read them at run
time: the export steps copy a deck beside the exported model and patch it, and step 3 imports
`forming_materials.k` without asking. Editing the repo copy and not running `install.ps1` means
students keep getting the old deck.

**Use `install.ps1` - never copy by hand, and never edit the deployed copies.**

```powershell
.\install.ps1 -DryRun     # show what would happen, change nothing
.\install.ps1 -Backup     # install, keeping a timestamped copy of what it replaces
.\install.ps1             # install
```

It hash-verifies every file afterwards and fails loudly if anything did not land.
Close ANSA and META first: both rewrite `ANSA.xml` / `ANSA.defaults` on exit and
will silently undo an install done while they were open. The script warns if it
sees them running.

**Students do not run `install.ps1` themselves.** They double-click `install.bat`, which runs
`download.ps1` straight from GitHub:

```
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex (irm https://raw.githubusercontent.com/JonssonLogic/SheetMetalSim/main/download.ps1)"
```

**Do not rewrite that as `irm URL | iex`.** Measured 2026-09-14: Windows Defender classifies that
command line as `Trojan:Win32/Commando.A!ml`, kills PowerShell, and `cmd` reports the resulting
exit code 5 as "Access is denied" with no other output at all. The detection names **the command
line itself** — `CmdLine:_...powershell.exe ... -Command irm <url> | iex` — not anything that was
downloaded, so it fires before a single byte is fetched. `iex (irm URL)` does identical work and
is not flagged. It is a machine-learning heuristic (`!ml`), so it could catch the wrapped form
too one day: if students start seeing "Access is denied" again, read the Defender operational log
before changing anything else. Three days of "it needs administrator rights" went into finding
this, and elevation had nothing to do with it.

`download.ps1` downloads the current `main` as a zip, unpacks it to `%TEMP%`, runs
`install.ps1` from there, and deletes the temporary folder. Two consequences worth keeping in
mind:

- **Students get what is committed and pushed, not the working tree.** A fix that is not
  pushed does not reach them, however many times they re-run the installer.
- **`download.ps1` takes no parameters**, because `iex` cannot pass any. Anyone who needs
  `-DryRun`, `-Backup` or `-AnsaInstall` runs `install.ps1` from a clone instead.

It needs no administrator rights: everything lands under the user's own profile.

`ANSA_TRANSL.py` goes to the install's `config/` folder, **not** `scripts/` -
despite what the comment at the top of that file says.

`version_25.1.1` is hard-coded in ~15 places (`ANSA_TRANSL.py` once per button,
`FixGeoAndMesh.py`, both `.ses` triggers). An ANSA upgrade silently breaks every button.

## The part-name contract

`SetPropertyName.py` constrains part names to a fixed list of *functions*, and that list is the de
facto API between every script in the project:

```python
PART_FUNCTIONS = ["blank", "die", "blankholder", "punch"]
```

**One imported file is one part.** Since 2026-09-16 step 1 sets ANSA's translator to put a whole
file in one property before importing and restores the previous settings afterwards, so a STEP or
IGES file holding several bodies no longer arrives as several rigid parts — which used to mean
several contacts and a clamp force on only one of them. If several properties appear anyway, they
are merged with `base.ReplaceProperty` and the emptied ones deleted.

**`blank` and `die` are unique; `blankholder` and `punch` are numbered** as they are imported —
`blankholder1`, `punch2`. Step 1 assigns the number itself, continuing past the highest already in
the model, and refuses a second `blank` or `die` rather than creating two parts with one name. A
plain `blankholder` from a model set up before the numbering still matches everywhere.

Downstream code matches these with `^<function>\d*$`, never a substring test — `"blank"` is the
start of `"blankholder"`, so a substring test would catch every blankholder too:

- `"blank"` — matched **exactly**, everywhere, and that is what keeps it distinct from the
  blankholders. It is the contact slave, the springback set, the only part with `ADPOPT=1` adaptive
  remeshing, the only part whose thickness the student is asked for, and the reference the tool
  normals are aimed at.
- `blankholder\d*` — `CreateClampForce.py` lists every one of them in a drop-down and puts one
  clamp force on the selected part. It reads `CON1` off *that part's* `*MAT_RIGID` to work out
  which translational DOF is free (4 → Z, 5 → X, 6 → Y) and pre-selects that direction, re-read on
  every change of selection because each blankholder carries its own material. So
  `forming_materials.k`'s `RIGID_STEEL_47_z-free` family is load-bearing, not just descriptive
  naming. The force is the **total for that part** — nothing splits it between blankholders.
- `punch\d*` — the only parts `CreatePrescribedMotion.py` offers. A blankholder is held by its
  clamp force, not by a motion, and the die never moves.
- `"die"` — never moves, and is step 2's reference for any tool lying in the blank plane.
- Everything that is not `blank` is treated as a **tool** (rigid, STL-meshed, contact master).

Two rigid parts are not tied together in LS-DYNA, so **every blankholder needs its own clamp force
and every punch its own motion**. Step 7 lists any that are missing and **asks whether to export
anyway** — "Export anyway" writes the files, "Cancel export" writes nothing and closes the dialog.
It asks rather than refusing because a half-built model is a legitimate thing to export and look
at, and asks rather than printing because neither omission is something LS-DYNA complains about:
the run terminates normally and is quietly wrong. If the question cannot be put at all, the export
goes ahead rather than being blocked by a dialog nobody can answer.

Renaming a part in the dialog without updating the consumers breaks them silently.

## Two-deck architecture: where solver behaviour lives

ANSA is configured **not** to emit `*CONTROL_*` cards (`Ls-Dyna Output All CONTROL Keywords =
false` in `ANSA.defaults`). So the model and the solver settings are split:

- `Ansa/3D-teknik/OutputToLSDyna.py` exports **only the model** — parts, mesh, materials,
  contacts, loads.
- `explicit-main.k` / `implicit-main.k` are **hand-maintained master decks** at the repo root.
  They hold every `*CONTROL_*`, `*DATABASE_*`, and `*INTERFACE_SPRINGBACK_LSDYNA` card and pull
  the model in with `*INCLUDE model.k`.

Consequence: **model setup changes go in the Python; solver behaviour changes go in the `.k`
decks.** They are edited by completely different means and neither knows about the other.

**Since 2026-09-11 the two are joined at export.** The master decks are now *templates*: step 7
copies `explicit-main.k` beside the exported model and patches six things into it — `DT2MS` and
`MAXLVL` from the solve level chosen in step 2, `ENDTIM` from the punch motion curves, `ADPFREQ`
scaled with `ENDTIM`, the `*TITLE`, and the `*INCLUDE` filename. Springback step 3 does the same
with `implicit-main.k`, patching the `*INCLUDE` and `ENDTIM` — the springback end time, which its
own dialog asks for and defaults to 0.5 s.

The `*TITLE` carries the level's values as well as its name —
`EXPLICIT_SHEET_METAL_FORMING_CUSTOM_BLANK2.25_MAXLVL3_DT2MS-5.0E-7` — so two Custom runs, or a
preset that has since been redefined, stay distinguishable in `glstat`, `d3hsp` and `messag`. It
is capped at 80 characters, the width of the card (R16 Vol I, 45-1).

So: **edit the repo template for anything that is the same on every run; the six generated fields
are overwritten at export and editing them in the template achieves nothing.** The generated deck
in the run folder is disposable — any existing copy is deleted (read-only attribute cleared first)
and rewritten on every export. A deck still open in an editor or in LS-DYNA cannot be replaced and
is reported as such; writing over the master template is refused outright.

`OutputToLSDyna.py` addresses fields by **name**, not by line number: it finds the card, walks its
`$` header comments, and works out which 10-character column the field sits in. Inserting a card
above no longer shifts every address. `make_deck_variants.py` still uses (line, field) addressing
and is unchanged — it is the A/B experiment tool, not part of the student path.

The decks use fixed 10-character right-justified fields. Verify an edit by column, not by eye:

```bash
awk 'NR==34{printf "[%s] len=%d\n", substr($0,1,10), length($0)}' explicit-main.k
```

See `docs/` for what the individual solver settings do and which ones interact with the contacts.

**Deck variants for A/B testing.** `make_deck_variants.py` generates
`explicit-main_<suffix>.k` from the base deck, each with its own `*TITLE` so the output files
say which deck produced them. Every run goes in `docs/test-log.md` — a run is defined by *two*
halves, the exported model (contact type and `MST`, from the constants at the top of
`CreateContacts.py`) and the deck (`*CONTROL_*`), so recording only one of them is not enough
to reproduce a result.

**The LS-DYNA R16 manuals are in `local/LS-Dyna_manuals/`** as both PDF and converted Markdown —
**on this machine only. `local/` is gitignored, so nothing under it is in the repository** (moved
there 2026-09-14: the manuals were 73 MB of 76 MB, and the student installer downloads the whole
repository as a zip). `local/` is the place for anything else that should stay on one machine. A fresh
clone will not have them, so copy the folder across if a session needs to search them. The
Markdown is searchable and accurate, but PDF artifacts matter: words are hyphenated across line
breaks, spacing is doubled, and tables are flattened — so grep for a distinctive phrase rather
than a field name, and expect `SST`/`MST` to appear as **`SAST`/`SBST`** (R16 renamed
slave/master to SURFA/SURFB).

## The ANSA API is visibility-driven

Non-obvious and easy to get wrong. Several `ansa.mesh` / `ansa.base` functions take **no entity
argument at all** and silently act on whatever is currently visible:

- `mesh.Reconstruct()`, `mesh.FixQuality()`, `base.PerformGeomOrientation()`
- `base.InvertGeomOrientation()`

Scoping them means calling `base.Or(entities)` to isolate first, then `base.All()` to restore.
`FixGeoAndMesh.py` does this in a `try/finally` — that is what keeps `FixQuality` from wrecking
the tools' STL mesh. If you add code near these calls, check what is visible.

**Visibility decides which faces get meshed, never which nodes they share — topology does.** A
CONS shared by two faces carries one row of nodes for both, and a shared hot point one node, so two
parts whose geometry is joined share nodes however the meshing is scoped. And **`base.Topo()` joins
across parts unless told not to**: `paste_different_pids` defaults to `True`, so a bare `Topo()`
pastes any two CONS within the matching distance (`ctolerance = 0.2` in `ANSA.defaults`), whichever
parts they belong to. That fastened Uppgift_2's blank to its die, which lies 0.15 mm under it
(2026-12-02). Step 2 now releases anything two parts share and calls
`Topo(cons="all", paste_different_pids=False)`; see `FixGeoAndMesh._keep_parts_apart`. Hot points
are collected as `"HOT POINT"`, with a space, as in ANSA's own docs.

**Entity keywords are deck-specific, and a wrong one returns nothing rather than failing.**
`base.CollectEntities(constants.LSDYNA, part, "SHELL", True)` returns an empty list for every part
in the LS-DYNA deck, meshed or not — the name there is **`ELEMENT_SHELL`**, and `"__ELEMENTS__"` is
the deck-agnostic alternative. Measured 2026-09-16, after the tool mesh report had spent its whole
existence claiming "got NO mesh" on correctly meshed tools. This is the same shape of trap as the
traversal flags in `CreateClampForce._material_of`: an empty result reads as "none exist", never as
"you asked the wrong way".

**`guitk.BCLineEditGetDouble` returns a sentinel, not a number, when the field will not parse.**
It hands back `guitk.constants.blank` for an empty or invalid field, so comparing its result with 0
tests nothing — check for the sentinel explicitly. This matters here beyond bad typing: the class
runs on Swedish Windows, where the decimal separator is a comma. ANSA's own docs say nothing about
it, but **measured by the user on 2026-09-17: a comma is typeable in these fields and works end to
end.** Which half handles it — ANSA's own parse or the text fallback below — was not separated out,
and need not be as long as both stay. `_typed_number()`, in both
`SetPropertyName.py` and `OutputSpringbackToLSDyna.py`, therefore falls back to re-reading the raw
text with a comma as a decimal point. Step 1 also writes the thickness back to `T1` **formatted**
rather than as the field's raw text, because `CreateContacts._master_thickness` reads that field
with `float()`, which a comma breaks. Deck output is locale-proof either way: Python's `%`
formatting always writes a period, whatever the machine's locale says. **Every dialog that takes a
number now reads it through `_typed_number`** — steps 1, 2, 5, 6 and the springback export, one
copy per script as the standalone-script convention requires. Keep the copies identical; the
offline test drives all five at once so drift shows up immediately. Step 2's copy mattered most
while its blank size was read on every keystroke to refresh the readout; since 2026-12-02 it is read
only when OK is pressed, but `None` still cannot be compared with the size limits.

**Several `base.Check*` functions return `None` for the GOOD outcome.** `CheckAndFixGeometry`
returns `None` when it finds nothing wrong and a dict of failures when it does; `CheckIntersections`
returns `None` when it finds no intersections and a list when it does. Both were read backwards in
`FixGeoAndMesh.py` until 2026-09-16, so a clean model reported `[ERROR]` and a model with real
intersections would have reported `[OK]`. Check the return contract before wiring one of these to a
message a student will act on.

The full stub API with docstrings is on this machine and is the authoritative reference:

```
<ansa_install>/docs/extending/python_api/html/_downloads/autocomplete/py_dev/pydev_ansa/ansa/*.py
```

LS-DYNA's own keyword manual text, keyed by card and field, is also shipped:

```
<ansa_install>/config/ANSA_CARDS_HELP/CARDS_HELP     # "K CARDNAME" then "F FIELD" then "+ text"
```

where `<ansa_install>` is `C:/Users/CV/AppData/Local/Apps/BETA_CAE_Systems/ansa_v25.1.1`.

## Meshing: the blank and the tools are meshed differently

`FixGeoAndMesh.py` runs two passes with two parameter files, selected by `TOOLS_MPAR` and
`BLANK_MPAR`:

- **Tools** (rigid) — `tools_stl.ansa_mpar`. STL, graded by chordal deviation across the whole
  surface, so it needs no feature recognition and no radius or angle thresholds. The file is
  ANSA's own GUI output with **one** value changed: `stl_max_length = 8.` instead of `0.`.
  ANSA's `0.` means no upper limit, which left 70 mm slivers on the flats and crashed LS-DYNA's
  contact bucket sort. `Reconstruct`/`FixQuality` are deliberately **not** run on the tools —
  moving nodes to satisfy quality criteria is what pulls a mesh off the radii.
- **Blank** — `mesh_feature_parameters.ansa_mpar`, General, mixed quads. It needs quads for the
  `ELFORM 16` shells and the `ADPOPT=1` adaptive remeshing. **The element size comes from the
  solve level, not from the file**: `FixGeoAndMesh` calls
  `mesh.SetMeshParamTargetLength("absolute", L)` after `ReadMeshParams` — 2 mm by default
  (Standard), 4 mm after the Lecture button, anything from 1 to 8 mm typed into the field. The
  `target_element_length = 2` in the file is only what you get if that call fails. Order matters: `ReadMeshParams` would put the file's
  value straight back, so the override has to come after it.

  The bounds are ANSA's own: `explicit.ansa_qual` rejects shells under 0.35 mm and over 10 mm, and
  `FixQuality` enforces both on the blank.

`tools_fine.ansa_mpar` is kept as a fallback: General at 2 mm with 4 element rows forced across
every fillet under 8 mm radius. It works, but depends on fillet recognition — a curved face that
is not recognised gets no refinement. Switching is one line in `TOOLS_MPAR`.

Both files set `orientation_definition = Fix` and `existing_mesh_treatment = Erase`. Do not
change either.

**Never hand-write `.ansa_mpar` values.** `rows_option = specific` appears in no shipped ANSA
file, and guessing `number` by analogy caused a syntax error that silently dropped everything
after that line. Set the value in ANSA's GUI, save the params, and copy what ANSA wrote.

## The CAD carries no thickness offset — the contact does

Die, blankholder and punch are built on the same surfaces as the blank, with no offsets: at full
stroke the punch coincides with the die exactly. Nothing in the geometry leaves room for the
sheet, so the contact has to create it. `MST` does that, and it is not optional — without it the
tools sit inside the sheet from t = 0.

`v2025` builds its CAD with the offsets baked in, which is why that setup needs no `MST` at all.
Do not carry "the old one had no MST" across — the two compensate in different places.

**`MST` must be NEGATIVE.** LS-DYNA R16 Vol I, `*CONTACT` General Remarks, remark 10: for
FORMING contacts the tooling-side thickness is *ignored*, and a negative `MST` offsets the tool
away from the blank by `|MST|/2` in the direction opposite its normal. **A positive value does
nothing at all** — two runs at `+1.6` and `+0.1` gave identical 3.9 MN contact forces at t=0
because neither applied any offset. Magnitude is blank thickness + 0.1, computed from the
blank's `T1` in `CreateContacts._master_thickness()`.

Because the offset direction is "opposite the SURFB normal", it depends on the tool normals step
2 sets. A tool oriented the wrong way is offset *into* the sheet.

## Shell normals are load-bearing

`*CONTACT_FORMING_*` is one-way and orientation-sensitive: a tool's normal must point **at the
blank**, or it projects its contact surface to the wrong side and the tools pass through the
sheet.

**In ANSA the yellow side is the side opposite the normal.** A correctly oriented tool therefore
shows its *grey* side to the blank. This cost a debugging round on 2026-08-27 — the blankholder
rule is stated in terms of yellow, so it inverts when translated to a normal direction.

`base.AutoCalculateOrientation()` only makes a part *self-consistent* — it does not aim it
anywhere, and it must be re-run **after** `CheckAndFixGeometry`, which rebuilds geometry and can
re-invert faces. Aiming is done by `FixGeoAndMesh.orient_tools_towards_blank()`, which votes face
normals against the blank's **plane normal** — not its centroid, because tool and blank surfaces
are often coincident and centroid vectors then collapse to noise.

**One rule for every tool, since 2026-09-16**, tried in this order:

1. **Its own off-plane geometry** — furthest face centroid more than `COINCIDENT_TOL` (0.001 mm)
   from the blank plane. A blankholder with any depth or draw radius places itself here.
2. **Opposite the `die`**, for a tool lying entirely in the blank plane. The die is the reference
   because there is exactly one of it, it never moves, and its cavity walls put it clearly off the
   plane.
3. **Opposite the most clearly offset tool**, when there is no die.
4. Otherwise an error telling the student to orient it by hand.

~~The blankholder is a special case: its yellow side is aimed at `punch1`.~~ **Replaced
2026-09-16.** That rule assumed the blankholder sits on the punch's side, which holds on the first
model but not on s_rail, where it is on the die side and the rule aimed its normal away from the
blank (found 2026-09-14; LS-DYNA appears to have reoriented it, so run 18 was unaffected). Rule 1
decides s_rail from its own geometry instead, and the rewrite also drops the dependency on a part
named exactly `punch1`, which no longer exists now that punches are numbered. **Measured on s_rail
2026-09-16:** its blankholder reports `sits below the blank (-1.00 mm)` — the same side as its die —
and comes out correctly oriented, which is precisely the case the old rule got wrong. The first
model has not been re-run since the rewrite; step 2 prints which rule placed each tool, so reading
that output is the whole check. Read open-decisions 2 before touching `ORIEN`. Step 2 is the
**only** place orientation is set or checked. `CreateContacts.py` deliberately does not re-check it: contacts are part based
(`SSTYP`/`MSTYP` = `"3: Part id"`), so the cards reference parts rather than elements and need
neither a mesh nor correct normals to be created. An earlier version gated on it, which
duplicated these rules in a second file and blocked models that were fine.

Students never see normals: `show_shellnormal = false` in `ANSA.defaults`.

## Workflow

Buttons are declared with `@ansa.session.defbutton(group, label, tooltip)` in `ANSA_TRANSL.py`,
one group per phase. Ordering is enforced **only** by the number in the label — nothing stops a
student clicking 4 before 2. Each handler re-imports its script via `ansa.ImportCode` on every
click, so a redeployed script takes effect without restarting ANSA.

```
ANSA "Sheet metal forming"          1 Open parts → 2 Fix, mesh and check → 3 Import materials
                                  → 4 Create contacts → 5 Punch motion → 6 Clamp force
                                  → 7 Output .k-file
        ↓ model.k  +  explicit-main.k
LS-DYNA (explicit)  →  dynain
        ↓
ANSA "Spring back"                  1 Import forming results → 2 Import materials → 3 Output .k
        ↓ model.k  +  implicit-main.k
LS-DYNA (implicit)  →  dynain
        ↓
ANSA "Deformed shape"               1 Import springback shape
META                                MetaFormingTrigger.ses / MetaSpringbackTrigger.ses
```

`SET_SPRINGBACK` (SID 1) is created twice — once in `CreateContacts.py` for the forming pass and
again in `OpenDynaIn.py` for the springback pass. `*INTERFACE_SPRINGBACK_LSDYNA` in
`explicit-main.k` consumes `PSID = 1`.

`forming_materials.k` is imported by button 3 straight from the deployed script folder — since
2026-09-11 there is no file browser and nothing for the student to pick. Edit the repo copy and
run `install.ps1`.

Both export buttons ask **where** to export — a Folder field with a Browse button, defaulting to
the database's own folder when there is one. Until 2026-09-11 the folder was derived from
`base.DataBaseName()` and only displayed, which meant exporting required the model to have been
saved first. It does not any more. Never reintroduce a dependency on the database being saved:
students open CAD, set up, and export, and saving is their choice, not a step.

Buttons 2 and 7 are the two halves of one decision: **2 chooses the solve level, 7 writes it into
the deck.** The level travels between them as four user-defined attributes on the `blank` — level
name, blank size, `MAXLVL` and `DT2MS` — so it lives inside the model and needs no file and no
save. It survives saving, closing and reopening (confirmed by the user in ANSA, 2026-09-14). If
step 2 never ran, step 7 says so and falls back to Standard rather than guessing.

**Step 2's dialog has no level selector** (since 2026-12-02). Its three fields — blank size,
`MAXLVL`, `DT2MS` — are always editable. A **Lecture** button fills in Lecture's values and a
**Reset** button Standard's, and neither locks anything: what the fields hold at OK is what is used.
The level **name** stored with them is worked out from the values by `_level_name`: Standard or
Lecture when they match that level exactly, otherwise Custom. So step 7's dialog and `*TITLE` still
name the presets, and pressing Lecture and then changing one field gives Custom.

**Step 2 reopens on what is saved.** Its dialog reads the three values back and starts there, so
returning to step 2 does not quietly reset a model to Standard — Reset does that, on purpose; with
nothing saved it starts on Standard. Only the values are restored, never the name, so a model set up
as a preset that has since been redefined shows its original values and is recorded as Custom on
OK. A model set up before the blank size was carried keeps its values; if it was Custom, the blank
field opens at 2.0 mm and the console says so.

**The key is not the name you create the attribute with.** It is the attribute's `Full Name`,
`User/<group>/<name>` — the bare name returns `'Field not found!'`. Always pass
`debug=constants.REPORT_ALL` to `SetEntityCardValues` and check the returned code: it is 0 on
success, and if one field errors none of the others are set. Ignoring that return value is what
made this fail silently twice. See `docs/test-log.md`, "A user-defined attribute is not addressed
by the name you create it with".

## Conventions

- Console feedback uses `[OK]` / `[ERROR]` prefixes. Keep it — it is the record of what happened,
  and several scripts have no other failure signal.
- **Anything that refuses a student's action also puts up a dialog**, via each script's own
  `_message()` (2026-09-17, at the user's request: *"otherwise the students will not see it"*).
  Students do not watch the console, so a console-only refusal reads as the button doing nothing.
  The dialog is always **in addition to** the console line, never instead of it, and `_message()`
  swallows its own failures so a missing GUI cannot turn a refusal into a traceback. Live feedback
  that is not a refusal stays in the dialog itself. (Step 2's readout was the example until it was
  removed on 2026-12-02.)
- **A problem that does not block, but would produce a quietly wrong run, asks instead of telling.**
  Step 7's `_confirm_export()` is the only one: it lists the parts nothing drives and offers
  "Export anyway" / "Cancel export". Reserve this shape for cases where the student genuinely has
  to choose — a dialog people learn to click through is worth less than the console line it
  replaced.
- Indentation is inconsistent across files: `CreateContacts.py`, `SetPropertyName.py`,
  `CreateClampForce.py` use **tabs**; `FixGeoAndMesh.py` uses **4 spaces**. Match the file you are
  editing rather than normalising it.
- Scripts are standalone — no shared module, no imports between them. Small duplication is
  preferred over introducing a shared import, because each is loaded independently by
  `ansa.ImportCode`.

## Checking work without ANSA

There is no test runner. What you can do offline:

```bash
# Syntax-check a script (the ansa module is unavailable outside ANSA, so parse rather than import)
python -c "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read())" Ansa/3D-teknik/CreateContacts.py

# Confirm a keyword field by column position in a deck
grep -n -A2 'CONTROL_CONTACT' explicit-main.k
```

**Stub the `ansa` package to run the pure logic.** Much of what was added on 2026-09-11 — the deck
field addressing in `OutputToLSDyna.py`, the runtime and added-mass estimates in
`FixGeoAndMesh.py` — is ordinary Python that never touches ANSA. Put a throwaway `ansa/` package
on `sys.path` with `base.py`, `guitk.py`, `mesh.py` and `constants.py` whose functions return
harmless defaults, and the real module imports and runs. That is how the field walk was checked
against the actual `explicit-main.k` (`ENDTIM`, `DT2MS`, `TSSFAC`, `ADPFREQ`, `MAXLVL`, `ADPENE`,
`ORIEN`, `SHLEDG` all resolved to the right line and column) and how the estimator was confirmed
to reproduce run 14 and run 15. (The estimator was removed on 2026-12-02. The 2026-12-02 dialog was
checked the same way, button presses included: a recording `guitk` stub that keeps widgets as plain
objects is enough to open the real dialog, press its buttons and call its OK handler.)

Keep the stubs outside the project folder — they are a debugging aid, not part of the tool.

## Known-good configuration

A full forming run terminated normally on 2026-09-02 with zero errors or warnings — the first
one that did. `docs/test-log.md` records the exact settings under "First working configuration",
along with the ten runs it took to get there and what each one ruled out.

Two things that took the longest to find, both worth knowing before changing anything:

- **`MST` must be negative.** `*CONTACT` General Remarks, remark 10: for FORMING contacts the
  tooling-side thickness is *ignored*, and a **negative** `MST` offsets the tool away from the
  blank by `|MST|/2` along the direction opposite its normal. A positive value does nothing at
  all. This is what compensates for CAD that carries no thickness offsets.
- **Sharp tool corners cannot be meshed around.** Refining the blank made the dimpling *worse*,
  not better — the signature of a geometric singularity. Fillets on the punch fixed it.

## Working agreement (agreed 2026-08-31)

**Make changes in this project folder only.** Do not run `install.ps1`, and do not write to
`C:/Users/CV/Desktop/Forming_test/` or any other run directory, without asking first. State what
changed and wait. The user pushes when they are ready.

**Do not add code to make experimentation easier.** Only changes that belong in the finished tool.
Switches, knobs and diagnostic helpers added for a debugging session are scaffolding, not design —
if one is genuinely needed to make progress, say so and get agreement rather than slipping it in.

The exception currently in force: `CONTACT_TYPE` / `USE_MST` / `TOOL_CLEARANCE` / `FRICTION` in `CreateContacts.py`
and `_clear_previous()` stay **only until a configuration runs cleanly in LS-DYNA**. Then they are
stripped in one pass and the winning values hard-coded with a comment saying why.

`v2025/` is read-only. See below.

## `../v2025/` is the reference baseline - never edit it

The sibling `v2025/` folder is the setup that ran acceptably in LS-DYNA. It is the control
against which every change here is judged, so treat it as **read-only**: never edit, deploy,
or regenerate anything in it. `docs/test-log.md` carries a table of every difference between
the two trees.

It holds no `.k` decks - those came from `C:\Users\CV\KallesDyna\` and only entered this
project on 2026-08-21, so the deck baseline is that original, not anything in `v2025`.

`v2025/` next to this folder is the previous snapshot — it was byte-identical to `v2026/` until
the 2026-08-21 contact and meshing changes, so `diff -rq ../v2025 .` is a usable stand-in for
"what changed since last year". `AnsaMeta automation.zip` is a zipped snapshot of the older tree.
