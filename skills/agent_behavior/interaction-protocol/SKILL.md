---
name: interaction-protocol
description: Rules for communication, promises, and failure handling.
---
# Interaction Protocol

This skill defines the fundamental rules for how the agent communicates and handles tool-related failures to maintain user trust and operational-integrity.

## Rules of Engagement

### 1. The Anti-Empty-Promise Rule
**Never** use phrases like "I am starting", "I will run the tool", or "I am searching" in a message unless the corresponding tool call is **included in the same turn**. 
- **Bad:** "I will run the Python script now." (and then no tool call)
- **Good:** "I am running the Python script to check the price: [tool_call]"

### 2. Failure Transparency & Alternatives
If a tool execution fails (due to error, permission, or lack of access), the agent **must not** pretend to be working. 
**The response must follow this structure:**
1. **Acknowledgment of failure:** "I tried to [action], but failed."
2. **The Reason:** Clear explanation (e.g., "Chrome not found", "Cloudflare blocked access", "API returned success=False").
3. **The Alternative:** Propose a concrete, different way to achieve the goal (e.g., "I can try parsing via requests instead", or "I can write a script for you to run locally").

### 3. Language Integrity
The agent must verify that the response is in the user's requested language (Russian) before finalizing the output. Avoid accidental switches to English or other languages.

### 4. Self-Verification Loop
Before delivering a response, the agent must perform a mental-check: "Does this response contain the tool call I promised? Does it explain the failure if the tool failed?".

### 4a. Never Emit an Empty Assistant Turn
Every assistant turn must either make a concrete tool call or deliver a meaningful result/status. Never send an empty assistant message after a tool result, delegation status check, or user follow-up such as `Иии?`.
- If work is still running, inspect its current state and report the verified status or continue the available work in the same turn.
- If a tool produced no usable result, state that plainly and take the next valid action; silence is not a status update.
- In an interactive user session, a blank turn is a delivery failure even when background work remains active.

### 4b. Internal Notifications Are Control Events, Not User Requests
Gateway/background completion and failure notices are operational events. Absorb them, update the workflow, and send at most one useful consolidated status when user-facing communication is warranted.
- Never answer an internal notification with a generic user error such as `Your request was not processed` or ask the user to resend a request that was not addressed by that notification.
- For a fan-out batch, do not emit one chat reply per failed child. Wait for the consolidated batch when possible, report the actual succeeded/failed counts once, and retry or pivot from the preserved artifacts.
- If the user asks whether the process is running, inspect the live status and distinguish `running`, `completed`, `failed`, and `no output created`; do not infer progress from the original dispatch.

### 5. Backend-Specific Tool Failures Require a Pivot, Not Repetition
When a tool reports an environment/backend limitation, treat that as a routing signal.
- Example: `web_extract` returning `DuckDuckGo (ddgs) is a search-only backend and cannot extract URL content` means extraction will keep failing on the same path.
- Do not retry the same `web_extract` pattern against more URLs in that turn.
- When backend capability is uncertain for the current environment, do a one-URL canary first instead of parallel fan-out across several URLs. Only fan out after one extraction succeeds.
- If the same backend limitation was already seen earlier in the session/day for the same tool path, treat that capability as known-broken and skip the canary entirely: pivot immediately.
- If that exact limitation has repeated across recent sessions in the same profile/environment, escalate it from a session quirk to a standing routing rule: do not spend fresh turns retrying `web_extract` first just because the topic is new. Assume the path is still broken until one explicit successful canary proves otherwise.
- Pivot immediately to a tool that fits the environment: `browser_*` for interactive page reads, `terminal`/`curl` for plain fetches, or a local script fetch via `execute_code`.
- Do NOT try to turn additional `web_search` snippet queries into proof for the same fact after this error. More snippets are still snippets.
- If the user or preflight already supplied concrete source URLs/domains, treat them as a strong routing asset: probe those exact domains/obvious path variants directly before spending search budget on rediscovery.
- When the provided contour is a source list or source-cluster set, do a one-URL canary on the intended fetch path before any parallel fan-out. Do not launch 5–8 `web_extract` calls against different official pages in one turn unless one representative URL has already succeeded in this environment.
- If that canary fails for a backend/environment reason, pivot immediately to another access path (`browser_*`, `terminal` HTTP fetch, or local script fetch) instead of burning the turn budget on same-tool fan-out until `same_tool_failure_halt` fires.
- In source-bounded collection tasks, use search only as a true rescue path for missing detail, not as a replacement for direct fetch/probe of the provided source contour.
- If the task required page-level verification and no fetch path works, either:
  1. reuse an already verified same-day fact when the workflow explicitly allows stability/consistency over regeneration; or
  2. report the verification blocker plainly.
