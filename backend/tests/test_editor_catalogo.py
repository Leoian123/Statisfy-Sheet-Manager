"""Editor del catalogo (docs/migrazione/EDITOR_CATALOGO.md): statistiche, risorse con formule e rigenerazioni,
contesti, sfere con i giudizi di compatibilità, domini divini, dei, status, bestiario.

Per ogni editor: il Master crea, modifica, archivia e riporta nel catalogo; un giocatore è rifiutato; i dati non
validi sono rifiutati; i nomi sono unici dentro il tipo (D34); archiviare non rompe ciò che indica la voce.
In più: negli editor uno status si sceglie dal catalogo (D4), i modelli della Forgia usano solo status del catalogo."""
import pytest
from sqlalchemy import select

from app import abilita, creature, dei, mech, mech_templates, risorse, rules, statistiche, status
from app import tipi_danno as TD
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, CreaturaIstanza, VoceFlag
from conftest import BESTIARIO_SEED, STATUS_AGGIUNTI, STATUS_PASSO9
from test_scontri import start

C = "/api/catalogo"


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def chiedi(client, h, metodo, percorso, atteso, **corpo):
    r = client.request(metodo, percorso, headers=h, **({"json": corpo} if corpo or metodo in ("POST", "PATCH", "PUT") else {}))
    assert r.status_code == atteso, f"{metodo} {percorso}: {r.status_code} {r.text}"
    return r.json()


def una(lista: list[dict], **criteri) -> dict:
    return next(x for x in lista if all(x[k] == v for k, v in criteri.items()))


# ---------------------------------------------------------------- permessi

ROTTE = [
    ("GET", f"{C}/statistiche"), ("POST", f"{C}/statistiche"), ("PATCH", f"{C}/statistiche/1"),
    ("POST", f"{C}/statistiche/1/archivia"), ("POST", f"{C}/statistiche/1/ripristina"),
    ("GET", f"{C}/risorse"), ("POST", f"{C}/risorse"), ("PATCH", f"{C}/risorse/1"), ("POST", f"{C}/risorse/1/archivia"),
    ("POST", f"{C}/risorse/1/ripristina"), ("PUT", f"{C}/risorse/1/rigenerazioni/1"), ("DELETE", f"{C}/risorse/1/rigenerazioni/1"),
    ("PUT", f"{C}/risorse/1/personaggi/1"), ("DELETE", f"{C}/risorse/1/personaggi/1"),
    ("POST", f"{C}/contesti"), ("PATCH", f"{C}/contesti/1"), ("POST", f"{C}/contesti/1/archivia"), ("POST", f"{C}/contesti/1/ripristina"),
    ("GET", f"{C}/magia"), ("POST", f"{C}/sfere"), ("PATCH", f"{C}/sfere/1"), ("POST", f"{C}/sfere/1/archivia"),
    ("POST", f"{C}/sfere/1/ripristina"), ("PATCH", f"{C}/domini/1"), ("POST", f"{C}/domini/1/archivia"),
    ("POST", f"{C}/domini/1/ripristina"), ("POST", f"{C}/dei"), ("PATCH", f"{C}/dei/1"), ("POST", f"{C}/dei/1/archivia"),
    ("POST", f"{C}/dei/1/ripristina"),
    ("GET", f"{C}/creature"), ("POST", f"{C}/creature"), ("PATCH", f"{C}/creature/1"), ("POST", f"{C}/creature/1/archivia"),
    ("POST", f"{C}/creature/1/ripristina"),
    ("GET", "/api/status"), ("POST", "/api/status"), ("PATCH", "/api/status/1"), ("POST", "/api/status/1/archivia"),
    ("POST", "/api/status/1/ripristina"), ("POST", "/api/status/combinazioni"), ("DELETE", "/api/status/combinazioni/1"),
]


def test_a_player_is_refused_by_every_editor_route(client, p1):
    for metodo, percorso in ROTTE:
        r = client.request(metodo, percorso, headers=p1, **({} if metodo in ("GET", "DELETE") else {"json": {}}))
        assert r.status_code == 403 and r.json()["detail"] == "Operazione riservata al Master.", (metodo, percorso, r.text)
        assert client.request(metodo, percorso).status_code == 401, (metodo, percorso)


def test_unknown_ids_and_unknown_fields_are_refused(client, master):
    for percorso in (f"{C}/statistiche/999999", f"{C}/risorse/999999", f"{C}/contesti/999999", f"{C}/sfere/999999",
                     f"{C}/domini/999999", f"{C}/dei/999999", f"{C}/creature/999999", "/api/status/999999"):
        chiedi(client, master, "PATCH", percorso, 404, nome="Nessuno")
        chiedi(client, master, "POST", f"{percorso}/archivia", 404)
        chiedi(client, master, "POST", f"{percorso}/ripristina", 404)
        chiedi(client, master, "PATCH", percorso, 422, non_esiste=1)  # un campo che non esiste è rifiutato
    # una voce di un altro tipo non è quella che l'editor cerca: l'id di una sfera non è una statistica
    sfera = chiedi(client, master, "GET", f"{C}/magia", 200)["sfere"][0]["id"]
    chiedi(client, master, "PATCH", f"{C}/statistiche/{sfera}", 404, nome="Ignis")
    chiedi(client, master, "PATCH", f"/api/status/{sfera}", 404, nome="Ignis")


# ---------------------------------------------------------------- statistiche

