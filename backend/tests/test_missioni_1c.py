"""Le missioni, passo 1c (D268–D274, revisioni 0062 e 0063; scelte tecniche 3898–3949).
- D268: il Master fa passare il tempo per qualcuno senza muovere il mondo («Il tempo passa» e il riposo del gruppo).
- D269: l'orologio parte dall'apertura dell'MMO (giorno 100); il Master lo regola, con l'avviso delle scadenze.
- D270: «Annulla» di uno scontro riporta indietro l'orologio e riapre il finale scaduto in quel round; premuto più
  volte non va oltre ciò che la storia dello scontro tiene (il caso negativo).
- D271: le missioni sono degli immortali: un PNG del gruppo non incassa e non riceve ciò che la missione concede.
- D272: uno status dato come ricompensa (o da una richiesta accettata) dura quanto suggerisce lo status, o quanto dice
  la ricompensa.
- D273: una concessione su una sola partecipazione vale solo per i suoi titolari e smette alla sua chiusura.
- D274: condivide anche il committente; con il progresso o da capo; il segreto resta un segreto; anche a un gruppo.
- Scelta 3906: il giocatore rilegge le sue partecipazioni chiuse di una missione eliminata, con ciò che conosceva.
- Le revisioni 0062 e 0063: avanti e indietro, con il registro."""
import logging

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config
from app import missioni as MS
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.models import Campaign, Character, MissionePartecipazione, Npc, Statistica, Voce
from app.tempo import ORA_DI_PARTENZA as T0
from conftest import id_gruppo, login
from migrations.runner import _config, prepara, verifica
from test_missioni import ERIC, KELVIN, M, _ok, apri, chiudi, crea, dettaglio, finale, obiettivo, part, passa, spunta

CORAX = 3  # il PG di giocatore3


def _ora(client, master) -> int:
    return _ok(client.get("/api/tempo/orologio", headers=master))["ora_gioco"]


def _ctx(client, master) -> int:
    return client.get("/api/tempo/contesti", headers=master).json()["contesti"][0]["id"]


def _vit(client, master, pg) -> float:
    return client.get(f"/api/characters/{pg}", headers=master).json()["totals"]["VIT"]


def _bonus_vit(valore=7, nome="Favore") -> dict:
    with SessionLocal() as db:
        vit = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "VIT"))
    return {"bonus": [{"nome": nome, "modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": vit, "tipo": "somma", "valore": valore}]}]}


def _status(nome: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "status", Voce.nome == nome))


def _durata_su(pg: int, sid: int):
    with SessionLocal() as db:
        return [x["durata_s"] for x in SI.di(db, db.get(Character, pg), nascosti=True) if x["status_id"] == sid]


def _stato_finale(client, master, mid, pid, i=0) -> str:
    return part(dettaglio(client, master, mid), pid)["finali"][i]["stato"]


# ---------------------------------------------------------------- D268

def test_d268_il_tempo_per_qualcuno_senza_muovere_il_mondo(client, master):
    ora = _ora(client, master)
    m = crea(client, master, titolo="Il sonno di Kelvin")
    finale(client, master, missione_id=m["id"], titolo="Sveglio in tempo", scadenza_s=100)
    pid = apri(client, master, m["id"])["partecipazione_id"]
    # solo per chi dorme: il tempo passa per lui (la riga nel registro), l'orologio resta
    r = _ok(client.post("/api/tempo/avanza", json={"char_ids": [KELVIN], "secondi": 500, "contesto_id": _ctx(
        client, master), "muove_orologio": False}, headers=master))
    assert r["ora_gioco"] == ora and _ora(client, master) == ora and r["personaggi"][0]["id"] == KELVIN
    # D482: la scadenza della missione di Kelvin si legge al suo presente: lui ha vissuto 500 secondi, è scaduta
    # (prima di D482 restava aperta, perché il mondo non era andato avanti)
    assert _stato_finale(client, master, m["id"], pid) == "scaduto"
    _ok(client.post("/api/forge/party/rest", json={"char_ids": [KELVIN], "secondi": 500, "muove_orologio": False},
                    headers=master))
    assert _ora(client, master) == ora
    # di partenza il tempo è del mondo, come prima
    _ok(client.post("/api/forge/party/rest", json={"char_ids": [KELVIN], "secondi": 60}, headers=master))
    passa(client, master, 60)
    assert _ora(client, master) == ora + 120
    assert _stato_finale(client, master, m["id"], pid) == "scaduto"


