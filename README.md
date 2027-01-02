# Taiwan Water Reclamation Platform — Mass balance for reuse plants

<a id="english"></a>

> **Pain point:** Reclaimed-water plants need integrated quality and quantity views. This simulates mass balance across the treatment and reuse process.

[English](#english) | [繁體中文](#zh-tw)

**One-line install:** `git clone https://github.com/thorughbred78ai-svg/water-reclamation-platform && cd water-reclamation-platform && npm install && npm test`

**Ecosystem:** [Taiwan GIS AI](https://github.com/thorughbred78ai-svg/taiwan-gis-ai) · [Gov Data MCP](https://github.com/thorughbred78ai-svg/taiwan-gov-data-mcp) · [Showcase](https://thorughbred78ai-svg.github.io/)

![Screenshot](docs/screenshot.png)

---

<a id="zh-tw"></a>

# water-reclamation-platform

# 水資源回收中心整合平台

單一 HTML、純前端、無後端。功能：流程圖（可拖曳、新增／刪除單元與流股）、穩態質量平衡（含回流與濾液回流）、污泥線、能耗推估（曝氣＋泵浦）、JSON／Excel 匯入匯出。

> **所有預設數值為示範資料，非正式設計值。** 結果為輔助估算，須由專業人員覆核；不得作為放流許可、法規申報或採購依據。本系統不連接任何即時設備、不下達控制、不蒐集個資。

## 專案結構
```
vendor/              SheetJS 釘選雜湊與授權（官方檔由建置時下載）
scripts/fetch-sheetjs.js  下載並驗證 SheetJS
src/engine.js        求解器、驗證、Excel 轉換、能耗（純函式，可測試）
src/template.html    介面（含 /*ENGINE*/ 佔位符）
scripts/build.js     內嵌 engine → dist/index.html（單一檔案）
tests/               node:test 自動測試（無外部相依）
.github/workflows/   測試、建置、部署到 GitHub Pages
```

## 部署到 GitHub Pages（只需一次設定）
1. 建立 GitHub 倉庫並推送本專案到 `main` 分支。
2. 倉庫 **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。
3. 推送後到 **Actions** 分頁查看流程；成功後網址為 `https://<帳號>.github.io/<倉庫名>/`。
4. Pull Request 只跑測試與建置，不部署。

## 本機開發
```bash
npm test          # 測試
npm run build     # 產生 dist/index.html（可直接用瀏覽器開啟）
```
修改請編輯 `src/`，**不要直接修改 dist/**（已被 .gitignore 排除）。

## 安全與維運注意
- 頁面以 CSP meta 限制連線，且**不載入任何外部腳本**；Excel 功能使用內嵌的 SheetJS 0.20.3（`vendor/xlsx.full.min.js`，Apache-2.0，授權見 `vendor/LICENSE-SheetJS.txt`），完全離線可用。
- SheetJS 完整性：官方檔 **不提交進倉庫**（已列入 .gitignore）。`npm test`／`npm run build` 前會執行 `scripts/fetch-sheetjs.js`：從 `cdn.sheetjs.com` 下載 0.20.3，並與 `vendor/xlsx.full.min.js.sha256` 的**釘選雜湊**比對，不符就不寫檔、建置失敗。**請勿在 CI 內改寫 .sha256**，否則驗證形同虛設。
- 釘選值的來源：取自一次 CI 對官方 CDN 的實際下載結果（首次信任）。建議再以獨立管道（另一台機器／另一網路）下載同一網址並 `sha256sum` 交叉確認。
- 不要使用 npm 第三方轉發套件（如 `@e965/xlsx`）：實測其 0.20.3 發行檔與官方檔雜湊不同；也不要用 `xlsx@0.18.5`（有已知漏洞）。
- 離線環境：在可連網機器下載官方檔後，放到 `vendor/xlsx.full.min.js`，雜湊須符合釘選值。
- 升級 SheetJS：修改 `scripts/fetch-sheetjs.js` 的網址與 `.sha256`（以獨立管道確認新版雜湊）。
- GitHub Pages 為公開網站，**請勿放入真實廠區資料或機敏資訊**；政府內部使用請部署到機關核准的內部主機。
- Workflow 使用 `actions/*` 官方 action 的主版本標籤；正式環境建議改為釘選 commit SHA，並定期檢查是否有新版。
- 匯入的 JSON／Excel 視為不受信任輸入，已做大小、列數、欄位型別與範圍驗證。

## Telegram 查詢與推播範例

[`telegram/`](telegram/) 提供標準函式庫 Python Bot 範例：`/status`、`/model`、`/calc` 指令查詢網站／本機模型檔狀態與模型檔變更訂閱推播（平台無後端 API，不連接設備）。token 只走環境變數、chat id 白名單，詳見 [telegram/README.md](telegram/README.md)。

### Telegram query & push example

[`telegram/`](telegram/) contains a standard-library Python bot example: `/status`, `/model`, `/calc` queries for site/local model-file status plus model-file-change subscription pushes (no backend API; no equipment connection). Token via environment only, chat-ID allow-list; see [telegram/README.md](telegram/README.md).
## 授權 / License

本專案採用 MIT License，詳見 [LICENSE](LICENSE)。創作者：HHHuang。

This project is licensed under the MIT License. See [LICENSE](LICENSE). Creator: HHHuang.

## AI Agent / Skill / MCP

- **Skill**：[SKILL.md](SKILL.md) — AI agent 操作指南（觸發情境、建置方式、engine 程式介面、限制與安全）。本專案無後端與 HTTP API，計算在本機以 `src/engine.js`（Node）或瀏覽器執行；預設為示範數據，結果須專業人員覆核。
- **API**：[docs/API.md](docs/API.md) — 依實際 engine 盤點的函式表、模型結構、回傳格式與範例。
- **MCP**：本專案**未內建 MCP server**；建議 tool 映射與 Node engine wrapper 範例見 [mcp/README.md](mcp/README.md)。

- **Skill**: [SKILL.md](SKILL.md) — AI agent operating guide (triggers, build, engine programmatic interface, limitations & safety). No backend or HTTP API; computation runs locally via `src/engine.js` (Node) or in the browser. Demo data by default; results require professional review.
- **API**: [docs/API.md](docs/API.md) — function table, model schema, result formats and examples inventoried from the actual engine.
- **MCP**: no built-in MCP server; see [mcp/README.md](mcp/README.md) for a suggested tool mapping and wrapper example.


Dual-licensed under MIT OR Apache-2.0; see `LICENSE` and `LICENSE-APACHE`. 本專案採 MIT OR Apache-2.0 雙授權。
