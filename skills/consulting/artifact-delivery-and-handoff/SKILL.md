---
name: artifact-delivery-and-handoff
description: Use when delivering downloadable files or application handoffs.
version: 1.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [artifact, handoff, file-delivery, static-web]
    related_skills: [brief-response-delivery, file-artifact-intent-routing]
---

# Purpose

Use this skill when the user asks for a file, handoff package, runbook, documentation artifact, or any deliverable that should exist as a concrete file rather than just chat text.

## When to Use

Apply when the user says or implies any of the following:
- "сделай файл"
- "скинь файлом"
- "сюда файл"
- "отправь в Telegram"
- "нужна инструкция / документация / runbook / handoff"
- "не текст, а файл"
- "сделай JS-веб-страницей / одним HTML / чтобы открывалось без установки"

# Core rule

When the requested deliverable is a file, the job is not complete until the file exists and is delivered in file form.

# Workflow

1. Resolve the requested delivery form literally before coding. If the user asks for a JS web page, one HTML, or an offline page, make a self-contained `.html` opened via `file://` the primary deliverable; a `dist/` directory that needs a server is a different format.
2. Produce the requested artifact as a real file. For a static application conversion, replace server API calls with an in-browser data layer and calculation logic rather than shipping a frontend shell that silently depends on the old backend.
3. For an application handoff, include the source, built runtime artifact, dependency lockfiles, launch configuration, environment example without secrets, persistence/backup instructions, and one-command startup when feasible. Deliver the single-file page first and the source archive second when both exist.
4. Build the release from an explicit allowlist or exclusions: remove credentials, databases, backups, logs, caches, dependency directories, internal design references, and transient deployment state.
5. Extract the final archive into a new clean directory. Search the extracted tree for known secret values and forbidden file classes, then run its tests/build and launch the packaged runtime from that directory. Testing the working tree before archiving does not verify the handoff.
6. Exercise the exact user opening path. For a standalone page, navigate to the packaged `file://...html` in a clean browser context; assert no console/page errors, no external requests, initial data creation, persistence after reload, downloads, and one real business scenario plus its validation failure. Pass the artifact path explicitly on every probe invocation and record the resolved path in its output; persistent shell sessions can retain a prior path variable and silently retest an older extracted package.
7. Lint packaging files such as Dockerfile/Compose and verify health, root UI, persistence schema, and a real business smoke path. If the container engine is unavailable, test the exact packaged command outside the container and state that the image build itself was not exercised.
8. Compute a checksum for every exact final deliverable only after the last edit and verification.
9. Deliver the file directly in the response using the platform delivery mechanism.
10. Keep the chat response short; report only verified checks and any remaining verification boundary.

For a typeset prose publication, keep one editable Markdown source and render it to local HTML with print CSS (`@page`, heading `break-after: avoid`, paragraph widows/orphans). With the available Chrome executable, use `--headless --no-pdf-header-footer --print-to-pdf=<absolute PDF path> file://<absolute HTML path>`; use an isolated browser profile when needed. Open the exact PDF with PyMuPDF: compare extracted headings and key claims to the source, compare clickable URI targets to the source links, check for sparse or blank pages, and render representative pages for visual checks of fonts, clipping, and overlaps. Deliver the PDF and editable source when layout is requested and no single format was specified.

For the reusable single-file web application recipe, read `references/static-js-single-file-delivery.md`.

# Response pattern

Default pattern:
- one short sentence if needed
- then the actual file delivery handle

For platforms that support local file delivery in chat, send the file directly instead of pasting the full body.

# Pitfalls

- Do not paste the full document into chat if the user asked for a file.
- Do not switch to another format just because it is convenient.
- Do not offer a file after already dumping the full contents, unless the user explicitly asked for both.
- Do not treat "сюда файл скинь" as a request for a preview; it is a delivery request.
- Do not ship a live database, access token, internal visual reference, `node_modules`, cache, or deployment backup just because it sits under the project root; an application archive is a deliberate release subset.
- Do not quote a checksum produced before the final archive was rebuilt; any packaging edit changes the artifact identity.
- Do not claim a Docker/Compose build was verified when only Dockerfile lint or an equivalent host runtime was executed; distinguish implementation completeness from container-build coverage.
- Do not call a compiled frontend a standalone JS page while it still calls `/api/`, loads remote fonts, or requires an HTTP server; static packaging must remove every runtime network dependency.
- When inlining built JS/CSS with string replacement, use a replacement callback rather than a replacement string; minified bundles commonly contain `$&`, ``$` `` or `$'`, which replacement engines interpret and can duplicate/corrupt the HTML.

# User-specific preference captured from practice

This user expects documentation and handoff artifacts to be delivered as files immediately when requested. If he asks for a file in chat or Telegram, attachment-first delivery is the correct default.

# Examples

Instead of:
- pasting the whole handoff into chat
- then asking whether to send a file

Do:
- create the `.txt` or `.md`
- reply with the file attachment/path immediately

# Related skills

- This overlaps with brief response / delivery-style skills. If both apply, prefer artifact-first delivery and short chat text.
