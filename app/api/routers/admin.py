from fastapi import APIRouter

router = APIRouter()
PROMPT = "Default HR evaluator prompt"

@router.get("/admin/prompt")
async def get_prompt():
    return {"prompt": PROMPT}

@router.post("/admin/prompt")
async def set_prompt(data: dict):
    global PROMPT
    PROMPT = data.get("prompt", PROMPT)
    return {"status": "updated", "prompt": PROMPT}