def test_statistics_editor(client, master):
    cat = chiedi(client, master, "GET", f"{C}/statistiche", 200)
    assert [s["codice"] for s in cat["statistiche"] if s["di_sistema"]] == list(rules.BASE_STATS)
    assert {f["key"] for f in cat["flags"]} == {"fede", "fortuna", "autorita"}  # D364
    cat = chiedi(client, master, "POST", f"{C}/statistiche", 201, codice="DEV", nome="Devozione", flags=["fede"],
                 descrizione="Quanto il dio ascolta.", alias=["Pietà"])
    dev = una(cat["statistiche"], id=cat["id"])
    assert (dev["codice"], dev["nome"], dev["flags"], dev["alias"], dev["di_sistema"], dev["archiviata"], dev["portatori"]) \
        == ("DEV", "Devozione", ["fede"], ["Pietà"], False, False, 0)
    # unicità: codice (maiuscole comprese), nome e altri nomi dentro il tipo (D34)
    assert "codice DEV" in chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="dev", nome="Altra")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="DV2", nome="devozione")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="DV2", nome="pieta")["detail"]
    assert "codice STR" in chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="str", nome="Forzuta")["detail"]
    # dati non validi
    chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="TROPPOLUNGO1", nome="X")
    chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="A B", nome="X")
    chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="ZZ", nome="")
    assert "non è un flag" in chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="ZZ", nome="Z", flags=["scudo"])["detail"]
    # un flag è di una statistica sola: le formule cercano «la statistica con quel flag»
    r = chiedi(client, master, "POST", f"{C}/statistiche", 422, codice="FD2", nome="Zelo", flags=["fede"])
    assert "già della statistica DEV" in r["detail"]
    zelo = chiedi(client, master, "POST", f"{C}/statistiche", 201, codice="ZEL", nome="Zelo")["id"]
    assert "già della statistica DEV" in chiedi(client, master, "PATCH", f"{C}/statistiche/{zelo}", 422, flags=["fede"])["detail"]
    # il flag passa da una statistica all'altra togliendolo prima
    # modifica: nome e flag di un'emergente. Il codice non cambia mai (audit, A5): è ciò che oggetti, titoli e razze
    # scrivono ancora per indicarla. Rimandare il codice che ha già non è un errore
    r = chiedi(client, master, "PATCH", f"{C}/statistiche/{dev['id']}", 422, codice="DVZ", nome="Devozione sacra")
    assert "Il codice di una statistica non cambia" in r["detail"]
    cat = chiedi(client, master, "GET", f"{C}/statistiche", 200)
    assert (una(cat["statistiche"], id=dev["id"])["codice"], una(cat["statistiche"], id=dev["id"])["nome"]) == ("DEV", "Devozione")
    cat = chiedi(client, master, "PATCH", f"{C}/statistiche/{dev['id']}", 200, codice="DEV", nome="Devozione sacra", flags=[], alias=[])
    assert (una(cat["statistiche"], id=dev["id"])["codice"], una(cat["statistiche"], id=dev["id"])["flags"]) == ("DEV", [])
    cat = chiedi(client, master, "PATCH", f"{C}/statistiche/{zelo}", 200, flags=["fede"])
    assert una(cat["statistiche"], id=zelo)["flags"] == ["fede"]
    # la Fortuna è già di LCK (una scheda di partenza la ha): salvare di nuovo i suoi flag non è un conflitto
    lck = una(cat["statistiche"], codice="LCK")
    assert lck["flags"] == ["fortuna"] and lck["portatori"] >= 1
    assert "già della statistica LCK" in chiedi(client, master, "PATCH", f"{C}/statistiche/{zelo}", 422, flags=["fede", "fortuna"])["detail"]
    chiedi(client, master, "PATCH", f"{C}/statistiche/{lck['id']}", 200, flags=["fortuna"], descrizione="La buona sorte.")
    assert "Esiste già" in chiedi(client, master, "PATCH", f"{C}/statistiche/{zelo}", 422, nome="Devozione sacra")["detail"]
    # le quattro di sistema: si rinominano, ma codice, flag e archivio no
    forza = una(cat["statistiche"], codice="STR")["id"]
    assert "non cambia" in chiedi(client, master, "PATCH", f"{C}/statistiche/{forza}", 422, codice="FOR")["detail"]
    assert "emergenti" in chiedi(client, master, "PATCH", f"{C}/statistiche/{forza}", 422, flags=["fede"])["detail"]
    assert "non si archivia" in chiedi(client, master, "POST", f"{C}/statistiche/{forza}/archivia", 422)["detail"]
    cat = chiedi(client, master, "PATCH", f"{C}/statistiche/{forza}", 200, nome="Vigore", codice="STR")
    assert una(cat["statistiche"], id=forza)["nome"] == "Vigore"
    assert una(client.get("/api/characters/1", headers=master).json()["stats"], code="STR")["name"] == "Vigore"


def test_archiving_a_statistic_keeps_it_on_the_sheets(client, master):
    zelo = chiedi(client, master, "POST", f"{C}/statistiche", 201, codice="ZEL", nome="Zelo", flags=["fede"])["id"]
    with SessionLocal() as db:
        statistiche.assegna(db, db.get(Character, 1), zelo)
        db.commit()
    assert "ZEL" in [s["code"] for s in client.get("/api/forge/meta", headers=master).json()["stats"]]
    cat = chiedi(client, master, "POST", f"{C}/statistiche/{zelo}/archivia", 200)
    z = una(cat["statistiche"], id=zelo)
    assert z["archiviata"] and z["portatori"] == 1 and z["flags"] == ["fede"]
    # la scheda la conserva, con il suo flag; non si propone più a chi crea contenuti
    assert "ZEL" in [s["code"] for s in client.get("/api/characters/1", headers=master).json()["stats"]]
    with SessionLocal() as db:
        assert "fede" in una(statistiche.righe(db.get(Character, 1)), code="ZEL")["flags"]
    assert "ZEL" not in [s["code"] for s in client.get("/api/forge/meta", headers=master).json()["stats"]]
    # archiviata, il suo flag è libero per un'altra; allora non può tornare finché l'altra lo tiene
    altra = chiedi(client, master, "POST", f"{C}/statistiche", 201, codice="FED", nome="Fede", flags=["fede"])["id"]
    assert "già della statistica FED" in chiedi(client, master, "POST", f"{C}/statistiche/{zelo}/ripristina", 422)["detail"]
    chiedi(client, master, "PATCH", f"{C}/statistiche/{altra}", 200, flags=[])
    assert not una(chiedi(client, master, "POST", f"{C}/statistiche/{zelo}/ripristina", 200)["statistiche"], id=zelo)["archiviata"]


# ---------------------------------------------------------------- risorse, formule, contesti

def _sez(client, master) -> dict:
    return chiedi(client, master, "GET", f"{C}/risorse", 200)


def test_resources_editor_creates_edits_and_validates(client, master):
    sez = _sez(client, master)
    assert [r["codice"] for r in sez["risorse"]] == ["HP", "MP", "SP", "KI", "LEG"] and sez["aspetti"] == ["barra", "tacche"]
    assert una(sez["risorse"], codice="HP")["max"]["testo"] == "100 + VIT×15"
    vit, hp = una(sez["statistiche"], codice="VIT")["id"], una(sez["risorse"], codice="HP")["id"]
    # una risorsa a tacche con il massimo fisso (D43): nessun termine
    sez = chiedi(client, master, "POST", f"{C}/risorse", 201, codice="fur", nome="Furia", aspetto="tacche",
                 colore="#ff8800", descrizione="Sale con i colpi.", alias=["Rabbia"], max={"base": 5})
    fur = una(sez["risorse"], id=sez["id"])
    assert (fur["codice"], fur["aspetto"], fur["colore"], fur["max"]["testo"], fur["alias"], fur["di_sistema"], fur["rigenerazioni"]) \
        == ("FUR", "tacche", "#ff8800", "5", ["Rabbia"], False, [])
    # unicità e dati non validi
    assert "codice FUR" in chiedi(client, master, "POST", f"{C}/risorse", 422, codice="FUR", nome="Altra")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/risorse", 422, codice="FU2", nome="rabbia")["detail"]
    chiedi(client, master, "POST", f"{C}/risorse", 422, codice="STACK", nome="Pila")
    chiedi(client, master, "POST", f"{C}/risorse", 422, codice="F-U", nome="Trattino")
    chiedi(client, master, "POST", f"{C}/risorse", 422, codice="CLR", nome="Colore", colore="rosso")
    chiedi(client, master, "POST", f"{C}/risorse", 422, codice="ASP", nome="Aspetto", aspetto="cerchio")
    for termine in ({"statistica_id": vit, "risorsa_max_id": hp}, {}, {"statistica_id": 999999}, {"risorsa_max_id": 999999},
                    {"statistica_id": vit, "divisore": 0}, {"statistica_id": "VIT"}):
        chiedi(client, master, "POST", f"{C}/risorse", 422, codice="TRM", nome="Termine", max={"base": 1, "termini": [termine]})
    assert "TRM" not in [r["codice"] for r in _sez(client, master)["risorse"]]  # un rifiuto non lascia nulla a metà
    # modifica: nome, aspetto e formula (un termine per statistica, uno per il massimo di un'altra risorsa)
    sez = chiedi(client, master, "PATCH", f"{C}/risorse/{fur['id']}", 200, nome="Furia cieca", aspetto="barra", colore=None,
                 max={"base": 2, "termini": [{"statistica_id": vit, "divisore": 2}, {"risorsa_max_id": hp, "moltiplicatore": 1, "divisore": 100}],
                      "fonte": "Casa"})
    fur = una(sez["risorse"], id=fur["id"])
    assert (fur["nome"], fur["aspetto"], fur["colore"], fur["max"]["testo"], fur["max"]["fonte"]) \
        == ("Furia cieca", "barra", "", "2 + VIT / 2 + HP max / 100", "Casa")
    assert [(t["stat_id"], t["risorsa_id"]) for t in fur["max"]["termini"]] == [(vit, None), (None, hp)]
    # D28: niente giri fra i massimi
    r = chiedi(client, master, "PATCH", f"{C}/risorse/{hp}", 422, max={"base": 1, "termini": [{"risorsa_max_id": fur["id"]}]})
    assert "circolare" in r["detail"]
    assert "se stesso" in chiedi(client, master, "PATCH", f"{C}/risorse/{fur['id']}", 422,
                                 max={"base": 1, "termini": [{"risorsa_max_id": fur["id"]}]})["detail"]
    # quelle di sistema non si archiviano e non seguono una statistica
    assert "non si archivia" in chiedi(client, master, "POST", f"{C}/risorse/{hp}/archivia", 422)["detail"]
    chiedi(client, master, "PATCH", f"{C}/risorse/{hp}", 422, segue_statistica=True)
    chiedi(client, master, "PATCH", f"{C}/risorse/{hp}", 422, codice="PV")  # il codice non si cambia


