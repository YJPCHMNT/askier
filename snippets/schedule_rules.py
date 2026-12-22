# Excerpt from askier/schedule.py (unchanged code; comments and messages are in Polish).
# 1) check(): the hard rules of a shooting day. An empty list means the plan is valid.
# 2) the propose-check-repair loop inside run(): the model proposes, code checks, errors go back, at most 3 rounds,
#    then a deterministic solver takes over.

MAX_PAGES = 3.0        # strony scenariusza na dzień
MOVE_MIN = 30          # przejazd między lokacjami
START_MIN = 7 * 60     # początek zdjęć
MIN_PER_PAGE = 150     # ok. 2,5 h na stronę
MAX_ROUNDS = 3
MAX_SCENES = 8


def check(days: list[dict], units: list[dict], feasible: dict) -> list[str]:
    """Twarde reguły. Pusta lista = plan poprawny."""
    by_id, errors, seen = {u["id"]: u for u in units}, [], []
    dates = [d["date"] for d in days]
    if len(dates) != len(set(dates)):
        errors.append("Ten sam dzień występuje w planie dwa razy.")
    for d in days:
        known = [by_id[x] for x in d["units"] if x in by_id]
        errors += [f"{x}: nie ma takiej sceny do zaplanowania." for x in d["units"] if x not in by_id]
        seen += [u["id"] for u in known]
        if not known:
            errors.append(f"{d['date']}: dzień bez scen.")
        pages = sum(u["pages"] for u in known)
        if pages > MAX_PAGES + 1e-6:
            errors.append(f"{d['date']}: {fmt(pages)} strony, limit to {fmt(MAX_PAGES)}.")
        for u in known:
            why = feasible.get(u["scene"], {}).get(d["date"])
            if why is None:
                errors.append(f"{d['date']}: to nie jest dzień zdjęciowy.")
                break
            if why:
                errors.append(f"{d['date']}, {u['id']}: {', '.join(sorted(set(why)))}.")
        places = [u["location"] for u in known]
        runs = [p for i, p in enumerate(places) if i == 0 or places[i - 1] != p]
        errors += [f"{d['date']}: powrót do „{p}” tego samego dnia." for p in sorted(set(runs)) if runs.count(p) > 1]
    errors += [f"{u['id']}: w planie {seen.count(u['id'])} razy, powinna być raz."
               for u in units if seen.count(u["id"]) != 1]
    return errors


# ... inside run(job, scene_ids, ...):
    if use_model and models.ready():
        user = _payload(units, feasible, previous, without)
        messages = [("system", SYSTEM), ("human", user)]
        for n in range(1, MAX_ROUNDS + 1):
            job.emit("round", n=n, model=models.model_id("plan"), system=SYSTEM, prompt=messages[-1][1])
            plan = ask_model(job, messages)
            proposal = [d.model_dump() for d in plan.days]
            errors = check(proposal, units, feasible)
            job.emit("check", n=n, errors=errors, days=proposal)
            if not errors:
                days, summary, author = proposal, plan.summary, "model"
                break
            messages += [("ai", plan.model_dump_json()),
                         ("human", "Program znalazł błędy. Popraw plan:\n- " + "\n- ".join(errors))]
        else:
            job.emit("fallback", message="Model nie spełnił reguł w trzech podejściach. Plan układa kod.")
    if days is None:
        days = solve(units, feasible, previous)
        if days is None:
            job.emit("impossible", reasons=["Tych scen nie da się zmieścić w dostępnych dniach przy limicie 3 stron dziennie."])
            return
        summary = "Plan ułożony samymi regułami, bez modelu językowego."
        job.emit("check", n=0, errors=check(days, units, feasible), days=days)