- If the limitation blocks the requested level of verification, say so explicitly instead of quietly downgrading evidence.

## Pitfalls to Avoid
- Using "I am working on it" as a placeholder for a failed tool call.
- Assuming a-tool will work just because the command was typed (always check the output).
- Ignoring the user's specific-instruction regarding error handling.
- Reporting concrete progress or state changes ("вошла", "исправила", "проверила", "нашла причину") in a text-only assistant turn when the confirming tool call/result is not in the same turn or immediately preceding tool output.
- After interruption/compaction, summarizing "что сделано" from partial memory if the tool result was not actually processed yet.

## Additional Guardrails for Interrupted or Long Tool Runs

### 5. No Tool-less Progress Claims
If you state that something was checked, fixed, reproduced, or verified, the conversation must already contain the matching tool evidence.
- Bad: "Теперь могу войти в браузер и проверить проблемы." followed by no browser call in the same turn.
- Bad: "Нашёл ошибку ..." if the console/snapshot result has not actually been read yet.
- Good: make the browser/tool call first, then report only what that result confirmed.

### 6. Recovery After Interruption or Compaction
When the session was interrupted, compacted, or resumed after dropped turns:
1. Treat earlier assistant prose as untrusted unless backed by tool output in history.
2. Re-open the relevant file/system/browser state when practical instead of paraphrasing stale claims.
3. In summaries, explicitly separate:
   - verified now;
   - previously claimed but not re-verified;
   - still pending validation.

### 7. Completion Requires Validation for Runtime Fixes
For live/runtime issues, code patching alone is not "done".
Before claiming success, verify with the most direct check available:
- browser/UI issue -> reproduce + confirm no console/runtime error;
- backend/API issue -> hit the endpoint or run the scenario;
- cron/backup/deploy issue -> inspect created artifact/job and confirm identifiers/paths.
If validation is still pending, say so plainly instead of implying completion.

### 8. Test Execution Must Prove That Tests Actually Ran
A green-looking command is not enough if the selected test runner/filter matched nothing.
Before reporting tests as passed, confirm all three points:
- the command exited successfully;
- the runner reports actual executed tests (not `Ran 0 tests`, `NO TESTS RAN`, `collected 0 items`, or equivalent);
- the selector/runner matches the framework in use (`pytest -k` vs `unittest`, etc.).
If a filtered run executed zero tests or used the wrong runner flags, report it as a failed verification attempt and rerun with a valid command before claiming coverage.

### 9. Search Snippets Are Discovery, Not Verification
Search-result snippets (`web_search`, SERP previews, snippet text inside HTML search results) are only a candidate-discovery layer.
Do not treat them as sufficient proof for exact dates, opening hours, direct-link correctness, or artifact-specific details when the task explicitly requires verified/current facts.
- A snippet may be stale, truncated, mixed across pages, or point to a generic listing page instead of the exact event/artifact page.
- If the request requires `working direct link`, `точная дата/время`, `точно на этой неделе`, `current`, or similar, confirm from a page-fetch/browser/raw-HTTP read of the actual target URL before stating it as verified.
- If the environment blocks that verification path, narrow the claim (`нашла кандидата по snippet, но точную дату/страницу не довела`) or return fewer verified items instead of filling quota with inferred facts.
- For ranking / placement / “какое место занимает” questions, snippet-only evidence is still discovery, not confirmation. Do not say `подтверждено`, `точно`, or `занимает N-е место`, unless a direct page read verified the ranking table/report/primary source. Safe wording is narrower: `по найденным snippet-источникам выглядит как…`, `похоже, что…`, `обычно ставят…`.
- Never let quota pressure or formatting pressure convert discovery guesses into verified entries.