def test_regeneration_rules_per_context_negative_included(client, master):
    sez = chiedi(client, master, "POST", f"{C}/risorse", 201, codice="FUR", nome="Furia", aspetto="tacche", max={"base": 5})
    fur = sez["id"]
    fuori = una(sez["contesti"], nome="Fuori combattimento")["id"]
    turno = una(sez["contesti"], turno_scontro=True)["id"]
    vit = una(sez["statistiche"], codice="VIT")["id"]
    # D43: una rigenerazione negativa disperde la risorsa
    sez = chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/{fuori}", 200, base=-1, ogni_secondi=60)
    g = una(una(sez["risorse"], id=fur)["rigenerazioni"], contesto_id=fuori)
    assert (g["formula"]["testo"], g["ogni_secondi"], g["mostra"], g["chiave"]) == ("-1", 60, False, None)
    assert una(sez["contesti"], id=fuori)["regole"] == 3  # HP, KI e ora Furia
    # mostrata sulla scheda: la chiave la sceglie il programma e resta quella quando la regola cambia
    sez = chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/{turno}", 200, base=0, ogni_secondi=6, mostra=True,
                 termini=[{"statistica_id": vit, "divisore": 10}], etichetta="Furia a turno", unita="a turno")
    g = una(una(sez["risorse"], id=fur)["rigenerazioni"], contesto_id=turno)
    chiave = g["chiave"]
    assert chiave and g["mostra"] and (g["etichetta"], g["unita"], g["formula"]["testo"]) == ("Furia a turno", "a turno", "VIT / 10")
    sez = chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/{turno}", 200, base=1, ogni_secondi=6, mostra=True)
    assert una(una(sez["risorse"], id=fur)["rigenerazioni"], contesto_id=turno)["chiave"] == chiave
    # dati non validi, contesto o risorsa che non esistono
    chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/{fuori}", 422, base=1, ogni_secondi=0)
    chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/{fuori}", 422, base=1)
    chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/{fuori}", 422, base=1, ogni_secondi=6, termini=[{"statistica_id": 999999}])
    chiedi(client, master, "PUT", f"{C}/risorse/{fur}/rigenerazioni/999999", 404, base=1, ogni_secondi=6)
    chiedi(client, master, "PUT", f"{C}/risorse/999999/rigenerazioni/{fuori}", 404, base=1, ogni_secondi=6)
    # assegnata a un PG parte dal massimo; il tempo fuori combattimento la disperde, mai sotto zero
    sez = chiedi(client, master, "PUT", f"{C}/risorse/{fur}/personaggi/1", 200)
    assert una(sez["personaggi"], id=1)["risorse"] == [fur] and una(sez["personaggi"], id=2)["risorse"] == []
    chiedi(client, master, "PUT", f"{C}/risorse/{fur}/personaggi/999999", 404)
    assert client.get("/api/characters/1", headers=master).json()["resources"]["fur"] == 5
    r = client.post("/api/tempo/avanza", json={"char_ids": [1], "secondi": 120, "contesto_id": fuori}, headers=master)
    assert r.status_code == 200 and r.json()["personaggi"][0]["resources"]["fur"] == 3, r.text
    client.post("/api/tempo/avanza", json={"char_ids": [1], "secondi": 3600, "contesto_id": fuori}, headers=master)
    assert client.get("/api/characters/1", headers=master).json()["resources"]["fur"] == 0
    # tolta la regola, in quel contesto non si rigenera più; toglierla due volte è un 404
    sez = chiedi(client, master, "DELETE", f"{C}/risorse/{fur}/rigenerazioni/{fuori}", 200)
    assert [g["contesto_id"] for g in una(sez["risorse"], id=fur)["rigenerazioni"]] == [turno]
    chiedi(client, master, "DELETE", f"{C}/risorse/{fur}/rigenerazioni/{fuori}", 404)
    # archiviata: chi la possiede la conserva, non si propone più nei costi delle meccaniche né si assegna
    assert "FUR" in client.get("/api/forge/meta", headers=master).json()["mech"]["resources"]
    sez = chiedi(client, master, "POST", f"{C}/risorse/{fur}/archivia", 200)
    assert una(sez["risorse"], id=fur)["archiviata"] and una(sez["personaggi"], id=1)["risorse"] == [fur]
    assert "fur" in client.get("/api/characters/1", headers=master).json()["resources"]
    assert "FUR" not in client.get("/api/forge/meta", headers=master).json()["mech"]["resources"]
    assert "archiviata" in chiedi(client, master, "PUT", f"{C}/risorse/{fur}/personaggi/2", 422)["detail"]
    sez = chiedi(client, master, "POST", f"{C}/risorse/{fur}/ripristina", 200)
    sez = chiedi(client, master, "DELETE", f"{C}/risorse/{fur}/personaggi/1", 200)
    assert una(sez["personaggi"], id=1)["risorse"] == []
    hp = una(sez["risorse"], codice="HP")["id"]
    chiedi(client, master, "PUT", f"{C}/risorse/{hp}/personaggi/1", 422)
    chiedi(client, master, "DELETE", f"{C}/risorse/{hp}/personaggi/1", 422)


def test_a_resource_that_follows_a_statistic_gives_both(client, master):
    """D37 dall'editor: dare a un PG una risorsa che segue una statistica gli dà anche la statistica."""
    sez = _sez(client, master)
    ki = una(sez["risorse"], codice="KI")
    assert ki["segue_statistica"]
    senza = next(p["id"] for p in sez["personaggi"] if ki["id"] not in p["risorse"])
    sez = chiedi(client, master, "PUT", f"{C}/risorse/{ki['id']}/personaggi/{senza}", 200)
    assert ki["id"] in una(sez["personaggi"], id=senza)["risorse"]
    assert "KI" in [s["code"] for s in client.get(f"/api/characters/{senza}", headers=master).json()["stats"]]
    sez = chiedi(client, master, "DELETE", f"{C}/risorse/{ki['id']}/personaggi/{senza}", 200)
    assert ki["id"] not in una(sez["personaggi"], id=senza)["risorse"]
    assert "KI" not in [s["code"] for s in client.get(f"/api/characters/{senza}", headers=master).json()["stats"]]


