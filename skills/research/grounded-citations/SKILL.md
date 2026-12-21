---
name: grounded-citations
description: "Ground answers and documents in cited, verifiable sources."
version: 1.2.0
author: Hermes Agent + Teknium
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Research, Citations, Grounding, Sources, Web, Reports]
    category: research
    related_skills: [arxiv, pdf, reddit-reading, rss-feeds, youtube-content]
---

# Grounded Citations

Every claim taken from an outside source gets an inline numbered citation and a
`Sources:` list, Perplexity-style. A ledger script owns the `url → [n]` mapping
so the numbers and URLs come from retrieval, never from memory — the model only
ever emits small integers it was handed.

For high-stakes work the same ledger doubles as a fact-checking chain: verbatim
quotes are attached to each source (rejected unless they literally appear in
the fetched page text), claims from model knowledge are flagged `[unverified]`,
and `verify --evidence` fails any draft whose cited sources carry no evidence.

This skill covers answers in chat, written documents (markdown, PDF, docx,
slides), and research reports. It does not cover academic BibTeX pipelines —
for conference papers use the `arxiv` skill, which this skill
feeds (see `references/citation-formats.md`).

## When to Use

Use whenever an answer or artifact rests on information you fetched rather than
knew:

- Research, comparisons, news summaries, "what is the current state of X"
- Any deliverable you write to disk that quotes, paraphrases, or reports
  outside facts — reports, briefs, docs, decks, wiki pages
- Fact-finding where the user will want to check your work
- Multi-source synthesis where conflicting sources must be attributed

Skip inline citations when the retrieval is incidental to another task — a
quick syntax/version lookup mid-coding, casual conversation, creative writing.
Mention a URL only if the user would plausibly want the link.

## Prerequisites

None beyond the standard toolset. `scripts/sources.py` is stdlib-only Python 3.
Retrieval comes from whatever is configured: `web_search`, `web_extract`,
`browser_exec`, or `terminal` (curl, CLIs).

Ledger location: `$HERMES_HOME/cache/citations/ledger.json` (profile-aware).
Override per task with `--ledger <path>` or `HERMES_CITATION_LEDGER`.

## How to Run

```bash
S=~/.hermes/skills/research/grounded-citations/scripts/sources.py

python "$S" reset                                  # start a clean ledger
python "$S" add https://example.com/a --title "A"  # prints: [1]
python "$S" add https://example.com/b --title "B"  # prints: [2]
python "$S" list                                   # ledger table
python "$S" render                                 # Sources: block
python "$S" verify draft.md                        # catch bad citations
```

`add` is idempotent and URL-normalized: the same page always returns the same
id within a ledger, so ids stay stable across many search/extract rounds.

## Quick Reference

| Action | Command |
|---|---|
| Fresh ledger for a new task | `sources.py reset` |
| Register a source, get its id | `sources.py add <url> [--title T]` |
| Register several at once | `sources.py add <url1> <url2> ...` |
| Register from JSON tool output | `sources.py ingest results.json` |
| Attach verbatim evidence to a source | `sources.py quote <id> --text "exact wording" --from page.txt` |
| Show ledger | `sources.py list [--json]` |
| Render the Sources block | `sources.py render [--style markdown\|plain\|footnotes\|bibtex\|evidence] [--only 1,3]` |
| Render only what a draft cites | `sources.py render --cited-in draft.md` |
| Rewrite a draft's Sources block in place | `sources.py render --replace-in draft.md` |
| Check a draft's citations | `sources.py verify draft.md [--strict] [--min-coverage 0.6] [--evidence]` |

## Procedure

① **Reset the ledger** at the start of a task that will produce a grounded
answer or document. Skip the reset when continuing work whose ids are already
in a draft — reusing the ledger keeps the numbering stable.

② **Register every source at retrieval time.** After each `web_search` /
`web_extract` / `browser_exec` / fetch, pass the URLs to `sources.py add`
(or pipe the raw JSON through `sources.py ingest`). Do this *before* writing
prose. Registering later, from memory, is the failure mode this skill exists to
prevent.

