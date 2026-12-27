"""D381, D390 (studio delle routine, passo R-1; revisione 0094): il modello di una routine, l'approvazione del
Master, quando si fa (un innesco «routine») e i blocchi che si sovrappongono (prevale chi sceglie il giocatore)."""
from conftest import dai_abilita, login
from sqlalchemy import select

from app import risorse
from app.db import SessionLocal
from app.models import Innesco, Ticket
from test_d344_d350 import specie
from test_missioni import KELVIN

R = "/api/routine"
GIORNO = 86400


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _adesso(client, master) -> int:
    return _ok(client.get("/api/tempo/orologio", headers=master))["ora_gioco"]


def _contesto(nome_flag: str | None = None) -> int:
    with SessionLocal() as db:
        cs = risorse.contesti(db)
        return next(c["id"] for c in cs if not c["turno_scontro"] and not c["riposo"]) if nome_flag is None else \
            next(c["id"] for c in cs if c[nome_flag])


def _hp() -> int:
    with SessionLocal() as db:
        return risorse.codici(db)["HP"]


def _studio(client, master, h, nome="Studio di Vis", **kw) -> dict:
    cat = _ok(client.get("/api/abilita", headers=master))["abilita"]
    ab = next((x["id"] for x in cat if x["nome"] == "Conoscenza di Vis"), None)         or dai_abilita(client, master, KELVIN, "Conoscenza di Vis")["abilita_id"]
    corpo = {"pg_id": KELVIN, "nome": nome, "contesto_id": _contesto(),
             "passi": [{"abilita_id": ab, "durata_s": 3600}], **kw}
    return _ok(client.post(R, json=corpo, headers=h), 201)


def _decidi(client, master, tid, **corpo):
    return _ok(client.post(f"/api/tickets/{tid}/decisione", json=corpo, headers=master))


def _quando(client, h, rid, atteso=200, **corpo):
    return _ok(client.put(f"{R}/{rid}/quando", json=corpo, headers=h), atteso)