# ---------------------------------------------------------------- D269

def test_d269_l_orologio_dall_apertura_e_il_master_lo_regola(client, master, p1):
    assert _ora(client, master) == T0  # il giorno 100
    with SessionLocal() as db:  # la partecipazione del seed è aperta su quell'orologio
        assert {p.aperta_ora for p in db.scalars(select(MissionePartecipazione))} == {T0}
    m = crea(client, master, titolo="La fiera d'autunno")
    finale(client, master, missione_id=m["id"], titolo="In tempo", scadenza_s=1000)
    finale(client, master, missione_id=m["id"], titolo="Rinunciato", fallimento=True)
    pid = apri(client, master, m["id"])["partecipazione_id"]
    chiusa = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    # in anteprima: l'avviso dice la scadenza che il cambio attraversa, e nulla cambia
    r = _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 5000, "anteprima": True}, headers=master))
    assert r["anteprima"] is True and r["ora_gioco"] == T0 and _ora(client, master) == T0
    assert {(x["effetto"], x["partecipazione_id"]) for x in r["scadenze"]} == {("scade", pid), ("scade", chiusa)}
    assert "In tempo" in r["avviso"] and "scade" in r["avviso"]
    # avanti: le scadenze passano; il Master chiude una delle due con il fallimento
    r = _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 5000}, headers=master))
    assert (r["prima"], r["ora_gioco"]) == (T0, T0 + 5000) and len(r["scadenze"]) == 2
    assert _stato_finale(client, master, m["id"], pid) == "scaduto"
    fallito = next(f["id"] for f in part(dettaglio(client, master, m["id"]), chiusa)["finali"] if f["fallimento"])
    chiudi(client, master, chiusa, fallito)
    # indietro: il finale scaduto si riapre (con l'avviso), quello della partecipazione chiusa dal Master no
    r = _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 10}, headers=master))
    assert [(x["effetto"], x["partecipazione_id"]) for x in r["scadenze"]] == [("riapre", pid)]
    assert "si riapre" in r["avviso"]
    assert _stato_finale(client, master, m["id"], pid) == "aperto"
    p = part(dettaglio(client, master, m["id"]), chiusa)
    assert p["stato"] == "chiusa" and [f["stato"] for f in p["finali"]] == ["scaduto", "raggiunto"]
    # nessuna scadenza attraversata: nessun avviso
    assert _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 20}, headers=master))["avviso"] == ""
    # solo il Master; l'ora è un numero di secondi da zero in su
    assert client.put("/api/tempo/orologio", json={"ora_gioco": 0}, headers=p1).status_code == 403
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": -1}, headers=master), 422)


# ---------------------------------------------------------------- D270

def _scontro(client, master, party=(KELVIN,)) -> dict:
    from test_d234_d237 import _incontro, _live
    eid = _incontro(client, master, party=party)
    _live(client, master, eid, "start")
    return _ok(client.post("/api/scontri", json={"encounter_id": eid}, headers=master))


