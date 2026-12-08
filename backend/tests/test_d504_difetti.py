"""D504: i difetti del tavolo simulato del 7 dicembre, fuori dallo scontro.

- l'anteprima del level up è la scheda intera del PG (gli oggetti compresi), con i punti investiti mandati;
- «A chi» di «Passa» elenca al giocatore solo i PG che il suo PG conosce (gruppo, legami, visione); il Master tutti;
- il calendario dice al Master anche l'orologio del mondo, accanto al presente del PG;
- le novità hanno l'ora del mondo, dicono da dove viene l'EXP, gli obiettivi «x di y» e le organizzazioni;
- i tiri ricordano l'ora del mondo; il nome della campagna arriva a ogni utente."""
from sqlalchemy import select

from app import novita as NV
from app import presenti, tempo
from app import visione as V
from app.db import SessionLocal
from app.models import Character, Visione
from test_oggetti_b import comportamenti, indossa, una
from test_passo7b import scheda
from test_passo8 import pg_id, stat_id

PG = "/api/characters"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


# ---------------------------------------------------------------- l'anteprima del level up (N31)

def test_l_anteprima_del_level_up_conta_gli_oggetti(client, master):
    pid = pg_id(client, master, "Kelvin")
    vit = stat_id(client, master, "VIT")
    oid, iid = una(client, master, "Cuoio di prova", pid, slot=[["torso"]])
    comportamenti(client, master, oid, statistiche=[{"statistica_id": vit, "valore": 10, "vincolata": True}])
    indossa(client, master, pid, iid)
    c = scheda(client, master, pid)
    # nessun punto in sospeso: l'anteprima sulla scheda intera è la scheda
    a = _ok(client.post("/api/rules/preview", json={"stats": c["stats"], "magia": c["magia"], "pg_id": pid}, headers=master))
    assert a["totals"]["VIT"] == c["totals"]["VIT"]
    assert {d["key"]: d["value"] for d in a["derived"]} == {d["key"]: d["value"] for d in c["derived"]}
    # un punto in VIT: +1 sul totale con l'oggetto
    righe = [{**r, "investiti": r["investiti"] + (1 if r["code"] == "VIT" else 0)} for r in c["stats"]]
    a = _ok(client.post("/api/rules/preview", json={"stats": righe, "magia": c["magia"], "pg_id": pid}, headers=master))
    assert a["totals"]["VIT"] == c["totals"]["VIT"] + 1
    # senza pg_id (come prima) l'oggetto mancava: è il difetto del tavolo
    a = _ok(client.post("/api/rules/preview", json={"stats": c["stats"], "magia": c["magia"]}, headers=master))
    assert a["totals"]["VIT"] == c["totals"]["VIT"] - 10


def test_l_anteprima_di_un_pg_non_suo_e_404(client, p1, p2):
    kid = pg_id(client, p1, "Kelvin")
    c = scheda(client, p1, kid)
    assert client.post("/api/rules/preview", json={"stats": c["stats"], "pg_id": kid}, headers=p2).status_code == 404


# ---------------------------------------------------------------- «A chi» di «Passa» (N29)

def test_a_chi_solo_i_pg_che_conosce(client, p1, master):
    kid = pg_id(client, p1, "Kelvin")
    with SessionLocal() as db:  # un PG nuovo, che nessuno ha incontrato
        db.add(Character(owner_id=db.get(Character, kid).owner_id, name="Sconosciuto", name_key="sconosciuto", level=1,
                         exp_pct=0, pvp="Bianco", combat={"position": "Mischia", "turn": 1, "log": []}, death=None))
        db.commit()
    tutti = {x["id"] for x in _ok(client.get(f"{PG}/{kid}/oggetti/destinatari", headers=master))["pg"]}
    noti = {x["id"] for x in _ok(client.get(f"{PG}/{kid}/oggetti/destinatari", headers=p1))["pg"]}
    assert kid not in tutti and noti <= tutti
    ignoti = sorted(tutti - noti)
    assert pg_id(client, master, "Sconosciuto") in ignoti
    with SessionLocal() as db:
        V.rivela(db, db.get(Character, kid), db.get(Character, ignoti[0]), "", V.ESATTO)
        db.commit()
    noti2 = {x["id"] for x in _ok(client.get(f"{PG}/{kid}/oggetti/destinatari", headers=p1))["pg"]}
    assert noti2 == noti | {ignoti[0]}
    with SessionLocal() as db:
        for v in db.scalars(select(Visione).where(Visione.pg_id == kid, Visione.di_pg_id == ignoti[0])):
            db.delete(v)
        db.commit()


