"""D714, D714-T (revisione 0176): uno status messo su una copia sola.

Non fa nulla all'oggetto: ciò che concede va a chi ha, indossa o studia quella copia. Ce lo mette il Master, o un personaggio
con un'abilità che agisce su un oggetto; chi ha la copia se ne accorge se la sua Lettura arriva a quanto è nascosto."""
import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import concessioni, oggetti, rules, visione
from app.db import SessionLocal
from app.models import Character, OggettoIstanza, OggettoIstanzaStatus, PgAbilita, StatusIstanza, Voce
from app.mech_templates import M
from test_d127_d130 import crea_status
from test_d541_recupero import ORA, _presente, _routine
from test_d699_manuale import _oggetto
from test_d703_trappole import PCT, _turni_per_cadere, _vita
from test_presenti import ERIC, GIORNO, KELVIN, _ok
from test_routine_esiti import _salta

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
R = "/api/routine"


def _morso(client, master, nome="Morso", **kw) -> int:
    return crea_status(client, master, nome=nome, tipo_danno="puro", flags=["tick_danno", "tick_percento"], **kw)["id"]


def _trappola(client, master, vale_se="studiato", *, vincolata=True, nome="Pagine avvelenate", **riga) -> tuple[int, int]:
    """(lo status che si mette sulla copia, ciò che fa a chi la usa)."""
    morso = _morso(client, master, f"Morso di «{nome}»")
    parametri = {"valore": PCT}
    r = crea_status(client, master, nome=nome, concessioni=[
        {"oggetto_id": morso, "vincolata": vincolata, "parametri": parametri, "vale_se": vale_se, **riga}])
    return r["id"], morso


def _dai(client, master, oid, pg=KELVIN, quantita=1) -> int:
    return _ok(client.post("/api/oggetti/dai", json={"oggetto_id": oid, "portatore": {"tipo": "pg", "id": pg}, "quantita": quantita},
                           headers=master))["ids"][0]


def _metti(client, master, copia, status, atteso=201, **kw) -> dict:
    return _ok(client.post(f"/api/oggetti/istanze/{copia}/status", json={"status_id": status, **kw}, headers=master), atteso)


def _addosso(pg=KELVIN) -> set[int]:
    with SessionLocal() as db:
        return {x["status_id"] for x in concessioni.status_vincolati(db, db.get(Character, pg))}


def _sulla_scheda(client, h, copia, pg=KELVIN) -> list[dict]:
    c = _ok(client.get(f"/api/characters/{pg}", headers=h))
    return next(x for x in c["oggetti"] if x["id"] == copia).get("status") or []


def _studio(client, master, oid, copia=None, **kw) -> dict:
    with SessionLocal() as db:
        aid = db.scalar(select(PgAbilita.abilita_id).join(Voce, Voce.id == PgAbilita.abilita_id).where(Voce.nome == "Studio di prova"))
    aid = aid or dai_abilita(client, master, KELVIN, "Studio di prova")["abilita_id"]
    return _routine(client, master, [{"abilita_id": aid, "oggetto_id": oid, "copia_id": copia, "durata_s": ORA}], **kw)


def test_la_trappola_su_una_copia_colpisce_solo_chi_studia_quella(client, master):
    trappola, morso = _trappola(client, master)
    oid = _oggetto(client, master, "Libro di prova")
    copia = _dai(client, master, oid)
    _metti(client, master, copia, trappola)
    assert not _addosso()  # averla non basta: vale mentre la si studia
    r = _studio(client, master, oid)  # una copia non sua
    _vita(_vita()[1])
    e = _salta(client, master, _presente() + GIORNO)
    assert e["caduta"] is None and _vita()[0] == _vita()[1]
    assert client.delete(f"{R}/{r['id']}", headers=master).status_code == 204
    r = _studio(client, master, oid, copia, prossima_ora=_presente() + ORA)
    assert r["passi"][0]["copia_id"] == copia and r["passi"][0]["copia_persa"] is None and "la sua copia" in r["passi"][0]["testo"]
    p0 = _presente()
    e = _salta(client, master, p0 + GIORNO)
    assert "resta a terra" in e["caduta"] and _presente() == p0 + ORA + _turni_per_cadere() * rules.turno_secondi()
    assert not _addosso()  # finito lo studio, non c'è più


