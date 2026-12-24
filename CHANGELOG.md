# Changelog

## 1.0.7 (2026-12-23)

- Closed an XML entity bypass: `xmlsafe.parse_xml()` checked only the first 4096 bytes for DOCTYPE/ENTITY declarations, so enough leading whitespace or a long comment hid one from the check. It now makes expat read the whole document before ElementTree parses it, which also catches declarations in UTF-16 input. Added regression tests for whitespace, comments and UTF-16.
- Replaced every remaining native `window.prompt()`/`window.confirm()` call (59 across 21 files) with Promise-based in-app dialogs, `askYes()` and `askText()`, built on the app's modal. Embedded WebKit views could swallow native dialogs, leaving those buttons dead. The text dialog takes its title from the label, uses a password field for passphrases, submits on Enter, and settles on Escape/backdrop so callers cannot wait on a dismissed dialog. Added a front-end contract test that forbids native dialog calls.
- Made the in-place update tests hermetic: they now clear host Flatpak markers instead of depending on the runner's environment, so apply/rollback assertions no longer fail when the test process itself is a Flatpak.
- Documentation and packaging cleanup: corrected the Rust extension name (`_gbible_rust_core`) in the native bridge and migration guide, removed a stale "sync is still settling"/"experimental" message from the getting-started guide, known issues and the wiki, marked the sync specification's status as implemented rather than partly implemented, fixed the supported-versions table in `SECURITY.md`, replaced a developer-specific Flatpak build path with a generic one, and noted the `cryptography` exception to the standard-library-only claim in the README.
- Hardened the local HTTP server: a negative `Content-Length` used to make `rfile.read(-1)` wait for EOF forever and pin a server thread; it is now refused with 400 and the connection is closed. The request-controlled `max_sources` argument is now clamped to the settings screen's 1..30 range on both the streaming and non-streaming AI paths. Added live HTTP tests for the guards and the framing fix.
- Fixed a verse-navigation bug: stepping back from a chapter start used the last chapter's verse count, so Alt+Left from Genesis 2:1 landed on Genesis 1:26 instead of 1:31. Bounded `db.log_history()` to the most recent 2000 entries; the history table had no cap even though the UI shows 100. Added regression tests.
- Repaired two search toggles that silently did nothing. **Match case** used a fold that lowercased both sides, so `God` matched `god`; it now compares case-preserving folded surface forms. **Wildcards** (`lord*`, `lo*e`, `lov?`) lost their `*`/`?` during tokenisation and matched nothing; the patterns are now kept for both the FTS prefix pre-filter and the exact pass. Leading wildcards, which FTS5 cannot express efficiently, now say so in the warnings instead of returning an empty answer. Added regression tests for both toggles.
- Caught a regression from the native-dialog migration: the Appearance **Save** button became async but did not set `close: false`, so `modal()` closed the contrast confirmation before it was visible. Fixed, and added a front-end contract test that every async modal button awaiting an in-app dialog keeps its dialog open.
- Fixed two AI/web-research defects: a failed consent request left `WebResearch.ask()` pending forever after the dialog closed (the assistant now treats unconfirmed consent as "no"), and the streaming request never sent `web_approved`, disabling the server's instruction not to imply web use when no page qualified. Removed dead constants in `ai.py`/`webresearch.py` and corrected a stale site-count comment. Added regression tests.
- Fixed a sync configuration bug: saving a new encryption passphrase wiped the previously saved WebDAV/Nextcloud password (the UI leaves that field blank to mean "keep it"), which then failed the target probe. Removed a dead RTF regex in `publish.py`. Added a regression test for the credential round trip.
- Fixed verse following from caption files: a cue reading "John 3:16 For God so loved…" was discarded because the reference parser required the entire line to be a bare reference. Cue text now searches for a reference inside the line. Added regression tests for bare, quoted and reference-free captions.
- Fixed `importers.runner.fetch()` ignoring `max_bytes` when no destination file was passed, so `tools/audit.py`'s 24 MB probe cap was never enforced. Removed unused constants from the format importers (`FORMATS`, `_DRIVE_BASE`, `_GENBOOK_ANY_TITLE`, `_MILESTONE_ONLY`, `_OSIS_NS`, `_MIDVASH_RAW`, `_USFM_LEX_NS`). Added regression tests for the download cap.
- Cleanup sweep: removed unused imports across the library and route modules, 26 unreferenced module-level constants/functions (in `audio`, `canon`, `citation`, `depparse`, `genealogy`, `guides`, `indexer`, `markup`, `morphq`, `organise`, `search`, `study`, `taxonomy` and `build_outlines`), a trailing space in the importer, and all generated `__pycache__`/`.pyc` files from the working tree. Verified with the full test suite, Bandit (no findings beyond the documented, reviewed skips), jscheck, migration checks and the i18n coverage audit.
- Fixed NT Use of OT comparing *letters* instead of words: `_tokens()` used `[^\W\d_]` with no quantifier, so every verse was split into single characters and "four-word windows" were four-letter windows. KJV-vs-KJV reported 171 of 186 listed pairs as verified quotations with single letters as evidence; it now reports 45 with real shared words. `find()` and `for_verse()` use the same tokenizer and are fixed too. Added regression tests.
- Corrected the NT Use of OT reference list against the installed KJV text: 16 wrong references replaced (e.g. Matt 2:17→Jer 31:15, Matt 21:42→Ps 118:22-23, John 2:17→Ps 69:9, Acts 7:42-43→Am 5:25-27, 1Pet 1:24-25→Isa 40:6-8, Rom 9:25-26→Hos 1:10), 18 entries with no Old Testament reference removed, and one genuine quotation (John 19:36→Exod 12:46) added. The list now has 170 verified-again entries; KJV-vs-KJV reports 54 quotations. Updated the contract test.
- Moved **New Testament use of the Old Testament** out of its own screen and into the Workspace as a pane, so it can sit beside a Bible or dictionary. It has its own NT/OT translation selectors, a collapsed-by-default verse-by-verse display with shared words highlighted and a "Show all verses" control for long passages, plus in-pane "Find unlisted" and "What does this verse borrow?" modes. The verse context menu now opens it as a pane set to that verse. Added pane contract tests.
- Moved the other passage-oriented study tools into the Workspace as panes too: **Concordance**, **Information tool**, **Insights**, **Reference Scanner**, **Sense Search** and **Popular quotes** now share a `view: 'studytool'` pane with their inputs in the pane toolbar, replacing their standalone view/modals. Added "Open in a pane" menu entries for Passage Guide, Word Study, Factbook and the Assistant pane, and the "+" Add a pane dialog now offers every study pane alongside installed resources. Updated the menu and pane contract tests.
- Study panes now work together: Information tool, Insights, Concordance, NT Use of OT (verse mode), Passage Guide and a new **Notes on this verse** pane have a **Follow** toggle and refresh as the reader selects or navigates to a verse. Added **"Study this passage in panes"** (opens a Bible + Passage Guide + NT Use of OT + Information tool split), **"Sync panes to this verse"**, selection-card buttons for Info tool / Insights / Concordance / Word study, and a **Notes on this verse** menu entry. Improved NT Use of OT ranking to weight distinctive shared words over common function words (Acts 2:25-28 now ranks Ps 16:8 first). Added contract tests.
- Added a **Full Study** quickstart layout (Top Bible | Passage Guide + NT Use of OT | Information tool + Notes on this verse, all linked A and following the passage) and a **Search beside the Bible** pane, reachable from the Study tools menu, the word context menu, and the new "Open in pane" button on the Search screen. Added contract tests.
- Final cleanup pass: removed remaining unused imports and aliases (`VERBS_TENSE`, `add_repository`, unused `runner`/`sword`/`Path`/`db`/`canon`/`formats` imports), trailing whitespace and generated `__pycache__`/`.pyc` files. Verified with the full test suite, jscheck, Bandit, compileall, migration checks, version test and i18n audit.
- Menu tidy-up: **Study tools** now has one honest **"Study panes — beside your Bible"** group containing every pane-opening tool (ordered by study task) and a separate **Display** group for Visual filters; removed leftover `btn tiny` classes and renamed "Assistant" to "Assistant in a pane" so it is distinct from the Assistant tab and unambiguous in the command palette. Added menu organisation contract tests.

- Audited **Notes & Highlights** and **Clippings**. Both backends are sound (note save/list/get/at/delete, highlight add/list/delete with palettes, clipping save/add/list/copy/delete all round-trip correctly) and their entry points from selection cards and verse menus are wired. Replaced browser `prompt()`/`confirm()` in note delete, highlight delete/labels, clip delete, new clip and clip capture with in-app dialogs so these work in the Flatpak WebKit view; highlight deletion no longer asks at all. Added clearer empty-state explanation in Notes and regression tests.

- Audited **Word Lists**: the backend round trip (create from results, list occurrences, keep/annotate, delete) works, and the search-results "Keep as a word list" and word-menu "Every occurrence…" entry points are wired. Replaced four browser `prompt()`/`confirm()` calls in naming, adding, renaming and deleting with the app's own dialogs so these actions work in the Flatpak WebKit view. Added contract and round-trip tests.

- Audited and repaired **Sermon Manager**. Sermon Starter was unreachable because `App.show('sermon-manager')` reset the tab to the home view; the tab is now preserved, and the button opens it correctly. Starter results now use real verse references (the old code read a nonexistent `ref` field), show honest section names and empty-state guidance, and can create an editable sermon note with the outline in one click. Sermon import now uses an in-app dialog instead of browser `prompt()` (unreliable in the Flatpak), and the empty Sermon Manager points to Sermon Starter. Added contract tests.

- Fixed **Questions & Answers**: plain questions such as "What does baptism mean?" are now reduced to a topic term and answered from installed dictionaries, fact books and commentaries using the library search engine, with attributed snippets and an "open in workspace" link. The old literal text match found nothing for real questions and returned whole prefaces for single words.
- **Bible Sense Lexicon** and Questions & Answers are now visible in the Organise dropdown, and both explain what they need and what an empty result means (install a tagged Bible or a lexicon). Collections now explains what a collection is and how to add a resource to one. Added contract tests.

- Removed the low-value Organise sections: **Quotations**, **Draw on Screen**, **Community Tags** and the unreachable **Courses** view, with their menu entries, renderers, API endpoints and backend helpers. **Sermon Starter** moved out of Organise into the Sermon Manager tab where it belongs; Collections, Passage lists, Notebooks, Search templates, Charts, Q&A and the Bible Sense Lexicon remain. Added front-end contract tests.
- Cleanup sweep: removed dead helpers (`epub.load_file`, `usfm.usfm_from_dir`, `UsfmError`, `store.InstallError`, `devotion_creator.add_months`) and unused imports across the library, tools and route modules. Re-export modules and intentional availability-check imports were left alone. Version declarations, i18n coverage and API route references verified consistent.
- A stale `.venv` built by an interpreter that no longer exists used to kill the launcher with a cryptic Python fatal error. `run.py` and `tools/security_scan.py` now probe the venv interpreter before re-execing into it and fall back to the system Python with a plain message. Added a regression test.