def _un_round(client, master, s) -> dict:
    prima = s["state"]["round"]
    while s["state"]["round"] == prima:
        s = _ok(client.post(f"/api/scontri/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
    return s


def _annulla(client, master, s, atteso=200) -> dict:
    return _ok(client.post(f"/api/scontri/{s['id']}/annulla", json={"version": s["version"]}, headers=master), atteso)


def test_d270_annulla_riporta_l_orologio_e_riapre_il_finale(client, master):
    m = crea(client, master, titolo="Prima che cada il ponte")
    finale(client, master, missione_id=m["id"], titolo="Il ponte regge", scadenza_s=3)
    pid = apri(client, master, m["id"])["partecipazione_id"]
    s = _scontro(client, master)
    inizio = _ora(client, master)
    s = _un_round(client, master, s)  # un round: sei secondi del mondo, e la scadenza passa
    assert _ora(client, master) == inizio + 6 and _stato_finale(client, master, m["id"], pid) == "scaduto"
    # il tempo passato fuori dallo scontro intanto (un altro PG) non è dello scontro: resta
    passa(client, master, 100, (ERIC,))
    while s["can_undo"]:
        s = _annulla(client, master, s)
        assert _ora(client, master) >= inizio + 100
    assert _ora(client, master) == inizio + 100
    # D482: i 100 secondi erano di Eric; il presente di Kelvin torna all'inizio, e il suo finale si riapre (prima di
    # D482 restava scaduto, perché l'orologio era andato oltre)
    assert _stato_finale(client, master, m["id"], pid) == "aperto"
    # senza il tempo di fuori: l'annullamento riapre il finale scaduto in quel round
    m2 = crea(client, master, titolo="Il secondo ponte")
    finale(client, master, missione_id=m2["id"], titolo="Regge", scadenza_s=3)
    pid2 = apri(client, master, m2["id"])["partecipazione_id"]
    inizio = _ora(client, master)
    s = _un_round(client, master, s)
    assert _stato_finale(client, master, m2["id"], pid2) == "scaduto"
    while s["can_undo"]:
        s = _annulla(client, master, s)
    assert _ora(client, master) == inizio and _stato_finale(client, master, m2["id"], pid2) == "aperto"


def test_d270_annulla_non_va_oltre_la_storia_dello_scontro(client, master):
    """Il caso negativo: premere «Annulla» più volte non porta l'orologio prima di ciò che la storia dello scontro
    tiene. La storia tiene le ultime azioni (`HISTORY_MAX`): dopo cinque round le prime se ne sono andate, e con loro il
    tempo che avevano fatto passare, che resta. Finita la storia, «Annulla» è rifiutato e l'orologio non si muove; un'
    azione che non ha fatto passare un round non toglie tempo."""
    from app.routers.scontri import HISTORY_MAX
    s = _scontro(client, master)
    inizio = _ora(client, master)
    azioni = 0
    for _ in range(5):
        prima = s["state"]["round"]
        while s["state"]["round"] == prima:
            s = _ok(client.post(f"/api/scontri/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
            azioni += 1
    assert _ora(client, master) == inizio + 30 and azioni > HISTORY_MAX
    viste, annullate = [inizio + 30], 0
    while s["can_undo"]:
        s = _annulla(client, master, s)
        annullate += 1
        viste.append(_ora(client, master))
    assert annullate == HISTORY_MAX
    assert viste == sorted(viste, reverse=True)  # mai avanti, un round alla volta
    assert all(a - b in (0, 6) for a, b in zip(viste, viste[1:]))
    fine = viste[-1]
    assert inizio < fine < inizio + 30  # non oltre la storia: il tempo delle azioni uscite dalla storia resta
    for _ in range(3):  # oltre la storia: niente da annullare, e l'orologio non si muove
        assert "Niente da annullare" in _annulla(client, master, s, 409)["detail"]
        assert _ora(client, master) == fine


# ---------------------------------------------------------------- D271

def test_d271_le_missioni_sono_degli_immortali(client, master):
    with SessionLocal() as db:
        npc = db.scalar(select(Npc.id).order_by(Npc.id))
        assert MS.immortale(db.get(Character, KELVIN)) and not MS.immortale(db.get(Npc, npc))
    g = _ok(client.post("/api/gruppi", json={"nome": "Con il cavaliere", "membri": [
        {"tipo": "pg", "id": KELVIN}, {"tipo": "npc", "id": npc}]}, headers=master), 201)
    gid = max(x["id"] for x in g["gruppi"])
    m = crea(client, master, titolo="La scorta")
    _ok(client.put(f"{M}/{m['id']}/concessioni", json=_bonus_vit(), headers=master))
    finale(client, master, missione_id=m["id"], titolo="Scortati")
    d = apri(client, master, m["id"], tipo="gruppo", tid=gid)
    pid = d["partecipazione_id"]
    with SessionLocal() as db:  # ciò che la missione concede va al PG, non al PNG del gruppo
        assert [type(x).__name__ for x in MS._detentori(db, m["id"])] == ["Character"]
        assert MS._detenute(db, db.get(Npc, npc)) == []
        assert MS._detenute(db, db.get(Character, KELVIN))
    # il PNG che esce dal gruppo non cambia chi incassa: non c'è nulla da scegliere alla chiusura
    _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": [{"tipo": "pg", "id": KELVIN}]}, headers=master))
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"])
    assert part(r, pid)["resoconto"]["incassano"] == [{"tipo": "pg", "id": KELVIN, "nome": "Kelvin"}]
    # il PNG resta nell'istantanea dei membri (la storia), ma non incassa
    assert {x["tipo"] for x in part(r, pid)["membri_apertura"]} == {"pg", "npc"}


# ---------------------------------------------------------------- D272

def test_d272_lo_status_ricompensa_dura_quanto_dice_lo_status(client, master, p1):
    marchio, vulnerabile = _status("Marchio"), _status("Vulnerabile")
    assert marchio and vulnerabile
    m = crea(client, master, titolo="Il marchio del cacciatore")
    finale(client, master, missione_id=m["id"], titolo="Fine")
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    # una durata vale solo per una voce che dura
    with SessionLocal() as db:
        ogg = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto").order_by(Voce.id))
    chiudi(client, master, pid, part(d, pid)["finali"][0]["id"], atteso=422,
           ricompense=[{"voce_id": ogg, "durata_s": 60}])
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"],
               ricompense=[{"voce_id": marchio}])  # senza durata: quella suggerita dallo status (tre turni)
    assert part(r, pid)["ricompense"][0]["durata_s"] is None
    assert _durata_su(KELVIN, marchio) == [18]
    # la durata che dice la ricompensa
    m2 = crea(client, master, titolo="Il marchio lungo")
    finale(client, master, missione_id=m2["id"], titolo="Fine")
    d = apri(client, master, m2["id"], tid=ERIC)
    pe = d["partecipazione_id"]
    chiudi(client, master, pe, part(d, pe)["finali"][0]["id"], ricompense=[{"voce_id": marchio, "durata_s": 600}])
    assert _durata_su(ERIC, marchio) == [600]
    # la stessa strada della richiesta accettata: uno status scelto dal catalogo non è più perenne d'ufficio
    t = _ok(client.post("/api/richieste-catalogo", json={"tipo": "status", "voce_id": vulnerabile, "pg_id": KELVIN},
                        headers=p1), 201)
    _ok(client.post(f"/api/tickets/{t['id']}/decisione", json={"esito": "accettata"}, headers=master))
    assert _durata_su(KELVIN, vulnerabile) == [18]


# ---------------------------------------------------------------- D273

def test_d273_una_concessione_per_una_sola_partecipazione(client, master):
    m = crea(client, master, titolo="Il segreto della cripta")
    finale(client, master, missione_id=m["id"], titolo="Fine")
    d = apri(client, master, m["id"])
    pk = d["partecipazione_id"]
    pe = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    vk, ve = _vit(client, master, KELVIN), _vit(client, master, ERIC)
    # chi ha scoperto il segreto (Kelvin) riceve la passiva; l'altra partecipazione della stessa missione no
    r = _ok(client.put(f"{M}/partecipazioni/{pk}/concessioni", json=_bonus_vit(), headers=master))
    [c] = part(r, pk)["concessioni"]
    assert c["vincolata"] is True and part(r, pe)["concessioni"] == [] and r["concessioni"] == []
    assert _vit(client, master, KELVIN) == vk + 7 and _vit(client, master, ERIC) == ve
    k = client.get(f"/api/characters/{KELVIN}", headers=master).json()
    [ab] = [a for a in k["abilita"] if a["abilita_id"] == c["oggetto_id"]]
    assert ab["concessa_da"]["fonte_tipo"] == "partecipazione" and "Il segreto della cripta" in ab["concessa_da"]["fonte"]
    # alla chiusura smette
    chiudi(client, master, pk, part(d, pk)["finali"][0]["id"])
    assert _vit(client, master, KELVIN) == vk
    _ok(client.put(f"{M}/partecipazioni/{pk}/concessioni", json=_bonus_vit(), headers=master), 409)
    # tolta (annullata) una partecipazione che concede, se ne va con lei
    _ok(client.put(f"{M}/partecipazioni/{pe}/concessioni", json=_bonus_vit(3, "Favore di Eric"), headers=master))
    assert _vit(client, master, ERIC) == ve + 3
    _ok(client.delete(f"{M}/partecipazioni/{pe}", headers=master))
    assert _vit(client, master, ERIC) == ve


# ---------------------------------------------------------------- D274

def test_d274_condivide_anche_il_committente_con_il_progresso(client, master, p1, p2):
    p3 = login(client, "giocatore3")
    m = crea(client, master, titolo="Il mandante sospettoso")
    o1 = obiettivo(client, master, missione_id=m["id"], testo="Trova il ladro")["obiettivo_id"]
    obiettivo(client, master, missione_id=m["id"], testo="Conta i forzieri", conteggio_totale=5)
    obiettivo(client, master, missione_id=m["id"], testo="Il ladro è il fratello", segreto=True)
    finale(client, master, missione_id=m["id"], titolo="Il ladro preso", condizioni=[o1],
           committente={"tipo": "pg", "id": ERIC})
    d = apri(client, master, m["id"])
    pk = d["partecipazione_id"]
    obs = {o["testo"]: o["id"] for o in part(d, pk)["obiettivi"]}
    spunta(client, master, obs["Trova il ladro"])
    _ok(client.patch(f"{M}/obiettivi/{obs['Conta i forzieri']}", json={"conteggio": 2}, headers=master))
    # Eric è il committente: ha accesso alla partecipazione di Kelvin (ciò che conosce) e la può condividere.
    # Riscritto per D279: non vede le spunte dal vivo, ma quelle dell'ultimo report che Kelvin gli manda
    pv = part(dettaglio(client, p2, m["id"]), pk)
    assert [(o["testo"], o["spuntato"], o["conteggio"]) for o in pv["obiettivi"]] == [
        ("Trova il ladro", False, 0), ("Conta i forzieri", False, 0)] and pv["riferita"] is True
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "nota": "Ci siamo quasi"},
                    headers=p1), 201)
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": ERIC, "a_pg_id": CORAX,
                                                                      "con_progresso": True}, headers=p2), 201)
    assert off["con_progresso"] is True and off["da"]["id"] == ERIC
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p3))["nata_id"]
    # parte dal progresso dell'ultimo report (D279; qui è quello di adesso), poi va per conto suo
    pc = part(dettaglio(client, p3, m["id"]), nata)
    assert [(o["testo"], o["spuntato"], o["conteggio"]) for o in pc["obiettivi"]] == [
        ("Trova il ladro", True, 0), ("Conta i forzieri", False, 2)]
    _ok(client.patch(f"{M}/obiettivi/{obs['Conta i forzieri']}", json={"conteggio": 4}, headers=master))
    pc = part(dettaglio(client, p3, m["id"]), nata)
    assert pc["obiettivi"][1]["conteggio"] == 2 and pc["finali"][0]["pronto"] is True
    # il segreto non rivelato è solo una questione di accesso: c'è, segreto, e lo vede solo il Master
    pm = part(dettaglio(client, master, m["id"]), nata)
    assert [(o["testo"], o["segreto"], o["rivelato"]) for o in pm["obiettivi"]][2] == ("Il ladro è il fratello", True,
                                                                                       False)
    # chi non ha accesso non condivide; un destinatario, uno solo
    _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": CORAX, "a_pg_id": ERIC}, headers=p3), 404)
    _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": CORAX,
                                                                "a_gruppo_id": id_gruppo()}, headers=p1), 422)


