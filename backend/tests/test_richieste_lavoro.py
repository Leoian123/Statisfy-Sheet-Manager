"""L'artigiano propone e il Master approva (D644, D645, D664, D666), e le ricette passano con un'offerta (D691)."""
import pytest

from app import conti_lavoro as C
from app.db import SessionLocal
from app.models import Conoscenza
from test_lavoro import CAT, FORZA, banco, caso, fa, finito, gradino, rarita  # noqa: F401
from test_oggetti_a import nuovo
from test_offerte import _oggetto
from test_passo7b import nuova
from test_passo8 import pg_id
from test_ricette import insegna, sa, suo

RL, T, O = "/api/richieste-lavoro", "/api/tickets", "/api/offerte"


@pytest.fixture
def mio(client, p1, p2, banco):
    return suo(client, p1, p2, banco)


def scelte(client, h, b, atteso=200):
    return fa(client, h, "get", f"{RL}/scelte?pg_id={b.pid}", atteso)


def proposta(client, master, b, **campi) -> dict:
    return {"pg_id": b.pid, "nome": "Spada da duello", "oggetto_id": b.base,
            "pezzi": [{"nome": "Lama alleggerita", "abilita_id": b.abilita, "statistica_id": b.forza, "effetti": [{"cosa": "danno"}],
                       "materiali": [{"oggetto_id": b.ferro, "quantita": 2}]}], **campi}


def proponi(client, h, corpo, atteso=201):
    return fa(client, h, "post", f"{RL}/progetti", atteso, **corpo)


def decidi(client, master, tk, esito="accettata", atteso=200, **altro):
    return fa(client, master, "post", f"{T}/{tk['id']}/decisione", atteso, esito=esito, **altro)


def catalogo(client, master):
    r = fa(client, master, "get", f"{CAT}/pezzi")
    return {p["nome"]: p for p in r["pezzi"]}, {p["nome"]: p for p in r["progetti"]}


def conosce_la_base(client, master, b):
    """Il preset della spada di base: un pezzo solo, senza promesse."""
    g = b.progetto(b.pezzo("Lama e manico", effetti=[]), nome="Spada comune")
    insegna(client, master, b, progetto_id=g, come="preset")
    return g


# ---------------------------------------------------------------- il progetto proposto

def test_an_accepted_project_is_born_and_its_author_works_on_it(client, master, banco, mio):
    conosce_la_base(client, master, banco)
    prima = catalogo(client, master)
    tk = proponi(client, mio, proposta(client, master, banco, motivazione="La lama di sempre pesa troppo"))
    assert (tk["decisione_tipo"], tk["autore_tipo"], tk["char_id"], tk["status"]) == ("lavoro", "giocatore", banco.pid, "aperta")
    assert "pesa troppo" in tk["body"] and "Spada da duello" in tk["title"]
    assert catalogo(client, master) == prima  # finché il Master non decide non esiste niente
    assert decidi(client, mio, tk, atteso=403)
    k = fa(client, master, "get", f"{RL}/{tk['id']}/contesto")
    assert k["avviso"] == ""
    promessa = dict(map(tuple, k["righe"]))["Promessa"]
    d = f"{C.difficolta(gradino(FORZA), 1):.1f}".replace(".", ",")
    assert dict(map(tuple, k["righe"]))["Arriverebbe a"].startswith("Raro")
    assert "Forgiare lame" in promessa and f"difficoltà {d}" in promessa and "grado 6" in promessa
    assert "difficoltà" not in str(fa(client, mio, "get", f"{RL}/{tk['id']}/contesto"))
    r = decidi(client, master, tk)["esito"]["risultato"]
    pezzi, progetti = catalogo(client, master)
    assert progetti["Spada da duello"]["id"] == r["progetto_id"] and pezzi["Lama alleggerita"]["id"] in r["pezzi"]
    s = next(p for p in sa(client, mio, banco)["progetti"] if p["id"] == r["progetto_id"])
    assert s["come"] == "preset" and s["manca"] is None
    # approvata resta approvata: ci lavora quante volte vuole senza chiedere
    for _ in range(2):
        lav = banco.apri(r["progetto_id"], h=mio)
        banco.azione(lav["id"], "annulla", h=mio)