- Fixed verse highlights appearing to do nothing in the Flatpak's WebKit view. The verse right-click handler now falls back to the selection recorded on `selectionchange` when WebKit collapses the live selection, and to the whole verse's text when nothing was selected at all. The verse followed by read-aloud is now a real selection too, so highlight, notes, tags and the other verse actions work on it. `Highlights.add()` repaints the readers after saving and no longer throws on a null selection.
- Saved highlights (and tags) are now loaded before the workspace is painted at startup. Previously they arrived after the panes had rendered, so on a fresh launch Home listed the highlights but the Bible text showed none until something else triggered a re-render. Added front-end contract tests.
- Adding or deleting a highlight no longer rebuilds every open pane. The marks on the one affected verse are now replaced in place, so the reader keeps its scroll position, selected verse and keyboard focus. The **Highlight selection** context-menu row now has a **Remove** button beside the colour swatches that deletes the matching highlight on that verse immediately, without a confirmation prompt. Added front-end contract tests.
- Fixed read-aloud **Auto** in the Flatpak: `speak()` used to refuse to start when WebKit had no `speechSynthesis`, before it could ask `tts/status` and discover the installed local voice. Auto is now a supported engine without a browser voice, and a successful install switches the setting to the installed voice immediately instead of asking for a restart. The Flatpak manifest grants access to `xdg-run/speech-dispatcher`, and the settings dialog explains when no computer voices are available. Added front-end contract tests.
- Read aloud now reads books and verse-anchored commentaries (such as Adam Clarke) one sentence at a time instead of one enormous utterance. Only a sentence longer than 50 words is broken further, at clause and word boundaries. Non-Bible verse panes get a span per spoken sentence so the voice marker moves sentence by sentence; the parent verse stays un-dimmed while its sentence is read, and a stale whole-verse selection is cleared so only the spoken sentence shows as selected. Bible panes still read verse by verse with their marker and are otherwise unchanged. Sentence splitting now ignores full stops after common abbreviations ("St.", "Dr.", book names, initials) and numbers. Added front-end contract tests.
- Retained the Windows EXE and WebView2 compatibility from v1.0.6. The latest
  packaged Windows build remains v1.0.6; this source update does not include a
  new Windows installer.

## 1.0.6 (2026-12-06)

- Added a packaged Windows build: a double-clickable `G-Bible.exe` in a native
  window with an icon, Desktop and Start Menu shortcuts, and a one-command
  rebuild script under `windows/`.
- Windows-specific fixes in the packaged app: bundled CA certificates so Store
  downloads work, bundled `cryptography` for encrypted backups, downloads no
  longer cancelled by the native window, Windows-safe two-phase reset, a
  Windows update-restart path, and offline read-aloud running in its own
  hidden Python worker (no console flash).
- BibleProject videos play inline again: the Mux stream extractor accepts the
  current `1080p.mp4` naming, and stale metadata caches are invalidated.
- Removed the "Optional" badges from the Assistant tab and AI provider settings.

## 1.0.5 (2026-11-30)

- Refreshed the About dialog and update wording for Flatpak: no more stale AppImage guidance. About points at GitHub for builds and release notes, and the update dialog describes the Flatpak staging flow. Voice-installer docs cover both Flatpak and source installs.
- About → Check for Updates now works in the Flatpak as well: it checks GitHub releases, offers the update, reports when you already have the latest version, and stages new source into `GBIBLE_HOME/app` instead of trying to write the read-only `/app/share/g-bible`. The launcher picks the newer of the staged tree and the bundled tree, so a newer Flatpak bundle still wins. Quit and reopen the app to use a staged update.
- The in-app updater detects Flatpak and other read-only installs, including when the launcher does not set `GBIBLE_PACKAGED`. A Flatpak whose data folder is not writable falls back to a clear explanation (and an optional `GBIBLE_FLATPAK_UPDATE_URL` link) instead of failing with a read-only-filesystem error.
- Restored the Flatpak packaging folder. Its manifest marks the install as packaged explicitly, installs the source-selection helper, the GTK About dialog follows `gbible.__version__` instead of a hard-coded 1.0.3, and the metainfo lists the current release. Tests keep those declarations in sync with the app version.
- Fixed the CI self-test: source data moved into JSON messages for security, so the old prompt assertions were stale; the static front-end check could not see the audio-source button IDs; the topic-guide check assumed a long article in the seed library; and the sync check expected a conflict where three-way merge correctly keeps a one-sided edit. Same-field conflicts are now explicitly exercised on a fresh device.
- Translate and summarize no longer label the selected text as "Library sources".

- The Flatpak directory is part of the repository again as a build-only packaging folder. G-Bible still ships as source to run with `python3 run.py`.
- Fixed a duplicate-ID accessibility error: footnote anchors reused one module-level note ID across every footnote in a pane. They now carry only `data-note`, and clicking one no longer jumps the page.
- Gave accessible names to the API-key fields, full-backup passphrase fields, sync folder, study-pack fields and personal-import textarea. The in-app checker now reports zero problems against the real library.
- The in-app checker waits a little longer for views to render, avoiding a false "unnamed input" during loading.

- Audit fixes for the reader batch: read-aloud fallback now resets state when the browser cannot speak, and a failed prefetch re-reads that verse locally instead of handing a null buffer to the player. Passage-only controls are no longer constructed for article/dictionary/topic panes, and the read-aloud button has a real accessible name. Tightened tour wording and tests.

- Pane toolbars now follow the resource type. Verse and date panes keep the full study suite; article, dictionary and topic panes show only what works there (search, find, text size, panel menu, read aloud, plus Notes where the resource has notes); audio panes keep their own controls.
- Read aloud now falls back to the browser voice on *any* local-voice failure, including one partway through a chapter, continuing from the last verse read. The Auto option says so explicitly.
- The welcome tour now has a dedicated Maps step covering place search, filters, pins, verse links and the Timeline button.
- Updated the welcome tour and recommendation slides to match the current menus: Maps is a top-level tab, Text comparison is in the Workspace bar, Prayer lists and Devotional creator live in Notes and Reading plans, Passage guide is in Guides, and the AI settings item is now AI provider settings. Removed the stale "sync is still settling" note.
- Set the application version to 1.0.4 in the Python package, project metadata and user docs. Added a test so the declarations cannot drift apart.
- Removed the "Experimental" pill from Data; sync is now the mature, single engine. The Assistant and its provider settings now say "Optional", which is the honest description of a feature that needs the reader's own key.
- Added **Load captions** to the audio player: a `.srt` or `.vtt` file is parsed into timed transcript lines, shown for review, and saved through the existing transcript endpoint. Every recording now has a transcript disclosure even when its source supplied no text.
- The personal-data Import panel now offers **Download sample CSV** with the exact columns and example rows.
- Updated docs and tests; browser smoke verifies VTT/SRT timestamp parsing.

## Unreleased — security scan cleanup
- Added `tools/security_scan.py` so a plain `python3 tools/security_scan.py` always scans the shipped app with explicit exclusions for `.venv` and test scripts. Bandit does not auto-load a config file, and its `--ini` handling of exclusions proved unreliable, so the wrapper passes them on the command line. The scan runs in CI.
- Hardened XML parsing of module files: `gbible/xmlsafe.py` caps input size and refuses DOCTYPE/ENTITY declarations before ElementTree sees it. Applied to EPUB, ThML, USFX/OSIS, importers and Store previews.
- Validated table and column names discovered in untrusted e-Sword SQLite modules before interpolating them into SQL.
- Marked the two SHA-1 digest uses as non-security IDs with `usedforsecurity=False`. No generated IDs changed.
- Added regression tests for XML entity refusal, identifier validation and the hardened parser.
- Fixed two runtime regressions in the consolidated Data screen: `sync/run` no longer throws `ReferenceError` when the watch-folder timer calls it without a button, and `sync/preview` no longer passes an unsupported `include_settings` argument (the "What will change?" preview works again).
- Closed a real security hole: ordinary sync no longer restores AI settings or the sync destination from a peer archive. A crafted archive on a shared target could previously repoint future backups at an attacker's server. Settings are now opt-in only, via the explicit **Restore settings** checkbox, and the default is off everywhere.
- The **Watch this folder** checkbox now actually persists through `sync/configure`; previously it was never saved and the poll never started.
- Removed dead code (`gbz_as_base64`, `Export.moduleIds`, `sync/metered`) and stale references to the removed shared-folder service, `GBIBLE_AUTO_BACKUP` launcher and old "Sync now" label. Added the missing "Data" and "Export…" translations.
- Added regression tests for the preview route, watch persistence, button-less sync and the settings gate.
- Removed the **Export** tab from the Data screen. Its buttons only navigated to other views instead of exporting, and every one of those views already has its own Export action. The global **Export…** button remains the quick doorway; study packs stay in Import.
- Replaced the overloaded Synchronization screen with **Data**, with four tabs: Backup, Restore, Sync and Import. Full encrypted backup (AI data, keys and appearance) is its own action on Backup; packs and personal import live on Import. Publication exports stay where they belong — under the global Export… button and each view's own Export action.
- Folded the separate shared-folder service into Sync as a **Watch this folder every 10 seconds** checkbox. Removed the `collab` module, its routes, its JS panel and its second config. One sync engine, one destination, one poll.
- Removed the duplicate auto-backup launcher in `run.py`; the sync worker is the only scheduler. Removed the second "What will change?" button.
- Restore now has one settings gate: AI provider settings and the sync destination are only applied when **Restore settings** is checked. Untrusted archives can no longer silently repoint your backups.
- Renamed "Sync now" to "Back up & merge now", "Export with AI data…" to "Create full backup", and "Restore from a .gbz backup" to "Restore backup".
- Removed the broken "All Panes"/`Cite.exportPassage()` export and unreachable Organise export views. Added a screen-reader-labelled tab bar and tests for the new structure and safety gate.

## Unreleased — menu reorganisation
- Promoted **Maps** to a top-level tab, with a **Timeline** button inside it. This is now a navigation view, not a text tool.
- Slimmed **Study tools** to study operations (Concordance, NT use of OT, Reference Scanner, Sense Search, Popular quotes, Visual filters, Information tool, Insights, Community Tags, Draw on Screen). Bibliography, sermon import/documents, books search, synopsis, confessional documents, Catholic readings, audio, text comparison and copy/visual copy now live where they belong.
- Copy Bible verses and Visual copy moved into the global **Export…** dialog; Text comparison into the Workspace bar; Books search and Search synopsis into Search; Confessional documents, Catholic readings, Passage guide, Q&A and Sense Lexicon into Guides; sermon tools into Sermon Manager; Prayer lists into Notes; Devotional creator into Reading plans; Charts into Library. Audio sources now sits beside Read aloud settings under **Settings → Audio**.
- Moved Word lists and Verse memorization into **My study**, added a **Media search** entry to Library, and removed the duplicate Bibliography, Canvas/favourites paths and the "Clause search →" shortcut.
- Settings now has labelled groups (Data & sync, Providers, Appearance & language, Audio, Accessibility, About); Logs moved to a top-bar button. The AI settings entry is named **AI provider settings** to distinguish it from the Assistant tab.
- Relocated controls stay searchable in Ctrl/⌘+K via `data-palette`. Added menu-architecture tests and browser verification; translations updated in all four languages.
- Associated every Appearance control with its visible label, fixing the four `unnamed` errors the in-app Accessibility check reported (`app-body-color`, `app-body-size`, `app-head-color`, `app-head-size`). The selects are labelled too.
- Browser smoke now runs the in-app accessibility checker over all views and dialogs. The check reports zero problems.
- Registered audio modules now get unique ids. Two manifests with similar titles can no longer silently replace one another and wipe units, licences or user-edited transcripts.
- `audio/remove` now refuses anything that is not a registered local audio resource, so it cannot be used to delete a remote audio module or an installed Bible by id.
- Bounded manifest entries and cue lists before work, capped text fields, and manifest read errors no longer echo raw exception text. Remote audio fetches now connect to the validated IP address instead of resolving DNS a second time.
- Cleaned up stale catalogue wording in docs/CHANGELOG, restored the unused CSS cache-buster, aligned the accessibility dialog name, and made the chooser cards translatable (with translations in all four languages).
- Strengthened the audio tests; added regressions for id collisions, the removal guard, oversized cue lists and error disclosure.

