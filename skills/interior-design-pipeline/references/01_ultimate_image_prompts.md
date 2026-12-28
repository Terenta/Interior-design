# Ультимативная промпт-система для интерьерных визуализаций (Этапы 0 и 1)

Эта инструкция гарантирует **100% консистентность материалов, мебели, света и геометрии** во всех 15 ракурсах проекта — как в Antigravity (`image-generator` / Nano Banana), так и в ChatGPT / Gemini / Flux.

---

## 1. Чек-лист глубокого бриф-опроса (Этап 0 — ОБЯЗАТЕЛЬНО перед первой генерацией)

После запуска `scripts/audit_inputs.py` и визуального изучения всех файлов исходной папки **задай пользователю структурированный список уточнений** (только по реальным пробелам и конфликтам, без воды!):

### A. Разрешение конфликтов между файлами
Проверь попарно `2D план` vs `3D вайрфреймы` vs `Коллаж` vs `Ведомость`:
- [ ] Есть ли на 3D-вайрфрейме элементы, которых нет на коллаже/в ведомости (мягкие панели, ТВ, рейки, лишние шкафы, бра)? Что оставляем, что **строго исключаем**?
- [ ] Есть ли в коллаже предметы, которых нет на 2D-плане (постеры, полки, декор, декор-фигурки, текстиль)? Точно подтверди их расположение на стенах.
- [ ] Совпадают ли размеры из ведомости с габаритами на 2D-плане (длина кроватей, ширина стола, глубина шкафов)?

### B. Материалы и отделка (точный Material Lock)
- [ ] **Пол:** порода дерева, рисунок укладки (французская/английская ёлочка, прямая доска, микроцемент), оттенок (тёплый натуральный/выбеленный/орех), матовость.
- [ ] **Стены и плинтусы:** точный оттенок (тёплый грейдж / молочный / прохладный серый), фактура (гладкая матовая краска / микрорельеф), высота и цвет плинтуса.
- [ ] **Корпусная мебель и фасады:** оттенок серого/белого/дерева, матовый/сатин, наличие антресольных швов, **точная форма и цвет ручек** (круглые чёрные полукруги, скрытые, профильные).
- [ ] **Мягкая мебель и текстиль:** точная ткань и оттенок обивки (велюр, букле, рогожка), покрывало (стёжка/цвет), плед (вязка, бахрома), подушки, **шторы** (рулонные/римские + портьеры, наличие кантов/полос).
- [ ] **Металлические акценты:** чёрный матовый / латунь / хром (оконные рамы, ручка двери, споты, люстра, бра, ножки кресел).

### C. Свет, окна и атмосфера
- [ ] **Вид из окна:** летняя густая зелень деревьев / панорама города / нейтральное мягкое небо?
- [ ] **Дневной свет:** мягкий естественный дневной свет (afternoon daylight) + включена ли при этом тёплая LED-подсветка стеллажей/ниш?
- [ ] **Вечерний свет:** какие группы света включаем (люстра + споты + бра + LED-полки), цветовая температура (`2700–3000K` уютный тёплый или `3500–4000K` нейтральный)?
- [ ] **Обязательные ракурсы:** стандартный клиентский набор 15 фото (4 День + 3 Вечер + 3 Детали + 1 3D-план + 4 Развёртки стен) или сокращённый?

---

## 2. Master Architectural Bible (шаблон, который подставляется в КАЖДЫЙ промпт)

После ответов пользователя зафиксируй блок `MASTER BIBLE` на английском языке (модели генерации изображений значительно точнее держат архитектурные материалы на английском) и **вставляй его без изменений** во все промпты проекта:

