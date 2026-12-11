"""I regni, passo 1 (D289–D308, revisione 0067; scelte tecniche 4000–4099). Un test (almeno) per ogni decisione che ha
codice; D303 e D305 sono contratti (nessun codice). Le regole sono in docs/migrazione/REGOLE/regni.md."""
import logging

from alembic import command
import pytest
from sqlalchemy import func, inspect, select, update

from app import config, inneschi, mondo
from app import regni as RG
from app.db import SessionLocal, engine
from app.models import Character, Npc, Possedimento, Regno, Voce
from conftest import id_classe, id_regno, revisione
from migrations.runner import _config, prepara, verifica

R = "/api/regni"
I = "/api/inneschi"  # D358: gli inneschi unici
KELVIN, ERIC = 1, 2
ANNO = 360 * 86400  # D315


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
            {"regno_id": id_regno("valeria"), "regno": "Valeria", "seggio_id": re["id"], "seggio": "Re",
             "facolta": [RG.ESTENDE_MISSIONI]}]  # D322: con le facoltà del seggio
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
    i = _ok(client.post(I, json={"azione": "avviso", "proprietario": {"tipo": "organizzazione", "id": v},
                                 "testo": "Il torneo del re", "ogni_s": 7 * ANNO}, headers=master), 201)
    assert i["prossima_ora"] == t0 + 7 * ANNO and i["scattato"] == 0
    orologio(client, master, t0 + 15 * ANNO)
    a = next(a for a in _ok(client.get(f"{R}/avvisi", headers=master)) if a.get("innesco_id") == i["id"])
    assert a["scatti"] == 2 and "Il torneo del re" in a["testo"]
    assert not any("torneo" in x["testo"] for x in _ok(client.get("/api/missioni/avvisi", headers=master))["avvisi"])
    out = _ok(client.post(f"{I}/{i['id']}/registra", json={"nota": "fatto"}, headers=master))
    assert out["scatti"] == 2 and out["innesco"]["prossima_ora"] == t0 + 21 * ANNO
    assert client.post(f"{I}/{i['id']}/registra", json={}, headers=master).status_code == 409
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
    contratto = {"azione": "dovuto", "proprietario": {"tipo": "vassallaggio", "id": vs["id"]}, "ogni_s": ANNO}
    assert client.post(I, json=contratto, headers=master).status_code == 422
    i = _ok(client.post(I, json={**contratto, "misura_id": ric, "percentuale": 10, "testo": "la decima"},
                        headers=master), 201)
    orologio(client, master, ora(client, master) + ANNO)
    a = next(a for a in _ok(client.get(f"{R}/avvisi", headers=master)) if a.get("innesco_id") == i["id"])
    assert a["dovuto"]["totale"] == 200 and a["dovuto"]["dominio_del_vassallo"] == 2000
    assert a["testo"].startswith("Kelvin deve a Valeria: 200 Ricchezza")
    out = _ok(client.post(f"{I}/{i['id']}/registra", json={}, headers=master))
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


# ---------------------------------------------------------------- passo 2: il PG e i regni per il giocatore (4120)

def test_passo2_il_giocatore_vede_cittadinanza_possedimenti_e_dominio_del_suo_pg(client, master, p1):
    ab = pezzo(client, master, "misura", "Abitanti")
    piano = pezzo(client, master, "piano", "Continente occidentale")
    rocca = citta(client, master, "Rocca del Barone", {"tipo": "pg", "id": KELVIN}, misure={str(ab): 3000},
                  amministratore={"tipo": "npc", "id": npc()}, posizione={"piano_id": piano, "x": 4, "y": 7})
    citta(client, master, "Borgo del Vassallo", {"tipo": "pg", "id": ERIC}, misure={str(ab): 500})
    _ok(client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "pg", "id": ERIC},
                                              "signore": {"tipo": "pg", "id": KELVIN}}, headers=master), 201)
    _ok(client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "pg", "id": KELVIN},
                                              "signore": {"tipo": "npc", "id": npc()}}, headers=master), 201)
    d = _ok(client.get(f"{R}/pg/{KELVIN}", headers=p1))
    assert d["pg"]["id"] == KELVIN and d["cittadinanza"]["id"] == id_regno("valeria")
    assert [p["id"] for p in d["possedimenti"]] == [rocca["id"]]
    assert d["possedimenti"][0]["posizione"]["x"] == 4 and d["possedimenti"][0]["posizione"]["piano"]["id"] == piano
    # il dominio somma anche il vassallo; del vassallo solo chi è e quanti possedimenti tiene
    assert stat(d["dominio"], "Abitanti") == 3500
    assert d["dominio"]["vassalli"] == [{"vassallaggio_id": d["dominio"]["vassalli"][0]["vassallaggio_id"],
                                         "titolare": {"tipo": "pg", "id": ERIC, "nome": "Eric"},
                                         "possedimenti": 1, "vassalli": []}]
    # di un PNG il nome, non l'id (come chi siede in un seggio, D308)
    assert "id" not in d["signore"] and d["signore"]["tipo"] == "npc"
    assert "id" not in d["possedimenti"][0]["amministratore"]
    assert "storia" not in d["possedimenti"][0]