def test_contexts_editor_and_the_two_roles(client, master):
    sez = _sez(client, master)
    combat, riposo = una(sez["contesti"], turno_scontro=True), una(sez["contesti"], riposo=True)
    assert (combat["nome"], riposo["nome"], riposo["riposo_secondi"]) == ("Combattimento", "Riposo", 8 * 3600)
    sez = chiedi(client, master, "POST", f"{C}/contesti", 201, nome="Pellegrinaggio", descrizione="In marcia.", alias=["Marcia"])
    viaggio = sez["id"]
    v = una(sez["contesti"], id=viaggio)
    assert (v["alias"], v["turno_scontro"], v["riposo"], v["riposo_secondi"], v["regole"], v["archiviata"]) == (["Marcia"], False, False, None, 0, False)
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/contesti", 422, nome="viaggio")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/contesti", 422, nome="Fuori")["detail"]  # è un altro nome di un contesto
    chiedi(client, master, "POST", f"{C}/contesti", 422, nome="")
    chiedi(client, master, "PATCH", f"{C}/contesti/{viaggio}", 422, riposo_secondi=0)
    chiedi(client, master, "PATCH", f"{C}/contesti/{viaggio}", 422, turno_scontro=None)
    # il contesto del turno è uno solo: passa da uno all'altro
    sez = chiedi(client, master, "PATCH", f"{C}/contesti/{viaggio}", 200, nome="In viaggio", turno_scontro=True)
    assert [c["nome"] for c in sez["contesti"] if c["turno_scontro"]] == ["In viaggio"]
    sez = chiedi(client, master, "PATCH", f"{C}/contesti/{combat['id']}", 200, turno_scontro=True)
    assert [c["id"] for c in sez["contesti"] if c["turno_scontro"]] == [combat["id"]]
    # e così quello del riposo, con la sua durata proposta (D56)
    sez = chiedi(client, master, "PATCH", f"{C}/contesti/{viaggio}", 200, riposo_secondi=3600)
    assert [(c["id"], c["riposo_secondi"]) for c in sez["contesti"] if c["riposo"]] == [(viaggio, 3600)]
    assert client.get("/api/tempo/contesti", headers=master).json()["riposo"] == {"contesto_id": viaggio, "nome": "In viaggio", "secondi": 3600}
    sez = chiedi(client, master, "PATCH", f"{C}/contesti/{riposo['id']}", 200, riposo_secondi=6 * 3600)
    assert [(c["id"], c["riposo_secondi"]) for c in sez["contesti"] if c["riposo"]] == [(riposo["id"], 6 * 3600)]
    # archiviato, il contesto del riposo non c'è più: il riposo del gruppo lo dice; le sue regole restano scritte
    sez = chiedi(client, master, "POST", f"{C}/contesti/{riposo['id']}/archivia", 200)
    r = una(sez["contesti"], id=riposo["id"])
    assert r["archiviata"] and r["regole"] == 4
    tempo = client.get("/api/tempo/contesti", headers=master).json()
    assert tempo["riposo"] is None and riposo["id"] not in [c["id"] for c in tempo["contesti"]]
    assert client.post("/api/forge/party/rest", json={}, headers=master).status_code == 409
    # riportato nel catalogo riprende il suo ruolo, se nel frattempo non lo ha preso un altro
    sez = chiedi(client, master, "POST", f"{C}/contesti/{riposo['id']}/ripristina", 200)
    assert client.get("/api/tempo/contesti", headers=master).json()["riposo"]["contesto_id"] == riposo["id"]
    chiedi(client, master, "POST", f"{C}/contesti/{riposo['id']}/archivia", 200)
    chiedi(client, master, "PATCH", f"{C}/contesti/{viaggio}", 200, riposo_secondi=7200)
    sez = chiedi(client, master, "POST", f"{C}/contesti/{riposo['id']}/ripristina", 200)
    assert [c["id"] for c in sez["contesti"] if c["riposo"]] == [viaggio]
    with SessionLocal() as db:
        assert db.get(VoceFlag, (riposo["id"], "riposo")) is None


# ---------------------------------------------------------------- sfere, domini, dei

def _magia(client, master) -> dict:
    return chiedi(client, master, "GET", f"{C}/magia", 200)


def test_spheres_editor_and_compatibility(client, master):
    m = _magia(client, master)
    assert len(m["sfere"]) == 10 and [g["key"] for g in m["giudizi"]] == ["S", "N", "W", "D"]
    ignis, aqua = una(m["sfere"], codice="Ignis"), una(m["sfere"], codice="Aqua")
    assert ignis["giudizi"][str(aqua["id"])] == "W" and ignis["alias"] == ["Fuoco"] and una(m["sfere"], codice="Tempus")["pura"]
    m = chiedi(client, master, "POST", f"{C}/sfere", 201, codice="Lux", nome="Lux", elemento="Luce viva", campo="Raggi e bagliori",
               compat_predefinita="N", pura=True, metamagia_nome="Abbagliante", metamagia_testo="Acceca", alias=["Bagliore"],
               giudizi={str(ignis["id"]): "S", str(aqua["id"]): "D"})
    lux = una(m["sfere"], id=m["id"])
    assert (lux["codice"], lux["pura"], lux["metamagia_nome"], lux["alias"], lux["giudizi"]) \
        == ("Lux", True, "Abbagliante", ["Bagliore"], {str(ignis["id"]): "S", str(aqua["id"]): "D"})
    # nasce con la sua conoscenza (D3) ed è subito un tipo di danno (D41), per id
    ab = client.get("/api/abilita", headers=master).json()
    assert [a["nome"] for a in ab["abilita"] if a["sfera_id"] == lux["id"]] == ["Lux"]
    assert una(client.get("/api/status", headers=master).json()["tipi_danno"], rif=TD.rif_voce(lux["id"]))["nome"] == "Lux"
    assert "Lux" in [s["key"] for s in client.get("/api/forge/meta", headers=master).json()["spheres"]]
    # unicità: codice e nome; e un tipo di danno non prende il nome di un altro (una sfera, un dominio, uno status)
    assert "già un tipo di danno (Lux, sfera)" in chiedi(client, master, "POST", f"{C}/sfere", 422, codice="lux")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/sfere", 422, codice="Flamma", nome="Fuoco")["detail"]  # altro nome di Ignis
    assert "già un tipo di danno" in chiedi(client, master, "POST", f"{C}/sfere", 422, codice="Luce")["detail"]
    assert "già un tipo di danno" in chiedi(client, master, "POST", f"{C}/sfere", 422, codice="Tox", nome="Veleno")["detail"]
    assert "già un tipo di danno" in chiedi(client, master, "PATCH", f"{C}/sfere/{lux['id']}", 422, nome="Ignis")["detail"]
    chiedi(client, master, "POST", f"{C}/sfere", 422, codice="Due parole")
    chiedi(client, master, "POST", f"{C}/sfere", 422, codice="Nix", compat_predefinita="X")
    chiedi(client, master, "PATCH", f"{C}/sfere/{lux['id']}", 422, codice="Lumen")  # il codice non cambia
    chiedi(client, master, "PATCH", f"{C}/sfere/{lux['id']}", 422, giudizi={str(lux["id"]): "S"})  # non giudica se stessa
    chiedi(client, master, "PATCH", f"{C}/sfere/{lux['id']}", 422, giudizi={"999999": "S"})
    chiedi(client, master, "PATCH", f"{C}/sfere/{lux['id']}", 422, giudizi={str(ignis["id"]): "Z"})
    # modifica: i giudizi indicati cambiano, uno vuoto torna al predefinito, gli altri restano
    m = chiedi(client, master, "PATCH", f"{C}/sfere/{lux['id']}", 200, nome="Lumen", compat_predefinita="W", pura=False,
               metamagia_nome=None, giudizi={str(ignis["id"]): None, str(aqua["id"]): "S"})
    lux = una(m["sfere"], id=lux["id"])
    assert (lux["nome"], lux["codice"], lux["compat_predefinita"], lux["pura"], lux["metamagia_nome"], lux["metamagia_testo"], lux["giudizi"]) \
        == ("Lumen", "Lux", "W", False, "", "", {str(aqua["id"]): "S"})
    with SessionLocal() as db:  # le regole leggono ciò che l'editor ha scritto: fra due sfere vale il giudizio più severo
        from app import sfere
        assert rules.pair_compat("Lux", "Aqua", sfere.definizioni(db))["level"] == "N"   # Lux: forte, Aqua: neutra
        assert rules.pair_compat("Lux", "Ignis", sfere.definizioni(db))["level"] == "W"  # Lux: debole (predefinito)


