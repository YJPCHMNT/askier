# Excerpt from askier/app.py and askier/limits.py (unchanged code; messages are in Polish).
# Guest account for live demos: it may run everything, but writes only to its own projects.
# Spending is metered per model call; the guest has its own, lower daily budget.

GUEST_ANYWHERE = {"project_new", "project_copy", "chat_send", "analysis_start", "plan_make"}


@app.before_request
def guest_rules():
    if not guest.is_guest() or request.method == "GET" or not request.path.startswith("/api/"):
        return None
    args = request.view_args or {}
    if args.get("kind") == "employees":
        return jsonify(error=guest.CREW), 403
    if request.endpoint == "project_delete":
        ok = guest.owns(db.main().projects.find_one({"_id": args.get("pid")}))
    else:
        ok = request.endpoint in GUEST_ANYWHERE or guest.can_write()
    return None if ok else (jsonify(error=guest.LOCKED), 403)


def check():
    limit = os.getenv("LIMIT_DZIENNY_USD")
    if limit and spent() >= float(limit):
        raise LimitReached(f"Dzienny limit wydatków na modele jest wyczerpany. Wróci jutro. {FREE}")
    if guest.is_guest() and spent("guest_usd") >= guest_limit():
        raise LimitReached(f"Dzienny limit konta gościa jest wyczerpany. Wywołania modeli wrócą jutro. {FREE}")


def add(usd: float):
    inc = {"usd": usd, "calls": 1} | ({"guest_usd": usd} if guest.is_guest() else {})
    db.main().spending.update_one({"_id": _today()}, {"$inc": inc}, upsert=True)


class Meter(BaseCallbackHandler):
    raise_error = True      # bez tego LangChain tylko zapisałby błąd w logu i wysłał zapytanie mimo limitu

    def __init__(self, model: str):
        self.price = PRICES.get(model, UNKNOWN)

    def on_chat_model_start(self, *args, **kwargs):
        check()

    def on_llm_end(self, response, **kwargs):
        u = getattr(response.generations[0][0].message, "usage_metadata", None) or {}
        add((u.get("input_tokens", 0) * self.price[0] + u.get("output_tokens", 0) * self.price[1]) / 1e6)
