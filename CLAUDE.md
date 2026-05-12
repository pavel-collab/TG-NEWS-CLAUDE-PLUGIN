# tg-news-plugin

Claude Code plugin для чтения новостей из Telegram-групп с персональной сортировкой.
Claude получает посты из настроенных групп, оценивает каждый по твоим интересам и сохраняет только релевантные.

---

## Архитектура

```
tg-news-plugin/
├── manifest.json
├── CLAUDE.md                         # Этот файл
├── preferences.toml                  # Твои интересы (создаётся при установке)
├── preferences.example.toml          # Шаблон
├── install.sh                        # Установщик
├── install_hook.py                   # Регистратор SessionStart хука
├── requirements.txt
├── skills/
│   ├── tg-news-fetch/SKILL.md        # /tg-news-fetch — получить + оценить + сохранить
│   ├── tg-news-review/SKILL.md       # /tg-news-review — интерактивный просмотр
│   └── tg-news-status/SKILL.md       # /tg-news-status — статистика
├── hooks/
│   └── session_start.py              # Напоминание если >12ч без обновления
└── tools/
    ├── db.py                         # SQLite схема и хелперы
    ├── save_messages.py              # stdin JSON → DB
    ├── get_pending.py                # Получить ожидающие просмотра
    ├── mark_shown.py                 # Отметить как прочитанное
    ├── status.py                     # Сводная статистика
    └── check_schedule.py             # Проверить, пора ли обновлять
```

## Поток данных

```
/tg-news-fetch:
  browse_messages (telerag MCP) → Claude оценивает по preferences.toml
  → save_messages.py → SQLite (tg_news.db)

/tg-news-review:
  get_pending.py → Claude показывает список → mark_shown.py

/tg-news-status:
  status.py → сводка

SessionStart hook:
  check_schedule.py → если >12ч → напоминание /tg-news-fetch в контексте
```

## Credential isolation

Credentials Telegram (api_id, api_hash, session) хранятся в конфиге telerag-сервера
и **никогда не попадают в контекст Claude**. Claude взаимодействует с Telegram
только через MCP-инструменты telerag.

---

## Установка шаг за шагом

### Шаг 1 — Настройка telerag MCP сервера

telerag-publish — это отдельный MCP HTTP-сервер, который предоставляет доступ
к Telegram-чатам. Плагин работает только при запущенном telerag.

#### 1.1. Получи Telegram API credentials

1. Открой https://my.telegram.org/apps
2. Создай приложение (или используй существующее)
3. Запиши `api_id` и `api_hash`

#### 1.2. Сгенерируй сессионную строку

В директории telerag-publish:
```bash
cd /path/to/telerag-publish
uv run python -c "
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
import asyncio

api_id = int(input('api_id: '))
api_hash = input('api_hash: ')

async def gen():
    async with TelegramClient(StringSession(), api_id, api_hash) as client:
        print('Session string:', client.session.save())

asyncio.run(gen())
"
```
Следуй инструкциям — введи номер телефона и код из Telegram.
Скопируй сессионную строку.

Либо используй готовый скрипт из telegram-mcp-main:
```bash
cd /path/to/telegram-mcp-main
uv run session_string_generator.py
```

#### 1.3. Настрой .env для telerag

В директории telerag-publish:
```bash
cp .env.example .env
```

Заполни `.env`:
```
TG_API_ID=12345678
TG_API_HASH=abcdef1234567890abcdef1234567890
TG_SESSION_STRING=1BVtsOK...длинная строка...
```

#### 1.4. Настрой config.toml — укажи свои группы

В директории telerag-publish:
```bash
cp config.example.toml config.toml
```

Отредактируй `config.toml`. Для каждой новостной группы добавь блок:
```toml
[[telegram.chats]]
name = "ai-news"          # Любое имя (используется в плагине как идентификатор)
id = -1001234567890       # Chat ID группы (см. ниже как получить)
type = "channel"          # channel / supergroup / private

[[telegram.chats]]
name = "rust-news"
id = -1009876543210
type = "channel"

[server]
host = "localhost"
port = 8000
cache_ttl = 300
```

