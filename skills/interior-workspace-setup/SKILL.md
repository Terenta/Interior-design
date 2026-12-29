---
name: interior-workspace-setup
description: >-
  Autonomous zero-touch environment & workspace bootstrapper for the Interior
  Design Pipeline on any brand-new Windows, macOS, or Linux computer. Audits
  CPU, RAM, Windows commit headroom, GPUs (RTX OptiX, GTX CUDA, Apple Metal,
  or CPU-only) and disk space across all drives; autonomously downloads,
  installs, and configures Blender 4.5 LTS, FFmpeg, Python dependencies
  (pillow, pymupdf, opencv-python, numpy, requests), and Intel OIDN 2.3+;
  scaffolds the workspace folder architecture on the best drive; optionally
  connects the team MiniMax-H3 VDS Proxy; and runs a real 4-stage end-to-end
  smoke test (PBR -> Blender Cycles + OIDN -> FFmpeg + 60fps DIS -> PDF).
  Use when setting up a new computer, installing Blender & interior design
  tools automatically, configuring GPU rendering, or troubleshooting the
  interior-design-pipeline workspace.
---

# Interior Workspace Setup — Автономное развёртывание экосистемы с нуля

Этот скилл позволяет **за один запуск на совершенно чистом компьютере** (Windows, macOS или Linux) полностью развернуть, настроить и проверить всю производственную экосистему для скилла `interior-design-pipeline` силами агента — без ручного поиска установщиков и правок `PATH`.

> **Принцип работы:** агент сам диагностирует железо и свободное место на дисках, сам скачивает и размещает **Blender 4.5 LTS** (даже без прав администратора через официальный portable-архив на самый свободный диск!), ставит **FFmpeg** и Python-пакеты, настраивает GPU-рендеринг (**OptiX / CUDA / Metal / CPU**), создаёт структуру папок проектов и прогоняет **реальный сквозной smoke-test**.

---

## Состав скилла

- [scripts/check_environment.py](./scripts/check_environment.py) — полный аудит ПК (работает даже на «голом» Python stdlib без единого pip-пакета!): ОС, CPU, RAM, commit-лимит Windows, все GPU + свободная VRAM, свободное место на всех дисках, наличие `blender`, `ffmpeg`, `OpenImageDenoise.dll`, Python-библиотек и прогноз скорости 2K Cycles-рендера.
- [scripts/install_ecosystem.ps1](./scripts/install_ecosystem.ps1) — автономный развёртыватель для **Windows** (Blender 4.5 LTS + FFmpeg + Python-пакеты + User `PATH` + папка экосистемы на диске с наибольшим свободным местом + `~/.agents/interior_workspace_config.json`).
- [scripts/install_ecosystem.sh](./scripts/install_ecosystem.sh) — автономный развёртыватель для **macOS** (Homebrew) и **Linux** (официальный tarball Blender 4.5 LTS + FFmpeg + Python).
- [scripts/smoke_test_ecosystem.py](./scripts/smoke_test_ecosystem.py) — реальный 4-этапный сквозной тест на новом ПК: `PBR-текстура → Blender 4.5 Cycles + OIDN → FFmpeg + 60fps DIS → PDF`.
- [references/01_hardware_and_troubleshooting.md](./references/01_hardware_and_troubleshooting.md) — таблица скорости видеокарт, обход переполненного диска `C:` и commit-лимита Windows.

---

## Пошаговый регламент агента при развёртывании

### Шаг 1. Аудит нового компьютера (ВСЕГДА первый вызов!)
Запусти скрипт аудита (не требует установленных пакетов):
```powershell
python "<SETUP_SKILL_DIR>\scripts\check_environment.py" --json-out "<TMP>\env_audit.json"
```
Изучи вывод:
- Какой диск имеет больше всего свободного места (`recommended_drive`, напр. `D:` если на `C:` меньше 10 ГБ!).
- Какие GPU обнаружены (`RTX` → **OptiX + native GPU OIDN**, `GTX` → **CUDA + 384MB tiled OIDN**, `Apple Silicon` → **Metal**, без GPU → **CPU + EEVEE Next Schematic**).
- Что уже стоит (`blender`, `ffmpeg`, `python` пакеты), а что нужно доустановить.

### Шаг 2. Выбор места размещения и прокси (быстрое согласование с пользователем)
Покажи пользователю краткую сводку аудита (3–4 строки) и уточни только 2 вещи (если пользователь уже сказал «ставь всё сам по умолчанию», сразу переходи к Шагу 3!):
1. Подходит ли рекомендованный диск/папка для установки экосистемы и хранения 2K-рендеров (напр. `D:\InteriorEcosystem` или `C:\InteriorEcosystem`).
2. Нужно ли сейчас подключить командный **VDS-прокси MiniMax-H3** (`INTERIOR_PROXY_URL` + персональный `INTERIOR_USER_TOKEN`) или собственный `MINIMAX_API_KEY` *(можно пропустить и подключить позже — Blender Cycles 2K работает бесплатно и без ключей!)*.

