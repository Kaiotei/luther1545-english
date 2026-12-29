# Interactive Bilingual Web Reader (`1333covenant.com`)

Self-contained static HTML/CSS/JS side-by-side reader for **Martin Luther's 1545 Bible (*Letzte Hand*)** — zero build step, zero external CDN dependencies.

## Features

- **Side-by-side bilingual text:** 1545 Early New High German (`source/`) paired verse-by-verse with modern English (`output/`).
- **Reading modes:** Bilingual, English only, 1545 German only, plus an **Notes Inline** toggle.
- **Instant reference lookup & full-text search:** Jump directly to references (`Rom 3:28`, `Gen 1:2`, `Ps 23`, `1Mo 1:1`, etc.) or search across English, 1545 German, and Luther's margin notes.
- **Hoverable & clickable Luther margin notes:** Hover for a tooltip showing both English and 1545 German note text; click to toggle an inline note card.
- **Hans Lufft 1545 Archive.org scan links:** Every chapter and verse links directly to `bibliagermanica10000vari`, badged **Verified** (anchored from audit citations) or **Estimated** (word-count interpolated in Luther's 1545 folio order).
- **Light / Sepia / Dark themes** persisted in `localStorage`.
- **Direct verse sharing via URL hash:** e.g. `index.html#/45_Romans/3/28`.

## Local Preview

```powershell
py -m http.server 8000 -d web_reader
```

Then open `http://localhost:8000`.

## Deploying to `1333covenant.com`

Upload the entire `web_reader/` folder to any static host (e.g., `1333covenant.com/luther1545/`, Netlify, Cloudflare Pages, or GitHub Pages). No server-side runtime is required.

## Rebuilding

```powershell
py build_web_reader.py
```
