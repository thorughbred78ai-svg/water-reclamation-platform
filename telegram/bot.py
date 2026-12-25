#!/usr/bin/env python3
"""Telegram query/push example for water-reclamation-platform.

Standard library only. This platform is a browser-only mass-balance
simulator with no backend or HTTP API, so the bot reports site status,
summarizes a locally exported model JSON, and offers a clearly labelled
rough removal estimate. It never connects to plant equipment or issues
control commands. The bot token is read from the environment and never
stored in this repository. Only chat IDs in TELEGRAM_ALLOWED_CHAT_IDS
may query or subscribe. Demo values only; professional review required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

SITE_URL = os.environ.get(
    "WRC_SITE_URL",
    "https://thorughbred78ai-svg.github.io/water-reclamation-platform/",
)
MODEL_PATH = Path(os.environ.get("WRC_MODEL_PATH", "plant_model.json"))
STATE_PATH = Path(os.environ.get("TELEGRAM_STATE_PATH", "telegram_subscriptions.json"))
PUSH_INTERVAL_SECS = int(os.environ.get("TELEGRAM_PUSH_INTERVAL_SECS", "3600"))
MAX_MESSAGE = 3900
ERROR_HINT = (f"請確認網站可連線（{SITE_URL}）；/model 需先由平台匯出模型 JSON "
              f"放到 {MODEL_PATH}（或設定 WRC_MODEL_PATH）。")
PUSH_TITLE = "🔔 水資源回收中心模型已更新"
POLLUTANTS = ["COD", "BOD", "SS", "TP", "TN", "NH3"]

HELP = """水資源回收中心整合平台查詢 / Water reclamation platform
/status - 網站狀態與本機模型檔狀態
/model - 摘要本機匯出的模型 JSON（單元／流股／進流）
/calc <流量 m³/d> <COD mg/L> <去除率 %> - 粗估去除量（示範估算）
/pollutants - 平台追蹤污染物清單
/subscribe [模型名稱關鍵字] - 訂閱本機模型檔變更推播（去重）
/unsubscribe、/subscriptions - 取消／查看訂閱
/id - 顯示 chat id（設定白名單用）
也可直接輸入：狀態、模型
所有預設數值為示範資料，非正式設計值；結果須由專業人員覆核，
不得作為放流許可、法規申報或採購依據。本 bot 不連接設備、不下達控制。"""


def allowed_chat_ids() -> set[str]:
    raw = os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def is_authorized(chat_id: Any) -> bool:
    return str(chat_id) in allowed_chat_ids()


def clip(text: str) -> str:
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 20] + "\n…（已截斷）"



def load_model() -> dict[str, Any]:
    data = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("model JSON must be an object")
    return data


def summarize_model(model: dict[str, Any]) -> str:
    source = model.get("source") or {}
    conc = source.get("C") or {}
    units = model.get("units") or []
    streams = model.get("streams") or []
    unit_types = Counter(str(u.get("type") or "?") for u in units)
    stream_types = Counter(str(s.get("type") or "?") for s in streams)
    lines = [
        f"🏭 模型：{model.get('name', '（未命名）')}",
        f"進流 Q：{source.get('Q', '-')} m³/d（factor {source.get('factor', '-')}）",
        "進流濃度 mg/L：" + "、".join(f"{p} {conc.get(p, '-')}" for p in POLLUTANTS),
        f"單元 {len(units)} 個：" + ("、".join(f"{k} {v}" for k, v in sorted(unit_types.items())) or "-"),
        f"流股 {len(streams)} 條：" + ("、".join(f"{k} {v}" for k, v in sorted(stream_types.items())) or "-"),
        "完整質量平衡與能耗請在平台介面以 engine 求解；本摘要不含求解結果。",
        "示範／占位數值須專業人員覆核，非正式設計值。",
    ]
    return clip("\n".join(lines))


def calc_estimate(q_m3d: float, cod_mgl: float, removal_pct: float) -> str:
    if q_m3d < 0 or cod_mgl < 0 or not 0 <= removal_pct <= 100:
        return "參數範圍錯誤：流量與濃度須 ≥ 0，去除率須 0–100%。"
    load_in = q_m3d * cod_mgl / 1000.0  # kg/d
    removed = load_in * removal_pct / 100.0
    return (
        "🧮 COD 去除量粗估（示範估算，非平台求解結果）\n"
        f"進流負荷：{load_in:.2f} kg/d（{q_m3d:g} m³/d × {cod_mgl:g} mg/L）\n"
        f"去除 {removal_pct:g}%：約 {removed:.2f} kg/d，"
        f"出流約 {load_in - removed:.2f} kg/d"
        f"（濃度約 {cod_mgl * (1 - removal_pct / 100.0):.1f} mg/L）\n"
        "未含回流、污泥線與反應動力學；正式評估請用平台質量平衡並由專業人員覆核。"
    )


def format_status() -> str:
    lines = ["🏭 水資源回收中心整合平台狀態"]
    try:
        req = urllib.request.Request(SITE_URL, method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            lines.append(f"網站：HTTP {resp.status}（{SITE_URL}）")
    except Exception as exc:
        lines.append(f"網站：連線失敗（{type(exc).__name__}，{SITE_URL}）")
    if MODEL_PATH.exists():
        try:
            model = load_model()
            lines.append(f"本機模型檔：{MODEL_PATH}（{model.get('name', '未命名')}，"
                         f"單元 {len(model.get('units') or [])}、"
                         f"流股 {len(model.get('streams') or [])}）")
        except Exception as exc:
            lines.append(f"本機模型檔：{MODEL_PATH} 讀取失敗（{type(exc).__name__}）")
    else:
        lines.append(f"本機模型檔：尚無 {MODEL_PATH}（由平台匯出 JSON 後放置，"
                     "或設定 WRC_MODEL_PATH）")
    lines.append("純前端平台、無後端 API；不連接即時設備、不下達控制。")
    return clip("\n".join(lines))


def fetch_items(keyword: str = "") -> list[dict[str, Any]]:
    """One item per model-file content hash; a changed file pushes once."""
    if not MODEL_PATH.exists():
        return []
    raw = MODEL_PATH.read_bytes()
    try:
        model = json.loads(raw.decode("utf-8"))
        name = str(model.get("name") or MODEL_PATH.name)
    except (UnicodeDecodeError, json.JSONDecodeError):
        name = MODEL_PATH.name
    if keyword and keyword not in name:
        return []
    return [{
        "id": hashlib.sha256(raw).hexdigest()[:16],
        "title": name,
        "body": f"模型「{name}」內容已變更（{MODEL_PATH}）。"
                "請至平台重新匯入並求解，結果須專業人員覆核。",
    }]


def format_items(items: list[dict[str, Any]], heading: str, limit: int = 8) -> str:
    body = "\n".join(i["body"] for i in items[:limit])
    return clip(f"{heading}（{len(items)} 項）\n{body}")


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"subscriptions": {}}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"subscriptions": {}}
    if not isinstance(data.get("subscriptions"), dict):
        data["subscriptions"] = {}
    return data


def save_state(state: dict[str, Any]) -> None:
    tmp = STATE_PATH.with_suffix(STATE_PATH.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def subscribe(chat_id: Any, keyword: str, state: dict[str, Any]) -> str:
    items = fetch_items(keyword)
    state["subscriptions"][str(chat_id)] = {
        "keyword": keyword,
        "seen_ids": [str(i["id"]) for i in items],
    }
    save_state(state)
    return (f"已訂閱「{keyword or '全部'}」警戒推播"
            f"（目前 {len(items)} 項警戒作為基準，不補推；新出現警戒才推）。")


def new_push_messages(state: dict[str, Any]) -> list[tuple[str, str]]:
    """Return (chat_id, text) for newly appearing items; updates state."""
    messages: list[tuple[str, str]] = []
    changed = False
    for chat_id, sub in list(state.get("subscriptions", {}).items()):
        keyword = str(sub.get("keyword") or "")
        items = fetch_items(keyword)
        seen = set(sub.get("seen_ids") or [])
        fresh = [i for i in items if str(i["id"]) not in seen]
        if fresh:
            messages.append((chat_id, format_items(
                fresh, f"{PUSH_TITLE}（{keyword or '全部'}）")))
        sub["seen_ids"] = [str(i["id"]) for i in items]
        changed = True
    if changed:
        save_state(state)
    return messages


def handle_command(command: str, arg: str) -> str | None:
    if command == "/status":
        return format_status()
    if command == "/model":
        if not MODEL_PATH.exists():
            return (f"尚無本機模型檔 {MODEL_PATH}。請在平台匯出模型 JSON 後"
                    "放到 bot 執行目錄，或以 WRC_MODEL_PATH 指定路徑。")
        return summarize_model(load_model())
    if command == "/calc":
        parts = arg.split()
        if len(parts) != 3:
            return "用法：/calc <流量 m³/d> <COD mg/L> <去除率 %>，例：/calc 10000 300 90"
        try:
            q, cod, eta = (float(p) for p in parts)
        except ValueError:
            return "參數須為數字。用法：/calc 10000 300 90"
        return calc_estimate(q, cod, eta)
    if command == "/pollutants":
        return ("🧪 平台追蹤污染物（POL）：COD、BOD、SS、TP、TN、NH3（顯示為 NH₃-N）。\n"
                "質量平衡、污泥線與能耗推估在平台介面計算；預設為示範數據。")
    return None


ALIASES = {"狀態": "/status", "模型": "/model"}


def handle_text(chat_id: Any, text: str, state: dict[str, Any]) -> str:
    text = (text or "").strip()
    if text in {"/id", "id"}:
        return f"chat id: {chat_id}\n請將此值加入 TELEGRAM_ALLOWED_CHAT_IDS 後重新啟動。"
    if not is_authorized(chat_id):
        return "未授權的 chat。請先傳 /id，並由管理者加入白名單。"
    if text in ALIASES:
        text = ALIASES[text]
    parts = text.split(maxsplit=1)
    command = parts[0].split("@", 1)[0].lower() if parts else ""
    arg = parts[1].strip() if len(parts) > 1 else ""
    try:
        if command in {"/start", "/help"}:
            return HELP
        if command == "/subscribe":
            return subscribe(chat_id, arg, state)
        if command == "/unsubscribe":
            existed = state["subscriptions"].pop(str(chat_id), None) is not None
            save_state(state)
            return "已取消訂閱。" if existed else "目前沒有訂閱。"
        if command == "/subscriptions":
            sub = state["subscriptions"].get(str(chat_id))
            return f"目前訂閱：{sub.get('keyword') or '全部'}" if sub else "目前沒有訂閱。"
        result = handle_command(command, arg)
        if result is not None:
            return result
    except Exception as exc:  # keep bot alive; never echo token-bearing URLs
        return f"查詢失敗：{type(exc).__name__}。{ERROR_HINT}"
    return HELP


class Telegram:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def call(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            f"{self.base}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=40) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def send(self, chat_id: Any, text: str) -> None:
        self.call("sendMessage", {"chat_id": chat_id, "text": clip(text),
                                  "disable_web_page_preview": True})


def run_bot() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        print("TELEGRAM_BOT_TOKEN is required", file=sys.stderr)
        return 2
    if not allowed_chat_ids():
        print("TELEGRAM_ALLOWED_CHAT_IDS is empty; only /id will answer", file=sys.stderr)
    tg = Telegram(token)
    state = load_state()
    offset = 0
    next_push = time.monotonic() + PUSH_INTERVAL_SECS
    while True:
        try:
            data = tg.call("getUpdates", {"offset": offset, "timeout": 5})
            for update in data.get("result", []):
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                message = update.get("message") or {}
                chat_id = (message.get("chat") or {}).get("id")
                if chat_id is not None and message.get("text"):
                    tg.send(chat_id, handle_text(chat_id, message["text"], state))
            if time.monotonic() >= next_push:
                for chat_id, text in new_push_messages(state):
                    if is_authorized(chat_id):
                        tg.send(chat_id, text)
                next_push = time.monotonic() + PUSH_INTERVAL_SECS
        except KeyboardInterrupt:
            return 0
        except Exception as exc:
            print(f"polling error: {type(exc).__name__}", file=sys.stderr)
            time.sleep(5)


def dry_run() -> int:
    print(format_status())
    if MODEL_PATH.exists():
        print()
        print(summarize_model(load_model()))
    return 0


def self_test() -> int:
    os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "123"
    state: dict[str, Any] = {"subscriptions": {}}
    assert "未授權" in handle_text(999, "/status", state)
    assert "123" in handle_text(123, "/id", state)
    model = {"name": "示範廠", "source": {"Q": 10000, "factor": 1,
             "C": {"COD": 300, "BOD": 150}},
             "units": [{"type": "source"}, {"type": "biological"}],
             "streams": [{"type": "water"}]}
    text = summarize_model(model)
    assert "示範廠" in text and "COD 300" in text and "單元 2" in text
    assert "2700.00 kg/d" in calc_estimate(10000, 300, 90)
    assert "範圍錯誤" in calc_estimate(10000, 300, 120)
    print("self-test ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="offline logic test")
    parser.add_argument("--dry-run", action="store_true",
                        help="run the query path and print, no Telegram")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.dry_run:
        try:
            return dry_run()
        except Exception as exc:
            print(f"dry-run 失敗：{type(exc).__name__}。{ERROR_HINT}", file=sys.stderr)
            return 1
    return run_bot()


if __name__ == "__main__":
    raise SystemExit(main())
