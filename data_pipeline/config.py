"""Configuration centrale du pipeline Territorial Pulse.

Toutes les constantes du projet vivent ici. Aucune chaine de caractere
"magique" ne doit apparaitre ailleurs dans le code : si un libelle change
chez le HCP, on le corrige a un seul endroit.

Les libelles HCP ci-dessous ont ete releves sur le portail le 2026-11-30.
Ils ne sont pas devines.
"""

from __future__ import annotations

import os
import re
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

# Pourquoi un POST filtre plutot qu'un export GET
# ------------------------------------------------
# Les tableaux du portail sont configures avec row_limit = 10 000. Sans filtre,
# le niveau communal sature ce quota et les provinces disparaissent de l'export.
#
# Trois approches ont ete essayees (detail dans docs/data_sources.md 3.1.1) :
#   1. relever row_limit par parametre d'URL -> ECARTE, manipulation de
#      parametres destinee a depasser une limite configuree (regle 3) ;
#   2. passer le filtre natif dans form_data en GET -> SANS EFFET, l'endpoint
#      d'export l'ignore, les fichiers reviennent octet pour octet identiques ;
#   3. POST sur /api/v1/chart/data, l'endpoint que le tableau de bord public
#      appelle lui-meme -> RETENU, sur autorisation explicite.
#
# La requete n'utilise QUE des noms de colonnes du jeu de donnees et des
# filtres d'egalite. Aucune expression SQL n'est envoyee : la premiere version
# en contenait une (le COALESCE qui fabrique la colonne "Zone"), elle a ete
# remplacee par les colonnes brutes libelle_fr / libelle_prov.
#
# On demande MOINS que le tableau de bord : une seule region, pas de communes,
# et row_limit en dessous de la limite du site.
RGPH_ROW_LIMIT = 2000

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

# Les trois extractions.
#
# Les noms de colonnes different d'un jeu a l'autre : celui des etablissements
# utilise libelle_region / libelle_province, les deux autres libelle_fr /
# libelle_prov. D'ou la table de correspondance "columns", qui permet au reste
# du code de rester generique.
#
# "value_label" est le nom donne a la colonne de valeur dans le CSV renvoye :
# il est volontairement identique partout, pour que la transformation n'ait pas
# a connaitre les specificites de chaque source.
VALUE_LABEL = "valeur"

