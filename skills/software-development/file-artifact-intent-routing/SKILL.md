---
name: file-artifact-intent-routing
description: Use when a file must be received, verified, or delivered.
version: 1
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [file, artifact, export, routing, delivery]
    related_skills: [artifact-delivery-contract-hardening, collection-proposal-routing]
---

# File artifact intent routing

## Overview

Этот skill нужен для повторяющегося класса сбоев, где пользователь просит файл или документ, а агент отвечает как будто файл уже есть, хотя runtime ничего реально не собрал и не приложил.

Skill отделяет:
- file intent;
- export mechanism;
- artifact evidence;
- пользовательскую формулировку ответа.

## When to use

Использовать, когда пользователь пишет:
- дай файл
- пришли документ
- выгрузи в файл
- собери csv/xlsx/docx/pdf
- отправь результат документом
- сделай приложение / attachment / export

А также когда пользователь жалуется:
- ты сказала, что файл готов, а его нет
- attachment не пришёл
- ссылка не работает
- входное вложение отклонено или пользователь спрашивает, как передать файл для анализа

## Приём входного файла

1. Проверь, поступил ли сам файл, и отдели отказ транспорта от ошибки чтения. Уведомление о превышении лимита и ответ HTTP 200 со страницей приложения сами по себе не подтверждают доступ к данным.
2. Если Миша хочет передать исходник для анализа, сначала дай конкретный способ передать его целиком с доступного устройства. Не подменяй исходник скриншотами, выдержками или вопросами о целях анализа, если они не нужны для приёма файла. Уточняй устройство только если оно неизвестно и от него зависит инструкция.
3. При превышении лимита Telegram для текстового файла на iPhone начни со штатного ZIP: «Файлы» → удержать файл → «Сжать»; у ZIP открыть «Сведения» и сравнить размер с лимитом из уведомления; приложить ZIP к чату как файл. Если архив всё ещё не помещается, выясни его размер и подбери разрешённый приватный канал или способ деления, который реально доступен на устройстве. Не обещай приём многотомного архива, пока не проверены допустимость частей и возможность их собрать.
4. Для чувствительных исходников используй согласованный канал: не отправляй данные и ссылки с ключом доступа в сторонние распаковщики, конвертеры или поисковые инструменты. После получения проверь фактическую доступность файла, состав архива и возможность извлечь нужный исходник. Считай анализ выполненным только после чтения данных, а не по имени вложения или факту скачивания. Если цель уже ясна из переписки, после поступления файла переходи к предметному анализу: не проси повторно прислать выдержки и не выдавай перечень полей или статистику чтения за ответ. Для ZIP с одним текстовым исходником проверь список членов и заявленные размеры, затем читай нужный член потоково через `zipfile.ZipFile.open` и `io.TextIOWrapper`, без распаковки всего архива на диск. Для личного VCF направь интерпретацию в `grounded-citations`, раздел о генетических данных.

## Core rule

Нельзя утверждать, что файл готов, без artifact evidence в том же результате.

Generic file/export markers тоже лучше держать в policy layer, а не размазывать по backend как случайные phrase-specific исключения. Skill описывает expected behavior, а backend должен только честно сделать export и приложить artifact.

Разрешено говорить:
- «собрала файл», только если есть attachment / путь / download_url.

Нельзя говорить:
- «документ готов»
- «файл приложила»
- «ссылка ниже»

если runtime реально не приложил deliverable.

## Intent classes

### Explicit format request
- в csv
- в xlsx
- в docx
- в pdf

### Generic file request
- дай файл
- пришли документ
- выгрузи результат
- сделай приложением

Оба класса должны идти в deterministic export path.

## Routing model

1. Detect file intent.
2. Resolve the content and baseline before choosing the format: export the requested answer, rows, proposal, report, or version-specific change register. A follow-up asking for a file or leaving the format flexible does not change the requested deliverable.
   - For Misha’s change register against a named revision, open that exact source first. For Word, use the `microsoft-office` skill’s Word reference; inspect headings and the affected passages, tables and appendices. Do not use a newer draft or the previous general checklist as the baseline.
   - Write each actionable row as `ID → source section/paragraph (short quote if needed) → add/replace/delete/move → concrete edit or insertion → affected cross-references or verification`. Point new material to an insertion anchor. Preserve the source unless asked to edit it. Do not count unchanged material as an edit, and do not call a section-level list a full line-by-line audit unless one was performed.
   - For technical specifications, apply `technical-specification-design` to the substance before exporting. Keep technical scope, roles, deliverables and technical acceptance in the register; flag commercial terms and contract clauses for relocation. Anchor every change in the named revision even if the user later leaves the file format open.
