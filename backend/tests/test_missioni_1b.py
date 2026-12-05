"""Le missioni, passo 1b (D256–D267, revisione 0061; scelte tecniche 3882–3949).
- D256: il fallimento non consuma la missione; lo stesso titolare conta anche le fallite.
- D257: spuntata l'ultima condizione il finale è «pronto»; chiude il Master.
- D258: il conteggio pieno spunta l'obiettivo; il Master toglie la spunta.
- D259: la missione successiva è un avviso; il Master la apre (anche ritoccata) o la scarta.
- D260: un obiettivo nuovo del modello va solo alle partecipazioni nuove.
- D261: un orologio della campagna; lo muovono il Master, il riposo, il «Turno successivo», i round dello scontro; la
  fine turno sulla plancia di un PG no. Le scadenze sono un'ora di quell'orologio.
- D262: le ricompense vere con una voce del catalogo arrivano davvero; «una sola» al capogruppo.
- D263: le partecipazioni chiuse restano come storia; le aperte se ne vanno.
- D264 + D253: una missione è una fonte di concessioni fuori dal catalogo, finché è aperta.
- D265: il committente PG eliminato è l'avviso di oggi (contratto: la morte definitiva entrerà lì).
- D266: una missione si fa conoscere ai membri di un gruppo.
- D267: un giocatore condivide una missione con un altro, solo ciò che conosce.
- La revisione 0061: avanti e indietro, con il registro."""
import logging

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config
from app.db import SessionLocal, engine
from app.models import Character, Statistica, Voce
from app.tempo import ORA_DI_PARTENZA as T0
from conftest import id_gruppo, login
from migrations.runner import _config, prepara, verifica
from test_missioni import (ERIC, KELVIN, M, _ok, apri, avvisi, chiudi, crea, dettaglio, finale, obiettivo, part,
                           passa, spunta)


def _ora(client, master) -> int:
    return _ok(client.get("/api/tempo/orologio", headers=master))["ora_gioco"]


def _gruppo(client, master, gid=None) -> dict:
    gid = id_gruppo() if gid is None else gid
    return next(g for g in client.get("/api/gruppi", headers=master).json()["gruppi"] if g["id"] == gid)


def _voce(tipo: str, tranne=()) -> int:
    with SessionLocal() as db:
        return next(v.id for v in db.scalars(select(Voce).where(Voce.tipo == tipo).order_by(Voce.id))
                    if v.id not in tranne)


# ---------------------------------------------------------------- D256, D257

def test_d256_il_fallimento_non_consuma_la_missione(client, master):
    t = crea(client, master, titolo="Taglia sul lupo", max_chiusure=1, max_per_titolare=1)
    finale(client, master, missione_id=t["id"], titolo="Preso")
    finale(client, master, missione_id=t["id"], titolo="Fuggito", fallimento=True)
    pk = apri(client, master, t["id"])["partecipazione_id"]
    fuga = next(f["id"] for f in part(dettaglio(client, master, t["id"]), pk)["finali"] if f["fallimento"])
    chiudi(client, master, pk, fuga)
    assert dettaglio(client, master, t["id"])["chiusure"] == 0  # chi fallisce la lascia agli altri
    assert "massimo per lo stesso titolare" in apri(client, master, t["id"], atteso=409)["detail"]  # lui no
    pe = apri(client, master, t["id"], tid=ERIC)["partecipazione_id"]
    preso = next(f["id"] for f in part(dettaglio(client, master, t["id"]), pe)["finali"] if f["titolo"] == "Preso")
    chiudi(client, master, pe, preso)
    assert dettaglio(client, master, t["id"])["chiusure"] == 1
    apri(client, master, t["id"], tipo="gruppo", tid=id_gruppo(), atteso=409)


