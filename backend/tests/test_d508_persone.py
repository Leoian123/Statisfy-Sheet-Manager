"""D508, risposte dell'autore dell'8 dicembre al tavolo simulato del 7 dicembre: le persone dopo il tavolo.
- la sorte di un PNG è uno status del catalogo («In custodia», «In arresto», «Fuggito») e il luogo è «Si trova a»,
  separato da «Vive a»;
- un PNG ha più nomi, ognuno con chi lo conosce (la visione, dato `alias`): il giocatore vede «Merrow (Merren)»;
- un PNG dell'archivio entra in un incontro e in uno scontro con la sua scheda, e le ferite e gli status restano;
- un esemplare diventa PNG con tutto ciò che ha;
- un'organizzazione ha una sede, al più un regno e i ranghi che la guidano."""
import pytest
from sqlalchemy import select

from app import risorse
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import CreaturaIstanza, Npc, PgAbilita, StatusIstanza, Visione
from conftest import dai_abilita, tipo_legame
from test_forge import save
from test_regni import citta

pytestmark = pytest.mark.usefixtures("senza_esempi")

KELVIN = 1  # di giocatore1
S = "/api/scontri"
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=5)), tipo="skill", mp=0, tiro_colpire=False)


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _png(nome="Merren", hp: float | None = None) -> int:
    with SessionLocal() as db:
        n = Npc(name=nome, level=3)
        db.add(n)
        db.flush()
        if hp is not None:
            risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=hp)
        db.commit()
        return n.id


def _status_id(client, master, nome) -> int:
    return next(s["id"] for s in _ok(client.get("/api/status", headers=master))["status"] if s["nome"] == nome)


def _hp(npc_id) -> float:
    with SessionLocal() as db:
        n = db.get(Npc, npc_id)
        return [r.attuale for r in risorse._righe(db, n) if r.risorsa_id == risorse.per_codice(db, "HP")["id"]][0]


# ---------------------------------------------------------------- la sorte e «Si trova a»

def test_in_custodia_e_uno_status_e_si_trova_a_e_separato_da_vive_a(client, master):
    nid = _png("Barbarossa")
    prigione = citta(client, master, "Torre delle Guardie")["id"]
    casa = citta(client, master, "Borgo del Porto")["id"]
    for nome in ("In custodia", "In arresto", "Fuggito"):
        _status_id(client, master, nome)  # seminati
    out = _ok(client.post(f"/api/status/portatori/npc/{nid}", json={"status": "In custodia", "perenne": True},
                          headers=master), 201)
    assert [s["nome"] for s in out["status"]] == ["In custodia"]
    _ok(client.put(f"/api/png/schede/{nid}/si-trova", json={"possedimento_id": prigione}, headers=master))
    with SessionLocal() as db:
        db.get(Npc, nid).possedimento_id = casa
        db.commit()
    n = next(x for x in _ok(client.get("/api/npcs", headers=master)) if x["id"] == nid)
    assert n["si_trova"] == {"id": prigione, "nome": "Torre delle Guardie"}
    assert n["possedimento"] == {"id": casa, "nome": "Borgo del Porto"}
    assert client.put(f"/api/png/schede/{nid}/si-trova", json={"possedimento_id": 99999},
                      headers=master).status_code == 404
    n = _ok(client.put(f"/api/png/schede/{nid}/si-trova", json={"possedimento_id": None}, headers=master))["npc"]
    assert n["si_trova"] is None and n["possedimento"]["id"] == casa


# ---------------------------------------------------------------- gli alias

def _nome_nella_mappa(client, h, nid, **q) -> str:
    m = _ok(client.get("/api/legami", params=q, headers=h))
    return next(x["nome"] for x in m["nodi"] if x["key"] == f"png:{nid}")


