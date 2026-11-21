# OpenAshare 审计修复计划

**目标**　修复 Docker 快速启动失败、GitHub 星标阻塞落地页和 AkShare 接口改名兼容问题。

**实施顺序**　先恢复可自托管路径，再拆开首屏渲染与星标加载，最后迁移 AkShare 调用并验证依赖版本。审计基线为 `359b767`，实施以当前完整工作区为起点。

## 1. 修复 Docker 快速启动（P1）

涉及 `docker/frontend.Dockerfile`、`.env.docker.example`、`README.md`、`README.zh-CN.md` 和 `.github/workflows/ci.yml`。

1. 前端镜像显式加入 `utils/` 和 `proxy.ts`。审计已复现 `@/utils/supabase/*` 缺失导致的编译错误。加入 `proxy.ts` 后，Docker 镜像也会走现有的首页重定向和语言处理。

   ```dockerfile
   COPY utils ./utils
   COPY proxy.ts ./proxy.ts
   ```

2. 将 Docker 模板的 `SUPABASE_URL` 默认留空，把示例地址放在注释中。两份 README 都说明 Supabase 和模型密钥的用途。默认 Docker 启动应能访问本地工作台，有模型密钥时才启用模型驱动的功能。
3. 在 CI 使用模板生成临时 `.env`，运行 `docker compose up -d --build`。用有限次数轮询等待服务就绪，随后检查以下入口。通过和失败都执行 `docker compose down`，失败时输出 Compose 日志。开发机验收使用隔离目录，保护现有 `.env`。

   | 请求 | 预期 |
   | --- | --- |
   | `GET http://localhost:8000/health` | FastAPI 返回 200 |
   | `GET http://localhost:3000/?lang=zh` | 服务端返回 307，跳转到 `/landing?lang=zh` |
   | `GET http://localhost:3000/landing?lang=zh` | 返回中文落地页，功能截图路径可访问 |
   | `GET http://localhost:3000/api/workspace/watchlist` | 通过 Next.js 代理返回 200，验证默认环境能访问工作台 API |

**验收**　干净的 Docker Compose 环境可以按 README 启动，CI 能捕捉镜像文件缺失和前端到后端的连接故障。

## 2. 将星标移出首屏等待路径（P2）

涉及 `app/landing/page.tsx`、`components/landing-header.tsx`。新增服务端展示组件 `components/github-star-count.tsx`，把请求和超时逻辑放在 `lib/github-stars.ts`，便于用 `tests/github-stars.test.mjs` 验证。

1. 为请求逻辑补回归测试。覆盖成功计数、非成功响应、无效 JSON、慢响应头和慢响应体。模拟响应体读取，确认超时时会取消读取并返回空值。
2. 使用 `AbortSignal.timeout(2500)` 覆盖请求与 `response.json()`，保留 Next.js `revalidate: 3600`。用 React `cache()` 让页头和主区共享同一次服务端渲染中的请求。计数只接受非负安全整数。
3. 删除页面函数中对星标结果的等待。页头和主区始终渲染可点击且有可读名称的 GitHub 链接，分别用局部 `Suspense` 加载计数。页头通过 React 节点接收计数内容，日志文章页可继续使用默认链接。
4. 用 Node 22 的生产构建模拟 GitHub 延迟。在普通浏览器请求中确认首屏标题和「进入研究工作台」先到达客户端，星标随后出现或超时隐藏。分别检查中英文和窄屏，确认星标回填不会遮挡按钮。

**验收**　GitHub 响应体延迟超过 2.5 秒时，落地页首屏仍能先显示，星标请求在约 2.5 秒内取消。成功时页头和主区展示同一计数。

## 3. 兼容 AkShare 新旧接口（P2）

涉及 `ashare/monitor.py`、`api/services.py`、`ashare/data.py`、`requirements_api.txt`、`tests/test_monitor_service.py` 和 `tests/test_api_app.py`。

1. 在 `NewsTracker` 的现有抓取边界内集中解析接口名。优先使用新接口名，只有缺少该接口时才使用旧名。个股和全市场新闻共享解析，沿用各自现有的超时、过滤、排序和错误处理。

   | 数据源 | 新名称 | 旧名称 |
   | --- | --- | --- |
   | 财联社 | `stock_news_global_cls` | `stock_info_global_cls` |
   | 新浪财经 | `stock_news_global_sina` | `stock_info_global_sina` |
   | 同花顺 | `stock_news_global_ths` | `stock_info_global_ths` |
   | A 股日线备用行情 | `stock_zh_a_hist_em` | `stock_zh_a_hist` |

   上游分别在 `1.20.41` 和 `1.20.46` 改了新闻和行情接口名。[AKShare 官方变更日志](https://akshare.akfamily.xyz/changelog.html#changelog-rename)

2. 逐项检查项目实际调用的 AkShare 接口，包括巨潮公告、东财个股新闻、资金流和港股热度。仅对已确认有版本差异的接口做兼容。日线回归测试覆盖复权参数和归一化后的日期、OHLCV。
3. 对个股新闻和 `/api/news/global` 补新版名、旧版名、两者都缺失三类离线用例。验证新版名不会被跳过，源缺失时其他新闻源仍返回结果。接口测试中的替身要模拟只存在一个名字的环境。
4. 在两个独立 Python 3.12 环境中安装 `1.18.55` 和实施时选定的较新版本，验证实际导出函数和调用签名，运行测试。具备数据源访问条件时，再分别核验真实新闻和日线备用行情。根据实测结果决定是否移除 `<=1.18.55`，若仍有限制，在依赖文件说明具体接口和版本原因。

**验收**　新旧版本都能走通个股与全市场新闻路径，A 股日线备用路径可用。记录实测的版本，现有 API 响应格式保持兼容。

## 4. 合并前复核

- Python 3.12：`python -m pytest tests/test_api_app.py -q`、`python -m pytest -q`。
- Node 22：`npm run lint`、`npm run build`、`node --test tests/*.test.mjs`。
- 运行 Docker Compose 冒烟检查，确认中英文落地页和工作台入口。
- 检查 `git diff --check` 和最终暂存清单。将 `SignalRibbon` 删除与移除其引用的页面改动一起纳入。确认 4 张 `public/marketing/features/` 截图随页面提交，并排除仓库根目录与 `public/marketing/` 内容重复的 MP4。
