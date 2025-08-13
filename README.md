# lxverboy — Telegram AI бот

Функции:
- /start, /help, /about + кнопки
- Диалог с OpenAI (ru/en), стиль ChatGPT
- Готов для деплоя на Render (polling + health-check сервер)

## Файлы
- `main.py` — код бота
- `requirements.txt` — зависимости
- `Procfile` — старт на Render (`web: python main.py`)
- `.env.example` — образец переменных

## Деплой на Render
1. Залей эти файлы в **публичный** GitHub репозиторий.
2. На https://render.com → **New → Web Service** → выбери репозиторий.
3. Настройки:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python main.py`
4. Environment → добавь переменные:
   - `BOT_TOKEN` — токен от @BotFather
   - `OPENAI_API_KEY` — ключ OpenAI
   - `OWNER_ID` — твой Telegram ID (можно пропустить)
   - `BOT_NAME` — `lxverboy`
5. Нажми Deploy. После статуса **Live** бот готов.

## Локальный запуск (опционально)
Создай `.env` по образцу и:
```
pip install -r requirements.txt
python main.py
```
