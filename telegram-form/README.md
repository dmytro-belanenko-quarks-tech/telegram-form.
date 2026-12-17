# Вебформа → приватний Telegram-канал

## Налаштування Telegram
1. Створіть бота через @BotFather командою /newbot.
2. Додайте бота до приватного каналу адміністратором із правом Post Messages.
3. Дізнайтеся числовий chat ID приватного каналу у форматі `-100...`.
4. На Render задайте змінні середовища `TELEGRAM_BOT_TOKEN` і `TELEGRAM_CHAT_ID`.
5. Не завантажуйте `.env` із реальним токеном до GitHub.

## Локальний запуск
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export TELEGRAM_BOT_TOKEN='токен'
export TELEGRAM_CHAT_ID='-100...'
uvicorn app:app --reload
```

## Render
Створіть Web Service із цього GitHub-репозиторію, оберіть Docker runtime та Free instance.
У розділі Environment додайте `TELEGRAM_BOT_TOKEN` і `TELEGRAM_CHAT_ID`.

Перед публічним запуском увімкніть HTTPS, перевірте права бота та протестуйте надсилання.
