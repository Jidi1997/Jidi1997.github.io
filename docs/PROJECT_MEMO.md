# Project Handoff Memo (`personal_web_build`)

Last Updated: `2026-12-27`  
Live Site: `https://jidi1997.github.io/`

本文档为新对话中的 agent 提供 `personal_web_build` 的完整架构、模块细节、设计规范与发布约束。

---

## 1. Project Overview & Branch Architecture

- **Framework**: Jekyll (`al-folio` 主题)，`max_width: 1150px`，`enable_darkmode: true`。
- **Dual-Branch Model**:
  - `main`: 存放 Jekyll 源码、样式、数据与文档。
  - `gh-pages`: 存放编译后的 `_site/` 静态文件，由 `bin/sync_and_deploy.py` 通过临时 worktree (`/tmp/gh-pages-deploy`) 同步并推送。
- **PAT Scope Constraint**: 当前 Git 凭证缺少 `workflow` 权限。禁止修改、暂存或推送 `.github/workflows/`。
- **Build Exclusions** (`_config.yml`): `bin/`、`deploy/`、`docs/`、`archived/` 均排除在 `_site/` 之外；`rsync` 部署时额外排除 `.git`、`.github`、`.nojekyll`、`CNAME`、`AGENTS.md`。
- **Privacy Rule**: 公开仓库内禁止写入本机绝对路径或私有数据路径。本地资产源路径仅记录在 gitignore 的 `bin/asset_manifest.yml` 中。

---

## 2. Visual Design System, Typography & Dark Mode

- **Color Tokens** (`_sass/_themes.scss`):
  - **Light mode (`:root`)**: bg `#f8fafc`, card/glass `#ffffff`, text `#0f172a` / `#64748b`, divider `#e2e8f0`, accent/theme Burgundy `#7c2d36` (hover `#5f2128`).
  - **Dark mode (`html[data-theme="dark"]`)**: bg `#0f1115`, card/glass `#161920`, text `#e2e8f0` / `#94a3b8`, divider `#272c36`, accent `#f87171` (hover `#fca5a5`).
- **Typography (Option B)** (`_config.yml` `google_fonts` + `_sass/_base.scss`):
  - Headings: `Plus Jakarta Sans`.
  - Body: `IBM Plex Sans`，正文字号收紧为 `0.91rem`，段落间距 `0.85rem`（commits `d6b9e14`, `5531e8c`）。
- **Cache Busting & UI Fixes**:
  - `_includes/head.liquid`: `main.css?v={{ site.time | date: '%s' }}`，每次构建自动刷新 CSS 缓存（commit `a19553d`）。
  - `_sass/_base.scss` / `_sass/_themes.scss`: 修复亮暗切换按钮 SVG 内边距挤压（commit `81fc3d2`）。

---

## 3. Homepage Layout, Sticky Profile Rail & Interactive Components

- **Layout Template** (`_layouts/about.liquid`):
  - 双栏结构 `.header-container`: 主内容区 `.header-intro` + 右侧粘性栏 `.header-profile`。
- **Right-Hand Profile Rail** (`.header-profile`):
  - 圆形头像 `assets/img/gemini_edhec_pic.png` (`image_circular: true`)。
  - 基本信息：`Jidi Cao`、`Ph.D. in Corporate Finance`、`Business School, Sichuan University / Chengdu, China`。
  - CV 按钮 (`.rail-cv-btn`)：指向 `/assets/pdf/CV-Jidi-CAO.pdf?v=20261209`（由 `sync_and_deploy.py` 在 PDF 更新时自动更新 `?v=YYYYMMDD`）。
  - 社交图标 (`.profile-social`)：通过 `{% social_links %}` 从 `_data/socials.yml` 渲染。
  - 粘性目录 (`.rail-toc`)：内置 `IntersectionObserver` scroll-spy，跟踪 `#bio`、`#interests`、`#papers`、`#workshops`。
- **Homepage Content** (`index.md`, 4 个 `.glass-card` 板块):
  - `#bio` (**About Me**): 合并为两段正文，含 Hugging Face (`https://huggingface.co/Jidi1997`) 与 `/repositories/` 链接（commit `90e9d45`）。
  - `#interests` (**Research Interests**): `.interests-strip`（Shareholder activism, Sustainable finance, AI delegation and governance）。
  - `#papers` (**Working Papers**):
    - **No. 1 (JMP)**: *Silencing the Green Engine: How Shareholder Voice Suppresses Innovation* (SSRN 链接)，内嵌定制 HTML5 音频播放器（`.custom-audio-wrapper`，音频 `assets/audio/jmp_audio_dec.m4a`，支持播放/暂停、主题色进度条、1.0x–2.0x 倍速、静音及 `MutationObserver` 暗黑模式联动），并附 Hugging Face 模型链接（`ClimateBERT_GPROP_Detector`）。
    - **No. 2 (WIP)**: *Words of (No-)Action: Regulatory Discretion and Shareholder Voice* (with Christian Breitung & Sebastian Müller)，使用 `figure.liquid` (`cache_bust=true`, `zoomable=true`, `avoid_scaling=true`) 展示 `assets/img/sec_nal_precedent_citation_network.webp`，图注内含 `/assets/html/sec-precedent-network/` 交互版链接。
  - `#workshops` (**Workshops and Conferences**): `.workshop-list` 使用 `<div class="workshop-row">`（左侧 `.workshop-year` + 右侧 `.workshop-detail`），无圆点列表且正文不重复年份；SCU 工作坊结尾保留 `(Est. Chengdu, China)`（commit `25fee33`）。

---