def test_passo2_il_pg_di_un_altro_non_esiste_il_master_li_vede_tutti(client, master, p1):
    for path in (f"{R}/pg/{ERIC}", f"{R}/pg/999999", f"{R}/pg/{2 ** 70}"):
        assert client.get(path, headers=p1).status_code == 404
    d = _ok(client.get(f"{R}/pg/{ERIC}", headers=master))
    assert d["pg"]["id"] == ERIC and d["possedimenti"] == [] and d["signore"] is None


def test_passo2_d310_le_missioni_del_regno_note_al_cittadino(client, master, p1, p2):
    from test_missioni import crea, finale
    from test_missioni import apri as apri_missione
    q = id_regno("qadesh")
    _ok(client.patch(f"/api/characters/{ERIC}", json={"cittadinanza_id": q}, headers=master))
    m = crea(client, master, titolo="La carovana dell'imperatrice")
    finale(client, master, missione_id=m["id"], titolo="Arrivata")
    apri_missione(client, master, m["id"], tipo="regno", tid=q)
    ms = _ok(client.get(f"{R}/pg/{ERIC}", headers=p2))["missioni"]
    assert [(x["id"], x["in_corso"]) for x in ms] == [(m["id"], True)]
    assert _ok(client.get(f"{R}/pg/{KELVIN}", headers=p1))["missioni"] == []  # Kelvin è di Valeria


# ---------------------------------------------------------------- la revisione 0067

@pytest.mark.revisione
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


# ---------------------------------------------------------------- D309–D318: le risposte del 02/12 (revisione 0068)

def test_d309_le_torri_di_valheim_sono_possedimenti_con_la_produzione_al_giorno(client, master):
    val = id_regno("valheim")
    torri = [p for p in _ok(client.get(f"{R}/possedimenti?tipo=regno&id={val}", headers=master))
             if p["tipo"]["nome"] == "Torre"]
    assert sorted(p["nome"] for p in torri) == [f"Torre {r}" for r in ("I", "II", "III", "IV", "V", "VI", "VII")]
    t1 = next(p for p in torri if p["nome"] == "Torre I")
    assert t1["contenitore"]["nome"] == "Valheim" and t1["titolare"]["nome"] == "Valheim"
    assert [(m["nome"], m["valore"]) for m in t1["misure"]] == [("Produzione giornaliera", 0)]
    # la torre è legata al suo seggio, che la amministra; chi lo elegge è il gruppo della torre (D300)
    seggio = regno(client, master, "valheim")["seggi"][0]
    assert t1["amministratore"] == {"tipo": "seggio", "id": seggio["id"],
                                    "nome": "Arcialchimista della torre I (Valheim)"}
    g = _ok(client.post("/api/gruppi", json={"nome": "La torre I", "membri": [{"tipo": "npc", "id": npc()}]},
                        headers=master), 201)
    gid = max(x["id"] for x in g["gruppi"])
    _ok(client.put(f"{R}/seggi/{seggio['id']}/elettori", json=[{"tipo": "gruppo", "id": gid}], headers=master))
    assert {e["tipo"] for e in _ok(client.get(f"{R}/seggi/{seggio['id']}/successione",
                                              headers=master))["elettori"]} == {"npc"}
    # ciò che produce al giorno sale al dominio di Valheim
    gior = pezzo(client, master, "misura", "Produzione giornaliera")
    _ok(client.patch(f"{R}/possedimenti/{t1['id']}", json={"misure": {str(gior): 12}}, headers=master))
    assert stat(_ok(client.get(f"{R}/dominio?tipo=regno&id={val}", headers=master)), "Produzione giornaliera") == 12


