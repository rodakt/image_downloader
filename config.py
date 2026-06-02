"""Kategorie wyszukiwania: domyślna lista i wczytywanie z pliku JSON."""

import json
from pathlib import Path

# (zapytanie do wyszukiwarki, nazwa folderu = etykieta klasy)
# Domyślnie trzy ptaki drapieżne — wystarczy podmienić na własne kategorie.
DEFAULT_CATEGORIES = [
    ('myszołów zwyczajny', 'buzzard'),
    ('jastrząb gołębiarz', 'goshawk'),
    ('sokół wędrowny', 'peregrine'),
]


def _validate_folder(folder):
    if not folder or '/' in folder or '\\' in folder or folder in ('.', '..'):
        raise ValueError(f'Niepoprawna nazwa folderu: {folder!r}')
    return folder


def load_categories(path):
    """Wczytuje kategorie z pliku JSON.

    Format: ``[{"query": "...", "folder": "..."}, ...]``.
    Zwraca listę krotek ``(query, folder)``.
    """
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, list):
        raise ValueError('Plik JSON musi zawierać listę obiektów {query, folder}.')
    categories = []
    for item in data:
        query = item['query']
        folder = _validate_folder(item['folder'])
        categories.append((query, folder))
    if not categories:
        raise ValueError('Lista kategorii jest pusta.')
    return categories
