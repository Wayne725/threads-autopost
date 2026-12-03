from __future__ import annotations

import pandas as pd

from autopost.hub import build_bio_hub
from autopost.store import PRODUCT_COLUMNS


def test_build_bio_hub_renders_campaigns_and_searchable_items(tmp_path):
    prod_csv = tmp_path / "products.csv"
    out_html = tmp_path / "docs" / "index.html"
    rows = [
        {col: "" for col in PRODUCT_COLUMNS}
        | {
            "product_id": "1212promo",
            "name": "雙12主會場",
            "url": "https://s.shopee.tw/5fqnYKnf4W",
            "category": "雙12活動會場",
            "highlights": "領券總入口",
            "enabled": "true",
            "priority": "high",
        },
        {col: "" for col in PRODUCT_COLUMNS}
        | {
            "product_id": "speaker",
            "name": "藍牙喇叭",
            "url": "https://s.shopee.tw/60TdxVD0mG",
            "category": "聖誕交換禮物",
            "highlights": "破萬銷量",
            "price_hint": "NT$339",
            "enabled": "true",
            "priority": "high",
        },
        {col: "" for col in PRODUCT_COLUMNS}
        | {
            "product_id": "disabled-item",
            "name": "已停用商品",
            "url": "https://s.shopee.tw/OFF",
            "category": "其他",
            "enabled": "false",
        },
    ]
    pd.DataFrame(rows).to_csv(prod_csv, index=False)

    built = build_bio_hub(products_path=prod_csv, output_path=out_html)
    assert built == out_html and out_html.exists()
    content = out_html.read_text(encoding="utf-8")
    assert "https://s.shopee.tw/5fqnYKnf4W" in content
    assert "https://s.shopee.tw/60TdxVD0mG" in content
    assert "NT$339" in content
    assert "disabled-item" not in content
    assert "https://s.shopee.tw/OFF" not in content