def test_d310_la_missione_di_un_regno_la_conoscono_i_cittadini_e_la_incassa_chi_la_chiude(client, master, p1, p2):
    from app import missioni as MS
    from app.models import MissionePartecipazione
    from test_missioni import M, crea, finale, part
    from test_missioni import apri as apri_missione
    from test_missioni import chiudi as chiudi_missione
    q = id_regno("qadesh")
    _ok(client.patch(f"/api/characters/{ERIC}", json={"cittadinanza_id": q}, headers=master))
    _ok(client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": id_regno("valeria")}, headers=master))
    m = crea(client, master, titolo="La carovana dell'imperatrice")
    finale(client, master, missione_id=m["id"], titolo="Arrivata")
    d = apri_missione(client, master, m["id"], tipo="regno", tid=q)
    pid = d["partecipazione_id"]
    assert part(d, pid)["titolare"] == {"tipo": "regno", "id": q, "nome": "Qadesh", "presente": True}
    # la conoscono i cittadini (D298): Eric sì, Kelvin no
    titoli = lambda h: [x["titolo"] for x in _ok(client.get(M, headers=h))["missioni"]]  # noqa: E731
    assert "La carovana dell'imperatrice" in titoli(p2) and "La carovana dell'imperatrice" not in titoli(p1)
    with SessionLocal() as db:
        membri = {x.id for x in MS.membri_del_titolare(db, db.get(MissionePartecipazione, pid))}
        assert ERIC in membri and KELVIN not in membri
    # incassa chi la chiude: il Master lo indica, e riceve ogni ricompensa
    corona = regno(client, master, "valeria")["moneta"]["id"]
    fid = part(d, pid)["finali"][0]["id"]
    assert "chi la chiude" in chiudi_missione(client, master, pid, fid, atteso=422)["detail"]
    r = chiudi_missione(client, master, pid, fid, chiude_pg_id=ERIC, ricompense=[
        {"voce_id": corona, "quantita": 2, "per_ciascuno": True}, {"voce_id": corona, "per_ciascuno": False}])
    res = part(r, pid)["resoconto"]
    assert res["incassano"] == [{"tipo": "pg", "id": ERIC, "nome": "Eric"}] and res["chiusa_da"]["id"] == ERIC
    assert [(c["a"]["id"], c["consegnata"]) for c in res["consegne"]] == [(ERIC, True), (ERIC, True)]
    # chi la chiude si indica solo per la missione di un regno
    m2 = crea(client, master, titolo="Una missione di Kelvin")
    finale(client, master, missione_id=m2["id"], titolo="Fatta")
    d2 = apri_missione(client, master, m2["id"])
    p2id = d2["partecipazione_id"]
    chiudi_missione(client, master, p2id, part(d2, p2id)["finali"][0]["id"], chiude_pg_id=KELVIN, atteso=422)


def test_d274_d310_chi_siede_in_un_seggio_estende_la_missione_al_regno(client, master, p1, p2):
    from test_missioni import M, crea, dettaglio, finale, part
    from test_missioni import apri as apri_missione
    v = id_regno("valeria")
    m = crea(client, master, titolo="Il drago del nord")
    finale(client, master, missione_id=m["id"], titolo="Abbattuto")
    d = apri_missione(client, master, m["id"])  # di Kelvin
    pk = d["partecipazione_id"]
    # Kelvin non siede in un seggio di Valeria: non ha la facoltà
    _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_regno_id": v}, headers=p1), 409)
    _ok(client.post(f"{R}/seggi/{_re(client, master)['id']}/insedia", json={"occupante": {"tipo": "pg", "id": KELVIN}},
                    headers=master))
    assert [x["nome"] for x in _ok(client.get(f"{M}/destinatari", headers=p1))["regni"]] == ["Valeria"]
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_regno_id": v},
                          headers=p1), 201)
    assert off["a"] == {"tipo": "regno", "id": v, "nome": "Valeria", "presente": True}
    # la decide chi siede nei seggi del regno: Eric no
    _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p2), 404)
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p1))["nata_id"]
    assert part(dettaglio(client, master, m["id"]), nata)["titolare"]["tipo"] == "regno"


def test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona(client, master):
    fro, lib, bou = (regno(client, master, k) for k in ("frostland", "libertaria", "boudicca"))
    assert fro["baratto"] and fro["moneta"] is None and fro["moneta_definita"]
    # non definita = la corona di Valeria (D311)
    corona = regno(client, master, "valeria")["moneta"]
    assert not lib["baratto"] and not lib["moneta_definita"] and lib["moneta"] == corona
    assert bou["moneta"] == corona and bou["moneta_definita"]
    for k in ("eldermoor", "raijin", "traysimos"):
        assert not regno(client, master, k)["moneta_definita"]
    # D312: Mysteria usa la corona; la «Corona di Mysteria» non esiste
    mys = regno(client, master, "mysteria")
    assert mys["moneta"] == corona and mys["moneta_definita"] and mys["cambi"] == []
    with SessionLocal() as db:
        assert db.scalar(select(Voce).where(Voce.nome == "Corona di Mysteria")) is None
    # D313: l'aurum vale 1,1 corone
    assert [(c["moneta"], c["in_moneta"], c["tasso"]) for c in regno(client, master, "valheim")["cambi"]] == [
        ("Aurum", "Corona", 1.1)]
    # il baratto è una scelta: sceglierlo toglie la moneta, sceglierne una toglie il baratto; insieme è un 422
    x = _ok(client.patch(f"{R}/{lib['id']}", json={"baratto": True}, headers=master))
    assert x["baratto"] and x["moneta"] is None
    x = _ok(client.patch(f"{R}/{lib['id']}", json={"moneta_id": corona["id"]}, headers=master))
    assert not x["baratto"] and x["moneta"] == corona and x["moneta_definita"]
    assert client.patch(f"{R}/{lib['id']}", json={"moneta_id": corona["id"], "baratto": True},
                        headers=master).status_code == 422


