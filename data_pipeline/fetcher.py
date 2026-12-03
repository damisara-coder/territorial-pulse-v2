"""Client HTTP poli, avec cache local et tracabilite.

Ce module porte deux regles du projet :

* **Regle 4** — pas de scraping agressif : un delai minimum separe deux appels
  reseau, et tout ce qui a deja ete telecharge est servi depuis le cache local.
  Relancer le pipeline ne retape donc pas sur le serveur.
* **Regle 2** — tracabilite : chaque fichier depose dans ``data/raw/`` est
  accompagne d'une fiche JSON (URL, parametres, date, empreinte SHA-256,
  taille, code HTTP).

Il ne contourne aucune protection. Si un serveur repond par une redirection
vers une page d'authentification, le telechargement echoue bruyamment plutot
que de tenter quoi que ce soit (regle 3).
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config


class AuthenticationRequired(RuntimeError):
    """Le serveur demande une authentification : on s'arrete la."""


def canonical_csv_sha256(contenu: bytes) -> str:
    """Empreinte d'un CSV **independante de l'ordre des lignes**.

    Le portail RGPH renvoie les memes lignes a chaque appel, mais dans un
    ordre different. L'empreinte du fichier change donc sans que les donnees
    changent. Pour verifier qu'une source est restee stable, c'est cette
    empreinte-ci qu'il faut comparer, pas celle du fichier.
    """
    texte = contenu.decode("utf-8", errors="replace")
    lignes = [ligne for ligne in texte.splitlines() if ligne.strip()]
    entete, corps = (lignes[0], sorted(lignes[1:])) if lignes else ("", [])
    canonique = "\n".join([entete, *corps])
    return hashlib.sha256(canonique.encode("utf-8")).hexdigest()