def test_alias_visibili_per_visione_e_in_ordine(client, master, p1):
    nid = _png("Merren")
    _ok(client.post("/api/legami", json={"da": f"png:{nid}", "a": f"pg:{KELVIN}", "tipo_id": tipo_legame("amicizia"),
                                         "visibilita": "alcuni", "visibile_a": [KELVIN]}, headers=master), 201)
    merrow = _ok(client.post(f"/api/png/schede/{nid}/alias", json={"nome": "Merrow"}, headers=master), 201)["alias"]
    assert client.post(f"/api/png/schede/{nid}/alias", json={"nome": "merrow"}, headers=master).status_code == 422
    assert client.post(f"/api/png/schede/{nid}/alias", json={"nome": "Merren"}, headers=master).status_code == 422
    # l'alias parte nascosto: il giocatore vede il nome di sempre; il Master tutti i nomi
    assert _nome_nella_mappa(client, p1, nid, char_id=KELVIN) == "Merren"
    assert _nome_nella_mappa(client, master, nid) == "Merren (Merrow)"
    # rivelato al PG: il rivelato per ultimo davanti
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "alias", "id": merrow["id"]}, "grado": 3}, headers=master))
    assert _nome_nella_mappa(client, p1, nid, char_id=KELVIN) == "Merrow (Merren)"
    # un secondo alias rivelato dopo va davanti
    lupo = _ok(client.post(f"/api/png/schede/{nid}/alias", json={"nome": "il Lupo"}, headers=master), 201)["alias"]
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "alias", "id": lupo["id"]}, "grado": 3}, headers=master))
    with SessionLocal() as db:  # le ore delle rivelazioni hanno i secondi: le fisso per l'ordine
        for v in db.scalars(select(Visione).where(Visione.di_alias_id.is_not(None))):
            v.at = "2026-12-08T10:00:00+00:00" if v.di_alias_id == merrow["id"] else "2026-12-08T11:00:00+00:00"
        db.commit()
    assert _nome_nella_mappa(client, p1, nid, char_id=KELVIN) == "il Lupo (Merrow, Merren)"
    # il Master nega il nome di sempre: restano gli alias
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "npc", "id": nid}, "grado": 0}, headers=master))
    assert _nome_nella_mappa(client, p1, nid, char_id=KELVIN) == "il Lupo (Merrow)"
    # anche fra i destinatari delle offerte
    d = _ok(client.get("/api/offerte/destinatari", params={"pg_id": KELVIN}, headers=p1))
    assert next(x["nome"] for x in d["npc"] if x["id"] == nid) == "il Lupo (Merrow)"
    # tolto un alias, se ne va chi lo conosceva
    _ok(client.delete(f"/api/png/alias/{lupo['id']}", headers=master))
    assert _nome_nella_mappa(client, p1, nid, char_id=KELVIN) == "Merrow"
    # la riga «Rivela a…» del Master dice di chi è l'alias
    scelte = _ok(client.get("/api/visione/scelte", headers=master))
    assert any(x["tipo"] == "alias" and x["nome"] == "Merrow, altro nome di Merren" for x in scelte["dati"])


# ---------------------------------------------------------------- il PNG combattente

def _scontro_da_incontro(client, master, nid) -> dict:
    d = {"name": "Agguato al ponte", "place": "Ponte", "env": "Foresta", "party": [KELVIN], "level": 100,
         "creatures": [], "png": [{"id": nid, "lato": "nemici"}]}
    r = save(client, master, "encounters", d)
    assert r.status_code == 201, r.text
    entry = r.json()["entry"]
    assert entry["data"]["png"] == [{"id": nid, "lato": "nemici"}]
    return _ok(client.post(S, json={"encounter_id": entry["id"]}, headers=master))