def test_d314_un_regno_ha_piu_culti_e_il_maggioritario_ha_la_quota_piu_alta(client, master, p1):
    v = regno(client, master, "valeria")
    luxor = v["culti"][0]["dio_id"]
    assert v["culti"] == [{"dio_id": luxor, "nome": "Luxor", "quota": 100}] and v["culto"]["nome"] == "Luxor"
    solaria = regno(client, master, "qadesh")["culti"][0]["dio_id"]
    v = _ok(client.put(f"{R}/{v['id']}/culti", json=[{"dio_id": luxor, "quota": 40}, {"dio_id": solaria, "quota": 60}],
                       headers=master))
    assert [c["nome"] for c in v["culti"]] == ["Solaria", "Luxor"] and v["culto"]["nome"] == "Solaria"
    assert _ok(client.get(f"{R}/pubblici/{v['id']}", headers=p1))["culto"]["nome"] == "Solaria"
    # alla pari nessuno è maggioritario
    v = _ok(client.put(f"{R}/{v['id']}/culti", json=[{"dio_id": luxor, "quota": 50}, {"dio_id": solaria, "quota": 50}],
                       headers=master))
    assert v["culto"] is None
    assert client.put(f"{R}/{v['id']}/culti", json=[{"dio_id": luxor, "quota": 60}, {"dio_id": solaria, "quota": 60}],
                      headers=master).status_code == 422
    # il culto unico di prima non si scrive più
    assert client.patch(f"{R}/{v['id']}", json={"culto_id": luxor}, headers=master).status_code == 422


def test_d315_l_anno_di_gioco_ha_360_giorni(client, master):
    from app import mech, rules
    assert mech.CD_SECONDI["anni"] == 360 * 86400 == ANNO
    assert rules.durata_circa(360 * 86400) == "1 anno" and rules.durata_circa(361 * 86400) == "2 anni"
    assert regno(client, master, "valheim")["seggi"][0]["mandato_s"] == 7 * 360 * 86400


def test_d316_senza_titolare_e_terra_di_nessuno_anche_dentro_un_possedimento_tenuto(client, master):
    v = id_regno("valeria")
    lum = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "Lumengarde")
    ab = pezzo(client, master, "misura", "Abitanti")
    prima = stat(_ok(client.get(f"{R}/dominio?tipo=regno&id={v}", headers=master)), "Abitanti")
    q = _ok(client.post(f"{R}/possedimenti", json={
        "nome": "Bassifondi", "tipo_id": pezzo(client, master, "tipo_possedimento", "Quartiere"),
        "contenitore_id": lum["id"], "misure": {str(ab): 5000}}, headers=master), 201)
    assert q["terra_di_nessuno"] and q["titolare"] is None
    assert stat(_ok(client.get(f"{R}/dominio?tipo=regno&id={v}", headers=master)), "Abitanti") == prima


def test_d317_d318_i_seggi_di_mysteria_sono_delle_casate_e_restano_vuoti(client, master):
    mys = regno(client, master, "mysteria")
    seggi = mys["seggi"]
    assert [s["nome"] for s in seggi] == [
        "Casata Nocturn", "Casata Argentum", "Casata Carmesinus", "Casata Viridian", "Casata Nix", "Casata Electrum",
        "Casata Obsidian", "Casata da nominare I", "Casata da nominare II", "Casata da nominare III",
        "Casata da nominare IV"]
    assert "spionaggio" in seggi[0]["descrizione"]
    assert all(s["titolo"]["nome"] == "Capofamiglia di Mysteria" for s in seggi)
    assert "Aureus" in mys["descrizione"]  # in esilio: nessun seggio
    # D318: il seme non insedia nessuno
    assert all(s["occupante"] is None for r in _ok(client.get(R, headers=master)) for s in r["seggi"])


# ---------------------------------------------------------------- la revisione 0068

