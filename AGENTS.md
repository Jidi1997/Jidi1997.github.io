# Personal Academic Website Development & Deployment Rules

## 1. Module Map & Handoff Pointer
- Read `docs/PROJECT_MEMO.md` first for the full architecture, module-by-module details (design tokens, homepage components, secondary pages, `bin/` pipeline, custom plugins, and known pitfalls), and quick-start checklist.
- Read `docs/MAINTENANCE.md` for the concise daily maintenance cheatsheet.

## 2. Branch Architecture & Deployment Mechanism
- **`main` Branch (Source)**: Contains Jekyll markdown source files, layouts, styles, data, and docs (`_bibliography/papers.bib`, `_pages/`, `_layouts/`, `_sass/`, `_config.yml`, `docs/`).
- **`gh-pages` Branch (Live Site)**: Contains the rendered static HTML, CSS, JS, and asset files served directly by GitHub Pages.
- **Live Deployment Constraint**: Pushing to `main` alone does NOT guarantee live site updates. Use `./bin/publish.sh` to build `_site/` locally and synchronize rendered output to `origin/gh-pages` via temporary worktree.
- Always verify live deployment by checking `https://jidi1997.github.io` after pushing (use `?nocache=$(date +%s)` if CDN briefly lags).

## 3. GitHub Token, Workflow & Privacy Boundaries
- **PAT Scope Limitation**: The configured Git credentials (Personal Access Token) lack the `workflow` scope. Do NOT commit or push modifications to `.github/workflows/`.
- **Private Manifest**: Never commit, stage, or unignore `bin/asset_manifest.yml` (contains local-only source paths).
- **Public Repo Hygiene**: Never write local machine absolute paths into tracked files (`AGENTS.md`, `docs/*.md`, etc.).

## 4. Publication, CV & Mapped Asset Rules
- The `publications` page (`_pages/publications.md` and `_bibliography/papers.bib`) must strictly align with the publications listed in `assets/pdf/CV-Jidi-CAO.pdf`.
- **Single-Path CV Policy**: Keep only `assets/pdf/CV-Jidi-CAO.pdf`; do not reintroduce `2-CV-CAO.pdf`.
- Use `./bin/publish.sh --only <id>` (IDs: `cv_pdf`, `precedent_html`, `precedent_fig`) for routine mapped-asset updates so SHA-256 validation, WebP generation, cache-busting, Jekyll build, and dual-branch deployment stay atomic.