def test_il_png_combatte_con_la_sua_scheda_e_le_ferite_restano(client, master):
    nid = _png("Brigante", hp=40)
    k = dai_abilita(client, master, KELVIN, "Colpo secco", COLPO)["chiave"]
    sc = _scontro_da_incontro(client, master, nid)
    cid = f"g{nid}"
    assert sc["state"]["combattenti"][cid]["lato"] == "nemici"
    assert sc["state"]["combattenti"][cid]["rif"] == f"npc:{nid}"
    sc = _ok(client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": k,
                                                         "bersagli": [cid], "forza": True}, headers=master))
    sc = _ok(client.post(f"{S}/{sc['id']}/combattenti/{cid}/status",
                         json={"version": sc["version"], "status": "In custodia", "perenne": True}, headers=master))
    _ok(client.post(f"{S}/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master))
    ferito = _hp(nid)
    assert ferito < 40
    with SessionLocal() as db:  # lo status resta sul PNG dopo lo scontro
        assert db.scalar(select(StatusIstanza).where(StatusIstanza.npc_id == nid)) is not None
    # di nuovo in uno scontro: entra con le ferite che ha
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN], "png": [{"id": nid, "lato": "nemici"}]}, headers=master))
    assert sc["state"]["combattenti"][cid]["hp"] == ferito


# ---------------------------------------------------------------- la promozione

def test_l_esemplare_diventa_png_con_tutto(client, master):
    with SessionLocal() as db:
        from app import razze
        razze.crea(db, "Lupo grigio")
        db.commit()
    k = dai_abilita(client, master, KELVIN, "Colpo secco", COLPO)["chiave"]
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN], "creature": [{"name": "Lupo grigio", "level": 7}]},
                         headers=master))
    cid = next(c for c, x in sc["state"]["combattenti"].items() if x["lato"] == "nemici")
    eid = sc["state"]["combattenti"][cid]["creatura_id"]
    morso = dai_abilita(client, master, KELVIN, "Morso", COLPO)["abilita_id"]
    with SessionLocal() as db:
        from app import pg_abilita
        pg_abilita.dai(db, db.get(CreaturaIstanza, eid), morso)
        db.commit()
    sc = _ok(client.get(f"{S}/attivo", headers=master))["scontro"]
    sc = _ok(client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": k,
                                                         "bersagli": [cid], "forza": True}, headers=master))
    sc = _ok(client.post(f"{S}/{sc['id']}/combattenti/{cid}/status",
                         json={"version": sc["version"], "status": "In arresto", "perenne": True}, headers=master))
    hp_prima = sc["state"]["combattenti"][cid]["hp"]
    out = _ok(client.post(f"{S}/{sc['id']}/combattenti/{cid}/diventa-png",
                          json={"version": sc["version"], "nome": "Zanna"}, headers=master))
    nid = out["npc_id"]
    cb = out["state"]["combattenti"][cid]
    assert cb["rif"] == f"npc:{nid}" and "creatura_id" not in cb and cb["hp"] == hp_prima and cb["lato"] == "nemici"
    assert not out["can_undo"]
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        assert (n.name, n.level) == ("Zanna", 7)
        assert n.razza_id is not None and n.specie_id is not None
        assert [r.attuale for r in risorse._righe(db, n) if r.risorsa_id == risorse.per_codice(db, "HP")["id"]] == [hp_prima]
        assert db.scalar(select(StatusIstanza).where(StatusIstanza.npc_id == nid)) is not None
        assert db.scalar(select(PgAbilita).where(PgAbilita.npc_id == nid)) is not None
        e = db.get(CreaturaIstanza, eid)
        assert not e.viva and e.scontro_id is None and e.descrizione.startswith("Promosso a PNG")
        assert db.scalar(select(StatusIstanza).where(StatusIstanza.creatura_id == eid)) is None
    # la stessa promozione due volte no; fuori dallo scontro un esemplare qualunque sì
    assert client.post(f"/api/png/da-esemplare/{eid}", json={}, headers=master).status_code == 409


# ---------------------------------------------------------------- le organizzazioni

