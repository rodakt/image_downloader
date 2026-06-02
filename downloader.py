"""Faza 2: pobieranie obrazów ze strategią per-domena.

Strategia:
- **między domenami** — asynchronicznie: każda domena ma własną korutynę,
  wszystkie lecą równolegle przez ``asyncio.gather``;
- **w obrębie jednej domeny** — synchronicznie: żądania do tego samego hosta
  wykonują się po kolei, z odstępem ``delay`` sekund (domyślnie 1 s).

Pojedyncze pobranie: hash MD5 jako nazwa pliku → deduplikacja również między
uruchomieniami, walidacja przez PIL, pomijanie błędów. Throttling jest
per-domena (brak globalnego semafora).
"""

import asyncio
import hashlib
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import httpx
from PIL import Image, UnidentifiedImageError

_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:120.0) '
                  'Gecko/20100101 Firefox/120.0'
}


def _url_hash(url):
    return hashlib.md5(url.encode()).hexdigest()


def _domain(url):
    """Klucz grupowania: host z adresu URL (pusty string dla dziwnych URL-i)."""
    return urlparse(url).netloc


async def _fetch_one(client, url, folder):
    """Pobiera jeden obraz do ``folder``. Zwraca ``Path`` lub ``None``.

    ``None`` oznacza: plik już był (deduplikacja po hashu) albo wystąpił błąd
    (HTTP, timeout, niepoprawny plik graficzny) — taki przypadek pomijamy.
    """
    stem = _url_hash(url)
    if list(folder.glob(f'{stem}.*')):          # już pobrany wcześniej
        return None
    try:
        r = await client.get(url, headers=_HEADERS, timeout=10)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content))
    except (httpx.HTTPError, UnidentifiedImageError, OSError):
        return None
    path = folder / f'{stem}.{(img.format or "jpeg").lower()}'
    path.write_bytes(r.content)
    return path


async def _process_domain(client, items, out_dir, delay, counts):
    """Pobiera sekwencyjnie wszystkie obrazy z jednej domeny.

    ``items`` to lista ``(url, folder)``. Między kolejnymi żądaniami czekamy
    ``delay`` sekund — to jest „synchronicznie w obrębie domeny".
    """
    for i, (url, folder) in enumerate(items):
        if i > 0:
            await asyncio.sleep(delay)
        path = await _fetch_one(client, url, out_dir / folder)
        if path is not None:
            counts[folder]['downloaded'] += 1
        else:
            counts[folder]['skipped'] += 1


async def download_all(records, out_dir, delay=1.0, max_parallel_domains=None):
    """Pobiera wszystkie obrazy, grupując zadania po domenie.

    Zwraca słownik ``{folder: {"downloaded": n, "skipped": m}}``.
    """
    out_dir = Path(out_dir)

    by_domain = defaultdict(list)
    folders = set()
    for url, folder in records:
        by_domain[_domain(url)].append((url, folder))
        folders.add(folder)

    for folder in folders:
        (out_dir / folder).mkdir(parents=True, exist_ok=True)

    counts = {folder: {'downloaded': 0, 'skipped': 0} for folder in folders}

    semaphore = (asyncio.Semaphore(max_parallel_domains)
                 if max_parallel_domains else None)

    async def worker(items):
        if semaphore is None:
            await _process_domain(client, items, out_dir, delay, counts)
        else:
            async with semaphore:
                await _process_domain(client, items, out_dir, delay, counts)

    limits = httpx.Limits(max_connections=max_parallel_domains or 100)
    async with httpx.AsyncClient(limits=limits, follow_redirects=True) as client:
        await asyncio.gather(*(worker(items) for items in by_domain.values()))

    return counts


def download(records, out_dir, delay=1.0, max_parallel_domains=None):
    """Synchroniczny wrapper na :func:`download_all`."""
    return asyncio.run(
        download_all(records, out_dir, delay, max_parallel_domains)
    )


def group_by_domain(records):
    """Pomocniczo (np. dla ``--dry-run``): ``{domena: liczba URL-i}``."""
    counts = defaultdict(int)
    for url, _ in records:
        counts[_domain(url)] += 1
    return dict(counts)
