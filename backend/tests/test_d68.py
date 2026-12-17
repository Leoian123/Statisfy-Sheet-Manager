"""D68: il Bestiario propone livello e rarità all'incontro. Quando il Master aggiunge una creatura a un incontro
(scontro al volo, scontro in corso, incontro della Forgia) il livello di base e la rarità della specie arrivano già
scritti; ciò che il Master scrive vince e vale per quell'esemplare; una specie senza livello o rarità non propone
nulla e resta ciò che c'era prima (livello 1, Comune). La specie si indica per id, la rarità si salva come chiave."""
from conftest import BESTIARIO_SEED
from app import rules
from app.db import SessionLocal
from app.models import CreaturaIstanza

C = "/api/catalogo"


def chiedi(client, h, metodo, percorso, atteso, **corpo):
    r = client.request(metodo, percorso, headers=h, **({"json": corpo} if corpo or metodo in ("POST", "PATCH") else {}))
    assert r.status_code == atteso, f"{metodo} {percorso}: {r.status_code} {r.text}"
    return r.json()


def specie(client, master, nome, **campi) -> int:
    return chiedi(client, master, "POST", f"{C}/creature", 201, nome=nome, **campi)["id"]


def del_bestiario(client, master, **criteri) -> dict:
    return next(x for x in chiedi(client, master, "GET", f"{C}/creature", 200)["creature"]
                if all(x[k] == v for k, v in criteri.items()))


def avvia(client, master, *righe, atteso=200):
    return chiedi(client, master, "POST", "/api/scontri", atteso, pg_ids=[1], creature=list(righe), tiri={"ini:p1": 20})


