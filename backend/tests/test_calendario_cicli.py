"""D385 (studio del calendario, passo 5, C9; revisione 0089): i cicli e gli eventi che concedono. Un ciclo è un evento
che ricorre e dura; mentre dura concede (status, abilità, sempre vincolate) a chi dice il suo proprietario: del mondo
tutti i PG e i PNG, di un'organizzazione i membri, di un PG lui. Segue l'orologio nei due versi."""
from sqlalchemy import select

from app import concessioni as CN
from app import eventi as EV
from app.db import SessionLocal
from app.models import Character, Innesco, Npc, Statistica, Voce
from conftest import id_gruppo

I = "/api/inneschi"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269)
KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _orologio(client, master, a):
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def _scheda(client, master, i):
    return client.get(f"/api/characters/{i}", headers=master).json()


def _status_di(tipo, i) -> set[int]:
    with SessionLocal() as db:
        p = db.get(Character if tipo == "pg" else Npc, i)
        return {s["status_id"] for s in CN.status_vincolati(db, p)}


def _uno_status() -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "status").order_by(Voce.id))


def _evento(client, master, **kw):
    corpo = {"azione": "evento", "proprietario": {"tipo": "mondo"}, "testo": "Luna piena", **kw}
    return _ok(client.post(I, json=corpo, headers=master), 201)


def test_dura_a_le_ricorrenze():
    e = Innesco(azione="evento", prossima_ora=100, ogni_s=50, durata_s=10, attivo=True, avvisa=False)
    assert [EV.dura_a(e, t) for t in (99, 100, 109, 110, 150, 159, 160, 55)] == [False, True, True, False, True, True,
                                                                                False, False]
    e.avvisa = True  # registrato, la volta prima dura ancora
    assert EV.dura_a(e, 55) and not EV.dura_a(e, 5)
    e.attivo = False
    assert not EV.dura_a(e, 150)
    uno = Innesco(azione="evento", prossima_ora=100, ogni_s=None, durata_s=10, attivo=False, avvisa=True)
    assert EV.dura_a(uno, 105)  # registrato e fermo, la sua volta dura
    uno.avvisa = False
    assert not EV.dura_a(uno, 105)  # fermato dal Master
    assert not EV.dura_a(Innesco(azione="evento", prossima_ora=100, durata_s=None, attivo=True, avvisa=False), 100)


def test_un_ciclo_del_mondo_concede_uno_status_mentre_dura_nei_due_versi(client, master):
    st = _uno_status()
    with SessionLocal() as db:
        npc = db.scalar(select(Npc.id).order_by(Npc.id))
    # la luna piena: ogni 29 giorni dal giorno 101, dura una notte (10 ore)
    luna = _evento(client, master, prossima_ora=T0 + GIORNO, ogni_s=29 * GIORNO, durata_s=10 * 3600)
    r = _ok(client.put(f"{I}/{luna['id']}/concessioni", json={"concessioni": [{"oggetto_id": st}]}, headers=master))
    [c] = r["innesco"]["concessioni"]
    assert c["vincolata"] is True and r["innesco"]["dura"] is False
    assert st not in _status_di("pg", KELVIN)
    _orologio(client, master, T0 + GIORNO + 3600)  # è notte di luna piena
    assert st in _status_di("pg", KELVIN) and st in _status_di("npc", npc)
    _orologio(client, master, T0 + GIORNO + 11 * 3600)  # è passata
    assert st not in _status_di("pg", KELVIN)
    _orologio(client, master, T0 + 30 * GIORNO + 5 * 3600)  # la luna dopo
    assert st in _status_di("pg", KELVIN)
    _orologio(client, master, T0)  # indietro: non è ancora cominciata
    assert st not in _status_di("pg", KELVIN)
    # una concessione che si consegna è rifiutata: un evento concede solo mentre dura
    _ok(client.put(f"{I}/{luna['id']}/concessioni", json={"concessioni": [{"oggetto_id": st, "vincolata": False}]},
                   headers=master), 422)
    # solo un evento concede
    altro = _ok(client.post(I, json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": KELVIN}, "tra_s": 10},
                            headers=master), 201)
    _ok(client.put(f"{I}/{altro['id']}/concessioni", json={"concessioni": [{"oggetto_id": st}]}, headers=master), 422)


