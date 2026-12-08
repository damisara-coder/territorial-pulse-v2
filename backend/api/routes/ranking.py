from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from api.routes.common import RegionQuery, ServiceDep, YearQuery, error_responses
from api.schemas.responses import RankingResponse

router = APIRouter(tags=["Classement"])


@router.get(
    "/ranking",
    response_model=RankingResponse,
    summary="Classement des territoires",
    description=(
        "Territoires triés par `pulse_score` décroissant (méthode `pulse_score_order`). "
        "Les scores viennent de l'Analytics ; l'API ne fait que trier. En cas d'égalité, "
        "les territoires partagent le même rang (1, 2, 2, 4). Les territoires sans score "
        "sont listés dans `unranked`, jamais placés en dernier. `total` compte tous les "
        "territoires classés, même si `limit` en renvoie moins."
    ),
    responses=error_responses(422, 503),
)
def get_ranking(
    service: ServiceDep,
    region: RegionQuery = None,
    year: YearQuery = None,
    limit: Annotated[int | None, Query(ge=1, le=100, description="Nombre maximum d'éléments renvoyés.")] = None,
) -> RankingResponse:
    return service.ranking(region=region, year=year, limit=limit)