def test_il_giocatore_propone_e_il_master_approva_una_volta(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    r = _studio(client, master, p1)
    assert r["stato"] == "proposta" and r["richiesta_id"] is not None
    assert r["passi"][0]["abilita"] == "Conoscenza di Vis" and r["passi"][0]["durata_s"] == 3600
    with SessionLocal() as db:
        tk = db.get(Ticket, r["richiesta_id"])
        assert tk.kind == "decisione" and tk.decisione_tipo == "routine" and tk.char_id == KELVIN
        contenuto = dict(tk.contenuto)
    # un altro giocatore non la vede
    assert client.get(R, params={"pg_id": KELVIN}, headers=p2).status_code == 404
    assert client.patch(f"{R}/{r['id']}", json={"nome": "Mio"}, headers=p2).status_code == 404
    # il Master la accetta ritoccata: il contenuto finale è il modello
    _decidi(client, master, r["richiesta_id"], esito="accettata_modificata",
            contenuto={**contenuto, "nome": "Studio mattutino di Vis"})
    r = _ok(client.get(R, params={"pg_id": KELVIN}, headers=p1))[0]
    assert r["stato"] == "approvata" and r["nome"] == "Studio mattutino di Vis"


def test_cambiare_cio_che_rende_rimette_in_approvazione(client, master):
    p1 = login(client, "giocatore1")
    r = _studio(client, master, p1)
    _decidi(client, master, r["richiesta_id"], esito="accettata")
    # il nome è libero
    r = _ok(client.patch(f"{R}/{r['id']}", json={"nome": "Vis all'alba"}, headers=p1))
    assert r["stato"] == "approvata"
    # i passi no: torna in approvazione con una richiesta nuova
    vecchia = r["richiesta_id"]
    r = _ok(client.patch(f"{R}/{r['id']}", json={"passi": [{"abilita_id": r["passi"][0]["abilita_id"],
                                                             "durata_s": 7200}]}, headers=p1))
    assert r["stato"] == "proposta" and r["richiesta_id"] != vecchia
    # una seconda modifica ritira la richiesta di prima
    prima = r["richiesta_id"]
    r = _ok(client.patch(f"{R}/{r['id']}", json={"stop": [{"risorsa_id": _hp(), "sotto_pct": 40}]}, headers=p1))
    with SessionLocal() as db:
        assert db.get(Ticket, prima).status == "ritirata"
    # rifiutata, resta ferma
    _decidi(client, master, r["richiesta_id"], esito="rifiutata")
    assert _ok(client.get(R, params={"pg_id": KELVIN}, headers=p1))[0]["stato"] == "rifiutata"
    # il Master cambia ciò che rende e la approva così
    r = _ok(client.patch(f"{R}/{r['id']}", json={"stop": []}, headers=master))
    assert r["stato"] == "approvata" and r["stop"] == []


def test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id(client, master):
    r = _studio(client, master, master)
    assert r["stato"] == "approvata" and r["richiesta_id"] is None
    lupo = specie(client, master)
    t = _ok(client.post("/api/terreni", headers=master, json={
        "nome": "Bosco dei lupi", "specie": [{"specie_id": lupo, "livello_da": 10, "livello_a": 12, "ogni_s": 3600}]}), 201)["id"]
    altra = specie(client, master, "Orso di prova")
    caccia = {"pg_id": KELVIN, "nome": "Caccia ai lupi", "contesto_id": _contesto(),
              "passi": [{"specie_id": lupo, "terreno_id": t}], "stop": [{"risorsa_id": _hp(), "sotto_pct": 40}]}
    r = _ok(client.post(R, json=caccia, headers=master), 201)
    assert r["passi"][0]["specie"] == "Lupo d'argento" and r["passi"][0]["terreno"] == "Bosco dei lupi"
    assert "in «Bosco dei lupi»" in r["passi"][0]["testo"]
    rifiuti = [
        {**caccia, "passi": [{"specie_id": lupo}]},                      # preda senza terreno
        {**caccia, "passi": [{"specie_id": altra, "terreno_id": t}]},      # non nasce lì
        {**caccia, "passi": [{"abilita_id": None}]},                       # senza preda né durata
        {**caccia, "passi": []},                                           # nessun passo
        {**caccia, "passi": [{"specie_id": 999999, "terreno_id": t}]},     # specie che non c'è
        {**caccia, "contesto_id": 999999},                                 # contesto che non c'è
        {**caccia, "stop": [{"risorsa_id": 999999, "sotto_pct": 10}]},     # risorsa che non c'è
        {**caccia, "stop": [{"risorsa_id": _hp(), "sotto_pct": 100}]},     # percentuale fuori
    ]
    for corpo in rifiuti:
        assert client.post(R, json=corpo, headers=master).status_code == 422, corpo


def test_quando_si_fa_e_un_innesco_che_il_calendario_mostra(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    r = _studio(client, master, p1)
    t0 = _adesso(client, master)
    r = _quando(client, p1, r["id"], prossima_ora=t0 + GIORNO, ogni_s=GIORNO, durata_s=3600)
    assert r["quando"]["azione"] == "routine" and r["quando"]["ogni_s"] == GIORNO
    with SessionLocal() as db:
        i = db.scalar(select(Innesco).where(Innesco.azione == "routine"))
        assert i.pg_id == KELVIN and i.durata_s == 3600 and i.avvisa is False and i.testo == "Studio di Vis"
    # il blocco è nel calendario del suo PG (e del Master); un altro PG non lo sa (D381: partenza nulla)
    voci = lambda h: _ok(client.get("/api/calendario", params={"genere": "routine", "da": t0, "a": t0 + 5 * GIORNO},
                                    headers=h))["voci"]
    mie = voci(p1)
    assert len(mie) == 5 and mie[0]["fine"] - mie[0]["ora"] == 3600
    assert len(voci(master)) == 5 and voci(p2) == []
    # anche prima dell'approvazione si pianifica; un blocco più lungo della ricorrenza no
    _quando(client, p1, r["id"], 422, prossima_ora=t0, ogni_s=3600, durata_s=7200)
    # non si fa più: l'innesco si toglie, il modello resta
    r = _ok(client.delete(f"{R}/{r['id']}/quando", headers=p1))
    assert r["quando"] is None and voci(p1) == []
    # tolto il modello, si toglie anche il blocco
    r = _quando(client, p1, r["id"], tra_s=0, durata_s=600)
    assert client.delete(f"{R}/{r['id']}", headers=p1).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(Innesco).where(Innesco.azione == "routine")) is None


def test_i_blocchi_sovrapposti_si_risolvono_scegliendo_chi_prevale(client, master):
    p1 = login(client, "giocatore1")
    t0 = (_adesso(client, master) // GIORNO + 1) * GIORNO  # mezzanotte di domani
    ore7 = t0 + 7 * 3600
    a = _studio(client, master, p1, nome="Studio")
    _quando(client, p1, a["id"], prossima_ora=ore7, ogni_s=GIORNO, durata_s=3600)  # ogni giorno 7–8
    # una caccia una tantum il terzo giorno, 7:30–11: si sovrappone, si avvisa
    b = _studio(client, master, p1, nome="Caccia")
    corpo = {"prossima_ora": ore7 + 2 * GIORNO + 1800, "durata_s": 3.5 * 3600}
    corpo["durata_s"] = int(corpo["durata_s"])
    c = _ok(client.put(f"{R}/{b['id']}/quando", json=corpo, headers=p1), 409)
    assert "una tantum" in c["detail"] and c["conflitti"][0]["routine_id"] == a["id"]
    assert c["conflitti"][0]["ricorrente"] is True and c["conflitti"][0]["volte"] == 1
    # prevale la caccia: lo studio salta solo quel giorno
    _quando(client, p1, b["id"], **corpo, prevale="questa")
    ag = _ok(client.get(f"{R}/agenda", params={"pg_id": KELVIN, "da": t0, "a": t0 + 5 * GIORNO}, headers=p1))
    studio = [x for x in ag["blocchi"] if x["routine_id"] == a["id"]]
    saltati = [x for x in studio if x["superata_da"]]
    assert len(studio) == 5 and len(saltati) == 1 and saltati[0]["inizio"] == ore7 + 2 * GIORNO
    assert saltati[0]["superata_da"]["id"] == b["id"]
    assert all(x["superata_da"] is None for x in ag["blocchi"] if x["routine_id"] == b["id"])
    # nel calendario il blocco saltato è «superata»
    voci = _ok(client.get("/api/calendario", params={"genere": "routine", "da": t0, "a": t0 + 5 * GIORNO},
                          headers=p1))["voci"]
    saltate = [v for v in voci if v["stato"] == "superata"]
    assert len(saltate) == 1 and saltate[0]["ora"] == ore7 + 2 * GIORNO
    # una meditazione ogni giorno 7:30–9 che si sovrappone: è ricorrente, l'avviso dice che vale su tutte le istanze
    m = _studio(client, master, p1, nome="Meditazione")
    corpo = {"prossima_ora": ore7 + 1800, "ogni_s": GIORNO, "durata_s": 5400}
    c = _ok(client.put(f"{R}/{m['id']}/quando", json=corpo, headers=p1), 409)
    assert "ricorrente" in c["detail"] and "ogni istanza" in c["detail"]
    assert {x["routine_id"] for x in c["conflitti"]} == {a["id"], b["id"]}
    # prevalgono le altre: la meditazione salta ogni giorno
    _quando(client, p1, m["id"], **corpo, prevale="altre")
    ag = _ok(client.get(f"{R}/agenda", params={"pg_id": KELVIN, "da": t0, "a": t0 + 5 * GIORNO}, headers=p1))
    med = [x for x in ag["blocchi"] if x["routine_id"] == m["id"]]
    assert med and all(x["superata_da"] is not None for x in med)
    # «prevale» sconosciuto
    _quando(client, p1, m["id"], 422, **corpo, prevale="nessuna")


def test_il_giocatore_legge_i_contesti_da_cui_sceglie(client, master):
    """Prova «Crescita», B3: il giocatore che scrive una routine sceglie il contesto, quindi lo legge (i contesti del
    catalogo, senza i portatori proposti del tempo, che restano del Master)."""
    p1 = login(client, "giocatore1")
    assert client.get("/api/tempo/contesti", headers=p1).status_code == 403
    cs = _ok(client.get(f"{R}/contesti", headers=p1))["contesti"]
    assert _contesto() in [c["id"] for c in cs] and all({"id", "nome", "rigenerazioni"} <= set(c) for c in cs)
    assert "portatori_proposti" not in _ok(client.get(f"{R}/contesti", headers=p1))
    assert client.get(f"{R}/contesti").status_code == 401
    # con quell'id il giocatore scrive la sua routine
    r = _studio(client, master, p1)
    assert r["contesto"]["id"] == _contesto()


def test_l_agenda_parte_dal_presente_del_pg(client, master):
    """D472: chi è indietro legge i suoi blocchi da dove è lui, non dall'orologio del mondo."""
    from app import presenti
    from app.models import Character
    p1 = login(client, "giocatore1")
    t0 = _adesso(client, master)
    with SessionLocal() as db:
        presenti.riga(db, db.get(Character, KELVIN)).ora = t0 - GIORNO
        db.commit()
    r = _studio(client, master, p1)
    _quando(client, p1, r["id"], prossima_ora=t0 - GIORNO + 3600, durata_s=3600)
    ag = _ok(client.get(f"{R}/agenda", params={"pg_id": KELVIN}, headers=p1))
    assert ag["adesso"] == ag["da"] == t0 - GIORNO
    assert [b["inizio"] for b in ag["blocchi"]] == [t0 - GIORNO + 3600]
