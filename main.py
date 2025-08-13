#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lxverboy — Telegram AI assistant.
Features:
- /start, /help, /about with buttons
- Chat with OpenAI (ru/en)
- Works on Render (polling) + tiny Flask health server
"""

import os
import asyncio
from datetime import datetime
from typing import Dict, List

from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OWNER_ID = os.getenv("OWNER_ID", "").strip()  # optional; if set, only this user can use the bot
BOT_NAME = os.getenv("BOT_NAME", "lxverboy")

# --- Tiny health server (for Render) ---
import threading
from flask import Flask
health_app = Flask(__name__)

@health_app.get("/")
def root():
    return f"OK: {BOT_NAME} is running at {datetime.utcnow().isoformat()}Z"

def run_health_server():
    port = int(os.getenv("PORT", "10000"))
    health_app.run(host="0.0.0.0", port=port)

# --- Telegram bot (python-telegram-bot v20) ---
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

# --- OpenAI ---
from openai import OpenAI
client = OpenAI(api_key=OPENAI_API_KEY)

# In-memory history per user (simple & ephemeral)
History = Dict[int, List[Dict[str, str]]]
history: History = {}
MAX_TURNS = 12  # limit context length

SYSTEM_PROMPT = f"""You are {BOT_NAME}, a friendly, concise AI assistant.
- Reply in the user's language (Russian or English).
- Be helpful, factual, and brief unless asked otherwise.
- Avoid purple prose. Keep tone warm and clear.
"""

def push_history(user_id: int, role: str, content):
    msgs = history.setdefault(user_id, [{"role": "system", "content": SYSTEM_PROMPT}])
    msgs.append({"role": role, "content": content})
    # Trim
    if len(msgs) > MAX_TURNS * 2 + 1:
        # keep system + last 2*MAX_TURNS messages
        system = msgs[0]
        msgs[:] = [system] + msgs[-MAX_TURNS*2:]
    history[user_id] = msgs

async def ai_reply(user_id: int, text: str) -> str:
    push_history(user_id, "user", text)
    def _call():
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=history[user_id],
            temperature=0.6,
        )
        return completion.choices[0].message.content
    reply = await asyncio.to_thread(_call)
    push_history(user_id, "assistant", reply)
    return reply

# --- Handlers ---
KB = ReplyKeyboardMarkup(
    [[KeyboardButton("/help"), KeyboardButton("/about")]], resize_keyboard=True
)

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if OWNER_ID and str(update.effective_user.id) != str(OWNER_ID):
        await update.message.reply_text("⛔ Этот бот личный. Доступ запрещён.")
        return
    msg = (
        f"Привет! Я {BOT_NAME} — твой личный ИИ ассистент.\n"
        "Напиши вопрос или используй кнопки ниже."
    )
    await update.message.reply_text(msg, reply_markup=KB)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if OWNER_ID and str(update.effective_user.id) != str(OWNER_ID):
        await update.message.reply_text("⛔ Этот бот личный. Доступ запрещён.")
        return
    await update.message.reply_text(
        "Команды:\n"
        "/start — начать\n"
        "/help — помощь\n"
        "/about — о боте\n\n"
        "Просто напиши сообщение — отвечу как ChatGPT (ru/en).",
        reply_markup=KB
    )

async def about_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if OWNER_ID and str(update.effective_user.id) != str(OWNER_ID):
        await update.message.reply_text("⛔ Этот бот личный. Доступ запрещён.")
        return
    await update.message.reply_text(
        f"{BOT_NAME}: Telegram-ассистент на базе OpenAI.\n"
        "Автор — ты :) Запущен на Render. Политика: вежливость, краткость, точность.",
        reply_markup=KB
    )

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None:
        return
    if OWNER_ID and str(update.effective_user.id) != str(OWNER_ID):
        await update.message.reply_text("⛔ Этот бот личный. Доступ запрещён.")
        return
    user_text = update.message.text or ""
    try:
        reply = await ai_reply(update.effective_user.id, user_text)
    except Exception as e:
        reply = f"Упс, произошла ошибка ИИ: {e}"
    await update.message.reply_text(reply)

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")
    # start health server thread
    threading.Thread(target=run_health_server, daemon=True).start()

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("about", about_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    print(f"[{BOT_NAME}] Starting polling...")
    await app.run_polling(close_loop=False)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
