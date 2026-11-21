from types import SimpleNamespace
from datetime import datetime, timezone
import asyncio
import json
import time

from fastapi import HTTPException, Request
from fastapi.testclient import TestClient
import pandas as pd
import pytest

import api.services as services_module
import api.main as main_module
from api.main import (
    AgentMemoryStore,
    _attach_memory_profile,
    _get_pydantic_agent,
    _warm_read_caches,
    agent_service,
    app,
    global_exception_handler,
    news_service,
)
from api.schemas import (
    AIInsight,
    AgentResponse,
    HotspotDetailResponse,
    HotspotHistoryPoint,
    HotspotItem,
    HotspotRelatedStock,
    GlobalNewsItem,
    MarketRegimeResponse,
    NewsItem,
    PortfolioPosition,
    QuoteSnapshot,
    SignalSummary,
    StrategyCandidate,
    StrategyHolding,
    StrategyHoldingAnalysis,
    StrategyHoldingAnalysisResponse,
    StrategyReviewItem,
    StrategyScoreBreakdown,
    StrategyScreenResponse,
    StrategyTodoItem,
    StockAnalysisResponse,
    StockSearchResult,
    UserSettingsResponse,
    WebSearchResult,
)
from api.agent_pydantic import (
    AgentOutput,
    SYSTEM_PROMPT,
    _is_greeting_query,
    _is_generic_hotspot_request,
    _profile_for_model,
    _settings_for_model,
    build_agent_response,
)
from api.supabase_config import SupabaseConfig


client = TestClient(app)


def _enable_hosted_beta_auth(monkeypatch, *, authenticated: bool) -> None:
    config = SupabaseConfig(
        url="https://project.supabase.co",
        anon_key="publishable-test-key",
        require_auth=True,
    )
    monkeypatch.setattr(main_module, "supabase_config", config)
    monkeypatch.setattr(main_module, "credit_service", main_module.CreditService(config))

    if authenticated:
        monkeypatch.setattr(
            main_module,
            "require_supabase_user",
            lambda _request, _config: SimpleNamespace(id="test-user", access_token="test-token"),
        )
    else:
        def reject(_request, _config):
            raise HTTPException(status_code=401, detail="需要 Supabase 登录令牌。")

        monkeypatch.setattr(main_module, "require_supabase_user", reject)


def test_hosted_beta_rejects_unauthenticated_api_requests(monkeypatch):
    _enable_hosted_beta_auth(monkeypatch, authenticated=False)

    response = client.get("/api/news/global")

    assert response.status_code == 401
    assert response.json()["detail"] == "需要 Supabase 登录令牌。"


def test_hosted_beta_auth_error_keeps_cors_headers(monkeypatch):
    _enable_hosted_beta_auth(monkeypatch, authenticated=False)

    response = client.get("/api/news/global", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert response.headers["access-control-allow-credentials"] == "true"


def test_hosted_beta_keeps_health_check_public(monkeypatch):
    _enable_hosted_beta_auth(monkeypatch, authenticated=False)

    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_hosted_beta_blocks_shared_model_settings_updates(monkeypatch):
    _enable_hosted_beta_auth(monkeypatch, authenticated=True)

    response = client.put("/api/settings", json={"llm_base_url": "https://example.invalid"})

    assert response.status_code == 403
    assert "平台管理" in response.json()["detail"]


def test_workspace_bootstrap_keeps_local_fallback_without_supabase(monkeypatch):
    monkeypatch.setattr(main_module, "supabase_config", SupabaseConfig())

    response = client.get("/api/workspace/bootstrap")

    assert response.status_code == 200
    assert response.json() == {
        "storage": "local",
        "user_id": None,
        "settings": None,
        "watchlists": [],
        "sessions": [],
        "pinned_contexts": [],
    }


def test_billing_balance_keeps_local_mode_unlimited(monkeypatch):
    monkeypatch.setattr(main_module, "supabase_config", SupabaseConfig())
    monkeypatch.setattr(main_module, "credit_service", main_module.CreditService(SupabaseConfig()))

    response = client.get("/api/billing/balance")

    assert response.status_code == 200
    assert response.json() == {
        "balance": None,
        "lifetime_granted": 0,
        "lifetime_purchased": 0,
        "lifetime_used": 0,
        "unlimited": True,
    }


def _make_stock_analysis(code: str, name: str, score: int, signal: str, price: float, change_pct: float) -> StockAnalysisResponse:
    return StockAnalysisResponse(
        stock_name=name,
        stock_code=code,
        market="sh" if code.startswith("sh") else "sz",
        quote=QuoteSnapshot(
            stock_name=name,
            stock_code=code,
            current_price=price,
            change=round(price * change_pct / 100, 2),
            change_pct=change_pct,
            open_price=price - 0.3,
            high_price=price + 0.5,
            low_price=price - 0.6,
            volume=123456,
            amplitude_pct=4.6,
            timestamp=datetime.now(timezone.utc),
        ),
        technical_indicators={"RSI": 58.0, "MACD": 0.42},
        signal_summary=SignalSummary(overall_score=score, overall_signal=signal, categories={}),
        technical_commentary=["均线多头排列", "量能平稳"],
        ai_insight=AIInsight(enabled=False),
        chart_series=[],
        metadata={},
    )


def test_search_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.stock_service.search_stocks",
        lambda q, max_results=10: [
            StockSearchResult(
                name="招商银行",
                code="sh600036",
                market="A股-上海",
                category="银行",
                score=95,
                match_type="exact_name",
            )
        ],
    )
    response = client.get("/api/stocks/search", params={"q": "招商银行"})
    assert response.status_code == 200
    assert response.json()[0]["code"] == "sh600036"


def test_deepseek_profile_avoids_required_tool_choice(monkeypatch):
    from openai import AsyncOpenAI
    from pydantic_ai.providers.openai import OpenAIProvider

    provider = OpenAIProvider(
        openai_client=AsyncOpenAI(api_key="test-key", base_url="https://api.deepseek.com")
    )
    profile = _profile_for_model(provider, "deepseek-v4-flash", "https://api.deepseek.com")

    assert profile["supports_forced_tool_choice"] is False
    assert profile["openai_supports_strict_tool_definition"] is False
    assert profile["openai_chat_thinking_field"] == "reasoning_content"
    assert profile["openai_chat_send_back_thinking_parts"] == "field"

    monkeypatch.delenv("LLM_THINKING_MODE", raising=False)
    assert _settings_for_model("deepseek-v4-flash", "https://api.deepseek.com") == {
        "extra_body": {"thinking": {"type": "disabled"}}
    }


def test_agent_query_stream_emits_result_before_done(monkeypatch):
    saved_durations = []
    async def fake_run_agent_request(*args, **kwargs):
        args[3]("answer_delta", 80, "", {"delta": "rejected draft must stay private", "reset": True, "provisional": True})
        args[3]("answer_delta", 80, "", {"delta": "another draft", "reset": True, "provisional": True})
        return AgentResponse(intent="test", summary="测试回答" * 100, payload={})

    monkeypatch.setattr("api.main._run_agent_request", fake_run_agent_request)
    monkeypatch.setattr("api.main._persist_agent_turns", lambda session_id, query, result: saved_durations.append(result.payload['_meta']['latency_seconds']))
    monkeypatch.setattr("api.main._maybe_run_heartbeat", lambda *args, **kwargs: None)

    with client.stream(
        "POST",
        "/api/agent/query/stream",
        json={"query": "测试", "session_id": "sse-regression-test"},
    ) as response:
        assert response.status_code == 200
        response.read()
        body = response.text

    event_names = [
        line.removeprefix("event: ").strip()
        for line in body.splitlines()
        if line.startswith("event:")
    ]
    assert "result" in event_names
    assert "token" in event_names
    assert "done" in event_names
    assert event_names.index("result") < event_names.index("done")
    assert event_names.index("token") < event_names.index("result")
    blocks = [json.loads(block.split('data: ', 1)[1]) for block in body.split('\n\n') if 'data: ' in block]
    tokens = [block['meta'] for block in blocks if block['kind'] == 'token']
    result = next(block['payload'] for block in blocks if block['kind'] == 'result')
    assert result['payload']['_meta']['latency_seconds'] >= 0
    assert saved_durations == [result['payload']['_meta']['latency_seconds']]
    assert len(tokens) > 1
    assert all(token['provisional'] is False and not token.get('reset') for token in tokens)
    assert ''.join(token['delta'] for token in tokens) == result['summary']
    assert 'rejected draft' not in body and 'another draft' not in body
    assert any(block['stage'] == 'check_facts' for block in blocks)


