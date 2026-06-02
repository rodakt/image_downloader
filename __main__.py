"""CLI: ``python -m image_downloader [opcje]``."""

import argparse

from .config import DEFAULT_CATEGORIES, load_categories
from .downloader import download, group_by_domain
from .search import collect_urls


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        prog='python -m image_downloader',
        description='Pobiera obrazy z DuckDuckGo: równolegle między domenami, '
                    'sekwencyjnie z odstępem w obrębie jednej domeny.',
    )
    p.add_argument('--out', default='downloads',
                   help='katalog docelowy (domyślnie: downloads)')
    p.add_argument('--max-results', type=int, default=150,
                   help='liczba linków na kategorię (domyślnie: 150)')
    p.add_argument('--delay', type=float, default=1.0,
                   help='odstęp w sekundach między żądaniami do tej samej '
                        'domeny (domyślnie: 1.0)')
    p.add_argument('--query-delay', type=float, default=2.0,
                   help='odstęp w sekundach między zapytaniami do wyszukiwarki '
                        '(domyślnie: 2.0)')
    p.add_argument('--max-domains', type=int, default=None,
                   help='maks. liczba domen pobieranych jednocześnie '
                        '(domyślnie: bez limitu)')
    p.add_argument('--config', default=None,
                   help='plik JSON z kategoriami zamiast domyślnych')
    p.add_argument('--dry-run', action='store_true',
                   help='tylko faza 1: wypisz pogrupowanie URL-i po domenach, '
                        'nic nie pobieraj')
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    categories = (load_categories(args.config) if args.config
                  else DEFAULT_CATEGORIES)

    print('== Faza 1: zbieranie linków ==')
    records = collect_urls(categories, max_results=args.max_results,
                           query_delay=args.query_delay)
    print(f'Razem zebrano {len(records)} unikalnych linków.\n')

    if args.dry_run:
        domains = group_by_domain(records)
        print(f'== Dry-run: {len(domains)} domen ==')
        for domain, n in sorted(domains.items(), key=lambda kv: -kv[1]):
            print(f'{n:4d}  {domain or "(brak hosta)"}')
        return

    print('== Faza 2: pobieranie ==')
    counts = download(records, args.out, delay=args.delay,
                      max_parallel_domains=args.max_domains)

    print('\n== Podsumowanie ==')
    total = 0
    for folder, c in sorted(counts.items()):
        print(f'{folder}: pobrano {c["downloaded"]}, '
              f'pominięto {c["skipped"]}')
        total += c['downloaded']
    print(f'Razem nowych obrazów: {total} (w katalogu {args.out})')


if __name__ == '__main__':
    main()
