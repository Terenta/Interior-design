# Interior Design Ecosystem — AI-скиллы для дизайнеров интерьера

Полная экосистема из **двух взаимосвязанных AI-скиллов** для **Antigravity**, **Claude Code**, **Codex**, **Cursor** и **ChatGPT**, которая позволяет на **любом чистом компьютере** за считанные минуты автономно развернуть всю архитектуру (Blender 4.5 LTS, FFmpeg, Python, GPU OptiX/CUDA/Metal, Intel OIDN 2.3+, прокси) и превращать сырые исходники дизайнера в коммерческий клиентский пакет:

---

## Два скилла в одном репозитории

### 1. `interior-workspace-setup` — Автономное развёртывание экосистемы на новом ПК
Установи скилл на новом компьютере и просто напиши агенту: **«Разверни рабочую среду для дизайна интерьеров»**. Агент сам:
- проверит CPU, RAM, commit-лимит Windows, все видеокарты (RTX OptiX / GTX CUDA / Apple Metal / CPU) и свободное место на дисках (выберет самый свободный диск, не забивая `C:`);
- автоматически скачает и разместит **Blender 4.5 LTS** (portable-сборка без прав администратора!), **FFmpeg** и изолированное Python-окружение (`venv` с `pillow`, `pymupdf`, `opencv-python`, `numpy`, `requests`), проверив реальный запуск всех программ;
- создаст структуру папок (`01_Projects/`, `02_Blender_Renders/`, `03_Client_Exports/`, `tmp/`) и UTF-8 конфиг без BOM `~/.agents/interior_workspace_config.json`;
- при желании подключит командный **VDS-прокси MiniMax-H3** (ввод токена скрыт, сам токен сохраняется только в пользовательской среде и не пишется открытым текстом в JSON);
- прогонит строгий **сквозной production smoke-test** (оба скилла → `generate_pbr_textures.py` → серия кадров Blender Cycles + Intel OIDN 2.3+ → потоковое `60 fps` с проверкой ровно `60` кадров в `ffprobe` → клиентский PDF с `--strict-bom` → безопасный dry-run экспорт Видео-дизайн-бука).

### 2. `interior-design-pipeline` — 4-этапный производственный конвейер

1. **Этап 1 · Генерация фотореалистичных изображений**
   - Глубокий аудит исходников (`2D план.pdf`, `3D вайрфреймы`, `Коллаж.png` до 200+ МБ, `ВЕДОМОСТЬ.pdf` с извлечением миниатюр) и жёсткое конфликт-интервью → единая *Master Architectural Bible*.
   - Волновая генерация **15 согласованных ракурсов** (4 дневных → 3 вечерних pixel-aligned → 3 макро-детали → 3D-план сверху + 4 развёртки стен) в **Antigravity** и/или **ChatGPT** с паузой на правки и одобрение «ок».
2. **Этап 2 · Клиентский PDF Дизайн-бук**
   - Автоматический мастеринг 15 фото в `2560×1440` + вёрстка 10-страничного альбомного `16:9` дизайн-бука в эстетике **Architectural Digest** (тёплая бежевая бумага `#F9F8F5`, тёмные галерейные развороты вечернего света `#1A1C20`, ведомость комплектации с миниатюрами и итогом) + визуальный QA страниц.
3. **Этап 3 · Полная 3D-сцена и пролёт в Blender 4.5+ *(обязательный пред-этап перед видео — 2 режима!)***
   - Агент собирает точную 1:20 3D-сцену помещения по обмерному плану и материалам Этапа 1 + генерирует 11 наборов PBR-текстур (`2048px` для главных поверхностей, `1024px`/`512px` для вторичных карт и сетки), а `render_blender_walkthrough.py` управляет камерой, светом, `--device auto|gpu|cpu`, кэшем кадров и рендером.
   - **Режим 3A · Схематичный / Быстрый PBR (`--mode schematic`, EEVEE Next `1080p @ 60 fps`, 1–2 мин даже на ноутбуке без GPU):** идеальный гладкий видео-референс без «глины» для подачи в нейросетевые видео-модели.
   - **Режим 3B · Фотореалистичный ArchViz Cinema (`--mode photoreal`, Cycles OptiX/CUDA `2K 2560×1440 @ 24fps → 60fps`, `$0.00`):** уровень Corona/V-Ray (контактный AO, архитектурное тонкое стекло, велюр с ворсом Fresnel, перфорированная сетка кресел, 2700K LED-подсветка ниш, тайловый Intel OIDN 2.3+, AgX + Fog Glow) — **позволяет полностью заменить платную ИИ-генерацию видео** с 100% верностью архитектуре!
4. **Этап 4 · Дизайн-бук для генерации видео и запуск генерации с одобрения пользователя**
   - Собирает **Видео-дизайн-бук (`VIDEO_PRODUCTION_BOOK.md` + `01_Manual_Upload_Pack/`)** с раскадровкой, согласованными фото и готовыми промптами для **Higgsfield / Kling O1 / Hailuo Web / Google Flow**.
   - При выборе облачного ИИ-рендера запускает **MiniMax-H3 `2K`** (напрямую или через командный VDS-прокси) **строго после безопасного превью (режим по умолчанию!), показа полного промпта и цены (`$2.64`) и явного запуска с `--execute --confirm-max-usd`**, затем бесплатно потоково сглаживает в ровно **`600` кадров `2K @ 60 fps` (`10.000 с`)**.

---

