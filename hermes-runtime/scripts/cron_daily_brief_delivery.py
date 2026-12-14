import runpy
import sys
from pathlib import Path

sys.argv.append('--deliver')
runpy.run_path(str(Path(__file__).with_name('cron_daily_brief_prep.py')), run_name='__main__')