def test_una_spada_maledetta_vale_mentre_e_indossata_e_passa_con_la_copia(client, master):
    trappola, morso = _trappola(client, master, "indossato", nome="Lama maledetta")
    slot = _ok(client.get("/api/catalogo/oggetti", headers=master))["slot"][0]["key"]
    oid = _ok(client.post("/api/catalogo/oggetti", json={"nome": "Lama di prova", "slot": [[slot]]}, headers=master), 201)["id"]
    copia, sana = _dai(client, master, oid), _dai(client, master, oid)
    _metti(client, master, copia, trappola)
    assert not _addosso()
    _ok(client.post(f"/api/oggetti/istanze/{sana}/indossa", json={}, headers=master))
    assert not _addosso()
    _ok(client.post(f"/api/oggetti/istanze/{copia}/indossa", json={}, headers=master))
    assert _addosso() == {morso}
    _ok(client.post(f"/api/oggetti/istanze/{copia}/sposta", json={"portatore": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert not _addosso() and not _addosso(ERIC)
    _ok(client.post(f"/api/oggetti/istanze/{copia}/indossa", json={}, headers=master))
    assert _addosso(ERIC) == {morso}
    with SessionLocal() as db:
        rid = db.scalar(select(OggettoIstanzaStatus.id).where(OggettoIstanzaStatus.copia_id == copia))
    _ok(client.delete(f"/api/oggetti/status/{rid}", headers=master))
    assert not _addosso(ERIC)


def test_lo_stesso_status_addosso_e_su_una_copia_sono_due_cose(client, master):
    """Ciò che vale per chi lo ha addosso non arriva dalla copia, e il contrario."""
    su_copia, su_persona = _morso(client, master, "Per chi la ha"), _morso(client, master, "Per chi è colpito")
    sid = crea_status(client, master, nome="Doppio", concessioni=[
        {"oggetto_id": su_copia, "vincolata": True, "vale_se": "posseduto"}, {"oggetto_id": su_persona, "vincolata": True}])["id"]
    d = next(x for x in _ok(client.get("/api/status", headers=master))["status"] if x["id"] == sid)
    assert [c["vale_se"] for c in d["concessioni"]] == ["posseduto", None]
    oid = _oggetto(client, master, "Amuleto di prova")
    copia = _dai(client, master, oid)
    _metti(client, master, copia, sid)
    assert _addosso() == {su_copia}
    r = _ok(client.post(f"/api/status/portatori/pg/{KELVIN}", json={"status": sid}, headers=master), 201)
    assert _addosso() == {su_copia, su_persona}
    _ok(client.delete(f"/api/oggetti/istanze/{copia}", headers=master))
    assert _addosso() == {su_persona}
    _ok(client.delete(f"/api/status/istanze/{next(x["id"] for x in r["status"] if x["status_id"] == sid)}", headers=master))
    assert not _addosso()


def test_una_catena_da_una_copia_arriva_fino_in_fondo(client, master):
    """La copia concede a chi la ha lo stesso status che porta: da lì vale anche ciò che dà a chi lo ha addosso."""
    fondo = _morso(client, master, "In fondo")
    sid = crea_status(client, master, nome="Contagio", concessioni=[{"oggetto_id": fondo, "vincolata": True}])["id"]
    porta = crea_status(client, master, nome="Panno infetto", parent_id=sid,
                        concessioni=[{"oggetto_id": sid, "vincolata": True, "vale_se": "posseduto"}])["id"]
    copia = _dai(client, master, _oggetto(client, master, "Panno di prova"))
    _metti(client, master, copia, porta)
    assert _addosso() == {sid, fondo}


def test_una_consegna_scatta_una_volta_sola_per_persona(client, master):
    trappola, morso = _trappola(client, master, "posseduto", vincolata=False, limite_consegne=1, nome="Ago nella serratura")
    oid = _oggetto(client, master, "Scrigno di prova")
    copia = _dai(client, master, oid, ERIC)
    _metti(client, master, copia, trappola)
    muovi = lambda pg: _ok(client.post(f"/api/oggetti/istanze/{copia}/sposta", json={"portatore": {"tipo": "pg", "id": pg}}, headers=master))  # noqa: E731
    muovi(KELVIN), muovi(ERIC), muovi(KELVIN)
    with SessionLocal() as db:
        n = {pg: len(list(db.scalars(select(StatusIstanza).where(StatusIstanza.portatore_id == db.get(Character, pg).portatore_id,
                                                                 StatusIstanza.status_id == morso)))) for pg in (KELVIN, ERIC)}
    assert n == {KELVIN: 1, ERIC: 1}


def test_di_una_pila_si_segna_una_copia_sola_e_sta_per_conto_suo(client, master):
    trappola, _ = _trappola(client, master)
    oid = _ok(client.post("/api/catalogo/oggetti", json={"nome": "Pergamena di prova", "impilabile": True}, headers=master), 201)["id"]
    pila = _dai(client, master, oid, quantita=3)
    segnata = _metti(client, master, pila, trappola)["id"]
    assert segnata != pila
    assert _dai(client, master, oid, quantita=2) == pila  # le nuove vanno nella pila, non sulla copia segnata
    for pg in (ERIC, KELVIN):  # passa di mano senza confondersi con la pila
        r = _ok(client.post(f"/api/oggetti/istanze/{segnata}/sposta", json={"portatore": {"tipo": "pg", "id": pg}}, headers=master))
        assert r["id"] == segnata
    with SessionLocal() as db:
        assert (db.get(OggettoIstanza, pila).quantita, db.get(OggettoIstanza, segnata).quantita) == (4, 1)


def test_chi_se_ne_accorge(client, master):
    p1 = login(client, "giocatore1")
    trappola, _ = _trappola(client, master)
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    with SessionLocal() as db:
        lettura = int(visione.derivata(db, db.get(Character, KELVIN), "lettura"))
    rid = _metti(client, master, copia, trappola, occulta=lettura + 1)["a"]["istanze"][-1]["status"][0]["id"]
    assert not _sulla_scheda(client, p1, copia)
    (m,) = _sulla_scheda(client, master, copia)
    assert m["vista"] is False and m["occulta"] == lettura + 1 and m["messo_da"] is None
    _ok(client.patch(f"/api/oggetti/status/{rid}", json={"occulta": lettura}, headers=master))
    (v,) = _sulla_scheda(client, p1, copia)
    assert v["nome"] == "Pagine avvelenate" and not {"occulta", "vista", "messo_da"} & v.keys()
    _ok(client.patch(f"/api/oggetti/status/{rid}", json={"occulta": None}, headers=master))
    assert not _sulla_scheda(client, p1, copia)
    # mettere, cambiare e togliere a mano sono del Master
    for r in (client.post(f"/api/oggetti/istanze/{copia}/status", json={"status_id": trappola}, headers=p1),
              client.patch(f"/api/oggetti/status/{rid}", json={"occulta": 0}, headers=p1),
              client.delete(f"/api/oggetti/status/{rid}", headers=p1)):
        assert r.status_code == 403


def test_il_tempo_la_consuma(client, master):
    trappola, morso = _trappola(client, master, "posseduto")
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    _metti(client, master, copia, trappola, durata_s=100)
    assert _addosso() == {morso}
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        oggetti.passa_cariche(db, pg, 40)
        assert db.scalar(select(OggettoIstanzaStatus.durata_s)) == 60
        oggetti.passa_cariche(db, pg, 60)
        db.commit()
        assert db.scalar(select(OggettoIstanzaStatus)) is None
    assert not _addosso()


def test_lo_stesso_status_messo_due_volte_non_si_somma(client, master):
    trappola, _ = _trappola(client, master)
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    _metti(client, master, copia, trappola, occulta=20, durata_s=500)
    (s,) = _metti(client, master, copia, trappola, occulta=0)["a"]["istanze"][-1]["status"]
    assert (s["occulta"], s["durata_s"]) == (0, None)


def test_senza_nulla_da_dare_lo_dice(client, master):
    sid = _morso(client, master)
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    assert "qui non fa niente" in _metti(client, master, copia, sid)["note"][-1]
    _metti(client, master, copia, 999999, 422)
    _metti(client, master, 999999, sid, 404)


def test_annulla_rimette_la_copia_con_i_suoi_status(client, master):
    trappola, morso = _trappola(client, master, "posseduto")
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    _metti(client, master, copia, trappola, occulta=7, durata_s=500)
    from app import registro
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        foto = oggetti.fotografa(db, pg)
        oggetti.togli(db, copia, causa=registro.Causa("master"))
        db.commit()
        assert db.scalar(select(OggettoIstanzaStatus)) is None
        db.expunge_all()
        oggetti.ripristina(db, db.get(Character, KELVIN), foto)
        db.commit()
        r = db.scalar(select(OggettoIstanzaStatus))
        assert (r.copia_id, r.status_id, r.occulta, r.durata_s) == (copia, trappola, 7, 500)
    assert _addosso() == {morso}


# ---------------------------------------------------------------- un'abilità che agisce su un oggetto

def _abilita(client, master, status_id, op="status_applica", nome="Avvelena") -> dict:
    azione = {"op": op, "applicazione": {"status_id": status_id}} if op == "status_applica" else {"op": op, "status": f"voce:{status_id}"}
    mech = M({"trigger": {"evento": "al_lancio"}, "bersaglio": {"lato": "oggetto"}, "azione": azione}, tipo="skill", mp=0,
             tiro_colpire=False)
    return dai_abilita(client, master, KELVIN, nome, mech)


def _usa(client, h, chiave, oggetto=None, modo="applica", atteso=200) -> dict:
    return _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": KELVIN}, "abilita": chiave, "modo": modo,
                                               **({"oggetto": oggetto} if oggetto is not None else {})}, headers=h), atteso)