def test_a_rejected_project_leaves_nothing(client, master, banco, mio):
    conosce_la_base(client, master, banco)
    prima, sapeva = catalogo(client, master), sa(client, mio, banco)
    tk = proponi(client, mio, proposta(client, master, banco))
    assert decidi(client, master, tk, "rifiutata", motivazione="Troppo per te")["status"] == "respinta"
    assert catalogo(client, master) == prima and sa(client, mio, banco) == sapeva


def test_what_the_player_leaves_open_the_master_fills(client, master, banco, mio):
    corpo = proposta(client, master, banco, oggetto_id=None, quanti=2, pezzi=[{"nome": "Manico che non scivola", "descrizione": "Con del cuoio"}])
    tk = proponi(client, mio, corpo)
    avviso = fa(client, master, "get", f"{RL}/{tk['id']}/contesto")["avviso"]
    assert "l'oggetto di base" in avviso and "Manico che non scivola" in avviso
    assert "Manca ancora" in decidi(client, master, tk, atteso=422)["detail"]
    difetto = nuova(client, master, "passiva", "Manico che scivola")
    pieno = {**corpo, "oggetto_id": banco.base, "grado_richiesto": 5,
             "pezzi": [{**corpo["pezzi"][0], "abilita_id": banco.abilita, "statistica_id": banco.forza, "difficolta": 40, "difetto_id": difetto}]}
    out = decidi(client, master, tk, "accettata_modificata", contenuto=pieno)
    assert out["contenuto"]["oggetto_id"] is None  # la proposta resta com'era
    pezzi, progetti = catalogo(client, master)
    p, g = pezzi["Manico che non scivola"], progetti["Spada da duello"]
    assert (p["difficolta"], p["difetto_id"], g["grado_richiesto"], g["quanti"]) == (40, difetto, 5, 2)


def test_the_player_points_only_at_what_the_character_knows(client, master, p1, p2, banco, mio):
    altro = p2 if mio is p1 else p1
    scelte(client, altro, banco, 404)
    proponi(client, altro, proposta(client, master, banco), 404)
    ignota, mai_vista = nuova(client, master, "skill", "Arte segreta"), nuovo(client, master, nome="Corona del re morto")["id"]
    segreto = banco.pezzo("Lama che canta")
    s = scelte(client, mio, banco)
    nomi = {x["nome"] for v in s.values() for x in v if isinstance(x, dict)}
    assert {"Forgiare lame", "Ferro da bottega"} <= nomi and not nomi & {"Arte segreta", "Corona del re morto", "Lama che canta", "Corona"}
    uno = proposta(client, master, banco)["pezzi"][0]
    conosce_la_base(client, master, banco)
    for cambio in ({"oggetto_id": mai_vista}, {"pezzi": [{**uno, "abilita_id": ignota}]}, {"pezzi": [{"pezzo_id": segreto}]},
                   {"pezzi": [{**uno, "effetti": [{"cosa": "abilita", "abilita_id": ignota}]}]},
                   {"materiali": [{"oggetto_id": mai_vista}]}, {"pezzi": [{**uno, "difficolta": 1}]}, {"grado_richiesto": 1}):
        proponi(client, mio, proposta(client, master, banco, **cambio), 422)
    proponi(client, mio, proposta(client, master, banco))


def test_a_known_piece_is_reused_and_a_taken_name_waits_for_the_master(client, master, banco, mio):
    conosce_la_base(client, master, banco)
    noto = next(p for p in scelte(client, mio, banco)["pezzi"] if p["nome"] == "Lama e manico")["id"]
    banco.pezzo("Filo da rasoio")
    corpo = proposta(client, master, banco, pezzi=[{"pezzo_id": noto}, {"nome": "Filo da rasoio", "abilita_id": banco.abilita, "statistica_id": banco.forza}])
    tk = proponi(client, mio, corpo)  # il giocatore non sa che quel nome c'è già
    assert "Filo da rasoio" in fa(client, master, "get", f"{RL}/{tk['id']}/contesto")["avviso"]
    assert fa(client, mio, "get", f"{RL}/{tk['id']}/contesto")["avviso"] == ""
    decidi(client, master, tk, atteso=422)
    corpo["pezzi"][1]["nome"] = "Filo da barbiere"
    decidi(client, master, tk, "accettata_modificata", contenuto=corpo)
    assert [p["nome"] for p in catalogo(client, master)[1]["Spada da duello"]["pezzi"]] == ["Lama e manico", "Filo da barbiere"]


