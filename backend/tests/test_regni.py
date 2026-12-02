"""I regni, passo 1 (D289–D308, revisione 0067; scelte tecniche 4000–4099). Un test (almeno) per ogni decisione che ha
codice; D303 e D305 sono contratti (nessun codice). Le regole sono in docs/migrazione/REGOLE/regni.md."""
import logging

from alembic import command
from sqlalchemy import inspect, select, update

from app import config, inneschi
from app import regni as RG
from app.db import SessionLocal, engine
from app.models import Character, Npc, Possedimento, Regno, Voce
from conftest import id_classe, id_regno
from migrations.runner import _config, prepara, verifica

R = "/api/regni"
KELVIN, ERIC = 1, 2
ANNO = 365 * 86400


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def pezzo(client, master, tipo: str, nome: str) -> int:
    return next(x["id"] for x in _ok(client.get(f"{R}/pezzi", headers=master))[tipo] if x["nome"] == nome)


def regno(client, master, chiave: str) -> dict:
    return _ok(client.get(f"{R}/{id_regno(chiave)}", headers=master))


def npc() -> int:
    with SessionLocal() as db:
        return db.scalar(select(Npc.id).order_by(Npc.id))


def ora(client, master) -> int:
    return client.get("/api/missioni", headers=master).json()["ora_gioco"]


def orologio(client, master, a: int) -> None:
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def stat(dominio: dict, nome: str) -> float | None:
    return next((s["valore"] for s in dominio["statistiche"] if s["nome"] == nome), None)


def citta(client, master, nome, titolare=None, **campi) -> dict:
    body = {"nome": nome, "tipo_id": pezzo(client, master, "tipo_possedimento", "Città"), **campi}
    if titolare:
        body["titolare"] = titolare
    return _ok(client.post(f"{R}/possedimenti", json=body, headers=master), 201)


# ---------------------------------------------------------------- D289: il regno è una composizione di pezzi

def test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi(client, master):
    regni = _ok(client.get(R, headers=master))
    assert len(regni) == 12 and {r["nome"] for r in regni} >= {"Valeria", "Frostland", "Qadesh", "Mysteria",
                                                                 "Boudicca", "Libertaria", "Eldermoor", "Valheim",
                                                                 "Abyssos", "Raijin", "Impero Celeste",
                                                                 "Accademia di Traysimos"}
    v = regno(client, master, "valeria")
    assert v["forma_governo"]["nome"] == "Corte Regia" and v["culto"]["nome"] == "Luxor"
    assert v["moneta"]["nome"] == "Corona" and v["popoli"][0]["nome"] == "Umano" and v["capitale"]["nome"] == "Lumengarde"
    assert [s["nome"] for s in v["seggi"]] == ["Re"] and v["seggi"][0]["titolo"]["nome"] == "Re di Valeria"
    # i Liberi Confini non sono un regno: una regione senza titolare, terra di nessuno (D304)
    lc = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "Liberi Confini")
    assert lc["titolare"] is None and lc["terra_di_nessuno"] and lc["tipo"]["nome"] == "Regione"
    valheim = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "Valheim")
    assert valheim["contenitore"]["nome"] == "Liberi Confini" and valheim["titolare"]["nome"] == "Valheim"
    # cambiare Valeria è cambiare un pezzo, per id
    tir = pezzo(client, master, "forma_governo", "Tirannide")
    v = _ok(client.patch(f"{R}/{v['id']}", json={"forma_governo_id": tir}, headers=master))
    assert v["forma_governo"]["nome"] == "Tirannide"
    # un pezzo del tipo sbagliato è rifiutato
    assert client.patch(f"{R}/{v['id']}", json={"forma_governo_id": pezzo(client, master, "misura", "Abitanti")},
                        headers=master).status_code == 404


def test_d289_un_regno_nuovo_senza_geografia(client, master):
    r = _ok(client.post(R, json={"nome": "Khanato delle Steppe", "opportunita": "Un'orda in marcia."},
                        headers=master), 201)
    orda = _ok(client.post(f"{R}/possedimenti", json={
        "nome": "L'Orda", "tipo_id": pezzo(client, master, "tipo_possedimento", "Orda"),
        "titolare": {"tipo": "regno", "id": r["id"]}, "capitale": True}, headers=master), 201)
    assert orda["titolare"]["id"] == r["id"] and orda["posizione"] is None
    assert _ok(client.post(R, json={"nome": "Valeria"}, headers=master), 422) is not None  # nome già usato


