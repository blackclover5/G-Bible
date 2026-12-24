# G-Bible — Release Notes

**Version:** 1.0.7
**Date:** 2026-12-23
**Status:** Patch release. Free, open source, MIT; no telemetry.

---

## 1.0.7

Study tools move into the Workspace. New Testament use of the Old Testament,
Concordance, Information tool, Insights, Reference Scanner, Sense Search,
Popular quotes, Notes on this verse and Search beside the Bible now open as
panes beside your Bible, with a Follow toggle so they track the verse you are
reading. A **Full Study** quickstart and a one-click **Study this passage in
panes** action set up a complete study split, and the selection card opens
study tools directly. This release also includes a full security and
correctness audit (including fixes to XML entity checking, entry-point
guards, verse navigation, search Match case and wildcards, NT Use of OT
quotation accuracy and ranking, and backup credential handling), menu
tidying, and a cleanup of dead code and generated artifacts.

The Windows desktop/EXE compatibility from v1.0.6 is retained. The currently
available packaged Windows build remains the [v1.0.6 release](https://github.com/blackclover5/G-Bible/releases/tag/v1.0.6);
this source update does not add a new Windows installer.

## 1.0.6

The packaged Windows build added a native window and installer shortcuts.
Store downloads, encrypted backups, read aloud, reset, updates and inline
BibleProject video were made to work in that build. The current downloadable
Windows executable remains the [v1.0.6 release](https://github.com/blackclover5/G-Bible/releases/tag/v1.0.6).
The Flatpak and source installs keep their existing behaviour.

## Since 1.0.1

This patch brings the keyboard-first navigation, the reorganized menus, the
single Data screen (backup, restore, sync and import), a full accessibility
pass, caption-file import for recordings, and the security hardening work.
No account, subscription or cloud service was added. See `CHANGELOG.md` for
the detailed list.

## What this release is

G-Bible is an open-source, offline-first Bible study application. It brings
Scripture, study tools, reference materials, and personal notes together in a
single, customizable workspace — no account, no subscription, no cloud
dependency required.

This is the first release labeled stable: the interface redesign, search
fixes, and Store installation work from 0.9.0/0.9.8 all carry, the Words of
Christ feature was rebuilt on the Bibles' own markup (no guessing), and
the OSIS importer no longer discards translator-added text. The full seeded
self-test passes with zero failures.

## What's new in this release

### Flatpak updates
- **About → Check for Updates now works in the Flatpak.** It checks GitHub
  releases, offers a newer version, and reports when you already have the
  latest. New source is staged into your G-Bible data folder, so the read-only
  `/app` tree is never touched; quit and reopen the app to use the new version.
- The Flatpak packaging folder is back as a build-only part of the repository,
  with the GTK About dialog following the real app version and metainfo release
  entries for 1.0.5.

### Backup and update hardening
- Hardened backup credential handling and encrypted backup operations.
- Added backup security tests and coverage for intermittent Store resources.
- Improved Gutenberg seed retries when resources are temporarily unavailable.
- Updated dependency setup and CI coverage for backup tests.

### Logs
- A red "N errors found" pill in the top-right header opens **Settings → Logs**, listing G-Bible's own errors (server, sync worker, renderer). Only the app's own faults are logged — not the browser, not extensions. Entries are capped, paths normalised, no personal data.
- Each entry can be reported as a pre-filled GitHub issue (you review and submit — nothing is sent without you pressing the button). **Clear logs** empties the list and hides the pill.

### Personal backups, the G-Bible way (.gbz)
- Sync and backup are one mechanism. **Settings → Data → Sync** holds a single artefact — `gbible-backup.gbz` — written to the target you select (this computer, WebDAV, Nextcloud) and pulled back from the same place. One button, one file, one restore.
- The `.gbz` carries notes, highlights, plans, tags, layouts, workflows, word lists, citations, reading progress, sermon material (not appearance, which stays on the device). AI settings travel; conversations, keys and usage need an explicit encrypted AI-inclusive export. A standard backup is unencrypted, so keep it like a password; sync passwords never travel.
- Restore is additive: nothing is deleted, nothing is overwritten — identical records are skipped, differing records keep yours. Restore offers three sources (this computer / WebDAV / Nextcloud) — the network ones GET the file sync wrote. Usage history is only restored onto a machine with no usage history, because usage counters cannot be summed without double counting.
- Modules are not copied by design; G-Bible tells you which ones the backup expects so the Store can reinstall them.

### Interface redesign (modern, cohesive, navigable)
- Redesigned topbar navigation with keyboard shortcuts (⌘1–⌘5) and grouped
  dropdown menus (Study tools, My study, Library, Settings)
- Consistent view headers across all 23 destination views
- Refined color palette (deep slate surfaces, indigo accent — G-Bible's own
  identity)
- Unified component system: buttons, cards, inputs, modals, badges, chips
- Softer borders, better focus states, hover elevations, responsive layout
- Sectioned context menus (Quick Actions, Word & Topic Study, Passage Research,
  Open in Study Panes, Personal Study) — selecting text is now a study entry point
- Keyboard accessibility preserved: arrow keys, Home/End, Escape to close,
  focus return on menu dismissal

### Parallel Bible reading (milestone 1)
- Translation switcher dropdown in each Bible pane — swap translations while
  keeping the same pane, tile, link set, and reading position
- No new pane is created when switching translations; link relationships are preserved

### Saved workspace restoration (milestone 2)
- Restored workspaces bring linked panes into step on load — a link set shows
  the same passage everywhere
- Named layout save/restore: save any workspace as a named layout, reopen it
  later with all open panes, translations, positions, and link sets intact
- Layout dialog lists saved layouts with pane counts, module names, and current indicator

### Search reliability (milestone 4)
- Fixed BM25 ranking bugs: corpus statistics now validated against the actual
  unit table instead of trusting stale metadata
- IDF discrimination restored (rare words score higher than common words)
- Search totals no longer truncated across pagination

### Resource installation (milestone 3)
- 15 modules installed through G-Bible's supported Store workflow:
  - Bibles: WEB, KJV (×3), BSB, German 1912
  - Commentary: Barnes (7,359 entries)
  - FactBook: Nave's Topical Bible (5,322 entries)
  - Lexicons: Abbott-Smith, Strong's Hebrew, BDB glosses
  - Dictionary: Webster 1806
  - Atlas: Jerusalem place data
  - Map: Ortelius Exodus 1624
  - Devotional: Daily Light (366 entries)

### Under the hood
- Database integrity verified: zero foreign-key violations
- Python compilation, JavaScript syntax, and database migrations all pass
- All previously reported interface changes (selection action hub, Passage /
  Exegetical guides, linked-pane sync) confirmed present in source

---

## Test results

Selftest is run each commit against a seeded install of the public-domain
library (Bibles, commentary, lexicons, a dictionary, devotional, map, and
more).

| Result | Passed | Skipped | Failed |
|--------|--------|---------|--------|
| Seeded library (18 modules, this release) | **174** | **28** | **0** |

Skipped checks indicate modules not installed or features unavailable — not
failures.

Skipped tests indicate material not installed — not a defect.

---

## Known limitations

- Not every installed Bible marks Jesus' words (Brenton's LXX, SBLGNT, WLC,
  most OT texts) — those render plainly. Nothing is inferred.
- Sync is opt-in and experimental; folders and WebDAV work today. Encryption
  is deliberately not supported yet.
- The AI Assistant needs a configured provider — a cloud key or a running local server (Ollama/LM Studio/llama.cpp); without one it produces nothing.
- Some self-test checks require modules not yet installed (morphology-tagged
  texts, apparatus modules).

---

## How to run

```bash
# Start the local server
python3 run.py

# Open http://127.0.0.1:8777 in your browser

# Or run the self-test suite
python3 tools/selftest.py

# Run self-test with full output
python3 tools/selftest.py --full
```

---

## License

G-Bible is open source. See LICENSE. Study modules are downloaded at run time
and carry their own licences — see ATTRIBUTIONS.md.

No study material is bundled except a 52 KB file of public-domain section
headings (Jamieson–Fausset–Brown, 1871).