@pytest.mark.revisione
def test_revisione_0068_converte_il_seme_di_prima_e_torna_indietro(client, master, caplog):
    import sqlalchemy as sa
    from test_missioni import crea, finale
    from test_missioni import apri as apri_missione
    v = regno(client, master, "valeria")
    luxor, solaria = v["culti"][0]["dio_id"], regno(client, master, "qadesh")["culti"][0]["dio_id"]
    _ok(client.put(f"{R}/{v['id']}/culti", json=[{"dio_id": luxor, "quota": 60}, {"dio_id": solaria, "quota": 30}],
                   headers=master))
    m = crea(client, master, titolo="Del regno")
    finale(client, master, missione_id=m["id"], titolo="F")
    pid = apri_missione(client, master, m["id"], tipo="regno", tid=v["id"])["partecipazione_id"]
    il_npc = npc()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0067")
    assert "culti non maggioritari" in caplog.text and "partecipazioni di un regno" in caplog.text
    md = sa.MetaData()
    mys, val = id_regno("mysteria"), id_regno("valheim")
    with engine.begin() as conn:
        reg, seg, voce, ogg, camb, poss, pm, part_ = (sa.Table(t, md, autoload_with=conn) for t in (
            "regno", "seggio", "voce", "oggetto", "regno_cambio", "possedimento", "possedimento_misura",
            "missione_partecipazione"))
        assert conn.scalar(sa.select(reg.c.culto_id).where(reg.c.voce_id == v["id"])) == luxor  # il maggioritario
        assert conn.scalar(sa.select(part_.c.stato).where(part_.c.id == pid)) == "chiusa"
        # il seme di prima: Mysteria con la sua corona e dodici capofamiglia, gli anni da 365 giorni, nessuna torre
        corona = conn.scalar(sa.select(reg.c.moneta_id).where(reg.c.voce_id == v["id"]))
        cdm = conn.execute(voce.insert().values(tipo="oggetto", sottotipo="", nome="Corona di Mysteria",
                                                nome_norm="corona di mysteria", stato="definita", created_at="",
                                                updated_at="", version=1)).inserted_primary_key[0]
        conn.execute(ogg.insert().values(voce_id=cdm, valore=2.3, impilabile=True))
        conn.execute(sa.update(reg).where(reg.c.voce_id == mys).values(moneta_id=cdm))
        conn.execute(camb.insert().values(regno_id=mys, moneta_id=cdm, in_moneta_id=corona, tasso=2.3))
        ids = conn.execute(sa.select(seg.c.id).where(seg.c.regno_id == mys).order_by(seg.c.ordine)).scalars().all()
        primo = conn.execute(sa.select(seg).where(seg.c.id == ids[0])).first()
        romani = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")
        for s, r in zip(ids, romani):
            conn.execute(sa.update(seg).where(seg.c.id == s).values(nome=f"Capofamiglia {r}", descrizione=""))
        conn.execute(seg.insert().values(regno_id=mys, nome="Capofamiglia XII", descrizione="",
                                         titolo_id=primo.titolo_id, legge_id=primo.legge_id, ordine=12))
        # il Master ha già messo qualcuno nel quinto: quel seggio resta com'è
        conn.execute(sa.update(seg).where(seg.c.id == ids[4]).values(npc_id=il_npc))
        conn.execute(sa.update(seg).where(seg.c.regno_id == val).values(mandato_s=7 * 365 * 86400))
        torri = sa.select(poss.c.id).where(poss.c.regno_id == val, poss.c.nome.like("Torre %"))
        conn.execute(sa.delete(pm).where(pm.c.possedimento_id.in_(torri)))
        conn.execute(sa.delete(poss).where(poss.c.id.in_(torri)))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0067"
    assert verifica(engine) == []
    mys_ = regno(client, master, "mysteria")
    assert mys_["moneta"]["nome"] == "Corona" and mys_["cambi"] == []
    assert [s["nome"] for s in mys_["seggi"]] == ["Casata Nocturn", "Casata Argentum", "Casata Carmesinus",
                                                   "Casata Viridian", "Capofamiglia V", "Casata Electrum",
                                                   "Casata Obsidian", "Casata da nominare I", "Casata da nominare II",
                                                   "Casata da nominare III", "Casata da nominare IV"]
    with SessionLocal() as db:
        assert db.scalar(select(Voce.stato).where(Voce.nome == "Corona di Mysteria")) == "archiviata"
    assert all(s["mandato_s"] == 7 * 360 * 86400 for s in regno(client, master, "valheim")["seggi"])
    assert len([p for p in _ok(client.get(f"{R}/possedimenti?tipo=regno&id={val}", headers=master))
                if p["tipo"]["nome"] == "Torre"]) == 7
    assert regno(client, master, "frostland")["baratto"] and not regno(client, master, "libertaria")["moneta_definita"]
    assert regno(client, master, "valeria")["culti"] == [{"dio_id": luxor, "nome": "Luxor", "quota": 100}]
    with SessionLocal() as db:  # il mondo non si semina due volte
        quanti = db.scalar(select(func.count()).select_from(Regno)), db.scalar(select(func.count()).select_from(Possedimento))
        mondo.semina(db)
        assert quanti == (db.scalar(select(func.count()).select_from(Regno)),
                          db.scalar(select(func.count()).select_from(Possedimento)))


# ---------------------------------------------------------------- D319–D323 (revisione 0069)

def test_d319_due_culti_alla_pari_nessun_maggioritario(client, master, p1):
    v = regno(client, master, "valeria")
    luxor, solaria = v["culti"][0]["dio_id"], regno(client, master, "qadesh")["culti"][0]["dio_id"]
    v = _ok(client.put(f"{R}/{v['id']}/culti", json=[{"dio_id": luxor, "quota": 45}, {"dio_id": solaria, "quota": 45}],
                       headers=master))
    assert v["culto"] is None and len(v["culti"]) == 2
    assert _ok(client.get(f"{R}/pubblici/{v['id']}", headers=p1))["culto"] is None
    with SessionLocal() as db:
        assert RG.per_generatore(db)["valeria"]["culto"] is None
    # un punto in più e il maggioritario c'è
    v = _ok(client.put(f"{R}/{v['id']}/culti", json=[{"dio_id": luxor, "quota": 46}, {"dio_id": solaria, "quota": 45}],
                       headers=master))
    assert v["culto"]["nome"] == "Luxor"