## Быстрая установка на новом компьютере (1 команда)

### Windows (PowerShell) — ставит оба скилла + предлагает сразу развернуть Blender, FFmpeg и Python
```powershell
irm https://raw.githubusercontent.com/Terenta/Interior-design/main/install.ps1 | iex
```

### macOS / Linux (Bash)
```bash
curl -fsSL https://raw.githubusercontent.com/Terenta/Interior-design/main/install.sh | bash
```

### Через `skills` CLI (Node.js — Antigravity / Claude Code / Codex / Cursor)
```bash
npx skills add https://github.com/Terenta/Interior-design
```
После установки просто скажи агенту в чате:
> **`Разверни всю рабочую среду для дизайна интерьеров`** *(запустит `interior-workspace-setup`, сам скачает Blender 4.5 LTS, FFmpeg, настроит GPU и прогонит smoke-test)*

### Только для ChatGPT (без терминала и установки)
Скопируй содержимое [chatgpt/CHATGPT_SYSTEM_PROMPT.md](./chatgpt/CHATGPT_SYSTEM_PROMPT.md) в **Instructions** своего **ChatGPT Project** или **Custom GPT** и прикрепи папку исходников.

---

## Сравнение видео-движков и ориентир по видеокартам (10с 2K-пролёт)

| Движок / Видеокарта | Стоимость | Время (10с 2K) | Точность архитектуры | Плавность (60fps MAD) |
| :--- | :---: | :---: | :---: | :---: |
| **Blender Cycles 2K · `RTX 4090` (OptiX)** | **`$0.00`** | ~13–15 мин | **100%** (0 галлюцинаций) | **4.81** *(эталон)* |
| **Blender Cycles 2K · `RTX 4070 Super` (OptiX)** | **`$0.00`** | ~26–28 мин | **100%** | **4.81** |
| **Blender Cycles 2K · `RTX 4060 Ti` (OptiX)** | **`$0.00`** | ~42–46 мин | **100%** | **4.81** |
| **Blender Cycles 2K · `2× GTX 1080 Ti` (CUDA + Tiled OIDN)** | **`$0.00`** | ~74 мин *(замер)* | **100%** | **4.81** |
| **Blender 3A (EEVEE 2 мин) → MiniMax-H3 `2K` API** | **`$2.64`** | ~14 мин (облако) | Очень высокая | 6.96 |

---

## Командный доступ к MiniMax-H3 API через VDS-прокси (без передачи сырого ключа)

1. **Администратор** разворачивает Docker-сервис из [`skills/interior-design-pipeline/vds_proxy/`](./skills/interior-design-pipeline/vds_proxy/) на своём VDS (подробный гайд: [`04_vds_proxy_setup_guide.md`](./skills/interior-design-pipeline/references/04_vds_proxy_setup_guide.md)) и выдаёт сотруднику токен с персональным лимитом:
   ```bash
   docker compose exec proxy python manage_users.py add-user --name "Anna" --budget 25.0
   ```
2. **Сотрудник** на новом ПК вводит выданные `INTERIOR_PROXY_URL` и `INTERIOR_USER_TOKEN` во время установки (либо передаёт их агенту в `interior-workspace-setup`). Сырой `MINIMAX_API_KEY` никогда не покидает сервер администратора.

---

## Структура репозитория

```text
├── install.ps1                                        # 1-командный установщик Windows (оба скилла + авторазвёртывание)
├── install.sh                                         # 1-командный установщик macOS / Linux
├── requirements.txt                                   # Python-зависимости (pillow, pymupdf, opencv-python, numpy, requests)
├── chatgpt/
│   └── CHATGPT_SYSTEM_PROMPT.md                       # Мастер-промпт для ChatGPT Projects / GPTs
└── skills/
    ├── interior-workspace-setup/                      # СКИЛЛ #2: Автономное развёртывание экосистемы на новом ПК
    │   ├── SKILL.md                                   # Пошаговый регламент агента-инсталлятора
    │   ├── references/
    │   │   └── 01_hardware_and_troubleshooting.md     # Таблица GPU, защита диска C:, обход commit-лимита & OIDN
    │   └── scripts/
    │       ├── check_environment.py                   # Zero-dependency аудит ПК, GPU, VRAM, дисков и софта
    │       ├── install_ecosystem.ps1                  # Авто-установка Blender 4.5 LTS + FFmpeg + Python + конфиг (Win)
    │       ├── install_ecosystem.sh                   # Авто-установка Blender 4.5 LTS + FFmpeg + Python + конфиг (Mac/Linux)
    │       └── smoke_test_ecosystem.py                # 4-этапный реальный end-to-end smoke-test системы
    └── interior-design-pipeline/                      # СКИЛЛ #1: 4-этапный производственный конвейер дизайнера
        ├── SKILL.md                                   # Главный регламент (Этапы 1–4 + Dual-Mode Blender)
        ├── references/                                # Промпты, ChatGPT, H3 2K, VDS-прокси, Blender Cycles ArchViz Bible
        ├── scripts/                                   # Аудит, PDF-бук, 2K PBR-генератор, Tiled OIDN, Dual-Mode Blender, H3 API, 60fps DIS
        ├── examples/                                  # Примеры JSON-конфигов (бук, видео, камера, PBR-палитра)
        └── vds_proxy/                                 # Готовый FastAPI + Docker + Caddy командный прокси
```

## Лицензия

MIT — см. [LICENSE](./LICENSE).