def test_le_abilita_concesse_seguono_l_orologio_il_cambio_e_la_rimozione(client, master):
    with SessionLocal() as db:
        vit = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "VIT"))
    prima = _scheda(client, master, KELVIN)["totals"]["VIT"]
    # la stagione magica: dal giorno 102, dura 5 giorni
    ev = _evento(client, master, testo="Stagione magica", prossima_ora=T0 + 2 * GIORNO, durata_s=5 * GIORNO)
    r = _ok(client.put(f"{I}/{ev['id']}/concessioni", json={"bonus": [{"nome": "Marea arcana", "modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": vit, "tipo": "somma", "valore": 4}]}]}, headers=master))
    passiva = r["innesco"]["concessioni"][0]["oggetto_id"]
    assert _scheda(client, master, KELVIN)["totals"]["VIT"] == prima
    _orologio(client, master, T0 + 3 * GIORNO)
    k = _scheda(client, master, KELVIN)
    assert k["totals"]["VIT"] == prima + 4
    [ab] = [a for a in k["abilita"] if a["abilita_id"] == passiva]
    assert ab["concessa_da"]["fonte_tipo"] == "evento" and ab["concessa_da"]["fonte"] == "Stagione magica"
    _orologio(client, master, T0 + 8 * GIORNO)  # finita: la passiva se ne va
    k = _scheda(client, master, KELVIN)
    assert k["totals"]["VIT"] == prima and not [a for a in k["abilita"] if a["abilita_id"] == passiva]
    _orologio(client, master, T0 + 4 * GIORNO)  # indietro, dentro: torna
    assert _scheda(client, master, KELVIN)["totals"]["VIT"] == prima + 4
    # il Master la sposta più avanti: smette adesso
    _ok(client.patch(f"{I}/{ev['id']}", json={"prossima_ora": T0 + 20 * GIORNO}, headers=master))
    assert _scheda(client, master, KELVIN)["totals"]["VIT"] == prima
    _ok(client.patch(f"{I}/{ev['id']}", json={"prossima_ora": T0 + 3 * GIORNO}, headers=master))
    assert _scheda(client, master, KELVIN)["totals"]["VIT"] == prima + 4
    # la toglie: se ne va
    assert client.delete(f"{I}/{ev['id']}", headers=master).status_code == 204
    k = _scheda(client, master, KELVIN)
    assert k["totals"]["VIT"] == prima and not [a for a in k["abilita"] if a["abilita_id"] == passiva]


def test_di_un_organizzazione_i_membri_di_un_pg_lui(client, master):
    st = _uno_status()
    gid = id_gruppo()
    gruppo = next(g for g in client.get("/api/gruppi", headers=master).json()["gruppi"] if g["id"] == gid)
    tutti = [{"tipo": x["tipo"], "id": x["id"]} for x in gruppo["membri"]]
    pgs = [x["id"] for x in tutti if x["tipo"] == "pg"]
    chi, altro = pgs[0], pgs[1]
    org = _evento(client, master, proprietario={"tipo": "organizzazione", "id": gid}, testo="Il raduno",
                  prossima_ora=T0, durata_s=GIORNO)
    _ok(client.put(f"{I}/{org['id']}/concessioni", json={"concessioni": [{"oggetto_id": st}]}, headers=master))
    assert st in _status_di("pg", chi) and st in _status_di("pg", altro)
    # chi esce lo perde, chi rientra lo riceve
    senza = [x for x in tutti if not (x["tipo"] == "pg" and x["id"] == chi)]
    _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": senza}, headers=master))
    assert st not in _status_di("pg", chi) and st in _status_di("pg", altro)
    # di un PG: solo lui
    suo = _evento(client, master, proprietario={"tipo": "pg", "id": chi}, testo="La sua festa", prossima_ora=T0,
                  durata_s=GIORNO)
    _ok(client.put(f"{I}/{suo['id']}/concessioni", json={"concessioni": [{"oggetto_id": st}]}, headers=master))
    assert st in _status_di("pg", chi)
    assert client.delete(f"{I}/{org['id']}", headers=master).status_code == 204
    assert st not in _status_di("pg", altro) and st in _status_di("pg", chi)
    _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": tutti}, headers=master))