def test_d320_cio_che_concede_la_missione_di_un_regno_va_a_chi_la_fa_non_ai_cittadini(client, master):
    from app import missioni as MS
    from test_missioni import M, crea, dettaglio, finale, part
    from test_missioni import apri as apri_missione
    from test_missioni import chiudi as chiudi_missione
    from test_missioni_1c import _bonus_vit, _vit
    q = id_regno("qadesh")
    _ok(client.patch(f"/api/characters/{ERIC}", json={"cittadinanza_id": q}, headers=master))
    _ok(client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": id_regno("valeria")}, headers=master))
    m = crea(client, master, titolo="La via delle spezie")
    finale(client, master, missione_id=m["id"], titolo="Arrivata")
    _ok(client.put(f"{M}/{m['id']}/concessioni", json=_bonus_vit(), headers=master))
    vk, ve = _vit(client, master, KELVIN), _vit(client, master, ERIC)
    pq = apri_missione(client, master, m["id"], tipo="regno", tid=q)["partecipazione_id"]
    # Eric è cittadino di Qadesh: la conosce, ma non la sta facendo, e non riceve nulla
    assert _vit(client, master, ERIC) == ve
    with SessionLocal() as db:
        assert MS._detentori(db, m["id"]) == [] and MS._detenute(db, db.get(Character, ERIC)) == []
    # Kelvin, straniero, la fa con una partecipazione sua: riceve ciò che la missione concede
    pk = apri_missione(client, master, m["id"])["partecipazione_id"]
    assert _vit(client, master, KELVIN) == vk + 7 and _vit(client, master, ERIC) == ve
    # anche ciò che concede la sola partecipazione del regno (D273) va a chi la fa
    _ok(client.put(f"{M}/partecipazioni/{pq}/concessioni", json=_bonus_vit(3, "Favore di Qadesh"), headers=master))
    assert _vit(client, master, KELVIN) == vk + 10 and _vit(client, master, ERIC) == ve
    # chi smette di farla smette di riceverlo
    chiudi_missione(client, master, pk, part(dettaglio(client, master, m["id"]), pk)["finali"][0]["id"])
    assert _vit(client, master, KELVIN) == vk
    # Eric la prende anche lui: ora la fa, e riceve
    apri_missione(client, master, m["id"], tid=ERIC)
    assert _vit(client, master, ERIC) == ve + 10
    # chiusa quella del regno, resta ciò che concede la missione
    chiudi_missione(client, master, pq, part(dettaglio(client, master, m["id"]), pq)["finali"][0]["id"],
                    chiude_pg_id=ERIC)
    assert _vit(client, master, ERIC) == ve + 7


def test_d321_la_missione_di_un_regno_la_chiude_e_la_incassa_anche_uno_straniero(client, master):
    from test_missioni import crea, finale, part
    from test_missioni import apri as apri_missione
    from test_missioni import chiudi as chiudi_missione
    _ok(client.patch(f"/api/characters/{KELVIN}", json={"cittadinanza_id": id_regno("valeria")}, headers=master))
    m = crea(client, master, titolo="La taglia sul predone")
    finale(client, master, missione_id=m["id"], titolo="La testa")
    d = apri_missione(client, master, m["id"], tipo="regno", tid=id_regno("qadesh"))
    pid = d["partecipazione_id"]
    corona = regno(client, master, "valeria")["moneta"]["id"]
    r = chiudi_missione(client, master, pid, part(d, pid)["finali"][0]["id"], chiude_pg_id=KELVIN,
                        ricompense=[{"voce_id": corona, "quantita": 5, "per_ciascuno": False}])
    res = part(r, pid)["resoconto"]
    assert res["chiusa_da"] == {"tipo": "pg", "id": KELVIN, "nome": "Kelvin"}
    assert res["incassano"] == [{"tipo": "pg", "id": KELVIN, "nome": "Kelvin"}]
    assert [(c["a"]["id"], c["consegnata"]) for c in res["consegne"]] == [(KELVIN, True)]


def test_d322_estendere_una_missione_al_regno_e_una_facolta_del_seggio(client, master, p1):
    from test_missioni import M, crea, finale
    from test_missioni import apri as apri_missione
    v = id_regno("valeria")
    # i seggi del seme la hanno: i regnanti e i consigli che governano
    assert _re(client, master)["facolta"] == [RG.ESTENDE_MISSIONI]
    assert all(s["facolta"] == [RG.ESTENDE_MISSIONI] for k in ("mysteria", "valheim", "traysimos", "qadesh")
               for s in regno(client, master, k)["seggi"])
    assert [f["codice"] for f in _ok(client.get(f"{R}/pezzi", headers=master))["facolta"]] == [RG.ESTENDE_MISSIONI]
    # un seggio nuovo non la ha: un funzionario siede, ma non estende
    ciambellano = _ok(client.post(f"{R}/{v}/seggi", json={"nome": "Ciambellano"}, headers=master), 201)
    assert ciambellano["facolta"] == []
    _ok(client.post(f"{R}/seggi/{ciambellano['id']}/insedia", json={"occupante": {"tipo": "pg", "id": KELVIN}},
                    headers=master))
    m = crea(client, master, titolo="Le mura di Lumengarde")
    finale(client, master, missione_id=m["id"], titolo="Riparate")
    pk = apri_missione(client, master, m["id"])["partecipazione_id"]
    assert "facoltà" in _ok(client.post(f"{M}/partecipazioni/{pk}/condividi",
                                        json={"da_pg_id": KELVIN, "a_regno_id": v}, headers=p1), 409)["detail"]
    assert _ok(client.get(f"{M}/destinatari", headers=p1))["regni"] == []
    # il Master gliela dà: è un dato del seggio (una facoltà che il programma non conosce è un 422)
    assert client.patch(f"{R}/seggi/{ciambellano['id']}", json={"facolta": ["dichiara_guerra"]},
                        headers=master).status_code == 422
    s = _ok(client.patch(f"{R}/seggi/{ciambellano['id']}", json={"facolta": [RG.ESTENDE_MISSIONI]}, headers=master))
    assert s["seggio"]["facolta"] == [RG.ESTENDE_MISSIONI]
    with SessionLocal() as db:
        assert [a["facolta"] for a in RG.autorita(db, db.get(Character, KELVIN))] == [[RG.ESTENDE_MISSIONI]]
    assert [x["nome"] for x in _ok(client.get(f"{M}/destinatari", headers=p1))["regni"]] == ["Valeria"]
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_regno_id": v},
                          headers=p1), 201)
    # tolta la facoltà, chi siede non decide più l'offerta
    _ok(client.patch(f"{R}/seggi/{ciambellano['id']}", json={"facolta": []}, headers=master))
    _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p1), 404)


