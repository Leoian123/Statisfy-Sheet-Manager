"""D715, D715-T (revisione 0177): la copia di un oggetto porta i suoi status con le regole di ogni status.

Gli accumuli si sommano, alla soglia si trasforma, un ramo si pulisce, due status che si combinano aprono una richiesta, alla
scadenza ne arriva un altro. Un'abilità si usa su un oggetto anche in uno scontro, e «Annulla» rimette tutto. Chi ha messo uno
status lo vede; gli altri se la loro Lettura basta, o se il Master glielo mostra."""
import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import istantanee, tempo, visione
from app.db import SessionLocal
from app.mech_templates import M
from app.models import Character, Npc, OggettoIstanza, Portatore, StatusIstanza, Ticket
from test_d127_d130 import crea_status
from test_d699_manuale import _oggetto
from test_d714_status_su_una_copia import _addosso, _dai, _metti, _morso, _su, _sulla_scheda, _trappola, _usa
from test_missioni_1c import _annulla
from test_presenti import ERIC, KELVIN, _ok
from test_status import regola

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
S = "/api/scontri"


def _stato(copia) -> list[tuple[int, int, float, int | None]]:
    with SessionLocal() as db:
        return [(r.status_id, r.stack, r.valore, r.durata_s) for r in _su(db, copia)]


def _libro(client, master, nome="Libro di prova", **kw) -> int:
    return _dai(client, master, _oggetto(client, master, nome), **kw)


def _abilita(client, master, azione, nome, pg=KELVIN, **kw) -> dict:
    mech = M({"trigger": {"evento": "al_lancio"}, "bersaglio": {"lato": "oggetto"}, "azione": azione, **kw.pop("effetto", {})},
             tipo="skill", mp=0, tiro_colpire=False, **kw)
    return dai_abilita(client, master, pg, nome, mech)


def _applica(client, master, sid, nome="Avvelena", stack=1, **kw) -> dict:
    return _abilita(client, master, {"op": "status_applica", "applicazione": {"status_id": sid, "stack": stack}}, nome, **kw)


# ---------------------------------------------------------------- le regole di ogni status

def test_una_tossina_si_somma_e_alla_soglia_diventa_altro(client, master):
    morso = _morso(client, master, "Bava")
    letale = crea_status(client, master, nome="Lama letale", concessioni=[{"oggetto_id": morso, "vincolata": True, "vale_se": "posseduto"}])["id"]
    tossina = crea_status(client, master, nome="Tossina", stack_max=5, soglia=3, diventa_id=letale)["id"]
    copia = _libro(client, master, "Lama di prova")
    _metti(client, master, copia, tossina, durata_s=600, valore=4)
    _metti(client, master, copia, tossina, durata_s=100, valore=2)
    ((s, stack, _, durata),) = _stato(copia)
    assert (s, stack, durata) == (tossina, 2, 600)  # si somma, e resta la durata più lunga
    assert not _addosso()
    _metti(client, master, copia, tossina)
    assert [x[0] for x in _stato(copia)] == [letale] and _addosso() == {morso}


def test_come_su_una_persona(client, master):
    """Gli stessi tre gesti su una copia e su un PG lasciano la stessa cosa."""
    sid = crea_status(client, master, nome="Patina", stack_max=2)["id"]
    copia = _libro(client, master)
    for kw in ({"durata_s": 60, "valore": 3}, {"durata_s": 90, "valore": 1}, {"valore": 5, "stack": 2}):
        _metti(client, master, copia, sid, **kw)
        _ok(client.post(f"/api/status/portatori/pg/{KELVIN}", json={"status": sid, **kw}, headers=master), 201)
    with SessionLocal() as db:
        suo = [(r.status_id, r.stack, r.valore, r.durata_s) for r in db.scalars(select(StatusIstanza).where(
            StatusIstanza.portatore_id == db.get(Character, KELVIN).portatore_id, StatusIstanza.status_id == sid))]
    assert _stato(copia) == suo and suo[0][1] == 2


