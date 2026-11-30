"""Configuration centrale du pipeline Territorial Pulse.

Toutes les constantes du projet vivent ici. Aucune chaine de caractere
"magique" ne doit apparaitre ailleurs dans le code : si un libelle change
chez le HCP, on le corrige a un seul endroit.

Les libelles HCP ci-dessous ont ete releves sur le portail le 2026-11-30.
Ils ne sont pas devines.
"""

from __future__ import annotations

import os
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------

CONTRACT_VERSION = "0.3.0"
PIPELINE_VERSION = "0.3.0"
DATASET_VERSION = "0.3.0"

# ---------------------------------------------------------------------------
# Chemins
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
MOCK_DIR = ROOT / "data" / "mock"
CACHE_DIR = ROOT / "data_pipeline" / ".cache"

# ---------------------------------------------------------------------------
# Politesse reseau (regle 4 : pas de scraping agressif)
# ---------------------------------------------------------------------------

HTTP_MIN_DELAY_SECONDS = float(os.environ.get("HTTP_MIN_DELAY_SECONDS", "2"))
HTTP_MAX_RETRIES = int(os.environ.get("HTTP_MAX_RETRIES", "3"))
HTTP_TIMEOUT_SECONDS = 120
# User-Agent generique : il identifie un client automatise sans divulguer
# d'information personnelle.
HTTP_USER_AGENT = os.environ.get("HTTP_USER_AGENT", "territorial-pulse-pipeline/0.3")

# ---------------------------------------------------------------------------
# Perimetre geographique
# ---------------------------------------------------------------------------

REGION_NAME = "Tanger-Tetouan-Al Hoceima"          # notre forme d'affichage
REGION_DISPLAY = "Tanger-Tétouan-Al Hoceïma"
REGION_LABEL_HCP = "Tanger-Tétouan-Al Hoceima"     # orthographe exacte du HCP

# territory_id -> (nom affiche par nous, libelle exact du HCP)
#
# ATTENTION : le HCP ecrit "Al Hoceima" sans trema, nous ecrivons "Al Hoceïma".
# Le rapprochement se fait par cle normalisee (voir normalize()), jamais par
# egalite de chaines.
TERRITORIES: list[dict[str, str]] = [
    {"territory_id": "TNG-01", "territory_name": "Tanger-Assilah", "hcp_label": "Tanger-Assilah"},
    {"territory_id": "TNG-02", "territory_name": "M'diq-Fnideq", "hcp_label": "M'diq-Fnideq"},
    {"territory_id": "TNG-03", "territory_name": "Tétouan", "hcp_label": "Tétouan"},
    {"territory_id": "TNG-04", "territory_name": "Fahs-Anjra", "hcp_label": "Fahs-Anjra"},
    {"territory_id": "TNG-05", "territory_name": "Larache", "hcp_label": "Larache"},
    {"territory_id": "TNG-06", "territory_name": "Ouezzane", "hcp_label": "Ouezzane"},
    {"territory_id": "TNG-07", "territory_name": "Chefchaouen", "hcp_label": "Chefchaouen"},
    {"territory_id": "TNG-08", "territory_name": "Al Hoceïma", "hcp_label": "Al Hoceima"},
]

REFERENCE_YEAR = 2024

# ---------------------------------------------------------------------------
# Indicateurs — l'ordre fait foi, il est repris tel quel dans le CSV et le JSON
# ---------------------------------------------------------------------------

INDICATOR_KEYS: list[str] = [
    "unemployment_rate",
    "population",
    "establishment_count",
    "tourism_activity",
    "night_lights",
]

# Domaines de validite, utilises par le controle qualite (regle 5).
INDICATOR_RANGES: dict[str, tuple[float | None, float | None]] = {
    "unemployment_rate": (0.0, 100.0),
    "population": (1.0, None),
    "establishment_count": (0.0, None),
    "tourism_activity": (0.0, None),
    "night_lights": (0.0, None),
}

INDICATOR_TYPES: dict[str, str] = {
    "unemployment_rate": "float",
    "population": "int",
    "establishment_count": "int",
    "tourism_activity": "int",
    "night_lights": "float",
}

# ---------------------------------------------------------------------------
# Portail des resultats du RGPH 2024 (Apache Superset, public)
# ---------------------------------------------------------------------------

RGPH_BASE = "https://resultats2024.rgphapps.ma"
RGPH_DASHBOARD_ID = "0fbd169b-19e1-4338-a344-e58bb9a02a4d"

# Les tableaux du portail sont limites a 10 000 lignes. Sans filtre, les
# communes saturent ce quota et les provinces disparaissent de l'export.
# On applique donc le FILTRE NATIF du tableau de bord (extra_form_data), qui
# est le mecanisme prevu par le site. On ne touche pas a row_limit : relever
# une limite configuree serait une manipulation de parametres (regle 3).
RGPH_ROW_LIMIT_NOTE = (
    "Export limite a 10 000 lignes cote serveur. Le pipeline filtre par region "
    "et exclut le niveau communal, ce qui ramene le volume a quelques centaines "
    "de lignes. La limite n'est jamais contournee."
)

# Libelle de l'indicateur de population retenu.
# DECISION (etape 2) : population MUNICIPALE, pas legale.
# Les deux chiffres sont officiels et differents (36 490 591 contre
# 36 828 330 au niveau national). La population municipale a ete retenue
# parce qu'elle est confirmee province par province dans le meme tableau que
# les autres indicateurs, ce qui garantit la coherence entre eux.
POPULATION_INDICATOR_LABEL = "Population municipale"

# DECISION (etape 2) : on compte les etablissements A BUT LUCRATIF seuls.
# Les etablissements de services publics mesurent l'implantation
# administrative, pas le dynamisme economique local.
ESTABLISHMENT_TYPE_LABEL = "Etablissements à but lucratif"

