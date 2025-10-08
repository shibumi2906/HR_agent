def clean_explanation(text: str) -> str:
    return text.strip().replace("Explanation:", "").strip()