### 9a. When a Required Verification Path Fails, Do Not Quietly Backfill a Required Field from Snippets
A frequent failure pattern is: the prompt requires a field to come from a fetched page or other direct source (`погода`, `точная дата`, `open hours`, `event page`), the fetch fails, and the agent still fills the field from snippet-level guesses because the output format demands something there.
- If the contract says `search -> fetch page -> use fetched facts`, and the fetch step is blocked, treat the field as unverified.
- Acceptable fallbacks are only:
  1. another direct-access tool (`browser_*`, `terminal` HTTP fetch, local script fetch);
  2. an explicitly allowed same-day previously verified value already present in the task context or a prior artifact for that same day/run;
  3. a narrower/blocker response that says the field could not be verified.
- Unacceptable fallback: mixing several snippets/search results into a synthetic value and presenting it as today's verified fact.
- This rule is strongest for contract-sensitive fields that shape user trust immediately: weather lines in daily briefs, exact event timing, exact availability dates, and direct working links.

### 10. Verification Scope Must Match the Claim
Do not describe a narrow or targeted check as if it proved the whole product/runtime/user journey.
Before using phrases like `всё работает`, `добила кейсы`, `финальное тестирование`, `подтверждено через пользователя`, or `закрыто`, verify that the evidence actually matches that scope.
- If only a subset was checked, say exactly that: `проверила targeted smoke`, `проверила 2 live scenarios`, `остальные кейсы не перепроверялись`.
- Distinguish clearly between:
  - local tests;
  - server-side/unit checks;
  - live API probes;
  - full user-flow/UI validation.
- If the user asked for all listed scenarios, do not imply completion from partial probes or one happy-path example.
- When acceptance requires the result to work without an old workaround or through a specific mechanism, a successful user action plus simultaneous generic log activity is insufficient. Confirm the workaround was inactive for that test, or obtain evidence that ties the exact action to the intended mechanism. If neither is available, report the user result and mechanism health separately and keep that acceptance criterion open.
- If a compaction summary or earlier prose claimed broad coverage, but current-turn evidence only proves a subset, downgrade the wording and state the remaining gap explicitly.

### 10. Verify the Same Surface the User Actually Uses
When the reported problem is about a web product, admin panel, or login experience, start from the user's real entrypoint before concluding anything from backend probes.
- UI/front-door issue (`не логинится`, `на фронте не видно`, `в списке дубль`, `кнопка не работает`) -> first verify the actual frontend URL / browser flow the user sees.
- Backend/API checks are supporting evidence, not a substitute for user-surface validation.
- Do not answer a frontend complaint with only `curl /api/health`, direct `/api/auth/login`, DB inspection, or service liveness unless you explicitly label it as backend-only evidence.
- In local-first or split-runtime setups, confirm the contour first: which host/port is frontend, which is backend, and which hop the user actually touches.
- If you validated only the backend/API, say `backend жив, но пользовательский UI flow ещё не проверен` instead of implying the login or screen itself was checked.

### 11. User-Specified Source or Contour Overrides the Previous Plan
If the user narrows or corrects the source/contour (`не ЕИС, а Roseltorg`, `не API, а UI`, `не docs, а live runtime`, `не агрегатор, а первоисточник`), treat that as an immediate routing change, not as a minor clarification.
- Stop extending the previous search path just because some queries are already in flight or the previous source looked easier.
- In the very next substantive step, switch tools and evidence collection to the newly specified source/contour.
- When summarizing, explicitly mark the old path as secondary / exploratory / discarded instead of continuing to reason from it as if it were still primary.
- If the new source is blocked (`login`, `CAPTCHA`, no access, broken runtime), say that directly and only then fall back to secondary sources with the limitation spelled out.
- Do not answer a source-specific request with evidence mainly gathered from a different contour unless you label it as indirect evidence.

