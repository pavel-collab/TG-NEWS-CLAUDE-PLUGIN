# tg-news-plugin

Claude Code плагин для чтения технических новостей из Telegram-групп.
Claude забирает посты из настроенных каналов, оценивает каждый по твоим интересам (1–10) и сохраняет только релевантные.

## Как это работает

```
Telegram-группы
      │
      ▼ (telerag MCP сервер)
 list_chats / browse_messages
      │
      ▼ (Claude Code)
 Оценка по preferences.toml (1–10)
 Фильтр: score < min_score → отброс
      │
      ▼
 SQLite (tg_news.db)
      │
      ▼
 /tg-news-review — просмотр списком
```

**Credential isolation:** API-ключи и сессия Telegram хранятся в конфиге telerag-сервера и никогда не попадают в контекст Claude.

---

## Требования

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (пакетный менеджер)
- Аккаунт Telegram с доступом к нужным группам
- [telerag-publish](../telerag-publish/) — MCP HTTP-сервер (входит в этот репо)
- Claude Code

---

## Часть 1 — Настройка telerag MCP сервера

telerag-publish — отдельный процесс, который предоставляет Claude инструменты для чтения Telegram. Плагин работает только при запущенном telerag.

### 1.1. Получи Telegram API credentials

1. Открой [my.telegram.org/apps](https://my.telegram.org/apps)
2. Создай приложение (Name и Platform — любые)
3. Запиши `App api_id` и `App api_hash`

напрямую через telerag-publish:
```bash
cd /path/to/telerag-publish
uv run reauth.py
```

Следуй инструкциям: введи номер телефона (+7...) и код из Telegram.
Скопируй и сохрани сессионную строку — она понадобится на шаге 1.3.

### 1.3. Заполни .env

```bash
cd /path/to/telerag-publish
cp .env.example .env
```

Открой `.env` и заполни:
```env
TG_API_ID=12345678
TG_API_HASH=abcdef1234567890abcdef1234567890
TG_SESSION_STRING=1BVtsOKIBj...длинная строка...
```

### 1.4. Укажи свои Telegram-группы в config.toml

```bash
cp config.example.toml config.toml
```

Отредактируй `config.toml` — добавь блок для каждого канала/группы:

```toml
[[telegram.chats]]
name = "ai-news"          # Произвольное имя — используется в плагине как идентификатор
id = -1001234567890       # Chat ID (как получить — см. ниже)
type = "channel"          # channel / supergroup / private

[[telegram.chats]]
name = "rust-lang"
id = -1009876543210
type = "channel"

[[telegram.chats]]
name = "devops-daily"
id = -1001122334455
type = "supergroup"

[server]
host = "localhost"
port = 8000
cache_ttl = 300
```

**Как узнать Chat ID группы:**

- Бот [@username_to_id_bot](https://t.me/username_to_id_bot) — перешли ему сообщение из нужного чата
- Бот [@userinfobot](https://t.me/userinfobot) — добавь в группу и напиши `/start`
- Через telegram-mcp-main: попроси Claude "get_chats and show me the ID of @channelname"

### 1.5. Запусти telerag сервер

```bash
cd /path/to/telerag-publish
uv run tg-knowledge
```

При успехе увидишь:
```
Telegram client ready — starting MCP server
INFO:     Uvicorn running on http://localhost:8000
```

**Автозапуск на macOS (LaunchAgent):**

```bash
cat > ~/Library/LaunchAgents/com.telerag.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.telerag</string>
  <key>ProgramArguments</key>
  <array>
    <string>/path/to/telerag-publish/.venv/bin/python</string>
    <string>-m</string>
    <string>tg_knowledge.server</string>
  </array>
  <key>WorkingDirectory</key><string>/path/to/telerag-publish</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>TG_API_ID</key><string>12345678</string>
    <key>TG_API_HASH</key><string>abcdef...</string>
    <key>TG_SESSION_STRING</key><string>1BVtsOK...</string>
    <key>TG_KNOWLEDGE_CONFIG</key><string>/path/to/telerag-publish/config.toml</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>/tmp/telerag.log</string>
  <key>StandardErrorPath</key><string>/tmp/telerag.err</string>
</dict>
</plist>
EOF

launchctl load ~/Library/LaunchAgents/com.telerag.plist
```

Проверить статус: `launchctl list | grep telerag`
Логи: `tail -f /tmp/telerag.log`

### 1.6. Подключи telerag к Claude Code как MCP сервер


Добавляем mcp сервер с помощью команды
```
claude mcp add --transport http telerag http://localhost:8000/mcp --scope user
```

Заходим в claude и проверяем mcp сервер с помощью команды `/mcp`

Перезапусти Claude Code. Проверь что MCP подключён:

```
Ты: "call list_chats via telerag"
Claude: [вызывает list_chats и показывает настроенные чаты]
```

Если Claude говорит что инструмент недоступен — убедись что telerag запущен и перезапусти Claude Code.

---

## Часть 2 — Установка плагина

### 2.1. Запусти установщик

```bash
cd /path/to/tg-news-plugin
bash install.sh
```

Установщик выполняет четыре шага:
1. Создаёт `.venv` и устанавливает Python-зависимости
2. Копирует `preferences.example.toml` → `preferences.toml`
3. Устанавливает скиллы (`/tg-news-fetch`, `/tg-news-review`, `/tg-news-status`) в `~/.claude/skills/`
4. Регистрирует SessionStart хук в `~/.claude/settings.json`

### 2.2. Настрой свои предпочтения

Отредактируй `preferences.toml` в директории плагина:

```toml
[interests]
topics = [
  "AI и машинное обучение",
  "LLM, языковые модели, GPT, Claude",
  "Rust, системное программирование",
  "open source проекты и библиотеки",
  "Python, инструменты разработки",
]

[scoring]
description = """
10 — именно то, что ищу: новый значимый инструмент/релиз/исследование
7–9 — интересно: важные технические обновления, крупные релизы
4–6 — умеренный интерес: смежные темы
1–3 — не интересно: реклама, оффтопик, пустые обсуждения
"""
min_score = 6      # Сохранять только посты с оценкой >= 6

[fetch]
hours_back = 24
```

Чем конкретнее `topics` — тем точнее фильтрация. Можно указывать названия технологий, языков, компаний, типы контента.

### 2.3. Перезапусти Claude Code

SessionStart хук загружается при старте. После перезапуска плагин активен.

---

## Часть 3 — Использование

### `/tg-news-fetch` — получить свежие новости

Забирает посты из всех настроенных групп за период с последнего запуска (или за последние 24ч при первом запуске), оценивает каждый и сохраняет релевантные.

```
Ты: /tg-news-fetch

Claude:
  Fetched 87 messages across 3 chats (ai-news, rust-lang, devops-daily)
  Passed score filter (≥6): 14
  Saved to DB: 14 new, 0 updated
```

### `/tg-news-review` — просмотреть накопленные новости

Показывает список непрочитанных постов, отсортированных по оценке. Позволяет отмечать прочитанными.

```
Ты: /tg-news-review

Claude:
  Pending: 14 items

  [1] score=9 | ai-news | 2026-04-29 10:00
      GPT-5 released with 1M context window and native tool use...
      https://openai.com/blog/gpt-5

  [2] score=8 | rust-lang | 2026-04-29 09:15
      Rust 2.0 Edition stabilizes async traits and impl Trait in return position...
      https://blog.rust-lang.org/2026/04/29/rust-2.0.html

  [3] score=7 | devops-daily | 2026-04-29 08:40
      Kubernetes 1.32 drops Docker shim support, adds native sidecar containers...

  Команды: r <номер> — прочитано | r all — все прочитаны | x — выйти
```

**Команды в режиме review:**

| Команда | Действие |
|---|---|
| `r 1` | Отметить пост №1 как прочитанный |
| `r 1 3 5` | Отметить посты 1, 3, 5 |
| `r all` | Отметить все как прочитанные |
| `s 2` | Пропустить пост №2 (оставить в pending) |
| `x` | Выйти без изменений |

### `/tg-news-status` — статистика

```
Ты: /tg-news-status

Claude:
  === tg-news-plugin ===
  Total saved:    42
  Pending review: 11
  Shown/read:     31

  By chat:
    ai-news       18
    rust-lang     15
    devops-daily   9

  Last fetch: 2026-04-29 10:00 (3.2h ago)

  → Run /tg-news-review to read pending items
```

### Автоматическое напоминание

Если прошло больше 12 часов с последнего `/tg-news-fetch`, при старте Claude Code в контекст автоматически добавляется напоминание:

```
[tg-news] Последний импорт был 14.3 ч. назад. В базе 8 ожидают просмотра.
Рекомендую выполнить /tg-news-fetch для обновления новостей.
```

---

## Структура файлов

```
tg-news-plugin/
├── README.md
├── CLAUDE.md                         # Документация для Claude (архитектура, data flow)
├── manifest.json                     # Метаданные плагина
├── preferences.example.toml          # Шаблон предпочтений
├── preferences.toml                  # Твои предпочтения (создаётся при установке, не коммитить)
├── install.sh                        # Установщик
├── install_hook.py                   # Регистрация SessionStart хука
├── requirements.txt
├── skills/
│   ├── tg-news-fetch/SKILL.md
│   ├── tg-news-review/SKILL.md
│   └── tg-news-status/SKILL.md
├── hooks/
│   └── session_start.py
└── tools/
    ├── db.py                         # SQLite: схема, upsert, запросы
    ├── save_messages.py              # stdin JSON → DB
    ├── get_pending.py                # Непрочитанные сообщения
    ├── mark_shown.py                 # Отметить как прочитанное
    ├── status.py                     # Статистика
    └── check_schedule.py             # Время с последнего fetch
```

Данные хранятся в `tools/tg_news.db` (SQLite, не коммитить — в `.gitignore`).

---

## Устранение неполадок

**telerag не подключается / list_chats недоступен**
- Убедись что сервер запущен: `curl http://localhost:8000/mcp`
- Перезапусти Claude Code после изменений в `claude_desktop_config.json`
- Проверь логи: `tail -f /tmp/telerag.log`

**Ошибка авторизации Telegram**
- Сессионная строка устарела — перегенерируй через `reauth.py` или `session_string_generator.py`

**browse_messages возвращает пустой список**
- Проверь правильность chat ID в `config.toml`
- Убедись что аккаунт состоит в группе
- Попробуй расширить диапазон дат в `/tg-news-fetch`

**rate_limited ошибка от telerag**
- Подожди указанное в ответе количество секунд и повтори запрос

**Скиллы не найдены после установки**
- Проверь что `~/.claude/skills/tg-news-fetch/SKILL.md` существует
- Перезапусти Claude Code