def test_deterministic_agent_greeting_is_brief_and_tool_free():
    response = agent_service.query("你好")

    assert response.intent == "greeting"
    assert "你好" in response.summary
    assert len(response.summary) <= 180
    assert response.payload["_meta"]["tools_used"] == []


@pytest.mark.parametrize(
    "query,expected_phrase",
    [
        ("这票怎么样？", "哪只股票"),
        ("这个消息利好谁？", "哪条新闻"),
        ("帮我分析一下。", "研究哪一类内容"),
    ],
)
def test_deterministic_agent_clarifies_missing_object(query, expected_phrase):
    response = agent_service.query(query)

    assert response.intent == "clarification"
    assert response.clarification is not None
    assert expected_phrase in response.clarification.question
    assert 2 <= len(response.clarification.options) <= 4
    assert response.actions == []
    assert response.payload["_meta"]["tools_used"] == []


def test_ambiguous_query_returns_modal_before_live_model(monkeypatch):
    def fail_if_model_is_loaded():
        raise AssertionError("An ambiguous query should be clarified before any paid model request.")

    monkeypatch.setattr(main_module, "_get_pydantic_agent", fail_if_model_is_loaded)
    response = asyncio.run(
        main_module._run_agent_request(
            main_module.AgentQuery(query="帮我分析一下。", session_id="modal-preflight-test"),
            [],
            {},
        )
    )

    assert response.intent == "clarification"
    assert response.clarification is not None
    assert response.clarification.question == "你想研究哪一类内容？"
    assert response.payload["_meta"]["tools_used"] == []


def test_generic_hotspot_tool_policy_is_narrow():
    assert _is_generic_hotspot_request("今天有什么热点？") is True
    assert _is_generic_hotspot_request("科技板块为什么是热点？") is False


def test_pure_greeting_is_fast_path_candidate():
    assert _is_greeting_query("你好！") is True
    assert _is_greeting_query("分析招商银行") is False


def test_analysis_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.stock_service.get_stock_analysis",
        lambda code, include_ai=True: StockAnalysisResponse(
            stock_name="招商银行",
            stock_code=code,
            market="sh",
            quote=QuoteSnapshot(
                stock_name="招商银行",
                stock_code=code,
                current_price=42.5,
                change=1.2,
                change_pct=2.9,
                open_price=41.1,
                high_price=42.8,
                low_price=40.9,
                volume=123456,
                amplitude_pct=4.6,
                timestamp=datetime.now(timezone.utc),
            ),
            technical_indicators={"RSI": 58.0, "MACD": 0.42},
            signal_summary=SignalSummary(overall_score=4, overall_signal="看涨", categories={}),
            technical_commentary=["均线多头排列"],
            ai_insight=AIInsight(enabled=False),
            chart_series=[],
            metadata={},
        ),
    )
    response = client.get("/api/stocks/sh600036/analysis")
    assert response.status_code == 200
    payload = response.json()
    assert payload["stock_name"] == "招商银行"
    assert payload["signal_summary"]["overall_score"] == 4


def test_ai_analysis_response_is_private_no_store(monkeypatch):
    monkeypatch.setattr(
        "api.main.stock_service.get_stock_analysis",
        lambda code, include_ai=True: _make_stock_analysis(code, "招商银行", 4, "看涨", 42.5, 2.9),
    )
    response = client.get("/api/stocks/sh600036/analysis", params={"include_ai": "true"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    vary_tokens = {token.strip().lower() for token in response.headers.get("vary", "").split(",") if token.strip()}
    assert "cookie" in vary_tokens


def test_public_analysis_response_keeps_public_cache(monkeypatch):
    monkeypatch.setattr(
        "api.main.stock_service.get_stock_analysis",
        lambda code, include_ai=True: _make_stock_analysis(code, "招商银行", 4, "看涨", 42.5, 2.9),
    )
    response = client.get("/api/stocks/sh600036/analysis", params={"include_ai": "false"})
    assert response.status_code == 200
    assert response.headers["cache-control"].startswith("public, max-age=120")
    vary_tokens = {token.strip().lower() for token in response.headers.get("vary", "").split(",") if token.strip()}
    assert "cookie" not in vary_tokens


def test_stock_analysis_preserves_streamed_ai_insight_metadata(monkeypatch):
    service = services_module.StockAnalysisService(config=services_module.Config())
    dataframe = pd.DataFrame(
        [
            {
                "date": "2026-03-08",
                "open": 41.1,
                "high": 42.8,
                "low": 40.9,
                "close": 42.5,
                "volume": 123456,
                "RSI": 58,
                "MACD": 0.42,
            }
        ]
    )
    bundle = services_module.AnalyzerBundle(
        analyzer=SimpleNamespace(llm=None, llm_base_url=None, llm_model=None),
        analysis={
            "股票名称": "招商银行",
            "股票代码": "sh600036",
            "基础数据": {
                "最新价格": 42.5,
                "涨跌": 1.2,
                "涨跌幅": 2.9,
                "开盘价": 41.1,
                "最高价": 42.8,
                "最低价": 40.9,
                "成交量": 123456,
                "振幅": 4.6,
            },
            "技术分析建议": ["均线多头排列"],
        },
        signals={"overall_score": 4, "overall_signal": "看涨"},
        dataframe=dataframe,
        ai_text="AI 分析已生成",
        ai_requested=True,
        ai_provider="https://api.deepseek.com",
        ai_model="deepseek-chat",
    )
    monkeypatch.setattr(service, "build_analysis_bundle", lambda *args, **kwargs: bundle)

    response = service.get_stock_analysis(
        "sh600036",
        include_ai=True,
        progress_callback=lambda *args, **kwargs: None,
        request_id="stream-test",
    )

    assert response.ai_insight.enabled is True
    assert response.ai_insight.content == "AI 分析已生成"
    assert response.ai_insight.provider == "https://api.deepseek.com"
    assert response.ai_insight.model == "deepseek-chat"


def test_global_exception_handler_hides_internal_details():
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/boom",
            "headers": [(b"x-request-id", b"test-request-id")],
            "query_string": b"",
            "server": ("testserver", 80),
            "scheme": "http",
            "client": ("testclient", 50000),
        }
    )
    response = asyncio.run(global_exception_handler(request, RuntimeError("secret database path")))
    payload = json.loads(response.body)
    assert response.status_code == 500
    assert payload == {"detail": "Internal server error", "request_id": "test-request-id"}


def test_get_settings_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.settings_store.get_settings",
        lambda: UserSettingsResponse(
            llm_model="deepseek-reasoner",
            llm_base_url="https://api.deepseek.com",
            llm_configured=True,
            updated_at="2026-03-12T10:00:00+00:00",
        ),
    )
    response = client.get("/api/settings")
    assert response.status_code == 200
    payload = response.json()
    assert payload["llm_model"] == "deepseek-reasoner"
    assert payload["llm_model_source"] == "env"
    assert "model_options" not in payload


