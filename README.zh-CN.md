<p align="center">
  <img src="public/favicon.svg" alt="OpenAshare Logo" width="96" />
</p>

<h1 align="center">OpenAshare</h1>

<p align="center">
  <strong>面向美股、A 股与港股的开源 AI 股票研究工作台。</strong>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md"><strong>简体中文</strong></a>
</p>

<p align="center">
  <a href="https://github.com/ZhiweiChen-coder/OpenAshare/stargazers"><img src="https://img.shields.io/github/stars/ZhiweiChen-coder/OpenAshare?style=flat&amp;label=Stars&amp;color=0b7568" alt="GitHub Stars" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-16a34a" alt="MIT License" /></a>
  <a href="https://github.com/ZhiweiChen-coder/OpenAshare/actions/workflows/ci.yml"><img src="https://github.com/ZhiweiChen-coder/OpenAshare/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://nextjs.org/"><img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&amp;logoColor=white" alt="Next.js 16" /></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&amp;logoColor=white" alt="FastAPI" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.12+" /></a>
  <a href="https://nodejs.org/"><img src="https://img.shields.io/badge/Node.js-22-339933?logo=nodedotjs&amp;logoColor=white" alt="Node.js 22" /></a>
</p>

<p align="center">
  <strong><a href="https://openashare.com">在线体验 → https://openashare.com</a></strong>
  ·
  <a href="#快速开始">快速开始</a>
  ·
  <a href="#核心功能">核心功能</a>
  ·
  <a href="#加入微信群">加入微信群</a>
</p>

<p align="center">
  <img src="public/marketing/demo-deep-research.jpg" alt="OpenAshare 研究工作台界面：带来源引用的深度研究回答与同步股票图表" width="960" />
</p>

<p align="center">
  <a href="public/marketing/openashare-30s-product.mp4"><strong>观看 30 秒产品演示</strong></a>
</p>

<!-- TODO(maintainer): drag openashare-30s-product.mp4 into the GitHub editor and paste the user-attachments URL here for inline playback -->

## 为什么选择 OpenAshare？

- **回答绑定真实研究证据**：不同于空白聊天框，回答直接关联行情图表、公司新闻、SEC 披露和可追溯的来源链接。
- **区分事实、推断与缺失数据**：将来源事实、模型推断与数据缺口分开呈现，方便在形成判断前核验依据。
- **三地市场合一，可自带密钥自部署**：在一个 MIT 开源工作台内覆盖美股、A 股与港股，支持本地或 Docker 部署并接入任意 OpenAI 兼容模型。

## 核心功能

### 研究工作台与 Agent
- 支持中英文切换的研究工作台，提供快速（Quick）与深度（Deep）研究模式
- 实时流式展示工具调用进度、来源覆盖说明与后续追问建议
- 未配置模型密钥时自动回退到规则分析路径，并支持导出 Markdown 报告与引用来源

### K 线图表与技术分析
- 基于 `lightweight-charts` 的交互式 K 线图，支持 MA20、MA60、MACD、RSI 与 KDJ 指标
- 支持框选图表时间区间，将精确交易日期范围带入 Agent 追问

### 新闻与热点追踪
- 聚合个股新闻、全球市场资讯与主题热点，提供热度评分与关联标的
- 提供市场状态判断（`risk-on` / `neutral` / `risk-off`）与盘前、盘中、盘后研究提示

### 持仓与自选股管理
- 本地自选股与组合持仓管理，计算成本、仓位、盈亏与集中度风险
- 可选接入 Supabase 账号认证与云端工作台持久化

### 美股 SEC 财报与披露
- 通过 SEC EDGAR 股票代码映射与申报记录核验美股公司身份
- 提取标准化的 GAAP/IFRS 财务事实，保留口径、单位、起止日期与原始披露链接

## 支持市场

