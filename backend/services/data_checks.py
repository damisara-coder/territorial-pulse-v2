"""Contrôles de cohérence NON BLOQUANTS des données territoriales.

Ces contrôles ne modifient ni ne rejettent aucune donnée : ils produisent des
alertes lisibles, exposées par GET /api/health (`issues`), pour que l'équipe data
les corrige à la source. Ils portent sur les règles du contrat v0.3.0, §3.2 :

- règle 1 : `indicators`, `sources` et `indicator_years` ont les mêmes clés ;
- règle 4 : si `indicators[k]` est null, `sources[k]` et `indicator_years[k]` le sont aussi ;
- une valeur mesurée doit avoir une année, sinon elle risque d'être lue comme récente ;
- une valeur ne peut pas dater d'après l'année de référence de son millésime.
"""

from __future__ import annotations

from collections import defaultdict

from api.schemas.territory import TerritorialRecord

MAX_EXAMPLES = 3


def _examples(items: list[str]) -> str:
    shown = ", ".join(items[:MAX_EXAMPLES])
    return shown + (f" et {len(items) - MAX_EXAMPLES} autre(s)" if len(items) > MAX_EXAMPLES else "")


def check_records(records: list[TerritorialRecord]) -> list[str]:
    problems: dict[str, list[str]] = defaultdict(list)

    for record in records:
        where = f"{record.territory_id}/{record.year}"
        if record.indicators and not record.indicator_years:
            problems["no_years"].append(where)
            continue

        indicator_keys = set(record.indicators)
        if set(record.sources) != indicator_keys or set(record.indicator_years) != indicator_keys:
            problems["keys"].append(where)

        for key, value in record.indicators.items():
            source = record.sources.get(key)
            value_year = record.indicator_years.get(key)
            label = f"{where} {key}"
            if value is None and (source is not None or value_year is not None):
                problems["null_rule"].append(label)
            if value is not None and value_year is None:
                problems["year_missing"].append(label)
            if value_year is not None and value_year > record.year:
                problems["future_year"].append(f"{label} ({value_year} > {record.year})")

    messages = {
        "no_years": "Millésimes absents (`indicator_years`) : l'année réelle des valeurs est inconnue pour {}.",
        "keys": "Clés différentes entre `indicators`, `sources` et `indicator_years` (contrat §3.2, règle 1) : {}.",
        "null_rule": "Source ou année renseignée pour une valeur non mesurée (contrat §3.2, règle 4) : {}.",
        "year_missing": "Valeur mesurée sans année : {}.",
        "future_year": "Valeur datée après l'année de référence : {}.",
    }
    return [messages[kind].format(_examples(items)) for kind, items in problems.items()]
