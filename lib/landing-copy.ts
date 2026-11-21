import { journalArticles, type JournalArticle } from "./journal-data";

export type LandingLanguage = "en" | "zh";
export type { JournalArticle };

type LandingFeature = {
  id: "agent" | "charts" | "news" | "portfolio";
  title: string;
  description: string;
};

export const landingCopy = {
  en: {
    title: "OpenAshare | AI Stock Research for US, China & Hong Kong",
    description: "An AI stock research desk connecting price charts, company news and cited research across US, mainland China and Hong Kong equities.",
    experience: "Product", journal: "Journal", approach: "Open source", menu: "Menu", close: "Close", language: "Language", beta: "Try the research desk",
    headline: "Trace a stock move back to news and filings.",
    support: "An AI research desk for US, mainland China and Hong Kong stocks. Follow the chart, then check the evidence.",
    primary: "Open the research desk",
    featuresTitle: "Explore the research desk",
    features: [
      {
        id: "agent",
        title: "Ask the research agent",
        description: "Ask about a company and inspect the links and gaps in its answer.",
      },
      {
        id: "charts",
        title: "Explore price charts",
        description: "Select a trading window and follow it up with a question.",
      },
      {
        id: "news",
        title: "Read market news",
        description: "Scan dated headlines and open the original publication.",
      },
      {
        id: "portfolio",
        title: "Review your portfolio",
        description: "Track positions and keep a watchlist across the three markets.",
      },
    ] satisfies LandingFeature[],
    videoUnavailable: "The video could not load.", openVideo: "Open video",
    videoPlayer: "Video player", playVideo: "Play video", pauseVideo: "Pause video", replayVideo: "Replay video",
    videoTimeline: "Video timeline", videoSpeed: "Playback speed", muteVideo: "Mute video", unmuteVideo: "Unmute video",
    videoMore: "More video options", videoOptions: "Video options",
    videoFullscreen: "Fullscreen", exitVideoFullscreen: "Exit fullscreen", videoFullscreenUnavailable: "Fullscreen is unavailable in this browser.",
    demoLabel: "Product demo",
    videoLoading: "Loading video",
    playDemo: "Play demo",
    concept: "RESEARCH IDEA", explore: "Explore the idea",
    articles: journalArticles.en,
    footer: "Research only. Not investment advice.", markets: "US · MAINLAND CHINA · HONG KONG", skip: "Skip to content",
  },
  zh: {
    title: "OpenAshare｜AI 股票研究工作台：美股、A 股与港股",
    description: "连接行情图表、公司新闻与有来源的 AI 研究，支持美股、内地和香港股票的研究工作台。",
    experience: "产品", journal: "研究日志", approach: "开源", menu: "菜单", close: "关闭", language: "语言", beta: "进入研究工作台",
    headline: "从一段股价走势，查到新闻和公告",
    support: "面向美股、A 股与港股的 AI 股票研究工作台。圈定行情区间，追问变化，再核对出处。",
    primary: "进入研究工作台",
    featuresTitle: "探索研究工作台",
    features: [
      {
        id: "agent",
        title: "向研究助手提问",
        description: "围绕公司提问，查看回答依据和数据缺口。",
      },
      {
        id: "charts",
        title: "查看行情图表",
        description: "查看技术指标，框选一段交易区间发起追问。",
      },
      {
        id: "news",
        title: "阅读市场新闻",
        description: "查看新闻日期和来源，打开报道原文。",
      },
      {
        id: "portfolio",
        title: "查看持仓与自选",
        description: "在同一个工作台跟踪三地市场的持仓与自选股。",
      },
    ] satisfies LandingFeature[],
    videoUnavailable: "视频暂时无法加载。", openVideo: "打开视频",
    videoPlayer: "视频播放器", playVideo: "播放视频", pauseVideo: "暂停视频", replayVideo: "重新播放",
    videoTimeline: "视频时间轴", videoSpeed: "播放速度", muteVideo: "静音", unmuteVideo: "取消静音",
    videoMore: "更多视频选项", videoOptions: "视频选项",
    videoFullscreen: "全屏播放", exitVideoFullscreen: "退出全屏", videoFullscreenUnavailable: "当前浏览器暂不支持全屏播放。",
    demoLabel: "产品演示",
    videoLoading: "正在加载视频",
    playDemo: "播放演示",
    concept: "研究思路", explore: "展开研究思路",
    articles: journalArticles.zh,
    footer: "仅供研究参考，不构成投资建议。", markets: "美股 · 内地 · 香港", skip: "跳至正文",
  },
};