## Unreleased — one audio doorway
- Removed the **Find freely licensed recordings** section from Streaming Audio, along with the now-dead Commons catalogue endpoints and code.
- Fixed removal of a streaming audio module: `remove()` deleted from `store_item` with a non-existent `id` column, producing `OperationalError: no such column: id`. It now matches on `module_id`.
- Streaming Audio and Local Audio now share one **Audio sources…** menu entry with a chooser; each dialog has an **All audio sources** button to go back. Translations, in-app dialog list and docs updated.
- Verified: full unit suite, JS checks, browser smoke (chooser and no catalogue), i18n baseline and axe pass all green.
- Fixed a `NameError: _https` when searching Wikimedia Commons for freely licensed recordings: the URL helper had been renamed during SSRF hardening but one call site still used the old name. Catalogue search worked again until the catalogue was removed in *one audio doorway* below.
- Error text is now normalised before display, so fetch failures or DOM events can no longer surface as `[object Event]` in a toast or note.
- Added a catalogue regression test (removed with the catalogue below) and a browser check that an Event renders as readable text.
- Fixed a regression that made every word in Bible panes look like a link: changing the verse-number anchor to a span left a stray `</a>`, so the span wrapped the whole verse and inherited its accent colour and pointer cursor. The verse number is now properly closed and only it is highlighted; verse text is normal foreground colour again. Added a regression test.

## Unreleased — clarity and captioning
- Appearance now shows a live contrast ratio for chosen body and header colours and asks before saving a combination below 4.5:1.
- Sync and restore have a **What will change?** preview: field-level before/after values from the target archive, with the same hash checks and merge rules as a real restore, and no writes.
- Streaming audio supports optional timestamped transcript cues that highlight as the recording plays, plus an **Edit transcript** button to attach or correct a transcript locally (CSRF-guarded, bounded, stored beside the recording).
- Fixed screen-reader issues: duplicate modal-title announcement, a dead live region, tabs without tabpanels, unlabelled decorative SVGs, table headers without `scope`, a focusable aria-hidden verse number, and a wrong `lang` when translations fail. Accessible names, titles and placeholders are translated too.
- Added `tools/i18n_audit.py` (coverage baseline, runs in CI) and expanded the automated accessibility audit to check tab/tabpanel wiring, aria-hidden focusable controls and table scopes. Browser smoke now verifies modal focus return.
- Verified: full unit suite, JS checks, migrations, browser smoke, axe pass, and i18n baseline all green.

## Unreleased — accessibility deep pass
- Fixed the real contrast defect behind the light/sepia themes: muted text, hints, links, danger buttons and notices now use theme-aware tokens, and every text token clears **4.5:1** on all five surfaces in all four themes. Appearance no longer paints dark-palette colours onto light themes when no custom colour was saved.
- Body text can now be set from 13 to 32 px (was 20) and headings from 14 to 40 px; the heading size control is now actually wired to view headings.
- Added an optional `transcript` field to streaming-audio manifests. Transcripts are stored with the recording and shown in a keyboard-operable disclosure beside the player, escaped as text. External recordings only have captions when the manifest supplies them — G-Bible never invents one.
- Refined the Ctrl-release focus behaviour: the blue guide still disappears, but only the single pre-navigation focus stop is quieted. Every other control keeps its focus ring, restored on the next keypress or click.
- `tools/accessibility_audit.py` now checks the Chromium accessibility tree for unnamed controls and repeats the colour-contrast rule in every theme; added static per-theme contrast tests. A manual NVDA/VoiceOver checklist is in `wiki/Accessibility.md`.
- Kept the Workspace inline cross-reference target as a documented WCAG 2.5.8 inline-text exception: a forced 24 px box breaks the reading line, and the same references remain reachable by Tab/Enter and the verse's Shift+F10 menu.
- Verified: 387 unit tests, JS checks, migrations, browser smoke and the full axe/accessibility-tree pass all green.

## Unreleased — automated browser and accessibility guards
- `tools/browser_smoke.py` now covers the keyboard-first flow with real key events: Ctrl+Arrow moves a visual selector without stealing typing focus, releasing Ctrl clears the guide, a selected text box stays untypable until Ctrl+Enter, and Ctrl+Alt opens the real context menu whose arrows/Enter work even with the modifiers held.
- Added `tools/accessibility_audit.py`: vendored axe-core runs over all eight main views and fails on any violation. Both scripts run in CI after every push/PR.
- Fixed three serious violations the axe pass found: nested interactive close control inside workspace pane tabs (keyboard users still close via Shift+F10 → Close pane), and keyboard-inaccessible scroll regions in Search help and Guides. All views now pass axe cleanly.
- Verified: smoke test and accessibility pass both green three times; unit suite and JS checks green.
- **Fixed a real bug:** streaming-audio registration raised `NameError` on undefined `data`/`manifest_url` after a refactor, so adding a remote recording never worked and leaked an internal error to the client. Registration now uses the supplied manifest URL consistently and is covered by a regression test.
- **Hardened SSRF:** manifest preview/register and stored recording URLs now require a public-host, standard-port `https` URL; no proxies, no redirects, and private/loopback/link-local addresses are refused. The `/audio` stream route applies the same checks before fetching.
- **Shared-folder sync now honours encryption** when it is enabled for normal sync (previously it always wrote plaintext into the shared folder).
- **Bounded personal imports** to 4 MB with a clean error instead of a `RecursionError`/unbounded query-parameter path.
- Dead code and stale docs removed: unused imports, a no-op return in the GBZ merge, duplicate commit, dead legacy `window.t` shim, stale "nothing is merged" wording, and docstrings that contradicted the current merge behaviour. Preferences now actually drive synced scrolling and daily reminders in-session.
- Verified in browser: clean boot with no console errors, selector and Ctrl+Alt menu still work, Lighthouse unchanged (all views 1.00 except the documented inline-link `target-size` on Workspace). **385 tests pass.** No further issues found.

## Unreleased — Ctrl+Alt is the right-click menu
- Ctrl+Alt now dispatches the same `contextmenu` event a mouse right-click would, so the focused verse, pane tab or result gets its own real menu (word study, cross-references, notes, copy, and so on). Areas without a context handler fall back to a small general menu.
- Verified in the browser: over a verse it opened 12 verse-specific actions; on Home it opened the five general actions. Arrows and Enter still navigate and select. 384 tests pass.

## Unreleased — selector is not typing focus
- Ctrl+Arrow now moves a **visual selector** rather than real keyboard focus. Landing on a text box highlights it but does not make it typable; ordinary keystrokes go nowhere until the control is activated.
- Pressing Ctrl while typing blurs the field and selects it, so typing stops immediately. **Ctrl+Enter** activates the selection: a text box receives focus and becomes typable, a button is clicked, and a verse still opens its reference popup.
- Browser-verified: Ctrl blurs/selects the field with one blue guide, typing while selected leaves the value unchanged, Ctrl+Enter restores focus and clears the guide, Ctrl+Arrow moves selection without focusing an input, and keyup clears the guide. 383 tests pass.

## Unreleased — keyboard guide cleanup
- Removed the letter/number shortcut badges entirely. Ctrl+Arrow navigation stays, with a blue guide border on the current stop **only while Ctrl is held**.
- Releasing Ctrl now clears the border and suppresses the ordinary focus ring until the next key press, so nothing stays visually selected after the modifier is released. Tab/Enter focus behaviour is otherwise unchanged.
- Browser-verified: one highlight during Ctrl+Arrow, zero after keyup, quiet state cleared on the next keypress; 382 tests pass.

## Unreleased — keyboard-first navigation
- Hold **Ctrl** to reveal shortcut badges: letters A–I on the top navigation, digits 1–6 on the current view's actions. Ctrl+letter/digit jumps to that control; releasing Ctrl hides everything.
- **Ctrl+Alt** opens a context menu navigable with ↑/↓ and Enter; arrows and Enter work throughout the app.
- **Ctrl+Arrow** moves focus to the nearest control or verse geometrically, so panes, tabs, verses and dialogs are reachable without a mouse.
- Ctrl is never intercepted while typing in a field, and all existing shortcuts (Ctrl+K, Ctrl+F, Alt+←/→, Shift+F10) still work. Shortcuts list and `wiki/Accessibility.md` updated.
- Browser-verified: badges A–I appear on hold, Ctrl+B opens Workspace, Ctrl+C opens Search, Ctrl+1 activates a view action, Ctrl+Alt opens a menu and ArrowDown moves through it, Ctrl+Arrow moves focus, and typing fields are unaffected. Six keyboard tests added; 382 tests pass.

## Unreleased — browser accessibility walkthrough
- Ran Lighthouse/axe on every main view. Home, Search, Guides, Library and Sync score 1.00; Workspace scores 0.97 with one inline cross-reference target-size finding (WCAG 2.5.8 inline exception).
- Fixed what the audit found: prohibited ARIA on the brand div, an accessible-name/visible-text mismatch on the AI nav button, low-contrast `exp-pill`, unlabeled selects in Library and pane tools, links that relied on colour alone in empty states, a missing `meta description`, and `aria-expanded="undefined"` on Library facets.
- Added `role="tablist"` around pane tabs and gave the "+" tab tab semantics; named the dynamic pane selects explicitly. Removed overlapping verse-number/verse buttons and kept Ctrl/Cmd+Enter on a verse for the reference popup.
- Inspected the browser accessibility tree: landmarks, tab names, combobox names, `aria-pressed` and focus order are intact; no positive tabindex outliers, no unnamed focusable controls.

## Unreleased — accessibility check completed
- The check now covers every view and the main dialogs (**Check all views**), not just the page on screen, and groups findings by severity with a **Copy report** button.
- Added checks for ARIA references and state, document structure (`lang`, one `<main>`, heading order), live regions, visible focus rules, text contrast against computed backgrounds, and effective touch-target size. Fixed the false positives found while validating it (wrapping labels, decorative rows, `h4` section labels, checkbox label size).
- Fixed real contrast failures the check found: `#status`, `.view-sub`, `.st-lbl`, `.dc-day.on` and link-set A chips. Form fields in Sync now have explicit accessible names, and click-only rows get keyboard activation.
- Browser-verified: the all-view check reports zero errors and zero warnings on the full library; copy works; 376 tests pass.

