
from analytics.models.typology import typology


def test_typology_names_extremes(model):
    t = typology(model)
    assert t["assignment"]["TTA-01"] == "Moteurs"
    assert t["assignment"]["TTA-08"] == "Fragiles"