def test_archiving_a_sphere_keeps_spells_and_damage_type(client, master):
    m = _magia(client, master)
    vis = una(m["sfere"], codice="Vis")["id"]
    ab = chiedi(client, master, "POST", "/api/abilita", 201, tipo="incantesimo", nome="Dardo", sfere=[vis],
                mech=M(EFF("danno", F("dadi", tipo="Vis", dadi="1d6"))))
    dardo = ab["id"]
    m = chiedi(client, master, "POST", f"{C}/sfere/{vis}/archivia", 200)
    assert una(m["sfere"], id=vis)["archiviata"]
    a = una(client.get("/api/abilita", headers=master).json()["abilita"], id=dardo)
    assert [s["codice"] for s in a["sfere"]] == ["Vis"] and a["mech"]["effetti"][0]["formula"]["tipo"] == TD.rif_voce(vis)
    assert a["mech_nomi"]["effetti"][0]["formula"]["tipo"] == TD.rif_voce(vis) and "Vis" in a["mech_testo"]  # D368: per id
    meta = client.get("/api/forge/meta", headers=master).json()
    assert "Vis" not in [s["key"] for s in meta["spheres"]] and "Vis" not in meta["mech"]["damage_types"]
    # chi la usa già continua a salvarsi; riportata nel catalogo torna fra le scelte
    chiedi(client, master, "PATCH", f"/api/abilita/{dardo}", 200, mech=a["mech_nomi"])
    chiedi(client, master, "POST", f"{C}/sfere/{vis}/ripristina", 200)
    assert "Vis" in [s["key"] for s in client.get("/api/forge/meta", headers=master).json()["spheres"]]


def test_domains_and_gods_editor(client, master):
    m = _magia(client, master)
    luce, ombra = una(m["domini"], nome="Luce"), una(m["domini"], nome="Ombra")
    assert {n["key"] for n in m["nature"]} == {n["key"] for n in rules.MIRACLE_NATURES}
    luxor = una(m["dei"], nome="Luxor")
    assert (luxor["dominio_id"], luxor["dominio"]) == (luce["id"], "Luce") and "originario" not in luxor  # D155
    # D152: ogni dominio è di un dio, e i domini dei figli derivano da Luce e da Ombra
    assert (luce["dio"], luce["genitore_id"], ombra["dio"]) == ("Luxor", None, "Umbranis")
    sole = una(m["domini"], nome="Sole")
    assert (sole["dio"], sole["genitore_id"], sole["genitore"]) == ("Solaria", luce["id"], "Luce")
    assert sorted(d["dio"] for d in m["domini"] if d["dio_id"] is not None) == sorted(g["nome"] for g in m["dei"])
    # D340: un dominio può non avere un dio (il Maleficium), e nasce da solo dalla sua rotta
    assert [d["nome"] for d in m["domini"] if d["dio_id"] is None] == ["Maleficium"]
    assert client.post(f"{C}/domini", json={"nome": "Malia"}, headers=master).status_code == 201
    # un dio: nasce con il suo dominio (nome e genitore); nature affini dal vocabolario; il nome è unico
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Entropia", dominio="Caos", dominio_genitore_id=ombra["id"],
               epiteto="La Senza Volto", tono="Capriccioso",
               ambito="Il disfacimento", voti=["Non costruire nulla che duri"], affini=["castigo"], alias=["Entropis"])
    ent = una(m["dei"], id=m["id"])
    caos = una(m["domini"], nome="Caos")
    assert (ent["dominio_id"], ent["dominio"], ent["voti"], ent["affini"], ent["alias"], ent["chiave"]) \
        == (caos["id"], "Caos", ["Non costruire nulla che duri"], ["castigo"], ["Entropis"], "entropia")
    assert (caos["dio"], caos["genitore_id"]) == ("Entropia", ombra["id"])
    caos = caos["id"]
    assert una(client.get("/api/status", headers=master).json()["tipi_danno"], rif=TD.rif_voce(caos))["origine"] == "dominio"
    # niente nomi di altri tipi di danno, né il dominio di un altro dio
    for nome in ("caos", "Ignis", "Luce", "Veleno"):
        assert "già un tipo di danno" in chiedi(client, master, "POST", f"{C}/dei", 422, nome="Nessuno", dominio=nome)["detail"]
    assert "già un tipo di danno" in chiedi(client, master, "PATCH", f"{C}/domini/{caos}", 422, alias=["fisico"])["detail"]
    m = chiedi(client, master, "PATCH", f"{C}/domini/{caos}", 200, alias=["Disordine"])
    assert "già un tipo di danno" in chiedi(client, master, "POST", f"{C}/dei", 422, nome="Nessuno", dominio="Disordine")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/dei", 422, nome="entropia", dominio="Vuoto")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/dei", 422, nome="Umbris", dominio="Vuoto")["detail"]  # altro nome di Umbranis
    assert "non è nel catalogo" in chiedi(client, master, "POST", f"{C}/dei", 422, nome="Nessuno", dominio="Vuoto",
                                          dominio_genitore_id=999999)["detail"]
    chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, dominio_id=luce["id"])  # il dominio di un altro: no
    chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, dominio_id="Caos")  # mai un nome al posto del dominio
    assert "natura di miracolo" in chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, affini=["pizza"])["detail"]
    chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, voti=[""])
    chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, chiave="altra")
    # D141, D152: il dominio non si toglie
    assert "dominio" in chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, dominio_id=None)["detail"]
    chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 422, originario=True)  # D155: il campo non c'è più
    m = chiedi(client, master, "PATCH", f"{C}/dei/{ent['id']}", 200, voti=[], dominio_id=caos)
    assert (una(m["dei"], id=ent["id"])["dominio"], una(m["domini"], id=caos)["dio"]) == ("Caos", "Entropia")