def nemici(sc) -> list[dict]:
    return [c for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici"]


def esemplare(cb) -> tuple[int, int, str | None]:
    """(specie, livello, nome proprio) dell'esemplare salvato per quel combattente."""
    with SessionLocal() as db:
        e = db.get(CreaturaIstanza, cb["creatura_id"])
        return e.creatura_id, e.livello, e.nome


def vita(livello, rarita) -> float:
    return rules.creature(livello, rarita, "Normale")["hp"]


# ---------------------------------------------------------------- scontro al volo

def test_omitted_level_and_rarity_come_from_the_species(client, master):
    lupo = specie(client, master, "Lupo delle nevi", livello_base=3, rarita="raro", alias=["Lupo bianco"])
    sc = avvia(client, master, {"creatura_id": lupo})  # solo la specie, per id
    (n,) = nemici(sc)
    assert n["nome"] == "Lupo delle nevi" and n["hp"] == vita(3, "raro") != vita(1, "comune")
    assert esemplare(n) == (lupo, 3, None)
    assert del_bestiario(client, master, id=lupo)["esemplari"] == 1


def test_a_known_name_proposes_like_the_id(client, master):
    lupo = specie(client, master, "Lupo delle nevi", livello_base=3, rarita="raro", alias=["Lupo bianco"])
    sc = avvia(client, master, {"name": "lupo  delle nevi", "count": 2}, {"name": "Lupo bianco"})
    a, b, c = nemici(sc)
    assert [x["hp"] for x in (a, b, c)] == [vita(3, "raro")] * 3
    assert {esemplare(x)[:2] for x in (a, b, c)} == {(lupo, 3)}
    assert len([x for x in chiedi(client, master, "GET", f"{C}/creature", 200)["creature"]
                if x["nome"] not in BESTIARIO_SEED]) == 1  # nessuna specie nuova (D407: il bestiario di partenza a parte)


def test_explicit_values_win_and_belong_to_the_exemplar(client, master):
    lupo = specie(client, master, "Lupo delle nevi", livello_base=3, rarita="raro")
    sc = avvia(client, master, {"creatura_id": lupo, "name": "Capobranco", "level": 10, "rarity": "Epico"},
               {"creatura_id": lupo, "level": 7}, {"creatura_id": lupo, "rarity": "non_comune"},
               {"creatura_id": lupo, "level": 0})  # zero è un livello scritto, non un campo vuoto
    capo, a, b, c = nemici(sc)
    assert capo["nome"] == "Capobranco" and capo["hp"] == vita(10, "epico")
    assert esemplare(capo) == (lupo, 10, "Capobranco")
    assert a["hp"] == vita(7, "raro") and esemplare(a)[:2] == (lupo, 7)        # il livello è suo, la rarità proposta
    assert b["hp"] == vita(3, "non_comune") and esemplare(b)[:2] == (lupo, 3)  # la rarità è sua, il livello proposto
    assert c["hp"] == vita(0, "raro") and esemplare(c)[:2] == (lupo, 0)
    s = del_bestiario(client, master, id=lupo)  # la specie non cambia
    assert (s["livello_base"], s["rarita"], s["esemplari"]) == (3, "raro", 4)


def test_a_species_without_level_or_rarity_proposes_nothing(client, master):
    vuota = specie(client, master, "Ombra")
    solo_livello = specie(client, master, "Orso", livello_base=12)
    solo_rarita = specie(client, master, "Fenice", rarita="leggendario")
    sc = avvia(client, master, {"creatura_id": vuota}, {"creatura_id": solo_livello}, {"creatura_id": solo_rarita},
               {"name": "Mai vista"})
    o, orso, fenice, nuova = nemici(sc)
    assert o["hp"] == vita(1, "comune") and esemplare(o)[:2] == (vuota, 1)  # come prima: livello 1, Comune
    assert orso["hp"] == vita(12, "comune") and esemplare(orso)[:2] == (solo_livello, 12)
    assert fenice["hp"] == vita(1, "leggendario") and esemplare(fenice)[:2] == (solo_rarita, 1)
    assert nuova["hp"] == vita(1, "comune")  # un nome nuovo nasce abbozzo (D6) e non propone nulla
    bozza = del_bestiario(client, master, nome="Mai vista")
    assert (bozza["abbozzo"], bozza["livello_base"], bozza["rarita"]) == (True, None, None)


def test_bad_rows(client, master):
    assert "Bestiario" in avvia(client, master, {"creatura_id": 999999}, atteso=404)["detail"]
    avvia(client, master, {"count": 2}, atteso=422)               # né nome né specie
    avvia(client, master, {"name": "  ", "level": 3}, atteso=422)
    assert chiedi(client, master, "GET", "/api/scontri/attivo", 200)["scontro"] is None


def test_added_to_a_running_battle(client, master):
    lupo = specie(client, master, "Lupo delle nevi", livello_base=3, rarita="raro")
    sc = avvia(client, master, {"name": "Bandito", "level": 5, "rarity": "Comune"})
    sc = chiedi(client, master, "POST", f"/api/scontri/{sc['id']}/aggiungi", 200, version=sc["version"],
                creature=[{"creatura_id": lupo, "count": 2}, {"creatura_id": lupo, "level": 9, "rarity": "divino"}])
    per_nome = {c["nome"]: c for c in nemici(sc)}
    assert per_nome["Lupo delle nevi A"]["hp"] == per_nome["Lupo delle nevi B"]["hp"] == vita(3, "raro")
    assert esemplare(per_nome["Lupo delle nevi A"]) == (lupo, 3, "Lupo delle nevi A")
    terzo = next(c for c in nemici(sc) if c["hp"] == vita(9, "divino"))
    assert esemplare(terzo)[:2] == (lupo, 9)
    chiedi(client, master, "POST", f"/api/scontri/{sc['id']}/aggiungi", 404, version=sc["version"],
           creature=[{"creatura_id": 999999}])


def test_candidates_carry_what_the_bestiary_proposes(client, master):
    lupo = specie(client, master, "Lupo delle nevi", livello_base=3, rarita="raro", alias=["Lupo bianco"])
    via = specie(client, master, "Dodo")
    chiedi(client, master, "POST", f"{C}/creature/{via}/archivia", 200)
    r = chiedi(client, master, "GET", "/api/scontri/candidati", 200)
    assert [x for x in r["bestiario"] if x["nome"] not in BESTIARIO_SEED] == [
        {"id": lupo, "nome": "Lupo delle nevi", "alias": ["Lupo bianco"], "livello_base": 3, "rarita": "raro",
         "rarita_nome": "Raro", "taglia": None, "concede": []}]  # una specie archiviata non si propone (D407: la taglia proposta)
    assert r["rarita"] == rules.rarita_vocabolario()


# ---------------------------------------------------------------- incontro della Forgia

def bozza(*righe) -> dict:
    return {"name": "Imboscata", "place": "Bosco", "party": [1, 2], "level": 100, "creatures": list(righe),
            "masterDiff": "Facile"}


def salva(client, master, *righe, atteso=201) -> dict:
    return chiedi(client, master, "POST", "/api/forge/entries", atteso, kind="encounters", draft=bozza(*righe))


def test_forge_encounter_rows(client, master):
    lupo = specie(client, master, "Lupo delle nevi", livello_base=3, rarita="raro")
    orso = specie(client, master, "Orso")
    meta = chiedi(client, master, "GET", "/api/forge/meta", 200)
    assert {"id": lupo, "nome": "Lupo delle nevi", "alias": [], "livello_base": 3, "rarita": "raro",
            "rarita_nome": "Raro", "taglia": None, "concede": []} in meta["bestiario"]
    assert [r["chiave"] for r in meta["rarities"]] == list(rules.rarita_chiavi())
    voce = salva(client, master,
                 {"creatura_id": lupo, "name": "Lupo delle nevi", "count": 2, "size": "Normale"},             # proposti
                 {"creatura_id": lupo, "name": "Capobranco", "level": 10, "rarity": "Epico", "count": 1},     # scritti
                 {"name": "lupo delle nevi", "level": None, "rarity": "", "count": 1},                        # per nome
                 {"name": "Bandito", "level": 5, "rarity": "Non Comune", "count": 3, "size": "Normale"})["entry"]
    righe = voce["data"]["creatures"]
    assert [(r.get("creatura_id"), r["name"], r["level"], r["rarity"]) for r in righe] == [
        (lupo, "Lupo delle nevi", 3, "raro"), (lupo, "Capobranco", 10, "epico"), (lupo, "lupo delle nevi", 3, "raro"),
        (None, "Bandito", 5, "non_comune")]  # la rarità si salva come chiave; un nome nuovo non ha ancora una specie
    assert righe[0]["hp"] == vita(3, "raro") and righe[1]["hp"] == vita(10, "epico")
    # l'anteprima calcola con ciò che il Bestiario propone
    pv = chiedi(client, master, "POST", "/api/forge/preview", 200, kind="encounters",
                draft=bozza({"creatura_id": lupo, "name": "Lupo delle nevi", "count": 1, "size": "Normale"}))
    assert pv["computed"]["creatures"][0]["hp"] == vita(3, "raro")
    # una specie senza livello non ne propone: il passo resta da completare, come prima
    assert "livello della creatura 1" in salva(client, master, {"creatura_id": orso, "name": "Orso", "count": 1},
                                               atteso=422)["detail"]
    assert "rarità della creatura 1" in salva(client, master, {"name": "Orso", "level": 4, "rarity": "Boh", "count": 1},
                                              atteso=422)["detail"]
    # gli estremi del livello sono quelli di uno scontro: una specie di livello 0 o sopra 999 entra anche da qui
    estremi = salva(client, master, {"creatura_id": orso, "name": "Cucciolo", "level": 0, "rarity": "comune", "count": 1},
                    {"creatura_id": orso, "name": "Antico", "level": 1500, "rarity": "comune", "count": 1})["entry"]
    assert [(r["creatura_id"], r["name"], r["level"], r["hp"]) for r in estremi["data"]["creatures"]] == [
        (orso, "Cucciolo", 0, vita(0, "comune")), (orso, "Antico", 1500, vita(1500, "comune"))]
    assert "da 0 a 9999" in salva(client, master, {"name": "Orso", "level": -1, "rarity": "comune", "count": 1}, atteso=422)["detail"]
    # lo scontro che parte dall'incontro usa la specie per id, anche con un nome proprio
    sc = chiedi(client, master, "POST", "/api/scontri", 200, encounter_id=voce["id"])
    per_nome = {c["nome"]: c for c in nemici(sc)}
    assert esemplare(per_nome["Capobranco"]) == (lupo, 10, "Capobranco")
    assert esemplare(per_nome["Lupo delle nevi A"])[:2] == (lupo, 3)
    nomi = {c["nome"] for c in chiedi(client, master, "GET", f"{C}/creature", 200)["creature"]}
    assert nomi - set(BESTIARIO_SEED) == {"Lupo delle nevi", "Orso", "Bandito"}  # «Capobranco» non è diventato una specie
    assert del_bestiario(client, master, id=lupo)["esemplari"] == 4


def test_rarity_keys_read_like_names_in_the_encounter_numbers():
    per_chiave = [{"name": "Lupo", "level": 10, "rarity": "raro", "count": 2, "size": "Normale"}]
    per_nome = [{**per_chiave[0], "rarity": "Raro"}]
    assert rules.exp_for(10, per_chiave) == rules.exp_for(10, per_nome)
    assert "(Raro)" in rules.exp_for(10, per_chiave)["parts"][0]
    assert rules.top_rarity(per_chiave) == "Raro"
    import random
    assert rules.make_drop_profile(per_chiave, random.Random(7))["mats"][0]["rarity"] == "Raro"
