# 学习笔记（Hexo 源码）

个人博客 [https://yangleir.github.io/](https://yangleir.github.io/) 的 **Hexo Markdown 源码分支**。

当前仓库的 `master` 仍是已编译的静态站点（GitHub Pages 正在使用）。本分支（`source`）存放可维护的 Markdown 源码；**在你确认并切换 Pages 源之前，不会覆盖线上站点。**

## 环境

- Node.js 18+（推荐 20/22）
- Hexo `7.3.0` + 主题 [NexT](https://github.com/theme-next/hexo-theme-next) `7.7.1`（scheme `Pisces`）。原站标注为 NexT `7.7.0`，其实际代码最接近 `7.7.1`，因此选用该版本。

```bash
npm install
npx hexo server   # 本地预览 http://localhost:4000
```

## 发布新文章

1. 在 `source/_posts/` 新建 Markdown 文件（可用 `npx hexo new "标题"`）。
2. 填写 front-matter（`title` / `date` / `categories` / `tags` 等）。新文章的地址默认为 `/年/月/日/文件名/`；历史文章通过 `permalink` 固定原有地址。需要显示数学公式时，加上 `mathjax: true`。
3. 图片放到 `source/images/`，文中用 `/images/xxx.png` 引用。
4. 提交并推送到 `source` 分支；GitHub Actions 会自动 `hexo generate`。只有在仓库 Settings → Pages 将源切到 **GitHub Actions** 之后，才会部署到 GitHub Pages；切换前仅做构建检查。

## 从源码生成静态站

```bash
npm ci
npx hexo clean
npx hexo generate   # 输出到 public/
```

## 切换线上 GitHub Pages（需你手动确认）

1. 确认本分支构建与文章 URL 无误（可对比 `master` 上现有路径，如 `/2019/12/29/GMT-under-redhat/`）。
2. 仓库 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**（不要继续用 `master` 根目录直出）。
3. 打开 **Settings → Environments → github-pages → Deployment branches and tags**，确认允许 `source` 分支部署（若只列出了 `master`，请添加 `source`）。
4. 向 `source` 推送一次提交，或在 Actions 中重新运行最近一次 `Deploy Hexo to GitHub Pages`，等待部署成功后访问站点验证。
5. 验证通过前请勿删除 `master` 上的静态文件，以便随时回退。请不要把 `source` 直接合并进 `master`。

## 目录说明

| 路径 | 说明 |
|------|------|
| `source/_posts/` | 文章 Markdown（由原 `master` 静态 HTML 回转） |
| `source/about/` `calendar/` `tools/` | 独立页面 |
| `source/tags/` `categories/` | 标签与分类总览页 |
| `source/images/` | 文章与站点图片/视频等资源 |
| `_config.yml` | Hexo 站点配置（标题「学习笔记」、permalink 等） |
| `themes/next/_config.yml` | NexT 主题配置（菜单、头像、Valine 等） |
| `.github/workflows/deploy.yml` | 推送 `source` 时构建并部署 Pages |
| `scripts/` | Hexo 扩展：保护数学公式、生成 `baidusitemap.xml` |
| `tools/html_to_markdown.py` | HTML → Markdown 回转脚本（维护用） |
