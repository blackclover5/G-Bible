# Accessibility

## Keyboard

- **Tab / Shift+Tab** move through the interface. Focus is visible on every control, including form fields.
- **Enter or Space** activates verse numbers, a selected verse, pane tabs, the `+` tab, pane close buttons, search results and fold headers.
- **Shift+F10** on a verse or a pane tab opens its context menu without a mouse.
- **Ctrl/⌘ K** opens the command palette; ↑/↓ choose, Enter runs.
- **Esc** closes a modal, a menu or a popup and returns focus to what opened it.
- Alt+K (the skip link) moves to the main content. `?` lists all shortcuts.

Modals contain focus inside the dialog; the rest of the page is inert while one is open.

## Screen readers

Navigation is a labelled `<nav>`. Toasts announce as status or alert, and the
library status, plan counts, search hints, AI notes and modal titles are live
regions. Form controls have accessible names. Search results and fold headers
are announced as buttons with a state.

## Reading and contrast

Four themes: dark, light, sepia and high contrast. Text on accented buttons is
chosen per theme for readable contrast. Body and heading fonts and sizes are in
**Appearance**, and the app respects the system reduced-motion preference.

## Reporting a problem

**Settings → Accessibility check** is a mechanical audit with two modes:
*Check all views* walks every view and the main dialogs; the default checks the
page in front of you. It reports, with severity grouping:

- unnamed controls, duplicate ids, images without alt text, click-only elements with no keyboard path;
- ARIA references that point at missing ids and ARIA state that disagrees with the DOM;
- document structure (language, main landmark, heading order);
- live regions on async status nodes;
- a visible `:focus-visible` outline rule;
- text contrast against the actual computed background, sampled across the page;
- controls whose effective touch target is too small.

The report can be copied. Passing it does **not** mean the app is screen-reader ready — it means the mechanical checks found nothing.

If something is unreachable by keyboard or silent to a screen reader, say which
view and which control in an issue — the static checks only guard the controls
they cover, and a real screen-reader pass is always welcome.


## Browser accessibility audit

A Lighthouse/axe accessibility audit was run on every main view:
Home, Workspace, Search, Guides, Library and Sync all score **1.00**.
Workspace scores **0.97**, with one remaining `target-size` finding on
inline cross-reference links in commentary text. Those links are exempt under
WCAG 2.5.8's inline-text exception and cannot be made 24 px tall without
breaking the sentence, so they are documented rather than distorted.

The browser accessibility tree was also inspected: landmarks, named tabs and
comboboxes, `aria-pressed` states and the focus order are intact. Focus order
has no positive `tabindex` outliers and no unnamed focusable controls.

To keep this true after future UI changes, run
`.venv/bin/python tools/accessibility_audit.py`. It boots the app against a
small fixture, runs axe-core over all eight main views, checks the Chromium
accessibility tree for unnamed controls, and repeats the colour-contrast check
in every theme. It runs in CI alongside `tools/browser_smoke.py`, which
exercises the keyboard-first navigation described below.

All four themes (dark, light, sepia and high contrast) keep every text token at
4.5:1 or better against every surface. Appearance also allows body text from
13 to 32 px and headings from 14 to 40 px; browser zoom remains available.

### Manual screen-reader pass

Automated checks cannot replace a real screen reader. On each platform, walk
this short list with a screen reader such as NVDA or VoiceOver:

1. From Home, Tab through the top navigation: every button announces a name
   and the selected view announces its state.
2. Open Workspace: pane tabs announce their titles and selected state;
   Shift+F10 opens the pane menu and Escape dismisses it.
3. In a Bible pane, Tab to a verse, then Enter to select it. Ctrl+Enter opens
   the reference popup. Confirm announcements are not duplicated by the verse
   number link (it is `aria-hidden`).
4. Run a search: the result count is announced through the live region, and
   each hit reads its reference and snippet.
5. Open a modal: focus enters it, Tab stays inside, Escape closes it and focus
   returns to the control that opened it.
6. Open a recording with a transcript: the Transcript disclosure is reachable
   by Tab and its text reads as ordinary paragraphs.

Report anything silent, mislabelled or duplicated with the view and control in
an issue. Recordings from external manifests only have captions when the
manifest supplies a `transcript` string; G-Bible never invents one. Any
recording can also be given a transcript locally with **Edit transcript** in
the player, including optional timed lines (`0:12 the words spoken`) that
highlight in step with playback.

## Screen-reader details fixed

The dialog title is no longer also a live region (it was announced twice), and
the never-written workspace status node is gone. Workspace tabs now point at
real `tabpanel` elements, decorative SVGs are hidden, table headers carry
`scope`, and the verse number is a non-focusable span so a verse is a single
announcement. When the translation service is unavailable, the interface falls
back to English *and* declares `lang="en"` rather than claiming a language it
is not using. The accessibility audit checks all of these mechanically.


## Keyboard-first navigation

Hold **Ctrl** and use the arrow keys to move a blue selector to the nearest control or verse. The selector does not type into a text box — it only highlights it. Press **Ctrl+Enter** to activate the selection: a text box then receives focus and becomes typable, a button is clicked. Releasing Ctrl clears the guide while keeping normal typing untouched. Arrow and Enter work normally throughout the app, and **Ctrl+Alt** opens the same context menu a right-click would on the focused item — verse, pane tab or result — navigable with ↑/↓ and Enter. On a plain area it opens a small general menu.

The full list is always available with **?**