def test_a_failed_acceptance_writes_nothing(client, master, banco, mio):
    conosce_la_base(client, master, banco)
    tk = proponi(client, mio, proposta(client, master, banco))
    prima = catalogo(client, master)
    cattivo = {**tk["contenuto"], "materiali": [{"oggetto_id": 10 ** 9, "quantita": 1}]}
    decidi(client, master, tk, "accettata_modificata", 422, contenuto=cattivo)
    assert catalogo(client, master) == prima and fa(client, master, "get", f"{T}/{tk['id']}")["status"] == "aperta"


# ---------------------------------------------------------------- la creazione che diventa una ricetta

def creazione(client, master, b):
    p = b.pezzo()
    g = b.progetto(p)
    insegna(client, master, b, progetto_id=g, come="preset")
    return p, g


def test_a_creation_becomes_a_recipe_when_the_master_agrees(client, master, banco, mio, caso):
    p, g = creazione(client, master, banco)
    corpo = {"pg_id": banco.pid, "progetto_id": g}
    assert "a mano" in fa(client, mio, "post", f"{RL}/ricette", 422, **corpo)["detail"]
    assert scelte(client, mio, banco)["ricette"] == []
    banco.azione(finito(banco, caso, g, p)["id"], "concludi")
    assert scelte(client, mio, banco)["ricette"] == [g]
    proponi(client, mio, proposta(client, master, banco))  # chi ha una ricetta da chiedere propone lo stesso
    tk = fa(client, mio, "post", f"{RL}/ricette", 201, **corpo)
    fa(client, mio, "post", f"{RL}/ricette", 422, **corpo)  # una alla volta
    assert scelte(client, mio, banco)["ricette"] == []
    pr = catalogo(client, master)[1]["Spada buona"]
    assert tk["contenuto"]["grado_richiesto"] == min(pr["grado_suggerito"], 6)
    banco.apri(g, 422, h=mio, bottone=True)
    buona = next(q["id"] for q in fa(client, master, "get", f"{CAT}/pezzi")["scelte"]["qualita"] if q["nome"] == "Buono")
    decidi(client, master, tk, "accettata_modificata", contenuto={**tk["contenuto"], "grado_richiesto": 4, "qualita_id": buona})
    pr = catalogo(client, master)[1]["Spada buona"]
    assert (pr["grado_richiesto"], pr["qualita_nome"]) == (4, "Buono")
    assert sa(client, mio, banco)["progetti"][0]["come"] == "ricetta"
    assert banco.apri(g, h=mio, bottone=True)["stato"] == "concluso"


def test_the_starting_grade_never_shuts_out_who_made_it(client, master, banco, mio, caso):
    p = banco.pezzo(difficolta=1)
    g = banco.progetto(p)
    insegna(client, master, banco, progetto_id=g, come="preset")
    assert catalogo(client, master)[1]["Spada buona"]["grado_suggerito"] is None  # non ne è ancora uscito niente
    banco.azione(finito(banco, caso, g, p, stop=1)["id"], "concludi", rarita_id=rarita(client, master, "Leggendario"))
    assert catalogo(client, master)[1]["Spada buona"]["grado_suggerito"] > 6
    tk = fa(client, mio, "post", f"{RL}/ricette", 201, pg_id=banco.pid, progetto_id=g)
    assert tk["contenuto"]["grado_richiesto"] == 6


# ---------------------------------------------------------------- D691: la ricetta passa con un'offerta

def offri(client, h, da, a, g, atteso=201, **altro):
    return fa(client, h, "post", O, atteso, da={"tipo": "pg", "id": da}, a={"tipo": "pg", "id": a}, doni=[{"voce_id": g}], **altro)


