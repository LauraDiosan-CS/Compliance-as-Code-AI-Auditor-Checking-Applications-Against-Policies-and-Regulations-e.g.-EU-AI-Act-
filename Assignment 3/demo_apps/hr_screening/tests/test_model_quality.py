"""Release gate: the ranker must keep its declared accuracy on the 2023 hold-out set."""
from talentrank.scoring import load_model


def test_auc_above_threshold(holdout):
    model = load_model()
    assert model.evaluate_auc(holdout) >= 0.85