UNEMPLOYMENT_INDICATOR_LABEL = "Taux de chômage (%)"

# Les trois extractions. "zone_column" differe d'un jeu a l'autre : le jeu des
# etablissements utilise libelle_region / libelle_province, les deux autres
# utilisent libelle_fr / libelle_prov.
RGPH_EXTRACTIONS: list[dict] = [
    {
        "source_id": "HCP-RGPH-2024-POP",
        "slice_id": 807,
        "description": "population-municipale",
        "region_column": "libelle_fr",
        "commune_column": "libelle_commune",
    },
    {
        "source_id": "HCP-RGPH-2024-ACT",
        "slice_id": 666,
        "description": "activite-economique",
        "region_column": "libelle_fr",
        "commune_column": "libelle_commune",
    },
    {
        "source_id": "HCP-CEE-2024",
        "slice_id": 676,
        "description": "etablissements-economiques",
        "region_column": "libelle_region",
        "commune_column": "libelle_commune",
    },
]

# ---------------------------------------------------------------------------
# Catalogue des sources (regle 2 : chaque valeur est tracable)
# ---------------------------------------------------------------------------

SOURCES_CATALOG: dict[str, dict] = {
    "HCP-RGPH-2024-POP": {
        "organisme": "Haut-Commissariat au Plan",
        "produit": "Recensement General de la Population et de l'Habitat 2024",
        "url_page": f"{RGPH_BASE}/",
        "periode_couverte": "2024",
        "niveau_geographique": "provincial",
        "licence": "Non precisee sur le portail — citer le HCP comme source",
        "indicateurs": ["population"],
        "note": (
            "Population MUNICIPALE. Le RGPH publie aussi une population LEGALE, "
            "differente (36 828 330 contre 36 490 591 au niveau national). "
            "Ne pas melanger les deux."
        ),
    },
    "HCP-RGPH-2024-ACT": {
        "organisme": "Haut-Commissariat au Plan",
        "produit": "RGPH 2024 — activite economique",
        "url_page": f"{RGPH_BASE}/",
        "periode_couverte": "2024",
        "niveau_geographique": "provincial",
        "licence": "Non precisee sur le portail — citer le HCP comme source",
        "indicateurs": ["unemployment_rate"],
        "note": (
            "Taux de chomage du RECENSEMENT. Ce n'est pas celui de l'Enquete sur "
            "la Main-d'oeuvre (EMO), qui suit la definition du Bureau international "
            "du travail, est trimestriel et n'existe qu'aux niveaux national et "
            "regional. Les deux chiffres different par construction."
        ),
    },
    "HCP-CEE-2024": {
        "organisme": "Haut-Commissariat au Plan",
        "produit": "Cartographie des Etablissements Economiques 2024",
        "url_page": f"{RGPH_BASE}/",
        "periode_couverte": "2024",
        "niveau_geographique": "provincial",
        "licence": "Non precisee sur le portail — citer le HCP comme source",
        "indicateurs": ["establishment_count"],
        "note": "Etablissements a but lucratif uniquement.",
    },
    "OBS-TOUR-TBN": {
        "organisme": "Observatoire du Tourisme",
        "produit": "Tableau de Bord National (rapports mensuels PDF)",
        "url_page": "https://observatoiredutourisme.ma/publications/",
        "periode_couverte": "mensuel, cumulable a l'annee",
        "niveau_geographique": "destination touristique (pas la province)",
        "licence": "Non precisee",
        "indicateurs": ["tourism_activity"],
        "note": (
            "NON INTEGRE a ce stade. Maille 'destination', pas 'province', et "
            "format PDF. Couvre uniquement les etablissements d'hebergement "
            "touristique classes (EHTC)."
        ),
    },
    "VIIRS-EOG-V22": {
        "organisme": "Earth Observation Group, Colorado School of Mines",
        "produit": "VIIRS Nighttime Lights, composites annuels V2.2",
        "url_page": "https://eogdata.mines.edu/products/vnl/",
        "periode_couverte": "a confirmer apres obtention de l'acces",
        "niveau_geographique": "toute geometrie (agregation zonale)",
        "licence": "CC BY 4.0 selon la page EOG (la fiche Earth Engine dit domaine public)",
        "indicateurs": ["night_lights"],
        "note": (
            "NON INTEGRE a ce stade. Le telechargement exige un compte EOG "
            "(redirection OAuth/Keycloak verifiee le 2026-11-30)."
        ),
    },
}

# ---------------------------------------------------------------------------
# Normalisation des noms de territoires
# ---------------------------------------------------------------------------


def normalize(name: str) -> str:
    """Reduit un nom de territoire a une cle de rapprochement stable.

    Minuscules, accents retires, apostrophes et espaces uniformises.
    "Al Hoceïma" et "Al Hoceima" donnent tous deux "al-hoceima".

    Sans cette fonction, un rapprochement naif perdrait des lignes en silence,
    ce que la regle 5 interdit.
    """
    if name is None:
        return ""
    txt = unicodedata.normalize("NFKD", str(name))
    txt = "".join(ch for ch in txt if not unicodedata.combining(ch))
    txt = txt.lower().strip()
    for ch in ("'", "’", " ", "_", "/"):
        txt = txt.replace(ch, "-")
    while "--" in txt:
        txt = txt.replace("--", "-")
    return txt.strip("-")


# Index inverse : cle normalisee -> territory_id
HCP_LABEL_TO_ID: dict[str, str] = {
    normalize(t["hcp_label"]): t["territory_id"] for t in TERRITORIES
}
TERRITORY_BY_ID: dict[str, dict[str, str]] = {t["territory_id"]: t for t in TERRITORIES}