## 4. Secondary Pages & Structured Data Modules

- **Publications**: `_pages/publications.md` (`nav_order: 1`, 启用 `bib_search.liquid`) + `_bibliography/papers.bib`。当前收录 3 篇论文：`liu2025green`、`cao2024stock`、`cao2021electric`。必须与 `assets/pdf/CV-Jidi-CAO.pdf` 保持严格一致。
- **Repositories**: `_pages/repositories.md` (`nav_order: 2`) + `_data/repositories.yml`（当前 4 个仓库：`youtube-summary`、`mark-lit-down`、`academic-auto-reviewer`、`check-uncited-references`）+ `_scripts/fetch_repos.py`。
- **CV Page**: `_pages/cv.md` (`nav: false`, `cv_pdf: /assets/pdf/CV-Jidi-CAO.pdf?v=20261209`)。单一路径策略：仅保留 `assets/pdf/CV-Jidi-CAO.pdf`，历史文件 `2-CV-CAO.pdf` 已永久移除。
- **Socials**: `_data/socials.yml`（email、LinkedIn、Google Scholar、GitHub、自定义 Hugging Face 图标 `.icon-huggingface`，样式在 `_sass/_base.scss`）。

---

## 5. Automated Asset Sync & Dual-Branch Deployment Pipeline (`bin/`)

- **Entrypoint**: `bin/publish.sh`（自动探测含 `PyYAML` 的 Python 3，如系统 `python3`、`/opt/miniconda3/bin/python3` 等）调用 `bin/sync_and_deploy.py`。
- **Private Manifest**: `bin/asset_manifest.yml`（在 `.gitignore` 中严格忽略；`assert_manifest_ignored()` 在每次推送前强制校验）。
- **Mapped Asset IDs** (源路径定义在 gitignore 的 `bin/asset_manifest.yml`):
  - `cv_pdf`: `assets/pdf/CV-Jidi-CAO.pdf`（校验 `%PDF-` 文件头，并自动更新 `_layouts/about.liquid` 与 `_pages/cv.md` 中的 `?v=YYYYMMDD`）。
  - `precedent_html`: `assets/html/sec-precedent-network/index.html`（校验 HTML 文件头）。
  - `precedent_fig`: `assets/img/sec_nal_precedent_citation_network.png` + Pillow 自动生成的最大宽度 2200px WebP `assets/img/sec_nal_precedent_citation_network.webp` (`quality=85, method=6`)。
- **CLI Flags**:
  - `--check`: 只读校验源完整性与 SHA-256 差异。
  - `--only <ids>`: 逗号分隔或可重复指定映射 ID。
  - `--build-only`: 仅同步并执行本地 Jekyll 构建，不提交推送。
  - `--yes`: 跳过交互确认直接提交推送。
  - `--force`: 即使所选资产全部 `IN_SYNC` 且仓库干净，也强制重建并推送。
  - `-m "<msg>"`: 自定义 commit 信息。
- **Smart Skip**: 当所有选中资产均为 `IN_SYNC`、工作区无未提交改动且未传 `--force` 时，自动跳过 Jekyll 构建与推送。
- **Build & Deploy Mechanics**:
  - `build_jekyll()` 设置 `LC_ALL=en_US.UTF-8`、`LANG=en_US.UTF-8`，并在 `PATH` 前置 `/opt/homebrew/opt/ruby/bin:/opt/homebrew/bin:/opt/miniconda3/bin`。
  - `deploy_branches()` 使用 `git add -A -- . :!.github/workflows` 提交并推送 `origin/main`，再通过 `/tmp/gh-pages-deploy` worktree 执行 `rsync` 并推送 `origin/gh-pages`，最后运行 `verify_live()` 检查线上 HTTP 200。

---

## 6. Custom Plugins, Environment & Known Pitfalls

- **`_plugins/external-posts.rb` (line 107)**: 对 `<title>` 添加空值保护（`parsed_html.at('head title')&.text&.strip || ''`），防止外部页面缺失标题导致构建失败。
- **`jekyll-jupyter-notebook`**: 依赖 `PATH` 中的 `jupyter`（已由 `build_jekyll()` 注入 `/opt/miniconda3/bin`）。
- **Dart Sass Warnings**: 构建时来自 `font-awesome` 与 `tabler-icons` 的 `global-builtin` / `if-function` 弃用警告属于上游依赖噪声，不影响构建结果。
- **GitHub Pages CDN Lag**: 推送 `gh-pages` 后立即请求可能短暂出现 `502` 或旧缓存。先用 `git ls-tree -r --name-only origin/gh-pages -- assets/` 核对分支文件，再附加 `?nocache=$(date +%s)` 复检。
- **Template Backups**: `_data/*_template_backup.yml` 与 `assets/img/` 中历史图标/备份文件暂未清理，除非用户明确要求，不要删除。

---

## 7. Next-Agent Quick-Start Handoff Checklist

1. **接手前只读检查**:
   ```bash
   git status --short
   ./bin/publish.sh --only cv_pdf,precedent_html,precedent_fig --check
   ```
2. **日常同步映射资产**（CV、交互 HTML、网络图 PNG/WebP）:
   ```bash
   ./bin/publish.sh --only cv_pdf,precedent_html,precedent_fig --yes
   ```
3. **修改网页内容并发布**:
   修改 `index.md`、`_pages/` 或 `_sass/` 后执行：
   ```bash
   ./bin/publish.sh --only cv_pdf,precedent_html,precedent_fig -m "<commit message>" --yes
   ```
4. **文档维护规则**:
   每当新增页面、映射资产 ID、设计变量或部署限制时，同步更新本文件。