def test_un_abilita_pulisce_il_ramo_e_una_dissolve(client, master):
    veleno = crea_status(client, master, nome="Veleni di prova")["id"]
    figlio = crea_status(client, master, nome="Cicuta", parent_id=veleno)["id"]
    altro = crea_status(client, master, nome="Runa")["id"]
    copia = _libro(client, master)
    _metti(client, master, copia, figlio), _metti(client, master, copia, altro)
    via = _abilita(client, master, {"op": "status_rimuovi", "status": f"voce:{veleno}"}, "Pulisci")
    r = _usa(client, master, via["chiave"], copia)
    assert [x[0] for x in _stato(copia)] == [altro] and any("ora ha Runa" in e for e in r["eventi"])
    dissolvi = _abilita(client, master, {"op": "dispel", "modo": "cattivi"}, "Dissolvi")
    _usa(client, master, dissolvi["chiave"], copia)
    assert not _stato(copia)


def test_due_status_che_si_combinano_aprono_una_richiesta(client, master):
    a, b, c = (crea_status(client, master, nome=n)["id"] for n in ("Olio di prova", "Scintilla di prova", "Lama ardente"))
    regola(client, master, "Olio di prova", "Scintilla di prova", "Lama ardente")
    copia = _libro(client, master)
    _metti(client, master, copia, a, durata_s=600, occulta=None), _metti(client, master, copia, b, durata_s=600)
    with SessionLocal() as db:
        (t,) = db.scalars(select(Ticket).where(Ticket.decisione_tipo == "combinazione_status"))
        assert t.contenuto["copia_id"] == copia and "Libro di prova" in t.title
        tid = t.id
    _ok(client.post(f"/api/tickets/{tid}/decisione", json={"esito": "accettata"}, headers=master))
    assert [x[0] for x in _stato(copia)] == [c]
    with SessionLocal() as db:
        (r,) = _su(db, copia)
        assert (r.visibile_al_giocatore, r.occulta) == (False, None)  # nascosto quanto il più nascosto dei due


def test_alla_scadenza_arriva_sulla_stessa_copia(client, master):
    morso = _morso(client, master, "Muffa")
    dopo = crea_status(client, master, nome="Marcio", concessioni=[{"oggetto_id": morso, "vincolata": True, "vale_se": "posseduto"}])["id"]
    prima = crea_status(client, master, nome="Umido", alla_scadenza={"status_id": dopo, "durata_s": 500})["id"]
    copia = _libro(client, master)
    _metti(client, master, copia, prima, durata_s=100, occulta=30)
    from app import oggetti
    with SessionLocal() as db:
        oggetti.passa_cariche(db, db.get(Character, KELVIN), 140)
        db.commit()
        (r,) = _su(db, copia)
        assert (r.status_id, r.durata_s, r.occulta) == (dopo, 460, 30)
    assert _addosso() == {morso}


def test_buttata_la_copia_non_resta_niente(client, master):
    copia = _libro(client, master)
    _metti(client, master, copia, _trappola(client, master)[0])
    with SessionLocal() as db:
        pid = db.get(OggettoIstanza, copia).suo_portatore_id
        assert db.get(Portatore, pid).tipo == "copia"
    _ok(client.delete(f"/api/oggetti/istanze/{copia}", headers=master))
    with SessionLocal() as db:
        assert db.get(Portatore, pid) is None and not list(db.scalars(select(StatusIstanza).where(StatusIstanza.portatore_id == pid)))


def test_chi_legge_il_passato_di_un_png_trova_gli_status_delle_sue_copie(client, master):
    sid = _trappola(client, master, "posseduto")[0]
    with SessionLocal() as db:
        nid = db.scalar(select(Npc.id).order_by(Npc.id))
    oid = _oggetto(client, master, "Libro del PNG")
    copia = _ok(client.post("/api/oggetti/dai", json={"oggetto_id": oid, "portatore": {"tipo": "npc", "id": nid}}, headers=master))["ids"][0]
    _metti(client, master, copia, sid)
    from app import oggetti, registro
    from app.models import Istantanea
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        foto = Istantanea(portatore_id=n.portatore_id, da=tempo.ora_di_gioco(db), a=tempo.ora_di_gioco(db) + 10,
                          stato=istantanee.fotografa(db, n))
        oggetti.togli(db, copia, causa=registro.Causa("master"))
        assert not _su(db)
        istantanee.rimetti(db, n, foto)
        assert [r.status_id for r in _su(db, copia)] == [sid]
        db.rollback()


