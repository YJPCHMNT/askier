# From askier/analysis.py, unchanged (comments are in Polish).
# The fix for the character agent's early mistake. The model first lists every mention of a person and says
# whether that person is seen. Code then holds the character list to that inventory: people who are only
# talked about are dropped, and a second entry for someone the text calls by another word is merged.

def tidy_characters(r: CharsResult) -> list[Character]:
    """Pilnuje, żeby lista postaci zgadzała się ze spisem określeń, który model sam zrobił chwilę wcześniej:
    bez osób tylko wspomnianych i bez drugiego wpisu dla kogoś, kogo tekst nazwał innym słowem."""
    present, alias = {}, {}
    for m in r.mentions:
        who, word = m.person.upper().strip(), m.text.upper().strip()
        present[who] = present.get(who, False) or m.presence != "mentioned"
        if word != who:
            alias[word] = who
    # „MĘŻCZYZNA W KOŻUCHU" → „MĘŻCZYZNA", chyba że w scenie jest jeszcze inny mężczyzna
    short = lambda n: re.split(r" (?:W|WE|Z|ZE) ", n)[0]
    shorts = [short(c.name.upper().strip()) for c in r.characters]
    out, seen = [], set()
    for c in r.characters:
        name = c.name.upper().strip()
        name = name if name in present else alias.get(name, name)
        if c.role == "acting" and shorts.count(short(name)) == 1:
            present.setdefault(short(name), present.get(name, True))
            name = short(name)
        if name in seen or (c.role != "speaking" and not present.get(name, True)):
            continue
        seen.add(name)
        out.append(c.model_copy(update={"name": name}))
    return out
