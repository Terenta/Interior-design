---
name: interior-design-pipeline
description: >-
  End-to-end 4-stage production pipeline for interior designers: (1) strict
  conflict-audit interviewing + photorealistic multi-angle renders (Day,
  Evening, Details, 3D Plan, 4 Wall Elevations) for Antigravity & ChatGPT,
  (2) luxury Architectural Digest PDF Design Lookbook, (3) exact 1:20 Blender
  4.5+ 3D room architecture & walkthrough in TWO modes — Schematic/Fast PBR
  (EEVEE Next 60fps for AI video V2V reference) OR Photorealistic ArchViz
  Cinema (Cycles OptiX/CUDA 2K + 2K PBR textures + Tiled OIDN 2.3+ + AgX +
  60fps DIS optical flow for $0.00), and (4) Video Design Book (Manual Upload
  Pack for Higgsfield/Kling/Flow) + automated MiniMax-H3 2K API / VDS Team
  Proxy generation strictly after explicit user approval. Use when the user
  shares an interior project folder, asks to visualize a room/apartment, build
  a PDF design book, render a schematic or photoreal Blender 3D walkthrough,
  or produce 2K interior videos.
---

# Interior Design Pipeline — Ультимативный 4-этапный производственный скилл

Полный пошаговый конвейер превращения сырых исходников дизайнера интерьера в
коммерческий клиентский пакет:

1. **Этап 1 · Генерация фотореалистичных изображений** *(аудит исходников + конфликт-интервью → 15 согласованных визуализаций в Antigravity или ChatGPT → одобрение «ок»)*
2. **Этап 2 · Клиентский PDF Дизайн-бук** *(мастеринг 15 фото в `2560×1440` + вёрстка 10-страничного альбомного бука Architectural Digest с ведомостью → визуальный QA и одобрение «ок»)*
3. **Этап 3 · Полная 3D-сцена и пролёт в Blender 4.5+ (важный пред-этап перед видео — 2 режима!)**
   - Считывает **всю точную архитектуру помещения 1:20** (обмерный план, стены, окна, двери, свет, мебель и все правки материалов с Этапа 1).
   - **Режим 3A · Схематичный / Быстрый PBR (`--mode schematic`, EEVEE Next `1080p @ 60fps`, 1–2 мин на любом ноутбуке)** — точная геометрия + реальные текстуры/постеры для подачи в нейросетевую генерацию видео (Higgsfield / Kling / Flow / MiniMax-H3).
   - **Режим 3B · Фотореалистичный ArchViz Cinema (`--mode photoreal`, Cycles OptiX/CUDA `2K 2560×1440 @ 24fps → 60fps`, `$0.00`)** — полноценный фотореалистичный 2K-пролёт уровня Corona/V-Ray (2K PBR, Contact AO, архитектурное стекло, 2700K LED, Intel OIDN 2.3+, AgX + Fog Glow), которым можно **полностью заменять платную ИИ-генерацию видео**!