# ---------------------------------------------------------------- D290, D292, D293: il dominio

def test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno(client, master):
    v = regno(client, master, "valeria")
    prod = pezzo(client, master, "misura", "Produzione")
    p = _ok(client.get(f"{R}/possedimenti?tipo=regno&id={v['id']}", headers=master))
    lum = next(x for x in p if x["nome"] == "Lumengarde")
    _ok(client.patch(f"{R}/possedimenti/{lum['id']}", json={"misure": {str(prod): 1000}}, headers=master))
    d = _ok(client.get(f"{R}/dominio?tipo=regno&id={v['id']}", headers=master))
    assert stat(d, "Abitanti") == 502000  # Lumengarde + Alba Chiara: emerge dalla somma
    assert stat(d, "Produzione") == 1100  # Corte Regia: +10%
    riga = next(s for s in d["statistiche"] if s["nome"] == "Produzione")
    assert riga["base"] == 1000 and riga["modificatori"][0]["fonte"] == "Corte Regia"
    # D290: sul PG nessun bonus: il dominio di un PG non ha i pezzi del regno di cui è cittadino
    c = citta(client, master, "Borgo Kelvin", {"tipo": "pg", "id": KELVIN}, misure={str(prod): 1000})
    assert stat(_ok(client.get(f"{R}/dominio?tipo=pg&id={KELVIN}", headers=master)), "Produzione") == 1000
    assert c["titolare"]["nome"] == "Kelvin"


def test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli(client, master):
    ab = pezzo(client, master, "misura", "Abitanti")
    citta(client, master, "Rocca del Barone", {"tipo": "pg", "id": KELVIN}, misure={str(ab): 3000})
    citta(client, master, "Feudo del Conte", {"tipo": "npc", "id": npc()}, misure={str(ab): 7000})
    v = id_regno("valeria")
    _ok(client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "pg", "id": KELVIN},
                                              "signore": {"tipo": "npc", "id": npc()}}, headers=master), 201)
    _ok(client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "npc", "id": npc()},
                                              "signore": {"tipo": "regno", "id": v}}, headers=master), 201)
    d = _ok(client.get(f"{R}/dominio?tipo=regno&id={v}", headers=master))
    assert stat(d, "Abitanti") == 502000 + 3000 + 7000  # la stessa funzione per il barone e per il re
    assert d["vassalli"][0]["titolare"]["tipo"] == "npc" and d["vassalli"][0]["vassalli"][0]["titolare"]["nome"] == "Kelvin"
    assert stat(_ok(client.get(f"{R}/dominio?tipo=pg&id={KELVIN}", headers=master)), "Abitanti") == 3000
    # un signore alla volta; la catena non torna su se stessa
    assert client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "pg", "id": KELVIN},
                                                 "signore": {"tipo": "regno", "id": v}}, headers=master).status_code == 409
    assert client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "regno", "id": v},
                                                 "signore": {"tipo": "pg", "id": KELVIN}}, headers=master).status_code == 422


# ---------------------------------------------------------------- D294: le province

def test_d294_cinque_citta_fanno_una_provincia_e_la_soglia_e_un_dato(client, master):
    for i in range(4):
        citta(client, master, f"Città {i}", {"tipo": "pg", "id": ERIC})
    d = _ok(client.get(f"{R}/dominio?tipo=pg&id={ERIC}", headers=master))
    assert d["province"]["emerse"] == []
    citta(client, master, "Città 4", {"tipo": "pg", "id": ERIC})
    d = _ok(client.get(f"{R}/dominio?tipo=pg&id={ERIC}", headers=master))
    assert d["province"]["emerse"] == [{"tipo_id": pezzo(client, master, "tipo_possedimento", "Provincia"),
                                        "tipo": "Provincia", "quante": 1, "da_tipo": "Città", "conta": 5, "soglia": 5}]
    prov = pezzo(client, master, "tipo_possedimento", "Provincia")
    _ok(client.patch(f"{R}/pezzi/{prov}", json={"emerge_soglia": 6}, headers=master))
    assert _ok(client.get(f"{R}/dominio?tipo=pg&id={ERIC}", headers=master))["province"]["emerse"] == []
    # una provincia con un nome: Tilea, tenuta da Qadesh
    q = _ok(client.get(f"{R}/dominio?tipo=regno&id={id_regno('qadesh')}", headers=master))
    assert [p["nome"] for p in q["province"]["con_nome"]] == ["Tilea"]


