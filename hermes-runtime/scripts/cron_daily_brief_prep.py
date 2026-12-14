from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import re

EVA_PYTHON = Path('/home/hermes/workspace/eva-data/.venv/bin/python')
if Path(sys.executable).resolve() != EVA_PYTHON.resolve():
    if not EVA_PYTHON.exists():
        raise SystemExit(f'Eva Python environment not found: {EVA_PYTHON}')
    os.execv(str(EVA_PYTHON), [str(EVA_PYTHON), __file__, *sys.argv[1:]])

import requests
import yaml

TZ = ZoneInfo('Europe/Moscow')
DAILY_OUT = Path('/home/hermes/.hermes/cron/output/329913efa98a')
REGISTRY_PATH = Path('/home/hermes/workspace/eva-daily-usefulness-registry.yaml')
WEATHER_URL = 'https://api.open-meteo.com/v1/forecast'
POOL_FAMILIES = frozenset({'work', 'learning', 'communication', 'finance', 'body', 'systems', 'digital', 'life-quality'})
RESOURCE_FAMILIES = frozenset({'video', 'audio', 'article', 'route', 'culture', 'tool'})


def validate_main_pool(registry: dict) -> None:
    """Reject a malformed weekly refresh before it can drive the daily selector."""
    items = registry.get('main_items', [])
    target = int(registry.get('settings', {}).get('pool_target', 0) or 0)
    if target and len(items) != target:
        raise ValueError(f'Daily main pool must contain exactly {target} items, got {len(items)}')
    ids = [item.get('id') for item in items]
    if any(not item_id for item_id in ids) or len(set(ids)) != len(ids):
        raise ValueError('Daily main pool contains missing or duplicate ids')
    kinds = [item.get('kind', 'action') for item in items]
    if any(kind not in {'action', 'resource'} for kind in kinds):
        raise ValueError('Daily main pool contains an unknown item kind')
    resources = [item for item in items if item.get('kind') == 'resource']
    if resources and len(resources) != 18:
        raise ValueError('A resource-enabled daily pool must contain exactly 18 resource cards')
    for item in items:
        family = item.get('family')
        if item.get('kind', 'action') == 'resource':
            if family not in RESOURCE_FAMILIES or not item.get('source_checked') or not item.get('url'):
                raise ValueError('Resource card misses a verified family, url, or source_checked flag')
        elif family not in POOL_FAMILIES:
            raise ValueError('Action card has an invalid family')


def extract_response(text: str) -> str:
    marker = '## Response\n\n'
    idx = text.rfind(marker)
    if idx == -1:
        return text.strip()
    return text[idx + len(marker):].strip()


def recent_output_files(limit: int) -> list[Path]:
    files = sorted(DAILY_OUT.glob('*.md'))
    return files[-limit:]


def recent_final_texts(limit: int) -> list[str]:
    return [extract_response(p.read_text(encoding='utf-8', errors='ignore')) for p in recent_output_files(limit)]


def normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r'\[[^\]]+\]\(https?://[^\)]+\)', ' ', text)
    text = re.sub(r'[^a-z0-9а-яё ]+', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def load_registry() -> dict:
    data = yaml.safe_load(REGISTRY_PATH.read_text(encoding='utf-8')) or {}
    data.setdefault('main_items', [])
    data.setdefault('small_items', [])
    data.setdefault('semantic_bans', [])
    data.setdefault('settings', {})
    validate_main_pool(data)
    return data


def item_tokens(item: dict) -> set[str]:
    toks = [t for t in normalize(item.get('text', '')).split() if len(t) >= 5]
    stop = {
        'сегодня', 'можно', 'потом', 'вечер', 'короткую', 'короткий', 'короткое',
        'сделала', 'сделать', 'открыла', 'открыть', 'проверила', 'проверить', 'ответила',
        'ответить', 'написала', 'написать', 'закрыла', 'закрыть', 'быстро', 'потом',
    }
    return {t for t in toks if t not in stop}


def allowed_items(items: list[dict], semantic_bans: list[str]) -> list[dict]:
    banned = [normalize(value) for value in semantic_bans if normalize(value)]
    allowed = []
    for item in items:
        text = normalize(item.get('text', ''))
        if any(ban in text for ban in banned):
            continue
        allowed.append(item)
    return allowed


def eligible_main_items(registry: dict, *, delivery: bool = False) -> list[dict]:
    items = allowed_items(registry.get('main_items', []), registry.get('semantic_bans', []))
    if not delivery:
        return items
    # No reliable personal activity or location signal is supplied by this job.
    return [item for item in items if item.get('scope') == 'universal']


def is_actionable_linked_item(item: dict) -> bool:
    """A supplementary link must describe an action, never merely advertise a reference."""
    text = item.get('text', '')
    if not item.get('has_link') or not re.search(r'\[[^\]]+\]\(https?://[^\)]+\)', text):
        return False
    action_markers = ('разбери', 'проверь', 'сравни', 'сделай', 'собери', 'пройди', 'открой', 'выбери')
    return any(marker in normalize(text) for marker in action_markers)


def eligible_small_items(registry: dict, precipitation_likely: bool) -> list[dict]:
    items = [
        item for item in allowed_items(registry.get('small_items', []), registry.get('semantic_bans', []))
        if is_actionable_linked_item(item)
    ]
    if precipitation_likely:
        items = [item for item in items if item.get('family') != 'walk']
    return items


def used_recent_ids(items: list[dict], recent_texts: list[str]) -> set[str]:
    haystack = normalize('\n'.join(recent_texts))
    used = set()
    for item in items:
        item_id = item.get('id', '')
        if item_id.replace('-', ' ') in haystack:
            used.add(item_id)
            continue
        if normalize(item.get("text", "")) in haystack:
            used.add(item_id)
            continue
        toks = sorted(item_tokens(item), key=lambda token: (-len(token), token))[:3]
        if len(toks) >= 2 and all(tok in haystack for tok in toks[:2]):
            used.add(item_id)
    return used


def recent_families(items: list[dict], recent_texts: list[str], cooldown: int) -> set[str]:
    recent_slice = recent_texts[-cooldown:] if cooldown > 0 else recent_texts
    used_ids = used_recent_ids(items, recent_slice)
    return {item.get('family') for item in items if item.get('id') in used_ids}


def choose_main(items: list[dict], recent_texts: list[str], day_seed: int, cooldown: int) -> dict | None:
    """Choose only a genuinely fresh main recommendation; never fall back to a repeat."""
    used_ids = used_recent_ids(items, recent_texts)
    used_families = recent_families(items, recent_texts, cooldown)
    fresh = [item for item in items if item['id'] not in used_ids and item.get('family') not in used_families]
    if not fresh:
        return None
    return min(fresh, key=lambda item: ((sum(ord(c) for c in item['id']) + day_seed) % 97, item['id']))


def choose_small(
    items: list[dict], recent_texts: list[str], day_seed: int, cooldown: int, main_item: dict | None,
) -> dict | None:
    """Choose only a fresh supporting recommendation; absence is better than a replay."""
    used_ids = used_recent_ids(items, recent_texts)
    used_families = recent_families(items, recent_texts, cooldown)
    main_tokens = item_tokens(main_item) if main_item else set()
    main_family = main_item.get('family') if main_item else None
    fresh = [
        item for item in items
        if item['id'] not in used_ids
        and item.get('family') not in used_families
        and item.get('family') != main_family
        and not (main_tokens & item_tokens(item))
    ]
    if not fresh:
        return None
    return min(fresh, key=lambda item: ((sum(ord(c) for c in item['id']) + day_seed + 17) % 97, item['id']))


def choose_pair(
    main_items: list[dict], small_items: list[dict], recent_texts: list[str], day_seed: int, cooldown: int,
) -> tuple[dict | None, dict | None]:
    main_item = choose_main(main_items, recent_texts, day_seed, cooldown)
    small_item = choose_small(small_items, recent_texts, day_seed, cooldown, main_item)
    return main_item, small_item


# WMO weather codes used by the Open-Meteo daily forecast.
WEATHER_CONDITIONS = {
    0: 'ясно', 1: 'малооблачно', 2: 'переменная облачность', 3: 'пасмурно',
    45: 'туман', 48: 'туман с изморозью',
    **dict.fromkeys((51, 53, 55), 'возможна морось'),
    **dict.fromkeys((56, 57), 'возможна переохлаждённая морось'),
    **dict.fromkeys((61, 63, 65, 80, 81, 82), 'возможен дождь'),
    **dict.fromkeys((66, 67), 'возможен ледяной дождь'),
    **dict.fromkeys((71, 73, 75, 77, 85, 86), 'возможен снег'),
    **dict.fromkeys((95, 96, 99), 'возможна гроза'),
}
DAILY_WEATHER_FIELDS = ('temperature_2m_min', 'temperature_2m_max', 'weather_code')


def render_weather(payload: dict, today: str) -> tuple[str, bool]:
    if payload['timezone'] != TZ.key:
        raise ValueError('Unexpected forecast timezone')
    daily = payload['daily']
    if daily['time'] != [today]:
        raise ValueError('Expected one forecast for the requested Moscow date')
    units = payload['daily_units']
    if any(units[key] != '°C' for key in DAILY_WEATHER_FIELDS[:2]):
        raise ValueError('Expected temperatures in Celsius')
    (low,), (high,), (code,) = (daily[key] for key in DAILY_WEATHER_FIELDS)
    if not all(type(value) in (int, float) and -90 <= value <= 60 for value in (low, high)) or low > high:
        raise ValueError('Invalid daily temperatures')
    if type(code) is not int or code not in WEATHER_CONDITIONS:
        raise ValueError('Unknown daily weather code')

    def degrees(value: float) -> str:
        rounded = round(value)
        return f'{rounded:+d}'.replace('-', '−') if rounded else '0'

    temp = f'{degrees(low)}…{degrees(high)}' if round(low) != round(high) else f'около {degrees(low)}'
    return f'В Москве {temp} °C, {WEATHER_CONDITIONS[code]}.', code >= 51


def fetch_weather_summary(today: str) -> dict:
    try:
        response = requests.get(WEATHER_URL, params={
            'latitude': 55.7558, 'longitude': 37.6173, 'timezone': TZ.key,
            'start_date': today, 'end_date': today,
            'daily': ','.join(DAILY_WEATHER_FIELDS), 'temperature_unit': 'celsius',
        }, timeout=10)
        response.raise_for_status()
        line, precipitation_likely = render_weather(response.json(), today)
    except (requests.RequestException, KeyError, TypeError, ValueError):
        line = 'Погода в Москве: прогноз сейчас не удалось подтвердить.'
        precipitation_likely = True  # Skip weather-dependent routes on unknown conditions.
    return {'url': WEATHER_URL, 'weather_line': line, 'precipitation_likely': precipitation_likely}


def main() -> None:
    now = datetime.now(TZ)
    today = now.date().isoformat()
    weekday = now.strftime('%A')
    registry = load_registry()
    settings = registry.get('settings', {})
    recent = recent_final_texts(int(settings.get('recent_window', 14)))
    preview_count = int(settings.get('preview_count', 7))
    cooldown = int(settings.get('same_family_cooldown', 4))
    weather = fetch_weather_summary(today)
    seed = now.date().toordinal()

    delivery = "--deliver" in sys.argv[1:]
    main_items = eligible_main_items(registry, delivery=delivery)
    small_items = eligible_small_items(registry, weather['precipitation_likely'])
    if not main_items:
        raise RuntimeError('Daily registry has no valid main candidates after semantic bans')
    main_item, small_item = choose_pair(main_items, small_items, recent, seed, cooldown)

    if delivery:
        if main_item is None:
            return
        print(f"Доброе утро, Миша!\n\n{render_day_line(now, weekday, weather['weather_line'])}\n\n{main_item['text']}")
        return

    print('DAILY_CONTEXT')
    print(f'today: {today}')
    print(f'weekday: {weekday}')
    print('timezone: Europe/Moscow')
    print('\nWEATHER_SOURCE')
    print(f"- url: {weather['url']}")
    print(f"- weather_line: {weather['weather_line']}")
    print('\nRECENT_FINAL_TEXTS')
    for idx, text in enumerate(recent[-preview_count:], start=1):
        compact = ' | '.join([line.strip() for line in text.splitlines() if line.strip()][2:])
        print(f'- recent_{idx}: {compact}')
    print('\nDAY_LINE_RENDERED')
    print(render_day_line(now, weekday, weather['weather_line']))
    print_availability(main_item, small_item, registry)


def render_day_line(now, weekday, weather_line):
    ru_weekdays = {
        'Monday': 'Понедельник', 'Tuesday': 'Вторник', 'Wednesday': 'Среда',
        'Thursday': 'Четверг', 'Friday': 'Пятница', 'Saturday': 'Суббота', 'Sunday': 'Воскресенье'
    }
    month_names = {
        1: 'января', 2: 'февраля', 3: 'марта', 4: 'апреля', 5: 'мая', 6: 'июня',
        7: 'июля', 8: 'августа', 9: 'сентября', 10: 'октября', 11: 'ноября', 12: 'декабря'
    }
    return f"{ru_weekdays.get(weekday, weekday)}, {now.day} {month_names[now.month]}. {weather_line}"


def print_availability(main_item, small_item, registry):
    print('\nRECOMMENDATION_AVAILABILITY')
    print(f"- main_fresh: {str(main_item is not None).lower()}")
    print(f"- small_fresh: {str(small_item is not None).lower()}")
    print(f"- no_fresh_recommendations: {str(main_item is None and small_item is None).lower()}")
    if main_item:
        print('\nSELECTED_MAIN')
        print(f"- id: {main_item['id']}")
        print(f"- family: {main_item['family']}")
        print(f"- has_link: {str(bool(main_item.get('has_link'))).lower()}")
        print(f"- text: {main_item['text']}")
        print('\nSELECTED_MAIN_RENDERED')
        print(main_item['text'])
    if small_item:
        print('\nSELECTED_SMALL')
        print(f"- id: {small_item['id']}")
        print(f"- family: {small_item['family']}")
        print(f"- has_link: {str(bool(small_item.get('has_link'))).lower()}")
        print(f"- text: {small_item['text']}")
        print('\nSELECTED_SMALL_RENDERED')
        print(small_item['text'])
    print('\nANTI_REPEAT_RULES')
    print('- Не повторяй свежие идеи из recent outputs.')
    print('- Не давай main и small из одного семейства.')
    print('- Не перефразируй abstract-management мысли.')
    print('- Если linked-item выбран, ссылка уже встроена в текст и не должна теряться.')
    print('- Не подменяй полезность случайной ссылкой: linked-item выбирай только когда он сам уместен.')
    print('\nSEMANTIC_BANS')
    for value in registry.get('semantic_bans', []):
        print(f'- {value}')


if __name__ == '__main__':
    main()
