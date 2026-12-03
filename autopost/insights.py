from __future__ import annotations

from pathlib import Path
from typing import Protocol

import pandas as pd

from .dedupe import first_line
from .store import TAIPEI, load_queue
from .threads_api import ThreadsAPIError


class InsightsClient(Protocol):
    def thread_insights(self, thread_id: str) -> dict[str, int]: ...


def _posted_hour_str(iso_str: str) -> str:
    if not str(iso_str).strip():
        return "--:--"
    ts = pd.to_datetime(iso_str, utc=True, errors="coerce", format="ISO8601")
    if pd.isna(ts):
        return "--:--"
    return ts.tz_convert(TAIPEI).strftime("%m/%d %H:%M")


def run(
    queue_path: str | Path,
    client: InsightsClient,
    limit: int = 15,
    export_path: str | Path | None = None,
) -> list[str]:
    queue = load_queue(queue_path)
    posted = queue[(queue.status == "posted") & (queue.thread_id.str.strip() != "")].tail(limit)
    if posted.empty:
        return ["目前尚無已發布貼文可供查詢成效"]

    records: list[dict[str, object]] = []
    lines: list[str] = [
        "=== Threads 貼文流量與漏斗診斷 ===",
        "欄位：編號 | 發布時間 | 類型 | 主文瀏覽 | 串文瀏覽(點開率) | 讚/留言/轉發 | 開頭預覽",
        "-" * 88,
    ]

    for _, row in posted.iterrows():
        tid = str(row.thread_id).strip()
        rtid = str(row.reply_thread_id).strip()
        try:
            root_m = client.thread_insights(tid)
        except ThreadsAPIError as exc:
            msg = str(exc)
            if any(code in msg for code in ("10", "190", "403", "permission", "threads_manage_insights")):
                return [
                    f"[權限提示] 查詢 Insights 失敗：{msg}",
                    "請至 Meta for Developers -> 應用程式 -> Threads API 權限開啟 `threads_manage_insights`，並重新產生 User Token。",
                ]
            raise

        reply_views = 0
        if rtid:
            try:
                reply_views = int(client.thread_insights(rtid).get("views", 0))
            except ThreadsAPIError:
                reply_views = 0

        views = int(root_m.get("views", 0))
        likes = int(root_m.get("likes", 0))
        replies = int(root_m.get("replies", 0))
        reposts = int(root_m.get("reposts", 0)) + int(root_m.get("quotes", 0))
        read_through = (reply_views / views * 100.0) if (views > 0 and rtid) else 0.0
        engagement = ((likes + replies + reposts) / views * 100.0) if views > 0 else 0.0

        pid_tag = str(row.get("product_id", "")).strip()
        kind = f"分潤:{pid_tag}" if pid_tag or "s.shopee.tw" in f"{row.text}\n{row.reply_text}" else "純乾貨"
        when = _posted_hour_str(str(row.get("posted_at", "")))
        hook = first_line(str(row.text))[:24]
        rt_display = f"{reply_views:>5} ({read_through:>4.0f}%)" if rtid else "   -- (單段)"

        lines.append(
            f"{row.post_id:<4} | {when:<11} | {kind:<14} | {views:>7} | {rt_display:<13} | "
            f"{likes}/{replies}/{reposts:<4} | {hook}"
        )
        records.append(
            {
                "post_id": row.post_id,
                "posted_at": row.posted_at,
                "product_id": pid_tag,
                "kind": kind,
                "views": views,
                "reply_views": reply_views,
                "read_through_pct": round(read_through, 1),
                "likes": likes,
                "replies": replies,
                "reposts_and_quotes": reposts,
                "engagement_pct": round(engagement, 2),
                "hook": first_line(str(row.text))[:50],
            }
        )

    df = pd.DataFrame(records)
    avg_views = df["views"].mean() if not df.empty else 0.0
    avg_rt = df.loc[df["reply_views"] > 0, "read_through_pct"].mean()
    avg_rt_val = 0.0 if pd.isna(avg_rt) else float(avg_rt)
    lines.append("-" * 88)
    lines.append(f"統計摘要（近 {len(df)} 篇）：平均主文瀏覽 {avg_views:.0f} 次｜平均第二段點開率 {avg_rt_val:.1f}%")

    if avg_views < 150:
        lines.append("診斷建議：主文基礎曝光偏低（冷啟動期），建議每天花 15 分鐘到熱門省錢/租屋串海巡回覆，並避開凌晨發文。")
    elif avg_rt_val > 0 and avg_rt_val < 20:
        lines.append("診斷建議：有基礎曝光但第二段點開率 < 20%，請強化第一段前兩行的反差數字與懸念鉤子。")

    if export_path:
        out = Path(export_path)
        df.to_csv(out, index=False)
        lines.append(f"已匯出成效報表至：{out}")

    return lines