# ---------------------------------------------------------------- D295: tipo, numeri, contenitore, posizione

def test_d295_contenitore_e_posizione_con_la_storia(client, master):
    lum = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "Lumengarde")
    q = _ok(client.post(f"{R}/possedimenti", json={
        "nome": "Quartiere del Porto", "tipo_id": pezzo(client, master, "tipo_possedimento", "Quartiere"),
        "contenitore_id": lum["id"]}, headers=master), 201)
    assert q["contenitore"]["nome"] == "Lumengarde" and q["terra_di_nessuno"]
    # un contenitore non può stare dentro ciò che contiene
    assert client.patch(f"{R}/possedimenti/{lum['id']}", json={"contenitore_id": q["id"]},
                        headers=master).status_code == 422
    piano = pezzo(client, master, "piano", "Continente occidentale")
    nave = _ok(client.post(f"{R}/possedimenti", json={
        "nome": "La Rondine", "tipo_id": pezzo(client, master, "tipo_possedimento", "Nave"),
        "posizione": {"piano_id": piano, "x": 10, "y": 20}}, headers=master), 201)
    t0 = ora(client, master)
    assert nave["portata"] == 1 and nave["posizione"]["da_ora"] == t0
    orologio(client, master, t0 + 3600)
    nave = _ok(client.post(f"{R}/possedimenti/{nave['id']}/posizione", json={"piano_id": piano, "x": 15, "y": 20},
                           headers=master))
    assert nave["posizione"] == {"piano": {"id": piano, "nome": "Continente occidentale"}, "x": 15, "y": 20,
                                 "da_ora": t0 + 3600, "a_ora": None}
    assert [(p["x"], p["da_ora"], p["a_ora"]) for p in nave["posizioni"]] == [(10, t0, t0 + 3600),
                                                                              (15, t0 + 3600, None)]
    # la portata del singolo possedimento vince su quella del tipo
    assert _ok(client.patch(f"{R}/possedimenti/{nave['id']}", json={"portata": 4}, headers=master))["portata"] == 4


# ---------------------------------------------------------------- D296, D304: relazioni e passaggi di mano

def test_d296_relazioni_con_inizio_e_fine_sull_orologio(client, master):
    v, f = id_regno("valeria"), id_regno("frostland")
    guerra = pezzo(client, master, "tipo_relazione", "Guerra")
    t0 = ora(client, master)
    x = _ok(client.post(f"{R}/{v}/relazioni", json={"altro_id": f, "tipo_id": guerra}, headers=master), 201)
    assert x["dall_ora"] == t0 and x["in_corso"]
    # l'innesco a evento (D302): la guerra che comincia è un avviso finché il Master non la vede
    assert any(a["tipo"] == "relazione" and a["relazione_id"] == x["id"]
               for a in _ok(client.get(f"{R}/avvisi", headers=master)))
    _ok(client.patch(f"{R}/relazioni/{x['id']}", json={"vista": True}, headers=master))
    orologio(client, master, t0 + ANNO)
    x = _ok(client.post(f"{R}/relazioni/{x['id']}/fine", headers=master))
    assert x["all_ora"] == t0 + ANNO and not x["in_corso"]
    assert client.post(f"{R}/relazioni/{x['id']}/fine", headers=master).status_code == 409
    storia = [r for r in regno(client, master, "valeria")["relazioni"] if r["tipo"]["nome"] == "Guerra"]
    assert len(storia) == 1 and storia[0]["all_ora"] == t0 + ANNO  # resta come storia


