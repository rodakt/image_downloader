# image_downloader

Aplikacja pobierająca obrazy z DuckDuckGo z grzeczną wobec serwerów strategią:
równolegle między domenami, sekwencyjnie (z odstępem) w obrębie jednej domeny.

## Jak to działa

Dwie fazy:

1. **Zbieranie linków** (`search.collect_urls`) — dla każdej kategorii jedno
   zapytanie do DuckDuckGo zwraca adresy URL obrazów. Powtórzone linki są
   odsiewane.
2. **Pobieranie** (`downloader.download_all`) — adresy są grupowane po domenie
   (hoście), a następnie:
   - **między domenami: asynchronicznie** — każda domena ma własną korutynę,
     wszystkie pobierają się równolegle (`asyncio.gather`);
   - **w obrębie jednej domeny: synchronicznie** — żądania do tego samego
     hosta idą po kolei, z odstępem `--delay` sekund (domyślnie 1 s).

To wzorzec „per-host politeness": współbieżność tam, gdzie nie szkodzi (różne
domeny), oraz serializacja i throttling tam, gdzie trzeba (jeden host).

Pojedyncze pobranie: nazwą pliku jest hash MD5 adresu URL, więc ten sam adres
nie pobierze się dwa razy — również przy ponownym uruchomieniu; pliki są
walidowane przez Pillow, a błędy (HTTP, timeout, niepoprawny obraz) są pomijane.

## Instalacja

```bash
pip install -r image_downloader/requirements.txt
```

## Użycie

```bash
# Domyślne kategorie (ptaki drapieżne), 150 linków na kategorię:
python -m image_downloader

# Mniej obrazów, własny katalog docelowy:
python -m image_downloader --max-results 40 --out downloads

# Tylko podgląd fazy 1 — pogrupowanie linków po domenach, bez pobierania:
python -m image_downloader --dry-run --max-results 40

# Własne kategorie z pliku JSON:
python -m image_downloader --config image_downloader/categories.example.json
```

### Opcje

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `--out` | `downloads` | katalog docelowy (podkatalog na kategorię) |
| `--max-results` | `150` | liczba linków na kategorię |
| `--delay` | `1.0` | odstęp w sekundach w obrębie jednej domeny |
| `--query-delay` | `2.0` | odstęp w sekundach między zapytaniami do wyszukiwarki |
| `--max-domains` | bez limitu | maks. liczba domen pobieranych jednocześnie |
| `--config` | — | plik JSON z kategoriami |
| `--dry-run` | — | tylko faza 1, bez pobierania |

## Format pliku kategorii (JSON)

```json
[
  {"query": "cumulus cloud", "folder": "cumulus"},
  {"query": "stratus cloud", "folder": "stratus"}
]
```

`query` idzie do wyszukiwarki; `folder` to krótka nazwa bez ukośników, która
staje się nazwą podkatalogu (i zarazem etykietą klasy przy klasyfikacji obrazów).

## Uwaga

`duckduckgo_search` zależy od zewnętrznego API, które bywa zmieniane — jeśli
zbieranie linków przestanie działać, sprawdź aktualną wersję pakietu.