**Как узнать Chat ID группы:**
Добавь бота @userinfobot или @username_to_id_bot в группу,
либо используй telegram-mcp-main: "send 'test' to @groupusername, then get_chats to see id".

#### 1.5. Запусти telerag сервер

```bash
cd /path/to/telerag-publish
source .env  # или используй direnv
uv run tg-knowledge
```

Сервер запустится на `http://localhost:8000`.

Для автозапуска на macOS создай LaunchAgent:
```bash
# ~/Library/LaunchAgents/com.telerag.plist
cat > ~/Library/LaunchAgents/com.telerag.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.telerag</string>
  <key>ProgramArguments</key>
  <array>
    <string>/path/to/telerag-publish/.venv/bin/python</string>
    <string>-m</string>
    <string>tg_knowledge.server</string>
  </array>
  <key>WorkingDirectory</key>
  <string>/path/to/telerag-publish</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>TG_API_ID</key><string>12345678</string>
    <key>TG_API_HASH</key><string>abcdef...</string>
    <key>TG_SESSION_STRING</key><string>1BVtsOK...</string>
    <key>TG_KNOWLEDGE_CONFIG</key><string>/path/to/telerag-publish/config.toml</string>
  </dict>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>/tmp/telerag.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/telerag.err</string>
</dict>
</plist>
EOF
launchctl load ~/Library/LaunchAgents/com.telerag.plist
```

#### 1.6. Подключи telerag к Claude Code как MCP сервер

Отредактируй `~/.claude/claude_desktop_config.json` (или создай если нет):
```json
{
  "mcpServers": {
    "telerag": {
      "type": "http",
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

Перезапусти Claude Code. Проверь что MCP доступен: введи `/telerag` или попроси
"call list_chats via telerag".

---

### Шаг 2 — Установка плагина

```bash
cd /path/to/tg-news-plugin
bash install.sh
```

Установщик:
1. Создаёт `.venv` и ставит зависимости
2. Копирует `preferences.example.toml` → `preferences.toml`
3. Устанавливает скиллы в `~/.claude/skills/`
4. Регистрирует SessionStart хук в `~/.claude/settings.json`

### Шаг 3 — Настрой предпочтения

Отредактируй `preferences.toml` в директории плагина:
```toml
[interests]
topics = [
  "AI и машинное обучение",
  "Rust, Go, системное программирование",
  "open source инструменты",
]

[scoring]
description = """
10 — именно то, что ищу
7–9 — интересно
4–6 — умеренный интерес
1–3 — не интересно
"""
min_score = 7      # Сохранять только посты с оценкой >= 7

[fetch]
hours_back = 24    # Глубина при первом запуске
```

### Шаг 4 — Перезапусти Claude Code

SessionStart хук загружается только при старте. Перезапусти Claude Code.

---

## Использование

### `/tg-news-fetch`
Получает новые посты из всех настроенных групп, оценивает по твоим интересам
и сохраняет релевантные в локальную БД.

```
/tg-news-fetch
→ Fetched 87 messages from 3 chats
→ Passed score filter (≥7): 12
→ Saved to DB: 12 new, 0 updated
```

### `/tg-news-review`
Интерактивный просмотр накопившихся новостей. Показывает список с оценками,
позволяет отметить прочитанными.

```
/tg-news-review
→ [1] score=9 | ai-news | 2026-04-29 10:00
      GPT-5 released with 1M context window...
      https://openai.com/...

→ [2] score=8 | rust-news | 2026-04-29 09:15
      Rust 2.0 stabilized async traits...
```

### `/tg-news-status`
Статистика пайплайна.

```
/tg-news-status
→ Total: 42 | Pending: 11 | Shown: 31
→ Last fetch: 3.2h ago
```

---

## Статусы сообщений

```
fetched → scored → pending_notify → shown
```

Хранится в SQLite (`tools/tg_news.db`, не коммитить).

## Скорость и лимиты

- telerag по умолчанию возвращает до 100 сообщений за запрос
- При rate_limit ошибке telerag — подожди указанное время и повтори
- Рекомендуемая частота запуска: каждые 12–24 часа
