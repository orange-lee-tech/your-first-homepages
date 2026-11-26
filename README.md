# 你的第一个个人主页

这是面向简体中文用户的个人作品档案模板。站内资料属于虚构示例。Fork 后，可以从现成界面出发，组合项目、学习与研究、能力证据、图片和文章。

## 预览与发布

1. 本地在根目录运行 `python3 -m http.server 8000`（Windows 可用 `py -m http.server 8000`），打开 `http://localhost:8000/`。页面经 HTTP 读取数据。
2. 修改内容后运行 `npm install`、`npm run build`、`npm run check`。首次只预览时可以直接使用仓库中的示例构建产物。
3. 在你的 Fork 中打开 Settings → Pages，选择从分支发布，选 `main` 和 `/(root)`。

| 模块 | 内容入口 |
| --- | --- |
| 个人资料、导航入口、时间线与雷达 | `content/homepage.yml` |
| 项目目录与履历记录 | `content/projects.yml`、`content/records.yml` |
| 学习、研究与知识库 | `contents/zh/interests.md`、`content/research.yml`、`content/knowledge.yml` |
| 能力与证据 | `content/capabilities.yml`、`content/records.yml` |
| 手记与图片 | `posts/zh/`、`static/assets/` |

用 YAML 或 JSON 兼容的 YAML 编辑 `content/` 数据，运行构建刷新生成产物。练习可以从新增一张项目卡，并让能力证据链接至该项目开始。简体中文为默认语言。

[项目日志](PROJECT_LOG.md)