### Шаг 3. Автономная установка всей экосистемы
Запусти профильный скрипт развёртывания:

- **На Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "<SETUP_SKILL_DIR>\scripts\install_ecosystem.ps1" -NonInteractive -InstallRoot "<WORKSPACE_ROOT>"
  ```
  *(При наличии прокси добавь `-ProxyUrl "https://..." -UserToken "dsgn_..."` — токен сохранится только в пользовательских переменных среды и локальном конфиге, никогда не попадёт в git!)*
  Скрипт автоматически:
  1. Найдёт уже установленный **Blender 4.5+** или скачает официальный **Blender 4.5 LTS portable ZIP** с `download.blender.org/release/Blender4.5/` и аккуратно распакует его в `<WORKSPACE_ROOT>\Blender4.5\` (не требует прав администратора!).
  2. Найдёт `ffmpeg`/`ffprobe` или скачает официальный portable-билд `gyan.dev` в `<WORKSPACE_ROOT>\ffmpeg\bin\`.
  3. Пропишет пути в пользовательский `PATH` (`User` scope) и проверит Python 3.10+.
  4. Установит все Python-зависимости (`pillow`, `pymupdf`, `opencv-python`, `numpy`, `requests`).
  5. Развернёт чистую рабочую архитектуру папок:
     - `<WORKSPACE_ROOT>\01_Projects\` — исходные папки проектов от дизайнера
     - `<WORKSPACE_ROOT>\02_Blender_Renders\` — `.blend`-сцены, 2K-кадры и готовые Cycles-пролёты
     - `<WORKSPACE_ROOT>\03_Client_Exports\` — клиентские PDF-буки и видео-паки
     - `<WORKSPACE_ROOT>\tmp\` — временная директория для рендера (`TEMP`/`TMP`)
  6. Сохранит единый файл конфигурации **`~/.agents/interior_workspace_config.json`** со всеми точными путями (`blender_exe`, `ffmpeg_exe`, `oidn_dir`, `workspace_root`, `gpu_backend`, `recommended_blender_mode`).

- **На macOS / Linux (Bash):**
  ```bash
  bash "<SETUP_SKILL_DIR>/scripts/install_ecosystem.sh" --non-interactive --install-root "<WORKSPACE_ROOT>"
  ```

### Шаг 4. Сквозной Smoke-Test (ОБЯЗАТЕЛЬНОЕ ДОКАЗАТЕЛЬСТВО ГОТОВНОСТИ!)
После установки ОБЯЗАТЕЛЬНО запусти реальную 4-этапную проверку работоспособности всей связки:
```powershell
python "<SETUP_SKILL_DIR>\scripts\smoke_test_ecosystem.py"
```
Скрипт реально выполнит и проверит:
1. **Тест 1 (PBR & Pillow/NumPy):** генерация бесшовной текстуры `512×512`.
2. **Тест 2 (Blender 4.5 + Cycles + OIDN):** безголовый запуск Blender, настройка GPU/CPU, рендер тестового освещённого куба в Cycles с реальным денойзингом (`OptiX`/`Metal` или тайловым `OpenImageDenoise.dll` `maxMemoryMB=384`) и AgX.
3. **Тест 3 (FFmpeg + OpenCV DIS 60fps):** сборка тестового H.264 BT.709 MP4 + плавное сглаживание в `60 fps`.
4. **Тест 4 (PyMuPDF PDF Design Book):** сборка тестового 1-страничного альбомного PDF со встроенным рендером и проверка, что файл читается.

### Шаг 5. Итоговый отчёт о готовности системы
Выдай пользователю понятный паспорт готовой рабочей станции:
- Какие инструменты установлены и по каким путям (кликабельные `file:///` ссылки);
- Конфигурация видеокарт и точный **прогноз скорости 10с 2K-пролёта** в режимах **3A (Схематичный EEVEE)** и **3B (Фотореалистичный Cycles 2K)**;
- Статус подключения командного VDS-прокси (если настраивали, с остатком баланса через `/me/balance`);
- Результат всех 4 пунктов smoke-test (`PASS`) и приглашение сразу передать папку первого интерьерного проекта в скилл **`interior-design-pipeline`**.

---

## Правила безопасности при развёртывании

1. **Никогда не требуй права администратора там, где достаточно portable-установки** (Blender 4.5 LTS и FFmpeg на Windows и Linux прекрасно работают из пользовательской папки!).
2. **Никогда не захламляй диск `C:`**, если на нём мало места — всегда размещай Blender, `02_Blender_Renders` и `tmp` на самом свободном диске.
3. **Никогда не печатай полный сырой API-ключ или токен прокси в логи** — маскируй секреты (`dsgn_xxx...xxxx`).
4. **Никогда не трогай и не завершай чужие процессы пользователя на GPU** — Cycles автоматически отфильтрует занятые карты по свободной VRAM.