# ---------------------------------------------------------------- in uno scontro

def _scontro(client, master) -> dict:
    return _ok(client.post(S, json={"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1, "level": 1}],
                                    "tiri": {"ini:p1": 20}}, headers=master))


def _agisci(client, h, s, ab, oggetto=None, atteso=200, attore="p1", dove="azione", **kw) -> dict:
    corpo = {"attore": attore, "abilita": ab["chiave"], **({"oggetto": oggetto} if oggetto is not None else {}),
             **({} if dove == "anteprima" else {"version": s["version"]}), **kw}
    return _ok(client.post(f"{S}/{s['id']}/{dove}", json=corpo, headers=h), atteso)


def test_in_uno_scontro_si_usa_su_un_oggetto_e_annulla_lo_rimette(client, master):
    p1 = login(client, "giocatore1")
    trappola, morso = _trappola(client, master, "posseduto")
    copia, di_eric = _libro(client, master), _libro(client, master, "Libro di Eric", pg=ERIC)
    ab = _applica(client, master, trappola)
    s = _scontro(client, master)
    vista = _ok(client.get(f"{S}/attivo", headers=p1))["scontro"]
    assert copia in [o["id"] for o in vista["oggetti"]["p1"]] and "p2" not in vista["oggetti"]
    assert next(a for a in vista["state"]["combattenti"]["p1"]["abilita"] if a["id"] == ab["chiave"])["su_oggetto"]
    assert "quale oggetto" in _agisci(client, p1, s, ab, atteso=422)["detail"]
    assert "con sé" in _agisci(client, p1, s, ab, di_eric, atteso=422)["detail"]
    _agisci(client, p1, s, ab, copia, dove="anteprima")
    assert not _stato(copia)
    s = _agisci(client, p1, s, ab, copia)
    assert [x[0] for x in _stato(copia)] == [trappola] and _addosso() == {morso}
    assert any("Pagine avvelenate" in r["t"] for r in s["state"]["registro"]) and "oggetti" not in s["state"]
    # chi non agisce legge il gesto, non quale status è
    p2 = login(client, "giocatore2")
    letto = [r["t"] for r in _ok(client.get(f"{S}/attivo", headers=p2))["scontro"]["state"]["registro"]]
    assert not any("Pagine avvelenate" in t for t in letto)
    s = _annulla(client, master, s)
    assert not _stato(copia) and not _addosso()


def test_in_uno_scontro_di_una_pila_se_ne_segna_una_e_annulla_la_riunisce(client, master):
    trappola, _ = _trappola(client, master, "posseduto")
    oid = _ok(client.post("/api/catalogo/oggetti", json={"nome": "Pergamena di prova", "impilabile": True}, headers=master), 201)["id"]
    pila = _dai(client, master, oid, quantita=3)
    ab = _applica(client, master, trappola)
    pile = lambda: sorted(r for r in _quante(oid))  # noqa: E731
    s = _agisci(client, master, _scontro(client, master), ab, pila, forza=True)
    assert pile() == [1, 2] and not _stato(pila)
    _annulla(client, master, s)
    assert pile() == [3] and not _stato(pila)


def _quante(oid) -> list[int]:
    with SessionLocal() as db:
        return list(db.scalars(select(OggettoIstanza.quantita).where(OggettoIstanza.oggetto_id == oid)))