def test_d257_pronto_e_chiude_il_master(client, master):
    m = crea(client, master, titolo="Il ponte")
    o = obiettivo(client, master, missione_id=m["id"], testo="Ripara il ponte")["obiettivo_id"]
    finale(client, master, missione_id=m["id"], titolo="Riparato", condizioni=[o])
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    p = part(d, pid)
    spunta(client, master, p["obiettivi"][0]["id"])
    p = part(dettaglio(client, master, m["id"]), pid)
    assert p["finali"][0]["pronto"] is True and p["stato"] == "aperta"  # non chiude da sola
    assert part(chiudi(client, master, pid, p["finali"][0]["id"]), pid)["stato"] == "chiusa"


# ---------------------------------------------------------------- D258

def test_d258_il_conteggio_pieno_spunta_e_il_master_toglie(client, master):
    m = crea(client, master, titolo="Le pelli")
    obiettivo(client, master, missione_id=m["id"], testo="Già fatte", conteggio_totale=2, conteggio=2)
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    assert part(d, pid)["obiettivi"][0]["spuntato"] is True  # copiato pieno: fatto
    o = obiettivo(client, master, partecipazione_id=pid, testo="Pelli", conteggio_totale=3)["obiettivo_id"]
    vista = lambda: next(x for x in part(dettaglio(client, master, m["id"]), pid)["obiettivi"] if x["id"] == o)  # noqa: E731
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"conteggio": 2}, headers=master))
    assert vista()["spuntato"] is False
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"conteggio": 3}, headers=master))
    assert vista()["spuntato"] is True
    # il Master toglie la spunta: resta tolta finché il conteggio non torna a riempirsi
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"spuntato": False}, headers=master))
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"testo": "Pelli di lupo", "conteggio": 4}, headers=master))
    assert vista()["spuntato"] is False
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"conteggio": 3, "spuntato": False}, headers=master))
    assert vista()["spuntato"] is False  # la spunta mandata vince sul conteggio della stessa modifica
    # il conteggio sul modello non spunta nulla (il modello non si spunta)
    om = obiettivo(client, master, missione_id=m["id"], testo="Modello", conteggio_totale=1)["obiettivo_id"]
    r = _ok(client.patch(f"{M}/obiettivi/{om}", json={"conteggio": 1}, headers=master))
    assert next(x for x in r["obiettivi"] if x["id"] == om)["spuntato"] is False


# ---------------------------------------------------------------- D259

def test_d259_la_successiva_la_conferma_il_master(client, master):
    dopo = crea(client, master, titolo="Il ritorno")
    m = crea(client, master, titolo="L'andata")
    finale(client, master, missione_id=m["id"], titolo="Arrivati", apre_missione_id=dopo["id"])
    pid = apri(client, master, m["id"])["partecipazione_id"]
    pid2 = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    d = dettaglio(client, master, m["id"])
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"])
    chiudi(client, master, pid2, part(d, pid2)["finali"][0]["id"])
    assert r["successiva"]["id"] == dopo["id"] and dettaglio(client, master, dopo["id"])["partecipazioni"] == []
    av = [a for a in avvisi(client, master) if a["tipo"] == "missione_successiva"]
    assert {(a["partecipazione_id"], a["apre_missione_id"]) for a in av} == {(pid, dopo["id"]), (pid2, dopo["id"])}
    # il Master la ritocca e poi la apre: per lo stesso titolare, com'è adesso
    _ok(client.patch(f"{M}/{dopo['id']}", json={"titolo": "Il ritorno a casa"}, headers=master))
    r = _ok(client.post(f"{M}/partecipazioni/{pid}/successiva", json={"apri": True}, headers=master))
    nata = part(r, r["partecipazione_id"])
    assert r["titolo"] == "Il ritorno a casa" and nata["titolare"]["id"] == KELVIN
    assert part(dettaglio(client, master, m["id"]), pid)["successiva"] == "aperta"
    _ok(client.post(f"{M}/partecipazioni/{pid}/successiva", json={"apri": True}, headers=master), 409)  # già fatto
    # l'altra la scarta: l'avviso sparisce, nessuna partecipazione nasce
    _ok(client.post(f"{M}/partecipazioni/{pid2}/successiva", json={"apri": False}, headers=master))
    assert not [a for a in avvisi(client, master) if a["tipo"] == "missione_successiva"]
    assert [p["titolare"]["id"] for p in dettaglio(client, master, dopo["id"])["partecipazioni"]] == [KELVIN]