4. **Этап 4 · Дизайн-бук для генерации видео и запуск генерации с одобрения пользователя**
   - Собирает структурированный **Видео-дизайн-бук (`VIDEO_PRODUCTION_BOOK.md` + `01_Manual_Upload_Pack\`)** с раскадровкой, референсами и готовыми промптами под **Higgsfield / Kling O1 / Hailuo Web / Google Flow**.
   - При выборе облачной ИИ-генерации запускает **MiniMax-H3 `2K`** (напрямую или через командный VDS-прокси) **строго после `--dry-run`, показа стоимости и явного «ок»**, а затем делает бесплатное сглаживание `2K → 60 fps`.

> **Перед стартом на новом ПК:** если на компьютере ещё не развёрнуты Blender 4.5 LTS, FFmpeg, Python-библиотеки или не проверены видеокарты/свободное место на дисках — сначала запусти парный скилл **`interior-workspace-setup`** (он автономно установит и настроит всю экосистему и проведёт smoke-test).

> **Главное правило конвейера:** между каждым из 4 этапов стоит **жёсткий гейт одобрения пользователем («ок»)**. Запрещено молча додумывать конфликтующие детали, молча менять материалы из ведомости или тратить платные API-кредиты без показа всех вводных, промпта, модели и точного прогноза стоимости.

---

## Состав скилла

- **Промпт-система для изображений (Antigravity + универсальная):**
  [references/01_ultimate_image_prompts.md](./references/01_ultimate_image_prompts.md)
- **Автономный мастер-промпт для ChatGPT (copy-paste в Project / GPT):**
  [references/02_chatgpt_standalone_prompt.md](./references/02_chatgpt_standalone_prompt.md)
- **Гайд по Dual-Mode Blender, Видео-дизайн-буку и MiniMax-H3 2K:**
  [references/03_blender_and_minimax_h3_guide.md](./references/03_blender_and_minimax_h3_guide.md)
- **Гайд по развёртыванию командного VDS-прокси для API-ключа:**
  [references/04_vds_proxy_setup_guide.md](./references/04_vds_proxy_setup_guide.md)
- **Библия фотореализма в Blender 4.5+ Cycles (уровень Corona/V-Ray):**
  [references/05_blender_archviz_cycles_bible.md](./references/05_blender_archviz_cycles_bible.md)
- **Скрипты автоматизации:**
  - [scripts/audit_inputs.py](./scripts/audit_inputs.py) — аудит PDF, ведомости с фото и гигантских коллажей *(для `.xlsx` ведомости предварительно экспортируй таблицу в PDF или разбери через `openpyxl`)*
  - [scripts/build_client_lookbook.py](./scripts/build_client_lookbook.py) — мастеринг `2560×1440` фото + бежево-графитовый PDF Дизайн-бук со сверкой суммы ведомости (`--strict-bom`)
  - [scripts/generate_pbr_textures.py](./scripts/generate_pbr_textures.py) — генератор 11 наборов PBR-текстур (`2048px` для главных поверхностей: паркет, дуб, велюр, покрывало, плед, шторы; `1024px`/`512px` для вторичных карт: букле, рулонная штора, штукатурка, перфорированная сетка, книги) с JSON-палитрой
  - [scripts/oidn_tiled_helper.py](./scripts/oidn_tiled_helper.py) — официальный тайловый Intel OIDN 2.3+ (`maxMemoryMB=384`) + линейный HDR Fog Glow
  - [scripts/render_blender_walkthrough.py](./scripts/render_blender_walkthrough.py) — **Dual-Mode рендер-движок Blender 4.5+** (`--mode schematic` EEVEE Next 60fps И `--mode photoreal` Cycles OptiX/CUDA/CPU 2K + `--device auto|gpu|cpu`, умный кэш `.render_meta.json`, автоподбор GPU по VRAM и 60fps DIS)
  - [scripts/run_minimax_h3_2k.py](./scripts/run_minimax_h3_2k.py) — сборка **Видео-дизайн-бука** (`01_Manual_Upload_Pack/`) + безопасный превью-режим по умолчанию (реальная отправка в API только с `--execute --confirm-max-usd <USD>`)
  - [scripts/smooth_2k_60fps.py](./scripts/smooth_2k_60fps.py) — потоковое бесплатное сглаживание `2K 24fps → 2K 60fps` (~25 МБ RAM, ровно `600` кадров = `10.000 с`)
- **Примеры конфигов:** [examples/](./examples/) (`lookbook_config`, `video_job_config`, `blender_camera_config`, `pbr_palette_config`)
- **Сервер командного VDS-прокси:** [vds_proxy/](./vds_proxy/)

---

## Входные материалы (что ожидается от дизайнера)

Пользователь передаёт путь к папке проекта, содержащей любую комбинацию из:
1. **2D-план (`*.pdf` / `*.png`)** — обмерный план / план расстановки мебели с масштабом (напр. 1:20) или размерами стен, окон, проёмов, высоты потолка.
2. **Черновые 3D-ракурсы (`3D*.jpg` / `*.png`)** — белые скриншоты / вайрфреймы из ArchiCAD, SketchUp, Revit.
3. **Коллаж / мудборд (`Коллаж*.png` / `*.jpg`)** — палитра материалов, мебели, текстиля, декора и светильников *(может весить 100–200 МБ!)*.
4. **Ведомость комплектации (`ВЕДОМОСТЬ*.pdf` / `*.xlsx`)** — названия, артикулы, габариты, миниатюры и цены позиций.

---

## Этап 1. Аудит исходников и генерация фотореалистичных изображений

### 1.1. Глубокий аудит исходников и конфликт-интервью (ОБЯЗАТЕЛЬНО)
1. Запусти скрипт первичного аудита (безопасно сжимает гигантские коллажи и вытаскивает миниатюры из PDF):
   ```powershell
   python "<SKILL_DIR>\scripts\audit_inputs.py" --input "<ПАПКА_ИСХОДНИКОВ>" --out "<ПАПКА_ПРОЕКТА>\00_audit"
   ```
2. Визуально изучи через `read_file` превью 2D-плана, коллажа, каждый 3D-ракурс и текст/миниатюры `ВЕДОМОСТЬ.pdf`.
3. **Зафиксируй все геометрические размеры и все конфликты** между 2D-планом, 3D-вайрфреймом, коллажом и ведомостью.
4. **Проведи предельно точный бриф-опрос** (чек-лист в [references/01_ultimate_image_prompts.md](./references/01_ultimate_image_prompts.md)):
   - Разреши с пользователем каждый конфликт (что берём за истину?).
   - Уточни точные оттенки/материалы (порода дерева, цвет стен, тип пола, цвет фасадов и ручек, фактура текстиля, вид за окном: сезон/парк/город).
   - Уточни состав визуализаций и световые сценарии.
   - Зафиксируй **Master Architectural Bible** (единый документ архитектуры + материалов + `EXCLUSION LOCK`).

### 1.2. Волновая генерация изображений (Antigravity и/или ChatGPT)
- **В Antigravity:** генерируй через `image-generator`, передавая опорные кропы из `00_audit/` и одобренный ракурс `01` как жёсткий якорь стиля.
- **В ChatGPT:** сформируй готовый мастер-промпт по шаблону [references/02_chatgpt_standalone_prompt.md](./references/02_chatgpt_standalone_prompt.md) + промпты по каждому ракурсу.
- **Строгий порядок волн:**
  1. **Волна 1 — 4 дневных общих ракурса** (`01` от входа к окнам, `02` рабочая/главная зона, `03` зона отдыха / стена B, `04` противоположная стена C + входная дверь). **ПАУЗА НА ОДОБРЕНИЕ И ТОЧЕЧНЫЕ ПРАВКИ!**
  2. **Волна 2 — 3 вечерних ракурса** (pixel-aligned к одобренным `01`, `03`, `04`: сумерки за окном + тёплая 2700K LED-подсветка, люстра, споты, бра).
  3. **Волна 3 — 3 редакционных макро-детали** (`08`–`10`, 100% согласованные по декору и фурнитуре с общими ракурсами!).
  4. **Волна 4 — 3D-план сверху (`11`) + 4 ортогональные развёртки стен (`12`–`15`)**.
- **ГЕЙТ ОДОБРЕНИЯ №1:** проверь глазами согласованность всех 15 кадров и получи финальное **«ок»** на фотосет.

---

## Этап 2. Клиентский PDF Дизайн-бук

После одобрения изображений:
1. Создай `<ПАПКА_ПРОЕКТА>\lookbook_config.json` по образцу [examples/lookbook_config.example.json](./examples/lookbook_config.example.json):
   - Эстетика **Architectural Digest**: тёплая бежевая бумага `#F9F8F5`, графитовый текст `#1E2024`, акценты тёплого дуба/латуни `#B0926A`, тёмные галерейные развороты вечернего света `#1A1C20`, точная таблица ведомости комплектации с фото и итоговой суммой.
2. Собери PDF-бук и отмастери все 15 фото в `2560×1440` (`4:4:4`, Q96):
   ```powershell
   python "<SKILL_DIR>\scripts\build_client_lookbook.py" --config "<ПАПКА_ПРОЕКТА>\lookbook_config.json"
   ```
3. Выходная клиентская папка `Клиенту_<Название>_Бук\`:
   - `Изображения\` (`01`–`15`, `2560×1440`)
   - `Видео\` *(заполнится чистыми роликами с Этапов 3B и/или 4)*
   - `Бук_Дизайн_проект_<Название>.pdf` (`16:9`, 10 страниц)
4. **Обязательный визуальный QA PDF:** открой страницы 1, 2, 5, 7, 10 через `read_file` (`DocumentOptions: {ContentLayers: ["page_image"]}`) и убедись в идеальной вёрстке.
5. **ГЕЙТ ОДОБРЕНИЯ №2:** покажи готовый PDF-бук пользователю и получи «ок».

---

## Этап 3. Полная 3D-сцена и пролёт в Blender 4.5+ (обязательный пред-этап перед видео — 2 режима!)

Прочитай [references/05_blender_archviz_cycles_bible.md](./references/05_blender_archviz_cycles_bible.md) и [references/03_blender_and_minimax_h3_guide.md](./references/03_blender_and_minimax_h3_guide.md).

### 3.1. Сборка точной 1:20 архитектуры и PBR-материалов
1. Проверь доступное железо и самый свободный диск (из `~/.agents/interior_workspace_config.json` или запустив `check_environment.py`). **Никогда не пиши рендер и `TEMP` на диск, где меньше 5 ГБ свободно!**
2. Сгенерируй 11 наборов 2K PBR-текстур в палитре проекта (паркет, прямолинейный дуб, велюр, стёганое покрывало, вязка, букле, шторы, рулонная штора, перфорированная сетка кресел, штукатурка, книги):
   ```powershell
   python "<SKILL_DIR>\scripts\generate_pbr_textures.py" --out "<OUT_DIR>\textures" --palette "<ПАПКА_ПРОЕКТА>\pbr_palette.json"
   ```
3. Построй в Blender 4.5+ индивидуальную точную 3D-сцену 1:20 (`room_scene.blend`) по замерам из `00_audit` *(3D-геометрию комнаты собирает агент/дизайнер под конкретный обмерный план, а `render_blender_walkthrough.py` отвечает за аналитическую камеру, свет/рендер, GPU/CPU, денойзер и 60fps)* — учитывая стены, проёмы, подоконники, потолочную нишу штор, плинтусы, радиаторы, точные габариты мебели, обрезанные по рамке постеры, 3-мм теневые зазоры и все правки с Этапа 1.
4. **Перед запуском рендера спроси пользователя, какой режим Blender нужен сейчас (или оба по очереди):**

### Режим 3A · Схематичный / Базовый PBR-прогон (для ИИ-видеогенерации)
- **Когда выбирать:** когда нужно быстро (1–2 мин, работает даже на ноутбуке без GPU!) получить идеально плавный `1080p @ 60 fps` видео-референс с точной архитектурой, текстурами и траекторией камеры для подачи в **Higgsfield / Kling O1 / Google Flow / MiniMax-H3**.
- **Запуск (сначала 6 превью-кадров, затем полный прогон 600 кадров):**
  ```powershell
  blender -b --python "<SKILL_DIR>\scripts\render_blender_walkthrough.py" -- --blend "<SCENE.blend>" --out-dir "<OUT_DIR>" --mode schematic --cam-config "<CAM.json>" --preview
  blender -b --python "<SKILL_DIR>\scripts\render_blender_walkthrough.py" -- --blend "<SCENE.blend>" --out-dir "<OUT_DIR>" --mode schematic --cam-config "<CAM.json>"
  ```

### Режим 3B · Фотореалистичный ArchViz-прогон в Blender Cycles 2K (`$0.00` — замена ИИ-видео!)
- **Когда выбирать:** когда есть дискретная GPU (GTX 1080 Ti / RTX 30/40/50 / Apple Silicon) и нужен **полноценный коммерческий 2K 60fps пролёт уровня Corona/V-Ray со 100% точностью геометрии, без галлюцинаций и за `$0.00`**.
- **Обязательные стандарты качества (см. Библию `05_blender_archviz_cycles_bible.md`):**
  - Фотореалистичный бесшовный фон за окнами (`visible_shadow = False`, разделение `Is Camera Ray`);
  - Архитектурное тонкое стекло на окнах и постерах, контактный `Ambient Occlusion` на всех поверхностях, велюр с `LayerWeight Facing`, скульптурные прямоугольные подушки и драпированный плед, перфорированная сетка кресел, направленные вниз (`-Z`) бра и тёплые 2700K LED-подсветки ниш.
- **Запуск — строго через 4 контрольных 2K-кадра (`--preview`) → визуальный разбор и полировка → полный рендер + `60 fps`:**
  ```powershell
  # 1) 4 контрольных 2K-кадра + точный расчёт ETA на конкретной GPU:
  blender -b --python "<SKILL_DIR>\scripts\render_blender_walkthrough.py" -- --blend "<SCENE.blend>" --out-dir "<OUT_DIR>" --mode photoreal --res 2560x1440 --samples 32 --fps 24 --cam-config "<CAM.json>" --preview

  # 2) После визуального QA и правок — полный 10с 2K рендер (возобновляемый!) + авто-сглаживание в 60 fps:
  blender -b --python "<SKILL_DIR>\scripts\render_blender_walkthrough.py" -- --blend "<SCENE.blend>" --out-dir "<OUT_DIR>" --mode photoreal --res 2560x1440 --samples 32 --fps 24 --cam-config "<CAM.json>" --smooth-60fps
  ```
- **ГЕЙТ ОДОБРЕНИЯ №3:** проверь готовое Blender-видео через `read_file` (`VideoOptions`) + OpenCV MAD и покажи пользователю. Если выбран фотореалистичный Cycles 2K (Режим 3B) и он полностью закрывает задачу — переходить к платной ИИ-генерации на Этапе 4 не обязательно!

---

## Этап 4. Видео-дизайн-бук и запуск генерации видео (только с одобрения пользователя)

После одобрения Blender-пролёта (Режим 3A или 3B):

### 4.1. Сборка Видео-дизайн-бука и Ручного пакета (`01_Manual_Upload_Pack\`)
Запусти скрипт (по умолчанию работает в **безопасном dry-run режиме** без запросов к платному API!):
```powershell
python "<SKILL_DIR>\scripts\run_minimax_h3_2k.py" --config "<ПАПКА_ПРОЕКТА>\video_job_config.json" --export-manual-pack "<ПАПКА_ПРОЕКТА>\01_Manual_Upload_Pack"
```
Скрипт автоматически соберёт в `01_Manual_Upload_Pack\`:
- **`VIDEO_PRODUCTION_BOOK.md`** — полный **Дизайн-бук для генерации видео**: раскадровка по секундам, пронумерованная привязка каждого фотореференса и видео-референса, готовые промпты под **Higgsfield / Kling O1 / Hailuo AI Web / Google Flow (Veo)**, чек-лист настроек и таблица сравнения (`Blender Cycles 2K $0.00` vs `MiniMax-H3 2K $2.64`).
- `RefVideo_*.mp4` (чистый 60fps пролёт из Blender) + 5–6 строго согласованных `1920×1080` фотореференсов *(без изометрического 3D-плана сверху и без конфликтующего декора!)*.

### 4.2. Финансовый гейт и запуск MiniMax-H3 2K API / VDS-прокси
1. **ОБЯЗАТЕЛЬНЫЙ ФИНАНСОВЫЙ ГЕЙТ №4:** перед любой платной генерацией покажи пользователю полный вывод превью (включая **полный текст промпта**, список файлов, размер payload `≤ 64 МБ`, модель/разрешение, режим подключения/остаток квоты и **точный прогноз стоимости**: `2K 10с + 6 фото = $2.64`, `768P 10с + 5 фото = $1.60`).
2. **Только после явного «ок» пользователя** запусти генерацию с явными флагами `--execute --confirm-max-usd <ПРЕДЕЛ>`:
   ```powershell
   python "<SKILL_DIR>\scripts\run_minimax_h3_2k.py" --config "<ПАПКА_ПРОЕКТА>\video_job_config.json" --execute --confirm-max-usd 2.70
   ```
3. После скачивания оригинала `2K @ 24 fps`:
   - Проверь покадрово через `read_file` (`VideoOptions` 2 fps + 2 стоп-кадра в `high` разрешении).
   - Сделай бесплатное локальное сглаживание в **`2K @ 60 fps`**:
     ```powershell
     python "<SKILL_DIR>\scripts\smooth_2k_60fps.py" --input "<2K_24FPS.mp4>" --output "<2K_60FPS.mp4>"
     ```
   - Положи финальные чистые ролики (Cycles 2K и/или MiniMax-H3 2K) в `Клиенту_<Название>_Бук\Видео\`.

---

## Непреложные правила безопасности и качества

1. **Никогда не печатай и не логируй полный сырой `MINIMAX_API_KEY`** (маскируй как `sk-api-xxx...xxxx`).
2. **Никогда не трать API-кредиты без предварительного `--dry-run` и явного «ок» пользователя.**
3. **Никогда не замалчивай конфликты** между 2D-планом, 3D-вайрфреймом, коллажом и ведомостью.
4. **Никогда не передавай в ИИ-видеогенерацию «глиняный» Blender без текстур** или противоречивые фотореференсы.
5. **Всегда проверяй визуальный результат глазами** (`read_file` по ключевым кадрам и страницам PDF) прежде чем объявлять этап готовым.