def test_un_lancio_che_dura_arriva_sull_oggetto_scelto(client, master):
    trappola, _ = _trappola(client, master, "posseduto")
    copia = _libro(client, master)
    ab = _applica(client, master, trappola, "Incidi", durata={"tipo": "canalizzato", "turni": 1})
    s = _agisci(client, master, _scontro(client, master), ab, copia, forza=True)
    assert not _stato(copia)
    for _ in range(4):
        s = _ok(client.post(f"{S}/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
    assert [x[0] for x in _stato(copia)] == [trappola]


def test_se_l_oggetto_sparisce_prima_il_lancio_finisce_nel_vuoto(client, master):
    trappola, _ = _trappola(client, master, "posseduto")
    copia = _libro(client, master)
    ab = _applica(client, master, trappola, "Incidi", durata={"tipo": "canalizzato", "turni": 1})
    s = _agisci(client, master, _scontro(client, master), ab, copia, forza=True)
    _ok(client.delete(f"/api/oggetti/istanze/{copia}", headers=master))
    for _ in range(4):
        s = _ok(client.post(f"{S}/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
    assert any("l'oggetto non c'è più" in r["t"] for r in s["state"]["registro"])


def test_una_spada_che_concede_terremoto_lo_da_in_combattimento(client, master):
    """L'abilità attiva che arriva da un oggetto, o da uno status messo sopra, si usa nello scontro come ogni altra."""
    mech = M({"trigger": {"evento": "al_lancio"}, "bersaglio": {"lato": "nemico", "forma": "area"},
              "azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 10, "max": 10, "tipo": "puro"}}, tipo="skill", mp=0, tiro_colpire=False)
    aid = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": "Terremoto di prova", "mech": mech}, headers=master), 201)["id"]
    runa = crea_status(client, master, nome="Runa del terremoto", concessioni=[{"oggetto_id": aid, "vincolata": True, "vale_se": "indossato"}])["id"]
    slot = _ok(client.get("/api/catalogo/oggetti", headers=master))["slot"][0]["key"]
    oid = _ok(client.post("/api/catalogo/oggetti", json={"nome": "Spada di prova", "slot": [[slot]]}, headers=master), 201)["id"]
    copia = _dai(client, master, oid)
    _metti(client, master, copia, runa)
    _ok(client.post(f"/api/oggetti/istanze/{copia}/indossa", json={}, headers=master))
    s = _scontro(client, master)
    a = next(a for a in s["state"]["combattenti"]["p1"]["abilita"] if a["nome"] == "Terremoto di prova")
    hp = s["state"]["combattenti"]["n1"]["hp"]
    s = _agisci(client, master, s, {"chiave": a["id"]}, bersagli=["n1"], forza=True)
    assert s["state"]["combattenti"]["n1"]["hp"] < hp


# ---------------------------------------------------------------- chi lo vede

def test_lo_vede_chi_l_ha_messo_anche_quando_la_copia_passa_di_mano(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    trappola, _ = _trappola(client, master)
    copia = _libro(client, master)
    _usa(client, p1, _applica(client, master, trappola)["chiave"], copia)
    with SessionLocal() as db:
        (r,) = _su(db, copia)
        r.visibile_al_giocatore, r.occulta = False, None
        db.commit()
        rid = r.id
        g = lambda pg: visione.grado(db, db.get(Character, pg), db.get(StatusIstanza, rid))  # noqa: E731
        assert (g(KELVIN), g(ERIC)) == (visione.ESATTO, visione.NULLA)
    _ok(client.post(f"/api/oggetti/istanze/{copia}/sposta", json={"portatore": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert not _sulla_scheda(client, p2, copia, ERIC)
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": ERIC}, "dato": {"tipo": "status", "id": rid},
                                         "campo": "", "grado": visione.ESATTO}, headers=master))
    assert [x["status_id"] for x in _sulla_scheda(client, p2, copia, ERIC)] == [trappola]


def test_su_una_persona_la_lettura_non_scopre_uno_status_nascosto(client, master):
    """D53, D372: `occulta` vale solo per gli oggetti."""
    sid = _morso(client, master)
    _ok(client.post(f"/api/status/portatori/pg/{KELVIN}", json={"status": sid, "visibile": False}, headers=master), 201)
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        r = db.scalar(select(StatusIstanza).where(StatusIstanza.portatore_id == k.portatore_id, StatusIstanza.status_id == sid))
        assert r.occulta is None and visione.grado(db, k, r) == visione.NULLA
