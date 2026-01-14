import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pymongo import MongoClient
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env", override=True)

TELE_TOKEN = os.getenv("tele_bot_token", "")
MONGO_URI = os.getenv("mongo_uri", "")
FRONT_END_URL = os.getenv("front_end_url", "").rstrip("/")
MONGO_AUTH_SOURCE = os.getenv("mongo_auth_source", "admin")

_needs_auth_source = ("authSource=" not in MONGO_URI) and ("authsource=" not in MONGO_URI)
mongo_client = MongoClient(MONGO_URI, **({"authSource": MONGO_AUTH_SOURCE} if _needs_auth_source else {})) if MONGO_URI else None
mongo_db = mongo_client.get_default_database() if mongo_client is not None else None
tasks_coll = mongo_db["analysis_tasks"] if mongo_db is not None else None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "👋 欢迎来到 RedSparkTrade！这里可以查询你的报告。\n🔎 输入「/query 你的邮箱」查询报告。"
    await update.message.reply_text(text)

def format_task(doc: dict) -> str:
    req = doc.get("request", {})
    task_id = doc.get("task_id", "")
    llm_model = req.get("llm_model", "")
    market_type = req.get("market_type", "")
    ticker = req.get("ticker", "")
    analysis_date = req.get("analysis_date", "")
    status = doc.get("status", "")
    report_url = f"{FRONT_END_URL}/report/{task_id}" if status == "completed" and task_id else ""
    status_icon = {"completed": "✅", "failed": "❌", "processing": "⏳", "queued": "📥"}.get(status, "ℹ️")
    lines: List[str] = [
        f"🆔 task_id: {task_id}",
        f"🧠 request.llm_model: {llm_model}",
        f"🌐 request.market_type: {market_type}",
        f"💹 request.tic: {ticker}",
        f"📅 request.analysis: {analysis_date}",
        f"🚦 status: {status_icon} {status}",
    ]
    if report_url:
        lines.append(f"🔗 report_url: {report_url}")
    return "\n".join(lines)

async def query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if tasks_coll is None:
        await update.message.reply_text("数据库不可用")
        return
    if not context.args:
        await update.message.reply_text("用法：/query 邮箱")
        return
    email = context.args[0].strip()
    try:
        cursor = tasks_coll.find({"request.notify_email": email}).sort([("started_time", -1)]).limit(5)
        items = list(cursor)
    except Exception as e:
        await update.message.reply_text(f"查询失败: {e}")
        return
    if not items:
        await update.message.reply_text("没有找到相关报告")
        return
    text = "\n\n".join(format_task(doc) for doc in items)
    await update.message.reply_text(text)

def main():
    app = ApplicationBuilder().token(TELE_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("query", query))
    app.run_polling()

if __name__ == "__main__":
    main()
