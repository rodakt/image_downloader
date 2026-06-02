"""Pobieranie obrazów z DuckDuckGo ze strategią per-domena.

Faza 1 (``search.collect_urls``) zbiera linki do obrazów dla kilku kategorii.
Faza 2 (``downloader.download_all``) pobiera je: równolegle między domenami,
sekwencyjnie z odstępem 1 s w obrębie jednej domeny.
"""

from .config import DEFAULT_CATEGORIES, load_categories
from .downloader import download, download_all, group_by_domain
from .search import collect_urls

__all__ = [
    'DEFAULT_CATEGORIES',
    'load_categories',
    'collect_urls',
    'download',
    'download_all',
    'group_by_domain',
]