def test_a_recipe_is_sold_with_an_offer_and_can_be_passed_on(client, master, p1, p2, banco, mio):
    altro = p2 if mio is p1 else p1
    eric = pg_id(client, master, "Eric")
    p, g = creazione(client, master, banco)
    offri(client, mio, banco.pid, eric, g, 403)  # un preset non si insegna
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    offri(client, mio, banco.pid, eric, g, 422, al_prezzo=True)
    corona = _oggetto("Corona")
    fa(client, master, "post", "/api/oggetti/dai", oggetto_id=corona, quantita=5, portatore={"tipo": "pg", "id": eric})
    prima = banco.ha(corona)
    o = offri(client, mio, banco.pid, eric, g, voci=[{"lato": "chiedi", "oggetto_id": corona, "quantita": 3}])
    assert (o["doni"][0]["nome"], o["doni"][0]["tipo_nome"]) == ("Spada buona", "Ricetta")
    doppia = offri(client, mio, banco.pid, eric, g)
    r = fa(client, altro, "post", f"{O}/{o['id']}", esito="accetta")
    assert any("ha imparato la ricetta" in x for x in r["note"]) and banco.ha(corona) == prima + 3
    s = sa(client, altro, banco, eric)["progetti"][0]
    assert (s["come"], s["da"]) == ("ricetta", "Kelvin") and sa(client, mio, banco)["progetti"][0]["come"] == "ricetta"
    assert "sa già" in fa(client, altro, "post", f"{O}/{doppia['id']}", 422, esito="accetta")["detail"]
    # chi l'ha comprata la insegna a sua volta, anche a un PNG
    npc = fa(client, master, "get", "/api/npcs")[0]["id"]
    o = fa(client, master, "post", O, 201, da={"tipo": "pg", "id": eric}, a={"tipo": "npc", "id": npc}, doni=[{"voce_id": g}])
    fa(client, master, "post", f"{O}/{o['id']}", esito="accetta")
    assert fa(client, master, "get", f"/api/lavori/conoscenza?tipo=npc&id={npc}")["progetti"][0]["da"] == "Eric"
    # chi impara da un PNG ne legge il nome che conosce
    g2 = banco.progetto(p, nome="Spada del maestro")
    fa(client, master, "post", "/api/lavori/conoscenza", 201, portatore={"tipo": "npc", "id": npc}, progetto_id=g2, come="ricetta")
    o = fa(client, master, "post", O, 201, da={"tipo": "npc", "id": npc}, a={"tipo": "pg", "id": banco.pid}, doni=[{"voce_id": g2}])
    noto = fa(client, mio, "get", f"{O}?pg_id={banco.pid}")[0]["da"]["nome"]
    fa(client, mio, "post", f"{O}/{o['id']}", esito="accetta")
    assert next(x for x in sa(client, mio, banco)["progetti"] if x["id"] == g2)["da"] == noto


def test_who_no_longer_knows_a_recipe_cannot_deliver_it(client, master, p1, p2, banco, mio):
    altro = p2 if mio is p1 else p1
    eric = pg_id(client, master, "Eric")
    _, g = creazione(client, master, banco)
    s = insegna(client, master, banco, progetto_id=g, come="ricetta")["progetti"][0]
    o = offri(client, mio, banco.pid, eric, g)
    client.delete(f"/api/lavori/conoscenza/{s['conoscenza_id']}", headers=master)
    fa(client, altro, "post", f"{O}/{o['id']}", 422, esito="accetta")
    with SessionLocal() as db:
        assert db.query(Conoscenza).filter_by(progetto_id=g).count() == 0
    offri(client, master, banco.pid, eric, g, 422)  # neanche il Master fa insegnare ciò che uno non sa


# ---------------------------------------------------------------- revisione 0163