def test_renaming_a_god_or_a_domain_keeps_what_was_saved(client, master):
    m = _magia(client, master)
    luce, luxor = una(m["domini"], nome="Luce")["id"], una(m["dei"], nome="Luxor")["id"]
    # un miracolo del catalogo indica il dio per id: lo segue; il nome di prima resta fra gli altri nomi
    ab = chiedi(client, master, "POST", "/api/abilita", 201, tipo="miracolo", nome="Giudizio", dio_id=luxor,
                mech=M(EFF("danno", F("fissa", tipo="Luce", min=10))))
    giudizio = ab["id"]
    m = chiedi(client, master, "PATCH", f"{C}/dei/{luxor}", 200, nome="Luxor il Giusto")
    assert una(m["dei"], id=luxor)["alias"] == ["Luxor"]
    with SessionLocal() as db:
        defs = dei.definizioni(db)
        # il nome di un dio diventa un id in un punto solo, `dei.per_nome`, che conosce anche il nome di prima
        assert dei.per_nome(db, "Luxor").voce_id == dei.per_nome(db, "Luxor il Giusto").voce_id == luxor
        assert rules.god_of(defs, key="luxor")["id"] == luxor and dei.per_nome(db, "Nessuno") is None
    m = chiedi(client, master, "PATCH", f"{C}/domini/{luce}", 200, nome="Splendore")
    assert una(m["dei"], id=luxor)["dominio"] == "Splendore" and una(m["domini"], id=luce)["alias"] == ["Luce"]
    a = una(client.get("/api/abilita", headers=master).json()["abilita"], id=giudizio)
    # D368: all'editor il tipo arriva per id (`mech_nomi`); il riepilogo dice il nome
    assert (a["dio"], a["tipi_danno"], a["mech_nomi"]["effetti"][0]["formula"]["tipo"]) == ("Luxor il Giusto", ["Splendore"], TD.rif_voce(luce))
    assert "Splendore" in a["mech_testo"]
    with SessionLocal() as db:  # una meccanica che scrive ancora «Luce» indica lo stesso dominio
        assert TD.risolvi(status.tipi_danno(db), "Luce") == TD.risolvi(status.tipi_danno(db), "splendore") == TD.rif_voce(luce)
    # archiviati: il miracolo conserva il suo dio, che non si propone più
    m = chiedi(client, master, "POST", f"{C}/dei/{luxor}/archivia", 200)
    m = chiedi(client, master, "POST", f"{C}/domini/{luce}/archivia", 200)
    assert una(m["dei"], id=luxor)["archiviata"] and una(m["domini"], id=luce)["archiviata"]
    cat = client.get("/api/abilita", headers=master).json()
    assert una(cat["abilita"], id=giudizio)["dio_id"] == luxor and una(cat["dei"], id=luxor)["archiviata"]
    meta = client.get("/api/forge/meta", headers=master).json()
    assert "Luxor il Giusto" not in [g["name"] for g in meta["gods"]] and "Splendore" not in meta["mech"]["damage_types"]
    chiedi(client, master, "PATCH", f"/api/abilita/{giudizio}", 200, descrizione="Resta suo.")
    m = chiedi(client, master, "POST", f"{C}/dei/{luxor}/ripristina", 200)
    assert not una(m["dei"], id=luxor)["archiviata"]


# ---------------------------------------------------------------- status

def _st(client, master) -> dict:
    return chiedi(client, master, "GET", "/api/status", 200)


def test_status_editor_creates_derives_and_validates(client, master):
    cat = _st(client, master)
    # D122: niente categorie; «Forma» dichiara «unibile» = no
    assert {f["key"] for f in cat["flags"]} == set(status.FLAG_STATUS) and "categorie" not in cat
    assert (una(cat["status"], nome="Forma")["unibile"], una(cat["status"], nome="Forma")["propri"]["unibile"]) == (False, False)
    veleno, gelo, congelato = (una(cat["status"], nome=n) for n in ("Veleno", "Gelo", "Congelato"))
    assert cat["basi"]["scudo"] == una(cat["status"], nome="Scudo")["id"] and "forma" not in cat
    assert veleno["propri"]["tipo_danno"] == TD.rif_voce(veleno["id"]) and gelo["propri"]["diventa_id"] == congelato["id"]
    ignis = una(cat["tipi_danno"], nome="Ignis")["rif"]
    cat = chiedi(client, master, "POST", "/api/status", 201, nome="Fatica", polarita="cattivo", descrizione="Stanco morto.",
                 flags=["rimosso_dal_riposo"], durata_suggerita_s=3600, stack_max=3, dispellabile=False, alias=["Spossatezza"])
    fatica = una(cat["status"], id=cat["id"])
    assert (fatica["polarita"], fatica["flags"], fatica["durata_suggerita_s"], fatica["stack_max"], fatica["dispellabile"], fatica["alias"],
            fatica["parent_id"]) == ("cattivo", ["rimosso_dal_riposo"], 3600, 3, False, ["Spossatezza"], None)
    # un derivato eredita i flag e i campi lasciati vuoti; i suoi sono solo le differenze (D4)
    cat = chiedi(client, master, "POST", "/api/status", 201, nome="Fatica grave", parent_id=fatica["id"], flags=["immobilizzato"],
                 durata_suggerita_s=7200)
    grave = una(cat["status"], id=cat["id"])
    # D113: l'API non manda più `flags_propri`; i propri sono quelli che il genitore non ha
    assert (grave["polarita"], grave["flags"], grave["stack_max"], grave["durata_suggerita_s"], grave["dispellabile"]) \
        == ("cattivo", ["immobilizzato", "rimosso_dal_riposo"], 3, 7200, False) and "flags_propri" not in grave
    assert grave["propri"] == {"durata_suggerita_s": 7200, "stack_max": None, "soglia": None, "diventa_id": None,
                               "unibile": None, "priorita": None, "eccezione_priorita": None, "tipo_danno": None,
                               "alla_scadenza": None, "durata_suggerita_origine": None}
    # unicità (nomi e altri nomi dentro il tipo) e dati non validi
    assert "Esiste già" in chiedi(client, master, "POST", "/api/status", 422, nome="fatica", polarita="cattivo")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", "/api/status", 422, nome="Spossatezza", polarita="cattivo")["detail"]
    # D466: senza polarità né genitore è neutro; un valore che non è una polarità no
    assert chiedi(client, master, "POST", "/api/status", 201, nome="Senza polarità")["status"][-1]["polarita"] == "neutro"
    chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="strano")
    assert "non è un flag" in chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", flags=["fede"])["detail"]
    assert "categoria" in chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", categoria="postura")["detail"]
    chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", stack_max=0)
    chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", parent_id=999999)
    assert "soglia" in chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", diventa_id=gelo["id"])["detail"]
    assert "tipo di danno" in chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", tipo_danno="Plasma")["detail"]
    chiedi(client, master, "POST", "/api/status", 422, nome="X", polarita="buono", tipo_danno=ignis, danno_proprio=True)
    assert "X" not in [s["nome"] for s in _st(client, master)["status"]]
    # modifica: soglia e trasformazione, tipo di danno per riferimento, regola di ramo (D122), flag
    assert "categoria" in chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, categoria="forma")["detail"]
    cat = chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 200, soglia=3, diventa_id=una(cat["status"], nome="Sonno")["id"],
                 tipo_danno=ignis, unibile=True, priorita=2, flags=["rimosso_dal_riposo", "tick_danno"], polarita="cattivo",
                 dispellabile=True)
    fatica = una(cat["status"], id=fatica["id"])
    assert (fatica["soglia"], fatica["tipo_danno"], fatica["unibile"], fatica["priorita"], fatica["flags"], fatica["dispellabile"]) \
        == (3, ignis, True, 2, ["rimosso_dal_riposo", "tick_danno"], True)
    grave = una(cat["status"], id=grave["id"])  # il derivato segue: eredita soglia, trasformazione, tipo e regola di ramo
    assert (grave["soglia"], grave["diventa_id"], grave["tipo_danno"], grave["unibile"], grave["priorita"], grave["flags"]) \
        == (3, fatica["diventa_id"], ignis, True, 2, ["immobilizzato", "rimosso_dal_riposo", "tick_danno"])
    assert "soglia" in chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, soglia=None)["detail"]
    assert "se stesso" in chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, diventa_id=fatica["id"])["detail"]
    assert "se stesso" in chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, parent_id=fatica["id"])["detail"]
    assert "se stesso" in chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, parent_id=grave["id"])["detail"]
    chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, nome=None)
    chiedi(client, master, "PATCH", f"/api/status/{fatica['id']}", 422, parent_id="Veleno")  # mai un nome al posto del genitore
    # un campo svuotato torna a essere ereditato; il genitore si può togliere
    cat = chiedi(client, master, "PATCH", f"/api/status/{grave['id']}", 200, durata_suggerita_s=None)
    assert una(cat["status"], id=grave["id"])["durata_suggerita_s"] == 3600
    cat = chiedi(client, master, "PATCH", f"/api/status/{grave['id']}", 200, parent_id=None)
    grave = una(cat["status"], id=grave["id"])
    assert (grave["flags"], grave["durata_suggerita_s"], grave["soglia"], grave["tipo_danno"]) == (["immobilizzato"], None, None, None)