| 市场 | 代码示例 | 数据覆盖 |
| --- | --- | --- |
| 美股 | `AAPL`、`NVDA` | 历史行情（`yfinance` / Finnhub）、可用公司新闻，以及符合条件公司的 SEC EDGAR 披露。 |
| 中国内地 A 股 | `sh600036`、`sz000001` | A 股搜索与历史行情（Ashare / AkShare），以及中文新闻与板块热点。 |
| 港股 | `00700.HK` | 历史行情、K 线图表与港股市场背景。 |

> 数据覆盖随市场、标的与数据提供方而异，行情可能延迟或缺失，使用前请核对原始来源与日期。

## 架构与技术栈

```mermaid
flowchart LR
  User["研究者 / 交易复盘"] --> UI["Next.js 16 App Router"]
  UI --> API["FastAPI 服务层"]
  API --> Stock["股票与图表服务"]
  API --> News["新闻与热点服务"]
  API --> Portfolio["组合与自选服务"]
  API --> Agent["PydanticAI Agent 编排"]
  Stock --> CN["Ashare / AkShare (A 股与港股)"]
  Stock --> US["yfinance / Finnhub (美股与港股)"]
  Agent --> EDGAR["SEC EDGAR 披露"]
  Agent --> LLM["OpenAI-compatible LLM"]
  Portfolio --> SQLite["SQLite 本地存储"]
  API -. 可选 .-> Supabase["Supabase 认证与云端持久化"]
```

- **Frontend**：Next.js 16（App Router）、React 19、TypeScript、`lightweight-charts`、Three.js
- **Backend**：FastAPI、Pydantic、PydanticAI（`pydantic-ai-slim`）、SSE 流式输出
- **Data & Analysis**：`yfinance`、AkShare、Finnhub、SEC EDGAR、pandas、MyTT
- **Storage**：SQLite（`MONITOR_DB_PATH`）、浏览器本地存储、可选 Supabase
- **AI**：任意兼容 OpenAI 接口的模型服务（`LLM_BASE_URL`、`LLM_MODEL`、`LLM_API_KEY`）

## 快速开始

### 方式一：本地运行

环境要求：**Python 3.12+**、**Node.js 22** 与 **npm**。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements_api.txt
npm install
```

在项目根目录创建 `.env`（不配置密钥也可启动应用，但 AI 研究能力会受限）：

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-flash
```

分别启动 FastAPI 后端与 Next.js 前端：

```bash
./scripts/run_api.sh      # http://127.0.0.1:8000
npm run dev               # http://127.0.0.1:3000
```