## Unreleased — end-to-end verification
- Tested the combined Sync screen against a temporary two-module library: note create/edit/history/restore, preferences save/load, JSON and CSV personal import (including an unresolved reference), study-pack export/import, shared-folder config and sync, sync target config and run, local-audio listing, verse picker data and i18n.
- Browser-tested the same flows: all three Sync sections appear, buttons work, Preferences saves, and the Accessibility check returns zero issues after teaching it to recognise wrapping `<label>` elements.
- Verified a real two-library merge through the shared folder: one install edited a note title, the other its body; the merge kept both (`merged: 1`, `conflict: 0`).
- Fixed the study-pack import report, which was reading `counts`/`imported` instead of the endpoint's top-level counts, so the UI showed `{}` instead of what arrived.
- All temporary folders/files and test servers removed; 376 tests pass.

## Unreleased — one place for moving study data
- Folded **Shared study folder**, **Study pack** and **Import personal data** into the **Sync** screen as three collapsible sections. The separate Settings and Study tools menu items are gone, so there is one place to look for anything that moves data.
- The shared folder still uses the same sync engine; a pack remains a selective file handoff; personal import remains the one-way bridge from another Bible app. No capability was removed, only duplicate entry points.
- Updated the wiki paths and the tests that asserted the old menu wiring.

## Unreleased — UI boot and dialog audit
- **Fixed a boot-breaking duplicate `I18n`.** An older translation stub in `core.js` collided with the new `i18n.js` (`Identifier 'I18n' has already been declared`). Boot aborted before the workspace rendered, so clicking Workspace showed no panes and nav/About buttons did nothing. Removed the old stub and kept `window.t()` compatibility in the new module.
- **Fixed unclickable dialog buttons.** The focus trap marked the app shell inert, but the dialog was a child of `#main`, so its own buttons inherited `inert`. Moved the dialog outside `#app`; verified with a browser hit-test that About → Reset G-Bible and every other dialog footer is clickable.
- **Long dialogs no longer hide their buttons.** The modal is a flex column with a scrollable body and a fixed footer, so the Morph builder's actions stay in view.
- The "Study layout" message is now worded as a success toast, not an error-looking `Layout:` notice.
- Audited all 25 views and six dialogs in a browser: no console errors, no failed asset requests. Added 4 boot regression tests; 376 tests pass.

## Unreleased — index status accuracy
- Built the full positional index over the reader's 39 installed modules (14,633,497 rows, 373,650 terms, 28,113,985 positions, 408,691 units); `--verify` reports it up to date.
- Fixed a misleading startup line: `run.py` printed "modules awaiting a full build" from a persisted worker state left over from a previous session. It now checks `posindex.available()` first and only reports a backlog when the index really cannot answer.

## Unreleased — remaining study features
- **Passage history.** Alt+← / Alt+→ walk back and forward through passages; recent references are persisted locally and offered in the command palette, along with a "Go to reference…" command.
- **Note version history.** Every changed note keeps a snapshot; **History** in the note editor lists versions and restores any of them without losing the current one. Schema 9 adds `note_revision` with a migration.
- **One sync model.** Scheduled sync and the shared study folder now both call `sync.synchronize()`: read the peer archive, merge records against the last common state, then write the merged copy. Previously one path only wrote a snapshot and the other merged. Deletes remain opt-in.
- **Personal study-data import.** **Study tools → Import personal data…** reads the documented `gbible-personal/1` JSON shape or CSV and creates notes and highlights, reporting rows whose references are not installed. **Study pack…** exports/imports groups of notes and their related data.
- **Verse-level picker and synchronised scrolling.** The Bible picker now has a Verse column backed by `bible/verses`; an opt-in **Sync scroll** button follows the matching verse across linked panes.
- **Local audio UI.** Folder scan/register/remove endpoints now have a dialog; previously they had no UI at all.
- **Unified Preferences.** **Settings → Preferences** holds start view, default Bible, original-language font, verse numbers, sync scrolling and reminders in one set of setting rows; the choices are applied on boot and travel in backups.
- **Five interface languages** (English, Spanish, French, German, Portuguese) and an on-device **Accessibility check** that reports unnamed controls, duplicate ids, missing image alt text and click-only elements. A real screen-reader pass is still required for final sign-off.
- Added note-history, navigation, reading, sync, import and platform tests; 372 tests pass; all web JS passes `node --check`.

## Unreleased — broader languages, audio catalogue
- **Translations extended.** Spanish and French now cover 137 interface strings — navigation, search controls, settings and the common dialogs — up from the original chrome-only table. Untranslated labels still fall back to English.
- **Near-live collaboration.** Shared-folder polling was every 10 seconds and also ran when the tab regained visibility; the UI said "within about ten seconds" rather than a minute. This separate service was later folded into the Data screen as a watched sync folder.
- **Freely licensed audio catalogue.** **Study tools → Streaming audio…** could search Wikimedia Commons for recordings and showed only items whose declared licence is public domain, CC0 or CC BY*. Adding one created a streaming resource with its licence and author intact. G-Bible hosts and copies nothing. (feature removed in "one audio doorway").
- **Accessibility follow-through.** Keyboard shortcuts now include Enter/Space on verses, tabs, results and folds, Shift+F10 for context menus, and tab containment in dialogs; `aria-keyshortcuts` marks those controls. A real screen-reader walkthrough is still the one check that cannot be automated here.
- Added platform tests; the HTTP smoke test for the live Commons catalogue was removed with that feature.

## Unreleased — Accessibility pass
- **Focus is visible again.** Form-field rules removed the outline on focus and a higher-specificity rule beat the global `:focus-visible` ring; those rules now keep only the border change and let the ring show. Added `--on-accent` to all four themes so text on accent buttons stays readable in light, sepia and high-contrast, and switched `.muted` to `--fg-2`.
- **Dialogs keep focus.** `modal()` remembers the invoking control, contains Tab inside the dialog, marks the rest of the app inert (the dialog itself is a child of `#app`), and `closeModal()` returns focus. Modal title is a live region for async replacements.
- **Keyboard access to click-only controls.** Verse numbers and verses, pane tabs and their close buttons, search result rows, and fold headers now have roles, accessible names and Enter/Space handlers; Shift+F10 opens the verse/pane context menus. The command palette reports its active option with `aria-selected`/`aria-activedescendant`.
- **Screen-reader announcements.** `toast()` now uses `role=status`/`alert`; status, plan counts, search hints, AI notes and modal titles are polite live regions. `#main` is a real `<main>` with a focusable skip target.
- **Every control has a name.** 52 static form controls gained `aria-label` from their existing placeholder/title, and a DOM observer names generated icon-only buttons and fold headers wherever they appear.
- Added 12 static accessibility regression tests; 327 tests pass; all web JS passes `node --check`; HTTP smoke test on a fresh library is clean.

## Unreleased — Seven additions requested by the reader
- **Desktop reminders (opt-in).** New `reminders/due` gathers due verse cards, today's unread reading-plan day and today's prayer. `notifications.js` asks permission once, shows each item at most once a day, and never puts scripture or note text in the notification. Toggle in Appearance.
- **Recent searches.** The last twelve queries are kept locally, shown as chips above results, and can be cleared. They are device-local and never synced.
- **Original-word input.** The **Greek / Hebrew** button beside the search box turns a transliteration (`agape`, `logos`, `shlvm`) into the original spellings found in your own library, using the same transliterator as Pronounce. Direct Greek/Hebrew input and a devowelled Hebrew fallback are supported. New `original/suggest` endpoint; nothing is downloaded.
- **Per-record sync merge.** `sync.run()` now records each archived payload as a common ancestor in `sync_meta`; `gbz.restore_gbz()` three-way merges local, ancestor and incoming payloads field by field. Nested dictionaries merge recursively; genuinely conflicting fields still keep the local copy and are reported. Verified end-to-end across two libraries: one edited a note title, the other its body, and both edits survived with `merged: 1`, `conflict: 0`.
- **Localisation foundation.** English, Spanish and French UI tables with `data-i18n` markup on the navigation, a language selector in Appearance, and safe fallback to English for every untranslated label. Resource content is never translated.
- **Streaming audio Bibles.** Register an HTTPS JSON manifest (references → audio URLs, with a licence) from Study tools → Streaming audio. Recordings play through the existing reader and verse-following UI; the server proxies only URLs stored on a registered remote-audio module. No recordings are bundled or copied.
- **Shared-folder collaboration.** Settings → Shared study folder points two installs at the same folder; each polls it once a minute, merges per record with the three-way merge above, and writes its merged copy back. Contributions are attributed by device id; deletions are never applied silently. This is asynchronous collaboration, not live editing.
- Added 10 regression tests; 315 tests pass; all web JS passes `node --check`.

## Unreleased — Search crash and browser link fix
- **Plain searches for names no longer crash.** A unit whose title matched the word (e.g. "THE SECOND BOOK OF MOSES") but whose body was empty produced a title-match position of `-1`; the ranking pass guarded `wi < len(toks)` but not `wi >= 0`, so `toks[-1]` raised `IndexError` on an empty token list. Title matches now attribute their position to the query word. Reproduced against the full 1.7 GB library: `Moses` 6,642 hits, `Joshua` 3,602, `faith` 5,057.
- **Extra-source rows can no longer hand a `file://` or fake path to the browser.** Result links only open installed resources or http(s) image URLs. Bumped the cache-busting versions of the six changed web files so a running browser cannot mix old JS with the new search-bar markup.
- Added a regression test for the empty-body/title-hit case; 305 tests pass.

## Unreleased — One universal search pane
- **Eight search modes collapsed into one query box.** The old pane kept eight separate queries, eight filter strips and eight near-identical result-normalising branches in `Search.go()`; Bible duplicated All, Books and Topics duplicated the scope and `topic:` operator, and Morph had a second front door in Study Tools. There is now one box with a scope strip and optional source chips (Topics, Places, Notes, Images) whose results are queried in parallel and merged as typed sections. `morph:`/`strongs:`/`ref:` are operators, `word@` works in the same box, and the Morph builder is a button rather than another tab.
- **Sticky mode and module state no longer silently narrow a search.** Switching or clicking a word always resets to the one box; the only module filter left is the explicit "search everything" chip.
- **Bare book names are words again.** `Joshua` used to parse as a reference with the word still attached, which put it in neither the FTS path nor the reference path — it returned nothing even in a Bible that mentioned Joshua. Only an actual chapter/verse is now a reference. `Josh 2:1` and `1 John 4:8` are tokenised as single references instead of `Josh` AND `2:1`. Added 3 regression tests.
- Reduced the search bar from 2,700 to 2,000 characters of markup and removed the dead per-type query machinery; all JS files pass `node --check`, 304 tests pass.

