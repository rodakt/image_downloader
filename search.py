"""Faza 1: zebranie linków do obrazów z DuckDuckGo.

Dla każdej kategorii odpytujemy wyszukiwarkę i zbieramy adresy URL obrazów.
Pobieranie samych plików dzieje się dopiero w fazie 2 (``downloader``).

Pakiet ``duckduckgo_search`` został przemianowany na ``ddgs`` — importujemy
ten, który jest dostępny.
"""

import time

try:                                    # nowa nazwa pakietu
    from ddgs import DDGS
except ImportError:                     # starsza nazwa
    from duckduckgo_search import DDGS


def _is_ratelimit(exc):
    return 'ratelimit' in type(exc).__name__.lower()


def _images_with_retry(ddgs, query, max_results, retries=3, backoff=5.0):
    """Wywołuje ``ddgs.images`` z ponawianiem przy rate-limicie (403)."""
    for attempt in range(retries):
        try:
            return ddgs.images(query, max_results=max_results)
        except Exception as exc:        # noqa: BLE001 - API różni się między wersjami
            if _is_ratelimit(exc) and attempt < retries - 1:
                wait = backoff * (attempt + 1)
                print(f'  rate-limit dla {query!r}, ponawiam za {wait:.0f} s…')
                time.sleep(wait)
                continue
            raise


def collect_urls(categories, max_results=150, query_delay=2.0):
    """Odpytuje DDGS dla każdej kategorii i zwraca listę ``(url, folder)``.

    Powtórzone adresy URL (ten sam link zwrócony w dwóch zapytaniach) są
    pomijane — zachowujemy pierwsze przypisanie do folderu i kolejność.
    Między zapytaniami czekamy ``query_delay`` sekund, by nie wpaść w
    rate-limit wyszukiwarki.
    """
    seen = set()
    records = []
    with DDGS() as ddgs:
        for i, (query, folder) in enumerate(categories):
            if i > 0:
                time.sleep(query_delay)
            results = _images_with_retry(ddgs, query, max_results)
            n_new = 0
            for r in results:
                url = r['image']
                if url in seen:
                    continue
                seen.add(url)
                records.append((url, folder))
                n_new += 1
            print(f'{query} → {folder}: zebrano {n_new} linków')
    return records
