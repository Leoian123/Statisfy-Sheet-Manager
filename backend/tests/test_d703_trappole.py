"""D703, D703-T (revisione 0170): le trappole scritte su un libro e chi cade durante una routine.

Una trappola è uno status che l'oggetto concede a chi lo studia, se il suo grado è quello che la trappola guarda, con un
danno a turno in percentuale della vita. Chi cade resta a terra a quell'ora, il salto si ferma e il Master riceve un avviso."""
import math

import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import concessioni, oggetti, pg_abilita, risorse, rules, serialize
from app import status as ST
from app import status_istanze as SI
from app.db import SessionLocal
from app.models import Character, PgAbilita, RoutineEsito, Ticket
from test_d127_d130 import crea_status
from test_d541_recupero import ORA, _presente, _routine
from test_d699_manuale import _grado, _oggetto
from test_presenti import GIORNO, KELVIN, _ok
from test_routine_esiti import _salta, _voci
from test_valute import MASTER

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
PCT = 9  # l'esempio dell'autore: 1,5% al secondo, cioè 9% ogni turno di 6 secondi


def _vita(valore=None) -> tuple[float, float]:
    """(quanta ne ha, il massimo); con `valore` prima gliela mette."""
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        if valore is not None:
            risorse.scrivi(pg, {"hp": valore}, serialize.bearer_input(pg))
            db.commit()
        x = next(x for x in risorse.pubbliche(db, serialize.bearer_input(pg)) if x["code"] == "hp")
        return float(x["value"]), float(x["max"])


def _trappola(client, master, nome="Morso del libro", valore=PCT, flags=(), **riga) -> tuple[int, int]:
    """(il libro, lo status della trappola)."""
    sid = crea_status(client, master, nome=nome, tipo_danno="puro", flags=["tick_danno", "tick_percento", *flags])["id"]
    oid = _oggetto(client, master, f"Libro con «{nome}»")
    r = _ok(client.patch(f"/api/catalogo/oggetti/{oid}/comportamenti", headers=master, json={"concessioni": [
        {"oggetto_id": sid, "vincolata": True, "parametri": {"valore": valore}, "vale_se": "studiato", **riga}]}))
    o = next(x for x in r["oggetti"] if x["id"] == oid)
    assert o["concessioni"][0]["vale_se"] == "studiato"
    return oid, sid


def _studia(client, master, oid, **kw) -> tuple[dict, dict]:
    ab = dai_abilita(client, master, KELVIN, "Studio di prova")
    return ab, _routine(client, master, [{"abilita_id": ab["abilita_id"], "oggetto_id": oid, "durata_s": ORA}], **kw)


def _turni_per_cadere() -> int:
    return math.ceil(100 / PCT)


def test_la_trappola_uccide_chi_non_ha_il_grado_e_il_salto_si_ferma_li(client, master):
    p1 = login(client, "giocatore1")
    anima = dai_abilita(client, master, KELVIN, "Conoscenza dell'Anima di prova")
    _grado(anima["istanza_id"], 4)
    oid, sid = _trappola(client, master, se_abilita_id=anima["abilita_id"], se_grado_sotto=5)
    _studia(client, master, oid, ogni_s=GIORNO)
    _vita(_vita()[1])
    p0 = _presente()
    e = _salta(client, master, p0 + 3 * GIORNO)
    caduto = p0 + ORA + _turni_per_cadere() * rules.turno_secondi()
    assert _vita()[0] == 0 and e["a"] == _presente() == caduto  # i giorni dopo non li ha vissuti
    assert len(e["routine"]) == 1 and e["routine"][0]["fine"] == caduto and e["routine"][0]["fermata"] is None
    assert "resta a terra" in e["caduta"] and "Morso del libro" in e["caduta"] and "Libro con" in e["caduta"]
    # l'esito nel calendario: l'ora e il perché
    (v,) = [v for v in _voci(client, p1, p0, p0 + ORA * 3) if v["stato"] == "vissuta"]
    assert v["fine"] == caduto and v["esito"]["stop"] is None
    assert (v["esito"]["caduta"]["status_id"], v["esito"]["caduta"]["oggetto_id"]) == (sid, oid)
    # il Master riceve subito un avviso; il giocatore non lo vede
    with SessionLocal() as db:
        (tk,) = db.scalars(select(Ticket).where(Ticket.kind == "avviso", Ticket.char_id == KELVIN))
        assert "a terra" in tk.title and "Morso del libro" in tk.body
        tid = tk.id
        assert not concessioni.status_vincolati(db, db.get(Character, KELVIN))  # finito lo studio, la trappola non c'è più
    _ok(client.get(f"/api/tickets/{tid}", headers=p1), 404)
    # D695: Eric lo sa solo se ha modo di saperlo
    p2 = login(client, "giocatore2")
    assert not [v for v in _voci(client, p2, p0, p0 + ORA * 3) if v.get("esito")]