def test_un_personaggio_mette_uno_status_su_cio_che_ha_con_se(client, master):
    p1 = login(client, "giocatore1")
    trappola, morso = _trappola(client, master, "posseduto")
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    di_eric = _dai(client, master, _oggetto(client, master, "Libro di Eric"), ERIC)
    ab = _abilita(client, master, trappola)
    lista = _ok(client.get(f"/api/gesto/abilita?tipo=pg&id={KELVIN}", headers=p1))
    a = next(x for x in lista["abilita"] if x["id"] == ab["chiave"])
    assert a["su_oggetto"] and a["max_bersagli"] == 0 and copia in [o["id"] for o in lista["oggetti"]]
    assert "quale oggetto" in _usa(client, p1, ab["chiave"], atteso=422)["detail"]
    assert "con sé" in _usa(client, p1, ab["chiave"], di_eric, atteso=422)["detail"]
    _usa(client, p1, ab["chiave"], copia, modo="stima")
    with SessionLocal() as db:
        assert db.scalar(select(OggettoIstanzaStatus)) is None  # la stima non scrive
        furtivita = int(visione.derivata(db, db.get(Character, KELVIN), "furtivita"))
    r = _usa(client, p1, ab["chiave"], copia)
    assert any("Pagine avvelenate" in e and "Libro di prova" in e for e in r["eventi"])
    assert any("usa Avvelena su «Libro di prova»" in e for e in r["eventi"])
    with SessionLocal() as db:
        x = db.scalar(select(OggettoIstanzaStatus))
        assert (x.copia_id, x.status_id, x.occulta, x.origine_abilita_id) == (copia, trappola, furtivita, ab["abilita_id"])
        assert x.messo_da_id == db.get(Character, KELVIN).portatore_id
        x.occulta = None
        db.commit()
    assert _sulla_scheda(client, p1, copia)  # chi ce l'ha messo lo vede sempre
    assert _addosso() == {morso}
    # e un'abilità che lo toglie
    via = _abilita(client, master, trappola, "status_rimuovi", "Ripulisci")
    _usa(client, p1, via["chiave"], copia)
    assert not _addosso() and not _sulla_scheda(client, master, copia)