③ **Write cite-while-drafting.** Place the bracketed id(s) immediately after
each sentence the source supports:

```
Ice floats because it is less dense than liquid water[1][2].
```

- Put adjacent citation IDs before the closing sentence punctuation, without a space before the first bracket. The verifier splits on punctuation followed by whitespace, so IDs after the period can be counted against an adjacent sentence.
- Max 3 ids per sentence. Cite per sentence, not one dump at the end.
- Only ids the ledger returned. Never invent an id or a URL.
- Claims from your own knowledge get no citation.
- Conflicting sources: present both readings, each with its own id.
- Quote exact figures, dates, and names as the source states them; flag gaps
  explicitly ("no source found for X") instead of smoothing them over.

④ **Append the Sources block** with `sources.py render --cited-in <draft>` so
the id → URL mapping is generated mechanically from the ledger, not retyped. Preserve the generated `## Sources` heading in a Markdown artifact that must pass `verify --strict`; translating that heading can make the verifier treat the block as missing.
For non-markdown targets pick the matching `--style` and follow
`references/citation-formats.md` for placement (footnotes in docx, endnotes in
PDF/LaTeX, a Sources slide in decks, per-page source lists in wiki output).

⑤ **Verify before delivering** — `sources.py verify <draft>` exits non-zero on
unknown ids, on a Sources block that disagrees with the ledger, or (with
`--min-coverage`) on prose that is too thinly cited. Fix and re-run. When asked to verify all links, extract the URLs from the final rendered artifact, open them in batches, and record the coverage and exceptions. Verify that each final URL still resolves to the intended evidence after normalization or redirects; an HTTP 200 alone does not establish support. Exclude inaccessible or unsupported records from the confirmed set and state how their claims are affected. The citation verifier checks ledger consistency, not live link or claim validity.

⑥ **Chat answers** follow the same steps with the draft in your reply: register
sources, cite inline, end with the rendered `Sources:` list. For a short answer
you may render the block from `sources.py render --only <ids>` instead of
writing to a file.

## Доказательная деловая статья для Миши

1. Разложи материалы по ролям до черновика: последние согласованные правки задают приоритет; согласованная структура — последовательность аргумента; презентации — авторские термины и классификации; интервью и карточки — границы повторов; пул источников — кандидаты на проверку. Если пользователь ограничил поиск готовым пулом, сначала найди его в приложениях и истории, затем проверяй выбранные позиции адресно. До проверки всех источников составь перечень по слоям: ссылки в тексте и примечаниях, отдельный реестр кейсов, дополнительные ссылки и приложения. Сверь заявленные количества с найденными материалами; отсутствующие позиции отметь как вне охвата, не подменяй их новой подборкой. В сводном файле раздели подтверждённые, исключённые и недоступные позиции; для исключённых назови причину и отдельно отметь, какой тезис статьи нужно убрать или исправить. Официальную страницу и копию одного отчёта учитывай как один источник.
2. Собери внутреннюю карту аргумента: ограничение → что изменилось в технологии и ответственности → наблюдаемый операционный результат → чьё решение или результат бизнеса это меняет → цена, условие и доказательство. Организуй статью вокруг решений, а не списка принципов. Сопоставляй одинаковый состав и качество услуги; отдельно показывай вложения в создание, переход, эксплуатацию и развитие. Не меняй авторскую классификацию незаметно.
3. Отбирай цифры проблемы и подтверждения результата. Для статьи на 8–10 тыс. знаков ориентир — 3–4 содержательных исследовательских показателя и два кейса с изменением до/после или подтверждённым качественным результатом. Это ориентир, не квота: число объектов или внедрений не доказывает пользу. Сохраняй разнонаправленные результаты. Отделяй самооценку от замера, корреляцию от причины и эффект всей программы от эффекта одного действия. Проверяй границы давности на дату подготовки; дату публикации, период программы и окно измерения записывай раздельно. Смотри подписи и оси оригинального графика, если основной текст не даёт периода или знаменателя. Проверяй по рендеру и, при спорном сопоставлении, по координатам текста, к какой карточке инфографики относится цифра: плоское извлечение из PDF может перепутать соседние колонки. Если граница не подтверждается, сузь утверждение или вынеси пробел в примечания.
4. Выдавай связную статью первой, затем краткую таблицу выполнения критических правок, используемые подтверждения и остаточные вопросы публикации. Подсчитай символы после финальных правок: заголовки и врезка входят, примечания и служебные маркеры не входят. Для обезличенных российских кейсов расшифровку компании и прямой первоисточник размещай в редакционных примечаниях под отдельным маркером; оцени идентифицируемость по деталям и не обещай анонимность. План и список замечаний не заменяют новую редакцию.