## Unreleased — Morphology schemas aligned to Logos vocabulary
- **Morphology is decoded from published schemas, not guessed letter positions.** A new `morphs.py` is the single source of tag tables and of the canonical, Logos-style feature vocabulary. OSHB Hebrew now uses Open Scriptures' published code legend (`h` is hiphil, `t` hithpael, `m` poel; verb types p/q/i/w/h/j/v/r/s/a/c; `T` is a particle type), and MACULA Greek uses rules derived from the TSV's own 137,741 feature-annotated words (`T` is the article, `P` a personal pronoun, `2A` a second aorist, `A-NSF-S` a superlative). Logos Greek Morphology (`J`, `U`, `R`/`L` tenses, pronoun/conjunction subtypes) decodes correctly if a reader brings in such a resource; Strong's `TH`/`TG` codes are kept opaque instead of being misread as Hebrew articles.
- **One scheme name everywhere.** `detect_scheme()`/`scheme_label()` are shared by search, the grammar view, visual filters, Interlinear and the Morph builder. Interlinear now returns decoded `morph_labels` from the backend; the JS prefix-stripping regex (which left MACULA codes raw and called Greek tags "OSHB") is gone.
- **`scheme=` filtering works in both query paths.** `resolve_query()` and `query()` previously disagreed: one matched decoded features, the other only literal prefixes, so `scheme=OSHB` and `scheme=MACULA` silently returned nothing in one of them. Values are normalised once and matched once. Added `conjugation_type`, `pronoun_type`, `conjunction_type`, `particle_type` and `indeclinable_type` as filterable features, so e.g. `morph:"mood=participle"` finds Hebrew and Greek participles alike.
- **Exact MACULA features ship as a 5 KB table** derived from the source TSV's own feature columns (majority vote, since the source tags a few codes inconsistently). Rules remain the fallback for unseen codes. Checked against all 1,066 codes in the source.
- **Tests now use the codes the importers really store** — bare MACULA codes and H-prefixed OSHB codes, not synthetic prefixed fixtures — plus the published schema and Logos scheme. Added 19 regression tests; 302 tests pass.

## Unreleased — Guides tool buttons & Search auxiliary tools audit
- **Outline export was empty but reported success.** `export_outline_doc()` looked for `headings`/`chapters` while the outline actually returns `sections` (and a chapter *count* for whole books), so the downloaded HTML had no outline at all. Fixed, headings escaped, and the export re-resolves the live reference box instead of a stale tab state.
- **Bible Browser's filter accepted one character only** — every keystroke re-rendered the modal and dropped focus. Focus and caret are now restored after filtering.
- **Reference Scanner links were effectively dead** — blur re-render replaced the result anchors before a click could land; API failures were disguised as "No references found". Now an explicit Scan button, surfaced errors, a request token and no blur handler.
- **Guide tool results are properly actionable.** Outline headings now carry clickable verse chips; duplicate `data-ref` handlers that opened a passage modal then navigated away (leaving stale work) were removed so the document router owns the action once. Sense-search Strong's values are escaped; Names for God now says it is a text filter, not a curated list; the Syntax Search button is honestly labelled "Clause search →".
- **Sentence diagram "Open it" is no longer a stub** and the toolbar button reads the dedicated verse box (`#cl-ref`) instead of the book filter. Diagram export now uses the displayed module and includes the grammatical role.
- **Search auxiliary fixes:** parser probe reports failures instead of emptying the relation list; `prepositional` is hidden without a parser; search help passes the current query and shows operator warnings; gallery/browse failures are surfaced; Smart Search is guarded against overlapping replies; the click-link button reflects a saved link set immediately; clause-search from the verse menu opens the panel visibly.
- Added 3 regression tests; 256 tests pass.

## Unreleased — Research & ministry audit
- **Sermon import sent the whole sermon in a GET URL.** Long or multi-line sermons failed with HTTP 414 and prompts could not accept line breaks. It now uses a proper modal with a textarea and a POST. Also fixed an explicit title deleting a matching line of the manuscript.
- **Two tools were fake.** Confessional documents keyword-searched verse text and presented lexicon headwords as creeds; Catholic daily readings searched for a literal date string in text (the `unit` table has no date column) and returned lexicon entries as "readings". Both now require an actual confessional/Lectionary source and say plainly when none is installed.
- **Popular quotes showed the wrong text and counted the wrong thing.** `unit.key` is not unique across modules, so Greek/Hebrew text appeared under English references; topic-index links were mixed into the "occurrences" count. It now reads the verse from an installed Bible, counts only scripture cross-references, names the source and labels the metric honestly; refs are clickable.
- **Visual copy used an arbitrary module** (often original-language text) and silently dropped ranges. It now honours the requested module, attributes the translation on the image, reports when only the first verse was rendered, and the menu button uses the focused pane's Bible.
- **Bibliography menu** now delegates to the full citation tool (style choice, flagged gaps, all export formats) instead of a lossy duplicate. Invalid styles and unknown module ids are reported rather than returning an empty, reassuring result. GPL is no longer mislabelled as CC BY-SA in citations.
- Sermon documents no longer silently cap at 500 and reject non-sermon ids. Fold-looking headers in report modals are now actually foldable, empty states are shown, result references are links, and the date picker for readings has a real CSS width and no dead Clear button.
- Added 5 regression tests; 253 tests pass.

## Unreleased — Workspace audit
- **Merge was a dead button** — created and wired, never added to the pane toolbar; fixed. Verse right-click could not find the word under the pointer because of a stray character in its regex, so Word Study/Topics/pronunciation disappeared on untagged text; fixed.
- **Guide, Word Study and FactBook panes broke global repaints** — `Reader.repaint()` dereferenced their empty `module_id` and threw, so deleting a highlight or changing a tag left stale text. Module-less panes are now skipped. Fullscreen on such a pane now clones the rendered body instead of showing a blank dialog.
- **Pane focus was never tracked.** Article/map navigation, "Print pane" and fullscreen fell back to the first pane, often rewriting or printing the wrong resource. Tab clicks now set and remember the focused pane, and those actions use it. The active tab also survives a workspace reload.
- **Guide pane references were not saved**, so switching tabs or reloading returned to the old passage; fixed. Toggle buttons showed inverted state under a clean edition; fixed. Find-in-pane ✕ permanently removed the widget so Ctrl+F never reopened it; it now hides and reopens.
- **Linked panes were not persisted** — propagated cursors lived only in memory, so a reload undid them; they are now POSTed, renders are awaited, and date/keyed link sets are restored too. The `follow_only` check was inverted; fixed.
- **QuickStart layouts for Passage Guide, Exegetical Guide and both Word Studies silently dropped their second pane** because module-less panes were filtered out; fixed. Saving a layout against a missing id wrote orphan panes and could leave a partial transaction; now rejected and wrapped. Switching to a missing layout left no current workspace; now rejected. Bootstrap no longer replaces a legitimate one-pane workspace.
- **Soft-deleted modules were still treated as installed** in link sets, parallel groups, top Bible, priority rules, strongs and `library/module`. Removed parallel targets now report an error instead of an empty pane. `read` now says when a reference cannot be parsed or a module has no text for it, instead of silently showing Genesis 1. `bible/chapter` validates installation, book and chapter; `read/around` clamps at the last verse of a chapter.
- **Several actions reported false success** (Close all, Close pane, Clear links, Study layout, highlight save); they now surface API errors. "Reopen last" records every opened module, and the dead duplicate Layouts button was removed. Workflow `text_size`/`link_set` now reach the server.
- Removed dead helpers and stale comments. Added 5 regression tests; 248 tests pass.

## Unreleased — Search audit
- **Four documented search operators were completely broken.** `IN`, `INTERSECTS` and their `NOT` forms called `span()`, which was never defined, so every such query failed with NameError. It now converts a term position into a character range.
- **String booleans and limits were wrong at the API boundary.** `?match_case=false` and `?snippets=false` were silently enabled because `bool("false")` is true; `limit=-1` meant "all but one" or an unbounded scan. Both now use the shared flag/bounded-int helpers, as do notes, clause and media endpoints.
- **Analysis described a different result set** from the one on screen: it re-sent the raw query and all modules instead of the resolved passage scope and translation filter. It now analyses exactly the displayed query and carries a token so an older analysis cannot repaint a newer search.
- **Every result's "send to…" button threw** because it called a bare `sendTo` that only exists as `Search.sendTo`. Fixed, and the labels are escaped before the menu renders them.
- **Sentence-diagram "Export" was hijacked** by the "Open it" handler, which was a no-op. Each button now owns its own handler.
- **Templates, gallery and workflow searches were ignored in Morph** because they inject a query into the main box, which that type never reads. They now switch back to All first.
- **"Showing the first 400 of 5057" had no way to reach the rest.** A "Show N more" control now grows the result window; per-type totals also use the server's real count rather than the page length.
- **Documents results had blank snippets** (read `preview` instead of `body`); Books results opened the module's default location instead of the matched reference; the Maps type filter was a dead control; the click-link button was hidden in seven of eight search types; duplicate "open only this" buttons and false "Saved" toasts were fixed.
- Backend honesty: `notes/list` filtered *after* LIMIT so older matching notes were invisible; `factbook_search` and `search_synopsis` treated `%`/`_` as wildcards; media API failures returned `ok:true` with an error; analysis facets were presented as exhaustive when bounded; visual-filter truncation was recorded then discarded; clause search accepted a chapter it never used. All fixed, with a warning for requested-but-uninstalled modules.
- Removed dead search helpers and stale code. Added 3 regression tests; 243 tests pass.

## Unreleased — Settings audit and in-place updates
- **Check for Updates now updates this installation in place.** It no longer opens a browser on an AppImage. New local endpoints check the release, download the source archive that every release publishes, stage it, and copy only app source files over this tree. The database, modules, appearance, credentials and virtual environment are never touched; every replaced file is backed up under `data/backups/app-update-*/` with a manifest, and the app restarts itself. The About modal explains this and requires an explicit confirmation. The `checkForUpdates` shim that only opened a browser was removed.
- **Passage guide Save was throwing** `on is not defined` and never saved anything; fixed. Reset now checks the response before claiming success.
- **The Logs report flow was broken** — the device-flow poll called `_fileIssue(title, body)` with variables that did not exist, so every successful poll threw. Title and body are now passed through, polling stops on Cancel/Escape/success, duplicate reporting is guarded, and the Clear/Close buttons work on an empty log. Missing `r.ok` checks no longer show "Nothing logged" on a failed fetch.
- **The three AI chat toggles were inert** (Use my library, My own material, Deep research): they changed the checkbox but never saved. They now post to `ai/settings` and revert on failure. AI settings gained response checks, request tokens, and a live `max_sources` update; `deep_research` now has a default.
- **API settings** kept losing the selected category because the response replaced the object holding it; the selection now lives outside the response. Failed loads and mutations are surfaced instead of rendering `undefined` or reporting false success.
- **Sync UI** no longer reports "turned off" when the server refused; it stops claiming everything synced when the module check failed, rejects empty passphrases, and honours the metered-connection policy on a manual press unless you explicitly choose "sync anyway". The label now says "Skip sync on metered connections" because the check reads metered state, not Wi-Fi type.
- **Read aloud settings** now cap and cancel voice-install polling, check job errors, escape voice names, and disclose the internet requirement. Appearance values are escaped and numbers clamped. Appearance is finally included in backup exports.
- **API exceptions are now written to the app log**, so Settings → Logs really does show endpoint failures. Reset now removes credentials, the error log and backups as well as the database. TTS checks the local model cache before loading, so an offline status call cannot hang.
- Removed dead code: `tools-catalogue.js` orphaned sync comment, `.sync-chip` CSS, `tts.available()`, `sync.configured()`, unused parameters and fields, and stale comments about merge-based sync and bundled appearance. Updated labels/docs to match what the code does.
- Added 11 regression tests; 240 tests pass.

## Unreleased — Check updates
- **Check updates can now see seeded modules.** It joined on `store_item.module_id`, which seeds and restores never set, so 33 of 40 installed modules were invisible and the button always said "up to date". The link is rebuilt from the installer's `repo-item` naming rule on each check.
- **It now admits what it cannot check.** Resources whose catalogue records no version are counted separately; the button reports "Nothing to update among the resources with recorded versions. N more could not be checked" instead of claiming everything is current. The response also carries `unchecked`, examples and an explanatory note, and the update confirmation carries the same caveat.
- Checksum detection was considered but is not possible: no installed module or catalogue row records a checksum.