```text
=== MASTER ARCHITECTURAL BIBLE (STRICT CONSISTENCY LOCK) ===
PROJECT: [Room type, e.g., Contemporary teenage boys' bedroom, 12.53 m², 4.07 x 3.21 m, ceiling height 2.80 m].
ARCHITECTURE & SHELL:
- Flooring: [exact wood/pattern/finish, e.g., warm natural light oak French chevron parquet, matte lacquer, tight seams].
- Walls & Trim: [exact color/finish, e.g., smooth matte warm light greige painted walls, 8 cm crisp white matte baseboards].
- Ceiling: [flat matte white plaster ceiling with exact lighting fixtures: e.g., 1 matte black 8-arm Sputnik LED chandelier centered, 4 matte black cylindrical surface-mounted ceiling spotlights along the window perimeter].
- Windows & Radiators: [exact frames, heights, sills, blinds, curtains, radiators, outdoor view].
- Entrance Door: [exact placement, flush/cased style, color matching walls, matte black minimalist lever handle].

FURNITURE & MATERIALS LOCK:
- [Item 1 — exact dimensions, position, upholstery/wood/metal finish, hardware].
- [Item 2 — exact dimensions, position, finish, accessories].
- [Item 3 — exact cabinetry layout, mezzanine seam lines, handle shapes/positions, integrated warm 2700K LED strips].
- [Wall Art & Lighting — exact artwork titles/subjects, frame wood/color, passe-partout mat width, sconce design & mounting position].

HARD EXCLUSION LOCK (NEVER GENERATE):
- NO [conflicting item 1 from 3D wireframe, e.g., NO upholstered wall panels behind beds].
- NO [conflicting item 2, e.g., NO television on any wall].
- NO extra furniture, NO random colorful toys/clutter not in specification, NO text overlays, NO watermarks, NO fisheye distortion, NO bent vertical lines.

CAMERA & PHOTOGRAPHY STANDARD:
- Shot on full-frame architectural camera (Sony A7R V / FX6) with 17–24mm tilt-shift rectilinear lens, strictly vertical straight wall lines, zero barrel distortion, natural dynamic range, photorealistic editorial photography for Architectural Digest / ELLE Decoration, ultra-crisp PBR material micro-textures.
```

---

## 3. Шаблоны промптов для всех 15 ракурсов

> **Золотое правило привязки:**
> - Для **Ракурса 01** передавай: 2D-план + 3D-ракурс 1 + коллаж + ключевые фото из ведомости.
> - Для **Ракурсов 02, 03, 04** ВСЕГДА передавай **одобренный Ракурс 01** как главный якорь стиля/цвета стен/паркета/штор + соответствующий 3D-ракурс/вид из Blender!
> - Для **Вечерних `05–07`** передавай строго соответствующий одобренный дневной рендер с инструкцией pixel-aligned relight!
> - Для **Макро `08–10`** передавай соответствующий одобренный общий ракурс (чтобы органайзер, книги, постеры, ручки и ткани совпадали на 100%, без «альтернативных» моделей!).

### Волна 1 — 4 Дневных общих ракурса (`16:9`, 2.5K)

```text
[SHOT 01 — ENTRY WIDE ESTABLISHING VIEW (DAYLIGHT)]
[PASTE MASTER ARCHITECTURAL BIBLE]

CAMERA & COMPOSITION:
Eye-level architectural wide shot (camera height 1.32 m, 18mm rectilinear tilt-shift lens) standing in the entrance alcove looking diagonally across the entire room toward the corner windows.
LEFT FOREGROUND TO MIDGROUND: [exact objects on left wall, e.g., full-height narrow Wotan oak LED shelving styled with books and retro figurines, adjacent 2-door floor-to-ceiling matte grey wardrobe with matte black circular split handle].
CENTER BACKGROUND: [exact window wall & centerpiece, e.g., black-framed corner panoramic windows with half-lowered woven light-grey roller blinds, pleated greige curtains with navy/charcoal/white bottom stripes, white radiators, 2m double study desk with 2 laptops, upright wooden book organizer, and 2 dark grey mesh ergonomic chairs].
RIGHT EDGE & LOWER LEFT EDGE: [exact edges of adjacent zones so spatial continuity is locked].
UPPER FRAME: [ceiling chandelier and black spotlights].

LIGHTING: Crisp natural afternoon sunlight streaming softly through the windows, balanced natural room bounce, subtle warm 2700K glow from the oak shelving LED strips, realistic soft contact shadows under furniture and casters. Strictly straight vertical architectural lines.
```

*(По той же матрице собираются `SHOT 02 — STUDY / MAIN ZONE`, `SHOT 03 — ZONE B (BED 2 / WALL 4)`, `SHOT 04 — ZONE C (BED 1 / WALL 1 + DOOR)`, всегда начиная с: `"Maintain 100% identical room materials, oak chevron floor, wall paint color, window treatments, lighting tone, and furniture finishes from the attached approved Shot 01 image."`)*

---

### Волна 2 — 3 Вечерних ракурса (Pixel-Aligned Relight, `16:9`)

