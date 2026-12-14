---
name: hh-vacancy-verification
description: Use when checking HH vacancies. Verify exact cards.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Research, Jobs, Verification]
    related_skills: [grounded-citations]
---

## When to Use

Use for salary research that requires direct, dated hh.ru vacancy evidence.

For employer-owned career pages and Habr Career metadata, see `references/employer-career-cards.md`.

## getmatch direct cards

- Fetch the exact `/vacancies/<id>-<slug>` page. Dates may be absent from visible text and from JSON-LD: decode the `self.__next_f.push(...)` React payload and read `initialVacancy.published_at`, `id`, `is_active`, `location_items`, `seniorities`, `salary_taxes`, and `salary_is_total`. Check the canonical URL, visible heading and pay line against that same object. Treat `published_at` as the date the card currently stores, not proof of first posting; preserved IDs can be republished. Keep Russia-only remote separate from an explicit Moscow option, and flag contradictions between grade, experience and duties instead of regrading from title alone.

## Workflow

- If the public HH API returns 403 or the browser is unavailable, fetch the public `https://hh.ru/search/vacancy` HTML and parse its `template#HH-Lux-InitialState` as JSON. Use `vacancySearchResult.vacancies` for discovery, `area=113` for Russia, and `only_with_salary=true` for a paid sample. Query narrow titles with `NAME:`, but also run unfiltered queries to surface high-fit listings without published pay.
- Fetch each exact `/vacancy/<id>` link separately; use `vacancyView.vacancyFull.vacancy` for `publicationTimeIso`, `status.archived`, `area`, `compensation`, `workFormats` and `description`. Archived cards may lack the rendered description element while the same direct response still contains the original `description`. Verify the ID matches the URL; publication date and archive date are different and reposts can update the publication date. Cross-check actual work location against the address and description: the regional hostname and the card's search area can both differ from the actual office or remote territory.
- Use indexed search to discover historical IDs because HH's live search is not an archive. Never use a search snippet to fill a missing field. Treat one-sided salaries as one-sided, a missing salary as undisclosed, and contingent bonuses as contingent; never turn a similar vacancy into a precise match or a short sample into a market range.
