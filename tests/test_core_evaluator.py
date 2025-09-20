from app.core.scoring import normalize_score

def test_normalize_score():
    assert normalize_score(-5) == 0
    assert normalize_score(150) == 100