def test_d323_la_moneta_di_conto_e_una_scelta_della_campagna_e_cambiarla_riscala(client, master):
    C = "/api/catalogo/moneta-di-conto"
    x = _ok(client.get(C, headers=master))
    assert x["moneta"]["nome"] == "Corona" and x["moneta"]["valore"] == 1 and x["categoria"]["nome"] == "Valori"
    corona = x["moneta"]["id"]
    monete = ("Corona", "Scellino", "Solare", "Aurum", "Perla di corrente", "Tael")
    with SessionLocal() as db:
        ids = {v.nome: v.id for v in db.scalars(select(Voce).where(Voce.tipo == "oggetto"))}
    # una moneta non definita (D311) vale la moneta di conto
    assert regno(client, master, "libertaria")["moneta"]["id"] == corona
    # deve essere una moneta (della categoria delle monete) e avere un valore
    non_moneta = next(i for n, i in ids.items() if n not in monete)
    assert "non è una moneta" in _ok(client.put(C, json={"moneta_id": non_moneta}, headers=master), 422)["detail"]
    _ok(client.put(C, json={"moneta_id": ids["Tael"]}, headers=master), 422)
    _ok(client.put(C, json={"moneta_id": 999999}, headers=master), 404)

    def valori() -> dict:
        return {o["nome"]: o["valore"] for o in _ok(client.get("/api/catalogo/oggetti", headers=master))["oggetti"]}

    def cambi(k: str) -> list:
        return [(c["moneta"], c["in_moneta"], round(c["tasso"], 6)) for c in regno(client, master, k)["cambi"]]
    prima = valori()
    # Valheim conquista il continente: l'aurum (1,1 corone) diventa la moneta di conto, e tutto si riscala
    x = _ok(client.put(C, json={"moneta_id": ids["Aurum"]}, headers=master))
    assert x["moneta"] == {"id": ids["Aurum"], "nome": "Aurum", "valore": 1} and x["note"]
    dopo = valori()
    assert abs(dopo["Corona"] - 1 / 1.1) < 1e-9 and abs(dopo["Scellino"] - 0.05 / 1.1) < 1e-9
    assert abs(dopo["Solare"] - 1 / 1.1) < 1e-9 and dopo["Tael"] is None
    assert cambi("valheim") == [("Corona", "Aurum", round(1 / 1.1, 6))]
    assert cambi("qadesh") == [("Solare", "Aurum", round(1 / 1.1, 6))]
    assert regno(client, master, "libertaria")["moneta"]["nome"] == "Aurum"
    # tornando alla corona, valori e cambi sono quelli di prima
    _ok(client.put(C, json={"moneta_id": corona}, headers=master))
    assert all(abs((v or 0) - (prima[n] or 0)) < 1e-9 for n, v in valori().items())
    assert cambi("valheim") == [("Aurum", "Corona", 1.1)] and cambi("qadesh") == [("Solare", "Corona", 1.0)]


def test_d324_in_un_consiglio_ogni_seggio_estende_da_solo(client, master):
    """D324 (conferma di D322): i membri di un consiglio sono seggi con la facoltà, ciascuno la esercita da solo."""
    for chiave in ("mysteria", "valheim", "traysimos"):
        seggi = regno(client, master, chiave)["seggi"]
        assert seggi and all(s["facolta"] == [RG.ESTENDE_MISSIONI] for s in seggi)


