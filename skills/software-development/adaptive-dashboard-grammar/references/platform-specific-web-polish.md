# Platform-specific web dashboard polish

Use this recipe when adapting an existing working dashboard to a platform visual language such as macOS. Preserve information architecture and business semantics; change the visual/control system and verify exact runtime behavior.

## Procedure

0. Preserve and acceptance-test the current baseline first.
   - Treat the last user-approved visual system as the rollback target; archive or branch it before editing CSS/JSX.
   - Build the platform adaptation as a reversible variant. Do not overwrite the primary deliverable until the full route through every major screen has been reviewed.
   - Capture a contact sheet or equivalent pass over the complete CJM before and after the change. A polished overview with broken costs/catalog/calculation screens is a failed adaptation.
   - Prefer replacing coherent tokens/components over appending a large late CSS override. A long override tail makes rollback and responsive debugging unreliable.
   - If the user rejects the adaptation, restore the accepted baseline first and then make workflow fixes there; do not keep stacking patches onto the rejected style.

1. Set platform-native typography first.
   - For macOS use `-apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "Helvetica Neue", Arial, sans-serif`.
   - Do not fetch remote fonts for an offline/static artifact; network dependence defeats the delivery format and changes metrics away from the native platform.

2. Define one control system before polishing individual cards.
   - Use common heights for buttons, selects, and inputs.
   - Use one radius scale, aligned baselines, consistent horizontal padding, and a visible focus ring.
   - Give disabled primary actions a neutral fill and contrast; lowering opacity on a saturated active button is not enough.
   - Use tabular number alignment where amounts are compared.

3. Normalize icons and hit targets.
   - Replace Unicode action glyphs with inline SVG sharing one `viewBox`, stroke weight, and button box; fallback glyph metrics vary by platform and make controls misalign or disappear.
   - Give compact actions a 32–36 px minimum hit area.
   - In tables, use text labels or consistent SVG icons and name the `Действия` column instead of leaving unlabeled browser-default buttons.

4. Budget the top toolbar from measured widths.
   - Measure every child rectangle and the available inner width; do not infer fit from a screenshot.
   - Deduplicate display name and role text before widening a selector.
   - Give selectors explicit shrink/max widths.
   - At intermediate widths hide low-value context or let the toolbar wrap.
   - On mobile, put period controls and local-data actions in separate full-width rows; use a grid for equal-width action buttons.
   - Do not mask sizing bugs with global `overflow-x: hidden`: geometry can appear clean while controls remain clipped.

5. Make validation local and global.
   - Mark the offending input fields as well as the aggregate error.
   - Disable the save action with an unmistakable neutral treatment.
   - Remove native number spinners when their rendering is inconsistent across browsers.
   - Keep error text at readable size and contrast.

6. Preserve mobile reachability.
   - Reserve bottom content padding for fixed tab bars, including `env(safe-area-inset-bottom)`.
   - Make long contextual actions full-width or move them below headings rather than squeezing them into a narrow trailing column.

7. Verify the exact deliverable.
   - Open the packaged file/site, not only a development server.
   - Test desktop and mobile viewports with real data, empty states, and one validation failure.
   - Assert equal control heights, no external requests, no console/page errors, and `document.documentElement.scrollWidth === document.documentElement.clientWidth`.
   - When clipping is suspected, capture child `getBoundingClientRect()` values and `scrollWidth` rather than trusting the screenshot alone.
   - Capture both a normal mobile viewport and a `fullPage` image. A fixed bottom bar can appear in the middle of a stitched full-page screenshot; confirm actual overlap with viewport screenshots, bottom padding, and scroll reachability before calling it a defect.

## Acceptance checklist

- Native platform font stack is active and offline-safe.
- Buttons, selectors, and inputs share consistent heights and baselines.
- Action icons are SVG and optically centered.
- Toolbar does not clip at desktop, intermediate, or mobile widths.
- Invalid values mark both fields and aggregate state; disabled save is visually obvious.
- Table actions are readable and have sufficient hit areas.
- Fixed mobile navigation does not make end-of-page content unreachable.
- Runtime has no external requests, JavaScript errors, or hidden horizontal overflow.
