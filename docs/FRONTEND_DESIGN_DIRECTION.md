# ClaimTrace Frontend Design Direction

## Product experience

ClaimTrace should feel like a focused research workstation: calm, precise, evidence-first and suitable for long reading sessions. The interface should make the relationship between a claim, its cited publication and the passage supporting it immediately understandable.

This is a redesign brief for the next frontend implementation phase, not a claim that the current UI already meets these requirements.

## Visual principles

- Use an editorial, research-tool aesthetic rather than a generic SaaS dashboard.
- Keep a warm neutral canvas, near-black typography and one restrained cool accent (deep teal or blue). Reserve green, amber and red for meaningful verification states.
- Use typography, spacing, hairline dividers, subtle surface changes and alignment to create hierarchy.
- Avoid repeated rounded cards, large gradients, glassmorphism, excessive shadows, decorative blobs and oversized metric tiles.
- Use motion only to communicate state changes: navigation, progress, expanding evidence and completed verification.
- Keep evidence text highly readable, with comfortable line length and clear citation/source anchors.
- Preserve keyboard access, visible focus states, reduced-motion support and WCAG-conscious contrast.

## Application shell

- **Navigation rail:** compact icon-and-label navigation for Verify, Results, History, Evaluation and API. Keep it narrow and persistent on desktop.
- **Command bar:** page title/breadcrumb, document context, global search or command trigger, and service/runtime status. Avoid a tall marketing-style header on working screens.
- **Main canvas:** generous working area with a consistent maximum width and responsive gutters.
- **Inspector:** contextual right-hand pane for settings, source metadata or reviewer actions. Collapse it below the main content on narrow screens.
- **Mobile:** replace the desktop rail with a compact top bar and accessible bottom or overflow navigation.

## Key screens

### 1. Verify workspace

Use a two-column composition rather than a card grid:
- A large writing/editor surface for pasted text, with a clear character count and paste affordances.
- A purposeful PDF drop target with file type/size guidance and selected-file controls.
- A segmented switch for text/PDF and a clearly explained Claim support / Citation existence mode.
- A right-side inspector for live API usage, abstention threshold and model availability.
- One prominent Verify action with a clear disabled, loading and error state.
- Optional sample documents shown as compact selectable rows, not promotional cards.

### 2. Analysis progress

Show a vertical or horizontal pipeline timeline: parsing, claim extraction, reference resolution, evidence retrieval and claim analysis. Each stage should expose current state and a short explanation. Use a live progress state only when the backend can report it; otherwise show honest indeterminate progress rather than fabricated percentages.

### 3. Results and claim review

Use a split evidence-review workspace:
- **Claim index:** searchable, filterable vertical list with compact verdict markers and citation counts.
- **Evidence canvas:** selected claim, explanation, retrieved passages and highlighted matching phrases.
- **Inspector:** cited-paper metadata, DOI/source links, evidence coverage, retrieval provenance, NLI method and reviewer override.
- At the top, use a slim verdict distribution/risk summary rather than a row of large cards.
- Keep the four outcomes legible and textual; colour must never be the only signal.
- Show confidence as an estimate and retain the uncalibrated-score warning wherever relevant.

### 4. History

Use a dense, accessible table or document ledger with filename, date, claim/reference counts, verdict summary and actions. Search and filters should work without forcing users through decorative cards.

### 5. Evaluation

Separate development-fixture results from real benchmark results. Show dataset provenance, sample count, per-class precision/recall/F1, macro-F1, confusion matrix, model/version and evaluation date. Always label hand-authored development data as illustrative, not as independent scientific validation.

### 6. API and About

Use readable technical documentation layouts with copyable code, endpoint groups and a clear distinction between available functionality and planned integrations.

## Component language

Prefer:
- Split panes, resizable or collapsible inspectors, command menus and segmented controls.
- Compact tables, evidence rows, timelines, inline status labels and contextual tooltips.
- Searchable command/claim lists and disclosure panels for secondary detail.
- Highlighted evidence spans with explicit source links and page/section provenance.
- Skeletons and inline progress for genuine loading states.

Avoid:
- A card for every metric, claim or section.
- Decorative charts without a decision-making purpose.
- Fake progress percentages, fake uptime indicators or ungrounded trust scores.
- Tiny low-contrast text for evidence and source details.

## Implementation constraints

- Retain React, TypeScript, Vite, Tailwind and Lucide unless a concrete need justifies a new dependency.
- Build reusable layout primitives and design tokens before restyling each page.
- Keep API contracts and backend behavior unchanged during the visual shell refactor.
- Preserve responsive behavior and all existing workflows: text verification, PDF verification, sample runs, results filtering, reference inspection, history, export and reviewer overrides.
- Add component-level tests for important interactions where a test framework is introduced; at minimum keep the production TypeScript build green throughout.
