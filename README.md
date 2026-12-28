# Interior Design Pipeline — AI-скилл для дизайнеров интерьера

Ультимативный пошаговый скилл-пайплайн для **Antigravity**, **Claude Code**, **Codex**, **Cursor** и **ChatGPT**, который превращает сырую папку исходников дизайнера интерьера в полный коммерческий клиентский пакет:

1. **Этап 0 · Аудит и точный бриф-допрос** — разбор `2D план.pdf`, `3D ракурсов`, `ВЕДОМОСТЬ.pdf` (с извлечением миниатюр) и гигантских `Коллаж.png` (до 200+ МБ), выявление всех конфликтов между файлами и фиксация единой *Master Architectural Bible*.
2. **Этап 1 · Фотореалистичные визуализации (15 кадров)** — волновая генерация с жёсткой консистентностью материалов и итеративными правками: **4 дневных общих → 3 вечерних (pixel-aligned) → 3 редакционных макро → 3D-план сверху + 4 ортогональные развёртки стен**. Работает и в **Antigravity**, и в **ChatGPT**.
3. **Этап 2 · Минималистичный PDF-бук в стиле Architectural Digest** — автоматический мастеринг 15 фото в `2560×1440` + сборка 10-страничного альбомного `16:9` дизайн-бука (тёплый бежевый фон `#F9F8F5`, тёмные галерейные развороты вечернего света `#1A1C20`, ведомость комплектации с фото и итогом).
4. **Этап 3 · Подробная PBR-сцена Blender + плавный `60 fps` видео-референс** — точная 3D-сцена с реальными текстурами и обрезанными постерами (убирает «прогрузку» объектов в ИИ-видео), плавная аналитическая дуга Безье `10с @ 60 fps` без рывков.
5. **Этап 4 · Два пакета для видеопродакшна**:
   - **Пакет 1 (ручная загрузка):** готовый референс + 6 согласованных фото + промпты для **Higgsfield / Kling O1 / Hailuo Web / Google Flow**.
   - **Пакет 2 (MiniMax-H3 `2K` API):** автоматический `--dry-run` с прогнозом стоимости (`$2.64` за `2K 10с`), рендер в нативном `2560×1440` через личный ключ или **командный VDS-прокси**, + бесплатное локальное сглаживание `2K 24fps → 2K 60fps` (bidirectional DIS optical flow).

---

## Быстрая установка (1 команда)

### Вариант 1 · Windows (PowerShell) — рекомендуемый
Устанавливает скилл в `%USERPROFILE%\.agents\skills\interior-design-pipeline` (подхватывается автоматически в Antigravity / Claude Code / Codex), при желании ставит Python-зависимости и настраивает подключение к командному VDS-прокси:

```powershell
irm https://raw.githubusercontent.com/Terenta/Interior-design/main/install.ps1 | iex
```

### Вариант 2 · macOS / Linux (Bash)
```bash
curl -fsSL https://raw.githubusercontent.com/Terenta/Interior-design/main/install.sh | bash
```

### Вариант 3 · Через `skills` CLI (Node.js)
```bash
npx skills add https://github.com/Terenta/Interior-design
```

### Вариант 4 · Только для ChatGPT (без терминала и установки)
Открой файл [chatgpt/CHATGPT_SYSTEM_PROMPT.md](./chatgpt/CHATGPT_SYSTEM_PROMPT.md), скопируй текст в **Instructions** своего **ChatGPT Project** или **Custom GPT** и прикрепи файлы исходной папки проекта.

---

## Подключение к командному VDS-прокси (без передачи MiniMax API ключа)

Чтобы дизайнеры в команде могли генерировать `MiniMax-H3 2K` видео за счёт общего баланса с персональными лимитами в USD и без доступа к исходному `MINIMAX_API_KEY`:

1. **Администратор** разворачивает готовый Docker-сервис из [`skills/interior-design-pipeline/vds_proxy/`](./skills/interior-design-pipeline/vds_proxy/) на своём VDS (подробный гайд: [`04_vds_proxy_setup_guide.md`](./skills/interior-design-pipeline/references/04_vds_proxy_setup_guide.md)) и создаёт токен сотруднику:
   ```bash
   docker compose exec proxy python manage_users.py add-user --name "Anna" --budget 15.0
   ```
2. **Дизайнер** запускает установщик (`install.ps1` / `install.sh`) и вводит выданные администратором `INTERIOR_PROXY_URL` и `INTERIOR_USER_TOKEN` (либо задаёт их вручную):
   ```powershell
   [Environment]::SetEnvironmentVariable("INTERIOR_PROXY_URL", "https://video-api.yourdomain.ru", "User")
   [Environment]::SetEnvironmentVariable("INTERIOR_USER_TOKEN", "dsgn_anna_...", "User")
   ```
3. При каждом `--dry-run` скрипт автоматически показывает дизайнеру прогноз стоимости ролика и остаток его лимита через `GET /me/balance`.

*(Для личного использования без прокси достаточно задать переменную `MINIMAX_API_KEY`.)*

---

## Зависимости на рабочей машине (для этапов 0, 2, 3, 4)

- **Python 3.10+**: `pip install -r requirements.txt` (`pillow`, `pymupdf`, `opencv-python`, `numpy`)
- **FFmpeg** в `PATH` — для сборки MP4 и локального `60 fps` сглаживания
- **Blender 4.5 LTS+** — для этапа 3 (PBR-сцена и `60 fps` видео-референс)

---

## Структура репозитория

```text
├── install.ps1                                  # Установщик Windows (1 команда)
├── install.sh                                   # Установщик macOS / Linux (1 команда)
├── requirements.txt                             # Python-зависимости для локальных скриптов
├── chatgpt/
│   └── CHATGPT_SYSTEM_PROMPT.md                 # Автономный промпт для ChatGPT Projects / GPTs
└── skills/
    └── interior-design-pipeline/
        ├── SKILL.md                             # Главный регламент пайплайна (Этапы 0–4)
        ├── references/                          # Промпт-библиотека, гайды H3 2K и VDS-прокси
        ├── scripts/                             # Скрипты аудита, PDF-бука, Blender 60fps, H3 API, 60fps smooth
        ├── examples/                            # Примеры JSON-конфигов бука и видео-задачи
        └── vds_proxy/                           # Готовый FastAPI + Docker + Caddy прокси для команды
```

## Лицензия

MIT — см. [LICENSE](./LICENSE).