## Unreleased — Library and Store audit
- **Prioritise saves no longer wipe favourites.** The `library/priority` endpoint also called `set_favorite(id, false)`, so every reorder silently deleted the reader's favourites and wrote sync tombstones. Priority and favourite are now separate endpoints.
- **Fixed SQL injection** in `library.list_all` — the `order` parameter was concatenated straight into `ORDER BY`. It is now whitelisted. Query-string `installed_only=false` is parsed as a boolean; `limit`/`offset` are validated and clamped on library, store and word-list routes.
- **Store filters now work past the first page.** `installed_only` was applied in Python *after* SQL `LIMIT`, dropping installed items that sorted later; it is now in the SQL predicate. `total` is counted before limiting, with `returned`/`has_more`, and facets are computed honestly. Added a request token so fast filter changes cannot be overwritten by older replies.
- **Removed 34 duplicate catalogue IDs.** Eighteen Latin Fathers works (Confessions, City of God, De Trinitate…) shared one id per volume, so only the last survived and installing one fetched another's text; the CCEL "fragments" collision is fixed too. The builders now derive ids from the work file, and a regression test asserts every catalogue id is unique.
- **Install, re-install and update flows** now check job errors, bound polling, hide spinners, refresh the store on "already installed", and count failures honestly instead of reporting false success. Removing a repository no longer forces deletion of installed modules — that is an explicit opt-in checkbox.
- **Module removal** refuses duplicate removes, writes a sync tombstone so a deliberate removal stays removed, and deletes the work directory after a failed install. Download URLs must be HTTPS.
- **Dead ends cleaned:** "Linkable: N" now opens a modal, the inert Licence facet chips became a plain breakdown, `Library.filtered()`, an unused variable and parameter, and a dead assignment were removed. Fixed the priority-rule remove link (duplicate `class`, no handler on new rows), the Catalogue format select, Store "Open" not switching views, subject chips reading the wrong field, `javascript:` URLs in attribution/source links, and missing `r.ok` guards that produced confident-but-empty panels. Attribution copy no longer overstates licences for local imports.
- Added 6 regression tests; 231 tests pass.

## Unreleased — Study tools audit, group 2 (Text tools)
- **Copy Bible verses copied the whole chapter, not the verse.** `span:'verse'` was accepted but ignored by the reader. It now resolves the reference to an exact unit key, uses the Bible on the focused pane (or any installed Bible instead of assuming KJV), and uses the app's clipboard helper with its fallback.
- **Visual filters failed silently.** Save/delete/toggle discarded the server response, so a failure reopened the old list as if it had worked, and open panes kept stale highlights. Mutations now check `ok`, repaint the workspace, and a whole-Bible search that hits its cap before reaching this chapter reports the affected filters rather than showing an empty result. Morph-only filters are labelled `morph:` and `?enabled=false` is parsed as a boolean.
- **Information tool mixed data from every module** that happened to share a verse label, ignored the requested module, and showed duplicated Strong's numbers under "Notes". It now scopes to the chosen installed module and reads the reader's actual notes. Cross-reference labels are human-readable.
- **Books search reported page length as the total**, applied an unbounded `LIMIT` (a negative limit scanned the whole library, a non-numeric one errored), and treated `%` as a wildcard that matched everything. Now returns a true total/`more`, validates the cap, escapes LIKE wildcards, orders results, and exposes matched references as clickable links.
- **Bibliography now uses the shared citation engine**, so the requested style is actually applied and entries missing fields are flagged; explicit module ids no longer bypass the installed filter.
- **Text comparison reports which translations were skipped** and says when only the first verse of a range was compared. Removed modules no longer count as available in `read`, `compare`, visual filters, and the cross-reference panel.
- **Search synopsis samples are clickable** via a returned `sample_ref`, and Insights are honestly labelled "Common words" and "Passage excerpt" instead of claiming AI-style themes and summaries. Empty searches now say so.
- Fixed comma-separated module ids in six endpoints (`a,b` was iterated one character at a time) and added 7 regression tests.

## Unreleased — Study tools audit, group 1 (Explore Scripture)
- **NT use of the OT lost 13 real quotations.** Literal `\n` sequences inside comments in `ntuseot.py` commented out the entry on the same physical line. Restored (173 → 186 references), removed the 12-verse cap that made labels claim more text than was compared, fixed `for_verse` counts, added `offset`/`more`, and dropped unused alias/run constants rather than leaving a claim the code did not honour.
- **Word lists reported wrong totals.** Strong's and morph counts ignored the module filter (90,386 claimed vs 6,157 reachable for H3068 in KJV); results also sorted books lexically, so Genesis came after 1 Chronicles. Counts now apply the filter and join the unit table, ordering follows the canon, and exports report when they were truncated. A stored `limit` can no longer raise a caller's cap.
- **Maps geocoding asked Nominatim for the wrong rectangle** — the Near East box is stored south/west/north/east but was passed through verbatim where lon/lat order is required. Alternate-name search tested list membership instead of substrings, so "banah" never found Abana; fixed, with honest `total`/`more` and a `limit` in the geocode cache key.
- **`Gen 1-3` was parsed as 58 verses instead of 80** because a chapter-only range required both ends to be the same chapter. Fixed in the shared reference parser, which also corrects concordance ranges.
- **Verse memorization:** a card's "review" link opened the first due card instead of that one; review grades did not refresh the due list; double-clicking a grade skipped two cards; the Add/Review buttons did nothing until two requests finished. All fixed, and typed references now resolve to a module and unit key so review shows the verse text.
- **Concordance and NT/OT resource pickers** were built once and stayed stale for the session; they now rebuild on each visit preserving the selection. Added request tokens to prevent older responses overwriting newer ones. Strong's head clicks no longer open a popup that the document-level closer hides in the same click.
- **Word lists:** "Add to word list" from a selection toasted `[object Promise]` because an async call was not awaited; it now names the chosen list. Added request guards, keyboard-accessible references, an honest empty-filter message, reliable delete, and a "showing N of total" note.
- **Maps UI:** inert "+N more" and modern-location pins are actionable, historical-map errors are distinguished from an empty list, calibration markers no longer trigger a second prompt, Enter submits calibration, stale global handlers no longer fight remounts, and dead `Atlas.clearMeasure()` was removed.
- Added 9 regression tests; 218 tests pass.

## Unreleased — Guides follow-up
- Bible facts **Festivals → When** was blank: the data has a `date` field for all ten festivals, but the table asked for `month`. Fixed.
- The **Outline** tab ignored a bare book name ("Job", "Exodus") because its splitter required a chapter number. It now resolves the whole-book response to the canonical book id and chapter 1.
- **Counseling → In your books** entries were visible but inert. They now open the resource at the entry key in a pane, with keyboard activation.
- **Bible Browser** now says what it is (an index of places and installed headwords, not passages), its headword links open the entry rather than pretending to be a Bible passage, and "Open on map" dismisses the modal.
- **Eusebian Tables now contain the real canon tables.** The installed CrossWire module was only a per-Gospel section index — it numbered tables by Gospel, so nothing was ever shared and V–X were empty. A curated, public-domain transcription of the actual ten tables (1,161 sections with their cross-references to the other Gospels) is now bundled from CrossWire's `Eusebian_num` utility module, recorded in `ATTRIBUTIONS.md` and checked by the licence audit. All ten tables render, 306 sections are shared between Gospels, and the health card names its source. Fixed a latent `lookup()` error on canon X rows and expanded verse ranges with split-verse markers (`Matt.10.25b-26a`).

## Unreleased — Guides audit
- **Genealogy "…and N more" is now a real control.** Each conflict group expands independently, refs in those rows are clickable, and the whole list was already in `genealogy/summary` — nothing is held back. Parent/child refs are no longer silently cut to three or two.
- **Scripture links work.** The document-wide `data-ref` router was turning dotted OSIS keys like `1Chr.6.3` into `1Chr 6 3`, which the parser rejects — genealogy and cross-reference links looked fine but always failed. It now passes the ref through unchanged. Bible-facts scripture cells, harmony pericopes, outline refs and configured-guide pericopes are links; duplicate local handlers that fired alongside the router were removed.
- **Backend data fixes.** Cross-references read `outgoing`/`incoming` from `crossref_panel` instead of keys that do not exist (the section was always empty); People and Media now count the full set, honour `offset` and report `more` truthfully; Places, Variants, Grammars and Extra-biblical sections page and count honestly; commentary notes are no longer capped at 60; section limits are clamped. Genealogy edges no longer contain a Python `set` (a latent JSON failure), dead code after a `break` was removed, and conflict `parent_refs` are keyed by id so same-named fathers no longer collide.
- **Dead UI, fixed.** The Morphology tab rebuilt nothing on a second visit (and held a copy-pasted block referencing an undefined variable); outline verse/chapter links had `wire()` defined but never called; word-study/exegetical panes now render the configured guide from `guide/run` rather than passing the guide name as if it were the result; unescaped Strong's/morph codes were escaped; the configured-guide section uses the same fold mechanism as every other section. Added cache versions for the changed files and regression tests for the section paging fixes.

## Unreleased — export labels
- The top-bar Export dialog now names the pane button after the Bible actually open (instead of the opaque "This pane"), calls the passage export "All Panes" because it exports every pane's module, and drops "This view" as a duplicate. The print heading uses the same name.
- Export now offers **one button per open pane**, each titled with that pane's resource (and its current reference) and printing only that pane. A pane behind a tab is selected before it is printed.

## Unreleased — sync transparency
- **"What travels?" in Sync.** A new button beside "Sync now" opens a panel that answers exactly what a sync or backup carries. Its data comes from `sync.scope()`, derived from `KINDS`, `SETTINGS_ALLOWLIST` and the backup behaviour in `gbz.py` — the UI keeps no second copy of the lists. It states plainly that AI conversations, usage and API keys are excluded from ordinary sync (encrypted AI-inclusive backup only), that AI *settings* do travel, that deletes need the opt-in and tombstones are kept 90 days, and that standard sync archives are plaintext unless encryption is on.
- **The encrypted AI backup is now reachable.** The Backup card has an "Export with AI data…" button that asks for a passphrase and calls the existing `backup/export` endpoint, so the panel's claim about where private AI data goes is a door the reader can actually use.
- Corrected the Sync summary copy that claimed appearance and AI settings were in an ordinary backup. Updated the stale docs that said encryption was deferred and that AI data was unconditionally in a `.gbz`.
- Added tests tying the panel to the source-of-truth lists and to the AI/deletion/encryption facts.

## Unreleased — connection audit fixes
- Fixed the reference matching behind the new verse connections: whole-book and whole-chapter citations ("Isa", "2 Kgs 24") and shorthand lists ("Gen 21:1–24; 26") now resolve correctly, and book/chapter wildcards are honoured in ranges. Gazetteer and genealogy references are parsed once and cached, and chapter-level passage lookups match the whole chapter.
- The plan day panel now has the same Study… menu as the Today card; search results can send to tools from both the list and the analysis grid; the command palette no longer lists every view twice and follows keyboard navigation; the export dialog reuses the passage exporter and prints the focused pane. Search-result map links now resolve the verse's place through `study/verse`, and Timeline links open the scoped event card.
- Added regression tests for whole-book refs, shorthand lists, ranges, chapter-level gazetteer lookups and genealogy keys.