def test_d296_d304_un_regno_archiviato_lascia_terra_di_nessuno_che_si_conquista(client, master):
    t = id_regno("traysimos")
    acc = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "L'Accademia volante")
    assert not acc["terra_di_nessuno"]
    _ok(client.patch(f"{R}/{t}", json={"archiviato": True}, headers=master))
    acc = _ok(client.get(f"{R}/possedimenti/{acc['id']}", headers=master))
    assert acc["terra_di_nessuno"] and acc["titolare"]["nome"] == "Accademia di Traysimos"  # la storia resta
    assert client.get(f"{R}/{t}", headers=master).status_code == 200  # archiviato, non cancellato
    # la conquista è un passaggio di mano, con la storia
    acc = _ok(client.post(f"{R}/possedimenti/{acc['id']}/passaggio",
                          json={"titolare": {"tipo": "pg", "id": KELVIN}, "motivo": "conquista"}, headers=master))
    assert acc["titolare"]["nome"] == "Kelvin" and not acc["terra_di_nessuno"] and not acc["capitale"]
    assert [(e["genere"], e["da"], e["a"], e["nota"]) for e in acc["storia"]] == [
        ("passaggio", "Accademia di Traysimos", "Kelvin", "conquista")]
    # un regno sparito non prende possedimenti; tenerlo di nuovo è un 409
    assert client.post(f"{R}/possedimenti/{acc['id']}/passaggio", json={"titolare": {"tipo": "regno", "id": t}},
                       headers=master).status_code == 422
    assert client.post(f"{R}/possedimenti/{acc['id']}/passaggio", json={"titolare": {"tipo": "pg", "id": KELVIN}},
                       headers=master).status_code == 409


# ---------------------------------------------------------------- D297, D300, D301: seggi, titoli, successione

def _re(client, master) -> dict:
    return regno(client, master, "valeria")["seggi"][0]


