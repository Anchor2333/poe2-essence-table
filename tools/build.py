"""把 data/essences.json、data/prices.json 和 tools/template.html 組成網頁。

用法：
  python tools/build.py                 產生 index.html（圖示讀 icons/ 資料夾，給 GitHub Pages 用）
  python tools/build.py --inline 檔名   產生單一檔案版，圖示內嵌，複製到哪裡都能離線開
"""
import argparse
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inline", metavar="OUT", help="輸出內嵌圖示的單一檔案")
    args = ap.parse_args()

    essences = json.loads((ROOT / "data" / "essences.json").read_text(encoding="utf-8"))["items"]
    prices = json.loads((ROOT / "data" / "prices.json").read_text(encoding="utf-8"))
    items = []
    for it in essences:
        it = dict(it, price_c=prices["items"].get(it["en"]))
        if args.inline:
            raw = (ROOT / "icons" / f"{it['id']}.webp").read_bytes()
            it["img"] = "data:image/webp;base64," + base64.b64encode(raw).decode()
        items.append(it)
    omens = {k: v for k, v in prices["items"].items() if k.startswith("Omen of")}
    data = {"items": items, "omens": omens, "d_in_c": prices["d_in_c"],
            "ex_per_c": prices["ex_per_c"], "priced_at": prices["fetched_at"]}
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (ROOT / "tools" / "template.html").read_text(encoding="utf-8").replace("/*DATA*/", js)
    out = Path(args.inline) if args.inline else ROOT / "index.html"
    out.write_text(page, encoding="utf-8")
    no_price = [x["en"] for x in items if x["price_c"] is None]
    print(f"寫入 {out}：{len(items)} 項，{len(page) // 1024} KB" + (f"，沒有價格：{no_price}" if no_price else ""))


if __name__ == "__main__":
    main()
