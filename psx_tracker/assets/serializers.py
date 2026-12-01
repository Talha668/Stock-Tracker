from rest_framework import serializers
from .models import (Asset, PriceHistory, Alert, OHLCV, Commodity, Stocks,
                     UserPortfolio, Watchlist, TechnicalIndicator)


class AssetSerializer(serializers.ModelSerializer):
    current_price = serializers.SerializerMethodField()
    price_change = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = ['id', 'symbol', 'name', 'asset_type', 'exchange',
                 'currency', 'current_price', 'price_change', 'metadata']

    def get_current_price(self, obj):
        latest_price = obj.prices.first()
        return float(latest_price.price) if latest_price else None

    def get_price_change(self, obj):
        latest_price = obj.prices.first()
        return float(latest_price.change_percent) if latest_price and latest_price.change_percent is not None else None


class StockSerializer(serializers.ModelSerializer):
    """Serializer for Stocks (asset + stock-specific fields)."""
    current_price = serializers.SerializerMethodField()
    price_change = serializers.SerializerMethodField()

    class Meta:
        model = Stocks
        fields = ['id', 'symbol', 'name', 'exchange', 'currency',
                  'company_name', 'sector', 'industry', 'market_cap',
                  'pe_ratio', 'eps', 'dividend_yield', 'week_52_high',
                  'week_52_low', 'current_price', 'price_change']

    def get_current_price(self, obj):
        latest_price = obj.prices.first()
        return float(latest_price.price) if latest_price else None

    def get_price_change(self, obj):
        latest_price = obj.prices.first()
        return float(latest_price.change_percent) if latest_price and latest_price.change_percent is not None else None


class PriceHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceHistory
        fields = '__all__'


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = '__all__'


class OHLCVSerializer(serializers.ModelSerializer):
    class Meta:
        model = OHLCV
        fields = '__all__'


class CommoditySerializer(serializers.ModelSerializer):
    current_price = serializers.SerializerMethodField()
    price_change = serializers.SerializerMethodField()

    class Meta:
        model = Commodity
        fields = ['id', 'symbol', 'name', 'commodity_type', 'unit',
                 'currency', 'current_price', 'price_change', 'metadata']

    def get_current_price(self, obj):
        latest = obj.prices.first()
        return float(latest.price) if latest else None

    def get_price_change(self, obj):
        latest = obj.prices.first()
        return float(latest.change_percent) if latest and latest.change_percent is not None else None


class OilPriceSerializer(serializers.Serializer):
    """Serializer for oil price responses"""
    symbol = serializers.CharField()
    name = serializers.CharField()
    price = serializers.FloatField()
    change = serializers.FloatField()
    change_percent = serializers.FloatField()
    high_24h = serializers.FloatField()
    low_24h = serializers.FloatField()
    volume = serializers.IntegerField()
    timestamp = serializers.DateTimeField()


class UserPortfolioSerializer(serializers.ModelSerializer):
    holding_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = UserPortfolio
        fields = ['id', 'user', 'name', 'description', 'holding_count',
                  'created_at', 'updated_at']


class WatchlistSerializer(serializers.ModelSerializer):
    asset_symbols = serializers.SerializerMethodField()

    class Meta:
        model = Watchlist
        fields = ['id', 'user', 'name', 'asset_symbols', 'created_at']

    def get_asset_symbols(self, obj):
        return [a.symbol for a in obj.assets.all()]


class TechnicalIndicatorSerializer(serializers.ModelSerializer):
    asset_symbol = serializers.CharField(source='asset.symbol', read_only=True)

    class Meta:
        model = TechnicalIndicator
        fields = ['id', 'asset_symbol', 'indicator_type', 'period', 'value',
                  'timestamp']