3. Run deterministic export.
4. Attach artifact metadata.
5. Only then allow wording that the file is ready.

## Output contract

Минимальный положительный результат должен содержать хотя бы одно:
- attachment metadata;
- local path to generated file;
- download_url.

Если этого нет, результат считается не файлом, а только текстовым ответом.

## Collection-specific rule

Для запросов формата:
- собери данные и отдай в csv/json/xlsx

контракт двухступенчатый:
1. если вход неполный — honest clarification;
2. если вход полный и source-type уже поддержан — real execution result с attachment.

Не принимать дизайн, где полный request остаётся на уровне plan/contract.

## Analytical file requests

Отдельно обрабатывай класс запросов, где пользователь уже приложил файл и просит не export, а аналитический dashboard по данным:
- проанализируй лиды CRM
- построй дашборд продаж за месяц
- разложи выручку по менеджерам / каналам / этапам

Для таких запросов файл — это не только deliverable, а ещё и источник данных. Поэтому routing должен идти не в generic file-preview path, а в request-aware dataset analytics path.

Базовая последовательность:
1. Detect attached dataset as source-of-truth.
2. Use the user request text to infer analysis intent, а не только format файла.
3. Distinguish хотя бы:
   - generic dataset overview;
   - CRM / funnel analysis;
   - sales / revenue performance.
4. Prefer business sections over schema-only sections:
   - funnel by stage;
   - amount / revenue profile;
   - period dynamics;
   - breakdown by manager / channel / segment;
   - short conclusions.
5. Fallback to generic dataset overview only when business roles cannot be inferred.

Local-first правило: не тащить тяжёлые внешние зависимости только ради простого tabular dashboard, если существующий runtime может прочитать CSV/JSON и базовый XLSX встроенными средствами.

См. также `references/dashboard-file-analytics.md`.

## Самостоятельная приёмка документов Миши

Запускай этот цикл при создании или содержательной редактуре любого документа без отдельной просьбы «проверь», «вычитай» или «пересчитай». Просьба показать черновик — исключение только для сдачи, а не повод скрывать известные дефекты. Не ограничивайся замечанием в чате: исправляй сам файл, пока открытые вопросы можно закрыть без новых вводных.

1. До написания определи адресата, вопрос, на который должен ответить документ, и решение, которое читатель должен уметь принять. Собери смысловую цепочку из заголовков. Если заголовки не объясняют переход от проблемы к варианту и решению, перестрой документ до правки отдельных фраз.
2. После написания прочитай файл как человек, который не видел переписку. Для каждого существенного абзаца проверь: понятны ли объект и исполнитель, что произошло или предлагается, почему и что из этого следует. Проверь переходы, незавершённые мысли и ссылки на неясные «это», «пакет», «вариант». Для управленческой рекомендации дай конкретный пример, расчёт или условие, при котором решение меняется. Если читателю пришлось бы спрашивать «что автор имел в виду?», перепиши место в документе. Если такие разрывы видны в нескольких разделах или Миша просит переделать весь документ, пересобери аргумент целиком: проверь каждую запрошенную тему, сохрани полезную детализацию, расчёты и ограничения. По запросу дай сравнение редакций по решениям, аргументам и доказательствам; число правок и оценка линтера этого сравнения не заменяют.
3. Проверь доказательства отдельным проходом: пересчитай числа; отдели факт, вывод, учебный пример и неизвестное; открой существенные внешние источники и сверь соседние утверждения с их содержанием. Отметь недоступные или непроверенные источники; открывшийся адрес и перенос ссылки из старой версии не доказывают утверждение. Для сложного документа проведи отдельное критическое ревью финальной версии, когда доступен подходящий контур и это не нарушает ограничения на передачу текста. Не выдавай авторскую проверку за независимую.
4. Вычитай весь документ по реестру ниже. После исправлений повторно проверь изменённые места, стыки, цифры и ссылки в той версии, которую отдаёшь. Открой конечный файл и проверь читаемость по формату. Если применимая проверка не выполнена, явно назови ограничение; не ставь «готово» за выполненную часть.

