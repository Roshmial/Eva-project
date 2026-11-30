---
name: gamma-targeted-edits
description: "Use when editing a Gamma deck. Make targeted edits only."
---

# Gamma targeted deck edits

## Procedure

1. Confirm that the approved Gamma matches the current canonical artifact before modifying it. If a newer PowerPoint is the working source, do not apply its edits to an older Gamma by default. Keep one verified export as rollback.
   - Identify the exact `gammaId`, URL, slide numbers and acceptance criteria before editing.
   - Resolve a boundary named by slide title or visual against the latest verified export. Treat “from this slide onward” as an inclusive allowed range, freeze the preceding slides, and select only the cards that need a fix inside that range. Do not regenerate the storyline for a local correction.
   - Distinguish cards from document pages; verify current endpoint capabilities before changing slide count. For a storyline rebuild in the same Gamma, separate card reordering from detailed design, then apply exact text/layout in small batches and compare exports. A combined reorder-and-redesign job can complete only the reorder. When replacing a diagram, explicitly delete the superseded block and verify that only one remains in the PDF.
   - When the user asks to retain text while reducing slide count, map adjacent source cards to destination cards. Merge from the back to keep source numbering stable. Save the pre-merge export, then compare normalized text by mapped group, compare link targets, and inspect the densest slides at full size. Report smaller type as a presentation trade-off when the compact cards are primarily for reading.
   - If the user rejects the entire visual language rather than one layout, stop stacking local edits on the rejected deck. Rebuild once with a conflict-free art direction, preserve approved content, then target only the residual blockers.
   - Keep one active client-facing Gamma. Keep the verified fallback as an archived export, not a second live variant.

2. Edit through the Gamma agent or editor with a literal slide contract.
   - For the API, use `POST /v1.0/agent/gammas/{gammaId}/edits`, poll `/v1.0/agent/edits/{editId}`, then export both PPTX and PDF.
   - State which slides may change, that every other slide must remain unchanged, the exact visible copy, required labels, minimum readable size and prohibited layouts. For Misha's premium executive decks, use at least 16 pt for ordinary body text, 14 pt for analytical tables and stage labels, and 10–11 pt only for sources and explicit footnotes.
   - Group related corrections into small batches of roughly two to four slides when Gamma repeatedly only partially follows a whole-deck request; this keeps the visual contract specific while avoiding one edit per element.
   - Prefer large native cards, tables and simple chains. For a map with unequal group sizes, use independent equal-width panels with compact labels; a shared table implies row correspondences and makes empty cells look like missing content. When a miniature diagram behaves like a slide embedded inside a slide, replace it rather than merely enlarging it.
   - Preserve or add a large full image only when it is part of the approved visual language; never substitute icon rows for a request for cinematic/editorial imagery. Keep the image at roughly 35–55% of the slide and verify it is not reduced to a corner decoration.
   - When Misha asks for less abstract and more lively AI imagery, replace object-only CGI metaphors with recognizable enterprise scenes: an AI product team at work, GPU/data-center operations, MLOps observability, model inference in production, or an executive investment decision. Keep the scene editorial and businesslike; prohibit robots, glowing brains, generic neon networks, staged handshakes and tiny decorative icons.
   - Audit copy and visual composition together before editing when the feedback covers both design and text. For each slide, decide `keep` or `rework`, state the slide's decision job, then change only the slides whose image, hierarchy or wording does not perform that job.
   - For Misha's operating-model detail slides, apply the four-section contract from `consulting-deck-content-development`: principles upper left, example upper right, methods/tools across the width, then the two benefit cells. Pass the exact visible text for each section; labels alone can export as empty cards. Compare the sections and their positions across the series, not just the presence of a common palette. A separate decision-rights slide uses a native table. For a formatting-only pass, compare normalized body text and notes to the approved export so a diagram replacement cannot silently remove a principle or effect.
   - Mark historical and illustrative metrics visibly; never present them as guaranteed results.

3. Treat the agent summary as a diagnostic, not proof.
   - The summary can report success while omitting text, changing a horizontal chain to a grid, shrinking a key formula or warning about a layout that is actually acceptable.
   - Always inspect the exported artifact before deciding whether another edit is needed.

4. Run text and structural QA after every edit.
   - Verify slide count, 16:9 ratio, mandatory literals, absence of service instructions/placeholders and page bounds. When the offer or scope changes, search the entire export for superseded commitments, including the opening decision, roadmap, captions and appendices. If a hit falls in a frozen range, isolate the smallest authorized change or report the conflict; do not silently rewrite the frozen range.
   - Compare normalized text and rendered PDF pages outside the edit scope against the baseline; use identical render settings for the pixel comparison. This catches visual drift even when the text survives.
   - For reordering, write an explicit old-to-new slide map keyed by the approved overview and update affected slide-number references in the same edit. Verify the PDF against the map and read the PPTX order from `ppt/presentation.xml` (`p:sldIdLst`) via its relationships, not from slide filenames. Compare each mapped slide's text and link targets; allow only the requested changes.
   - Use `gamma-presentation-delivery/scripts/qa_gamma_export.py` for the repeatable export gate.

5. Run visual QA in two resolutions.
   - Export PDF, render individual pages and a contact sheet with `gamma-presentation-delivery/scripts/render_pdf_montage.py`.
   - Use the montage only to find suspicious slides; it can make readable text look too small. Recheck every suspected blocker on the full-resolution slide before editing again.
   - Inspect all changed slides individually for reading order, broken words, formula legibility, clipping, contrast and projector-distance readability.

6. Close only on the exact final export.
   - Re-export PPTX and PDF after the last correction; never deliver an earlier preview with a later QA report.
   - Verify the final Gamma URL still resolves and read back metadata after the state-changing edit.
   - Deliver the editable Gamma URL, PPTX, PDF and a concise QA summary. Archive the fallback only after the final version passes.

## Pitfalls

- On repeated operating-model slides, check the PDF for both native list numbering and typed numerals; mixing the two creates duplicate or orphaned step numbers. Use local numbering only for genuinely ordered procedures, and keep the IT and business benefit cells in the same order throughout.
- Do not trust requested composition alone: Gamma may turn a linear chain into a 2×2 grid while preserving text; judge the actual render against the slide's decision job.
- Do not use a contact sheet as the sole legibility test: thumbnails systematically exaggerate small-text problems.
- Do not leave a broken word because the extracted text is complete: line-break defects are visible only in the render.
- Do not accept a calculation slide when totals survive but the bridge, group labels, driver shares or unit definition disappear; the resulting number looks pseudo-precise.
- If the user reports a missing cover or slide that exists in a local render, stop defending the local artifact. Re-export the live `gammaId`, inspect the exact first slide in that export, and correct or relink the live document before claiming completion.