# ---------------------------------------------------------------- D260

def test_d260_l_obiettivo_nuovo_del_modello_va_solo_alle_nuove(client, master):
    m = crea(client, master, titolo="La fiera")
    pid = apri(client, master, m["id"])["partecipazione_id"]
    obiettivo(client, master, missione_id=m["id"], testo="Nuovo")
    assert part(dettaglio(client, master, m["id"]), pid)["obiettivi"] == []
    pid2 = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    assert [o["testo"] for o in part(dettaglio(client, master, m["id"]), pid2)["obiettivi"]] == ["Nuovo"]
    # per darlo a chi l'ha già, il Master lo aggiunge alla sua partecipazione
    obiettivo(client, master, partecipazione_id=pid, testo="Nuovo")
    assert [o["testo"] for o in part(dettaglio(client, master, m["id"]), pid)["obiettivi"]] == ["Nuovo"]


# ---------------------------------------------------------------- D261

def test_d261_l_orologio_della_campagna_e_chi_lo_muove(client, master, p1):
    from test_d234_d237 import _incontro, _live
    assert _ora(client, master) == T0  # D269: la campagna di esempio è al giorno 100
    m = crea(client, master, titolo="Prima del tramonto")
    finale(client, master, missione_id=m["id"], titolo="In tempo", scadenza_s=3600)
    pid = apri(client, master, m["id"])["partecipazione_id"]
    passa(client, master, 600)  # «Il tempo passa» del Master
    assert _ora(client, master) == T0 + 600
    # la fine turno sulla plancia di un PG no: è il turno di uno solo
    assert client.post(f"/api/characters/{KELVIN}/combat/end-turn", headers=p1).status_code == 200
    assert _ora(client, master) == T0 + 600
    # il riposo del gruppo sì
    _ok(client.post("/api/forge/party/rest", json={"char_ids": [KELVIN], "secondi": 1000}, headers=master))
    assert _ora(client, master) == T0 + 1600
    # il «Turno successivo» di un incontro sì: 6 secondi
    eid = _incontro(client, master, party=(KELVIN,))
    _live(client, master, eid, "start")
    _live(client, master, eid, "next_turn")
    assert _ora(client, master) == T0 + 1606
    # lo scontro strutturato: 6 secondi per ogni round passato, non per ogni turno
    s = _ok(client.post("/api/scontri", json={"encounter_id": eid}, headers=master))
    round_prima = s["state"]["round"]
    while s["state"]["round"] == round_prima:
        assert _ora(client, master) == T0 + 1606
        s = _ok(client.post(f"/api/scontri/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
    assert _ora(client, master) == T0 + 1612
    # la scadenza è un'ora dell'orologio: passata quell'ora il finale è scaduto, per chiunque passi il tempo
    p = part(dettaglio(client, master, m["id"]), pid)
    assert p["finali"][0]["scade_a"] == T0 + 3600 and p["finali"][0]["secondi_rimasti"] == 3600 - 1612
    assert p["finali"][0]["calendario"]["secondi"] == T0 + 3600  # D261; D380: con la data letta
    assert p["finali"][0]["calendario"]["testo"] == "11 Quarto mese 1844 · 01:00"
    passa(client, master, 2000, (ERIC,))
    p = part(dettaglio(client, master, m["id"]), pid)
    # D482: la scadenza della missione di Kelvin si legge al suo presente: il tempo di Eric non la fa scadere
    assert p["finali"][0]["stato"] == "aperto" and p["secondi_trascorsi"] == 3612
    ctx = _ok(client.get("/api/tempo/contesti", headers=master))["contesti"][0]["id"]
    _ok(client.post("/api/tempo/avanza", json={"char_ids": [KELVIN], "secondi": 2000, "contesto_id": ctx,
                                               "muove_orologio": False}, headers=master))
    p = part(dettaglio(client, master, m["id"]), pid)
    assert p["finali"][0]["stato"] == "scaduto"  # Kelvin ha vissuto fino a oltre la scadenza
    # il Master ridà tempo: la nuova scadenza parte da adesso
    fid = p["finali"][0]["id"]
    _ok(client.patch(f"{M}/finali/{fid}", json={"secondi_rimasti": 60}, headers=master))
    f = part(dettaglio(client, master, m["id"]), pid)["finali"][0]
    assert (f["stato"], f["scade_a"], f["secondi_rimasti"]) == ("aperto", T0 + 3672, 60)
    _ok(client.patch(f"{M}/finali/{fid}", json={"secondi_rimasti": 0}, headers=master))  # zero: scade adesso
    assert part(dettaglio(client, master, m["id"]), pid)["finali"][0]["stato"] == "scaduto"
    assert _ok(client.get(M, headers=master))["ora_gioco"] == T0 + 3612


# ---------------------------------------------------------------- D262

def test_d262_le_ricompense_si_consegnano(client, master):
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    with SessionLocal() as db:
        from app import titoli
        eric = db.get(Character, ERIC)
        tid = next(v.id for v in db.scalars(select(Voce).where(Voce.tipo == "titolo").order_by(Voce.id))
                   if titoli.possiede(db, eric, v.id) is None)
    oid = _voce("oggetto")
    pg_gruppo = [x["id"] for x in _gruppo(client, master)["membri"] if x["tipo"] == "pg"]
    prima = {i: _quante(client, master, i, oid) for i in pg_gruppo}
    m = crea(client, master, titolo="Il tesoro del drago")
    finale(client, master, missione_id=m["id"], titolo="Trovato")
    d = apri(client, master, m["id"], tipo="gruppo", tid=id_gruppo())
    pid = d["partecipazione_id"]
    fid = part(d, pid)["finali"][0]["id"]
    r = chiudi(client, master, pid, fid, ricompense=[
        {"voce_id": oid, "quantita": 3, "per_ciascuno": True},
        {"voce_id": tid, "per_ciascuno": False},
        {"testo": "La gratitudine del re", "per_ciascuno": False}])
    # a ciascuno dei PG del gruppo l'oggetto, tre copie; il titolo uno solo, al capogruppo
    for i in pg_gruppo:
        assert _quante(client, master, i, oid) == prima[i] + 3, i
    with SessionLocal() as db:
        from app import titoli
        assert titoli.possiede(db, db.get(Character, ERIC), tid) is not None
        assert titoli.possiede(db, db.get(Character, KELVIN), tid) is None
    consegne = part(r, pid)["resoconto"]["consegne"]
    assert sorted((c["voce_id"], c["a"]["id"]) for c in consegne) == sorted(
        [(oid, i) for i in pg_gruppo] + [(tid, ERIC)])
    assert all(c["consegnata"] for c in consegne)
    # «una sola» senza un capogruppo PG: il Master lo sceglie prima
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": None}, headers=master))
    m2 = crea(client, master, titolo="Senza capo")
    finale(client, master, missione_id=m2["id"], titolo="F")
    d = apri(client, master, m2["id"], tipo="gruppo", tid=id_gruppo())
    pid = d["partecipazione_id"]
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"], atteso=409,
               ricompense=[{"voce_id": oid, "per_ciascuno": False}])
    assert "capogruppo" in r["detail"]
    # ciò che non si può dare resta registrato con il motivo: il titolo che il capogruppo ha già
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"], ricompense=[{"voce_id": tid, "per_ciascuno": False}])
    [c] = part(r, pid)["resoconto"]["consegne"]
    assert c["consegnata"] is False and c["note"]


def _quante(client, master, pg, oid) -> int:
    ogg = client.get(f"/api/characters/{pg}", headers=master).json()["oggetti"]
    return sum(int(o.get("quantita") or 1) for o in ogg if o.get("oggetto_id") == oid)


# ---------------------------------------------------------------- D263

def test_d263_le_partecipazioni_chiuse_restano_come_storia(client, master):
    m = crea(client, master, titolo="La vecchia strada")
    finale(client, master, missione_id=m["id"], titolo="Fine")
    d = apri(client, master, m["id"], tid=ERIC)
    chiusa = d["partecipazione_id"]
    chiudi(client, master, chiusa, part(d, chiusa)["finali"][0]["id"])
    m2 = crea(client, master, titolo="Un'altra")
    aperta = apri(client, master, m2["id"], tid=ERIC)["partecipazione_id"]
    # eliminato il PG: la chiusa resta con il suo nome, l'aperta se ne va
    assert client.delete(f"/api/characters/{ERIC}", headers=master).status_code == 204
    p = part(dettaglio(client, master, m["id"]), chiusa)
    assert p["titolare"] == {"tipo": "assente", "id": None, "nome": "Eric", "presente": False}
    assert p["membri_chiusura"][0]["nome"] == "Eric" and p["membri_chiusura"][0]["id"] is None
    assert [x["id"] for x in dettaglio(client, master, m2["id"])["partecipazioni"]] == []
    assert aperta
    # eliminata la missione: la chiusa resta nello storico, con il titolo di allora
    assert client.delete(f"{M}/{m['id']}", headers=master).status_code == 204
    st = _ok(client.get(M, headers=master))["storico"]
    assert [(x["id"], x["missione_titolo"], x["missione_id"]) for x in st] == [(chiusa, "La vecchia strada", None)]
    assert st[0]["resoconto"]["finale"] == "Fine"
    # sciolto un gruppo (D359): resta tutto
    g = _ok(client.post("/api/gruppi", json={"nome": "I passanti", "membri": [{"tipo": "pg", "id": KELVIN}]},
                        headers=master), 201)
    gid = max(x["id"] for x in g["gruppi"])
    m3 = crea(client, master, titolo="Del gruppo")
    finale(client, master, missione_id=m3["id"], titolo="Fine")
    d = apri(client, master, m3["id"], tipo="gruppo", tid=gid)
    pg_ = d["partecipazione_id"]
    chiudi(client, master, pg_, part(d, pg_)["finali"][0]["id"])
    apri(client, master, m3["id"], tipo="gruppo", tid=gid)
    assert client.post(f"/api/gruppi/{gid}/sciogli", headers=master).status_code == 200
    ps = dettaglio(client, master, m3["id"])["partecipazioni"]
    # D359: sciolto, il gruppo è archiviato e la sua storia resta: la chiusa e l'aperta (il Master la chiude o la annulla)
    assert [(p["titolare"]["nome"], p["stato"]) for p in ps if p["id"] == pg_] == [("I passanti", "chiusa")]
    assert sorted(p["stato"] for p in ps) == ["aperta", "chiusa"]


# ---------------------------------------------------------------- D264 + D253

def test_d264_d253_la_missione_concede_finche_e_aperta(client, master):
    with SessionLocal() as db:
        vit = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "VIT"))
    m = crea(client, master, titolo="La benedizione del bosco")
    finale(client, master, missione_id=m["id"], titolo="Fine")
    r = _ok(client.put(f"{M}/{m['id']}/concessioni", json={"bonus": [{"nome": "Favore del bosco", "modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": vit, "tipo": "somma", "valore": 7}]}]}, headers=master))
    [c] = r["concessioni"]
    assert c["oggetto"] == "Favore del bosco" and c["vincolata"] is True  # una missione concede solo finché è aperta
    passiva = c["oggetto_id"]
    # una concessione che si consegna è rifiutata (D124)
    _ok(client.put(f"{M}/{m['id']}/concessioni", json={"concessioni": [{"oggetto_id": passiva, "vincolata": False}]},
                   headers=master), 422)
    scheda = lambda i: client.get(f"/api/characters/{i}", headers=master).json()  # noqa: E731
    prima = scheda(KELVIN)["totals"]["VIT"]
    d = apri(client, master, m["id"])  # Kelvin la prende: la passiva agisce
    pid = d["partecipazione_id"]
    k = scheda(KELVIN)
    assert k["totals"]["VIT"] == prima + 7
    [ab] = [a for a in k["abilita"] if a["abilita_id"] == passiva]
    assert ab["concessa_da"]["fonte_tipo"] == "missione" and ab["concessa_da"]["fonte"] == "La benedizione del bosco"
    chiudi(client, master, pid, part(d, pid)["finali"][0]["id"])  # chiusa: se ne va
    k = scheda(KELVIN)
    assert k["totals"]["VIT"] == prima and not [a for a in k["abilita"] if a["abilita_id"] == passiva]
    # un gruppo: la ricevono i membri; chi esce la perde, chi entra la riceve
    membri = _gruppo(client, master)["membri"]
    terzo = next(x["id"] for x in membri if x["tipo"] == "pg" and x["id"] not in (KELVIN, ERIC))
    prima_terzo = scheda(terzo)["totals"]["VIT"]
    d = apri(client, master, m["id"], tipo="gruppo", tid=id_gruppo())
    assert scheda(terzo)["totals"]["VIT"] == prima_terzo + 7
    senza = [{"tipo": x["tipo"], "id": x["id"]} for x in membri if x["id"] != terzo or x["tipo"] != "pg"]
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"membri": senza}, headers=master))
    assert scheda(terzo)["totals"]["VIT"] == prima_terzo
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"membri": senza + [{"tipo": "pg", "id": terzo}]}, headers=master))
    assert scheda(terzo)["totals"]["VIT"] == prima_terzo + 7
    # annullata la partecipazione, nessuno la ha più; eliminata la missione, le concessioni se ne vanno con lei
    _ok(client.delete(f"{M}/partecipazioni/{d['partecipazione_id']}", headers=master))
    assert scheda(terzo)["totals"]["VIT"] == prima_terzo
    assert client.delete(f"{M}/{m['id']}", headers=master).status_code == 204


