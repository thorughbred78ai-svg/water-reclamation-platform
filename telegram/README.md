# Telegram 查詢與推播範例 / Telegram query & push example

以 Python 標準函式庫（免安裝套件）提供 Telegram 查詢：網站狀態、本機匯出模型 JSON 摘要、粗估去除量，以及模型檔變更訂閱推播。本平台為純前端質量平衡模擬、無後端與 HTTP API；所有預設數值為示範資料，非正式設計值，結果須由專業人員覆核，不得作為放流許可、法規申報或採購依據。本 bot 不連接任何即時設備、不下達控制。

A standard-library-only Python example for Telegram queries: site status, a summary of a locally exported model JSON, a rough removal estimate, and model-file-change subscription pushes. The platform is a browser-only mass-balance simulator with no backend or HTTP API; demo values only, professional review required, and the bot never connects to plant equipment or issues control commands.

## 安全 / Security

- Bot token 只從環境變數 `TELEGRAM_BOT_TOKEN` 讀取，**不要寫入 repo、不要貼到公開聊天室**。
- 只有 `TELEGRAM_ALLOWED_CHAT_IDS` 白名單內的 chat 可查詢與訂閱；未授權者僅能用 `/id` 取得自己的 chat id。
- 訂閱狀態存於本機 `telegram_subscriptions.json`（已列入 `telegram/.gitignore`），不含 token。

The token is read only from `TELEGRAM_BOT_TOKEN`; never commit it. Only allow-listed chat IDs can query or subscribe; others can only use `/id`.

## 啟動 / Run

向 BotFather 建立自己的 bot，然後：

```bash
export TELEGRAM_BOT_TOKEN='（向 BotFather 取得，勿寫入 repo）'
export TELEGRAM_ALLOWED_CHAT_IDS='（你的 chat id，多個以逗號分隔）'
python3 telegram/bot.py
```

不知道 chat id 時，先只設 token 啟動，對 bot 傳 `/id`，再把回覆值加入白名單並重新啟動。

可選環境變數：`WRC_SITE_URL`（預設 GitHub Pages 網址）、`WRC_MODEL_PATH`（模型 JSON 路徑，預設執行目錄 `plant_model.json`，已列入 `telegram/.gitignore`）、`TELEGRAM_PUSH_INTERVAL_SECS`（預設 3600 秒）、`TELEGRAM_STATE_PATH`。

## 指令 / Commands

| 指令 | 說明 |
|---|---|
| `/status` | 網站與本機模型檔狀態 |
| `/model` | 摘要本機模型 JSON |
| `/calc <流量> <COD> <去除率 %>` | 粗估 COD 去除量（示範估算） |
| `/pollutants` | 追蹤污染物清單 |
| `/subscribe [模型名稱關鍵字]` | 訂閱模型檔變更推播（內容雜湊去重） |
| `/unsubscribe、/subscriptions` | 取消／查看訂閱 |
| `/id` | 顯示 chat id |

也可直接輸入「狀態」「模型」。

## 測試 / Test

```bash
python3 telegram/bot.py --self-test          # 離線邏輯測試
python3 -m unittest discover -s telegram -v  # 單元測試（含 mock 推播去重）
python3 telegram/bot.py --dry-run            # 執行查詢路徑並印出，不連 Telegram
```

## 限制 / Limitations

- 範例採 long polling、單機 JSON 狀態，適合個人／小規模使用；多人正式服務請改 webhook、資料庫與權限控管。
- 完整質量平衡與能耗求解仍在平台介面（`src/engine.js`）執行，bot 只做摘要與粗估，不取代求解。模型檔請勿放入真實廠區或機敏資料後提交公開 repo。
- Full mass-balance and energy solving stays in the platform UI (`src/engine.js`); the bot only summarizes and estimates. Never commit real plant data to a public repo.
