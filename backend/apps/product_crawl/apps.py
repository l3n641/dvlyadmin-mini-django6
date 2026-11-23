from django.apps import AppConfig


class ProductCrawlConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.product_crawl'
    verbose_name = '数据采集'