## Multi-Platform Sweeps

"What are people saying about X" / "research X across the web" is not one
`web_search`. Fan out across source types, collect in parallel, then synthesise
with every claim attributed to the platform it came from:

| Source type | Route | What it adds |
|---|---|---|
| Open web | `web_search` → `web_extract` | official docs, articles, announcements |
| Community discussion | `reddit-reading` (`search`, `thread`) | real user experience, complaints, workarounds |
| Blogs / releases / changelogs | `rss-feeds` (`read`, `discover`) | dated primary posts, version history |
| Video | `youtube-content` | walkthroughs, demos, talks |
| Code | `terminal` with `gh search repos` / `gh search issues` | implementations, open bugs |
| X/Twitter | `xurl` (needs API access) | announcements, developer chatter |

The `reddit-reading` and `rss-feeds` skills are optional. If absent, install with
`hermes skills install official/social-media/reddit-reading` or
`hermes skills install official/research/rss-feeds` before using them.

Register every URL from every route in the ledger as it arrives (step ②). Keep
opinion and measurement apart: a Reddit thread is evidence that users *report*
something, not that it is true; pair it with a primary source or label it as
sentiment. Report per-platform coverage gaps ("Reddit search returned nothing
newer than March") rather than silently narrowing to what worked.

## Fact-Checking Mode

For work where the reader must be able to check the chain — medical, legal,
financial, safety, disputed claims, or when the user asks for fact-checking —
upgrade from citations to evidence:

① **Attach a verbatim quote per source.** After extracting a page, save its
text to a file and attach the sentence(s) that carry each claim:

```bash
python "$S" quote 1 --text "Ice is about 9% less dense than liquid water." --from page1.txt
```

The quote is rejected unless it appears verbatim in the evidence text
(insensitive to whitespace, case, and markdown markup — inline links like
`_[ERAP1](https://…)_` in extracted text match the plain prose a reader sees),
so a paraphrase or misremembered figure cannot masquerade as evidence.
Copy-paste from the fetched text; never retype. Quote the sentence as the
reader sees it — the matcher sees through the extractor's markup for you, so
you don't have to reproduce link syntax or escaped asterisks in your quote.

② **Flag model-knowledge claims with `[unverified]`.** A load-bearing claim
you could not source gets an explicit marker instead of a citation:

```
The refactor likely predates the 2.0 release.[unverified]
```

`verify --min-coverage` counts `[unverified]` sentences as covered — the goal
is declared provenance for every claim, not a citation on every sentence.
If a key claim can be checked, check it; `[unverified]` is for what genuinely
cannot be, and a fact-check deliverable dominated by `[unverified]` markers
should say so in its summary.

③ **Cross-check disputed facts against a second independent source.** When two
sources disagree, cite both readings with their own ids and quotes, and say
which you weight and why. One source is reporting; two independent sources are
corroboration.

④ **Verify with the evidence gate and render the evidence block:**

```bash
python "$S" verify report.md --evidence --min-coverage 0.5
python "$S" render --style evidence --replace-in report.md
```

`--evidence` fails the draft if any cited source has no attached quote. The
`evidence` render style prints each source's quotes beneath its URL, so the
deliverable shows claim → source → exact supporting text with nothing taken on
faith. Use `--replace-in <draft>` to rewrite an existing Sources block in place
(idempotent — safe to re-run after attaching more quotes); `--cited-in` prints
to stdout instead. Both emit the heading `## Sources` (`--style plain` emits
`Sources:`).

**What `--min-coverage` counts.** Coverage is
`sentences with declared provenance / prose sentences`. A prose sentence is a
non-empty line fragment of 4+ words after the Sources block, headings (`#`),
table rows (`|`), and fenced code are dropped; blockquote markers are stripped.
Provenance is declared by either a `[n]` citation or an `[unverified]` marker,
so a sentence carrying both counts once. Run `verify` without a threshold first
and read the `info: stats:` line to see the counts before picking a number.

## Личные генетические данные

При разборе личного VCF обрабатывай исходник локально; наружу запрашивай только публичные справочные записи, без генотипов, идентификаторов образца или ссылок с ключом доступа. Связывай вывод с проверенной буквой аллеля в конкретной сборке, а не с одним `rsID`, координатой или меткой «альтернативный». Не считай отсутствующие и неопределённые записи нормальным генотипом. Перед выводом об отсутствии патогенных находок проверь отдельно митохондриальную систему координат и клинически значимые референсные аллели; если проверка неполна, прямо ограничь вывод.

Для Миши при широком запросе о личном VCF заранее определи охват и пройди все запрошенные направления до первой итоговой выдачи: внешность и бытовые особенности, наследование, происхождение, здоровье и носительство. Сверка ClinVar — только один проход; не выдавай её и несколько примеров за комплексный анализ и не жди повторного запроса для остальных направлений. В итоговой реплике дай практические выводы простым языком: что действительно меняет решение, при каких симптомах или семейной истории и что остаётся любопытной особенностью; генотипы, методику и доказательства вынеси в отчёт. Отделяй медицинские ассоциации от диагнозов, не складывай связанные маркеры и не подменяй признаки фармакогенетикой. Явно разделяй проверенное, технически неразрешимое по этому файлу и ещё не проверенное. При повторном запросе не пересказывай прежние находки: дай результат нового прохода или точно назови предел данных. В итоговой сводке для Миши покажи и значимые риски, и благоприятные результаты по конкретным вариантам, чтобы выборка редких ассоциаций не создавала ложного впечатления о файле в целом. К каждому практическому выводу привяжи действие или условие, при котором оно уместно; бытовые особенности и исследовательские ассоциации не выдавай за клиническую пользу. Последовательность сверки, оценка пропусков и сравнение результатов пары: `references/personal-genetic-variants.md`.

## Verifying salary calculators and reports

For Миша, lead with the role × grade salary ladder, then explain what changes the hiring decision, how amounts were normalized, and what remains uncertain. Keep detailed source tables and individual vacancies in appendices. For a revision, show consequential changes and, if a staffing mix is specified or clearly labeled as illustrative, the effect on payroll. Separate published observations, the selected benchmark, and the recommended offer. A premium to a modeled benchmark is not a verified premium to market; label that distinction on the first page. When a target is challenged, look for additional comparable paid postings and recalculate before returning the revised ladder; do not hand the research back to the user. Mark exact matches, functional analogues, and gaps. Normalize only known tax bases, show original and calculated figures together, and keep market segments separate. If the user asks for median-only figures, switch from target-offer modeling to a published market snapshot: remove premiums, modeled bases, and payroll examples built from them. Use a compact role-level table when requested; give period, geography and the kind of observation beside the figure. Label broader occupations explicitly and leave a dash where no comparable median is available. Do not retain arithmetic means, range midpoints, or modeled figures under a median heading. Use `references/salary-benchmarking.md` for collection, normalization, and target modeling; use `hh-vacancy-verification` for exact cards.

### Итоговая модель команды для Миши

Если зарплатное исследование дополняется системой компетенций, собери один итоговый файл в порядке: матрица зарплат → матрица компетенций → критерии роста → перечень компетенций → допущения и ограничения. Сохрани обоснование цифр и проверяемые источники в этом же файле. При смене жанра на статью перенеси подробные матрицы и перечни в приложение внутри того же файла, если они остаются частью задачи; изложи в самой статье ответственность, логику роста и практические выводы. Не выдавай новый раздел отдельным файлом вместо цельного документа. Не меняй оклады и состав ролей без явного основания. Если запрошено снижение трудоёмкости, включи меры и способ проверки эффекта в тот же файл. Для команды внедрения платформ частного облака держи периметр от принятых требований до передачи работающей платформы в эксплуатацию; не подменяй результат установкой гипервизора, миграцией нагрузок или пресейлом. В управленческом выводе явно отдели решения, доступные сейчас (распределение ответственности, подготовка вакансий и проверка компетенций), от решений, для которых нужны проектная загрузка, подтверждение рынка или калибровка оценки (постоянные ставки, офферы, повышение, обещанная экономия). Для каждого открытого решения назови недостающие данные и ближайший способ их получить. Если пользователь просит концепт матрицы, покажи фактическое пересечение «роль × грейд × компетенция» с целевыми уровнями и обязательными порогами: описания должностей и лестница грейдов сами по себе его не заменяют. Порядок построения и проверки — в `references/salary-benchmarking.md`.

## Official career-site verification

- Treat the employer’s current career catalog as discovery, then open the exact card and check the final URL, visible duties, application/archive state and any published pay. A redirect to a catalog or an HTTP 200 shell with no job description does not verify a vacancy. If duties or salary cannot be seen on an incomplete card, write “не удалось проверить,” not “не опубликовано.” Check `JobPosting` metadata for dates and compensation, but do not infer an original publication date if many unrelated cards emit the same current `datePosted`.

## Pitfalls

- **Registering after writing.** The ledger must be populated from tool output,
  not reconstructed from the draft — that reintroduces exactly the hallucinated
  -URL risk the numbering removes.
- **Renumbering mid-task.** Never hand-edit ids in a draft. Ids are ledger
  identities; if a draft cites `[4]`, `[4]` must stay that source. Run `reset`
  only between tasks.
- **Retyping URLs into the Sources block.** Always `render`. A hand-typed URL
  is an unverified claim.
- **Citing a search snippet as if you read the page.** A `web_search` description supports only what it literally says. Cite the extracted page when the claim needs the body — `web_extract` it first.
- **Over-citing.** Three ids on a sentence is the ceiling; a citation on every
  clause makes text unreadable and hides which source carries the load.
- **Citing the ledger in code/config artifacts.** Source comments belong in
  prose deliverables and doc headers, not inside generated code.
- **Parallel subagents.** Each subagent has its own working directory; point
  them all at one ledger with `--ledger` (or `HERMES_CITATION_LEDGER`) if their
  outputs get merged, otherwise their ids will collide.
- **Quoting from a snippet instead of the page.** Evidence quotes must come
  from the extracted page text, not a search-result description — `web_extract`
  first, save the text, then `quote --from` that file.
- **Paraphrasing into `quote --text`.** The verbatim check will reject it; the
  fix is to find the actual sentence, not to reword until something matches.
- **Using `[unverified]` as an escape hatch.** It marks the rare claim that
  genuinely cannot be sourced; if most sentences carry it, the task needed more
  retrieval, not more markers.
- **Hand-editing the Sources block.** Use `render --replace-in <draft>`; slicing
  the file yourself risks a stale or duplicated block that `verify` then flags.

## Verification

```bash
python "$S" verify report.md --strict --min-coverage 0.5
```

Green means: every `[n]` in the draft exists in the ledger, the Sources block
lists exactly the cited ids with the ledger's URLs, and the cited share of
source-bearing sentences meets the threshold. Read the warnings even when the
exit code is 0 — uncited registered sources usually mean a claim lost its
attribution during editing.
