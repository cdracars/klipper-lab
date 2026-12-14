# Klipper Lab: product and engineering spec

## Goal
Use locally supplied evidence to explore what a Klipper pattern does, how it
fits a printer, and what happens when a sensor fails. Experiments run offline
with a virtual printer.

## Phase 1: Python CLI, standard library
The simulated filament-change test is the implemented starter. Mining and
draft construction are planned.

1. **Mine** a user-supplied, read-only [versioned JSON export](docs/source-export.md). Inspect bounded config snapshots as inert text, never evaluate templates or follow includes outside the snapshot. Preserve upstream URL, revision, path, line, license and source identity. Deduplicate fork/mirror families before counting; group equivalent macro roles but show raw names and denominators. Start with print-start and filament change. Distinguish common conventions, interesting tricks and recommendations; frequency does not imply quality. Mark unknown provenance/license, don't redistribute unknown-license configs, and record unsupported syntax instead of silently skipping it.
2. **Construct** a draft against a selected baseline, starting with a fictional Magpie/SV08 + AFC profile. Select an evidence-backed finding, show assumptions, conflicts and a readable diff, and export a scratch draft only. Never overwrite the baseline. Keep user-edited intent and provenance together. Don't turn discovery into executable imports.
3. **Test** drafts with a deterministic virtual printer. Model toolhead position/park, homing, temperatures, lane selection, sensors, bounded retries, and explicit pause/resume conditions as support is added. Start with nominal load versus a sensor that never triggers. A failed load must not be reported as successful. Don't trust a model response or a UI animation as a test assertion. Unknown instructions must not count as passing. Start with trusted typed fixture operations, not arbitrary Klipper/Jinja execution.

## Core contract
Keep engine functions independent of CLI I/O. Versioned JSON events contain scenario/profile IDs in the report and ordered steps with event type, state snapshot and reason where relevant; later attach draft source-line references. Same profile, fixture and inputs yield the same sequence. Human-readable output is default; JSON for automation and replay. Disclose what was and was not simulated.

## Phase 2: web replay
After the CLI workflow and event contract stabilize, build a small static web UI. Three.js should show the toolhead parking, selected AFC lane, filament motion and where the sensor didn't trigger. A jam toggle and keyboard-accessible event timeline use the same state/events as text mode; keep an accessible text view. Start with saved trace playback, not a second simulator. Decide whether a full app is worthwhile after use. Consider Rust only after representative profiling.

## First acceptance slice
A saved nominal case finishes; a persistent sensor miss retries once, then pauses with a reason and never emits completion. Show both in text and JSON. Repeated runs must match. No networking, hardware, full firmware emulation, collision or thermal safety validation. Simulator output is not physical safety certification.
