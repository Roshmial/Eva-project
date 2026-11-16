# Static JS single-file delivery

Use this recipe when an existing application must become one offline HTML file that can be opened directly.

## Decide the product boundary

1. Treat `file://page.html` as the acceptance path, not merely `npm run dev` or a hosted preview.
2. Keep the server edition separate when multi-user access, central persistence, SSO, audit integrity, or connectors matter. The offline edition is a local single-user artifact.
3. Reuse the existing UI, types, CSV adapters, and business semantics. Replace the transport and persistence layers only unless the user asks for a redesign.

## Convert runtime dependencies

1. Replace HTTP API calls with an API-compatible browser adapter so the UI changes minimally.
2. Store versioned state under one `localStorage` key. Seed a complete demo model on first open.
3. Add JSON export, validated JSON import, and reset. After import or reset, reload or fully reinitialize identity, selected period, references, and results; refreshing only current data leaves stale IDs in UI state.
4. Port calculations with integer-scaled decimal arithmetic or another deterministic decimal method. Never introduce binary-float drift into money allocation.
5. Preserve transactional behavior in browser storage: validate the whole operation first, clone state, mutate the clone, then save. A rejected 110% allocation must leave an earlier 70/30 allocation untouched.
6. Embed downloadable CSV templates as `data:` URLs when the final deliverable is a single file.

## Build one HTML

Use the normal bundler first, then inline the emitted CSS and JS into its generated `index.html`.

Minimal post-build pattern:

```js
html = html
  .replace(stylesheetTag, () => `<style>${css}</style>`)
  .replace(moduleScriptTag, () => `<script type="module">${js.replaceAll("</script", "<\\/script")}</script>`);
```

Always use replacement callbacks. Replacement strings interpret `$&`, ``$` ``, `$'`, and `$n`; minified JavaScript can contain these sequences and cause the original HTML to be duplicated inside the bundle.

Configure the bundler to avoid an unnecessary module-preload polyfill in a one-file build; otherwise the bundle may still contain a dormant `fetch()` path. Remove favicon and asset links or inline them. Replace remote font imports with a system font stack.

## Verify offline behavior

Run all of the following against the final HTML extracted from the final archive:

1. Static audit:
   - exactly one document/doctype;
   - no external `src` or stylesheet `href`;
   - no `/api/` routes;
   - no remote font URL;
   - no runtime `fetch`, XHR, WebSocket, or client library dependency.
2. Browser launch through `file://` in a clean context:
   - application shell appears;
   - no console or page errors;
   - request log contains only `file:` and `data:` URLs;
   - demo state appears in `localStorage`.
3. Real business path:
   - enter a valid allocation such as 70/30 and verify displayed money, enabled save, persistence after reload, and calculation totals;
   - enter an invalid sum above 100% and verify the validation state, disabled save, and preservation of the last valid state.
4. Download path: trigger an embedded CSV or JSON download and verify the suggested filename and payload.
5. Run clean-install tests, lint, and production build from an extracted source archive.

## Deliver

Attach the autonomous `.html` first because it is the requested executable artifact. Attach the source archive second for modification and reproducible builds. State that browser-local storage is single-user and is not a substitute for a shared production database.