def test_update_settings_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.settings_store.update_settings",
        lambda llm_base_url=None, llm_api_key=None: UserSettingsResponse(
            llm_model="deepseek-reasoner",
            llm_base_url=llm_base_url or "https://api.deepseek.com",
            llm_configured=True,
            updated_at="2026-03-12T10:05:00+00:00",
        ),
    )
    response = client.put("/api/settings", json={"llm_base_url": "https://api.deepseek.com"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["llm_model"] == "deepseek-reasoner"

    rejected = client.put("/api/settings", json={"llm_model": "user-controlled-model"})
    assert rejected.status_code == 422


def test_news_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.news_service.get_stock_news",
        lambda code, limit=20: [
            NewsItem(
                id="1",
                stock_code=code,
                stock_name="招商银行",
                source="测试源",
                published_at="2026-03-08T00:00:00Z",
                title="招商银行回购计划",
                summary="利好消息",
                sentiment="bullish",
                impact_level=4,
                ai_takeaway="偏利好",
            )
        ],
    )
    response = client.get("/api/stocks/sh600036/news")
    assert response.status_code == 200
    assert response.json()[0]["sentiment"] == "bullish"


def test_hotspots_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.hotspot_service.list_hotspots",
        lambda limit=10: [
            HotspotItem(
                topic_name="AI算力",
                heat_score=8,
                reason="多条消息提及",
                related_stocks=[HotspotRelatedStock(stock_name="海光信息", stock_code="sh688041", reason="主题相关")],
                trend_direction="up",
                ai_summary="算力主题升温",
            )
        ],
    )
    response = client.get("/api/hotspots")
    assert response.status_code == 200
    assert response.json()[0]["topic_name"] == "AI算力"


def test_global_news_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.news_service.get_global_news",
        lambda limit=20: [
            GlobalNewsItem(
                id="global-1",
                title="OpenAI 与 Amazon 签下新算力订单",
                summary="科技大厂加码 AI 基础设施。",
                source="财联社",
                published_at="2026-03-08T00:00:00Z",
                category="technology",
                topic="AI与科技巨头",
                impact_level=5,
                related_symbols=["OpenAI", "Amazon"],
            )
        ],
    )
    response = client.get("/api/news/global")
    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["topic"] == "AI与科技巨头"
    assert payload[0]["impact_level"] == 5


def test_web_search_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.web_search_service.search",
        lambda q, limit=8: [
            WebSearchResult(
                id="web-1",
                title="OpenAI signs cloud deal with Amazon",
                snippet="Live web result for AI infrastructure expansion.",
                url="https://example.com/openai-amazon",
                source="example.com",
                provider="duckduckgo_html",
                query=q,
            )
        ],
    )
    response = client.get("/api/web/search", params={"q": "OpenAI Amazon order"})
    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["provider"] == "duckduckgo_html"
    assert payload[0]["url"] == "https://example.com/openai-amazon"


def test_hotspot_detail_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.hotspot_service.get_hotspot_detail",
        lambda topic_name: HotspotDetailResponse(
            topic=HotspotItem(
                topic_name=topic_name,
                heat_score=8,
                reason="多条消息提及",
                related_stocks=[HotspotRelatedStock(stock_name="海光信息", stock_code="sh688041", reason="主题相关")],
                trend_direction="up",
                ai_summary="算力主题升温",
            ),
            related_news=[
                NewsItem(
                    id="news-1",
                    stock_code="sh688041",
                    stock_name="海光信息",
                    source="测试源",
                    published_at="2026-03-08T00:00:00Z",
                    title="海光信息与算力主题相关",
                    summary="消息摘要",
                    sentiment="bullish",
                    impact_level=4,
                )
            ],
            history=[HotspotHistoryPoint(date="2026-03-08", score=8, count=2)],
        ),
    )
    response = client.get("/api/hotspots/AI%E7%AE%97%E5%8A%9B")
    assert response.status_code == 200
    payload = response.json()
    assert payload["topic"]["topic_name"] == "AI算力"
    assert payload["related_news"][0]["stock_code"] == "sh688041"