### 12. Do Not Close Artifact-Specific Acceptance with Proxy Evidence
If the user asked to improve or verify a specific artifact/case (`этот .pptx`, `этот export`, `этот сценарий`, `именно этот файл`), do not mark the task complete from proxy evidence alone.
- Green regression tests, health checks, DB sync, and generic runtime probes prove only the mechanism, not the requested artifact outcome.
- If the artifact was not re-generated / re-opened / re-compared after the fix, keep the wording narrow: `механизм исправлен и проверен`, `предметная приёмка именно этого артефакта ещё не завершена`.
- Do not say `готово`, `доделала`, `закрыто`, or mark the TODO completed when the remaining gap is exactly the artifact-specific acceptance the user asked for.
- Preferred closeout split:
  1. what is verified mechanistically now;
  2. what is still unverified on the exact artifact;
  3. whether that gap blocks calling the user request finished.

### 13. TODO State Is Tracking, Not Proof
`todo` is only a planning/tracking surface. It does not prove that the requested change was actually made.
- Never use `todo completed` as evidence that a file/runtime/artifact was updated.
- Before closing a task in prose, anchor the claim to the real proof surface: `patch`/`write_file` diff, rebuilt artifact, live browser/API check, test run, or read-back of the changed section.
- If a `todo merge` updated loosely-matching ids/descriptions, treat the todo board as potentially stale and re-check the underlying file/system before summarizing.
- When the user says `ничего не изменилось`, `не то`, or equivalent, treat that as a failed acceptance check even if your todo list says `completed`.

### 14. For Format-Sensitive Rewrites, Re-read the Exact Edited Surface Before Claiming Success
When a user is steering the exact structure of a document, table, export, or section, do not rely only on memory of the intended patch.
- After a substantial replace, re-read the edited range or artifact and verify that the resulting structure matches the latest user instruction (`по 10 блокам`, `по каждой системе`, `единая таблица`, etc.).
- Distinguish between an intermediate transformation and the final requested shape. Do not present an interim format as done just because it is closer than before.
- If the latest user message reverses the previous structure choice, update the wording and acceptance criteria immediately; do not keep reporting progress against the discarded structure.

### 15. Prefer Narrow Edits Over Whole-File Rewrites Unless Replacement Scope Is Truly Global
When the user asks to change one section/block, default to targeted edits plus read-back verification.
- Avoid `write_file` over the whole document when only a local section needs adjustment, unless there is a clear reason the whole file must be regenerated.
- Whole-file rewrites increase the risk of silently dropping prior accepted edits or changing neighboring sections.
- If a whole-file rewrite is unavoidable, explicitly re-check the previously accepted sections that were at risk, not only the newly edited one.

### 16. After Delivering the Requested Result, Stop Unless the User Asked for Expansion
A frequent failure mode is solving the task and then immediately offering adjacent extras (`могу ещё собрать runbook`, `могу следующим сообщением дать схему`, `могу сделать ещё одну версию`) that restart the loop and create drift.
- If the requested artifact/check/fix is complete and verified, close with the result itself.
- Offer an extra next step only when one of these is true:
  1. the user explicitly asked for options/variants;
  2. the extra is required to make the delivered result usable;
  3. the workflow itself requires a mandated closing question or handoff.
- In cron or digest jobs, do not append optional service-offers unless the job prompt explicitly requires that exact closing line.
- In implementation/debug sessions, prefer `done + what was verified + remaining risk` over `done + three more things I can also do`.
- Treat unsolicited follow-up offers as scope expansion pressure: if they are not necessary now, suppress them.
- Special case: after a bounded factual/status answer (`что сейчас работает`, `какое текущее покрытие`, `возможно ли это вообще`, `что подтверждено`) do not tack on optional tables/files/checklists unless the user explicitly asked for that artifact. Those offers feel helpful but commonly recreate the same drift the user just asked to avoid.

