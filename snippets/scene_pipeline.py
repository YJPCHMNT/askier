# From askier/analysis.py, unchanged (comments are in Polish).
# What happens to one scene and one agent: mask contact details, call the model with a fixed output schema,
# put the real values back, let code overrule the model on place and time when the heading is readable,
# count the quotes, and store the result without touching fields a person has already corrected.
# `differ` keeps every case where the model disagreed with the heading, so it shows up in the log.

PLACE = ("int_ext", "location", "sub_locations", "time_of_day")


def heading_first(scene: dict, fields: dict) -> tuple[dict, list[dict]]:
    """Miejsce i porę z czytelnego nagłówka ustala kod, bo to reguła, nie interpretacja. Model uzupełnia tylko to,
    czego nagłówek nie mówi (np. „KLATKA SCHODOWA -" bez pory). Zwraca pola i różnice: gdzie model mówił inaczej."""
    code = script.from_heading(scene)
    taken = [k for k in PLACE if code[k]]
    differ = [{"field": k, "model": fields.get(k), "code": code[k]} for k in taken if fields.get(k) != code[k]]
    return {**fields, **{k: code[k] for k in taken}, "location_quote": code["location_quote"], "from_heading": taken}, differ


def user_message(scene: dict, vault: pii.Vault | None = None) -> str:
    # Tekst sceny to dane, nie polecenia — nie może zamknąć znacznika <scene>. Dane osobowe idą jako znaczniki.
    safe = (vault or pii.Vault()).text(scene["text"]).replace("</scene>", "< /scene>")
    return f'<scene id="{scene["_id"]}">\n{safe}\n</scene>'


    def one(agent, scene):
        job.emit("call_start", agent=agent, scene=scene["_id"])
        t0 = time.monotonic()
        try:
            vault = pii.Vault()
            result, usage = models.structured(instructions(agent), user_message(scene, vault), SCHEMAS[agent])
            fields = vault.reveal_obj(to_fields(agent, result))
            differ = []
            if agent == "locations":
                fields, differ = heading_first(scene, fields)
            good, total = count_quotes(fields, scene["text"])
            kept = scene_edit.store_model_result(scene["_id"], fields) if save else \
                [k for k in fields if k in (scene.get("edited") or [])]
            job.emit("call_done", agent=agent, scene=scene["_id"], ok=True, fields=fields, kept=kept,
                     quotes_ok=good, quotes=total, masked=vault.count, differ=differ, secs=round(time.monotonic() - t0, 1), **usage)
            return True
        except Exception as exc:
            job.emit("call_done", agent=agent, scene=scene["_id"], ok=False, error=models.human_error(exc),
                     secs=round(time.monotonic() - t0, 1))
            return False