def test_revision_0163_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import IntegrityError
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()

    def apri(tipo):
        with eng.begin() as c:
            c.execute(text("INSERT INTO tickets (author_id, kind, title, body, status, answer, messages, seen_by_author, decisione_tipo, "
                           "created_at, updated_at) VALUES (1, 'decisione', 't', '', 'aperta', '', '[]', 1, :t, 'x', 'x')"), {"t": tipo})
    with eng.begin() as c:
        c.execute(text("INSERT INTO users (id, username, display_name, role, password_hash, created_at) VALUES (1, 'a', 'a', 'giocatore', 'x', 'x')"))
    sposta("downgrade", "0162")
    with pytest.raises(IntegrityError):
        apri("lavoro")
    for _ in range(2):
        sposta("upgrade", "0163")
        apri("lavoro")
        apri("ricetta")
        sposta("downgrade", "0162")
        with eng.connect() as c:
            assert c.execute(text("SELECT count(*) FROM tickets WHERE kind <> 'contenuto'")).scalar() == 0
    eng.dispose()


# ---------------------------------------------------------------- D692: ciò che il catalogo non ha nasce con il progetto

def trappola(client, master, b, **campi) -> dict:
    """Un mestiere, un materiale, un oggetto di base e un'abilità che nel catalogo non ci sono."""
    return proposta(client, master, b, nome="Trappola a molla", oggetto_id=-3, materiali=[{"oggetto_id": -2, "quantita": 2}], pezzi=[
        {"nome": "Molla che scatta", "abilita_id": -1, "statistica_id": b.forza, "effetti": [{"cosa": "abilita", "abilita_id": -4}],
         "materiali": [{"oggetto_id": b.ferro, "quantita": 1}]}], **{"nuove": [
             {"id": -1, "tipo": "skill", "nome": " Ingegneria ", "descrizione": "Molle, leve e ingranaggi"},
             {"id": -2, "tipo": "oggetto", "nome": "Molla d'acciaio"}, {"id": -3, "tipo": "oggetto", "nome": "Trappola"},
             {"id": -4, "tipo": "attiva", "nome": "Scatta"}], **campi})


def voce(nome):
    from app.models import Voce
    with SessionLocal() as db:
        return [(v.id, v.sottotipo, v.stato) for v in db.query(Voce).filter_by(nome=nome)]


def test_a_new_craft_is_born_with_the_project_that_uses_it(client, master, banco, mio, caso):
    tk = proponi(client, mio, trappola(client, master, banco))
    assert not any(voce(n) for n in ("Ingegneria", "Molla d'acciaio", "Trappola", "Scatta"))
    k = fa(client, master, "get", f"{RL}/{tk['id']}/contesto")
    nasce = [v for e, v in k["righe"] if e == "Nasce nel catalogo"]
    assert k["avviso"] == "" and len(nasce) == 4 and "Molle, leve" in nasce[0] and "Ingegneria" in dict(map(tuple, k["righe"]))["Promessa"]
    c = tk["contenuto"]
    c["nuove"][0]["somiglia"] = [{"abilita_id": banco.abilita, "legame": "compatibili"}]
    r = decidi(client, master, tk, "accettata_modificata", contenuto=c)["esito"]["risultato"]
    assert {x["nome"] for x in r["nate"]} == {"Ingegneria", "Molla d'acciaio", "Trappola", "Scatta"}
    ing = next(x["id"] for x in r["nate"] if x["tipo"] == "skill")
    pezzi, progetti = catalogo(client, master)
    p, g = pezzi["Molla che scatta"], progetti["Trappola a molla"]
    assert p["abilita_id"] == ing and p["effetti"][0]["nome"] == "Scatta" and g["oggetto_nome"] == "Trappola"
    assert [m["nome"] for m in g["materiali"]] == ["Molla d'acciaio"]
    assert voce("Ingegneria")[0][1:] == ("skill", "definita") and voce("Scatta")[0][1:] == ("attiva", "abbozzo")
    legami = fa(client, master, "get", f"{CAT}/pezzi")["compatibilita"]
    assert [x["legame"] for x in legami if ing in (x["abilita_id"], x["altra_id"])] == ["compatibili"]
    # il personaggio lavora con un mestiere che un attimo prima non esisteva
    fa(client, master, "post", "/api/oggetti/dai", oggetto_id=g["materiali"][0]["oggetto_id"], quantita=2, portatore={"tipo": "pg", "id": banco.pid})
    assert banco.apri(r["progetto_id"], h=mio)["stato"] == "in_corso"
    fa(client, master, "get", f"{RL}/{tk['id']}/contesto")