def test_d297_sedere_in_un_seggio_e_possedere_il_suo_titolo(client, master):
    re = _re(client, master)
    out = _ok(client.post(f"{R}/seggi/{re['id']}/insedia", json={"occupante": {"tipo": "pg", "id": KELVIN},
                                                                 "motivo": "successione"}, headers=master))
    assert out["seggio"]["occupante"]["nome"] == "Kelvin"
    titoli = lambda pg: [t["nome"] for t in client.get(f"/api/characters/{pg}", headers=master).json()["titoli"]]  # noqa: E731
    assert "Re di Valeria" in titoli(KELVIN)
    with SessionLocal() as db:
        assert RG.autorita(db, db.get(Character, KELVIN)) == [
            {"regno_id": id_regno("valeria"), "regno": "Valeria", "seggio_id": re["id"], "seggio": "Re"}]
    # cambiare re è cambiare chi siede: il titolo passa (è unico)
    _ok(client.post(f"{R}/seggi/{re['id']}/insedia", json={"occupante": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert "Re di Valeria" not in titoli(KELVIN) and "Re di Valeria" in titoli(ERIC)


def test_d300_il_mandato_scade_e_la_torre_elegge_il_suo_arcialchimista(client, master):
    torre = regno(client, master, "valheim")["seggi"][0]
    assert torre["mandato_s"] == 7 * ANNO and torre["legge"]["nome"] == "Elezione della torre"
    assert set(torre["legge"]["flag"]) == {"rieleggibile", "candidati_elettori"}
    g = _ok(client.post("/api/gruppi", json={"nome": "Torre I", "membri": [{"tipo": "npc", "id": npc()},
                                                                           {"tipo": "pg", "id": ERIC}]},
                        headers=master), 201)
    _ok(client.put(f"{R}/seggi/{torre['id']}/elettori", json=[{"tipo": "gruppo", "id": g["id"]}], headers=master))
    t0 = ora(client, master)
    s = _ok(client.post(f"{R}/seggi/{torre['id']}/insedia", json={"occupante": {"tipo": "npc", "id": npc()}},
                        headers=master))["seggio"]
    assert s["scade_ora"] == t0 + 7 * ANNO and s["secondi_rimasti"] == 7 * ANNO
    assert not any(a.get("seggio_id") == torre["id"] for a in _ok(client.get(f"{R}/avvisi", headers=master)))
    orologio(client, master, t0 + 7 * ANNO)
    a = next(a for a in _ok(client.get(f"{R}/avvisi", headers=master)) if a.get("seggio_id") == torre["id"])
    assert a["tipo"] == "mandato_scaduto"
    p = a["successione"]
    assert {e["tipo"] for e in p["elettori"]} == {"npc", "pg"} and p["giocatori_fra_elettori"]
    assert {c["id"] for c in p["candidati"]} >= {npc(), ERIC}  # i membri della torre, e chi sedeva (rieleggibile)
    # la legge senza flag: nessun candidato proposto, sceglie il Master
    re = _re(client, master)
    assert _ok(client.get(f"{R}/seggi/{re['id']}/successione", headers=master))["decide"] == "master"


def test_d301_il_master_decide_anche_usurpando_e_la_storia_lo_registra(client, master):
    re = _re(client, master)
    _ok(client.post(f"{R}/seggi/{re['id']}/insedia", json={"occupante": {"tipo": "npc", "id": npc()}}, headers=master))
    with SessionLocal() as db:  # il re muore (la scheda del PNG lo dice per la partita della campagna)
        n = db.get(Npc, npc())
        n.scheda = {"stato": {"1": {"vivo": False}}}
        db.commit()
    a = next(a for a in _ok(client.get(f"{R}/avvisi", headers=master)) if a.get("seggio_id") == re["id"])
    assert a["tipo"] == "occupante_morto" and "Sceglie il Master" in a["testo"]
    _ok(client.post(f"{R}/seggi/{re['id']}/insedia", json={"occupante": {"tipo": "pg", "id": ERIC},
                                                           "motivo": "usurpazione"}, headers=master))
    st = _ok(client.get(f"{R}/storia?seggio_id={re['id']}", headers=master))
    assert [(e["genere"], e["a"], e["nota"]) for e in st][-1] == ("insediamento", "Eric", "usurpazione")
    assert not any(a.get("seggio_id") == re["id"] for a in _ok(client.get(f"{R}/avvisi", headers=master)))
    # un PG eliminato lascia il seggio vuoto: è un avviso
    _ok(client.delete(f"/api/characters/{ERIC}", headers=master), 204)
    assert any(a["tipo"] == "seggio_vacante" and a["seggio_id"] == re["id"]
               for a in _ok(client.get(f"{R}/avvisi", headers=master)))


# ---------------------------------------------------------------- D302, D306: inneschi e vassallaggio

def test_d302_un_innesco_a_ricorrenza_e_un_avviso_dei_regni_non_delle_missioni(client, master):
    v = id_regno("valeria")
    t0 = ora(client, master)
    i = _ok(client.post(f"{R}/inneschi", json={"regno_id": v, "testo": "Il torneo del re", "ogni_s": 7 * ANNO},
                        headers=master), 201)
    assert i["prossima_ora"] == t0 + 7 * ANNO and i["scattato"] == 0
    orologio(client, master, t0 + 15 * ANNO)
    a = next(a for a in _ok(client.get(f"{R}/avvisi", headers=master)) if a.get("innesco_id") == i["id"])
    assert a["scatti"] == 2 and "Il torneo del re" in a["testo"]
    assert not any("torneo" in x["testo"] for x in _ok(client.get("/api/missioni/avvisi", headers=master))["avvisi"])
    out = _ok(client.post(f"{R}/inneschi/{i['id']}/registra", json={"nota": "fatto"}, headers=master))
    assert out["scatti"] == 2 and out["innesco"]["prossima_ora"] == t0 + 21 * ANNO
    assert client.post(f"{R}/inneschi/{i['id']}/registra", json={}, headers=master).status_code == 409
    # il nucleo comune: le stesse funzioni del tempo per regni e missioni
    assert inneschi.scatti(10, 5, 21) == 3 and inneschi.dopo(10, 5, 21) == 25 and inneschi.dopo(10, None, 21) is None
    assert inneschi.rimasti(30, 21) == 9 and inneschi.rimasti(None, 21) is None


def test_d306_il_contratto_di_vassallaggio_propone_il_dovuto_sul_dominio_del_vassallo(client, master):
    ric = pezzo(client, master, "misura", "Ricchezza")
    citta(client, master, "Rocca", {"tipo": "pg", "id": KELVIN}, misure={str(ric): 2000})
    vs = _ok(client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "pg", "id": KELVIN},
                                                   "signore": {"tipo": "regno", "id": id_regno("valeria")}},
                         headers=master), 201)
    # il contratto dice che cosa, quanto e ogni quanto: senza misura o quantità è un 422
    assert client.post(f"{R}/inneschi", json={"vassallaggio_id": vs["id"], "ogni_s": ANNO},
                       headers=master).status_code == 422
    i = _ok(client.post(f"{R}/inneschi", json={"vassallaggio_id": vs["id"], "ogni_s": ANNO, "misura_id": ric,
                                               "percentuale": 10, "testo": "la decima"}, headers=master), 201)
    orologio(client, master, ora(client, master) + ANNO)
    a = next(a for a in _ok(client.get(f"{R}/avvisi", headers=master)) if a.get("innesco_id") == i["id"])
    assert a["dovuto"]["totale"] == 200 and a["dovuto"]["dominio_del_vassallo"] == 2000
    assert a["testo"].startswith("Kelvin deve a Valeria: 200 Ricchezza")
    out = _ok(client.post(f"{R}/inneschi/{i['id']}/registra", json={}, headers=master))
    assert out["dovuto"]["totale"] == 200
    # nessun trasferimento: i numeri dei possedimenti non cambiano
    assert stat(_ok(client.get(f"{R}/dominio?tipo=pg&id={KELVIN}", headers=master)), "Ricchezza") == 2000
    # rotto il vassallaggio, il contratto si ferma
    _ok(client.post(f"{R}/vassallaggi/{vs['id']}/rompi", headers=master))
    orologio(client, master, ora(client, master) + 5 * ANNO)
    assert not any(a.get("innesco_id") == i["id"] for a in _ok(client.get(f"{R}/avvisi", headers=master)))