def test_a_status_as_its_own_damage_type(client, master):
    cat = chiedi(client, master, "POST", "/api/status", 201, nome="Acido", polarita="cattivo", flags=["tick_danno"], danno_proprio=True)
    acido = cat["id"]
    assert una(cat["tipi_danno"], rif=TD.rif_voce(acido))["origine"] == "status"
    assert "Acido" in client.get("/api/forge/meta", headers=master).json()["mech"]["damage_types"]
    # non prende il nome di un altro tipo di danno, né alla nascita né dopo
    assert "già un tipo di danno" in chiedi(client, master, "POST", "/api/status", 422, nome="Ombra", polarita="cattivo", danno_proprio=True)["detail"]
    assert "già un tipo di danno" in chiedi(client, master, "PATCH", f"/api/status/{acido}", 422, alias=["Ignis"])["detail"]
    assert "Esiste già" in chiedi(client, master, "PATCH", f"/api/status/{acido}", 422, nome="veleno")["detail"]
    # finché un altro status infligge il suo danno, resta un tipo di danno
    cat = chiedi(client, master, "POST", "/api/status", 201, nome="Corrosione", polarita="cattivo", tipo_danno=TD.rif_voce(acido))
    corr = cat["id"]
    assert "resta un tipo di danno" in chiedi(client, master, "PATCH", f"/api/status/{acido}", 422, danno_proprio=False)["detail"]
    chiedi(client, master, "PATCH", f"/api/status/{corr}", 200, tipo_danno=None)
    cat = chiedi(client, master, "PATCH", f"/api/status/{acido}", 200, danno_proprio=False, tipo_danno="fisico")
    assert una(cat["status"], id=acido)["tipo_danno"] == "fisico" and TD.rif_voce(acido) not in [t["rif"] for t in cat["tipi_danno"]]


def test_renaming_and_archiving_a_status_keeps_what_points_to_it(client, master):
    cat = _st(client, master)
    veleno, stordito = una(cat["status"], nome="Veleno")["id"], una(cat["status"], nome="Stordito")["id"]
    # rinominato, il nome di prima resta fra gli altri nomi: le abilità scritte sulle schede lo ritrovano
    cat = chiedi(client, master, "PATCH", f"/api/status/{veleno}", 200, nome="Tossina")
    assert una(cat["status"], id=veleno)["alias"] == ["Veleno"]
    with SessionLocal() as db:
        assert status.id_di(db, "veleno") == status.id_di(db, "Tossina") == veleno
        assert TD.risolvi(status.tipi_danno(db), "Veleno") == TD.rif_voce(veleno)
    # un PG lo ha addosso: archiviare non glielo toglie, e non lo propone più
    r = client.post("/api/status/portatori/pg/1", json={"status": stordito, "durata_s": 600}, headers=master)
    assert r.status_code == 201, r.text
    cat = chiedi(client, master, "POST", f"/api/status/{stordito}/archivia", 200)
    assert una(cat["status"], id=stordito)["archiviata"]
    addosso = client.get("/api/status/portatori/pg/1", headers=master).json()["status"]
    assert [(x["status_id"], x["nome"]) for x in addosso] == [(stordito, "Stordito")]
    assert [x["nome"] for x in client.get("/api/characters/1", headers=master).json()["status"]] == ["Stordito"]
    assert str(stordito) not in client.get("/api/forge/meta", headers=master).json()["mech"]["status"]["status"]  # D356: per id
    # chi lo indicava per id o per nome lo trova ancora: una meccanica già scritta resta valida
    chiedi(client, master, "POST", "/api/abilita", 201, tipo="skill", nome="Mazzata", mech=M(EFF("status_applica", status="Stordito", turni=1)))
    cat = chiedi(client, master, "POST", f"/api/status/{stordito}/ripristina", 200)
    assert not una(cat["status"], id=stordito)["archiviata"]


def test_a_flag_set_in_the_editor_is_what_the_engine_reads(client, master):
    """`rimosso_dal_riposo` messo dall'editor: il riposo del gruppo toglie lo status (D56), anche a un derivato."""
    cat = chiedi(client, master, "POST", "/api/status", 201, nome="Fatica", polarita="cattivo", flags=["rimosso_dal_riposo"])
    fatica = cat["id"]
    grave = chiedi(client, master, "POST", "/api/status", 201, nome="Fatica grave", parent_id=fatica)["id"]
    for sid in (grave, una(cat["status"], nome="Marchio")["id"]):
        assert client.post("/api/status/portatori/pg/1", json={"status": sid, "perenne": True}, headers=master).status_code == 201
    r = client.post("/api/forge/party/rest", json={"secondi": 60}, headers=master)
    assert r.status_code == 200, r.text
    assert [x["nome"] for x in client.get("/api/status/portatori/pg/1", headers=master).json()["status"]] == ["Marchio"]
    # tolto il flag dalla definizione, il riposo non lo tocca più
    chiedi(client, master, "PATCH", f"/api/status/{fatica}", 200, flags=[])
    client.post("/api/status/portatori/pg/1", json={"status": grave, "perenne": True}, headers=master)
    client.post("/api/forge/party/rest", json={"secondi": 60}, headers=master)
    assert sorted(x["nome"] for x in client.get("/api/status/portatori/pg/1", headers=master).json()["status"]) == ["Fatica grave", "Marchio"]


def test_combinations_by_id(client, master):
    cat = _st(client, master)
    bagnato, gelo, congelato = (una(cat["status"], nome=n)["id"] for n in ("Bagnato", "Gelo", "Congelato"))
    cat = chiedi(client, master, "POST", "/api/status/combinazioni", 201, status_a=gelo, status_b=bagnato, risultato=congelato)
    regola = cat["combinazioni"][-1]
    assert (regola["a"], regola["b"], regola["risultato"], regola["risultato_nome"]) == (min(bagnato, gelo), max(bagnato, gelo), congelato, "Congelato")
    assert "esiste già" in chiedi(client, master, "POST", "/api/status/combinazioni", 422, status_a=bagnato, status_b=gelo, risultato=congelato)["detail"]
    chiedi(client, master, "POST", "/api/status/combinazioni", 422, status_a=bagnato, status_b=bagnato, risultato=congelato)
    chiedi(client, master, "POST", "/api/status/combinazioni", 422, status_a=bagnato, status_b=999999, risultato=congelato)
    assert chiedi(client, master, "DELETE", f"/api/status/combinazioni/{regola['id']}", 200)["combinazioni"] == cat["combinazioni"][:-1]
    chiedi(client, master, "DELETE", f"/api/status/combinazioni/{regola['id']}", 404)