def test_d274_condividere_con_un_gruppo(client, master, p1, p2):
    p3 = login(client, "giocatore3")
    g = _ok(client.post("/api/gruppi", json={"nome": "I nuovi", "membri": [{"tipo": "pg", "id": CORAX}]},
                        headers=master), 201)
    gid = max(x["id"] for x in g["gruppi"])
    m = crea(client, master, titolo="Il carico perduto")
    obiettivo(client, master, missione_id=m["id"], testo="Trova il carro")
    finale(client, master, missione_id=m["id"], titolo="Ritrovato")
    d = apri(client, master, m["id"])
    pk = d["partecipazione_id"]
    spunta(client, master, part(d, pk)["obiettivi"][0]["id"])
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_gruppo_id": gid},
                          headers=p1), 201)
    assert off["a"]["tipo"] == "gruppo" and off["con_progresso"] is False
    assert [o["id"] for o in _ok(client.get(f"{M}/offerte", headers=p3))["offerte"]] == [off["id"]]
    _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p2), 404)  # Eric non è nel gruppo
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p3))["nata_id"]
    pg = part(dettaglio(client, master, m["id"]), nata)
    assert pg["titolare"]["tipo"] == "gruppo" and pg["titolare"]["id"] == gid
    assert pg["obiettivi"][0]["spuntato"] is False  # da capo
    # il gruppo che la tiene già non la riceve di nuovo
    _ok(client.post(f"{M}/partecipazioni/{nata}/condividi", json={"da_pg_id": CORAX, "a_gruppo_id": gid},
                    headers=p3), 409)