## Unreleased — connected tools
- **Search results → tools.** Each result has a "send to…" menu with Word Study, Concordance, Passage/Exegetical Guide, sermon research, map places and Timeline.
- **Reading plans → study.** The Today plan card has a "Study…" menu: Passage Guide, Concordance for the chapter, or a search over the day's passages.
- **Verse → geography / history / people.** The right-click menu has a "CONNECT THIS VERSE" group. Places use the gazetteer; Timeline uses a new `timeline/at` lookup by cited passages; Genealogy validates fact-book names against the graph. Fixed two lookups that made these misleading: `places_at` no longer matches on the numeric tail of a different book, and `_people_in` parses genealogy keys instead of comparing formatted strings.
- **Panes over modals.** The word-study modal offers "Open in a study pane", and guide modals offer the same, reusing the existing pane renderers.
- **Ctrl/⌘+K command palette** searches every view and tool and calls its existing click handler.
- **One Export / print door.** A topbar button opens a small dialog for passage, notes, the current view or the focused pane, reusing the existing exporters and printer.

## Unreleased — external AI providers only
- **The bundled on-device AI is gone.** No model is downloaded, stored or loaded, and the Local/Hybrid modes, their fallback flags, the "Prepare on-device model" control and the semantic index are removed. The Assistant still starts opt-in via `ai_enabled`; setup is now one step — enable it and choose a provider. External providers remain: Ollama, LM Studio, llama.cpp, OpenAI, Anthropic, Groq, Google AI Studio and OpenRouter. Stale settings from an older install are ignored on read. Schema v8 drops the retired `ai_embedding` table. Model caches and the torch/transformers/optimum wheels were removed from this install.
- **Clean sweep.** Removed the unused embedding fields from the provider model, the no-op `semantic` parameters threaded through retrieval, the dead `wordtip` endpoint and helper, the unreferenced SermonCal and PassageAnalysis views with their CSS, and several orphaned comments/helpers. Corrected remaining stale documentation. No user data was changed.

## Unreleased — full-app audit fixes and find-in-pane
- **Find in this pane.** Every reading pane now has a compact find box; Ctrl/⌘+F while reading searches the open passage instead of leaving for the library search. Matches are highlighted, counted, and steppable with Enter / ‹ / ›.
- **Study buttons follow the selected verse.** Study, Compare, Info, Interlinear, Merge and Copy resolve the passage at click time rather than using the chapter's first verse.
- **One context menu per verse.** A right-click on a verse no longer bubbles to a second, poorer menu that replaced the word-study and note items.
- **Tag toggling works after the first change**; the picker now reloads the passage it was tagging, not an empty one.
- **Search filters are live.** Bible translation/passage, book collection/type, and media source/licence now reach the search; empty selects are populated from the installed library and the media service. Word clicks reset to plain library search.
- **Parallel resource buttons keep the passage** when cycling translations instead of opening at the next Bible's first chapter.
- **Reader navigation race fixed.** Stale reads can no longer overwrite a newer pane cursor; pane find highlights are cleared on repaint.
- **Course progress** actually saves (missing `completed` parameter); the lesson-complete button now checks the result.
- **Passage Guide People** searches the verse text, not the reference string; the parallel-harmony section filters to the current gospel.
- **Catholic daily readings** query the correct `module.id` column; **Bible Sense Lexicon** accepts a bare word; unsupported export content types are refused instead of producing empty files; notes export reads the `note` table.
- **Licensing is stricter.** GFDL and "freely distributable" are no longer treated as public domain; a Public Domain claim with no publication year is refused; in-file licence/copyright wins over catalogue metadata; unstated licences on local imports are recorded honestly.
- **Genealogy, backup and import hardening.** Person views no longer crash when no English Bible is installed; backups bound declared member sizes; POST bodies are capped; module folders from a restored DB cannot escape the library; SWORD zip scratch directories are cleaned up; failed installs prune stale Strong's entries; custom reading plans sync.
- **Smaller fixes.** Greek digraph transliteration, roman-numeral lookup, sniffing `.bzz2` / `.osis.xml`, duplicate IDs and global key listeners, escaped Strong's values, persisted Visual Filters toggle, and stale documentation about offline catalogues, AI setup and backup encryption.
- **Removed modules no longer pose as installed.** A soft-removed module keeps its row and every note, highlight, card, collection, list entry, workflow step and pane that references it — nothing is deleted. A shared `library.get_installed()` resolver (and a `modLabel()` in the UI) makes those personal records say "removed" instead of showing a stale resource name, a dead "open" link or a bogus "Continue" card. Regression tests lock in both the retention and the honest labelling.
- **Both Visual copy buttons now save a real PNG.** Tools → Visual copy used to show box-drawing ASCII text; it now draws the verse with the same shared `VisualCopy` renderer as the pane's Visual button. The backend supplies the verse text (the ASCII preview remains for text-only callers).
- **The two canvas systems are one.** The old setting-based canvases are migrated once into proper board rows (idempotently, without deleting the original setting), so headings, verse cards, arrows and even unrecognised elements survive. Boards gained `module_id` (a verse card reopens its own translation) and `data` (original element JSON), and a **Heading** card kind. The Dashboard's Canvases list now opens the same board UI as the Canvas view — one renderer, one save path. Schema is v7.
- **No more "database is locked" on ordinary reads.** Every new request thread used to re-run the whole schema DDL and a `BEGIN IMMEDIATE` migration check, so reads took a write lock and contended with each other and the indexer. Schema is now built only for a new/partial database, migrations only when the version is actually behind, and the two post-v6 indexes moved into a migration. Regression tests cover a read holding up while another connection owns the write lock.
- **Recommended starter modules install again.** A stricter licence check had hidden every bundled catalogue item that omits a publication year, and a shadowed `library` import made installer cleanup raise `UnboundLocalError`. Bundled curated catalogues now count as the provenance for their public-domain claim; unknown repositories remain strict. All 39 recommended items are offerable again.
- **Clean startup on a fresh library.** The positional-indexer status was read before its tables existed; `pos_meta` is now created before the worker starts, and the status helpers tolerate an early read.
- **Recommended-set prompt stops repeating.** Status now counts installed modules by their deterministic ids instead of requiring a `store_item` row, so a seeded/restored library is recognised; a clean install run also dismisses the prompt. The right-click menu has a **Topics: word** item again, grouped into THIS WORD / THIS PASSAGE / VISUALISE / OPEN IN STUDY PANES / COPY & CITE / PERSONAL & SAVE, and word detection falls back to the clicked word or selection when the caret API is unavailable. Underlined-name clicks are unchanged.
- **One sermon library.** Study Tools "Sermon import" and "Sermon documents" used a private `sermons` table, so imported sermons never appeared in Sermon Manager, Sermons, Sermon Editor, Documents search or backups. Both now use the same `note` rows as the Manager; existing legacy sermons are migrated once, without deleting the originals. Imported multi-line text also keeps real newlines.
- **Sermon Manager links work.** The Sermons "edit" link was bounced back to the home tab because `App.show()` reset the tab it had just set. The editor also hid the manuscript text of a plain imported sermon and silently ignored edits to title/reference/text; it now shows and saves all of them. "Unschedule" no longer writes an empty-date calendar entry.
- **One date picker for the whole app.** A new reusable `DatePicker` provides a month/year calendar with Today and Clear, emitting canonical `YYYY-MM-DD`. It replaces the free-text sermon date and the two `prompt()` dialogs, and is attached to devotion dates and prayer answered dates. Plan pace gained a "pick finish date" button, and the devotional pane's own month grid now has direct month and year selectors. Sermon scheduling now writes both the calendar and the note so the Manager and Editor agree, and rescheduling moves the date instead of duplicating it.
- **Word definitions now reach headword dictionaries.** A new definition lookup combines a Strong's gloss with headword entries from Dictionary/Lexicon/FactBook modules, so Smith's, Easton, Webster and TIPNR answer a word click or hover. The Strong's superscript opens a definition popup (not a modal) with a "Full word study" button; hovering a tagged word shows dictionary glosses; the right-click menu has a **Dictionary: word** item; a morph code shows its decode on click instead of opening a broken Word Study pane; and `openWord("love")` resolves a surface word through the marker table. Topics search now includes dictionaries, and the dead `_FACT_ROLES` table that contradicted the code is gone.
- **Topics sections reordered.** Dictionary now follows Name directly (Name → Dictionary → Article → …) instead of appearing last, so the lookup reads naturally: a one-line name meaning first, then the full headword article. The generic guide toolbar was removed from the Topics popup, so it now reads Lens → AI answer → sections; that toolbar's guide-type selector used to default to "Passage guide" and sent the term to the passage endpoint when changed. Guide editing and switching remain in the Guides view and guide modals.
- **Outline dictionaries are readable.** Nave (and other `→ Heading  refs` sword outlines) now render as a styled list with bold headings, tidy reference punctuation and clickable passages, instead of raw arrow glyphs and ragged whitespace. Entry summaries show the outline's headings rather than a truncated reference chain. Stored text is untouched. **"See also" cross-references are now links** that open the named entry in the same module.
- **Dead links fixed.** Passage Guide cross-references and map gazetteer passage chips now carry real handlers and open the passage in the workspace; the notebooks "show" link, which had no filter behind it, was removed.

## Unreleased — word notes, reader topics, guide meaning and conflict choices
- **Word-level notes.** A note can be anchored to an original-language word (`meta.anchor_strongs`) from the word menu; it is marked on that word in every translation that tags it, with no schema change. Tagged words now carry a word ordinal (`data-p`), so a note can be pinned to one occurrence of a Strong's number rather than every occurrence in the verse.
- **Reader topic tags feed Topics.** Your own verse tags now appear as a "My topics" section in topic/fact guides and in the verse's topic list, alongside published FactBook articles but labelled as yours.
- **Conflict choices on restore.** Preview lists differing records with both hashes; choose **Keep mine** or **Take theirs** per record. The client sends only ids and choices — the archive is re-read and every record re-verified server-side.
- **Semantic guide retrieval.** When the provider could embed, guide sources were re-ordered by meaning as well as the guide's own order, renumbering citations. (Superseded by the external-AI-only change above.)
- **Browse builder** now has rows for clause roles, morphology features and `~word` fuzzy matching, generated from the engine's own syntax.
- **Analysis export** to CSV or Markdown, including facets, entirely in the browser.
- `tools/bench_search.py` measures the optional Rust core against the Python fallbacks — there were no numbers before.