# ---------------------------------------------------------------- D307: amministratore

def test_d307_il_re_tiene_la_citta_il_governatore_la_amministra(client, master):
    re = _re(client, master)
    lum = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "Lumengarde")
    lum = _ok(client.patch(f"{R}/possedimenti/{lum['id']}", json={"amministratore": {"tipo": "seggio", "id": re["id"]}},
                           headers=master))
    assert lum["titolare"]["nome"] == "Valeria" and lum["amministratore"] == {"tipo": "seggio", "id": re["id"],
                                                                                "nome": "Re (Valeria)"}
    lum = _ok(client.patch(f"{R}/possedimenti/{lum['id']}", json={"amministratore": {"tipo": "npc", "id": npc()}},
                           headers=master))
    assert lum["amministratore"]["tipo"] == "npc"
    assert client.patch(f"{R}/possedimenti/{lum['id']}", json={"amministratore": {"tipo": "regno", "id": 1}},
                        headers=master).status_code == 422


# ---------------------------------------------------------------- D291, D298: partenza e cittadinanza

def test_d291_si_sceglie_il_regno_di_partenza_per_le_sue_opportunita(client, p2):
    reg = _ok(client.get(f"{R}/partenza", headers=p2))
    mys = next(r for r in reg if r["nome"] == "Mysteria")
    assert "mischia" in mys["opportunita"]
    body = {"name": "Aria", "classe_id": id_classe("Guerriero"), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10}}
    a = _ok(client.post("/api/characters", json={**body, "regno_id": mys["id"]}, headers=p2), 201)
    b = _ok(client.post("/api/characters", json={**body, "name": "Brina", "regno_id": id_regno("valeria")},
                        headers=p2), 201)
    assert a["regno_di_partenza"]["nome"] == "Mysteria" and a["cittadinanza"]["nome"] == "Mysteria"
    assert a["stats"] == b["stats"] and a["resources"] == b["resources"]  # un'indicazione: nessun bonus né malus


def test_d298_la_cittadinanza_cambia_e_un_regno_archiviato_non_si_sceglie(client, master, p1):
    q = id_regno("qadesh")
    c = _ok(client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": q}, headers=master))
    assert c["cittadinanza"]["nome"] == "Qadesh" and c["regno_di_partenza"]["nome"] == "Valeria"
    assert _ok(client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": None},
                            headers=master))["cittadinanza"] is None
    assert client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": q}, headers=p1).status_code == 403
    assert client.patch(f"/api/characters/{KELVIN}", json={"regno": "Qadesh"}, headers=master).status_code == 422
    _ok(client.patch(f"{R}/{q}", json={"archiviato": True}, headers=master))
    assert client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": q}, headers=master).status_code == 422
    assert all(r["id"] != q for r in _ok(client.get(f"{R}/partenza", headers=p1)))