def test_d325_una_valuta_e_un_oggetto_della_categoria_valori_o_di_una_sua_sotto_categoria(client, master):
    C = "/api/catalogo/moneta-di-conto"
    assert _ok(client.get(C, headers=master))["categoria"]["nome"] == "Valori"
    dati = _ok(client.get("/api/catalogo/oggetti", headers=master))
    cat = {c["nome"]: c["id"] for c in dati["categorie"]}
    ids = {o["nome"]: o["id"] for o in dati["oggetti"]}
    # il seme sta tutto sotto Valori (Monete è una sua sotto categoria)
    for n in ("Corona", "Scellino", "Solare", "Aurum", "Perla di corrente", "Tael"):
        assert ids[n]
    nuovo = lambda nome, c: _ok(client.post("/api/catalogo/oggetti", json={"nome": nome, "categorie": [c]},
                                            headers=master), 201)["id"]
    lingotto = nuovo("Lingotto d'oro", cat["Lingotti monetari"])  # un prezioso: sotto Valori, non fra le Monete
    spada = nuovo("Spada da prova", cat["Armi a una mano"])
    # D327: i menu propongono solo le valute (Valori e sotto), il prezioso sì, la spada no
    valute = {x["id"] for x in _ok(client.get(C, headers=master))["valute"]}
    assert {lingotto, ids["Corona"], ids["Tael"]} <= valute and spada not in valute
    v = id_regno("libertaria")
    _ok(client.patch(f"{R}/{v}", json={"moneta_id": lingotto}, headers=master))  # una valuta qualunque di Valori
    msg = _ok(client.patch(f"{R}/{v}", json={"moneta_id": spada}, headers=master), 422)["detail"]
    assert "non è una valuta" in msg and "Valori" in msg
    corona = ids["Corona"]
    _ok(client.put(f"{R}/{v}/mercato", json={"cambi": [{"moneta_id": lingotto, "in_moneta_id": corona,
                                                         "tasso": 3}]}, headers=master))
    for cambio in ({"moneta_id": spada, "in_moneta_id": corona, "tasso": 1},
                   {"moneta_id": corona, "in_moneta_id": spada, "tasso": 1}):
        assert "non è una valuta" in _ok(client.put(f"{R}/{v}/mercato", json={"cambi": [cambio]}, headers=master),
                                         422)["detail"]
    # anche la moneta di conto è una valuta
    assert "non è una moneta" in _ok(client.put(C, json={"moneta_id": spada}, headers=master), 422)["detail"]


def test_d326_la_moneta_di_conto_vale_sempre_uno_e_non_si_scrive_a_mano(client, master):
    C = "/api/catalogo/moneta-di-conto"
    corona = _ok(client.get(C, headers=master))["moneta"]["id"]
    ogg = lambda i: f"/api/catalogo/oggetti/{i}"
    msg = _ok(client.patch(ogg(corona), json={"valore": 2}, headers=master), 422)["detail"]
    assert "È la moneta di conto: vale sempre 1" in msg and "cambia la moneta di conto" in msg
    _ok(client.patch(ogg(corona), json={"valore": 1}, headers=master))  # riscrivere 1 non cambia nulla
    # le altre valute tengono il loro tasso, modificabile
    scellino = next(o["id"] for o in _ok(client.get("/api/catalogo/oggetti", headers=master))["oggetti"]
                    if o["nome"] == "Scellino")
    _ok(client.patch(ogg(scellino), json={"valore": 0.1}, headers=master))
    # cambiando la moneta di conto cambia l'unità: la nuova vale 1 e la vecchia torna libera
    _ok(client.put(C, json={"moneta_id": scellino}, headers=master))
    _ok(client.patch(ogg(corona), json={"valore": 10}, headers=master))
    assert "vale sempre 1" in _ok(client.patch(ogg(scellino), json={"valore": 5}, headers=master), 422)["detail"]


@pytest.mark.revisione
def test_revisione_0069_avanti_e_indietro(client, master, caplog):
    ciambellano = _ok(client.post(f"{R}/{id_regno('valeria')}/seggi",
                                  json={"nome": "Ciambellano", "facolta": [RG.ESTENDE_MISSIONI]}, headers=master), 201)
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0068")
    assert "facoltà di 1 seggi" in caplog.text
    with engine.connect() as conn:
        assert "facolta" not in {c["name"] for c in inspect(conn).get_columns("seggio")}
        assert "moneta_conto_id" not in {c["name"] for c in inspect(conn).get_columns("campaigns")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0068"
    assert verifica(engine) == []
    x = _ok(client.get("/api/catalogo/moneta-di-conto", headers=master))
    assert x["moneta"]["nome"] == "Corona" and x["categoria"]["nome"] == "Valori"
    seggi = {s["nome"]: s for s in regno(client, master, "valeria")["seggi"]}
    assert seggi["Re"]["facolta"] == [RG.ESTENDE_MISSIONI]
    assert seggi[ciambellano["nome"]]["facolta"] == []  # un seggio del Master non la riceve
    with engine.begin() as conn:  # idempotente: una seconda volta non cambia nulla
        assert revisione("0069").semina_facolta(conn) == 0