# ---------------------------------------------------------------- D265

def test_d265_il_committente_pg_eliminato_e_l_avviso_di_oggi(client, master):
    """D265 è un contratto: la morte definitiva di un PG entrerà dove oggi entra la sua eliminazione (l'avviso del
    committente sparito, D249). Qui si prova quel punto."""
    m = crea(client, master, titolo="Per conto di Eric")
    finale(client, master, missione_id=m["id"], titolo="Fatto", committente={"tipo": "pg", "id": ERIC})
    pid = apri(client, master, m["id"])["partecipazione_id"]
    assert not [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    assert client.delete(f"/api/characters/{ERIC}", headers=master).status_code == 204
    av = [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    assert [a["tipo"] for a in av] == ["committente_morto"] and "Eric" in av[0]["testo"]


# ---------------------------------------------------------------- D266

def test_d266_una_missione_si_fa_conoscere_a_un_gruppo(client, master, p1, p2):
    p6 = login(client, "giocatore6")  # Dante, fuori dal gruppo? lo dice il gruppo
    dante_nel_gruppo = any(x["tipo"] == "pg" and x["nome"] == "Dante" for x in _gruppo(client, master)["membri"])
    m = crea(client, master, titolo="Voci di guerra")
    o = obiettivo(client, master, missione_id=m["id"], testo="Ascolta")["obiettivo_id"]
    dettaglio(client, p1, m["id"], atteso=404)
    _ok(client.put(f"{M}/conoscenza", json={"gruppo_id": id_gruppo(), "missione_id": m["id"], "conosce": True}, headers=master))
    assert [x["id"] for x in dettaglio(client, p1, m["id"])["obiettivi"]] == [o]
    dettaglio(client, p2, m["id"])
    dettaglio(client, p6, m["id"], atteso=200 if dante_nel_gruppo else 404)
    # la riga del PG vince su quella del gruppo
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": ERIC, "missione_id": m["id"], "conosce": False}, headers=master))
    dettaglio(client, p2, m["id"], atteso=404)
    dettaglio(client, p1, m["id"])
    righe = dettaglio(client, master, m["id"])["conoscenza"]
    assert {(r["gruppo"] or {}).get("id") for r in righe} == {id_gruppo(), None}
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "gruppo_id": id_gruppo(), "missione_id": m["id"], "conosce": True},
                   headers=master), 422)  # uno solo fra PG e gruppo
    _ok(client.put(f"{M}/conoscenza", json={"gruppo_id": 999, "missione_id": m["id"], "conosce": True},
                   headers=master), 422)