# ---------------------------------------------------------------- D299: il mercato

def test_d299_mercato_e_cambi_sono_dati(client, master):
    q = regno(client, master, "qadesh")
    assert [(c["moneta"], c["in_moneta"], c["tasso"]) for c in q["cambi"]] == [("Solare", "Corona", 1.0)]
    assert regno(client, master, "frostland")["baratto"]
    assert [(c["moneta"], c["tasso"]) for c in regno(client, master, "valheim")["cambi"]] == [("Aurum", 1.1)]
    corona = regno(client, master, "valeria")["moneta"]["id"]
    out = _ok(client.put(f"{R}/{q['id']}/mercato", json={"voci": [{"verso": "produce", "oggetto_id": corona}]},
                         headers=master))
    assert [(m["verso"], m["nome"]) for m in out["mercato"]] == [("produce", "Corona")] and out["cambi"]
    assert client.put(f"{R}/{q['id']}/mercato", json={"cambi": [{"moneta_id": corona, "in_moneta_id": corona,
                                                                 "tasso": 1}]}, headers=master).status_code == 422


# ---------------------------------------------------------------- D308: che cosa sa un giocatore

def test_d308_il_giocatore_vede_identita_governo_seggi_e_relazioni_pubbliche(client, master, p1):
    v = id_regno("valeria")
    re = _re(client, master)
    _ok(client.post(f"{R}/seggi/{re['id']}/insedia", json={"occupante": {"tipo": "npc", "id": npc()}}, headers=master))
    segreta = _ok(client.post(f"{R}/{v}/relazioni", json={"altro_id": id_regno("mysteria"), "pubblica": False,
                                                           "tipo_id": pezzo(client, master, "tipo_relazione",
                                                                            "Alleanza")}, headers=master), 201)
    pub = _ok(client.get(f"{R}/pubblici/{v}", headers=p1))
    assert pub["forma_governo"]["nome"] == "Corte Regia" and pub["seggi"][0]["occupante"]["tipo"] == "npc"
    assert all(r["id"] != segreta["id"] for r in pub["relazioni"]) and "dominio" not in pub
    assert "possedimenti" not in pub and "mercato" not in pub
    for path in (f"{R}/{v}", f"{R}/dominio?tipo=regno&id={v}", f"{R}/avvisi", f"{R}/possedimenti"):
        assert client.get(path, headers=p1).status_code == 403


# ---------------------------------------------------------------- la revisione 0067

def test_revisione_0067_avanti_e_indietro_con_i_regni_scritti(client, master, caplog):
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0066")
    assert "regni" in caplog.text
    with engine.connect() as conn:
        cols = {c["name"] for c in inspect(conn).get_columns("characters")}
        assert "regno" in cols and "cittadinanza_id" not in cols and "regno" not in inspect(conn).get_table_names()
    import sqlalchemy as sa
    chars = sa.table("characters", sa.column("id", sa.Integer), sa.column("regno", sa.String))
    with engine.begin() as conn:
        assert dict(conn.execute(sa.select(chars.c.id, chars.c.regno)).all())[KELVIN] == "Valeria"
        conn.execute(update(chars).where(chars.c.id == ERIC).values(regno="Atlantide"))
        conn.execute(update(chars).where(chars.c.id == 3).values(regno="Impero delle Sabbie Dorate"))  # un altro nome
    engine.dispose()
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0066"
    assert verifica(engine) == [] and "Atlantide" in caplog.text
    with SessionLocal() as db:
        assert db.scalar(select(Regno).where(Regno.chiave == "valeria")) is not None
        kel, eric, terzo = (db.get(Character, i) for i in (KELVIN, ERIC, 3))
        assert db.get(Voce, kel.cittadinanza_id).nome == "Valeria" == db.get(Voce, kel.regno_di_partenza_id).nome
        assert eric.cittadinanza_id is None and db.get(Voce, terzo.cittadinanza_id).nome == "Qadesh"
        assert db.scalar(select(Possedimento).where(Possedimento.nome == "Liberi Confini")).regno_id is None
        # idempotente: il mondo non si semina due volte
        assert RG.assicura_seed(db) == {}
