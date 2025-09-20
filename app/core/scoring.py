def normalize_score(raw: int) -> int:
    return max(0, min(100, int(raw)))
