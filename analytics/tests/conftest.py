import pytest

from analytics.core.loader import prepare_panel
from analytics.core.scoring import PulseModel
from analytics.mock.generator import generate_mock_panel


@pytest.fixture(scope="session")
def panel():
    df, _ = prepare_panel(generate_mock_panel())
    return df


@pytest.fixture()
def model(panel):
    return PulseModel().fit(panel)


@pytest.fixture(scope="session")
def nowcast(panel):
    from analytics.models.nowcasting import run_nowcast
    return run_nowcast(panel)


@pytest.fixture()
def nmodel(model, nowcast):
    from analytics.models.nowcasting import apply_nowcast_to_scores
    apply_nowcast_to_scores(model, nowcast)
    return model