```text
[SHOT 05/06/07 — EVENING LIGHTING SCENARIO (STRICT PIXEL-ALIGNED RELIGHT)]
Transform the attached approved daytime photograph into a cozy, realistic evening lighting scenario while keeping 100% IDENTICAL camera position, focal length, geometry, furniture placement, folds of bedding, books, posters, and wall proportions with ZERO object additions, removals, or repositioning.

LIGHTING TRANSFORMATION:
- OUTSIDE WINDOWS: Deep blue twilight / dusk sky with darkened evening tree silhouettes outside the glass; subtle warm interior reflections on the window panes.
- ACTIVE FIXTURES: Turn ON the ceiling chandelier (soft warm 3000K architectural glow), black ceiling spotlights (soft downward pools of light), warm golden 2700K integrated LED strips inside all oak shelving units casting rich grazing light across the oak wood grain and books, and warm 2700K reading cones from the matte black gooseneck sconces onto the beds and pillows.
- MOOD & COLOR: Natural evening white balance (warm inviting architectural atmosphere, NOT overly orange/yellow), rich realistic shadows, natural specular highlights on wood grain and smooth velour, zero artificial HDR haloing.
```

---

### Волна 3 — 3 Редакционные макро-детали (`16:9`, Editorial Vignettes)

```text
[SHOT 08/09/10 — EDITORIAL DETAIL VIGNETTE]
[PASTE MASTER ARCHITECTURAL BIBLE]
Reference the attached approved wide shot to ensure EVERY single object, texture, book, organizer shape, hardware handle, poster drawing, and fabric color matches 100% identically — do NOT redesign or swap any prop.

CAMERA & COMPOSITION:
Architectural magazine editorial close-up (50mm full-frame lens, f/4 natural shallow depth of field, camera height 1.15–1.35 m) focusing tightly on [exact hero zone: e.g., Shot 08 = desk wood grain, upright wooden book organizer, laptops & grey mesh chair; Shot 09 = warm LED-lit oak shelving, retro robot, hardcover books, matte grey wardrobe seam & split black circular handle, striped curtain hem; Shot 10 = corner of slate-blue velour bed, quilted bedspread stitching, fringed knit throw, bouclé pillow, gooseneck reading sconce & both crisp framed vintage hockey patent posters].

LIGHTING & TEXTURE: Soft directional natural daylight revealing tactile micro-textures (wood pores, matte paint grain, woven fabric threads, breathable mesh pattern, subtle velour nap, walnut frame grain). Zero AI gloss, zero plastic look.
```

---

### Волна 4 — 3D-план сверху и 4 ортогональные развёртки стен

```text
[SHOT 11 — PHOTOREALISTIC TOP-DOWN 3D FLOOR PLAN]
[PASTE MASTER ARCHITECTURAL BIBLE]
Top-down architectural cutaway 3D floor plan rendered straight down at a slight 75–80 degree orthographic perspective (ceiling completely removed, all walls cleanly cut at 2.65 m with thin crisp matte white architectural cut caps on top). Shows the exact 1:20 room proportions and every single furniture item in its exact floor-plan coordinates matching the attached 2D plan and approved Shots 01–04. Soft studio architectural daylight from above plus gentle warm shelf LED glow. Clean neutral pale warm-grey outer background around the cut room shell.
```

```text
[SHOT 12–15 — ORTHOGRAPHIC PHOTOREALISTIC WALL ELEVATION]
[PASTE MASTER ARCHITECTURAL BIBLE]
Strictly flat front-facing orthographic architectural interior elevation of [Wall N — North/South/West/East], zero perspective convergence (all horizontal and vertical lines 100% parallel to the image borders), matching the attached Blender orthographic render / 2D plan and approved interior photos 1:1. Render in crisp photorealistic architectural materials, natural soft even studio daylight, realistic soft contact shadows, clean architectural styling suitable for a designer's lookbook spread.
```

---

## 4. Протокол точечных правок (Iteration & Refinement Protocol)

Когда пользователь просит поправить материал, цвет или объект на этапе изображений:
1. **Не перегенерируй всё с нуля!** Внеси правку в `MASTER ARCHITECTURAL BIBLE`, затем перегенерируй **только затронутые ракурсы**, передавая исходный удачный кадр + точечную инструкцию:
   > *"Keep 98% of the attached image completely unchanged (same layout, lighting, camera, and all other objects). Change ONLY [exact element, e.g., the matte grey wardrobe doors to warmer cashmere greige RAL 7044 and replace the glossy handle with matte black half-moon circular handle]."*
2. Зафиксируй правку в списке изменений **для Этапа 3 (Blender)**, чтобы 3D-сцена и 60fps видео-референс автоматически унаследовали утверждённый материал!