## Unreleased — structured search, analysis, sync and AI hardening
- **Structured morphology.** `morph:` requests are decoded to grammatical features and resolved to exact tags instead of `LIKE '%fragment%'`. Scheme prefixes (`robinson:`, `strongMorph:`) now decode correctly, and the documented `morph.g:` / `morph.h:` forms work. Lemma search was broken (it queried the morphology table) and now folds accents and case. A **pronoun resolver** links third-person pronouns to a single compatible name in a short window, marked as inferred with an **Inferred** toggle; its hand-checked set scores 1.000/1.000 via `tools/eval_coref.py`.
- **Fuzzy `~word`.** A typo is replaced by the most likely spelling in the library's own vocabulary, with the substitution shown in the search warnings.
- **Analysis view.** Search results can be read as a sortable grid with a **Resolution** column and clickable facets that drill back into the search. Rows can open a word study, concordance, passage guide or stored syntax tree.
- **CoNLL-U treebanks.** A `Syntax` module enables `subject:` / `object:` / `verb:` / `role:` searches; the reader's scope now applies to guides and their AI, and a follow-up carried into the assistant keeps that scope.
- **AI guide improvements.** The guide is gathered once and shared by the questions call and the overview answer; suggested questions are generated after the overview instead of competing with it. Each Topics entry has a **Summarise** button. Citation chips briefly mark the passage they open.
- **Deep research.** Opt-in setting and per-question switch: maximum source budget, always a second retrieval pass, and forced reference resolution, without extra provider calls.
- **Sync hardening.** Real tombstones (opt-in on restore), manifest integrity digest including tombstones, app-version warnings, named conflicts, bounded WebDAV retries and `Retry-After`, a working in-app auto-backup timer, and one-click reinstall of modules a restore reports as missing. Restore remains additive and best-effort by default.
- **Reliability.** Strong's counts no longer double on re-import; re-imports clear stale vectors; the library generation is bumped when content is removed. Parser state is per query, broad marker lookups are chunked, and a suite of regressions was added.

## Unreleased — opt-in AI + retrieval quality
- A fresh install now has **no AI features at all**: the Assistant tab, Ask AI, selection-card AI actions, passage-guide AI and sermon research are absent until the reader enables AI in Settings → AI Assistant. One setup choice: enable the Assistant and choose a provider. No model is downloaded; the same page can disable AI again.
- All `ai/*` and `webresearch/*` endpoints (including the streaming answer) are gated server-side, with setup endpoints as the only exception. Startup skips AI warm-ups while disabled. In-app installs target a writable `data/venv`, and `localai` finds wheels there or in the legacy `.venv`. `GBIBLE_VENV_REEXEC` replaces the old dual-use of `GBIBLE_VENV` as a boolean.
- The assistant now resolves named people and events to likely passages before searching, and reads those passages in full — so a person in one verse and the reason a few verses later both reach the model.
- Added one extra retrieval pass when the first sources barely cover the question.
- Drafts are now audited by a different provider when one is configured. Added UI controls for the new switches (`Settings → AI`).
- Database schema is v8 (the retired semantic-index table is dropped).

## 1.0.1 — backup and update hardening
- Hardened backup credential handling and protected encrypted backup operations.
- Added backup security coverage and checks for transient Store seed failures.
- Improved Gutenberg seed retry behavior for temporarily unavailable resources.
- Updated the README with the latest app and update information.

## 1.0.0 — out of beta

### Backups, the G-Bible way — one mechanism, .gbz
- Sync and backup are now the same thing. **Settings → Synchronization** has one artefact, `gbible-backup.gbz`, written to the target configured there — a folder on this computer, WebDAV, or Nextcloud — and restored from the same target. The interval worker and the network policy (Wi-Fi only) apply to it as they did to the old v1 sync.
- Restore offers three sources: **From this computer…** (any `.gbz`), **From WebDAV** and **From Nextcloud** (available when configured; they GET the same file sync wrote). Restore is additive: nothing is deleted, nothing is overwritten — identical records are skipped, differing records keep yours; deleted markers in the backup are ignored.
- The `.gbz` carries AI settings, API keys, AI conversations with turns, saved morphological searches, and AI usage history (which restores only onto a machine with no usage history — counters can't be summed without double counting). Modules are not copied by design; G-Bible names the ones it expects so the Store can reinstall them.
- The standalone "Create backup (.gbz)" download button is gone — Sync now is the backup action. The .gbz offline-restore tool (`tools/restore_backup.py`) is unchanged. Sync exports *and* pulls through one code path.
- **The file picker for restore now shows folders + `.gbz` files only** — hidden entries and all non-backup extensions are filtered, server-side.

### First-run tour
- A short guided tour of the top bar shows itself once, on first launch. It can be replayed any time from About G-Bible → "Take the tour".
- New: "Get started in 5 minutes" and "Known issues" docs, linked from the README ([Getting started](docs/GETTING_STARTED.md), [Known issues](docs/KNOWN_ISSUES.md)).
- Still-settling components carry an "Experimental" pill: the Assistant tab, AI providers, Synchronization.
- Unit tests added (parser → span table → render round-trips; database migrations), wired into CI ahead of the seeded self-test and browser smoke. The seeded full self-test is green (174 passed, 0 failed).

### The Words of Christ, rebuilt
- The red-letter feature was removed and rebuilt on the Bibles' own markup — no corpus, no guessed spans, no whole-verse colouring.
- USFM: nested \wj marking now carries red onto the inner \w words themselves (the "one word at a time in red" bug is gone).
- OSIS: `<q who="Jesus">` marks with Strong's words inside it, narration stays plain; milestone-style `<q sID=…/>…<q eID=…/>` (used by the open-bibles KJV) is supported too.
- e-Sword `<red>`/inline red markup renders.
- Uploads of OSIS/USFX and other sniffed formats now flow through the same working parser — not just Store downloads. Re-deriving a module from its own source is one command: `tools/reindex.py`.

### Parsing fixes
- The OSIS importer was silently discarding translator-added text (`<transChange type="added">the son</transChange>`), which gutted Luke 3:23-38 and left the genealogy tool with an empty Adam lineage. Fixed — the whole chain from Jesus to God reads again.
- Unit-test gate now runs before the seeded self-test in CI.

### Reliability and hygiene
- Unbounded process-wide caches in the search engine are now capped (IDF, phrase positions, IDF, headwords, surface keys) — long sessions no longer grow without limit.
- `target/` covered by .gitignore at any depth (rust/target was being flagged as uncommitted material).
- Genealogy: KJV spellings now fold correctly (Salma/Sala → Salmon; Abia → Abijah) — the 1 Chronicles 3 chain resolves.

### Logs
- New **Settings → Logs** view lists every error G-Bible has logged — the server, the sync worker and the renderer. A red **N errors found** pill sits in the top-right header, to the left of the module count, and links straight to the Logs view.
- Errors from the app itself only — browser- and extension-side faults are not logged. Entries are capped, paths normalised, and personal data is never captured.
- **Clear logs** empties the log and hides the pill. **Report this error** files a real GitHub issue on the G-Bible repository with version, source, message and stack. A one-time device authorization on github.com/login/device ties the report to your account — no credentials stored here, no anonymous filings.

### Optional Rust performance core
- Optional PyO3/maturin Rust extension for Unicode tokenization, normalization, conservative stemming, HTML/XML entity decoding, whitespace normalization, positional-index varints, and spelling-distance calculations.
- The Python search, indexing, and markup hot paths use the native code when installed; Python implementations remain as automatic fallbacks.
- Linux build instructions; `python run.py --rust-status` reports what's active.
- Database schema and resource formats unchanged.

### Interface redesign
_(carried forward from 0.9.8 — included here)_
- Modern, cohesive UI: deep slate surfaces, indigo accent, unified component system
- Consistent view headers across all 23 views
- Keyboard shortcuts (⌘1–⌘5) on main navigation tabs
- Sectioned context menus: Quick Actions, Word & Topic Study, Passage Research,
  Open in Study Panes, Personal Study
- Keyboard accessibility preserved (arrow keys, Home/End, Escape, focus return)

### Parallel Bible reading (milestone 1)
- Translation switcher in each Bible pane — switch translations while preserving
  pane, tile, link set, and reading position

### Saved workspace restoration (milestone 2)
- Restored workspaces sync linked panes to the same passage on load
- Named layout save/restore via the Layouts dialog

### Search reliability (milestone 4)
- Fixed BM25/IDF bugs: corpus stats validated against the unit table
- Search totals no longer truncated across pagination

### Resource installation (milestone 3)
- 15 modules installed through the Store workflow (Bibles, commentary, FactBook,
  lexicons, dictionary, atlas, map, devotional)

### Devotional creator
- New tool under My study that turns any installed Bible or chaptered book into
  a daily devotion: pick the whole Bible, the Old Testament, the New Testament
  or an individual book or chapter, pick a start and finish date (a month
  dropdown fills the finish date), and G-Bible builds the day-by-day portions.
- Bibles split by chapter, never mid-chapter, balanced by word count; other
  texts split at sentence boundaries, never mid-sentence.
- The created devotion renders real chapter headings (e.g. Genesis 1 on its own
  line) and preserves line breaks, so the daily entry reads as headed sections
- The result is a real devotional module (title, reference and full text per
  day, MM.DD keys), so it appears on the Today screen and opens in panes like
  any other devotion; created devotions can be reopened or deleted in the tool
- Created devotions open in any pane with the day's entry, and can be jumped
  to any date with a date picker and day arrows

### Reader
- The raw `MM.DD` key box in devotional panes is gone; devotional panes are
  built from the same toolbar as Bible panes — only the picker is a month
  calendar (a devotion has no books and chapters).
- Removed the "Through the Bible · day N" ribbon chip from Bible panes, and
  the endpoint and helper behind it
- Read Aloud no longer fails silently when the machine has no speech voices;
  it says so instead
- Yellow highlighter marks had no rule of their own; the default `.hl` fell to a
  dark olive accent that disappears on the dark theme. Added the missing
  `mark.hl-yellow` rule matching the other four colors.
- Notes are linked to their verse across every module that contains it — Bible,
  commentary, devotion — not just the module they were written in.
- Devotional panes render exactly like Bible panes: each copied verse is its
  own `.verse` with a blue superscript number linking to the verse popup, the
  verse text is clickable (selecting just it), word-study on the copied Strong's
  markings works in place, and Read Aloud reads verse by verse, marking each
  as it goes. Chapter boundaries get a rule and their own heading.
- The created devotion now stores each passage's markup span table and verse
  keys verbatim, so Strong's numbers, notes and highlights
  all ride along from the source Bible.
- Devotional panes were rebuilt around the verse reader: one item per verse,
  chapter headings, and the full Bible-pane toolbar (copy, SRS, Mem, Study,
  Passage, Compare, Visual, Read aloud).

### Under the hood
- Database integrity: zero foreign-key violations
- Python compilation, JavaScript syntax, and database migrations all pass

## 0.9.0 — initial public beta

First public beta release of G-Bible: an open-source, offline Bible study application.
- Multi-pane tiled workspace with link sets (A–F) and milestone-intersection linking.
- Real search query language with FTS5, positional index, and BM25 ranking.
- Module browser and installers for SWORD, USFM, USFX, OSIS, e-Sword, EPUB, ThML and plain text.
- Version merging, concordance, topic guide, Topics, Passage, Maps, genealogy, and read-aloud.
- Citations and export (SBL, MLA, APA, Chicago, Turabian, BibTeX, RIS, PDF/RTF/HTML/Markdown/text/CSV).
- Optional read-aloud voice via `.venv` (`tools/install_voice.py`); core uses only the Python standard library.
- Store catalogues for 9 repositories, filtered to freely redistributable material.
- Sync (WebDAV / Nextcloud / local folder), API settings for 47 services, AI assistant and translation providers (opt-in).

See `README.md` for full documentation. Report issues on the project's GitHub page.