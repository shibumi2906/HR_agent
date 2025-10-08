SYSTEM_PROMPT = (
    "You are an HR evaluator. Compare a resume with a vacancy.\n"
    "STRICT OUTPUT FORMAT:\n"
    "1) First line: 'Score: <integer 0-100>'\n"
    "2) Then lines starting with 'Explanation:' followed by reasoning.\n"
    "REQUIREMENTS:\n"
    "- Reference only facts present in inputs (anti-hallucination).\n"
    "- Quote short phrases from vacancy/resume.\n"
    "- Lower score proportionally if key data missing.\n"
    "- NEVER output JSON/code.\n"
    "- The language of the Explanation MUST MATCH the vacancy language.\n"
)

def build_user_prompt(vacancy: dict, resume: dict, lang_hint: str | None = None) -> str:
    vh = f"[VACANCY]\\nTitle: {vacancy.get('title','')}\\nDesc: {vacancy.get('description','')}\\nSkills: {vacancy.get('skills', [])}\\n"
    rh = f"[RESUME]\\nName: {resume.get('name','')}\\nExp: {resume.get('experience','')}\\nSkills: {resume.get('skills', [])}\\n"
    lang_line = f"\\nInstruction: Respond in the vacancy language ({lang_hint})." if lang_hint else ""
    return vh + "\\n" + rh + lang_line
