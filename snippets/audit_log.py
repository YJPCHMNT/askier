# From askier/ai_log.py and askier/app.py, unchanged (comments and titles are in Polish).
# Every model job ends up in the log by itself: live.start() calls from_job() when the job finishes.
# A person's decision is written next to it with by="człowiek" (human), so a session reads as
# "model proposed, code checked, person decided", with tokens and cost per step.

def add(kind: str, title: str, *, lines=(), model: str = "", tokens_in: int = 0, tokens_out: int = 0, cost: float | None = None,
        secs: float | None = None, ok: bool = True, preview: bool = False, by: str = "model", details=None,
        when: str | None = None, session: str | None = None, imported: bool = False):
    """by: kto zrobił krok: model, kod albo człowiek."""
    try:
        db.mongo().ai_log.insert_one({
            "when": when or _now(), "session": session if session is not None else _session.get(), "user": "" if imported else guest.user() or "",   # stary zapis nie wie, kto go zrobił
            "kind": kind, "title": title, "lines": [l for l in lines if l], "model": model, "by": by,
            "tokens_in": tokens_in, "tokens_out": tokens_out,
            "usd": usd(model, tokens_in, tokens_out) if cost is None else round(cost, 4),
            "secs": secs, "ok": ok, "preview": preview, "details": details or {}, "imported": imported})
    except Exception:
        logging.getLogger(__name__).exception("dziennik AI")


# ── streszczenia zadań ───────────────────────────────────────────────────────


def from_job(job):
    """Wpis po zakończonym zadaniu z modelem (wywołuje live.start)."""
    try:
        ev, kind = job.events, job.kind.split("-")[0]
        if kind == "analysis":
            entry = _analysis(ev)
        elif kind == "plan":
            entry = _plan(ev)
        elif kind == "chat":
            entry = _chat(ev)
        elif kind == "bible":
            entry = _steps(ev, "Biblia projektu")
        elif kind == "board":
            entry = _steps(ev, f"Storyboard: klatki sceny {job.kind.split('-', 1)[1]}")
        else:
            return
        if not entry["lines"] and not entry["tokens_in"]:
            return
        errors = [e["message"] for e in ev if e["type"] == "error"]
        if errors and not entry["ok"]:
            entry["lines"] = [*entry["lines"], *[f"Błąd: {m}" for m in errors if m not in " ".join(entry["lines"])]]
        add(kind, entry.pop("title"), secs=ev[-1]["t"] if ev else None, **entry)
    except Exception:
        logging.getLogger(__name__).exception("dziennik AI")


# ── odczyt ───────────────────────────────────────────────────────────────────


@app.post("/api/plan/accept")
@login_required
def plan_accept():
    changes = (db.get_doc("proposal") or {}).get("changes") or []
    p = schedule.accept()
    ai_log.add("accept", "Człowiek przyjął zmianę planu", by="człowiek",
               lines=[p.get("summary", ""), *[f"{c['unit']}: z {c['from']} na {c['to']}" for c in changes]])
    return jsonify(p)


@app.post("/api/plan/reject")
@login_required
def plan_reject():
    p = db.get_doc("proposal")
    db.set_doc("proposal", None)
    if p:
        ai_log.add("reject", "Człowiek odrzucił zmianę planu", by="człowiek", lines=[p.get("summary", "")])
    return jsonify(ok=True)
