from __future__ import annotations

import html
import json
from pathlib import Path

from .generator import PRIORITY_RANK
from .store import load_products, now_iso


def build_bio_hub(
    products_path: str | Path = "products.csv",
    output_path: str | Path = "docs/index.html",
    title: str = "省錢網購 × 租屋實測好物清單",
) -> Path:
    """將 products.csv 自動編譯為適合放入 Threads 個人檔案網址欄的手機版導購總表（無外部依賴單頁 HTML）。"""
    df = load_products(products_path)
    enabled = df[df.enabled.str.strip().str.lower().isin(["true", "1", "yes", "y", ""])].copy()
    enabled = enabled[(enabled.product_id.str.strip() != "") & (enabled.url.str.strip() != "")]
    enabled["_prio"] = enabled.priority.map(lambda v: PRIORITY_RANK.get(str(v).strip().lower(), 1))
    enabled = enabled.sort_values(["_prio"]).reset_index(drop=True)

    campaigns = []
    items = []
    categories: list[str] = []

    for _, row in enabled.iterrows():
        cat = str(row.category).strip() or "精選好物"
        entry = {
            "id": str(row.product_id).strip(),
            "name": str(row.name).strip(),
            "url": str(row.url).strip(),
            "category": cat,
            "highlights": str(row.highlights).strip(),
            "audience": str(row.audience).strip(),
            "price": str(row.price_hint).strip() if str(row.price_hint).strip() not in {"", "--"} else "",
            "priority": str(row.priority).strip().lower(),
        }
        if "會場" in cat:
            campaigns.append(entry)
        else:
            items.append(entry)
            if cat not in categories:
                categories.append(cat)

    updated = now_iso()[:10]
    safe_title = html.escape(title)
    data_json = json.dumps({"campaigns": campaigns, "items": items, "categories": categories}, ensure_ascii=False)

    page = f"""<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --bg: #faf8f5;
      --surface: #ffffff;
      --ink: #1c1917;
      --muted: #57534e;
      --line: #e7e5e4;
      --accent: #ea580c;
      --accent-soft: #fff7ed;
      --tag-bg: #f5f5f4;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "PingFang TC", "Noto Sans TC", sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
      padding: 20px 16px 48px;
    }}
    .wrap {{ max-width: 520px; margin: 0 auto; }}
    header {{ margin-bottom: 18px; }}
    .eyebrow {{
      display: inline-block;
      font-size: 12px;
      font-weight: 600;
      color: var(--accent);
      background: var(--accent-soft);
      border: 1px solid #fed7aa;
      padding: 3px 10px;
      border-radius: 999px;
      margin-bottom: 8px;
    }}
    h1 {{ font-size: 22px; font-weight: 700; letter-spacing: -0.01em; margin-bottom: 6px; }}
    .sub {{ font-size: 13.5px; color: var(--muted); }}
    .hero-box {{
      background: var(--surface);
      border: 1.5px solid #fdba74;
      border-radius: 16px;
      padding: 14px;
      margin-bottom: 18px;
    }}
    .hero-title {{ font-size: 13px; font-weight: 700; color: var(--accent); margin-bottom: 10px; }}
    .hero-grid {{ display: grid; gap: 10px; }}
    .hero-btn {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      text-decoration: none;
      background: var(--accent);
      color: #fff;
      padding: 12px 14px;
      border-radius: 12px;
      font-weight: 600;
      font-size: 14.5px;
      transition: opacity 0.15s ease;
    }}
    .hero-btn.secondary {{
      background: var(--accent-soft);
      color: #9a3412;
      border: 1px solid #fdba74;
    }}
    .hero-btn:active {{ opacity: 0.85; }}
    .search-bar {{
      width: 100%;
      padding: 11px 14px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: var(--surface);
      font-size: 14px;
      margin-bottom: 12px;
      outline: none;
    }}
    .search-bar:focus {{ border-color: var(--accent); }}
    .tabs {{
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding-bottom: 8px;
      margin-bottom: 12px;
      scrollbar-width: none;
    }}
    .tabs::-webkit-scrollbar {{ display: none; }}
    .tab {{
      flex: 0 0 auto;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--muted);
      font-size: 13px;
      font-weight: 500;
      padding: 6px 12px;
      border-radius: 999px;
      cursor: pointer;
    }}
    .tab.active {{
      background: var(--ink);
      color: #fff;
      border-color: var(--ink);
    }}
    .list {{ display: grid; gap: 12px; }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .card-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }}
    .badge {{
      font-size: 11.5px;
      color: var(--muted);
      background: var(--tag-bg);
      padding: 2px 8px;
      border-radius: 6px;
      white-space: nowrap;
    }}
    .price {{ font-size: 13px; font-weight: 700; color: var(--accent); white-space: nowrap; }}
    .card h2 {{ font-size: 15.5px; font-weight: 650; line-height: 1.38; }}
    .desc {{ font-size: 13px; color: var(--muted); }}
    .cta {{
      margin-top: 4px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      text-decoration: none;
      background: var(--ink);
      color: #fff;
      font-size: 13.5px;
      font-weight: 600;
      padding: 9px 14px;
      border-radius: 10px;
    }}
    footer {{
      margin-top: 28px;
      text-align: center;
      font-size: 12px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <span class="eyebrow">更新日期：{updated}</span>
      <h1>{safe_title}</h1>
      <p class="sub">結帳前先領上方全站免運與折價券，再挑實測不踩雷清單。</p>
    </header>

    <section class="hero-box" id="hero-section" style="display:none;">
      <div class="hero-title">⚡ 下單前必領：官方優惠券入口</div>
      <div class="hero-grid" id="hero-grid"></div>
    </section>

    <input type="search" id="q" class="search-bar" placeholder="搜尋關鍵字（例：交換禮物、除濕、行動電源…）" />
    <div class="tabs" id="tabs"></div>
    <main class="list" id="list"></main>

    <footer>
      本頁整理連結包含蝦皮分潤計畫推廣連結，點擊不會影響您的購買價格與優惠券折抵權益。
    </footer>
  </div>

  <script>
    const DATA = {data_json};
    const heroSec = document.getElementById("hero-section");
    const heroGrid = document.getElementById("hero-grid");
    if (DATA.campaigns.length > 0) {{
      heroSec.style.display = "block";
      DATA.campaigns.forEach((c, idx) => {{
        const a = document.createElement("a");
        a.href = c.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.className = idx === 0 ? "hero-btn" : "hero-btn secondary";
        a.innerHTML = `<span>${{c.name}}</span><span>立即領券 →</span>`;
        heroGrid.appendChild(a);
      }});
    }}

    let activeCat = "全部";
    const tabsEl = document.getElementById("tabs");
    const qEl = document.getElementById("q");
    const listEl = document.getElementById("list");

    function renderTabs() {{
      tabsEl.innerHTML = "";
      ["全部", ...DATA.categories].forEach(cat => {{
        const btn = document.createElement("button");
        btn.className = "tab" + (cat === activeCat ? " active" : "");
        btn.textContent = cat;
        btn.onclick = () => {{ activeCat = cat; renderTabs(); renderList(); }};
        tabsEl.appendChild(btn);
      }});
    }}

    function renderList() {{
      const kw = qEl.value.trim().toLowerCase();
      const filtered = DATA.items.filter(item => {{
        const matchCat = activeCat === "全部" || item.category === activeCat;
        const blob = `${{item.name}} ${{item.highlights}} ${{item.audience}} ${{item.category}}`.toLowerCase();
        return matchCat && (!kw || blob.includes(kw));
      }});
      listEl.innerHTML = "";
      filtered.forEach(item => {{
        const card = document.createElement("article");
        card.className = "card";
        const top = document.createElement("div");
        top.className = "card-top";
        const badge = document.createElement("span");
        badge.className = "badge";
        badge.textContent = item.category;
        top.appendChild(badge);
        if (item.price) {{
          const pr = document.createElement("span");
          pr.className = "price";
          pr.textContent = `參考價 ${{item.price}}`;
          top.appendChild(pr);
        }}
        const h2 = document.createElement("h2");
        h2.textContent = item.name;
        const desc = document.createElement("p");
        desc.className = "desc";
        desc.textContent = item.highlights;
        const a = document.createElement("a");
        a.className = "cta";
        a.href = item.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = "前往蝦皮查看優惠 →";
        card.append(top, h2, desc, a);
        listEl.appendChild(card);
      }});
    }}

    qEl.addEventListener("input", renderList);
    renderTabs();
    renderList();
  </script>
</body>
</html>
"""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out
