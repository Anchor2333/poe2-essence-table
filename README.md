# PoE2 精髓與合金查詢

**線上版：https://anchor2333.github.io/poe2-essence-table/**

Path of Exile 2 精髓（82 種）與合金（13 種）的互動查詢表，繁體中文／英文介面（右上角切換，也可以在網址加 `?lang=en`）。

PoE2 Essence & Alloy Finder — Traditional Chinese / English UI (toggle at top right, or add `?lang=en`).

- 依裝備大類、部位、作用方式（魔法升稀有／稀有移除再新增／破裂工藝）、等階、前綴或後綴篩選；再點一次取消，不會同時出現的選項會變灰
- 電腦：滑鼠滑過看各部位效果，點擊看可搭配的結晶之兆與建議做法
- 手機：點一下看效果，再點一下看詳情
- 同系列並排比較：低階／一般／高階／完美放在同一列，比數值、詞綴等級與價格
- 詞綴反查：選一種詞綴（例如最大生命），列出哪些精髓或合金能加、在哪些部位、數值與價格
- 等級提醒：填入角色等級後，詞綴等級比你高的會標紅，也可以只看穿得上的；詳情裡說明裝上後的穿戴需求與物品等級（官方未公布的部分標「未確認」）
- 價格以混沌石（C）標示，附崇高石（EX）換算，每天由 GitHub Actions 自動更新

## 版本與退回

2026-12-21 換成新版面（側欄篩選、字型層次）。舊版面留在兩個標籤：

- `v1.1-classic`：舊版面，需求等級已改成確認過的公式（建議用這個）。
- `v1-classic`：舊版面，需求等級還是兩種說法的版本。

退回舊版面：`git checkout v1.1-classic -- tools/template.html`，再執行 `python tools/build.py`，提交後推送。

想再試新版面時，可以把新範本存成 `tools/template_next.html`，`build.py` 會另外產生 `preview/index.html` 給你比較，舊版不受影響。

## 檔案

| 路徑 | 用途 |
|---|---|
| `index.html` | 網頁（由 `tools/build.py` 產生，不要手改） |
| `tools/template.html` | 網頁範本，改版面或功能改這裡 |
| `data/essences.json` | 精髓與合金的詞綴資料 |
| `data/prices.json` | 價格（C），每天自動更新 |
| `icons/` | 圖示 |
| `.github/workflows/update-prices.yml` | 每日更新價格 |

## 更新方式

```
python tools/fetch_prices.py     # 只更新價格（Actions 每天自動執行）
python tools/fetch_poe2db.py     # 遊戲改版後重抓詞綴與圖示
python tools/build.py            # 重建 index.html
python tools/build.py --inline 精髓查詢.html   # 產生圖示內嵌、可離線開的單一檔案
```

只需要 Python 3，不用安裝其他套件。

資料來源：詞綴與圖示取自 poe2db.tw，價格取自 poe.ninja。
