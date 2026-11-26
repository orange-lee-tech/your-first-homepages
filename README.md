# 你的第一个个人主页

这是面向简体中文用户的个人作品档案模板。站内资料属于虚构示例。Fork 后，可以从现成界面出发，组合项目、学习与研究、能力证据、图片和文章。

## 预览与发布

1. 安装 Node.js 24，在仓库根目录运行一次 `npm install`。
2. 运行 `npm run preview`，它会重新生成内容数据、把 HTML 和资源复制到 `out/`，并启动本地服务。打开终端显示的 `http://127.0.0.1:8000/`。入口文件是 `out/index.html`，通过本地地址访问时，项目数据、图片和多页导航才能正常加载。
3. 修改内容后按 `Ctrl+C` 停止预览，再运行 `npm run preview` 重建。需要检查内容时运行 `npm run check`。
4. 在你的 Fork 中打开 Settings → Pages，选择从分支发布，选 `main` 和 `/(root)`。

### 下载已构建的预览

登录 GitHub，打开 [Actions](../../actions/workflows/verify.yml)，选择一次成功的运行，在底部 **Artifacts** 下载 `homepage-preview`。也可在该工作流页面点击 **Run workflow** 重新构建。ZIP 解压后，在包含 `index.html` 的目录运行 `npx --yes http-server . -a 127.0.0.1 -p 8080`，然后打开 `http://127.0.0.1:8080/`。

| 模块 | 内容入口 |
| --- | --- |
| 个人资料、导航入口、时间线与雷达 | `content/homepage.yml` |
| 项目目录与履历记录 | `content/projects.yml`、`content/records.yml` |
| 学习、研究与知识库 | `contents/zh/interests.md`、`content/research.yml`、`content/knowledge.yml` |
| 能力与证据 | `content/capabilities.yml`、`content/records.yml` |
| 手记与图片 | `posts/zh/`、`static/assets/` |

用 YAML 或 JSON 兼容的 YAML 编辑 `content/` 数据，运行构建刷新生成产物。练习可以从新增一张项目卡，并让能力证据链接至该项目开始。简体中文为默认语言。

[项目日志](PROJECT_LOG.md)