def test_su_un_oggetto_si_mette_o_si_toglie_uno_status_e_basta(client, master):
    sid = _morso(client, master)
    base = {"trigger": {"evento": "al_lancio"}, "bersaglio": {"lato": "oggetto"}, "azione": {"op": "status_applica", "applicazione": {"status_id": sid}}}
    for cambio in ({"azione": {"op": "interrompi"}}, {"bersaglio": {"lato": "oggetto", "forma": "area"}}, {"ritardo": 2}):
        mech = M({**base, **cambio}, tipo="skill", mp=0, tiro_colpire=False)
        r = client.post("/api/abilita", json={"tipo": "skill", "nome": "Storta", "mech": mech}, headers=master)
        assert r.status_code == 422, r.text


# ---------------------------------------------------------------- la copia nella routine

def test_la_routine_si_ferma_se_la_copia_non_c_e_piu(client, master):
    oid = _oggetto(client, master, "Libro di prova")
    copia, altrui = _dai(client, master, oid), _dai(client, master, oid, ERIC)
    ab = dai_abilita(client, master, KELVIN, "Studio di prova")
    passo = {"abilita_id": ab["abilita_id"], "oggetto_id": oid, "durata_s": ORA}
    ctx = _studio(client, master, oid, copia, ogni_s=GIORNO)
    r = client.patch(f"{R}/{ctx['id']}", json={"passi": [{**passo, "copia_id": altrui}]}, headers=master)
    assert r.status_code == 422 and "non ha quella copia" in r.text
    assert _salta(client, master, _presente() + GIORNO)["routine"][0]["giri"] == 2
    _ok(client.delete(f"/api/oggetti/istanze/{copia}", headers=master))
    (x,) = _ok(client.get(f"{R}?pg_id={KELVIN}", headers=master))
    assert x["passi"][0]["copia_id"] is None and "non ha più la copia" in x["passi"][0]["copia_persa"]
    e = _salta(client, master, _presente() + GIORNO)
    assert e["routine"][0]["giri"] == 0 and "non ha più la copia" in e["routine"][0]["fermata"]


def test_scegliere_un_altra_copia_rimette_la_routine_in_approvazione(client, master):
    p1 = login(client, "giocatore1")
    oid = _oggetto(client, master, "Libro di prova")
    copia = _dai(client, master, oid)
    r = _studio(client, master, oid)
    assert r["stato"] == "approvata"
    passo = {k: r["passi"][0][k] for k in ("abilita_id", "oggetto_id", "durata_s")}
    r = _ok(client.patch(f"{R}/{r['id']}", json={"passi": [{**passo, "copia_id": copia}]}, headers=p1))
    assert r["stato"] == "proposta" and r["passi"][0]["copia_id"] == copia
    _ok(client.post(f"/api/tickets/{r['richiesta_id']}/decisione", json={"esito": "accettata"}, headers=master))
    (r,) = _ok(client.get(f"{R}?pg_id={KELVIN}", headers=master))
    assert r["stato"] == "approvata" and r["passi"][0]["copia_id"] == copia