def test_chi_ha_il_grado_legge_senza_danni(client, master):
    anima = dai_abilita(client, master, KELVIN, "Conoscenza dell'Anima di prova")
    oid, _ = _trappola(client, master, se_abilita_id=anima["abilita_id"], se_grado_sotto=5)
    _studia(client, master, oid)
    _grado(anima["istanza_id"], 5)
    _vita(_vita()[1])
    p0 = _presente()
    e = _salta(client, master, p0 + GIORNO)
    assert e["caduta"] is None and e["a"] == p0 + GIORNO and e["routine"][0]["giri"] == 2
    assert _vita()[0] == _vita()[1]


def _hp_id() -> int:
    with SessionLocal() as db:
        return risorse.codici(db)["HP"]


def test_lo_stop_si_guarda_a_ogni_turno_e_salva_chi_l_ha_impostato(client, master):
    oid, _ = _trappola(client, master)
    _studia(client, master, oid, stop=[{"risorsa_id": _hp_id(), "sotto_pct": 50}])
    _vita(_vita()[1])
    p0 = _presente()
    e = _salta(client, master, p0 + 3 * ORA)
    turni = math.floor(50 / PCT) + 1  # il primo turno in cui è sotto la metà
    (b,) = e["routine"]
    assert b["vissuto"] == turni * rules.turno_secondi() and b["fermata"] and e["caduta"] is None
    assert e["a"] == p0 + 3 * ORA and e["riposo_s"] == 3 * ORA - b["vissuto"]  # chiude il libro e riposa
    assert _vita()[0] > 0


def test_una_trappola_che_trattiene_non_lascia_chiudere_il_libro(client, master):
    oid, _ = _trappola(client, master, flags=["trattiene"])
    _studia(client, master, oid, stop=[{"risorsa_id": _hp_id(), "sotto_pct": 50}])
    _vita(_vita()[1])
    e = _salta(client, master, _presente() + GIORNO)
    assert e["caduta"] and e["routine"][0]["fermata"] is None and _vita()[0] == 0


def test_cade_anche_per_un_veleno_e_uno_status_nascosto_lo_legge_solo_il_master(client, master):
    sid = crea_status(client, master, nome="Veleno segreto", tipo_danno="puro", flags=["tick_danno", "tick_percento"])["id"]
    ab = dai_abilita(client, master, KELVIN, "Studio di prova")
    _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}], tra_s=rules.turno_secondi())
    _vita(_vita()[1])
    with SessionLocal() as db:
        SI.applica(db, db.get(Character, KELVIN), sid, valore=PCT, visibile=False, veicolo="mano")
        db.commit()
    e = _salta(client, master, _presente() + GIORNO)
    assert e["caduta"] and "Veleno" not in e["caduta"]
    with SessionLocal() as db:
        x = db.scalars(select(RoutineEsito).order_by(RoutineEsito.id.desc())).first()
        assert x.caduto and x.caduto_status_id is None and x.caduto_oggetto_id is None
        assert "Veleno segreto" in db.scalars(select(Ticket).where(Ticket.kind == "avviso").order_by(Ticket.id.desc())).first().body


def test_la_percentuale_vale_per_le_cure_e_per_ogni_vita(client, master):
    oid, _ = _trappola(client, master, nome="Respiro del libro", valore=10)
    with SessionLocal() as db:
        d = next(d for d in ST.definizioni(db) if d["nome"] == "Respiro del libro")
    _ok(client.patch(f"/api/status/{d['id']}", json={"flags": ["tick_cura", "tick_percento"]}, headers=master))
    _studia(client, master, oid)
    massimo = _vita()[1]
    _vita(1)
    _salta(client, master, _presente() + 2 * ORA)
    assert _vita()[0] == massimo  # un'ora di studio: ogni turno un decimo della vita


