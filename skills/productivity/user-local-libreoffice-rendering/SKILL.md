---
name: user-local-libreoffice-rendering
description: "Use when PPTX rendering needs LibreOffice without sudo."
---
# User-local LibreOffice rendering

Use extracted Ubuntu deb packages when no office renderer or sudo is available. Keep installation and profiles under Hermes scratch, not system directories.

1. Check `df -h` on the scratch filesystem before downloading; leave room for both archives and their extracted contents. Query `apt-get --print-uris --yes --download-only --no-install-recommends install libreoffice-impress fonts-liberation fonts-dejavu-core`. Parse the URI, filename, size and digest separately: use the URI for download, because the local APT filename can contain a package epoch absent from the archive path. On a mirror failure retry the same pool path over HTTPS at `archive.ubuntu.com`; verify the downloaded size and advertised digest before `dpkg-deb -x` into one local root.
2. Rewrite absolute symlinks only within that extracted root when their targets exist in the root. Put `usr/lib/libreoffice/program` BEFORE `usr/lib/x86_64-linux-gnu` in process-local LD_LIBRARY_PATH; otherwise UNO may seek unorc next to the library symlink.
3. Copy `usr/lib/libreoffice/share/.registry/` into extracted `etc/libreoffice/registry/`, preserving subdirectories (`cp -a "$root/usr/lib/libreoffice/share/.registry/." "$root/etc/libreoffice/registry/"`). Verify `main.xcd` is readable; deb extraction skips the post-install registry setup.
4. Patch the extracted `usr/lib/libreoffice/program/fundamentalrc`: replace `file:///usr/lib/libreoffice` and both occurrences of `file:///etc/libreoffice/registry` with the corresponding absolute file URIs inside the extraction root (use `Path.as_uri()` for encoding). Read back the resulting values before startup; an unpatched registry or brand path can abort UNO startup even when the executable and libraries are present.
5. Supply a local fontconfig file with an extracted fonts directory and writable cache; set FONTCONFIG_FILE and SAL_USE_VCLPLUGIN=svp. Use an isolated `-env:UserInstallation=file:///...` profile.
6. Run `soffice --headless --convert-to pdf --outdir <dir> <input.pptx>` with the isolated profile from step 5. Treat a javaldx warning as nonfatal only once a readable PDF with the expected page count exists. If Poppler is absent, use PyMuPDF in an explicit environment, e.g. `uv run --no-project --with pymupdf --with pillow python <render-script>`; import `pymupdf` directly.
7. Inspect contact sheets for hierarchy and full-size pages for dense slides. For suspected overflow, use `page.get_text('dict')` line bounding boxes to check the last rendered baseline against the card, table row, or footer boundary. Fix, re-export, and check the exact outgoing files; source text extraction and successful conversion cannot detect overlaps.

Preserve reference assets by comparing image blobs and geometry, not filenames alone; replacement decks may already have altered raster images. Inspect embedded raster diagrams for old labels and unsupported numerical examples, since text extraction cannot see them.