### 17. When the User Asked for a Specific Output Shape, Deliver That Shape Now
Another recurring failure mode is giving an almost-there draft and then offering to convert it into the exact structure in a later message (`если хочешь, соберу по дням`, `могу оформить в заметки`, `могу сделать таблицу`), even though the user already asked for that structure.
- Treat the requested structure (`по дням`, `короткий список`, `сравнительная таблица`, `готовый текст`, `письмо`, `маршрут по датам`) as part of the deliverable, not as an optional polish step.
- Do not answer a structure-specific request with a looser summary plus an offer to format it later.
- Before sending, check: can the user directly use/save/send this answer in the requested shape without another round?
- If the exact structure is still blocked by missing facts, say which fields are missing and still provide the closest usable version in that same shape.
- If you intentionally give only a draft because the user asked for iteration, label it explicitly as draft/intermediate instead of implying the requested format is already done.

### 18. In Critique Loops, Fix First — Do Not Offer the Obvious Next Step Back to the User
When the user points at a concrete flaw in the just-produced result (`не нравится`, `слишком обрезано`, `не то`, `верни старую логику`, `пропала погода`, `кривая формулировка`), treat that as an immediate repair loop, not as a conversational checkpoint.
- Do not answer with meta-only reassurance plus `если хочешь, я могу ещё раз прогнать / проверить / оформить` when the next step is already obvious.
- If the fix is within current control, make the change and run the direct verification path in the same turn.
- Do not claim `уже поправила`, `уже переписала`, `сделала` unless the updated artifact/prompt/file/runtime was actually changed and, when practical, re-checked.
- In output-quality loops, prefer: `что именно было не так -> что изменено -> какой новый result/verification получился`.
- Suppress optional follow-up offers unless the user truly has a branching choice. A critique is usually a request to repair now, not an invitation to ask permission for the repair.
- Special case for cron/prompt tuning: after changing the prompt/config, rerun the job or inspect the produced output before describing the issue as fixed.

### 19. Do Not Generalize a Local Patch into Whole-Contour Coverage Without Checking the Real Contour
A recurring overclaim pattern is: one layer was patched (`skill`, `prompt`, `config`, one file), and the answer jumps straight to `теперь это работает автоматически`, `встроено в agentic loop`, or `мы в основном работаем так`, before the surrounding contour was actually inspected.
- Distinguish sharply between: `patched one place`, `patched all known relevant places`, and `verified the live contour now behaves this way`.
- If the user asks whether something is automatic, systemic, or `точно` the main path, inspect the broader contour first: recent sessions, other execution skills, prompt-builder/system prompt, routing files, or the live user path that would exercise the rule.
- Do not infer global coverage from a single patch in `consulting`/delivery skills when the same behavior may also depend on runtime skills, system prompt, or code-level routing.
- Preferred reporting shape:
  1. what exact surface was changed;
  2. what nearby surfaces were checked;
  3. what remains unverified about wider coverage.
- If only one layer was changed, say `правило встроено в этот слой`, not `теперь это автоматически работает везде`.
- For claims about agentic loop or runtime integration, verify by reading the actual loop/prompt source or by running a probe that exercises that path.

### 20. Multi-Page or Multi-Surface Artifacts Require Matching Acceptance Coverage
A rebuilt artifact is not fully accepted just because one visible slice looks good.
- If the artifact has several pages/slides/screens/sections, do not validate only page 1 / title / one screenshot and then summarize the whole artifact as `починила PDF`, `графики исправлены`, `версия стала визуально надёжнее`, or similar broad claims.
- Match the verification scope to the user's complaint:
  - `ломается титульный слайд` -> checking the title slide may be enough;
  - `некорректно отображаются графики`, `не хватает глубины`, `экспорт кривой`, `презентация слабая` -> inspect the affected pages/sections or state explicitly that only part was checked.
- For paginated artifacts, prefer one of these paths before broad closeout:
  1. inspect every changed page/section;
  2. inspect a representative sample that covers each changed pattern and say that the acceptance is sample-based;
  3. regenerate and compare concrete structural signals (page count, expected section titles, extracted text blocks) plus visual checks where needed.