# ---------------------------------------------------------------- D267

def test_d267_condividere_solo_cio_che_si_conosce(client, master, p1, p2):
    m = crea(client, master, titolo="Il patto delle ombre", max_per_titolare=1)
    obiettivo(client, master, missione_id=m["id"], testo="Trova il patto", conteggio_totale=3)
    obiettivo(client, master, missione_id=m["id"], testo="Chi l'ha firmato", segreto=True)
    obiettivo(client, master, missione_id=m["id"], testo="Il prezzo", segreto=True)
    finale(client, master, missione_id=m["id"], titolo="Il patto rotto", scadenza_s=500)
    finale(client, master, missione_id=m["id"], titolo="Il patto rinnovato", segreto=True)
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    obs = {o["testo"]: o["id"] for o in part(d, pid)["obiettivi"]}
    _ok(client.patch(f"{M}/obiettivi/{obs['Trova il patto']}", json={"conteggio": 2}, headers=master))
    firmato = obs["Chi l'ha firmato"]
    _ok(client.patch(f"{M}/obiettivi/{firmato}", json={"rivelato": True}, headers=master))
    passa(client, master, 100)
    # Kelvin la offre al PG di un altro giocatore (Eric); a uno dei suoi no; Eric non può offrire ciò che non ha
    r = client.post(f"{M}/partecipazioni/{pid}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": ERIC}, headers=p2)
    assert r.status_code == 404
    off = _ok(client.post(f"{M}/partecipazioni/{pid}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": ERIC},
                          headers=p1), 201)
    assert off["stato"] == "aperta" and off["missione"]["titolo"] == "Il patto delle ombre"
    _ok(client.post(f"{M}/partecipazioni/{pid}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": ERIC}, headers=p1), 409)
    assert [o["id"] for o in _ok(client.get(f"{M}/offerte", headers=p2))["offerte"]] == [off["id"]]
    dettaglio(client, p2, m["id"], atteso=404)  # prima di accettare Eric non la conosce
    # chi l'ha offerta non può accettarla al posto di Eric
    _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p1), 404)
    o = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p2))
    assert o["stato"] == "accettata" and o["nata_id"]
    nata = o["nata_id"]
    # Eric vede ciò che Kelvin conosceva: due obiettivi e il finale non segreto; il progresso si rifà
    pe = part(dettaglio(client, p2, m["id"]), nata)
    assert [(x["testo"], x["conteggio"], x["spuntato"]) for x in pe["obiettivi"]] == [
        ("Trova il patto", 0, False), ("Chi l'ha firmato", 0, False)]
    assert [f["titolo"] for f in pe["finali"]] == ["Il patto rotto"]
    # la stessa scadenza; D482: i secondi che restano al presente di Eric, che non ha vissuto i 100 secondi di Kelvin
    assert pe["finali"][0]["scade_a"] == T0 + 500 and pe["finali"][0]["secondi_rimasti"] == 500
    # il Master vede tutto: ciò che Kelvin non conosceva arriva come segreto non rivelato. Riscritto al passo 1c
    # (D274): un segreto resta un segreto, rivelato per Eric perché Kelvin lo conosceva (prima arrivava non segreto)
    pm = part(dettaglio(client, master, m["id"]), nata)
    assert [(x["testo"], x["segreto"], x["rivelato"]) for x in pm["obiettivi"]] == [
        ("Trova il patto", False, False), ("Chi l'ha firmato", True, True), ("Il prezzo", True, False)]
    assert [(f["titolo"], f["segreto"]) for f in pm["finali"]] == [("Il patto rotto", False), ("Il patto rinnovato", True)]
    # i limiti della missione: Eric l'ha già (max_per_titolare = 1)
    p3 = login(client, "giocatore3")
    terzo = next(c["id"] for c in client.get("/api/characters", headers=p3).json())
    off2 = _ok(client.post(f"{M}/partecipazioni/{pid}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": ERIC},
                           headers=p1), 201)
    assert "massimo per lo stesso titolare" in _ok(client.post(f"{M}/offerte/{off2['id']}", json={"esito": "accetta"},
                                                               headers=p2), 409)["detail"]
    _ok(client.post(f"{M}/offerte/{off2['id']}", json={"esito": "rifiuta"}, headers=p2))
    off3 = _ok(client.post(f"{M}/partecipazioni/{pid}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": terzo},
                           headers=p1), 201)
    assert _ok(client.post(f"{M}/offerte/{off3['id']}", json={"esito": "ritira"}, headers=p1))["stato"] == "ritirata"
    _ok(client.post(f"{M}/offerte/{off3['id']}", json={"esito": "accetta"}, headers=p3), 409)


