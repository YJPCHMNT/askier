# Excerpt from askier/analysis.py and askier/scene_edit.py (unchanged code; comments are in Polish).
# The model must give a quote for every finding. Code, not the model, checks that the quote is really in the scene,
# and fields a human corrected are never overwritten by a new model run.

def count_quotes(fields: dict, text: str) -> tuple[int, int]:
    """Ile cytatów modelu naprawdę stoi w tekście sceny — sprawdza kod, nie model."""
    flat = " ".join(text.split()).lower()
    quotes = [fields[k] for k in ("location_quote", "weather_quote") if fields.get(k)]
    for v in fields.values():
        if isinstance(v, list):
            quotes += [e["quote"] for e in v if isinstance(e, dict) and e.get("quote")]
    return sum(" ".join(q.split()).lower() in flat for q in quotes), len(quotes)


def store_model_result(sid: str, fields: dict) -> list[str]:
    """Zapis wyniku agenta. Pola poprawione ręcznie zostają, zwraca ich nazwy."""
    edited = (db.mongo().scenes.find_one({"_id": sid}, {"edited": 1}) or {}).get("edited") or []
    kept = [k for k in fields if k in edited]
    db.mongo().scenes.update_one({"_id": sid}, {"$set": {(f"model.{k}" if k in kept else k): v for k, v in fields.items()}})
    return kept
