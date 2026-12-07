---
name: presentation-artifact-delivery
description: Use when delivering presentation artifacts. Prefer normal client-readable outputs over internal editor-native formats.
version: 1.0.0
author: Hermes Agent
license: MIT
---

# Presentation Artifact Delivery

## When to use
Use for requests to create, export, or hand off presentations, decks, or slide-like artifacts.

## Core rule
The primary deliverable should be a normal client-readable presentation artifact, not the internal working format of the rendering engine.

Examples of acceptable primary delivery formats:
- standalone HTML presentation;
- PDF deck;
- other directly readable presentation outputs.

Examples of secondary / optional source artifacts:
- `.bento.html`;
- editor-native project files;
- intermediate JSON / markdown / outline files.

## Delivery order
1. Build the presentation itself.
2. Export or package it into a normal viewing format.
3. Verify the exported artifact exists and contains the slide content.
4. Deliver the viewable artifact first.
5. Only then, if useful, include the editable source artifact as an optional companion file.

## User-specific lessons embedded
For this user, a request for a presentation means an actual presentation-looking artifact, not an outline, markdown summary, or internal engine file.

If Bento or another slide engine is used under the hood:
- treat it as production machinery, not as the user-facing default;
- HTML/PDF-style outputs should be the primary handoff whenever feasible;
- engine-native files may still be saved for later editing, but should not be the only meaningful result.

## Pitfalls
- Do not hand off only the engine-native file when a normal presentation format is feasible.
- Do not silently downgrade a presentation request into a text outline.
- Do not present markdown as the main deliverable unless the user explicitly asked for text rather than slides.
- Do not stop at a technically valid artifact if it is not legible or presentation-like.
- Do not end with a list of optional next steps when the user asked for turnkey delivery; finish the presentation artifact itself first.

## Redesign and editorial review of an existing PowerPoint
1. Map recurring layouts, palette, typography and hierarchy from a render of the source. Separate design fixes, wording fixes and changes to scope or commitments. For design-only requests, preserve slide order and the full text; for review-only requests, report findings without changing the file. Apply wording changes once requested or approved. Provide an editable PPTX and a PDF of the same revision.
2. For Misha, include a manual pass against his 37-rule checklist when reviewing presentation text. Read the actual checklist (`37-priznakov-dlya-proverki-teksta.md` in his workspace) and extract every slide's visible text, including grouped shapes and table cells. Check slide titles, captions, cards, tables, scope and commercial wording in sequence. Record material findings by slide and rule with the exact phrase and the proposed action. Inspect links between slides too: a deliverable in a detail slide must be accounted for in a summary that promises the full list, and a planning artifact must not read as approval to execute it. Preserve useful technical abbreviations, meaningful lists and recurring navigation labels. Use `humanizer-ru` lint and fact comparison as supplements: its score covers a different checklist and does not establish that the 37 rules or the whole deck were checked.
3. Edit a copy. Drop empty lead-ins and repeated summaries; replace them only when the replacement adds a concrete decision, condition or result. Preserve numbers, commercial deadlines, parties, scope, obligation and degree of certainty. Where the source does not identify a duty, owner or timing trigger, consult the source of truth; if unresolved, report the exact question separately without assigning the obligation by inference. When a commercial clause overflows, first move it into a wider layout block instead of cutting terms to fit.
4. For selective edits to ordinary shapes, update only affected slide XML parts and retain relationships, notes, masters and embedded assets. Concatenate text runs to compare paragraph content, because formatting can split runs. Compare untouched package parts byte for byte and check a list of expected wording changes, including intended moved paragraphs and added labels. When the linter flags changed labels or duplicate mentions of a number, verify quantities and deadlines slide by slide and confirm sensitive clauses against their source instead of treating an aggregate score as clearance.
5. Re-export and compare before and after at presentation size. Treat overflow, overlap, low contrast and breaks within labels as release blockers. Use contact sheets for the whole deck and inspect dense edited slides at full size or test their PDF line bounds. Check the exact outgoing PPTX and PDF after the last edit and return them as attachments in the same response. On a status-only request, distinguish assembled, exported, visually checked and ready to deliver. When resuming an interrupted edit, identify pending steps from the latest files, finish the outstanding checks, and attach the verified revision; an earlier export or a patched generator is not the finished deliverable.

## Verification
Before finishing, confirm:
- the presentation artifact exists;
- it opens in a normal viewer class for its format;
- the slide count or section count is plausible;
- the main text and visual blocks are actually present;
- the user-facing file is the primary delivery.