# ---------------------------------------------------------------- scelta 3906

def test_3906_il_giocatore_rilegge_la_sua_storia(client, master, p1, p2):
    m = crea(client, master, titolo="La torre caduta")
    obiettivo(client, master, missione_id=m["id"], testo="Sali la torre")
    obiettivo(client, master, missione_id=m["id"], testo="Il custode mente", segreto=True)
    finale(client, master, missione_id=m["id"], titolo="In cima")
    d = apri(client, master, m["id"])
    pk = d["partecipazione_id"]
    chiudi(client, master, pk, part(d, pk)["finali"][0]["id"])
    assert client.delete(f"{M}/{m['id']}", headers=master).status_code == 204
    st = _ok(client.get(M, headers=p1))["storico"]
    assert [(x["id"], x["missione_titolo"], x["stato"]) for x in st] == [(pk, "La torre caduta", "chiusa")]
    assert [o["testo"] for o in st[0]["obiettivi"]] == ["Sali la torre"] and "resoconto" not in st[0]
    assert _ok(client.get(M, headers=p2))["storico"] == []


# ---------------------------------------------------------------- le revisioni 0062 e 0063

def test_revisioni_0062_e_0063_avanti_e_indietro(client, master, p1, caplog):
    for num, prima in (("0062", "0061"), ("0063", "0062")):
        rev = ScriptDirectory.from_config(_config()).get_revision(num).module
        assert (rev.revision, rev.down_revision) == (num, prima)
        testo = open(rev.__file__, encoding="utf-8").read()
        assert "from app" not in testo and "import app" not in testo
        assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    # dati che la 0062 non sa tenere: una concessione di una partecipazione, un'offerta a un gruppo, una durata
    m = crea(client, master, titolo="Da perdere")
    finale(client, master, missione_id=m["id"], titolo="Fine", scadenza_s=100)
    d = apri(client, master, m["id"])
    pk = d["partecipazione_id"]
    _ok(client.put(f"{M}/partecipazioni/{pk}/concessioni", json=_bonus_vit(1), headers=master))
    _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_gruppo_id": id_gruppo(),
                                                                "con_progresso": True}, headers=p1), 201)
    m2 = crea(client, master, titolo="Con durata")
    finale(client, master, missione_id=m2["id"], titolo="Fine",
           ricompense=[{"voce_id": _status("Marchio"), "durata_s": 60}])
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0061")
    for frase in ("concessioni delle partecipazioni si perdono", "offerte a un gruppo si perdono",
                  "ricompense perdono la loro durata"):
        assert frase in caplog.text, frase
    with engine.begin() as conn:
        assert "partecipazione_id" not in {c["name"] for c in inspect(conn).get_columns("concessione")}
        # l'orologio non è stato toccato dal giorno 100: torna a 0, con le ore delle missioni
        from sqlalchemy import MetaData, Table
        camp = Table("campaigns", MetaData(), autoload_with=conn)
        fin = Table("missione_finale", MetaData(), autoload_with=conn)
        assert conn.scalar(select(camp.c.ora_gioco)) == 0
        assert conn.scalar(select(fin.c.scade_a).where(fin.c.scade_a.is_not(None))) == 100
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0061"
    assert verifica(engine) == []
    assert _ora(client, master) == T0  # di nuovo al giorno 100, e la scadenza con lui
    p = part(dettaglio(client, master, m["id"]), pk)
    assert p["finali"][0]["scade_a"] == T0 + 100 and p["finali"][0]["secondi_rimasti"] == 100
    # mosso l'orologio, la 0062 tornando indietro lo lascia dov'è (e lo dice); avanti, non lo sposta più
    passa(client, master, 10)
    caplog.clear()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0061")
    assert "resta dov'è" in caplog.text
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == [] and _ora(client, master) == T0 + 10
    with SessionLocal() as db:
        assert db.scalar(select(Campaign.ora_gioco)) == T0 + 10
