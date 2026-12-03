from __future__ import annotations

import pandas as pd

from autopost import insights
from autopost.store import COLUMNS, save_queue
from autopost.threads_api import ThreadsAPIError, ThreadsClient


class FakeInsightsClient:
    def __init__(self, data: dict[str, dict[str, int]], raise_perm: bool = False):
        self.data = data
        self.raise_perm = raise_perm

    def thread_insights(self, thread_id: str) -> dict[str, int]:
        if self.raise_perm:
            raise ThreadsAPIError("GET /v1.0/123/insights 失敗 403：(#10) Application does not have permission")
        return self.data.get(thread_id, {})


def test_insights_calculates_read_through_and_exports_csv(tmp_path):
    q_path = tmp_path / "posts.csv"
    out_csv = tmp_path / "insights.csv"
    rows = [
        {col: "" for col in COLUMNS}
        | {
            "post_id": "p014",
            "status": "posted",
            "text": "雙 12 領券攻略 👇",
            "reply_text": "詳細步驟 https://s.shopee.tw/5fqnYKnf4W （含分潤連結）",
            "product_id": "1212promo",
            "thread_id": "t_root_1",
            "reply_thread_id": "t_reply_1",
            "posted_at": "2026-12-03T21:00:00+08:00",
        }
    ]
    save_queue(pd.DataFrame(rows), q_path)

    client = FakeInsightsClient(
        {
            "t_root_1": {"views": 400, "likes": 12, "replies": 4, "reposts": 2, "quotes": 1},
            "t_reply_1": {"views": 120},
        }
    )
    lines = insights.run(q_path, client, limit=5, export_path=out_csv)
    joined = "\n".join(lines)
    assert "p014" in joined
    assert "30%" in joined
    assert out_csv.exists()

    exported = pd.read_csv(out_csv)
    assert exported.loc[0, "views"] == 400
    assert exported.loc[0, "reply_views"] == 120
    assert exported.loc[0, "read_through_pct"] == 30.0


def test_insights_handles_missing_permission_gracefully(tmp_path):
    q_path = tmp_path / "posts.csv"
    rows = [
        {col: "" for col in COLUMNS}
        | {"post_id": "p001", "status": "posted", "text": "測試", "thread_id": "t1", "posted_at": "2026-12-01T12:00:00+08:00"}
    ]
    save_queue(pd.DataFrame(rows), q_path)
    lines = insights.run(q_path, FakeInsightsClient({}, raise_perm=True))
    assert any("threads_manage_insights" in line for line in lines)


def test_threads_client_parses_insights_payload(monkeypatch):
    client = ThreadsClient("token-123")

    def fake_req(method, url, **params):
        return {
            "data": [
                {"name": "views", "values": [{"value": 256}]},
                {"name": "likes", "total_value": {"value": 9}},
            ]
        }

    monkeypatch.setattr(client, "_request", fake_req)
    assert client.thread_insights("999") == {"views": 256, "likes": 9}
