import os

from celery import Celery
from celery.schedules import crontab

# Windows specific fixes
if os.name == 'nt':
    os.environ.setdefault('FORKED_BY_MULTIPROCESSING', '1')
    import multiprocessing
    try:
        multiprocessing.set_start_method('spawn', force=True)
    except RuntimeError:
        pass

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tracker.settings')

app = Celery('tracker')

# All Celery configuration lives in Django settings (CELERY_* namespace),
# which in turn reads broker/backend URLs from .env — nothing hardcoded.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Periodic tasks (Celery Beat)
app.conf.beat_schedule = {
    'fetch-kse100-every-minute': {
        'task': 'assets.tasks.fetch_kse100_data',
        'schedule': crontab(minute='*/1'),
    },
    'fetch-gold-silver-every-5-minutes': {
        'task': 'assets.tasks.fetch_gold_silver_prices',
        'schedule': crontab(minute='*/5'),
    },
    'fetch-bitcoin-every-2-minutes': {
        'task': 'assets.tasks.fetch_bitcoin_price',
        'schedule': crontab(minute='*/2'),
    },
    'cleanup-old-data-daily': {
        'task': 'assets.tasks.cleanup_old_data',
        'schedule': crontab(hour=0, minute=0),
    },
    'update-portfolio-values-every-5-minutes': {
        'task': 'assets.tasks.update_portfolio_values',
        'schedule': crontab(minute='*/5'),
    },
    'calculate-technical-indicators-hourly': {
        'task': 'assets.tasks.calculate_technical_indicators',
        'schedule': crontab(minute='0'),
    },
    'fetch-market-news-hourly': {
        'task': 'assets.tasks.fetch_market_news',
        'schedule': crontab(minute='30'),
    },
    'fetch-oil-prices-every-5-minutes': {
        'task': 'assets.tasks.fetch_oil_prices',
        'schedule': crontab(minute='*/5'),
    },
}

app.autodiscover_tasks()
