import type { LandingLanguage } from "./landing-copy";

export const landingDetails = {
  en: {
    beta: "Public beta", access: "Hosted research requires sign-in and available credits. Deep research is currently unavailable.",
    trust: "MIT licensed. Research only, not investment advice.",
    sourceTitle: "Read the code. Run it yourself.", sourceBody: "OpenAshare is MIT licensed. Inspect the research workflow, adapt it, or run your own research desk with your own model key.",
    sourceLink: "Read the source on GitHub", setupLink: "Follow the local setup guide", setupTitle: "Your own research desk", setupSteps: ["Clone the repository", "Install Python and Node.js dependencies", "Configure your model key locally", "Start the API and web app"],
    faqTitle: "Before your first question",
    faqs: [
      { title: "Which markets does it cover?", body: "It covers US, mainland China (A-shares), and Hong Kong equities for price history. Company news and eligible US SEC filings depend on the symbol and configured providers." },
      { title: "Where does the data come from?", body: "OpenAshare integrates Yahoo Finance (yfinance), Finnhub, AkShare/Ashare, and SEC EDGAR depending on market and configuration. Market data may be delayed or incomplete and is not a real-time trading feed." },
      { title: "Is it free? What does public beta mean?", body: "The source code is free under the MIT License, while self-hosted model or data providers may charge separately. Hosted research in the public beta requires sign-in and available credits, with Deep research currently suspended." },
      { title: "Is this investment advice?", body: "No, OpenAshare is for research only, does not place trades, and AI answers can contain errors. Always verify original sources and make your own investment decisions." },
    ],
    dataHandling: "Data handling: the workspace supports local browser storage or optional account persistence, and AI requests send your query and retrieved context to the configured model provider—avoid entering confidential data.",
    closing: "Bring your next question.", closingBody: "Start with a company, a headline, or a period on a chart.",
    risk: "For research and information only. Nothing here is a recommendation to buy, sell or hold a security. Market data can be delayed or incomplete, and AI-generated answers can be incorrect. Verify original sources. Investing involves risk, including loss of capital.",
    credits: "Data integrations: Yahoo Finance, Finnhub, AkShare and SEC EDGAR. Availability depends on configuration; no affiliation or endorsement implied.",
    maintainer: "Maintained by Zhiwei Chen", contact: "Feedback on GitHub", data: "Data handling", journal: "Research journal",
  },
  zh: {
    beta: "公开测试版", access: "在线 AI 研究需要登录并有可用额度；深入研究目前暂不可用。", trust: "MIT 开源。仅供研究参考，不构成投资建议。",
    sourceTitle: "读懂代码，也能自己部署。", sourceBody: "OpenAshare 采用 MIT 许可证。你可以检查研究流程、按需修改，也可以使用自己的模型密钥搭建研究工作台。",
    sourceLink: "在 GitHub 查看源码", setupLink: "查看本地部署指南", setupTitle: "搭建自己的研究工作台", setupSteps: ["克隆代码仓库", "安装 Python 与 Node.js 依赖", "在本地配置模型密钥", "启动 API 与网页应用"],
    faqTitle: "开始提问之前",
    faqs: [
      { title: "支持哪些市场？", body: "支持美股、中国内地 A 股与港股的历史行情查询。公司新闻及美股 SEC 披露的可用性取决于具体标的与数据源配置。" },
      { title: "数据来自哪里？", body: "项目按市场接入 Yahoo Finance（yfinance）、Finnhub、AkShare/Ashare 与 SEC EDGAR。行情数据可能延迟或不完整，并非实时交易数据流。" },
      { title: "免费吗？公开测试版有什么限制？", body: "源码按 MIT 许可证免费开放，自行部署时的模型与数据服务可能另行收费。公开测试版在线研究需登录并使用可用额度，深度研究暂未开放。" },
      { title: "这属于投资建议吗？", body: "不属于，OpenAshare 仅用于研究参考且不执行交易，AI 回答也可能存在错误。请务必核验原始来源并独立作出判断。" },
    ],
    dataHandling: "数据处理说明：应用支持浏览器本地存储或可选账号持久化，AI 请求会将问题及检索上下文发送至所配置的模型提供方，请勿输入机密信息。",
    closing: "带着下一个问题，开始研究。", closingBody: "从一家公司、一条新闻，或图表中的一段时间开始。",
    risk: "仅供研究与信息参考，不构成买入、卖出或持有任何证券的建议。行情可能延迟或不完整，AI 回答可能有误，请核验原始来源。投资存在风险，包括本金损失。",
    credits: "数据接入：Yahoo Finance、Finnhub、AkShare 与 SEC EDGAR。实际可用性取决于配置，不代表合作或背书。",
    maintainer: "维护者：Zhiwei Chen", contact: "GitHub 问题反馈", data: "数据处理说明", journal: "研究日志",
  },
} satisfies Record<LandingLanguage, unknown>;
