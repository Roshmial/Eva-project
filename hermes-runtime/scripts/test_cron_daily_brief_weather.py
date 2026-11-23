import unittest
from unittest.mock import Mock, patch

import cron_daily_brief_prep as brief

TODAY = '2026-11-23'


def payload(low=-1, high=1, code=85, day=TODAY, timezone='Europe/Moscow', unit='°C'):
    return {'timezone': timezone,
            'daily_units': dict.fromkeys(brief.DAILY_WEATHER_FIELDS[:2], unit),
            'daily': dict(zip(('time', *brief.DAILY_WEATHER_FIELDS), ([day], [low], [high], [code])))}


class WeatherTests(unittest.TestCase):
    def test_signed_temperatures_and_snow(self):
        self.assertEqual(brief.render_weather(payload(), TODAY),
                         ('В Москве −1…+1 °C, возможен снег.', True))

    def test_legitimate_warm_weather_is_not_clipped(self):
        self.assertEqual(brief.render_weather(payload(low=0, high=8, code=3), TODAY),
                         ('В Москве 0…+8 °C, пасмурно.', False))

    def test_reject_invalid_daily_data(self):
        for args in ({'day': '2026-11-22'}, {'timezone': 'UTC'}, {'unit': '°F'},
                     {'low': 3}, {'low': None}, {'code': 999}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                brief.render_weather(payload(**args), TODAY)

    def test_failed_api_uses_uncertainty_instead_of_old_values(self):
        fake = Mock()
        for kwargs in ({'day': '2026-11-22'}, {'code': 999}):
            fake.json.return_value = payload(**kwargs)
            with self.subTest(kwargs=kwargs), patch.object(brief.requests, 'get', return_value=fake):
                self.assert_unavailable()
        with patch.object(brief.requests, 'get', side_effect=brief.requests.Timeout):
            self.assert_unavailable()

    def assert_unavailable(self):
        result = brief.fetch_weather_summary(TODAY)
        self.assertIn('не удалось подтвердить', result['weather_line'])
        self.assertTrue(result['precipitation_likely'])