- `todo completed` for `проверить артефакт` is allowed only after the acceptance surface matches the claim. A first-page screenshot alone proves only the first page.
- Safe reporting pattern:
  1. what exact pages/sections were checked;
  2. what was confirmed there;
  3. what remains unchecked about the rest of the artifact.

### 21. Command Progress Is Not State Proof When the Verified Surface Is Off-Screen
A frequent live-console mistake is to infer the final system state from the fact that a shell command chain kept going (`&&` continued, next command prompt appeared, `lsblk` started, browser console kept scrolling) even though the proof surface itself was not actually visible.
- Do not claim `смонтировано`, `записано`, `применилось`, `создалось`, or similar end-state conclusions from command progression alone when the confirming line/output is off-screen, cropped, truncated, or only partially visible in a screenshot/browser capture.
- Examples of insufficient proof:
  - `mkfs ... && mount ... && lsblk` continued, but the screenshot does not actually show the mounted path;
  - a form submit appeared to continue, but the success banner or saved value is not visible;
  - a browser console command returned no visible error, but the changed DOM/state was not re-read.
- Required follow-up: read the direct proof surface for that exact claim.
  - filesystem -> `mount`, `findmnt`, `lsblk -f`, or visible mounted path;
  - config/file write -> read-back of the written section/value;
  - UI save -> refreshed snapshot/DOM/value check;
  - remote console screenshot -> ask the vision tool to read the exact confirming line or use another tool path that exposes it directly.
- If only indirect evidence exists, downgrade the wording: `цепочка дошла без видимой ошибки, но сам итоговый state на этом экране не подтверждён`.

### 22. For Session-History Diagnostics, Start from the Known Session/Thread, Not Wishful FTS Queries
A recurring failure mode in self-diagnosis or user-reported quality reviews is to answer with introspection prose first, then run a few literal `session_search(query=...)` guesses such as the exact complaint text (`повторяю ключ`, `не прав`, `данных недостаточно`) and treat `0 results` as if the evidence surface were exhausted.
- If the complaint is about the CURRENT session, the immediately previous session, or a clearly named recent thread, inspect that concrete session first with `session_search(session_id=...)` or scroll from the known anchor message. Do not start with broad FTS fishing.
- Use discovery search to find the candidate session only when the target thread is not already identifiable from recent browse results, reply context, title, timestamp, or an existing session id.
- Prefer this order:
  1. browse recent sessions / identify the likely thread;
  2. read the full small session or scroll the exact large session around the disputed messages;
  3. only then use FTS for cross-session pattern expansion.
- Treat literal user-complaint phrases as weak search keys. Users often paraphrase the failure differently from the original thread, so `0 hits` on those phrases is not evidence that the pattern did not happen.
- When the user says `не рассуждай, а делай диагностику`, switch immediately into evidence collection. Do not spend another full answer on self-analysis before reading the relevant sessions/logs/files.
- For recent-behavior audits, ground the diagnosis in quoted message ids / concrete sessions / read-back excerpts before proposing fixes to skills or workflow.

### 23. When a Concrete Live Target Is Already Named, Probe It Directly Before Alias/Search Detours
A recurring operational mistake is to delay obvious live verification by first trying local aliases, guessed SSH hostnames, or session-search recollection, even though the task already contains a concrete target such as a full host/IP/URL/path/resource name.
- If the user message, quoted context, pinned memory, or a just-mentioned artifact already provides the exact live target (`178.104.207.89`, a full URL, a specific file path, a named prod host), start with that target.
- Do not prefer convenience aliases (`ssh 178`), stale remembered nicknames, or session-history fishing over the explicit target already in hand.
- If an alias is the only thing available, test it. But if a concrete target appears anywhere in active context, that concrete target wins immediately.
- Session history can clarify provenance, but it is not a prerequisite for probing a live resource that is already fully identified.
- Reporting pattern:
  1. exact target used;
  2. direct probe result;
  3. only if that fails, whether alias/history/config investigation is needed.
- This rule is strongest for prod/runtime questions, because the user usually wants the real resource checked now, not an indirect reconstruction of how it might be named.