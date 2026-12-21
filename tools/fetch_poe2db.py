"""從 poe2db.tw 抓精髓與合金的詞綴、圖示，寫成 data/essences.json 和 icons/*.webp。

遊戲改版後才需要執行（價格由 fetch_prices.py 另外更新）。
抓過的頁面放在 tools/.cache/，要強制重抓就刪掉那個資料夾。

用法：python tools/fetch_poe2db.py
"""
import concurrent.futures as cf
import html
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / ".cache"
ICONS = ROOT / "icons"
OUT = ROOT / "data" / "essences.json"
UA = {"User-Agent": "poe2-essence-table/1.0 (+https://github.com/Anchor2333/poe2-essence-table)"}

# 合金不在精髓頁的清單裡，另外列出來
ALLOYS = ["Swift_Alloy", "Runic_Alloy", "Sovereign_Alloy", "Cyclonic_Alloy", "Prismatic_Alloy",
          "Mystic_Alloy", "Expansive_Alloy", "Adaptive_Alloy", "Protective_Alloy", "Celestial_Alloy",
          "Transcendent_Alloy", "The_Runefathers_Alloy", "The_Runebinders_Alloy"]
UPGRADE_TW = "將一件魔法物品升級成稀有物品"
DESC = {
    "upgrade": "將一件魔法物品升級成稀有物品，且必定新增 1 條詞綴",
    "reroll": "移除一條隨機詞綴，且必定為一件稀有物品新增一條詞綴",
    "fracture": "移除一條隨機詞綴，並為一件稀有物品新增一條必出的破裂工藝詞綴",
}


def get(url, cache_name, binary=False):
    path = CACHE / cache_name
    if not path.exists():
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            path.write_bytes(r.read())
        time.sleep(0.3)  # 對來源網站客氣一點
    return path.read_bytes() if binary else path.read_text(encoding="utf-8")


def text(h):
    h = re.sub(r"<br\s*/?>|</div>\s*<div[^>]*>", " ／ ", h)
    h = h.replace('<span class="ndash">—</span>', "–")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip()


def essence_list(lang):
    """精髓頁上「Essence /95」那張卡片：id → 名稱、圖示網址、描述。"""
    s = get(f"https://poe2db.tw/{lang}/Essence", f"ess_{lang}.html")
    a = s.find('card-header">Essence /') if lang == "us" else s.find('card-header">精髓 /')
    b = s.find('<h5 class="card-header">', a + 40)
    out = {}
    for c in s[a:b].split('<div class="col"><div class="d-flex')[1:]:
        out[re.search(r'href="([^"]+)"', c).group(1)] = {
            "name": text(re.search(r'height="16" />(.*?)</a>', c).group(1)),
            "icon": re.search(r'src="([^"]+\.webp)"', c).group(1),
        }
    return out


def item_page(lang, item_id):
    s = get(f"https://poe2db.tw/{lang}/{item_id}", f"p_{lang}_{item_id}.html")
    name = re.search(r"<title>([^<-]*?) - ", s)
    desc = re.search(r'og:description" content="([^"]*)', s)
    icon = re.search(r"(https://cdn\.poe2db\.tw/image/Art/2DItems/Currency/[^\"]+\.webp)", s)
    rows = []
    for table in re.findall(r"<table[^>]*>(.*?)</table>", s, re.S):
        if not re.search(r"Prefix|Suffix|前綴|後綴", table):
            continue
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S):
            cells = [text(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
            if len(cells) >= 4 and cells[0] not in ("Class", "類別"):
                rows.append(cells[:4])  # 部位、詞綴、前綴/後綴、需求等級
        break
    return {"name": name and html.unescape(name.group(1)).strip(),
            "desc": desc and html.unescape(desc.group(1)).replace("\n", " "),
            "icon": icon and icon.group(1), "rows": rows}


def classify(item_id, kind, desc_tw):
    if kind == "alloy":
        tier = "alloy"
    elif item_id.startswith("Perfect_"):
        tier = "perfect"
    elif item_id.startswith("Lesser_"):
        tier = "lesser"
    elif item_id.startswith("Greater_"):
        tier = "greater"
    elif (desc_tw or "").startswith(UPGRADE_TW):
        tier = "normal"
    else:
        tier = "corrupted"
    if item_id == "Essence_of_the_Breach":
        mech = "fracture"
    elif tier in ("lesser", "normal", "greater"):
        mech = "upgrade"
    else:
        mech = "reroll"
    return tier, mech


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    ICONS.mkdir(exist_ok=True)
    us, tw = essence_list("us"), essence_list("tw")
    ids = list(dict.fromkeys(list(us) + ALLOYS))  # 保留順序並去除重複
    jobs = [(lang, i) for i in ids for lang in ("us", "tw")]
    with cf.ThreadPoolExecutor(4) as ex:
        pages = dict(zip(jobs, ex.map(lambda j: item_page(*j), jobs)))

    items = []
    for i in ids:
        pu, pt = pages[("us", i)], pages[("tw", i)]
        kind = "alloy" if i in ALLOYS else "essence"
        tier, mech = classify(i, kind, pt["desc"])
        rows = []
        for n, (slot, mod, aff, lvl) in enumerate(pt["rows"]):
            ru = pu["rows"][n] if n < len(pu["rows"]) else ["", ""]
            rows.append({"slot": slot, "slot_en": ru[0], "mod": mod, "aff": aff, "lvl": lvl, "en": ru[1]})
        icon_url = (us.get(i) or {}).get("icon") or pu["icon"]
        icon_path = ICONS / f"{i}.webp"
        if not icon_path.exists() and icon_url:
            icon_path.write_bytes(get(icon_url, f"icon_{i}.webp", binary=True))
        items.append({
            "id": i, "kind": kind, "tier": tier, "mech": mech,
            "base": re.sub(r"^(Lesser|Greater|Perfect)_", "", i),
            "tw": (tw.get(i) or {}).get("name") or pt["name"],
            "en": (us.get(i) or {}).get("name") or pu["name"],
            "desc": DESC[mech], "rows": rows,
        })
        if not rows:
            print(f"警告：{i} 沒有抓到任何詞綴")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"source": "poe2db.tw", "items": items}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"寫入 {OUT.relative_to(ROOT)}：{len(items)} 項（精髓 {sum(x['kind'] == 'essence' for x in items)}，"
          f"合金 {sum(x['kind'] == 'alloy' for x in items)}）")


if __name__ == "__main__":
    main()
