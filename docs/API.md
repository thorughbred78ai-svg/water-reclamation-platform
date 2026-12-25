# API 說明 / API Reference — water-reclamation-platform

依 `src/engine.js`、`src/template.html`、`scripts/build.js`、`package.json` 實際盤點。本專案**沒有後端伺服器與 HTTP API**（非 axum／非任何 Web 框架）：純前端單一 HTML，部署網站只提供靜態頁面。程式介面是 `src/engine.js` 的純函式——Node（>=20）以 CommonJS `require` 使用，瀏覽器建置時同一份程式內嵌進 `dist/index.html`。除下表匯出外無其他程式介面。
Inventoried from the actual engine code. There is no backend server or HTTP API; the programmatic interface is the pure functions in `src/engine.js`, usable from Node via CommonJS.

```js
const E = require("./src/engine.js");
// E = { solve, defaultModel, POL, validate, buildModel,
//       modelToSheets, sheetsToModel, energy, defaultEnergy, validateEnergy, ER }
```

| 匯出 Export | 簽名 | 說明 |
|---|---|---|
| `POL` | `["COD","BOD","SS","TP","TN","NH3"]` | 污染物清單（NH3 顯示為 NH₃-N） |
| `defaultModel()` | `() -> model` | 示範模型（13 單元、18 流股，示範數據） |
| `validate(o)` | `(obj) -> string[]` | 驗證模型；空陣列=通過，最多回 10 筆錯誤 |
| `buildModel(o)` | `(obj) -> model` | 正規化：名稱截 80 字、單元名截 40 字、`params` 用預設、`energy` 缺項補預設 |
| `solve(M)` | `(model) -> result` | 穩態質量平衡迭代求解（假設模型已驗證） |
| `energy(M, R, ov?)` | `(model, result, overrides?) -> energyResult` | 能耗推估；`ov` 覆寫能耗參數 |
| `defaultEnergy()` | `() -> energyParams` | 能耗預設值（典型/占位值） |
| `validateEnergy(e)` | `(obj) -> string[]` | 能耗參數範圍驗證 |
| `ER` | `{key:[min,max]}` | 能耗參數允許範圍表（28 項） |
| `modelToSheets(M, R)` | `(model, result) -> sheets` | 轉 Excel 工作表列物件 |
| `sheetsToModel(sh)` | `(sheets) -> obj` | 由工作表列物件還原模型物件（仍須 `validate`） |

## 模型結構 / Model schema

```js
{
  name: string,                       // buildModel 截 80 字
  source: { Q, factor, C: {COD,BOD,SS,TP,TN,NH3} },  // Q: m³/d；C: mg/L
  params: { tol, maxIter, errAbs, errRel },            // 求解容差/迭代上限
  energy: { /* ER 的 28 個鍵，見下 */ },
  units: [{ id, name, type, x, y,
            eta: {<POL>: 0..1},       // 各污染物去除率
            cap: {<POL>: 0..1},       // 去除量中捕獲至污泥的比例
            qLoss, ts, conc, chemP, chemYield, filt }],
  streams: [{ id, from, to, type, pct }]
}
```

- 單元類型 `type`：`source`（必須且只能 1 個）、`water`、`clarifier`、`biological`、`filter`、`sink`、`sludge`。
- 流股類型 `type`：`water`、`sludge`、`recycle`、`internal`、`filtrate`。`recycle`/`internal` 的 `pct` = 相對進流 Q0（= `source.Q × factor`）的回流比 %；其餘類型的 `pct` = 分流權重（依比例分配）。自我迴圈僅限 `recycle`/`internal`。
- `validate()` 範圍：單元 ≤200、流股 ≤600；`id` 符合 `/^[A-Za-z0-9_-]{1,24}$/` 且不重複；`x/y` ±5000；`eta/cap` 0..1；`qLoss` 0..1、`ts` 0..100（TS%）、`conc` 1..1e6、`chemP` 0..1、`chemYield` 0..100、`filt` 0..1；`pct` 0..1e4；`source.Q` 0..1e7、`factor` 0..100、`C.*` 0..1e5；`energy` 若存在須通過 `validateEnergy`。
- 能耗參數 `ER` 鍵：`oBOD, nitO2, denO2, denFrac, T, alpha, beta, F, theta, DO, depth, sote, loss, blowerEff, hLift, etaLift, hRas, etaRas, hInt, etaInt, hSlu, etaSlu, hFilt, etaFilt, uv, dewater, fixedKW, tariff`（範圍以 `ER` 為準，中文說明在 engine 的 `EL`，未匯出）。

