"""
Seed the database with demo data so the dashboard has something real to show.
Run:  python manage.py seed_demo_data
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User

from assets.models import (Asset, PriceHistory, UserPortfolio,
                           PortfolioHolding, Watchlist)

SEED = 42

# symbol -> (name, type, currency, baseline price, daily volatility)
ASSETS = {
    'KSE100': ('KSE-100 Index', 'INDEX', 'PKR', 154_000, 0.006),
    'BRENT':  ('Brent Crude',   'COMMODITY', 'USD', 63.5,  0.018),
    'WTI':    ('WTI Crude',     'COMMODITY', 'USD', 59.8,  0.019),
    'XAU':    ('Gold Spot',     'COMMODITY', 'USD', 4_080,  0.008),
    'XAG':    ('Silver Spot',   'COMMODITY', 'USD', 51.2,  0.014),
    'BTC':    ('Bitcoin',       'CRYPTO',    'USD', 86_500, 0.03),
}

DAYS_OF_HISTORY = 7
POINTS_PER_DAY = 6


class Command(BaseCommand):
    help = 'Seed demo assets and 7 days of realistic price history'

    def handle(self, *args, **options):
        random.seed(SEED)
        now = timezone.now()

        assets = {}
        for symbol, (name, atype, currency, base, vol) in ASSETS.items():
            asset, _ = Asset.objects.update_or_create(
                symbol=symbol,
                defaults={'name': name, 'asset_type': atype, 'currency': currency,
                          'exchange': 'PSX' if symbol == 'KSE100' else None},
            )
            assets[symbol] = {'asset': asset, 'base': base, 'vol': vol}

        # Historical series: random walk that ends on a plausible current price
        for symbol, info in assets.items():
            asset, base, vol = info['asset'], info['base'], info['vol']
            asset.prices.all().delete()

            # walk backwards from the baseline so the latest price == baseline
            factors = [1 + random.gauss(0, vol) for _ in range(DAYS_OF_HISTORY * POINTS_PER_DAY)]
            factors[-1] = 1.0
            prices = []
            price = base
            for f in reversed(factors):
                price = price / f
                prices.append(price)
            prices = [round(p, 0 if base > 1000 else 2 if base > 100 else 3) for p in prices]
            prices.reverse()
            # latest point is exactly the baseline
            prices[-1] = base

            points = []
            step = timedelta(hours=4)
            start = now - timedelta(days=DAYS_OF_HISTORY)
            prev = prices[0]
            for i, p in enumerate(prices):
                ts = start + i * step
                change_pct = ((p - prev) / prev) * 100 if prev else 0
                points.append(PriceHistory(
                    asset=asset,
                    price=Decimal(str(p)),
                    open_price=Decimal(str(prev)),
                    high_price=Decimal(str(round(p * (1 + abs(random.gauss(0, vol / 3))), 4))),
                    low_price=Decimal(str(round(p * (1 - abs(random.gauss(0, vol / 3))), 4))),
                    volume=random.randint(50_000, 5_000_000),
                    change_percent=Decimal(str(round(change_pct, 4))),
                    timestamp=ts,
                ))
                prev = p
            PriceHistory.objects.bulk_create(points, batch_size=500)
            self.stdout.write(f'{symbol}: {len(points)} price points')

        # Demo user with a portfolio + watchlist
        user, _ = User.objects.get_or_create(
            username='demo',
            defaults={'first_name': 'Demo', 'email': 'demo@example.com'},
        )
        user.set_password('demo1234')
        # staff/superuser so the demo user can also log into the admin panel
        user.is_staff = True
        user.is_superuser = True
        user.save()

        portfolio, _ = UserPortfolio.objects.get_or_create(
            user=user, name='Long-Term Portfolio',
            defaults={'description': 'Buy-and-hold mix of gold, bitcoin and the KSE-100 index.'},
        )
        holding_specs = [
            ('XAU', Decimal('2'), Decimal('3920.00')),
            ('BTC', Decimal('0.25'), Decimal('79800.00')),
            ('KSE100', Decimal('5'), Decimal('148500.00')),
        ]
        for symbol, qty, avg in holding_specs:
            asset = assets[symbol]['asset']
            PortfolioHolding.objects.update_or_create(
                portfolio=portfolio, asset=asset,
                defaults={'quantity': qty, 'average_price': avg,
                          'invested_amount': qty * avg,
                          'purchase_date': (now - timedelta(days=60)).date()},
            )

        watchlist, _ = Watchlist.objects.get_or_create(user=user, name='Core Market Watch')
        watchlist.assets.set([assets[s]['asset'] for s in ('KSE100', 'XAU', 'BTC', 'BRENT')])

        self.stdout.write(self.style.SUCCESS('Demo data seeded.'))