打开 [http://localhost:3000](http://localhost:3000)。若本地已有服务占用 `8000` / `3000` 端口，可通过 `API_PORT=8001 ./scripts/run_api.sh`、在 `.env.local` 配置 `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001` 并执行 `npm run dev -- -p 3001` 并行启动。更多美股研究与 SEC 配置说明见 [docs/pydantic-us-research.md](docs/pydantic-us-research.md)。

### 方式二：Docker Compose 启动

`docker-compose.yml` 通过 `env_file` 读取 `.env`，请先复制模板再启动：

```bash
cp .env.docker.example .env
# 可按需在 .env 中配置 LLM_API_KEY 及其他服务
docker compose up --build
```

无需模型密钥即可访问工作台；模型驱动功能需要配置 `LLM_API_KEY`。Supabase 为可选服务，配置后提供账号认证和云端工作台持久化。

- 前端页面：[http://localhost:3000](http://localhost:3000)（通过 `BACKEND_BASE_URL=http://backend:8000` 代理至后端）
- 后端 API：[http://localhost:8000](http://localhost:8000)
- 本地数据与日志挂载在 `./data` 和 `./logs`。

## 主要环境变量配置

| 变量名 | 用途说明 |
| --- | --- |
| `LLM_API_KEY` | OpenAI 兼容模型服务的 API 密钥 |
| `LLM_BASE_URL` | 模型 API 地址（如 `https://api.deepseek.com`） |
| `LLM_MODEL` | 模型标识（如 `deepseek-flash`） |
| `LLM_THINKING_MODE` | 控制 DeepSeek 思考模式开关（`disabled` / `enabled`） |
| `SEC_USER_AGENT` | 请求 SEC EDGAR 时附带的应用名称与联系邮箱 |
| `FINNHUB_API_KEY` | 可选 Finnhub 密钥，用于美股新闻与备用行情 |
| `EASTMONEY_TOKEN` | 可选东方财富在线搜索补全 token |
| `MONITOR_DB_PATH` | SQLite 数据库路径（本地默认 `./data/monitor.db`，Docker 默认 `/app/data/monitor.db`） |
| `BACKEND_BASE_URL` | Next.js 服务端代理使用的 FastAPI 地址 |
| `NEXT_PUBLIC_SITE_URL` | 用于规范链接与邀请链接的公开 HTTPS 域名 |
| `SUPABASE_URL` | 可选 Supabase 项目 URL，用于登录认证与云端工作台同步 |
| `SUPABASE_PUBLISHABLE_KEY` / `SUPABASE_ANON_KEY` | 可选 Supabase 公开密钥 |
| `SUPABASE_SERVICE_ROLE_KEY` | 仅限后端使用的 Supabase 服务端密钥（切勿暴露到浏览器） |
| `SUPABASE_REQUIRE_AUTH` | 云端部署时是否强制要求 Supabase 登录（`true` / `false`） |

完整注释示例见 [.env.docker.example](.env.docker.example)，切勿将真实密钥提交到代码仓库。

## 加入微信群

欢迎扫码加入 OpenAshare 体验群，交流使用体验、研究想法与项目反馈：

<p align="center">
  <img src="assets/community/wechat-group.png" alt="OpenAshare 微信群活码" width="360" />
</p>

## 项目结构

```text
.
├── api/          # FastAPI 入口、schemas、SSE 流式响应与 Agent 编排
├── app/          # Next.js 16 App Router 页面与代理路由
├── components/   # 前端 UI 组件（工作台、图表、落地页）
├── lib/          # 前端 API 客户端、共享 TypeScript 类型、i18n 与 SEO 工具
├── ashare/       # 分析引擎、行情搜索、监控与数据模块
├── docker/       # 后端（Python 3.12）与前端（Node 22）Dockerfile
├── scripts/      # 本地启动与构建脚本
├── tests/        # 后端 pytest 测试与 Node .mjs 单元测试
└── docs/         # 架构、美股研究与部署文档
```

## 测试与验证

```bash
# 后端核心 API 测试
python -m pytest tests/test_api_app.py -q

# 全量离线后端测试
python -m pytest -q

# 前端代码检查、生产构建与 Node 单元测试
npm run lint
npm run build
node --test tests/*.test.mjs
```

## Roadmap

- 扩展中国内地与港股财报/公告覆盖、缓存策略与引用追踪
- 回测引擎、交易日历感知与策略绩效面板
- 更丰富的多公司对比能力与持久化研究记忆
- 团队协作空间与更简洁的一键自部署模板

## 贡献

欢迎提交 Issue 与 Pull Request！请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。安全漏洞请勿公开提交 Issue，请按 [SECURITY.md](SECURITY.md) 通过 GitHub 私密漏洞报告渠道反馈。

## 免责声明

OpenAshare 仅用于研究、学习与工具搭建，**不构成**任何投资建议、证券推荐或交易指令。行情数据可能存在延迟或不完整，AI 回答也可能出错，请务必核对原始来源并自行承担决策责任。

## Star 增长

<a href="https://www.star-history.com/?repos=ZhiweiChen-coder%2FOpenAshare&type=date&legend=top-left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=ZhiweiChen-coder/OpenAshare&type=date&theme=dark&legend=top-left" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=ZhiweiChen-coder/OpenAshare&type=date&legend=top-left" />
    <img alt="OpenAshare GitHub Star History Chart" src="https://api.star-history.com/chart?repos=ZhiweiChen-coder/OpenAshare&type=date&legend=top-left" />
  </picture>
</a>

## License

OpenAshare 基于 [MIT License](LICENSE) 开源。