## solve(M) 回傳 / Result

```js
{ st,      // 各流股 {Q, L{<POL> kg/d}}，以 stream id 為鍵
  res,     // 各單元 {u, Qin, Lin, R, S, X, W, gen, Qs, Qside, tQ, tL, errQ, errL, Lout, Qout}
  G,       // 全廠 {in{Q,L}, gen, term{Q,L}, X, side, terms[], errQ, errL, status}
  iters, conv, delta, warn: string[], Q0, srcL, ok }
```

`G.status`：`BALANCED`（收斂且全廠誤差在 `errAbs/errRel` 內）、`UNBALANCED`（收斂但誤差超限）、`NOT_CONVERGED`（達 `maxIter` 未收斂）。`warn` 含回流量截斷、孤立節點、濾液有負荷無水量等警示。**引用結果前先確認 `status==="BALANCED"` 並檢查 `warn`。**

## energy(M, R, ov?) 回傳

```js
{ E, AOR, SOTR, SOTE, air, kW_air, pumps[], items[], total, avgKW,
  perM3, perBOD, costYear, BODrem, Nit, Den, valid }
```

`items[]`：`{name, kW, grp, kWhd}`（曝氣鼓風機、進流/RAS/內循環/污泥/濾液泵、UV、脫水、固定負載）；`total` 為 kWh/d、`avgKW` 平均 kW、`perM3` kWh/m³、`costYear` 以 `tariff` 估算年電費。`valid:false` 表示 SOTR 無效（如 DO 設定過高），此時能耗數值不可引用。覆寫範例：`E.energy(M, R, {DO: 3})`（覆寫值不經 `validateEnergy`，呼叫端自行確保範圍）。

## Excel / JSON 交換格式

- `modelToSheets(M, R)` 回傳 `{Source, Units, Streams, Result_Streams, Result_Units, Balance, Energy, Result_Energy, Info}`，每表為列物件陣列；`Units` 含 `eta_<POL>`、`cap_<POL>` 欄，`Source` 為 key/value 列（`Q`、`factor`、`C_<POL>`）。文字以 `= + - @` 開頭時加 `'` 前綴防公式注入。
- `sheetsToModel(sh)` 只讀 `Source/Units/Streams`（及選用 `Energy`），回傳物件**仍須** `validate()` → `buildModel()` 後才能 `solve()`。
- 網頁 JSON 匯出格式：`{schema:"wrc-model-2", ...model}`；匯入上限 JSON 2MB、Excel 5MB、每工作表 ≤1000 列，驗證失敗不覆蓋現有模型。

## 範例 / Example

```js
const E = require("./src/engine.js");
const raw = JSON.parse(require("fs").readFileSync("plant_model.json", "utf8"));
const errors = E.validate(raw);
if (errors.length) { console.error(errors); process.exit(1); }
const M = E.buildModel(raw);
const R = E.solve(M);
console.log(R.G.status, R.warn);
if (R.G.status === "BALANCED") console.log(E.energy(M, R).total, "kWh/d");
```

部署網站（GitHub Pages）僅靜態 HTML，無計算端點：

```bash
curl -sI https://thorughbred78ai-svg.github.io/water-reclamation-platform/ | head -5
```

## 安全與限制 / Security & limitations

- 預設與能耗參數為示範/占位值；結果為輔助估算，須專業人員覆核，不得作為放流許可、法規申報、採購或正式設計依據。
- 不連接即時設備、不下達控制、不蒐集個資；公開 Pages 不得放真實廠區/機敏資料。
- 外部模型檔視為不受信任輸入：先驗證大小與 `validate()`，再 `buildModel()`；`solve()` 本身不做輸入驗證。
- Demo values only; professional review required. No equipment connection or control. Treat imported models as untrusted input.