## Обязательная вычитка генерируемых документов Миши

Перед сдачей любого сгенерированного документа вычитывай сам документ, включая заголовки, таблицы и приложения. Сделай редакторскую вычитку первым условием сдачи, до итоговой оценки. Загрузи `humanizer-ru` и пройди по его процедуре полной вычитки и локальному реестру `/home/hermes/workspace/Паттерны живого текста и нейрослопа.md`: критерии 01–37 обязательны, 38–56 — по применимости. Сравни смысловой план до и после. Сигналы `ru-editorial-pass` считай диагностикой; сам файл он не переписывает и смысл не подтверждает. Если автоматическая проверка отклонила выдачу, исправь файл, проверь его повторно и только затем приложи. Для изменения автоматической проверки см. `references/editorial-runtime-check.md`. Проверяй связность и полноту смысла в самом документе, без пояснений из чата; если тезис приходится расшифровывать отдельно, верни файл на композиционную правку до экспорта. Формулы, числа, ссылки, цитаты, идентификаторы, условия и степень уверенности сверяй отдельно. Для DOCX/PDF проверяй извлечённый текст и итоговый экспорт, для электронных таблиц и слайдов — заголовки, подписи, примечания и прочий авторский текст, не меняя данные. Не считай низкий балл линтера или обработку сообщения с вложением доказательством вычитки файла. После правок перечитай затронутые места в окончательной версии. Если редакторский проход не выполнен, не выдавай файл как финальный; черновик маркируй явно. Отдельно сообщай о непроведённой независимой оценке, если она была условием задачи.

## Verification checklist

- [ ] generic `дай файл` routes to export path
- [ ] explicit `в csv/pdf/docx` routes to deterministic export path
- [ ] response with file claim always has attachment/path/url
- [ ] collection request with complete inputs returns real artifact
- [ ] live runtime proof confirms download handle works
- [ ] for structured exports, verification checks payload content, not only HTTP `200` / file presence / byte size
- [ ] if the request means "export the previous answer", followup phrases like `да, лучше сразу в файл` still resolve to deterministic `message_export`, not to generation of a brand-new file

## Structured export verification

Для `CSV/XLSX/DOCX/PPTX` недостаточно доказательства уровня "endpoint вернул 200" или "файл скачался".

Минимум проверки зависит от формата:
- `CSV/XLSX`: открыть содержимое и убедиться, что в нём есть ожидаемые колонки и строки, а не пустой/служебный лист;
- `DOCX/HTML/Markdown`: проверить, что внутри нормализованное user-facing content, а не сырой planning/service blob;
- Для реестра изменений любой формы перечитать именно выдаваемый файл: проверить идентификаторы и число строк программно, наличие действия и адреса в исходной редакции у каждой правки, а по исходнику — выборку адресов и все критичные удаления/переносы, включая приложения. Общий перечень рекомендаций без адресов не считается реестром правок к версии;
- `PPTX`: проверить не только число слайдов, но и содержимое slide XML / extracted text, чтобы табличные или структурные данные реально попали в презентацию.

Если live contour split (`public frontend -> remote backend`), финальным доказательством считать именно public export path плюс содержательную проверку артефакта.

См. также `references/structured-export-live-verification.md`.

## Common pitfalls

1. Считать красивую текстовую формулировку доказательством, что файл есть.
2. Поддержать только explicit format names и забыть про generic `дай файл`.
3. Смешивать file intent с обычным explanatory answer.
4. Проверять только текст сообщения, а не attachments metadata.
5. Вводить второй export-pipeline вместо reuse существующего message-attachment path.
6. Для приложенного табличного файла строить только schema preview (`строк/колонок/типы`), игнорируя пользовательский аналитический intent.
7. Для числовых CRM/sales файлов сразу тянуть новые внешние библиотеки или отдельный сервис, хотя текущий local-first backend может покрыть базовую аналитику встроенным dataset path.

## Recommended companion skills

- `artifact-delivery-contract-hardening`
- `collection-proposal-routing`