# ---------------------------------------------------------------- niente status liberi negli editor (D4)

def test_every_forge_template_uses_catalog_statuses(client, master):
    """I modelli della Forgia e le meccaniche di partenza delle classi nominano solo status del catalogo: scelti
    dall'editor passano il controllo «niente status liberi»."""
    with SessionLocal() as db:
        tab = status.per_scontro(db)
        noto = lambda nome: status.risolvi(tab, nome) is not None  # noqa: E731
        modelli = [(t["nome"], t["mech"]) for t in mech_templates.templates()] + list(mech_templates.CLASS_MECH.items())
        assert len(modelli) > 70
        for nome, grezza in modelli:
            m, errori = mech.parse(grezza)
            assert m is not None and not errori, (nome, errori)
            assert mech.status_errors(m, noto) == [], nome
            assert mech.catalog_errors(m, risorse.codici(db), tab["tipi_danno"]) == [], nome
    # e il vocabolario dell'editor delle meccaniche è il catalogo, senza gli archiviati
    voc = client.get("/api/forge/meta", headers=master).json()["mech"]["status"]["status"]
    assert all(k == str(v["id"]) for k, v in voc.items())  # D356: per id, il nome per mostrare
    assert {v["nome"] for v in voc.values()} == set(status.SEED_STATUS) | set(STATUS_PASSO9) | set(STATUS_AGGIUNTI)  # più «All In» (passo 9)


def test_editors_refuse_a_status_that_is_not_in_the_catalog(client, master):
    libero = M(EFF("danno", F("fissa", min=3), condizioni=[{"soggetto": "bersaglio", "test": "ha_status", "status": "Unto"}]))
    r = chiedi(client, master, "POST", "/api/abilita", 422, tipo="skill", nome="Scintilla", mech=libero)
    assert "«Unto» non è uno status del catalogo" in r["detail"] and "Mondo → Catalogo → Status" in r["detail"]
    costo = M(EFF("danno", F("fissa", min=3)), costi=[{"risorsa": "stack", "status": "Unto", "valore": 1}])
    assert "«Unto»" in chiedi(client, master, "POST", "/api/abilita", 422, tipo="skill", nome="Scintilla", mech=costo)["detail"]
    # creato nel catalogo, lo stesso identico contenuto passa e si salva come riferimento
    unto = chiedi(client, master, "POST", "/api/status", 201, nome="Unto", polarita="cattivo")["id"]
    ab = chiedi(client, master, "POST", "/api/abilita", 201, tipo="skill", nome="Scintilla", mech=libero)
    a = una(ab["abilita"], id=ab["id"])
    assert a["mech"]["effetti"][0]["condizioni"][0]["status"] == TD.rif_voce(unto)
    with SessionLocal() as db:
        # D356: l'editor riceve lo status per id (il nome si legge dal vocabolario); il riepilogo dice il nome
        d = abilita.definizione(db, ab["id"])
        assert d["mech_nomi"]["effetti"][0]["condizioni"][0]["status"] == TD.rif_voce(unto) and "Unto" in d["mech_testo"]


# ---------------------------------------------------------------- bestiario

def test_bestiary_editor(client, master):
    b = chiedi(client, master, "GET", f"{C}/creature", 200)
    # passo 9 (SCHEMA §10): la rarità è la chiave stabile della scala chiusa; il nome si mostra
    # D407 (revisione 0100): il bestiario di partenza, con la taglia proposta
    assert sorted(x["nome"] for x in b["creature"]) == sorted(BESTIARIO_SEED) and b["rarita"] == rules.rarita_vocabolario()
    assert b["taglie"] == ["Fragile", "Normale", "Robusta"]
    assert {x["nome"]: x["taglia"] for x in b["creature"]}["Cinghiale"] == "Robusta"
    assert [r["chiave"] for r in b["rarita"]][:2] == ["comune", "non_comune"] and b["rarita"][1]["nome"] == "Non comune"
    b = chiedi(client, master, "POST", f"{C}/creature", 201, nome="Lupo delle nevi", livello_base=3, rarita="raro",
               descrizione="Caccia in branco.", alias=["Lupo bianco"])
    lupo = una(b["creature"], id=b["id"])
    assert (lupo["livello_base"], lupo["rarita"], lupo["alias"], lupo["stato"], lupo["abbozzo"], lupo["esemplari"]) \
        == (3, "raro", ["Lupo bianco"], "definita", False, 0)
    assert lupo["rarita_nome"] == "Raro"
    # un nome di prima («Non Comune») si riconosce in un punto solo e diventa la chiave
    b = chiedi(client, master, "POST", f"{C}/creature", 201, nome="Volpe", rarita="Non Comune")
    assert una(b["creature"], id=b["id"])["rarita"] == "non_comune"
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/creature", 422, nome="lupo delle nevi")["detail"]
    assert "Esiste già" in chiedi(client, master, "POST", f"{C}/creature", 422, nome="Lupo bianco")["detail"]
    assert "rarità" in chiedi(client, master, "POST", f"{C}/creature", 422, nome="Orso", rarita="Rarissimo")["detail"]
    chiedi(client, master, "POST", f"{C}/creature", 422, nome="Orso", livello_base=-1)
    chiedi(client, master, "POST", f"{C}/creature", 422, nome="")
    b = chiedi(client, master, "PATCH", f"{C}/creature/{lupo['id']}", 200, nome="Lupo artico", livello_base=None, rarita=None, alias=[])
    lupo = una(b["creature"], id=lupo["id"])
    assert (lupo["nome"], lupo["livello_base"], lupo["rarita"], lupo["alias"]) == ("Lupo artico", None, None, [])
    chiedi(client, master, "PATCH", f"{C}/creature/{lupo['id']}", 422, rarita="Boh")


def test_a_species_born_in_an_encounter_and_its_exemplars(client, master):
    sc = start(client, master)  # due «Lupo» entrano in uno scontro: la specie nasce come abbozzo (D6)
    b = chiedi(client, master, "GET", f"{C}/creature", 200)
    lupo = una(b["creature"], nome="Lupo")
    assert (lupo["abbozzo"], lupo["esemplari"], lupo["livello_base"]) == (True, 2, None)
    # il Master la cura: diventa una voce definita
    b = chiedi(client, master, "PATCH", f"{C}/creature/{lupo['id']}", 200, livello_base=1, rarita="Comune")
    assert (una(b["creature"], id=lupo["id"])["stato"], una(b["creature"], id=lupo["id"])["abbozzo"]) == ("definita", False)
    # archiviata: gli esemplari restano, lo scontro continua, e lo stesso nome ritrova la stessa specie (nessun doppione)
    b = chiedi(client, master, "POST", f"{C}/creature/{lupo['id']}/archivia", 200)
    assert una(b["creature"], id=lupo["id"])["archiviata"] and una(b["creature"], id=lupo["id"])["esemplari"] == 2
    r = client.get("/api/scontri/attivo", headers=master)
    assert r.status_code == 200 and r.json()["scontro"]["id"] == sc["id"] and "n1" in r.json()["scontro"]["state"]["combattenti"]
    with SessionLocal() as db:
        assert len(creature.dello_scontro(db, sc["id"])) == 2
        assert creature.trova_o_crea(db, "lupo").voce_id == lupo["id"]
        assert all(e.creatura_id == lupo["id"] for e in db.scalars(select(CreaturaIstanza)))
    b = chiedi(client, master, "POST", f"{C}/creature/{lupo['id']}/ripristina", 200)
    assert not una(b["creature"], id=lupo["id"])["archiviata"]
