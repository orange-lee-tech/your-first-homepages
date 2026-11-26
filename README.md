# 你的第一个个人主页

这是面向简体中文用户的个人作品档案模板。站内资料属于虚构示例。Fork 后，可以从现成界面出发，组合项目、学习与研究、能力证据、图片和文章。

## 预览与发布

1. 安装 Node.js 24，在仓库根目录运行一次 `npm install`。
2. 运行 `npm run preview`，它会重新生成内容数据、把 HTML 和资源复制到 `out/`，并启动本地服务。打开终端显示的 `http://127.0.0.1:8000/`。入口文件是 `out/index.html`，通过本地地址访问时，项目数据、图片和多页导航才能正常加载。
3. 修改内容后按 `Ctrl+C` 停止预览，再运行 `npm run preview` 重建。需要检查内容时运行 `npm run check`。
4. 在你的 Fork 中打开 Settings → Pages，选择从分支发布，选 `main` 和 `/(root)`。

### 双击打开单文件预览

登录 GitHub，打开 [Actions](../../actions/workflows/verify.yml)，选一次成功的运行，或点击 **Run workflow** 构建。在该次运行底部的 **Artifacts** 下载 `homepage-preview-offline`。解压后打开里面唯一的 `homepage-preview.html`。离线预览为简体中文版，用近期版本的 Edge 或 Chrome 打开即可，无需安装 Node、开启本地服务或联网。

如果正在修改源码，先运行 `npm run build` 更新内容，再运行 `python -m pip install lxml` 和 `python scripts/build-offline-preview.py`，文件输出到 `preview/homepage-preview.html`。标准静态站点产物仍可从 `homepage-preview` 下载。

| 模块 | 内容入口 |
| --- | --- |
| 个人资料、导航入口、时间线与雷达 | `content/homepage.yml` |
| 项目目录与履历记录 | `content/projects.yml`、`content/records.yml` |
| 学习、研究与知识库 | `contents/zh/interests.md`、`content/research.yml`、`content/knowledge.yml` |
| 能力与证据 | `content/capabilities.yml`、`content/records.yml` |
| 手记与图片 | `posts/zh/`、`static/assets/` |

用 YAML 或 JSON 兼容的 YAML 编辑 `content/` 数据，运行构建刷新生成产物。练习可以从新增一张项目卡，并让能力证据链接至该项目开始。简体中文为默认语言。

[项目日志](PROJECT_LOG.md)