class PoliteFetcher:
    """Telecharge des fichiers en respectant le serveur distant."""

    def __init__(self, cache_dir: Path | None = None, raw_dir: Path | None = None):
        self.cache_dir = cache_dir or config.CACHE_DIR
        self.raw_dir = raw_dir or config.RAW_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self._last_call: float | None = None
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config.HTTP_USER_AGENT})

    # -- politesse ---------------------------------------------------------

    def _wait_turn(self) -> None:
        """Garantit un delai minimum entre deux appels reseau."""
        if self._last_call is None:
            return
        ecoule = time.monotonic() - self._last_call
        reste = config.HTTP_MIN_DELAY_SECONDS - ecoule
        if reste > 0:
            time.sleep(reste)

    # -- cache -------------------------------------------------------------

    @staticmethod
    def _cache_key(url: str, params: dict | None) -> str:
        brut = url + "|" + json.dumps(params or {}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(brut.encode("utf-8")).hexdigest()[:32]

    # -- telechargement ----------------------------------------------------

    def get_bytes(self, url: str, params: dict | None = None, *, use_cache: bool = True) -> bytes:
        """Recupere une URL, depuis le cache si possible.

        Leve :class:`AuthenticationRequired` si le serveur nous redirige vers
        un portail de connexion. On ne tente alors rien d'autre.
        """
        cle = self._cache_key(url, params)
        chemin_cache = self.cache_dir / f"{cle}.bin"

        if use_cache and chemin_cache.exists():
            print(f"    [cache] {url}")
            return chemin_cache.read_bytes()

        derniere_erreur: Exception | None = None
        for tentative in range(1, config.HTTP_MAX_RETRIES + 1):
            self._wait_turn()
            try:
                reponse = self.session.get(
                    url, params=params, timeout=config.HTTP_TIMEOUT_SECONDS, allow_redirects=True
                )
                self._last_call = time.monotonic()

                # Detection d'un mur d'authentification : on s'arrete net.
                url_finale = reponse.url or ""
                if any(m in url_finale for m in ("/login", "openid-connect", "oauth2", "auth?")):
                    raise AuthenticationRequired(
                        f"Le serveur redirige vers une page de connexion : {url_finale}\n"
                        "    Aucun contournement n'est tente (regle 3). Un acces doit etre "
                        "obtenu manuellement et le fichier depose dans data/raw/."
                    )

                reponse.raise_for_status()
                contenu = reponse.content
                chemin_cache.write_bytes(contenu)
                print(f"    [reseau] {reponse.status_code} {len(contenu):,} octets  {url}")
                return contenu

            except AuthenticationRequired:
                raise
            except Exception as exc:  # noqa: BLE001 - on retente puis on remonte
                derniere_erreur = exc
                self._last_call = time.monotonic()
                if tentative < config.HTTP_MAX_RETRIES:
                    attente = config.HTTP_MIN_DELAY_SECONDS * (2 ** tentative)
                    print(f"    [echec {tentative}/{config.HTTP_MAX_RETRIES}] {exc} — nouvelle tentative dans {attente:.0f}s")
                    time.sleep(attente)

        raise RuntimeError(f"Echec definitif sur {url}") from derniere_erreur

    # -- requete de donnees sur le portail Superset -------------------------

    def _csrf_token(self, base_url: str) -> str:
        """Jeton CSRF du portail. Obtenu une fois, puis reutilise."""
        if getattr(self, "_token", None):
            return self._token
        self._wait_turn()
        reponse = self.session.get(
            f"{base_url}/api/v1/security/csrf_token/", timeout=config.HTTP_TIMEOUT_SECONDS
        )
        self._last_call = time.monotonic()
        reponse.raise_for_status()
        self._token = reponse.json()["result"]
        return self._token

    def post_chart_data(
        self,
        base_url: str,
        *,
        dataset_id: int,
        columns: list[str],
        value_column: str,
        value_label: str,
        filters: list[dict],
        row_limit: int,
        use_cache: bool = True,
    ) -> bytes:
        """Interroge l'endpoint de donnees du portail et renvoie un CSV.

        C'est l'endpoint que le tableau de bord public appelle lui-meme.
        La requete ne contient **que des noms de colonnes et des filtres
        d'egalite** : aucune expression SQL n'est envoyee.

        On demande volontairement moins que le tableau de bord : une seule
        region, pas de communes, et un ``row_limit`` inferieur a celui du site.
        """
        corps = {
            "datasource": {"id": dataset_id, "type": "table"},
            "queries": [
                {
                    "columns": list(columns),
                    "metrics": [
                        {
                            "expressionType": "SIMPLE",
                            "column": {"column_name": value_column},
                            "aggregate": "SUM",
                            "label": value_label,
                        }
                    ],
                    "filters": list(filters),
                    "row_limit": row_limit,
                }
            ],
            "result_format": "csv",
            "result_type": "results",
        }
        charge = json.dumps(corps, ensure_ascii=False, sort_keys=True)

        cle = hashlib.sha256(charge.encode("utf-8")).hexdigest()[:32]
        chemin_cache = self.cache_dir / f"post_{cle}.bin"
        if use_cache and chemin_cache.exists():
            print(f"    [cache] POST dataset {dataset_id}")
            return chemin_cache.read_bytes()

        jeton = self._csrf_token(base_url)
        self._wait_turn()
        reponse = self.session.post(
            f"{base_url}/api/v1/chart/data",
            data=charge.encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "X-CSRFToken": jeton,
                "Referer": f"{base_url}/",
            },
            timeout=config.HTTP_TIMEOUT_SECONDS,
        )
        self._last_call = time.monotonic()
        reponse.raise_for_status()
        contenu = reponse.content
        chemin_cache.write_bytes(contenu)
        print(f"    [reseau] {reponse.status_code} {len(contenu):,} octets  POST dataset {dataset_id}")
        return contenu

    # -- depot dans data/raw/ ---------------------------------------------

    def deposit_raw(
        self,
        contenu: bytes,
        *,
        source_id: str,
        description: str,
        extension: str,
        url: str,
        params: dict | None = None,
    ) -> dict:
        """Ecrit le fichier brut et sa fiche de provenance.

        Convention de nommage imposee par data/raw/MANIFEST.md :
        ``<source_id>__<description>__<AAAA-MM-JJ>.<ext>``
        ou la date est celle du TELECHARGEMENT, pas de la periode couverte.
        """
        aujourdhui = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        nom = f"{source_id}__{description}__{aujourdhui}.{extension}"
        chemin = self.raw_dir / nom
        chemin.write_bytes(contenu)

        empreinte = hashlib.sha256(contenu).hexdigest()
        fiche = {
            "source_id": source_id,
            "fichier": nom,
            "url": url,
            "parametres": params or {},
            "date_telechargement": aujourdhui,
            "horodatage_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "taille_octets": len(contenu),
            "sha256": empreinte,
            "sha256_canonique": (
                canonical_csv_sha256(contenu) if extension == "csv" else None
            ),
            "methode_acces": "export CSV natif du portail",
        }
        (self.raw_dir / f"{nom}.provenance.json").write_text(
            json.dumps(fiche, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"    [depot] {nom}  sha256={empreinte[:16]}...")
        return fiche
