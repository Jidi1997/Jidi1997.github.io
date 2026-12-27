# 学术主页维护速查手册 (Maintenance Guide)

完整项目架构、模块细节、视觉规范与已知坑点请查阅 [PROJECT_MEMO.md](./PROJECT_MEMO.md)；Agent 操作规则见 [AGENTS.md](../AGENTS.md)。

---

## 1. 日常内容修改位置

| 内容 | 文件路径 | 说明 |
| :--- | :--- | :--- |
| 首页与自我介绍 | `index.md` | 包含 About Me、Research Interests、Working Papers、Workshops 四个 `.glass-card` 板块 |
| 左侧/右侧栏与目录 | `_layouts/about.liquid` | 头像、姓名、CV 按钮、社交图标、粘性 TOC |
| 社交图标 | `_data/socials.yml` | email、LinkedIn、Google Scholar、GitHub、Hugging Face |
| 论文列表 | `_bibliography/papers.bib` | 必须与当前 `assets/pdf/CV-Jidi-CAO.pdf` 保持一致 |
| 仓库展示 | `_data/repositories.yml` | 由 `_scripts/fetch_repos.py` 维护的 GitHub 仓库卡片 |
| CV 页面配置 | `_pages/cv.md` | 单一路径 `/assets/pdf/CV-Jidi-CAO.pdf?v=YYYYMMDD`（自动更新版本号） |
| 颜色与字体 | `_sass/_themes.scss` / `_sass/_base.scss` | Burgundy 主题色、`Plus Jakarta Sans` + `IBM Plex Sans` |

---

## 2. 资产同步与发布（推荐流程）

本项目采用 `main`（源码）+ `gh-pages`（静态产物）双分支部署，不再依赖推送 `main` 后等待 GitHub Actions。

### 第一步：只读检查（可选）
```bash
./bin/publish.sh --only cv_pdf,precedent_html,precedent_fig --check
```

### 第二步：一键同步、构建、双分支推送与线上校验
```bash
./bin/publish.sh --only cv_pdf,precedent_html,precedent_fig --yes
```
- 可用 `-m "<commit message>"` 指定提交说明，或用 `--force` 强制重建推送。
- 若所有选中资产均为 `IN_SYNC` 且仓库无改动，脚本会自动跳过构建与推送。
- 映射源路径保存在 gitignore 的 `bin/asset_manifest.yml` 中，请勿提交该文件。

### 第三步：本地预览（可选）
```bash
export PATH="/opt/homebrew/opt/ruby/bin:/opt/homebrew/bin:/opt/miniconda3/bin:$PATH"
bundle exec jekyll serve
```
打开 `http://localhost:4000` 预览，按 `Ctrl + C` 停止。

---

## 3. 安全与排查提示

- 禁止提交 `.github/workflows/`（当前 PAT 缺少 `workflow` 权限）。
- 禁止在公开仓库中写入本机绝对路径。
- 推送 `gh-pages` 后若立即检测出现短暂 `502`，多为 GitHub Pages CDN 传播延迟，稍等数秒后附加 `?nocache=$(date +%s)` 复检即可。