# ---------------------------------------------------------------- la revisione 0061

def test_revisione_0061_avanti_e_indietro(client, master, caplog):
    rev = ScriptDirectory.from_config(_config()).get_revision("0061").module
    assert (rev.revision, rev.down_revision) == ("0061", "0060")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    # dati che la 0060 non sa tenere: una missione che concede, chi conosce di un gruppo, una chiusa senza titolare
    with SessionLocal() as db:
        vit = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "VIT"))
    m = crea(client, master, titolo="Da perdere")
    finale(client, master, missione_id=m["id"], titolo="Fine", scadenza_s=100)
    _ok(client.put(f"{M}/{m['id']}/concessioni", json={"bonus": [{"modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": vit, "tipo": "somma", "valore": 1}]}]}, headers=master))
    _ok(client.put(f"{M}/conoscenza", json={"gruppo_id": id_gruppo(), "missione_id": m["id"], "conosce": True}, headers=master))
    d = apri(client, master, m["id"], tid=ERIC)
    chiudi(client, master, d["partecipazione_id"], part(d, d["partecipazione_id"])["finali"][0]["id"])
    apri(client, master, m["id"])
    passa(client, master, 30)
    assert client.delete(f"/api/characters/{ERIC}", headers=master).status_code == 204
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0060")
    for frase in ("concessioni delle missioni si perdono", "chi conosce di un gruppo si perdono",
                  "senza missione o senza titolare si perdono"):
        assert frase in caplog.text, frase
    with engine.begin() as conn:
        assert "missione_offerta" not in inspect(conn).get_table_names()
        assert "secondi_rimasti" in {c["name"] for c in inspect(conn).get_columns("missione_finale")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0060"
    assert verifica(engine) == []
    with engine.connect() as conn:
        with Operations.context(MigrationContext.configure(conn)):  # rieseguita: nulla da fare
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
    # la scadenza è tornata sull'orologio (fermo a 0 dopo la migrazione): restano 70 secondi
    p = next(x for x in dettaglio(client, master, m["id"])["partecipazioni"] if x["stato"] == "aperta")
    assert p["finali"][0]["secondi_rimasti"] == 70 and p["secondi_trascorsi"] == 30
