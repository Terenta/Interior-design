# Безопасный общий доступ к твоему MiniMax API ключу через свой VDS

## Почему НЕЛЬЗЯ вшивать `MINIMAX_API_KEY` в скилл
Если передать дизайнеру или коллеге твой прямой ключ `sk-api-...`:
1. Он может потратить весь баланс на любые модели MiniMax (LLM, голос, сторонние видео).
2. При утечке или увольнении одного человека придётся менять ключ всем остальным.
3. Невозможно поставить персональный лимит в долларах и видеть, кто сколько потратил.

---

## Рекомендуемая архитектура: лёгкий Proxy-шлюз на твоём VDS

Готовый код сервера лежит прямо в папке [vds_proxy/](../vds_proxy/).

```text
[Ноутбук дизайнера + скилл]
   INTERIOR_PROXY_URL = https://video-api.yourdomain.ru
   INTERIOR_USER_TOKEN = dsgn_anna_8f3k...   (только её токен с лимитом $15)
            │
            │  HTTPS (тот же API-формат /v2/video_generation, до 70 МБ)
            ▼
[Твой VDS (Docker: Caddy HTTPS + FastAPI Proxy + SQLite)]
   • Проверяет токен дизайнера и статус (active / revoked)
   • Проверяет whitelist модели (только MiniMax-H3, никаких LLM/TTS!)
   • Считает прогноз цены и проверяет остаток лимита дизайнера в SQLite
   • Ограничивает параллельные задачи (напр. макс. 2 одновременно)
   • Подставляет реальный MINIMAX_API_KEY (хранится ТОЛЬКО в .env на VDS!)
   • Логирует фактическое списание по usage после status=succeeded
   • Опционально шлёт тебе уведомление в Telegram о каждой генерации
            │
            ▼
[https://api.minimax.io/v2/video_generation]
```

### Сравнение вариантов размещения ключа

| Вариант | Плюсы | Минусы | Вердикт |
| :--- | :--- | :--- | :--- |
| **1. Свой VDS + наш FastAPI-прокси (Docker)** | Полный контроль, 50 МБ RAM, держит 70 МБ видео-запросы, точный биллинг MiniMax-H3 до цента, лимиты по людям, Telegram-алерты, обходит любые сетевые ограничения | Нужен минимальный VDS (~300–500 ₽/мес, 1 vCPU / 1 ГБ RAM) и домен (или IP + TLS) | **Лучший вариант** |
| **2. Cloudflare Workers** | Бесплатный тариф | Жёсткий лимит тела запроса/памяти Worker'а не любит `20–30 МБ` Base64 видео без прикрутки R2-бакета | Неудобно для V2V |
| **3. LiteLLM / OpenRouter / Nginx Basic Auth** | Быстрый старт | LiteLLM не умеет точно считать видео-биллинг `/v2/video_generation` (входные секунды + 5 бесплатных фото + асинхронный `usage` при polling) | Нет точных лимитов |

---

## Пошаговый деплой на твой VDS (5 минут)

### Шаг 1. Подготовь VDS
Подойдёт любой Ubuntu 22.04/24.04 VDS (1 vCPU, 1 GB RAM, 10 GB SSD — желательно вне РФ, например Нидерланды/Финляндия/Германия, чтобы до `api.minimax.io` был минимальный пинг).
Установи Docker и Docker Compose:
```bash
curl -fsSL https://get.docker.com | sh
```

### Шаг 2. Скопируй папку `vds_proxy/` на VDS
```bash
scp -r vds_proxy root@<IP_ТВОЕГО_VDS>:/opt/minimax-proxy
ssh root@<IP_ТВОЕГО_VDS>
cd /opt/minimax-proxy
```

### Шаг 3. Настрой `.env` и домен
```bash
cp .env.example .env
nano .env
```
Заполни внутри `.env`:
```env
MINIMAX_API_KEY=sk-api-ТВОЙ_РЕАЛЬНЫЙ_КЛЮЧ
ALLOWED_MODELS=MiniMax-H3,MiniMax-H3-Highspeed,MiniMax-H3-Lite
MAX_CONCURRENT_PER_USER=2
# Опционально — уведомления о расходах тебе в Telegram:
TG_BOT_TOKEN=
TG_ADMIN_CHAT_ID=
```
Защити файл прав доступа:
```bash
chmod 600 .env
```
В файле `Caddyfile` замени `video-api.yourdomain.ru` на свой домен (с А-записью на IP VDS) — **Caddy сам автоматически получит бесплатный Let's Encrypt HTTPS-сертификат**.
*(Если домена пока нет — можно временно слушать `:8080` по IP или через бесплатный поддомен `sslip.io`, например `<IP>.sslip.io` — Caddy выдаст валидный HTTPS-сертификат даже на `sslip.io`!)*

### Шаг 4. Запусти сервис
```bash
docker compose up -d --build
docker compose logs -f
```
Проверка живости:
```bash
curl https://video-api.yourdomain.ru/health
```

---

## Управление пользователями и лимитами (прямо на VDS)

Все команды работают через встроенный CLI `manage_users.py` внутри контейнера:

```bash
# 1. Выдать доступ дизайнеру Анне с лимитом $15.00 (~5–6 видео в 2K)
docker compose exec proxy python manage_users.py add-user --name "Anna" --budget 15.0

# 2. Посмотреть всех пользователей, остатки и потраченные суммы
docker compose exec proxy python manage_users.py list-users

# 3. Пополнить лимит Анне до $30.00
docker compose exec proxy python manage_users.py set-budget --name "Anna" --budget 30.0

# 4. Мгновенно заблокировать (отозвать) токен сотрудника
docker compose exec proxy python manage_users.py revoke-user --name "Anna"

# 5. Посмотреть журнал всех генераций и реальных списаний
docker compose exec proxy python manage_users.py usage-report
```

---

## Как подключается дизайнер со своей машины

Дизайнер ставит этот скилл (`interior-design-pipeline`) и добавляет 2 переменные окружения (или сохраняет их в локальный файл `proxy_credentials.json`, который указан в `.gitignore`):

```powershell
# Windows PowerShell (постоянно для текущего пользователя)
[Environment]::SetEnvironmentVariable("INTERIOR_PROXY_URL", "https://video-api.yourdomain.ru", "User")
[Environment]::SetEnvironmentVariable("INTERIOR_USER_TOKEN", "dsgn_anna_...", "User")
```

Скрипт `scripts/run_minimax_h3_2k.py` автоматически увидит эти переменные, проверит остаток лимита дизайнера через `GET /me/balance` во время `--dry-run`, и отправит 2K-генерацию через твой VDS!