# ---------------------------------------------------------------- le due ore (ordine 97)

def test_il_master_legge_anche_l_orologio_del_mondo(client, p1, master):
    kid = pg_id(client, p1, "Kelvin")
    with SessionLocal() as db:
        ora = tempo.ora_di_gioco(db)
        presenti.riga(db, db.get(Character, kid)).ora = ora + 3600  # il presente di Kelvin un'ora avanti
        db.commit()
    m = _ok(client.get("/api/calendario", params={"pg_id": kid}, headers=master))
    assert m["adesso"]["secondi"] == ora + 3600 and m["orologio"]["secondi"] == ora
    assert "orologio" not in _ok(client.get("/api/calendario", params={"pg_id": kid}, headers=p1))
    with SessionLocal() as db:
        presenti.riga(db, db.get(Character, kid)).ora = ora
        db.commit()


# ---------------------------------------------------------------- le novità (T153–T161)

def _leggi(client, h, kid):
    return _ok(client.get("/api/novita", params={"pg_id": kid}, headers=h))


def test_l_exp_dice_da_dove_viene_e_l_ora_del_mondo(client, p1, master):
    kid = pg_id(client, p1, "Kelvin")
    _leggi(client, p1, kid)
    _ok(client.post(f"{PG}/{kid}/exp", json={"quanta": 20}, headers=master))
    r = _leggi(client, p1, kid)
    exp = next(n for n in r["novita"] if n["sezione"] == "exp")
    assert exp["testo"].endswith("(+20% dal Master)"), exp["testo"]
    with SessionLocal() as db:
        assert exp["ora_gioco"] == presenti.presente(db, db.get(Character, kid))


def test_obiettivi_e_organizzazioni_nella_differenza():
    prima = NV.istantanea({"organizzazioni": []}, {"missioni": [{"id": 1, "titolo": "Il pane del re", "partecipazioni": [
        {"id": 7, "stato": "aperta", "obiettivi": [{"spuntato": False}, {"spuntato": False}, {"spuntato": False}]}]}]})
    dopo = NV.istantanea({"organizzazioni": [{"id": 4, "nome": "La Guardia del Giglio", "rango": {"id": 2, "nome": "Lama"}}]},
                         {"missioni": [{"id": 1, "titolo": "Il pane del re", "partecipazioni": [
                             {"id": 7, "stato": "aperta",
                              "obiettivi": [{"spuntato": True}, {"spuntato": False}, {"spuntato": False}]}]}]})
    testi = [d["testo"] for d in NV.differenza(prima, dopo)]
    assert "Obiettivi di «Il pane del re»: 0 di 3 → 1 di 3" in testi
    assert "Ora sei membro di: «La Guardia del Giglio» Lama" in testi
    # una missione presa dice «Missione presa», non anche gli obiettivi
    vuota = NV.istantanea({}, {"missioni": []})
    assert not [d for d in NV.differenza(vuota, dopo) if d["sezione"] == "obiettivi"]


# ---------------------------------------------------------------- i tiri e la campagna

def test_il_tiro_ricorda_l_ora_del_mondo(client, p1):
    kid = pg_id(client, p1, "Kelvin")
    r = _ok(client.post(f"/api/table/characters/{kid}/rolls", json={"call": "sopra", "reason": "Ascoltare"},
                        headers=p1), 201)
    with SessionLocal() as db:
        assert r["ora_gioco"] == presenti.presente(db, db.get(Character, kid))


def test_il_nome_della_campagna_a_ogni_utente(client, p1):
    assert _ok(client.get("/api/table/campagna", headers=p1))["nome"]
    assert client.get("/api/table/campagna").status_code == 401
