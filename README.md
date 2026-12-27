# 学习笔记（Hexo 源码）

个人博客 [https://yangleir.github.io/](https://yangleir.github.io/) 的 **Hexo Markdown 源码分支**。

当前仓库的 `master` 仍是已编译的静态站点（GitHub Pages 正在使用）。本分支（`source`）存放可维护的 Markdown 源码；**在你确认并切换 Pages 源之前，不会覆盖线上站点。**

## 环境

- Node.js 18+（推荐 20/22）
- Hexo `7.3.0` + 主题 [NexT](https://github.com/theme-next/hexo-theme-next) `7.8.0`（原站为 NexT `7.7.0` / scheme `Pisces`）

```bash
npm install
npx hexo server   # 本地预览 http://localhost:4000
```

## 发布新文章

1. 在 `source/_posts/` 新建 Markdown 文件（可用 `npx hexo new "标题"`）。
2. 填写 front-matter（`title` / `date` / `categories` / `tags` 等）。若需固定历史 URL，可设置 `permalink: YYYY/MM/DD/slug/`。
3. 图片放到 `source/images/`，文中用 `/images/xxx.png` 引用。
4. 提交并推送到 `source` 分支；GitHub Actions 会自动 `hexo generate` 并部署到 GitHub Pages（需先在仓库 Settings → Pages 将源切到 **GitHub Actions**）。

## 从源码生成静态站

```bash
npm ci
npx hexo clean
npx hexo generate   # 输出到 public/
```

## 切换线上 GitHub Pages（需你手动确认）

1. 确认本分支构建与文章 URL 无误（可对比 `master` 上现有路径，如 `/2019/12/29/GMT-under-redhat/`）。
2. 仓库 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**（不要继续用 `master` 根目录直出）。
3. 推送/重跑 `source` 上的 Deploy workflow，等待 Actions 成功后访问站点验证。
4. 验证通过前请勿删除 `master` 上的静态文件，以便随时回退。

## 目录说明

| 路径 | 说明 |
|------|------|
| `source/_posts/` | 文章 Markdown（由原 `master` 静态 HTML 回转） |
| `source/about/` `calendar/` `tools/` | 独立页面 |
| `source/images/` | 文章与站点图片/视频等资源 |
| `_config.yml` | Hexo 站点配置（标题「学习笔记」、permalink 等） |
| `themes/next/_config.yml` | NexT 主题配置（菜单、头像、Valine 等） |
| `.github/workflows/deploy.yml` | 推送 `source` 时构建并部署 Pages |
| `tools/html_to_markdown.py` | HTML → Markdown 回转脚本（维护用） |