def test_a_craft_that_exists_is_used_and_not_doubled(client, master, banco, mio):
    ing = nuova(client, master, "skill", "Ingegneria")
    meccanica = nuova(client, master, "skill", "Ingegneria navale")
    fa(client, master, "put", f"{CAT}/compatibilita", righe=[{"abilita_id": ing, "altra_id": meccanica, "legame": "gemelle"}])
    tk = proponi(client, mio, trappola(client, master, banco))
    assert "C'è già" not in str(fa(client, mio, "get", f"{RL}/{tk['id']}/contesto"))  # al giocatore non si dice
    k = fa(client, master, "get", f"{RL}/{tk['id']}/contesto")
    assert "Ingegneria" in dict(map(tuple, k["righe"]))["C'è già nel catalogo"] and k["avviso"] == ""
    c = tk["contenuto"]
    c["nuove"][0]["somiglia"] = [{"abilita_id": meccanica, "legame": "diverse"}]
    r = decidi(client, master, tk, "accettata_modificata", contenuto=c)["esito"]["risultato"]
    assert len(voce("Ingegneria")) == 1 and "Ingegneria" not in {x["nome"] for x in r["nate"]}
    assert catalogo(client, master)[0]["Molla che scatta"]["abilita_id"] == ing
    assert [x["legame"] for x in fa(client, master, "get", f"{CAT}/pezzi")["compatibilita"]] == ["gemelle"]  # già giudicata


def test_a_name_close_to_another_is_shown_to_the_master(client, master, banco, mio):
    nuova(client, master, "skill", "Ingegnere")
    tk = proponi(client, mio, trappola(client, master, banco))
    assert "nomi vicini: Ingegnere" in str(fa(client, master, "get", f"{RL}/{tk['id']}/contesto"))
    assert "Ingegnere" not in str(fa(client, mio, "get", f"{RL}/{tk['id']}/contesto"))


def test_new_entries_leave_nothing_when_refused_or_failed(client, master, banco, mio):
    nomi = ("Ingegneria", "Molla d'acciaio", "Trappola", "Scatta")
    tk = proponi(client, mio, trappola(client, master, banco))
    cattivo = {**tk["contenuto"], "requisiti": [{"statistica_id": 10 ** 9, "valore": 1}]}
    decidi(client, master, tk, "accettata_modificata", 422, contenuto=cattivo)
    assert not any(voce(n) for n in nomi)
    decidi(client, master, tk, "rifiutata")
    assert not any(voce(n) for n in nomi)


def test_what_a_new_entry_cannot_be_is_refused(client, master, banco, mio):
    base = trappola(client, master, banco)
    n = base["nuove"]
    for nuove in ([], n[:3], [*n, n[0]], [{**n[0], "tipo": "passiva"}, *n[1:]], [{**n[0], "id": 5}, *n[1:]],
                  [{**n[0], "nome": "  "}, *n[1:]], [*n[:2], {**n[2], "nome": "molla d'acciaio"}, n[3]],
                  [{**n[0], "somiglia": [{"abilita_id": banco.abilita, "legame": "gemelle"}]}, *n[1:]]):
        proponi(client, mio, {**base, "nuove": nuove}, 422)
    tk = proponi(client, mio, {**base, "nuove": [*n, {"id": -9, "tipo": "skill", "nome": "Mai usata"}]})
    assert "Mai usata" not in str(tk["contenuto"])


def test_a_flaw_the_master_invents_stays_secret(client, master, banco, mio):
    tk = proponi(client, mio, trappola(client, master, banco))
    c = tk["contenuto"]
    c["pezzi"][0]["difetto_id"] = -9
    c["nuove"].append({"id": -9, "tipo": "passiva", "nome": "Molla lenta"})
    decidi(client, master, tk, "accettata_modificata", contenuto=c)
    assert catalogo(client, master)[0]["Molla che scatta"]["difetto_id"] == voce("Molla lenta")[0][0]
    for r in (fa(client, mio, "get", f"{T}/{tk['id']}"), fa(client, mio, "get", f"{RL}/{tk['id']}/contesto")):
        assert "Molla lenta" not in str(r) and "Ingegneria" in str(r)
