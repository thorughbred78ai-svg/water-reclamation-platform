# MCP 整合說明 / MCP Integration — water-reclamation-platform

**本專案未內建 MCP server**，也沒有 HTTP API 可供 MCP 直接呼叫；程式介面是本機 Node 函式 `src/engine.js`。以下為建議的 tool 映射與自行包裝 engine 的範例；範例未隨專案發布、未經專案測試，採用前請自行驗證。
**This project does not ship a built-in MCP server** (and has no HTTP API). Below is a suggested tool mapping and an example wrapper around the local Node engine; the example is not shipped or tested with this project.

## 建議 tool 映射 / Suggested tool mapping

全部為本機計算/唯讀；無寫入、無設備控制 tool（本專案不連接設備）。

| 建議 tool | 對應 engine 函式 | 類型 | 說明 |
|---|---|---|---|
| `wrc_default_model` | `defaultModel()` | 唯讀 | 取得示範模型 JSON（示範數據） |
| `wrc_validate_model(model)` | `validate(model)` | 計算 | 回傳錯誤陣列；空陣列=通過 |
| `wrc_solve_model(model)` | `validate` → `buildModel` → `solve` | 計算 | 回傳 `G.status`、`warn`、全廠平衡摘要；非 `BALANCED` 須明示 |
| `wrc_energy_estimate(model, overrides?)` | `solve` → `energy(M, R, ov)` | 計算 | 回傳能耗明細與 `valid`；占位參數須註明 |

注意：模型 JSON 來自使用者/外部檔案時視為不受信任輸入，wrapper 必須先 `validate`（含單元 ≤200、流股 ≤600 等上限）再求解；結果為輔助估算、須專業覆核，不得作為放流許可/申報/採購依據。回傳摘要即可，不要把含單元物件參照的完整 `res` 原樣序列化。

## Engine-to-MCP wrapper 範例 / Example wrapper

兩段式範例：Node bridge 以 stdin/stdout JSON 呼叫 engine（不經 shell、無命令注入面），Python FastMCP 以 subprocess 呼叫 bridge。需自行安裝 `mcp`，且本機有 Node >= 20 與本 repo。

```js
// wrc_engine_bridge.js — example only, not shipped with this project
// Usage: echo '{"op":"solve","model":{...}}' | node wrc_engine_bridge.js /path/to/water-reclamation-platform
const path = require("path");
const E = require(path.join(process.argv[2], "src/engine.js"));
let buf = "";
process.stdin.on("data", d => buf += d).on("end", () => {
  const { op, model, overrides } = JSON.parse(buf);
  let out;
  if (op === "default") out = { model: E.defaultModel() };
  else {
    const errors = E.validate(model);
    if (errors.length) out = { errors };
    else if (op === "validate") out = { errors: [] };
    else {
      const M = E.buildModel(model), R = E.solve(M);
      out = { status: R.G.status, conv: R.conv, warn: R.warn,
              balance: { Q0: R.Q0, errQ: R.G.errQ, errL: R.G.errL } };
      if (op === "energy") {
        const X = E.energy(M, R, overrides || {});
        out.energy = { total_kWh_d: X.total, avgKW: X.avgKW,
                       perM3: X.perM3, valid: X.valid, items: X.items };
      }
    }
  }
  process.stdout.write(JSON.stringify(out));
});
```

```python
# wrc_mcp_wrapper.py — example only, not shipped with this project
import json, subprocess
from mcp.server.fastmcp import FastMCP

REPO = "/path/to/water-reclamation-platform"
BRIDGE = "/path/to/wrc_engine_bridge.js"
mcp = FastMCP("water-reclamation-platform")

def _call(payload: dict) -> dict:
    p = subprocess.run(["node", BRIDGE, REPO], input=json.dumps(payload),
                       capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        return {"error": p.stderr.strip()[-500:]}
    return json.loads(p.stdout)

@mcp.tool()
def wrc_default_model() -> dict:
    """Demo plant model JSON (demo data, not design values)."""
    return _call({"op": "default"})

@mcp.tool()
def wrc_validate_model(model: dict) -> dict:
    """Validate a plant model; empty errors list means valid."""
    return _call({"op": "validate", "model": model})

@mcp.tool()
def wrc_solve_model(model: dict) -> dict:
    """Steady-state mass-balance solve. Check status==BALANCED and warn
    before quoting numbers. Auxiliary estimate; professional review required."""
    return _call({"op": "solve", "model": model})

@mcp.tool()
def wrc_energy_estimate(model: dict, overrides: dict | None = None) -> dict:
    """Energy estimate (aeration + pumps + UV + dewatering) with placeholder
    parameters unless overridden. Check valid flag."""
    return _call({"op": "energy", "model": model, "overrides": overrides or {}})

if __name__ == "__main__":
    mcp.run()
```

MCP client 設定範例（依各 client 格式調整）：

```json
{
  "mcpServers": {
    "water-reclamation-platform": {
      "command": "python3",
      "args": ["/path/to/wrc_mcp_wrapper.py"]
    }
  }
}
```

## 安全 / Safety

- Wrapper 只在本機執行；模型資料不要送往第三方服務，公開網站不得放真實廠區資料。
- Bridge 以參數陣列呼叫 `node`、資料走 stdin JSON，不要改成 shell 字串拼接。
- 求解前必經 `validate`；結果註明示範/占位參數與專業覆核要求。
- Local-only wrapper; validate before solving; never shell-concatenate model data.