def test_la_condizione_sul_grado_vale_per_ogni_fonte_e_segue_il_grado(client, master):
    """Il pezzo è di ogni concessione (D112): un oggetto posseduto concede un'abilità solo dal grado III."""
    guarda = dai_abilita(client, master, KELVIN, "Conoscenza che apre")
    dono = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Dono di prova", "descrizione": "x"}, headers=master), 201)["id"]
    oid = _oggetto(client, master, "Amuleto di prova")
    _ok(client.patch(f"/api/catalogo/oggetti/{oid}/comportamenti", headers=master, json={"concessioni": [
        {"oggetto_id": dono, "vincolata": True, "vale_se": "posseduto", "se_abilita_id": guarda["abilita_id"], "se_grado_da": 3}]}))
    with SessionLocal() as db:
        oggetti.dai(db, db.get(Character, KELVIN), oid, causa=MASTER)
        db.commit()

    def ce_l_ha() -> bool:
        with SessionLocal() as db:
            return pg_abilita.concessa(db, db.get(Character, KELVIN), dono) is not None
    assert not ce_l_ha()
    for grado, atteso in ((3, True), (2, False)):
        with SessionLocal() as db:
            pg_abilita.imposta(db, db.get(PgAbilita, guarda["istanza_id"]), grado=grado)
            db.commit()
        assert ce_l_ha() is atteso


def test_la_trappola_si_legge_nel_catalogo_ma_non_sulla_scheda(client, master):
    anima = dai_abilita(client, master, KELVIN, "Conoscenza dell'Anima di prova")
    oid, _ = _trappola(client, master, se_abilita_id=anima["abilita_id"], se_grado_sotto=5)
    cat = _ok(client.get("/api/catalogo/oggetti", headers=master))
    assert cat["stati"] == ["indossato", "posseduto"] and cat["stati_concessione"][-1] == "studiato"
    (c,) = next(x for x in cat["oggetti"] if x["id"] == oid)["concessioni"]
    assert c["se_abilita"] == "Conoscenza dell'Anima di prova" and c["se_grado_sotto"] == 5 and c["se_grado_da"] is None
    assert "mentre lo si studia" in c["testo"] and "sotto il grado V" in c["testo"]
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        oggetti.dai(db, pg, oid, causa=MASTER)
        db.commit()
        assert next(x for x in oggetti.di(db, pg) if x["oggetto_id"] == oid)["concede"] == []


@pytest.mark.parametrize("riga, testo", [
    ({"se_grado_sotto": 5}, "vuole l'abilità"), ({"se_abilita_id": True}, "vuole un grado"),
    ({"se_abilita_id": True, "se_grado_da": 5, "se_grado_sotto": 5}, "più basso"),
    ({"se_abilita_id": 10 ** 7, "se_grado_da": 5}, "non è nel catalogo")])
def test_una_condizione_a_meta_non_si_salva(client, master, riga, testo):
    a = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    riga = {k: a["abilita_id"] if v is True else v for k, v in riga.items()}
    oid = _oggetto(client, master, "Libro di prova")
    r = client.patch(f"/api/catalogo/oggetti/{oid}/comportamenti", headers=master, json={
        "concessioni": [{"oggetto_id": a["abilita_id"], "vincolata": True, **riga}]})
    assert r.status_code == 422 and testo in r.json()["detail"], r.text


def test_una_statistica_non_vale_mentre_lo_si_studia(client, master):
    oid = _oggetto(client, master, "Libro di prova")
    s = _ok(client.get("/api/catalogo/oggetti", headers=master))["statistiche"][0]["id"]
    r = client.patch(f"/api/catalogo/oggetti/{oid}/comportamenti", headers=master, json={
        "statistiche": [{"statistica_id": s, "valore": 1, "vincolata": True, "vale_se": "studiato"}]})
    assert r.status_code == 422, r.text


def test_conta_il_grado_suo_e_chi_non_ha_l_abilita_e_a_zero(client, master):
    """Il grado che una fonte presta non conta: la concessione non decide da sé se vale."""
    a = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": "Skill prestata", "descrizione": "x"}, headers=master), 201)["id"]
    oid = _oggetto(client, master, "Anello che presta")
    _ok(client.patch(f"/api/catalogo/oggetti/{oid}/comportamenti", headers=master, json={"concessioni": [
        {"oggetto_id": a, "vincolata": True, "vale_se": "posseduto", "parametri": {"grado": 6}}]}))
    riga = {"se_abilita_id": a, "se_grado_da": None, "se_grado_sotto": 1}
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        assert concessioni.vale_per_grado(db, pg, riga)
        oggetti.dai(db, pg, oid, causa=MASTER)
        db.commit()
        assert pg_abilita.concessa(db, pg, a).concessione_id is not None
        assert concessioni.vale_per_grado(db, pg, riga)
        assert not concessioni.vale_per_grado(db, None, riga)
