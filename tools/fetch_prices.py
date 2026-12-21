"""從 poe.ninja 抓精髓、合金與結晶之兆的價格，換算成混沌石（C），寫成 data/prices.json。

GitHub Actions 每天執行一次；也可以在本機手動執行。
某個分類抓不到時保留上次的價格，不會把頁面弄壞，但會以非零狀態結束讓 Actions 顯示失敗。

用法：python tools/fetch_prices.py
"""
import datetime as dt
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "prices.json"
ESSENCES = ROOT / "data" / "essences.json"
LEAGUE = "Conquerors of Wraeclast"
NINJA = "https://poe.ninja/poe2/api/economy/exchange/current/overview"
TYPES = ["Essences", "Verisium", "Ritual"]  # 精髓、合金、預兆
OMENS = ["Omen of Sinistral Crystallisation", "Omen of Dextral Crystallisation"]
UA = {"User-Agent": "poe2-essence-table/1.0 (+https://github.com/Anchor2333/poe2-essence-table)"}


def fetch(kind):
    url = f"{NINJA}?{urllib.parse.urlencode({'league': LEAGUE, 'type': kind})}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return json.load(r)


def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": {}}
    wanted = {x["en"] for x in json.loads(ESSENCES.read_text(encoding="utf-8"))["items"]} | set(OMENS)
    prices, rates, failed = {}, None, []
    for kind in TYPES:
        try:
            data = fetch(kind)
        except Exception as e:
            failed.append(f"{kind}: {e}")
            continue
        rates = data["core"]["rates"]  # primaryValue 以神聖石計價；rates 是 1 D 等於多少其他通貨
        names = {i["id"]: i["name"] for i in data["items"]}
        for line in data["lines"]:
            name = names.get(line["id"])
            if name in wanted and line.get("primaryValue"):
                prices[name] = round(line["primaryValue"] * rates["chaos"], 4)

    missing = sorted(wanted - prices.keys())
    for name in missing:  # 這次沒抓到的沿用上次的價格
        if name in old["items"]:
            prices[name] = old["items"][name]
    if rates is None:
        print("全部分類都抓不到，保留舊價格：", *failed, sep="\n  ")
        sys.exit(1)

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    out = {
        "fetched_at": now.isoformat(),
        "source": "poe.ninja",
        "d_in_c": round(rates["chaos"], 3),
        "ex_per_c": round(rates["exalted"] / rates["chaos"], 3),
        "items": dict(sorted(prices.items())),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"寫入 {OUT.relative_to(ROOT)}：{len(prices)} 項，1 D = {out['d_in_c']} C，1 C = {out['ex_per_c']} EX")
    if missing:
        print("這次沒抓到（沿用舊價或無價格）：", ", ".join(missing))
    if failed:
        print("抓取失敗：", *failed, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