RGPH_EXTRACTIONS: list[dict] = [
    {
        "source_id": "HCP-RGPH-2024-POP",
        "indicator_key": "population",
        # Additif : la somme des provinces doit egaler le total regional.
        "additive": True,
        "description": "population-municipale",
        "dataset_id": 84,
        "columns": {
            "region": "libelle_fr",
            "province": "libelle_prov",
            "commune": "libelle_commune",
            "indicator": "Key(Nom indicateur)",
            "value": "Value(valeur indicateur)",
            "extra": ["Milieu", "Sexe"],
        },
        # Ensemble / Ensemble : les deux sexes et les deux milieux confondus.
        "filters": [
            {"col": "Milieu", "op": "IN", "val": ["Ensemble"]},
            {"col": "Sexe", "op": "IN", "val": ["Ensemble"]},
        ],
        "indicator_values": [POPULATION_INDICATOR_LABEL],
    },
    {
        "source_id": "HCP-RGPH-2024-ACT",
        "indicator_key": "unemployment_rate",
        # NON additif : un taux ne se somme pas. Le controle verifie a la place
        # que la valeur regionale tombe bien entre le min et le max provincial.
        "additive": False,
        "description": "activite-economique",
        "dataset_id": 111,
        "columns": {
            "region": "libelle_fr",
            "province": "libelle_prov",
            "commune": "libelle_commune",
            "indicator": "Key(Nom indicateur)",
            "value": "Value(valeur indicateur)",
            "extra": ["Milieu", "Sexe"],
        },
        "filters": [
            {"col": "Milieu", "op": "IN", "val": ["Ensemble"]},
            {"col": "Sexe", "op": "IN", "val": ["Ensemble"]},
        ],
        "indicator_values": [UNEMPLOYMENT_INDICATOR_LABEL],
    },
    {
        "source_id": "HCP-CEE-2024",
        "indicator_key": "establishment_count",
        "additive": True,
        "description": "etablissements-economiques",
        "dataset_id": 86,
        "columns": {
            "region": "libelle_region",
            "province": "libelle_province",
            "commune": "libelle_commune",
            "indicator": "types_ebl",
            "value": "valeurs",
            "extra": ["indicateurs"],
        },
        "filters": [],
        "indicator_values": [ESTABLISHMENT_TYPE_LABEL],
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
    "VIIRS-GEE-V22": {
        "organisme": "Google Earth Engine / NOAA",
        "produit": "NOAA/VIIRS/DNB/ANNUAL_V22, bande average_masked",
        "url_page": "https://code.earthengine.google.com",
        "periode_couverte": "2023",
        "niveau_geographique": "provincial (agregation zonale)",
        "licence": "Domaine public selon la fiche Earth Engine ; citer EOG",
        "indicateurs": ["night_lights"],
        "note": (
            "Calcul zonal fait cote serveur. Les limites envoyees sont celles "
            "du pipeline (geoBoundaries ADM2), simplifiees a 0.001 degre, soit "
            "0.037 pour cent d'ecart de surface. Signal INDIRECT : voir les "
            "limites d'interpretation."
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
            "ECARTEE. Leur page d'inscription annonce : 'Effective June 1 "
            "2026 EOG is limiting programmatic access via OpenID Client to "
            "paid subscribers.' Verifie le 2026-12-02 : le telechargement "
            "echoue meme avec un compte. Remplacee par VIIRS-GEE-V22, qui "
            "donne le meme produit."
        ),
    },
}

# ---------------------------------------------------------------------------
# Normalisation des noms de territoires
# ---------------------------------------------------------------------------


def normalize(name: str) -> str:
    """Reduit un nom de territoire a une cle de rapprochement stable.

    Minuscules, accents retires, et **tout caractere non alphanumerique**
    remplace par un tiret, les tirets consecutifs etant fusionnes.

    "Al Hoceïma" et "Al Hoceima" donnent tous deux "al-hoceima".

    Pourquoi "tout caractere non alphanumerique" plutot qu'une liste
    ------------------------------------------------------------------
    La premiere version ne traitait que l'apostrophe droite et l'apostrophe
    typographique. Elle a echoue sur le nom "Prefecture de M'diq-Fnideq   "
    de geoBoundaries, qui cumule deux pieges : des espaces en fin de chaine,
    et une TROISIEME variante d'apostrophe Unicode. Enumerer les caracteres
    a traiter est une bataille perdue d'avance ; on inverse donc la logique
    et on ne garde que ce qu'on veut.

    Sans cette fonction, un rapprochement naif perdrait des lignes en silence,
    ce que la regle 5 interdit.
    """
    if name is None:
        return ""
    txt = unicodedata.normalize("NFKD", str(name))
    txt = "".join(ch for ch in txt if not unicodedata.combining(ch))
    txt = re.sub(r"[^a-z0-9]+", "-", txt.lower())
    return txt.strip("-")


# Index inverse : cle normalisee -> territory_id
HCP_LABEL_TO_ID: dict[str, str] = {
    normalize(t["hcp_label"]): t["territory_id"] for t in TERRITORIES
}
TERRITORY_BY_ID: dict[str, dict[str, str]] = {t["territory_id"]: t for t in TERRITORIES}


# ---------------------------------------------------------------------------
# Limites administratives (necessaires a l'agregation zonale VIIRS)
# ---------------------------------------------------------------------------

GEOBOUNDARIES_API = "https://www.geoboundaries.org/api/current/gbOpen/MAR/ADM2/"
BOUNDARIES_SOURCE_ID = "GEOBOUNDARIES-MAR-ADM2"

# geoBoundaries nomme les memes territoires de TROIS facons differentes :
# suffixe anglais ("Al Hoceima Province"), prefixe francais
# ("Province d'Ouezzane"), et parfois une traduction ("Tangier" au lieu de
# "Tanger"). On retire donc les mentions de statut administratif avant de
# comparer, et on garde une courte table d'alias pour les traductions.
ADMIN_PREFIXES = (
    "province-de-", "province-d-", "province-of-",
    "prefecture-de-", "prefecture-d-", "prefecture-of-", "prefecture-",
)
ADMIN_SUFFIXES = ("-province", "-prefecture", "-provinces", "-prefectures")
ADMIN_ALIASES = {
    # geoBoundaries anglicise Tanger.
    "tangier-assilah": "tanger-assilah",
}

# ---------------------------------------------------------------------------
# VIIRS — lumieres nocturnes
# ---------------------------------------------------------------------------

VIIRS_PRODUCT_PAGE = "https://eogdata.mines.edu/products/vnl/"
VIIRS_DOWNLOAD_BASE = "https://eogdata.mines.edu/nighttime_light/annual/v22/"
# L'inscription EOG n'a PAS d'adresse fixe.
#
# https://eogdata.mines.edu/register/ renvoie 404 : ce chemin apparait comme
# lien de navigation sur leur page produit, mais la page n'existe pas.
# Verifie le 2026-12-02.
#
# Le vrai chemin passe par le portail Keycloak : ouvrir n'importe quelle URL
# de telechargement protegee redirige vers "Sign in to your account", et le
# lien "New user? Register" y figure sous le formulaire. L'URL d'inscription
# porte des jetons de session (tab_id, client_data), elle ne peut donc pas
# etre donnee telle quelle.
VIIRS_REGISTER_NOTE = (
    "Ouvrir une URL de telechargement protegee, puis cliquer "
    "'New user? Register' sous le formulaire de connexion."
)
# Le pipeline ne manipule JAMAIS le mot de passe du compte EOG.
#
# Deux voies possibles, dans cet ordre de preference :
#   1. telechargement manuel depuis le navigateur, puis depot du fichier dans
#      data/raw/ — aucun secret n'existe nulle part ;
#   2. jeton d'acces temporaire place dans .env sous EOG_ACCESS_TOKEN, que le
#      script envoie en en-tete Authorization.
#
# Un mot de passe stocke dans un fichier est un mot de passe qui finit par
# fuiter. Un jeton expire tout seul ; c'est le moindre mal des deux.
VIIRS_ENV_TOKEN = "EOG_ACCESS_TOKEN"

VIIRS_YEAR = 2023

# Bande retenue : la moyenne AVEC FOND MASQUE. La page d'EOG la definit comme
# "Average monthly radiance w/ background masked", par opposition a "average"
# qui conserve le fond. Pour une lecture economique, le fond masque evite de
# confondre bruit de capteur et activite reelle.
#
# ATTENTION : la page d'EOG est incoherente avec elle-meme sur l'orthographe.
# Sa liste de bandes ecrit "average-masked" (trait d'union), alors que son
# seul lien de fichier reel utilise "lit_mask" (tiret bas). On accepte donc
# les deux formes a la lecture, et on ne devine aucun nom de fichier.
VIIRS_BAND = "average_masked"
VIIRS_BAND_MOTIFS = ("average_masked", "average-masked", "averagemasked")

# Les bandes annuelles listees par EOG, pour information :
# average, average-masked, cf_cvg, cvg, max, median, median-masked, min
VIIRS_NODATA = -999.0

# Ordre de grandeur du composite mondial, calcule et non releve sur leur page :
# 360 deg x 240 px/deg = 86 400 colonnes ; de 75N a 65S = 140 deg x 240
# = 33 600 lignes ; soit environ 2,9 milliards de pixels. En float32 cela ferait
# ~11,6 Go bruts, mais le GeoTIFF est compresse en interne, donc le fichier
# reel est nettement plus petit. EOG ne publie aucune taille.
VIIRS_GRILLE_ATTENDUE = (86400, 33600)
VIIRS_PAS_ATTENDU = 1 / 240  # 15 secondes d'arc

# Boite englobante du perimetre, en degres (ouest, sud, est, nord).
# Elle sert a ne lire qu'une fenetre du raster mondial, qui pese plusieurs
# gigaoctets et ne tient pas en memoire.
VIIRS_BBOX_MARGIN_DEG = 0.1

# ---------------------------------------------------------------------------
# Tourisme — nuitees dans les etablissements classes
# ---------------------------------------------------------------------------
#
# Source retenue : data.gov.ma, jeu ouvert sous licence ODbL.
#
# Pourquoi pas l'Observatoire du Tourisme, qui est pourtant LA source de
# reference : toutes ses publications affichent "Prix de l'unite : GRATUITE"
# puis "Veuillez vous connecter gratuitement pour telecharger". Gratuit, mais
# derriere un compte. Le pipeline ne cree pas de compte a la place de
# quelqu'un (meme logique que pour VIIRS).
#
# La base de donnees statistiques regionale du HCP (bds-tanger.hcp.ma) aurait
# donne la bonne maille, mais le serveur ne repond pas (verifie 2026-11-30,
# delai depasse sur les ports 80 et 443).

TOURISM_URL = (
    "https://data.gov.ma/data/fr/dataset/d9ed90a8-96d3-44fe-b2e0-b78fe92344b5/"
    "resource/82b24c1a-df0c-49b2-9ce9-34e03833e3f9/download/"
    "evolution-nuitees-realisees-etablissements-hebergement-touristique-par-destination.xlsx"
)
TOURISM_SOURCE_ID = "DATAGOV-NUITEES-DEST"

# Annee retenue : 2019, DERNIERE ANNEE REPRESENTATIVE.
#
# Le fichier couvre 2012-2020. 2020 est la derniere annee disponible, mais
# c'est l'annee de la pandemie : les nuitees de Tanger-Assilah y chutent de
# 1 451 707 a 414 361, soit -71 %. Publier ce chiffre comme "activite
# touristique" a cote d'indicateurs 2024 serait trompeur.
#
# 2019 est donc retenu, au prix d'un decalage de cinq ans avec les autres
# indicateurs. Ce decalage est visible dans indicator_years, pas masque.
# Mettre 2020 ici suffit a changer d'avis.
TOURISM_YEAR = 2019

# Les destinations du fichier ne sont PAS des provinces. Sur les 12 listees,
# une seule appartient au perimetre MVP. Les sept autres territoires n'y
# figurent pas du tout : ce ne sont pas des destinations suivies.
TOURISM_DESTINATIONS = {
    "tanger-assilah": "TNG-01",
}

# ---------------------------------------------------------------------------
# Tourisme — saisie manuelle depuis les publications de l'Observatoire
# ---------------------------------------------------------------------------
#
# Pourquoi une saisie manuelle (regle 3)
# --------------------------------------
# L'Observatoire du Tourisme publie les nuitees par destination, mais ses
# publications exigent un compte. Le pipeline ne cree pas de compte a la
# place de quelqu'un. Aucune source ouverte ne fournit l'equivalent recent :
# data.gov.ma s'arrete en 2020 et ne couvre qu'une destination de la region,
# et la base regionale du HCP est injoignable (verifie trois fois).
#
# La voie prevue par la regle 3 est donc appliquee : la donnee est saisie a
# la main depuis le document source, et c'est la TRACABILITE qui fait la
# difference entre une saisie serieuse et un chiffre sorti de nulle part.
# Chaque ligne porte sa page de PDF et son commentaire.

TOURISM_MANUAL_SOURCE_ID = "OBS-TOUR-MANUEL"
TOURISM_MANUAL_TEMPLATE = "data/raw/_modele_nuitees_manuel.csv"

# Correspondance destination touristique -> territoire.
#
# Une destination n'est PAS une province. Trois cas :
#   - correspondance nette          -> territory_id
#   - destination a cheval          -> None, et JAMAIS de repartition inventee
#   - territoire sans destination   -> absent de cette table
#
# Regle 1 : repartir une destination entre deux provinces au prorata de
# quoi que ce soit serait fabriquer de la donnee. On laisse vide.
TOURISM_DESTINATIONS_MANUEL: dict[str, str | None] = {
    "tanger": "TNG-01",
    "tetouan": "TNG-03",
    "larache": "TNG-05",
    "chefchaouen": "TNG-07",
    "al-hoceima": "TNG-08",
    # A cheval sur M'diq-Fnideq et la cote de Tetouan : non attribuable.
    "tamuda-bay": None,
    "mdiq-fnideq": "TNG-02",
}

# Territoires qui ne sont pas des destinations suivies : leur absence est
# attendue, pas une anomalie.
TOURISM_SANS_DESTINATION = ("TNG-04", "TNG-06")


# ---------------------------------------------------------------------------
# Sources locales : alimentees par un fichier depose dans data/raw/,
# pas par une requete au portail RGPH.
# ---------------------------------------------------------------------------

LOCAL_EXTRACTIONS: list[dict] = [
    {
        "source_id": "VIIRS-GEE-V22",
        "indicator_key": "night_lights",
        # Le dossier contient deux fichiers portant ce source_id : l'export
        # brut d'Earth Engine et notre version normalisee. On designe
        # explicitement la seconde plutot que de compter sur l'ordre
        # alphabetique, qui serait un piege silencieux.
        "file_glob": "VIIRS-GEE-V22__*.normalise.csv",
        # VIIRS n'est pas en 2024 : chaque source porte son propre millesime,
        # repris tel quel dans indicator_years.
        "year": VIIRS_YEAR,
        # Une radiance moyenne ne s'additionne pas : meme controle que pour
        # un taux, la valeur regionale doit etre encadree par les provinces.
        "additive": False,
        "description": "radiance-zonale",
        # L'export Earth Engine ne contient que les 8 provinces : il n'y a
        # pas de ligne regionale a laquelle se confronter.
        "region_row": False,
        "columns": {
            "region": "libelle_region",
            "province": "libelle_province",
            "indicator": "indicateur",
            "value": VALUE_LABEL,
        },
    },
    {
        "source_id": TOURISM_MANUAL_SOURCE_ID,
        "indicator_key": "tourism_activity",
        # L'annee vient de la saisie elle-meme, pas d'une constante : le
        # document source peut etre 2023 ou 2024 selon ce qui est publie.
        "year": None,
        "additive": True,
        "region_row": False,
        "description": "nuitees-saisies",
        # Le millesime est lu dans le fichier, pas fige ici : il depend du
        # document saisi.
        "year_column": "annee",
        "file_glob": f"{TOURISM_MANUAL_SOURCE_ID}__nuitees-saisies__*.csv",
        "columns": {
            "region": "libelle_region",
            "province": "libelle_province",
            "indicator": "indicateur",
            "value": VALUE_LABEL,
        },
    },
    {
        "source_id": "DATAGOV-NUITEES-DEST",
        "indicator_key": "tourism_activity",
        # Source de repli : ouverte mais ancienne (2019) et 1 territoire sur 8.
        # Elle est remplacee des que la saisie manuelle existe (entree suivante),
        # car melanger 2019 et 2024 dans une meme colonne serait incoherent.
        "year": TOURISM_YEAR,
        # Des nuitees s'additionnent, mais la source ne couvre qu'UN des huit
        # territoires et ne publie aucun total regional : il n'y a donc rien
        # a quoi comparer. Le controle de coherence est explicitement saute
        # plutot que de produire un avertissement a chaque execution.
        "additive": True,
        "region_row": False,
        "description": "nuitees-zonales",
        "columns": {
            "region": "libelle_region",
            "province": "libelle_province",
            "indicator": "indicateur",
            "value": VALUE_LABEL,
        },
    },
]


def cle_administrative(nom: str) -> str:
    """Cle de rapprochement pour un nom issu d'une source cartographique.

    Retire la mention de statut administratif, en prefixe comme en suffixe,
    puis applique la table d'alias.
    """
    n = normalize(nom)
    for p in ADMIN_PREFIXES:
        if n.startswith(p):
            n = n[len(p):]
            break
    for s in ADMIN_SUFFIXES:
        if n.endswith(s):
            n = n[: -len(s)]
            break
    return ADMIN_ALIASES.get(n, n)


# ---------------------------------------------------------------------------
# Expositions aux chocs exterieurs ("crash-test")
# ---------------------------------------------------------------------------
#
# Ces donnees alimentent le module de scenarios d'analytics. Elles vivent dans
# un fichier SEPARE (data/processed/exposure_data.*) et ne touchent pas au
# contrat de territorial_data : ce sont des entrees de modele, pas des
# indicateurs du barometre.
#
# Un seul des six canaux proposes est calibrable avec des donnees reelles au
# niveau provincial. Les cinq autres sont documentes comme non couverts, avec
# la raison. Ne pas les remplir avec des valeurs plausibles : une hypothese
# assumee par l'analyste vaut mieux qu'un chiffre d'apparence officielle.

EXPOSURE_YEAR = 2024
EXPOSURE_EMPLOI_LABEL = "Emploi Permanent_Etablissements à but lucratif"

# Jeu "cee_secteurs" : emploi permanent par secteur d'activite.
EXPOSURE_DATASET_SECTEURS = 85
EXPOSURE_SECTEUR_INDUSTRIE = "Industrie"

# Jeu "cee_emploi" : emploi permanent par classe de taille d'etablissement.
EXPOSURE_DATASET_TAILLES = 87
# Un etablissement de 200 salaries et plus, dans cette region, est
# typiquement une unite industrielle de zone franche tournee vers l'export.
EXPOSURE_CLASSES_GRANDES = ("200 et plus",)

# Inventaire des six canaux du crash-test, et ce que les donnees permettent
# reellement d'en faire. Verifie le 2026-12-01.
EXPOSURE_CANAUX: dict[str, dict] = {
    "demande_europeenne": {
        "libelle": "Demande européenne",
        "couvert": True,
        "indicateurs": [
            "industrial_employment_share",
            "large_establishment_employment_share",
        ],
        "source_id": "HCP-CEE-2024",
        "note": (
            "Deux mesures complementaires de la dependance a l'industrie "
            "exportatrice. Ce sont des PROXIES : le recensement economique ne "
            "dit pas si un etablissement exporte."
        ),
    },
    "tourisme_europeen": {
        "libelle": "Tourisme européen",
        "couvert": False,
        "raison": (
            "Les nuitees ne sont publiees que par destination touristique, et "
            "une seule des huit entites y figure. La repartition par nationalite "
            "n'existe qu'au niveau national."
        ),
    },
    "transferts_mre": {
        "libelle": "Transferts des MRE",
        "couvert": False,
        "raison": (
            "Aucun indicateur de migration dans les 29 jeux du portail RGPH 2024 "
            "(verifie jeu par jeu). L'Office des Changes publie au niveau national."
        ),
    },
    "economie_frontaliere": {
        "libelle": "Économie frontalière",
        "couvert": False,
        "raison": (
            "Aucune statistique publique de l'emploi lie au passage de Bab Sebta. "
            "Les etudes citees sont ponctuelles, pas une serie par province."
        ),
    },
    "investissement_public": {
        "libelle": "Investissement public",
        "couvert": False,
        "raison": (
            "Lois de finances et budgets regionaux ne sont pas ventiles par "
            "province sous forme exploitable."
        ),
    },
    "credit_bancaire": {
        "libelle": "Crédit bancaire",
        "couvert": False,
        "raison": (
            "Bank Al-Maghrib publie au niveau regional au mieux. Une valeur "
            "unique pour toute la region ne differencie aucune province, donc "
            "n'apporte rien a un classement d'exposition."
        ),
    },
}

EXPOSURE_KEYS: list[str] = [
    "industrial_employment_share",
    "large_establishment_employment_share",
]