def test_organizzazione_con_sede_regno_e_ranghi_di_guida(client, master, p1):
    el = _ok(client.get("/api/organizzazioni", headers=master))
    regno = next(o for o in el["organizzazioni"] if "cittadinanza" in o["tipo"]["flag"])
    tipo = next(t for t in el["tipi"] if "cittadinanza" not in t["flag"] and "viaggiano_insieme" not in t["flag"])
    gilda = _ok(client.post("/api/organizzazioni", json={"nome": "Gilda dei Cartografi", "tipo_id": tipo["id"]},
                            headers=master), 201)
    sede = citta(client, master, "Casa dei Cartografi")["id"]
    g = _ok(client.patch(f"/api/organizzazioni/{gilda['id']}", json={"sede_id": sede, "nel_regno_id": regno["id"]},
                         headers=master))
    assert g["sede"] == {"id": sede, "nome": "Casa dei Cartografi"} and g["regno"]["id"] == regno["id"]
    assert client.patch(f"/api/organizzazioni/{gilda['id']}", json={"nel_regno_id": gilda["id"]},
                        headers=master).status_code == 422  # non è un regno (e sarebbe sé stessa)
    assert client.patch(f"/api/organizzazioni/{regno['id']}", json={"nel_regno_id": regno["id"]},
                        headers=master).status_code == 422  # un giro
    g = _ok(client.post(f"/api/organizzazioni/{gilda['id']}/ranghi", json={"nome": "Maestro", "guida": True},
                        headers=master), 201)
    g = _ok(client.post(f"/api/organizzazioni/{gilda['id']}/ranghi", json={"nome": "Decano", "guida": True},
                        headers=master), 201)
    g = _ok(client.post(f"/api/organizzazioni/{gilda['id']}/ranghi", json={"nome": "Apprendista"}, headers=master), 201)
    maestro = next(x for x in g["ranghi"] if x["nome"] == "Maestro")
    assert {x["nome"] for x in g["guida"]} == {"Maestro", "Decano"}
    g = _ok(client.post(f"/api/organizzazioni/{gilda['id']}/membri",
                        json={"tipo": "pg", "id": KELVIN, "rango_id": maestro["id"]}, headers=master))
    assert next(x for x in g["guida"] if x["nome"] == "Maestro")["membri"][0]["id"] == KELVIN
    mie = _ok(client.get(f"/api/organizzazioni/pg/{KELVIN}", headers=p1))
    mia = next(o for o in mie if o["id"] == gilda["id"])
    assert mia["sede"]["id"] == sede and mia["regno"]["id"] == regno["id"]
    assert {x["nome"] for x in mia["guida"]} == {"Maestro", "Decano"}
    g = _ok(client.patch(f"/api/organizzazioni/{gilda['id']}", json={"sede_id": None, "nel_regno_id": None},
                         headers=master))
    assert g["sede"] is None and g["regno"] is None


# ---------------------------------------------------------------- il giocatore non fa le cose del Master

def test_il_giocatore_non_fa_le_cose_del_master(client, master, p1):
    nid = _png("Merren")
    casa = citta(client, master, "Borgo")["id"]
    assert client.post(f"/api/png/schede/{nid}/alias", json={"nome": "Merrow"}, headers=p1).status_code == 403
    assert client.put(f"/api/png/schede/{nid}/si-trova", json={"possedimento_id": casa}, headers=p1).status_code == 403
    assert client.post("/api/png/da-esemplare/1", json={}, headers=p1).status_code == 403
    assert client.post(f"/api/status/portatori/npc/{nid}", json={"status": "In custodia"},
                       headers=p1).status_code == 403
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN], "creature": [{"name": "Lupo grigio", "level": 7}]},
                         headers=master))
    cid = next(c for c, x in sc["state"]["combattenti"].items() if x["lato"] == "nemici")
    assert client.post(f"{S}/{sc['id']}/combattenti/{cid}/diventa-png", json={"version": sc["version"]},
                       headers=p1).status_code == 403
    el = _ok(client.get("/api/organizzazioni", headers=master))
    assert client.patch(f"/api/organizzazioni/{el['organizzazioni'][0]['id']}", json={"sede_id": casa},
                        headers=p1).status_code == 403
