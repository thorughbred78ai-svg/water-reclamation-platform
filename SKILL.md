---
name: water-reclamation-platform
description: 操作水資源回收中心整合平台（water-reclamation-platform）：用其 Node engine 做穩態質量平衡/污泥線/能耗推估、驗證或轉換模型 JSON/Excel、建置單一 HTML，或詢問其 API/MCP 整合方式時使用。預設數值為示範資料，非正式設計值，結果須專業人員覆核；不連接真實設備、不下達控制。
---

# 水資源回收中心整合平台 / Water Reclamation Platform

創作者 Creator：HHHuang，MIT 授權。單一 HTML、純前端、無後端：流程圖（拖曳、新增/刪除單元與流股）、穩態質量平衡（含回流與濾液回流）、污泥線、能耗推估（曝氣＋泵浦）、JSON/Excel 匯入匯出。
**所有預設數值為示範資料，非正式設計值。** 結果為輔助估算，須由專業人員覆核；不得作為放流許可、法規申報或採購依據。本系統不連接任何即時設備、不下達控制、不蒐集個資。
Single-file front-end app, no backend. All defaults are demo data, not design values; results require professional review and must not be used for discharge permits, regulatory filings, or procurement.

## 用途 / Purpose

- 在瀏覽器編輯處理流程模型並即時求解；或以 Node 直接呼叫 `src/engine.js` 的純函式做批次計算/驗證（Agent 的主要介面）。
- **沒有 HTTP API**：部署網站只提供靜態 HTML，不要假設有計算端點；計算一律在本機以 engine 執行。
- No HTTP API; computation runs locally via `src/engine.js` (Node) or in the browser.

## 安裝與啟動 / Install & run

需求 Node.js >= 20（`package.json` engines）。

```bash
git clone https://github.com/thorughbred78ai-svg/water-reclamation-platform.git
cd water-reclamation-platform
npm ci            # 安裝 devDependency（jsdom，UI 測試用）
npm test          # node:test；pretest 會下載並驗證 SheetJS（見下）
npm run build     # 產生 dist/index.html（單一檔案，可直接用瀏覽器開啟；prebuild 同上）
```

SheetJS 注意：官方檔不提交進 repo；`pretest`/`prebuild` 執行 `scripts/fetch-sheetjs.js`，從 `cdn.sheetjs.com` 下載 0.20.3 並與 `vendor/xlsx.full.min.js.sha256` 釘選雜湊比對，不符即中止。**Agent 不得改寫 `.sha256` 來讓建置通過**；離線環境請依 README 把官方檔放到 `vendor/xlsx.full.min.js`（雜湊須符合）。修改請編輯 `src/`，不要直接改 `dist/`（gitignore 排除）。GitHub Pages 部署見 README（Source 選 GitHub Actions）。

## API（程式介面）/ Programmatic API

完整說明見 [docs/API.md](docs/API.md)。`src/engine.js` 在 Node 以 CommonJS 匯出（瀏覽器建置時同一份程式內嵌進 HTML）：

| 函式 | 用途 | 寫入？ |
|---|---|---|
| `defaultModel()` | 示範模型（13 單元、進流 Q=4350 m³/d 等示範值） | 否 |
| `validate(model)` | 驗證模型，回傳錯誤字串陣列（空陣列=通過，最多 10 筆） | 否 |
| `buildModel(obj)` | 把外部物件正規化為模型（截斷字串、補預設參數/能耗） | 否 |
| `solve(model)` | 穩態質量平衡求解（回流/濾液迭代） | 否 |
| `energy(model, result, overrides?)` | 能耗推估（曝氣、泵浦、UV、脫水等） | 否 |
| `modelToSheets(model, result)` / `sheetsToModel(sheets)` | 模型 ⇄ Excel 工作表列物件轉換 | 否 |
| `defaultEnergy()` / `validateEnergy(e)` / `ER` | 能耗預設值、驗證、參數範圍表 | 否 |
| `POL` | 污染物清單 `["COD","BOD","SS","TP","TN","NH3"]` | 否 |

```bash
# 部署網站僅靜態 HTML（無計算端點）：
curl -sI https://thorughbred78ai-svg.github.io/water-reclamation-platform/ | head -5
```

```js
// 本機計算（在 repo 根目錄執行 node）：
const E = require("./src/engine.js");
const M = E.defaultModel();
M.source.Q = 5000;                       // 修改前先理解欄位語意，見 docs/API.md
const errors = E.validate(M);
if (errors.length) throw new Error(errors.join("; "));
const R = E.solve(M);
console.log(R.G.status, R.conv, R.warn); // BALANCED / UNBALANCED / NOT_CONVERGED
const X = E.energy(M, R);
console.log(X.total, X.avgKW, X.valid);  // kWh/d、平均 kW、是否有效
```

處理**不受信任的模型 JSON/Excel** 時：先 `validate()`，通過後再 `buildModel()` 正規化、然後 `solve()`；不要直接把外部物件丟給 `solve()`（它假設結構合法）。網頁匯入上限：JSON 2MB、Excel 5MB、每工作表 ≤1000 列。

## 輸入輸出 / I/O

- 模型：`{name, source{Q,factor,C{COD,BOD,SS,TP,TN,NH3}}, params{tol,maxIter,errAbs,errRel}, energy{...}, units[], streams[]}`；單元類型 `source/water/clarifier/biological/filter/sink/sludge`，流股類型 `water/sludge/recycle/internal/filtrate`。`recycle/internal` 的 `pct` 是相對進流 Q0 的回流比（%），`water/sludge/filtrate` 的 `pct` 是分流權重。完整欄位與範圍見 docs/API.md。
- `solve()` 回傳 `{st, res, G, iters, conv, delta, warn, Q0, srcL, ok}`；判讀先看 `G.status` 與 `warn`，`UNBALANCED`/`NOT_CONVERGED` 的數值不得當成有效結果引用。
- 網頁匯出 JSON 帶 `schema:"wrc-model-2"`；Excel 匯入讀 `Source/Units/Streams` 三工作表，其餘為結果參考。

## 限制與安全 / Limitations & safety

- 示範數據、輔助估算：引用結果須註明假設與「須專業覆核」，不得作為放流許可、法規申報、採購或正式設計依據；能耗預設多為教科書典型/占位值，須以現場量測與設備資料取代。
- GitHub Pages 為公開網站：**不得放入真實廠區資料或機敏資訊**；內部使用請部署到機關核准的內部主機。Agent 不得把使用者提供的廠區資料上傳到公開網站或第三方服務。
- 匯入檔視為不受信任輸入（大小/列數/型別/範圍驗證、Excel 公式注入前綴處理）；Agent 處理外部模型檔時比照辦理。
- 本系統不連接設備、不下達控制；Agent 不得宣稱能即時監控或控制任何廠區設備。

## MCP

本專案**未內建 MCP server**。建議 tool 映射與 Node engine wrapper 範例見 [mcp/README.md](mcp/README.md)。
No built-in MCP server; see [mcp/README.md](mcp/README.md) for a suggested tool mapping and wrapper example.
