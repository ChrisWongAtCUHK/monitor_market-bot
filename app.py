import os
import sys
import time
import requests
import html
import threading
import json
import xml.etree.ElementTree as ET
import yfinance as yf  # Import "yfinance" could not be resolved
from http.server import BaseHTTPRequestHandler, HTTPServer


# 設定區域
HF_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
HF_MODEL_URL = "https://huggingface.co"
TG_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
SPACE_URL = os.getenv("SPACE_URL", "").strip()


# --- 1. Web 伺服器邏輯 ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")

    def do_POST(self):
        content_length = int(self.headers["Content-Length"])
        post_data = self.rfile.read(content_length)
        try:
            update = json.loads(post_data.decode("utf-8"))
            if "callback_query" in update:
                callback_id = update["callback_query"]["id"]
                callback_data = update["callback_query"]["data"]
                if callback_data == "refresh_news":
                    print("🚀 收到手動更新指令！執行中...", flush=True)
                    self.answer_callback(callback_id, "正在為您抓取最新新聞...")
                    threading.Thread(target=run_tech_daily).start()
            self.send_response(200)
            self.end_headers()
        except Exception as e:
            print(f"❌ Webhook 處理失敗: {e}")
            self.send_response(500)
            self.end_headers()

    def answer_callback(self, callback_id, text):
        # 修正網址：加上 api.
        url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/answerCallbackQuery"
        requests.post(
            url, json={"callback_query_id": callback_id, "text": text}, timeout=10
        )


def run_health_server():
    server = HTTPServer(("0.0.0.0", 7860), HealthCheckHandler)
    print("✅ 健康檢查伺服器已啟動於 7860 端口", flush=True)
    server.serve_forever()


def get_hk_stock_price(stock_code):
    """獲取港股即時價格 (例如: 0700.HK)"""
    stock = yf.Ticker(stock_code)
    data = stock.history(period="1d")
    if not data.empty:
        price = data["Close"].iloc[-1]
        change = ((price - data["Open"].iloc[-1]) / data["Open"].iloc[-1]) * 100
        return price, change
    return None, None


# --- 2. 機器人核心邏輯 ---
def send_telegram(message):
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"

    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }

    try:
        r = requests.post(url, json=payload, timeout=10)
        print(f"Telegram 回應: {r.json().get('description', 'OK')}", flush=True)
    except Exception as e:
        print(f"❌ 通訊失敗: {e}", flush=True)


# 執行監控邏輯
def monitor_market():
    print("--- [階段 1] 準備獲取股價 ---", flush=True)
    # stocks = ["0700.HK", "9988.HK", "3690.HK"]  # 騰訊、阿里、美團
    stocks = ["2800.HK"]  # 盈富基金

    try:
        print("--- [階段 2] 請求 股價 內容 ---", flush=True)
        for code in stocks:
            price, change = get_hk_stock_price(code)
            if price:
                # 如果漲跌幅超過 2% 則發送通知
                if abs(change) >= 2.0:
                    alert_msg = (
                        f"🚨 股價預警: {code}\n現價: ${price:.2f}\n變動: {change:.2f}%"
                    )
                    send_telegram(alert_msg)
    except Exception as e:
        print(f"❌ 獲取 股價 失敗: {e}", flush=True)
        return


# --- 3. 入口點 ---
if __name__ == "__main__":
    print("===== 🚀 程式已進入入口點 =====", flush=True)
    send_telegram("setWebhook")
    # 修正網址：加上 api.
    try:
        requests.get(
            f"https://api.telegram.org/bot{TG_BOT_TOKEN}/setWebhook?url={SPACE_URL}",
            timeout=10,
        )
        print("📡 Webhook 註冊指令已發送", flush=True)
    except:
        pass

    send_telegram("threading.Thread")
    threading.Thread(target=run_health_server, daemon=True).start()

    try:
        send_telegram("🚀 OpenClaw AI 機器人已在雲端啟動！")
    except Exception as e:
        print(f"⚠️ Telegram 初始啟動訊息發送失敗: {e}", flush=True)

    while True:
        print(f"--- 📅 任務開始時間: {time.ctime()} ---", flush=True)
        try:
            monitor_market()
        except Exception as e:
            print(f"❌ 執行異常: {e}", flush=True)

        print("😴 進入等待（30 分鐘）...", flush=True)
        time.sleep(1800)