def test_can_slim_screen_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.strategy_service.screen_can_slim",
        lambda scope="hotspot", topic=None, limit=8: StrategyScreenResponse(
            strategy_key="can_slim",
            scope=scope,
            topic=topic,
            generated_at=datetime.now(timezone.utc),
            candidates=[
                {
                    "strategy_key": "can_slim",
                    "stock_code": "sh688041",
                    "stock_name": "海光信息",
                    "market": "sh",
                    "score": StrategyScoreBreakdown(c=80, a=75, n=88, s=70, l=82, i=68, m=76, total=79.1),
                    "factor_notes": {"c": "动量偏强"},
                    "reasons": ["接近阶段新高"],
                    "risks": ["量能持续性需要确认"],
                    "source_scope": scope,
                    "source_topic": topic,
                    "metadata": {},
                }
            ],
        ),
    )
    response = client.get("/api/strategies/can-slim/screen", params={"scope": "hotspot", "topic": "AI算力"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["strategy_key"] == "can_slim"
    assert payload["candidates"][0]["stock_code"] == "sh688041"


def test_strategy_holdings_endpoints(monkeypatch):
    fixture_holding = StrategyHolding(
        id=1,
        strategy_key="can_slim",
        stock_code="sh688041",
        stock_name="海光信息",
        entry_price=120.5,
        quantity=100,
        entry_date="2026-03-08",
        status="holding",
    )
    fixture_analysis = StrategyHoldingAnalysisResponse(
        total_cost=12050,
        total_market_value=12800,
        total_pnl=750,
        total_pnl_pct=6.22,
        total_realized_pnl=0,
        holding_count=1,
        active_count=1,
        exited_count=0,
        invalidated_count=0,
        win_rate_pct=0,
        average_score=79.1,
        todo_items=[
            StrategyTodoItem(
                holding_id=1,
                stock_code="sh688041",
                stock_name="海光信息",
                status="holding",
                action_label="继续持有",
                action_reason="趋势仍然有效",
                priority=40,
            )
        ],
        review_items=[],
        holdings=[
            StrategyHoldingAnalysis(
                holding=fixture_holding,
                current_price=128,
                market_value=12800,
                pnl=750,
                pnl_pct=6.22,
                realized_pnl=0,
                realized_pnl_pct=0,
                strategy_score=StrategyScoreBreakdown(c=80, a=75, n=88, s=70, l=82, i=68, m=76, total=79.1),
                thesis_status="active",
                factor_notes={"c": "动量偏强"},
                action_label="继续持有",
                action_reason="趋势仍然有效",
                trigger_hits=[],
                alerts=["趋势仍然有效"],
            )
        ],
    )
    monkeypatch.setattr("api.main.strategy_service.list_holdings", lambda: [fixture_holding])
    monkeypatch.setattr("api.main.strategy_service.create_holding", lambda holding: fixture_holding)
    monkeypatch.setattr("api.main.strategy_service.analyze_holdings", lambda: fixture_analysis)
    monkeypatch.setattr("api.main.strategy_service.refresh_holdings", lambda: fixture_analysis)

    list_response = client.get("/api/strategy-holdings")
    assert list_response.status_code == 200
    assert list_response.json()[0]["strategy_key"] == "can_slim"

    create_response = client.post(
        "/api/strategy-holdings",
        json={
            "strategy_key": "can_slim",
            "stock_code": "sh688041",
            "stock_name": "海光信息",
            "entry_price": 120.5,
            "quantity": 100,
            "status": "holding",
        },
    )
    assert create_response.status_code == 201
    assert create_response.json()["stock_code"] == "sh688041"

    analysis_response = client.get("/api/strategy-holdings/analysis")
    assert analysis_response.status_code == 200
    assert analysis_response.json()["holdings"][0]["thesis_status"] == "active"
    assert analysis_response.json()["todo_items"][0]["stock_code"] == "sh688041"

    refresh_response = client.post("/api/strategy-holdings/refresh")
    assert refresh_response.status_code == 200
    assert refresh_response.json()["total_pnl"] == 750


def test_degraded_strategy_scores_are_not_reusable(tmp_path):
    service = services_module.StrategyService(
        stock_service=SimpleNamespace(),
        news_service=SimpleNamespace(),
        hotspot_service=SimpleNamespace(),
        market_service=SimpleNamespace(),
        store=services_module.StrategyHoldingStore(db_path=str(tmp_path / "strategy.db")),
        portfolio_store=services_module.PortfolioStore(db_path=str(tmp_path / "portfolio.db")),
    )
    holding = StrategyHolding(
        id=1,
        strategy_key="can_slim",
        stock_code="sh688041",
        stock_name="海光信息",
        entry_price=120,
        quantity=100,
        status="holding",
    )
    degraded = StrategyHoldingAnalysis(
        holding=holding,
        current_price=120,
        market_value=12000,
        pnl=0,
        pnl_pct=0,
        strategy_score=StrategyScoreBreakdown(c=72, a=72, n=72, s=72, l=72, i=72, m=72, total=72),
        thesis_status="active",
        action_label="继续持有",
        action_reason="行情暂不可用",
        analysis_status="degraded",
    )

    summary = service._summarize_holdings_analysis([degraded])

    assert service._has_reusable_holding_analysis(degraded) is False
    assert service._has_reusable_holding_analysis(degraded.model_copy(update={"analysis_status": "live"})) is True
    assert summary.average_score == 0


def test_portfolio_missing_mutations_return_404(monkeypatch):

    def raise_missing(*args, **kwargs):
        raise services_module.NotFoundError("Portfolio position 999 not found")

    monkeypatch.setattr("api.main.portfolio_service.update_position", raise_missing)
    monkeypatch.setattr("api.main.portfolio_service.delete_position", raise_missing)

    update_response = client.put(
        "/api/portfolio/positions/999",
        json={
            "stock_code": "sh600036",
            "stock_name": "招商银行",
            "cost_price": 42.5,
            "quantity": 100,
            "weight_pct": 20,
        },
    )
    assert update_response.status_code == 404

    delete_response = client.delete("/api/portfolio/positions/999")
    assert delete_response.status_code == 404


def test_strategy_holding_missing_mutations_return_404(monkeypatch):

    def raise_missing(*args, **kwargs):
        raise services_module.NotFoundError("Strategy holding 999 not found")

    monkeypatch.setattr("api.main.strategy_service.update_holding", raise_missing)
    monkeypatch.setattr("api.main.strategy_service.delete_holding", raise_missing)

    update_response = client.put(
        "/api/strategy-holdings/999",
        json={
            "strategy_key": "can_slim",
            "stock_code": "sh688041",
            "stock_name": "海光信息",
            "entry_price": 120.5,
            "quantity": 100,
            "status": "holding",
        },
    )
    assert update_response.status_code == 404

    delete_response = client.delete("/api/strategy-holdings/999")
    assert delete_response.status_code == 404


def test_market_regime_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.market_service.get_market_regime",
        lambda: MarketRegimeResponse(
            regime="risk_on",
            score=74.5,
            action_bias="允许跟随主线做多。",
            position_guidance="建议总仓 50%-70%。",
            summary="市场偏进攻。",
            notes=["主要指数大多站上 MA20。"],
            indices=[],
        ),
    )
    response = client.get("/api/market-regime")
    assert response.status_code == 200
    payload = response.json()
    assert payload["regime"] == "risk_on"
    assert payload["score"] == 74.5


def test_market_regime_fallback_is_loading():
    fallback = services_module.MarketService._build_market_regime_fallback()

    assert fallback.is_loading is True
    assert fallback.indices == []
    assert "加载" in fallback.summary


def test_strategy_holding_store_normalizes_exit_fields(tmp_path):
    from api.services import StrategyHoldingStore

    store = StrategyHoldingStore(db_path=str(tmp_path / "strategy.db"))
    created = store.create_holding(
        StrategyHolding(
            strategy_key="can_slim",
            stock_code="sh688041",
            stock_name="海光信息",
            entry_price=120.5,
            quantity=100,
            status="exited",
        )
    )

    assert created.exit_price == 120.5
    assert created.exit_date is not None


def test_strategy_holding_store_persists_trade_plan_fields(tmp_path):
    from api.services import StrategyHoldingStore

    store = StrategyHoldingStore(db_path=str(tmp_path / "strategy.db"))
    created = store.create_holding(
        StrategyHolding(
            strategy_key="can_slim",
            stock_code="sh688041",
            stock_name="海光信息",
            entry_price=120.5,
            quantity=100,
            status="planned",
            source_topic="AI算力",
            plan_reason="主线热度高，趋势结构完整。",
            plan_entry_trigger="放量突破前高",
            plan_entry_zone="118.00-122.00",
            plan_stop_loss=111.0,
            plan_take_profit=138.0,
            plan_max_position_pct=15,
        )
    )

    assert created.source_topic == "AI算力"
    assert created.plan_entry_zone == "118.00-122.00"
    assert created.plan_stop_loss == 111.0
    assert created.plan_take_profit == 138.0
    assert created.plan_max_position_pct == 15

    loaded = store.list_holdings()[0]
    assert loaded.plan_reason == "主线热度高，趋势结构完整。"
    assert loaded.status == "planned"


def test_portfolio_store_raises_not_found_for_missing_update_and_delete(tmp_path):
    from api.services import NotFoundError, PortfolioStore

    store = PortfolioStore(db_path=str(tmp_path / "portfolio.db"))
    position = PortfolioPosition(
        stock_code="sh600036",
        stock_name="招商银行",
        cost_price=42.5,
        quantity=100,
        weight_pct=20,
    )

    with pytest.raises(NotFoundError):
        store.update_position(999, position)
    with pytest.raises(NotFoundError):
        store.delete_position(999)


def test_portfolio_analysis_uses_non_ai_stock_analysis(tmp_path):
    from api.services import PortfolioService, PortfolioStore

    store = PortfolioStore(db_path=str(tmp_path / "portfolio.db"))
    store.create_position(
        PortfolioPosition(
            stock_code="sh600036",
            stock_name="招商银行",
            cost_price=40,
            quantity=100,
            weight_pct=20,
        )
    )
    calls: list[tuple[str, bool]] = []

    class FakeAnalysisService:
        def get_stock_analysis(self, code: str, include_ai: bool = True):
            calls.append((code, include_ai))
            return _make_stock_analysis(code, "招商银行", 4, "看涨", 42.5, 2.9)

    service = PortfolioService(store=store, analysis_service=FakeAnalysisService())
    response = service.analyze_portfolio()

    assert calls == [("sh600036", False)]
    assert response.positions[0].current_price == 42.5


def test_strategy_holding_store_raises_not_found_for_missing_update_and_delete(tmp_path):
    from api.services import NotFoundError, StrategyHoldingStore

    store = StrategyHoldingStore(db_path=str(tmp_path / "strategy.db"))
    holding = StrategyHolding(
        strategy_key="can_slim",
        stock_code="sh688041",
        stock_name="海光信息",
        entry_price=120.5,
        quantity=100,
        status="holding",
    )

    with pytest.raises(NotFoundError):
        store.update_holding(999, holding)
    with pytest.raises(NotFoundError):
        store.delete_holding(999)


def test_strategy_holdings_analysis_keeps_saved_records_when_quote_fetch_fails(monkeypatch):
    holding = StrategyHolding(
        id=9,
        strategy_key="can_slim",
        stock_code="sh600105",
        stock_name="永鼎股份",
        entry_price=41.4,
        quantity=900,
        status="holding",
    )
    monkeypatch.setattr("api.main.strategy_service.store.list_holdings", lambda: [holding])
    monkeypatch.setattr(
        "api.main.strategy_service.market_service.get_market_regime",
        lambda: MarketRegimeResponse(
            regime="neutral",
            score=50,
            action_bias="轻仓试错。",
            position_guidance="建议控制仓位。",
            summary="市场中性。",
            notes=[],
            indices=[],
        ),
    )

    def raise_unavailable(candidate, scope, topic):
        raise ValueError(f"Unable to fetch stock data for {candidate['code']}")

    monkeypatch.setattr("api.main.strategy_service._score_candidate", raise_unavailable)

    response = client.get("/api/strategy-holdings/analysis")

    assert response.status_code == 200
    payload = response.json()
    assert payload["holding_count"] == 1
    assert payload["holdings"][0]["holding"]["stock_code"] == "sh600105"
    assert payload["holdings"][0]["current_price"] == 41.4
    assert payload["holdings"][0]["action_label"] == "继续持有"
    assert "持仓记录已保存" in payload["holdings"][0]["action_reason"]
    assert "行情暂不可用" in payload["holdings"][0]["alerts"][0]


def test_strategy_holdings_sync_portfolio_snapshot_store(tmp_path):
    from api.services import PortfolioStore, StrategyHoldingStore, StrategyService

    db_path = str(tmp_path / "portfolio.db")
    strategy_store = StrategyHoldingStore(db_path=db_path)
    portfolio_store = PortfolioStore(db_path=db_path)
    service = StrategyService(
        stock_service=SimpleNamespace(),
        news_service=SimpleNamespace(),
        hotspot_service=SimpleNamespace(),
        store=strategy_store,
        portfolio_store=portfolio_store,
    )

    created = service.create_holding(
        StrategyHolding(
            strategy_key="can_slim",
            stock_code="sh603986",
            stock_name="兆易创新",
            entry_price=274.63,
            quantity=1300,
            status="holding",
        )
    )
    positions = portfolio_store.list_positions()
    assert len(positions) == 1
    assert positions[0].stock_code == "sh603986"
    assert positions[0].cost_price == 274.63
    assert positions[0].quantity == 1300

    service.update_holding(
        created.id,
        StrategyHolding(
            strategy_key="can_slim",
            stock_code="sh603986",
            stock_name="兆易创新",
            entry_price=274.63,
            quantity=1300,
            status="planned",
        ),
    )
    assert portfolio_store.list_positions() == []


def test_hotspots_are_news_driven_not_single_stock_topic(monkeypatch):
    services_module._HOTSPOTS_CACHE = None
    services_module._HOTSPOTS_CACHE_TIME = 0
    monkeypatch.setattr("api.main.hotspot_service.state_store.get_recent_alerts", lambda limit=100: [])
    monkeypatch.setattr("api.main.hotspot_service._fetch_hk_rankings_with_timeout", lambda timeout_sec=4.0: [])
    monkeypatch.setattr(
        "api.main.hotspot_service.news_service.get_global_news",
        lambda limit=20: [
            GlobalNewsItem(
                id="global-tech-1",
                title="OpenAI 与 Amazon 扩大算力合作",
                summary="AI 基础设施和芯片需求继续提升。",
                source="财联社",
                published_at="2026-03-12T00:00:00Z",
                category="technology",
                topic="AI与科技巨头",
                impact_level=5,
                related_symbols=["OpenAI", "Amazon", "NVIDIA"],
            )
        ],
    )
    response = client.get("/api/hotspots")
    assert response.status_code == 200
    payload = response.json()
    topic_names = [item["topic_name"] for item in payload]
    assert "科技" in topic_names
    assert "原油" not in topic_names
    assert "油气" not in topic_names


def test_hotspot_related_stocks_stay_inside_sector(monkeypatch):
    services_module._HOTSPOTS_CACHE = None
    services_module._HOTSPOTS_CACHE_TIME = 0
    monkeypatch.setattr("api.main.hotspot_service.state_store.get_recent_alerts", lambda limit=100: [])
    monkeypatch.setattr("api.main.hotspot_service._fetch_hk_rankings_with_timeout", lambda timeout_sec=4.0: [])
    monkeypatch.setattr(
        "api.main.hotspot_service.news_service.get_global_news",
        lambda limit=20: [
            GlobalNewsItem(
                id="global-mixed-1",
                title="OpenAI 与 Amazon 扩大算力合作，中国石油供应链消息同步发酵",
                summary="AI 基础设施和芯片需求继续提升，同时能源供应链也受关注。",
                source="财联社",
                published_at="2026-04-24T00:00:00Z",
                category="technology",
                topic="AI与科技巨头",
                impact_level=5,
                related_symbols=["OpenAI", "Amazon", "NVIDIA", "中国石油", "中国海油"],
            )
        ],
    )
    response = client.get("/api/hotspots")
    assert response.status_code == 200
    technology = next(item for item in response.json() if item["topic_name"] == "科技")
    stock_names = {stock["stock_name"] for stock in technology["related_stocks"]}
    assert "中国石油" not in stock_names
    assert "中国海油" not in stock_names
    assert {"海光信息", "海康威视"} & stock_names


def test_hotspot_related_stocks_dedupe_company_aliases():
    from api.services import HotspotService

    stocks = HotspotService._dedupe_related_stocks(
        [
            HotspotRelatedStock(stock_name="中国海油", stock_code="00883.HK", reason="H股"),
            HotspotRelatedStock(stock_name="中国海洋石油", stock_code="sh600938", reason="A股"),
            HotspotRelatedStock(stock_name="中国石油", stock_code="00857.HK", reason="能源"),
        ],
        limit=5,
    )
    assert [stock.stock_name for stock in stocks] == ["中国海油", "中国石油"]


def test_classify_global_topic_detects_cctv_digest():
    title = (
        "【4月18日《新闻联播》主要内容】今天《新闻联播》主要内容有：1.【新思想引领新征程】"
        "推进数字中国建设 打造高质量发展新引擎； 2.丁薛祥访问土库曼斯坦"
    )
    meta = news_service._classify_global_topic(title, title, "test")
    assert meta["topic"].startswith("国内时政 ·")
    assert "数字中国" in meta["topic"]
    assert meta["category"] == "domestic"
    assert meta["region"] == "asia"


def test_classify_global_topic_plain_openai_still_uses_rules():
    meta = news_service._classify_global_topic(
        "OpenAI 与 Amazon 签下新算力订单",
        "科技大厂加码 AI 基础设施。",
        "test",
    )
    assert meta["topic"] == "AI与科技巨头"


def test_global_news_service_uses_cache(monkeypatch):
    news_service._response_cache.clear()
    call_counter = {"count": 0}

    def fake_fetch(dataset_name):
        call_counter["count"] += 1
        return pd.DataFrame(
            [
                {
                    "标题": f"{dataset_name} OpenAI 扩大算力合作",
                    "摘要": "AI 算力链继续升温",
                    "发布时间": "2026-03-12T00:00:00Z",
                }
            ]
        )

    monkeypatch.setattr("api.main.news_service.tracker._fetch_ak_news", fake_fetch)
    first = news_service.get_global_news(limit=3)
    second = news_service.get_global_news(limit=3)
    assert len(first) == len(second) == 3
    assert call_counter["count"] == 4


def test_global_news_fetches_sources_concurrently(monkeypatch):
    news_service._response_cache.clear()

    def fake_fetch(dataset_name):
        time.sleep(0.2)
        return pd.DataFrame(
            [
                {
                    "标题": f"{dataset_name} OpenAI 扩大算力合作",
                    "摘要": "AI 算力链继续升温",
                    "发布时间": "2026-03-12T00:00:00Z",
                }
            ]
        )

    monkeypatch.setattr("api.main.news_service.tracker._fetch_ak_news", fake_fetch)

    started_at = time.monotonic()
    result = news_service.get_global_news(limit=4)
    elapsed = time.monotonic() - started_at

    assert len(result) == 4
    assert elapsed < 0.6


def test_global_news_endpoint_supports_etag(monkeypatch):
    monkeypatch.setattr(
        "api.main.news_service.get_global_news",
        lambda limit=20: [
            GlobalNewsItem(
                id="global-etag-1",
                title="OpenAI 与 Amazon 签下新算力订单",
                summary="科技大厂加码 AI 基础设施。",
                source="财联社",
                published_at="2026-03-08T00:00:00Z",
                category="technology",
                topic="AI与科技巨头",
                impact_level=5,
                related_symbols=["OpenAI", "Amazon"],
            )
        ],
    )
    first = client.get("/api/news/global")
    assert first.status_code == 200
    assert "etag" in first.headers
    assert "max-age=60" in first.headers.get("cache-control", "")
    second = client.get("/api/news/global", headers={"If-None-Match": first.headers["etag"]})
    assert second.status_code == 304


def test_warm_read_caches_calls_news_and_hotspots(monkeypatch):
    counters = {"global_news": 0, "hotspots": 0}

    def fake_global_news(limit=20):
        counters["global_news"] += 1
        return []

    def fake_hotspots(limit=10):
        counters["hotspots"] += 1
        return []

    monkeypatch.setattr("api.main.news_service.get_global_news", fake_global_news)
    monkeypatch.setattr("api.main.hotspot_service.list_hotspots", fake_hotspots)
    _warm_read_caches()
    assert counters == {"global_news": 1, "hotspots": 1}


def test_agent_query_supports_chinese_stock_name(monkeypatch):
    agent_service._cache.clear()
    # Exercise the deterministic resolver without using local model credentials.
    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (None, None))
    monkeypatch.setattr(
        "api.main.agent_service.stock_service.get_stock_analysis",
        lambda code, include_ai=False: _make_stock_analysis(code, "中国海油", 4, "看涨", 28.6, 1.8),
    )
    response = client.post("/api/agent/query", json={"query": "分析中国海油", "session_id": "test-cn-name"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "stock_analysis"
    assert payload["payload"]["stock_code"] == "sh600938"
    assert payload["payload"]["_meta"]["slots"]["current_stock"]["name"] == "中国海油"
    assert payload["payload"]["_meta"]["rewritten_query"] == "分析中国海油"


def test_agent_query_supports_chinese_alias_name(monkeypatch):
    agent_service._cache.clear()
    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (None, None))
    monkeypatch.setattr(
        "api.main.agent_service.stock_service.get_stock_analysis",
        lambda code, include_ai=False: _make_stock_analysis(code, "中国海油", 4, "看涨", 28.6, 1.8),
    )
    response = client.post("/api/agent/query", json={"query": "能分析下中国海洋石油吗", "session_id": "test-cn-alias"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "stock_analysis"
    assert payload["payload"]["stock_code"] == "sh600938"
    assert payload["payload"]["stock_name"] == "中国海油"
    assert payload["payload"]["_meta"]["slots"]["current_stock"]["name"] == "中国海油"


def test_agent_query_uses_history_for_sector_comparison(monkeypatch):
    agent_service._cache.clear()
    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (None, None))

    def fake_get_stock_analysis(code, include_ai=False):
        fixtures = {
            "sh600036": _make_stock_analysis("sh600036", "招商银行", 5, "看涨", 39.5, 1.2),
            "sz000001": _make_stock_analysis("sz000001", "平安银行", 4, "看涨", 12.3, 0.9),
            "sh601398": _make_stock_analysis("sh601398", "工商银行", 4, "看涨", 7.2, 0.8),
            "sh601939": _make_stock_analysis("sh601939", "建设银行", 3, "中性", 8.8, 0.4),
        }
        return fixtures[code]

    monkeypatch.setattr("api.main.agent_service.stock_service.get_stock_analysis", fake_get_stock_analysis)

    response = client.post(
        "/api/agent/query",
        json={
            "query": "对比同板块股票表现",
            "session_id": "test-compare",
            "history": [
                {
                    "role": "agent",
                    "content": "招商银行 当前偏强",
                    "intent": "stock_analysis",
                    "stock_code": "sh600036",
                    "stock_name": "招商银行",
                }
            ],
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "stock_comparison"
    assert payload["payload"]["stock_code"] == "sh600036"
    assert payload["payload"]["comparison"]["category"] == "银行"
    assert len(payload["payload"]["comparison"]["items"]) >= 2
    assert payload["payload"]["_meta"]["slots"]["comparison_mode"] == "sector"


def test_agent_query_returns_candidates_for_low_confidence_stock_match(monkeypatch):
    agent_service._cache.clear()
    # This test covers deterministic candidate selection, not the configured
    # external model. Keep it isolated from a developer's local LLM settings.
    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (None, None))

    def fake_search(query, max_results=10):
        return [
            StockSearchResult(
                name="隆基绿能",
                code="sh601012",
                market="A股-上海",
                category="新能源",
                score=62,
                match_type="fuzzy_name",
            )
        ]

    monkeypatch.setattr("api.main.agent_service.stock_service.search_stocks", fake_search)
    # No session ID: persisted local memory from a prior test run must not
    # turn this intentionally ambiguous query into a concrete stock target.
    response = client.post("/api/agent/query", json={"query": "分析能吗"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "stock_candidates"
    assert payload["payload"]["candidates"][0]["code"] == "sh601012"


def test_agent_query_returns_help_for_capability_questions(monkeypatch):
    agent_service._cache.clear()
    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (None, None))
    response = client.post("/api/agent/query", json={"query": "你能做什么", "session_id": "test-help"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "help"
    assert "当前支持的能力" in payload["summary"]
    assert "分析 sh600036" in payload["actions"]
    assert payload["payload"]["_meta"]["rewritten_query"] == "介绍当前支持的能力和示例用法"


def test_agent_query_returns_model_info_for_model_question(monkeypatch):
    agent_service._cache.clear()
    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (None, None))
    response = client.post("/api/agent/query", json={"query": "你现在用的是什么模型", "session_id": "test-model-info"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "model_info"
    assert payload["payload"]["model"] == agent_service.stock_service._runtime_config().llm_model
    assert "/api/settings" in payload["citations"]


def test_agent_query_prefers_pydantic_agent_when_available(monkeypatch):
    async def fake_run_agent_async(agent, deps, user_query):
        return AgentResponse(
            intent="pydantic_ai_agent",
            summary="## 回答\n- 由 PydanticAI 处理",
            actions=["继续提问"],
            citations=[],
            payload={"echo_query": user_query, "_meta": {"tools_used": [], "cache_hits": []}},
        )

    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (object(), object()))
    monkeypatch.setattr("api.main.run_agent_async", fake_run_agent_async)
    monkeypatch.setattr("api.main.agent_service.query", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("should not use fallback")))

    response = client.post("/api/agent/query", json={"query": "分析中国海油", "session_id": "test-pydantic-first"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "pydantic_ai_agent"
    assert "当前问题：分析中国海油" in payload["payload"]["echo_query"] or payload["payload"]["echo_query"] == "分析中国海油"


def test_agent_query_falls_back_when_pydantic_agent_fails(monkeypatch):
    async def fake_run_agent_async(agent, deps, user_query):
        raise RuntimeError("llm timeout")

    monkeypatch.setattr("api.main._get_pydantic_agent", lambda: (object(), object()))
    monkeypatch.setattr("api.main.run_agent_async", fake_run_agent_async)
    monkeypatch.setattr(
        "api.main.agent_service.query",
        lambda query, history, memory_profile: AgentResponse(
            intent="help",
            summary="fallback response",
            actions=[],
            citations=[],
            payload={},
        ),
    )

    response = client.post("/api/agent/query", json={"query": "你能做什么", "session_id": "test-pydantic-fallback"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"] == "help"
    assert payload["summary"] == "fallback response"


def test_get_pydantic_agent_rebuilds_when_model_changes(monkeypatch):
    monkeypatch.setattr(
        "api.main.settings_store.build_runtime_config",
        lambda config: SimpleNamespace(
            llm_api_key="test-key",
            llm_base_url="https://api.deepseek.com",
            llm_model="deepseek-chat",
        ),
    )
    created = []

    def fake_create_agent(*, api_key=None, base_url=None, model="deepseek-chat"):
        created.append((api_key, base_url, model))
        return object()

    monkeypatch.setattr("api.main.create_agent", fake_create_agent)
    import api.main as main_module

    main_module._pydantic_agent = None
    main_module._agent_deps = None
    main_module._pydantic_agent_signature = None

    _get_pydantic_agent()

    monkeypatch.setattr(
        "api.main.settings_store.build_runtime_config",
        lambda config: SimpleNamespace(
            llm_api_key="test-key",
            llm_base_url="https://api.deepseek.com",
            llm_model="deepseek-reasoner",
        ),
    )
    _get_pydantic_agent()

    assert created == [
        ("test-key", "https://api.deepseek.com", "deepseek-chat"),
        ("test-key", "https://api.deepseek.com", "deepseek-reasoner"),
    ]


def test_get_pydantic_agent_returns_fresh_deps_for_cached_agent(monkeypatch):
    monkeypatch.setattr(
        "api.main.settings_store.build_runtime_config",
        lambda config: SimpleNamespace(
            llm_api_key="test-key",
            llm_base_url="https://api.deepseek.com",
            llm_model="deepseek-chat",
        ),
    )
    monkeypatch.setattr("api.main.create_agent", lambda **kwargs: object())
    import api.main as main_module

    main_module._pydantic_agent = None
    main_module._agent_deps = None
    main_module._pydantic_agent_signature = None

    agent_one, deps_one = _get_pydantic_agent()
    agent_two, deps_two = _get_pydantic_agent()

    assert agent_one is agent_two
    assert deps_one is not deps_two
    deps_one.tool_results.append({"tool": "get_stock_analysis", "data": {"stock_code": "sh600036"}})
    deps_one.progress_callback = lambda *args, **kwargs: None
    assert deps_two.tool_results == []
    assert deps_two.progress_callback is None


def test_build_agent_response_includes_full_stock_analysis_payload():
    response = build_agent_response(
        AgentOutput(summary="## 回答\n- ok", actions=["继续"]),
        [{"tool": "get_stock_analysis", "data": _make_stock_analysis("sh600036", "招商银行", 4, "看涨", 42.5, 2.9).model_dump(mode="json")}],
    )

    assert response.intent == "pydantic_ai_agent"
    assert response.payload["stock_name"] == "招商银行"
    assert response.payload["market"] == "sh"
    assert response.payload["technical_indicators"]["RSI"] == 58.0
    assert response.payload["ai_insight"]["enabled"] is False
    assert response.payload["chart_series"] == []


def test_build_agent_response_includes_full_portfolio_payload():
    portfolio_data = {
        "total_cost": 100000.0,
        "total_market_value": 108000.0,
        "total_pnl": 8000.0,
        "total_pnl_pct": 8.0,
        "concentration_risk": "medium",
        "technical_risk": "low",
        "rebalance_suggestions": ["控制单一个股仓位"],
        "positions": [],
    }
    response = build_agent_response(
        AgentOutput(summary="## 持仓\n- ok", actions=[]),
        [{"tool": "get_portfolio_analysis", "data": portfolio_data}],
    )

    assert response.payload["total_cost"] == 100000.0
    assert response.payload["concentration_risk"] == "medium"
    assert response.payload["rebalance_suggestions"] == ["控制单一个股仓位"]


def test_pydantic_system_prompt_includes_clarification_and_truthfulness_rules():
    assert "不知道就明确说不知道" in SYSTEM_PROMPT
    assert "先提出一个简短澄清问题" in SYSTEM_PROMPT
    assert "这票怎么样" in SYSTEM_PROMPT
    assert "这个消息利好谁" in SYSTEM_PROMPT
    assert "今天市场怎么看" in SYSTEM_PROMPT
    assert "消息查询" in SYSTEM_PROMPT
    assert "不要调用 get_stock_analysis" in SYSTEM_PROMPT
    assert "不要套用技术分析模板" in SYSTEM_PROMPT


def test_agent_memory_store_supports_pinned_memory_and_goal_state(tmp_path):
    store = AgentMemoryStore(tmp_path / "agent_memory.db")
    store.update_profile(
        "session-goal",
        preferred_market="hk",
        last_stock_code="00700.HK",
        last_stock_name="腾讯控股",
        watchlist=[{"code": "00700.HK", "name": "腾讯控股"}],
        pinned_memory=["偏好港股红利", "长期关注腾讯控股"],
        active_goal="跟踪腾讯控股近期变化",
    )

    profile = store.get_profile("session-goal")
    assert profile["preferred_market"] == "hk"
    assert profile["pinned_memory"] == ["偏好港股红利", "长期关注腾讯控股"]
    assert profile["active_goal"] == "跟踪腾讯控股近期变化"


def test_attach_memory_profile_exposes_pinned_memory_and_goal():
    resp = AgentResponse(intent="help", summary="ok", actions=[], citations=[], payload={})
    enriched = _attach_memory_profile(
        resp,
        {
            "preferred_market": "a_share",
            "last_stock_code": "sh600036",
            "last_stock_name": "招商银行",
            "watchlist": [{"code": "sh600036", "name": "招商银行"}],
            "pinned_memory": ["偏好高股息"],
            "active_goal": "跟踪银行股分化",
        },
    )
    meta = enriched.payload["_meta"]["memory_profile"]
    assert meta["pinned_memory"] == ["偏好高股息"]
    assert meta["active_goal"] == "跟踪银行股分化"


@pytest.mark.parametrize(
    "new,old",
    [
        ("stock_news_global_cls", "stock_info_global_cls"),
        ("stock_news_global_sina", "stock_info_global_sina"),
        ("stock_news_global_ths", "stock_info_global_ths"),
    ],
)
@pytest.mark.parametrize("version", ["new", "old", "missing", "both"])
def test_global_news_endpoint_akshare_name_compatibility(monkeypatch, new, old, version):
    import ashare.monitor as monitor_module
    calls = []
    def feed(label):
        def fetch(**kwargs):
            calls.append(label)
            return pd.DataFrame([{"标题": f"{label} AI算力合作", "摘要": "AI 算力链继续升温", "发布时间": "2026-03-12T00:00:00Z"}])
        return fetch
    sources = {"stock_news_main_cx": feed("independent")}
    if version in ("new", "both"):
        sources[new] = feed("new")
    if version in ("old", "both"):
        sources[old] = feed("old")
    monkeypatch.setattr(monitor_module, "ak", SimpleNamespace(**sources))
    monkeypatch.setattr(news_service, "_response_cache", services_module.TTLCacheStore())
    response = client.get("/api/news/global")
    assert response.status_code == 200
    assert response.json()
    assert "independent" in calls
    assert ("new" in calls) == (version in ("new", "both"))
    assert ("old" in calls) == (version == "old")


@pytest.fixture
def scoped_portfolios(monkeypatch, tmp_path):
    from threading import Lock
    from uuid import uuid4

    config = SupabaseConfig(url="https://example.supabase.co", anon_key="test-key", require_auth=True)
    users = {token: uuid4() for token in ("account-a", "account-b")}
    rows = {}
    lock = Lock()

    def verify_user(request, _config):
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        if token not in users:
            raise HTTPException(status_code=401, detail="Sign in")
        return SimpleNamespace(id=users[token], access_token=token)

    def postgrest(self, method, table, *, params=None, body=None, prefer=None):
        owner = str(users[self.access_token])
        assert table == "portfolio_positions"
        with lock:
            if method == "POST":
                assert prefer == "return=representation"
                assert body["user_id"] == owner and "id" not in body
                row = {**body, "id": str(uuid4())}
                rows[row["id"]] = row
                return [dict(row)]
            assert params["user_id"] == f"eq.{owner}"
            if method == "GET":
                return [dict(row) for row in rows.values() if row["user_id"] == owner]
            row_id = params["id"].removeprefix("eq.")
            row = rows.get(row_id)
            if not row or row["user_id"] != owner:
                return []
            if method == "PATCH":
                assert "user_id" not in body and "id" not in body
                row.update(body)
            elif method == "DELETE":
                del rows[row_id]
            return [dict(row)]

    monkeypatch.setattr(main_module, "supabase_config", config)
    monkeypatch.setattr(main_module, "require_supabase_user", verify_user)
    monkeypatch.setattr(main_module, "credit_service", main_module.CreditService(SupabaseConfig()))
    monkeypatch.setattr(main_module, "agent_memory_store", AgentMemoryStore(tmp_path / "agent.db"))
    monkeypatch.setattr(main_module, "_maybe_run_heartbeat", lambda _: None)
    monkeypatch.setattr(services_module.SupabaseRestClient, "request", postgrest)
    monkeypatch.setattr(main_module.stock_service, "get_stock_analysis", lambda code, **_: _make_stock_analysis(code, code, 4, "看涨", 50, 1))

    def headers(token):
        return {"Authorization": f"Bearer {token}"}

    def add(token, code):
        response = client.post("/api/portfolio/positions", headers=headers(token), json={
            "stock_code": code, "stock_name": code, "cost_price": 30, "quantity": 2,
            "id": str(uuid4()), "user_id": str(users["account-b"]),
        })
        assert response.status_code == 201, response.text
        return response.json()

    return headers, add


def test_hosted_portfolio_crud_and_quote_summary_are_owner_scoped(scoped_portfolios, monkeypatch):
    headers, add = scoped_portfolios
    a = add("account-a", "US.NVDA")
    b = add("account-b", "US.AAPL")
    root = "/api/portfolio"
    own_path = f"{root}/positions/{a['id']}"
    assert client.get(root).status_code == 401
    assert client.get(root, headers=headers("account-a")).json() == [a]
    assert client.get(root, headers=headers("account-b")).json() == [b]
    summary = client.get(f"{root}/analysis", headers=headers("account-a"))
    assert summary.headers["cache-control"] == "private, no-store"
    assert [row["position"]["id"] for row in summary.json()["positions"]] == [a["id"]]
    assert client.put(own_path, headers=headers("account-b"), json=b).status_code == 404
    assert client.delete(own_path, headers=headers("account-b")).status_code == 404
    assert client.put(own_path, headers=headers("account-a"), json={**a, "quantity": 4}).json()["quantity"] == 4
    assert client.delete(own_path, headers=headers("account-a")).status_code == 204
    assert client.get(root, headers=headers("account-a")).json() == []
    assert client.get(root, headers=headers("account-b")).json() == [b]

    def unavailable(*_args, **_kwargs):
        raise services_module.SupabaseStoreError("Simulated outage")

    monkeypatch.setattr(services_module.SupabaseRestClient, "request", unavailable)
    assert client.get(root, headers=headers("account-b")).status_code == 502


def test_hosted_portfolio_agent_scopes_stream_fallback_and_memory(scoped_portfolios, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    headers, add = scoped_portfolios
    a = add("account-a", "US.NVDA")
    b = add("account-b", "US.AAPL")
    monkeypatch.setattr(main_module, "_get_pydantic_agent", lambda: (None, None))
    query = {"query": "分析我的持仓", "session_id": "shared-session", "language": "zh-CN"}

    def request_agent(token, stream=False):
        url = "/api/agent/query" + ("/stream" if stream else "")
        response = client.post(url, headers=headers(token), json=query)
        assert response.status_code == 200, response.text
        if not stream:
            return response.json()
        events = [json.loads(block.split("data: ", 1)[1]) for block in response.text.split("\n\n") if "data: " in block]
        return next(event["payload"] for event in events if event["kind"] == "result")

    def assert_position(response, position):
        assert [row["position"]["id"] for row in response["payload"]["positions"]] == [position["id"]]

    assert_position(request_agent("account-a"), a)
    with ThreadPoolExecutor(max_workers=2) as executor:
        a_future = executor.submit(request_agent, "account-a", True)
        b_future = executor.submit(request_agent, "account-b")
        assert_position(a_future.result(), a)
        assert_position(b_future.result(), b)

    # Exercise the hosted AgentDeps path without an external model call.
    async def fake_run_agent(_agent, deps, user_query, **_kwargs):
        positions = deps.portfolio_service.analyze_portfolio().model_dump(mode="json")["positions"]
        return AgentResponse(intent="portfolio_analysis", summary="当前持仓", payload={
            "positions": positions, "memory_key": deps.session_id, "user_query": user_query,
        })

    monkeypatch.setattr(main_module, "_get_pydantic_agent", lambda: (object(), main_module._build_agent_deps()))
    monkeypatch.setattr(main_module, "run_agent_async", fake_run_agent)
    a_result = request_agent("account-a")
    b_result = request_agent("account-b", True)
    assert_position(a_result, a)
    assert_position(b_result, b)
    assert a_result["payload"]["memory_key"] != b_result["payload"]["memory_key"]
    assert all("shared-session" not in result["payload"]["memory_key"] for result in (a_result, b_result))


@pytest.mark.parametrize("use_company_feed", [True, False])
def test_english_company_news_works_without_a_research_model(monkeypatch, use_company_feed):
    news_query = "can you search for recent news of nvidia"
    monkeypatch.setattr(main_module, "_get_pydantic_agent", lambda: pytest.fail("A company headline lookup should not need a model"))
    # Use a fresh AgentService to keep cached fixture results within this case.
    service = services_module.AgentService(
        main_module.stock_service, main_module.news_service, main_module.hotspot_service,
        main_module.portfolio_service, main_module.web_search_service,
    )
    monkeypatch.setattr(main_module, "agent_service", service)

    def company_feed(code, name, limit):
        assert code == "US.NVDA"
        if not use_company_feed:
            return []
        return [NewsItem(
            id="company-1", stock_code=code, stock_name=name, title="NVIDIA posts results [release]",
            source="NVIDIA Newsroom", published_at="2026-11-18",
            summary="Company update", url="https://example.com/company",
        )]

    def web_search(query, limit):
        assert not use_company_feed
        assert query == "NVIDIA NVDA latest company news"
        return [WebSearchResult(
            id="off-topic", title="Small second homes", snippet="Unrelated page", url="https://example.com/planning",
            source="Planning department", provider="test", query=query,
        ), WebSearchResult(
            id="web-1", title="NVIDIA report", snippet="Headline", url="https://example.com/news",
            source="Financial news source", published_at="2026-11-19", provider="test", query=query,
        )]

    monkeypatch.setattr(service.news_service, "get_stock_news", company_feed)
    monkeypatch.setattr(service.web_search_service, "search", web_search)
    response = client.post("/api/agent/query/stream", json={"query": news_query, "language": "en-US"})
    events = [json.loads(block.split("data: ", 1)[1]) for block in response.text.split("\n\n") if "data: " in block]
    result = next(event["payload"] for event in events if event["kind"] == "result")
    assert result["intent"] == "news_lookup"
    assert result["payload"]["stock_code"] == "US.NVDA"
    assert "research model was unavailable" not in result["summary"]
    if use_company_feed:
        assert r"NVIDIA posts results \[release\]" in result["summary"]
        assert "https://example.com/company" in result["summary"]
        assert "NVIDIA Newsroom · 2026-11-18" in result["summary"]
    else:
        assert "NVIDIA report" in result["summary"]
        assert "Small second homes" not in result["summary"]
        assert "https://example.com/news" in result["summary"]
        assert "Financial news source · 2026-11-19" in result["summary"]


def test_nvidia_press_feed_preserves_source_date_and_link(monkeypatch, tmp_path):
    config = services_module.Config()
    config.monitor_db_path = str(tmp_path / "monitor.db")
    service = services_module.NewsService(config)
    monkeypatch.setattr(service.tracker, "fetch_stock_news", lambda *_: [])
    feed = b"""<rss><channel><item>
      <title>New company platform</title>
      <link>https://nvidianews.nvidia.com/news/company-platform</link>
      <pubDate>Wed, 18 Nov 2026 13:00:00 GMT</pubDate>
      <description><![CDATA[<p>New platform announced.</p>]]></description>
    </item></channel></rss>"""

    def fetch(url, timeout):
        assert url == "https://nvidianews.nvidia.com/releases.xml"
        return SimpleNamespace(content=feed, raise_for_status=lambda: None)

    monkeypatch.setattr(services_module.requests, "get", fetch)
    item, = service.get_stock_news("US.NVDA", "NVIDIA")
    assert item.source == "NVIDIA Newsroom"
    assert item.relation_type == "direct"
    assert item.published_at == "2026-11-18T13:00:00+00:00"
    assert item.url == "https://nvidianews.nvidia.com/news/company-platform"
