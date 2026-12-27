"""D719, D719-T (revisione 0181): studiare al tavolo. Un oggetto si apre, resta aperto mentre il tempo passa, fuori e dentro uno
scontro, e si chiude; finché è aperto vale ciò che fa a chi lo studia, come nel passo di una routine."""
import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import lavoro, rules
from app.db import SessionLocal
from app.models import Character, Contesto, LibroAperto, Ticket, Voce
from app.quadro import regola
from test_d541_recupero import ORA, _presente
from test_d699_manuale import _oggetto
from test_d702_studio import _comprensione, _libro
from test_d703_trappole import PCT, _trappola, _turni_per_cadere, _vita
from test_d714_status_su_una_copia import _addosso, _dai, _metti, _trappola as _trappola_su_copia
from test_presenti import ERIC, KELVIN, _ok

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
S = "/api/scontri"
TURNO = rules.turno_secondi


def _url(pg=KELVIN) -> str:
    return f"/api/characters/{pg}/studio"


def _apri(client, h, atteso=200, pg=KELVIN, **kw) -> dict:
    return _ok(client.post(_url(pg), json=kw, headers=h), atteso)


def _chiudi(client, h, atteso=200) -> dict:
    return _ok(client.delete(_url(), headers=h), atteso)


def _passa(client, master, secondi, chi=(KELVIN,), contesto="Meditazione") -> dict:
    with SessionLocal() as db:
        ctx = db.scalar(select(Contesto.voce_id).join(Voce, Voce.id == Contesto.voce_id).where(Voce.nome == contesto))
    return _ok(client.post("/api/tempo/avanza", json={"char_ids": list(chi), "secondi": secondi, "contesto_id": ctx}, headers=master))


def _richieste() -> list[Ticket]:
    with SessionLocal() as db:
        return list(db.scalars(select(Ticket).where(Ticket.decisione_tipo == "progresso_routine", Ticket.char_id == KELVIN).order_by(Ticket.id)))


def _letto() -> int | None:
    with SessionLocal() as db:
        r = db.get(LibroAperto, db.get(Character, KELVIN).portatore_id)
        return r.letto_s if r is not None else None


def test_il_giocatore_apre_il_suo_libro_e_chiudendolo_propone_i_punti(client, master):
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    oid = _libro(client, master, ab["abilita_id"], 3, _comprensione(ab["abilita_id"]) * 2)
    copia = _dai(client, master, oid)
    s = _ok(client.get(_url(), headers=p1))
    assert s["aperto"] is None and copia in {c["id"] for c in s["copie"]} and ab["abilita_id"] in {a["id"] for a in s["abilita"]}
    r = _apri(client, p1, copia_id=copia, abilita_id=ab["abilita_id"])
    assert r["aperto"]["oggetto_id"] == oid and r["aperto"]["capito"] == 50
    _apri(client, p1, 422, copia_id=copia)  # uno alla volta
    _passa(client, master, ORA)
    _passa(client, master, ORA)
    e = _passa(client, master, ORA, chi=(ERIC,))  # il tempo di un altro non è suo
    assert e["fermata"] is None and _letto() == 2 * ORA
    assert _chiudi(client, p1)["aperto"] is None and _letto() is None
    (tk,) = _richieste()
    (x,) = tk.contenuto["righe"]
    assert x["punti"] == pytest.approx(2 * regola("studio_punti_ora") / 2, abs=0.01)
    assert tk.contenuto["studio_s"] == 2 * ORA and x["fonti"][0]["capito"] == 50
    r = _ok(client.post(f"/api/tickets/{tk.id}/decisione", json={"esito": "accettata"}, headers=master))
    _chiudi(client, p1, 422)


def test_solo_il_master_apre_cio_che_non_e_suo(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    oid = _oggetto(client, master, "Libro della biblioteca")
    di_eric = _dai(client, master, oid, pg=ERIC)
    _apri(client, p1, 403, oggetto_id=oid)
    _apri(client, p1, 422, copia_id=di_eric)
    _ok(client.get(_url(), headers=p2), 404)
    _apri(client, p1, 422)  # che cosa?
    assert _apri(client, master, oggetto_id=oid)["aperto"]["copia_id"] is None
    assert [x["portatore"]["id"] for x in _ok(client.get("/api/tempo/contesti", headers=master))["studiano"]] == [KELVIN]
    _chiudi(client, p1)
    assert not _richieste()  # letto e basta: niente da decidere


def test_al_primo_danno_il_tempo_si_ferma_per_tutti_una_volta_sola(client, master):
    p1 = login(client, "giocatore1")
    oid, sid = _trappola(client, master)
    _apri(client, p1, copia_id=_dai(client, master, oid))
    assert sid in _addosso() and sid not in _addosso(ERIC)
    piena = _vita(_vita()[1])[1]
    p0, e0 = _presente(), _presente(ERIC)
    e = _passa(client, master, ORA, chi=(KELVIN, ERIC))
    assert e["secondi"] == TURNO() and e["fermata"]["secondi_chiesti"] == ORA and e["fermata"]["chi"] == ["Kelvin"]
    assert _presente() == p0 + TURNO() and _presente(ERIC) == e0 + TURNO()
    assert _vita()[0] == pytest.approx(piena * (1 - PCT / 100), abs=1)
    # sa che cosa rischia: se resta, il tempo non si ferma più
    e = _passa(client, master, 3 * TURNO())
    assert e["fermata"] is None and e["secondi"] == 3 * TURNO()
    assert _vita()[0] == pytest.approx(piena * (1 - 4 * PCT / 100), abs=2)
    _chiudi(client, p1)
    assert sid not in _addosso()
    ora = _vita()[0]
    _passa(client, master, TURNO())
    assert _vita()[0] >= ora


@pytest.mark.parametrize("contesto", ["Meditazione", "Fuori combattimento"])
def test_chi_cade_ha_finito_di_leggere(client, master, contesto):
    """Anche dove si recuperano punti vita: da terra non si riprende a leggere."""
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    oid, sid = _trappola(client, master)
    _apri(client, p1, copia_id=_dai(client, master, oid), abilita_id=ab["abilita_id"])
    _vita(_vita()[1])
    _passa(client, master, TURNO() + 1, contesto=contesto)
    e = _passa(client, master, ORA + 1, contesto=contesto)
    assert e["personaggi"][0]["a_terra"] and _letto() is None and sid not in _addosso()
    (tk,) = _richieste()  # conta il tempo fino alla caduta, e senza difficoltà i punti li scrive il Master
    assert tk.contenuto["studio_s"] == pytest.approx(_turni_per_cadere() * TURNO(), abs=TURNO()) and tk.contenuto["righe"][0]["punti"] is None


def test_se_trattiene_lo_chiude_solo_il_master(client, master):
    p1 = login(client, "giocatore1")
    oid, _ = _trappola(client, master, flags=["trattiene"])
    r = _apri(client, p1, copia_id=_dai(client, master, oid))
    assert r["aperto"]["trattenuto"] is False  # lo scopre provando
    assert _ok(client.get(_url(), headers=master))["aperto"]["trattenuto"] is True
    assert "trattiene" in _chiudi(client, p1, 422)["detail"]
    assert _chiudi(client, master)["aperto"] is None


def test_la_trappola_su_una_copia_vale_per_chi_apre_quella_e_finisce_se_la_perde(client, master):
    p1 = login(client, "giocatore1")
    trappola, morso = _trappola_su_copia(client, master)
    oid = _oggetto(client, master, "Libro di prova")
    copia = _dai(client, master, oid)
    _metti(client, master, copia, trappola)
    _apri(client, master, oggetto_id=oid)  # un'altra copia, non sua
    assert morso not in _addosso()
    _chiudi(client, master)
    _apri(client, p1, copia_id=copia)
    assert morso in _addosso()
    e = _passa(client, master, ORA)
    assert e["fermata"] and "Libro di prova" in e["fermata"]["testo"]
    _ok(client.post(f"/api/oggetti/istanze/{copia}/sposta", json={"portatore": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert _letto() is None and morso not in _addosso() and morso not in _addosso(ERIC)


def test_messo_mentre_legge_vale_da_subito(client, master):
    p1 = login(client, "giocatore1")
    trappola, morso = _trappola_su_copia(client, master)
    copia = _dai(client, master, _oggetto(client, master, "Libro di prova"))
    _apri(client, p1, copia_id=copia)
    _metti(client, master, copia, trappola)
    assert morso in _addosso()


def test_con_un_libro_aperto_non_si_salta_nel_tempo(client, master):
    p1 = login(client, "giocatore1")
    _apri(client, p1, copia_id=_dai(client, master, _oggetto(client, master, "Libro di prova")))
    r = client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": _presente() + ORA}, headers=master)
    assert r.status_code == 422 and "aperto" in r.json()["detail"]


def test_con_un_libro_aperto_non_si_lavora(client, master):
    p1 = login(client, "giocatore1")
    _apri(client, p1, copia_id=_dai(client, master, _oggetto(client, master, "Libro di prova")))
    with SessionLocal() as db:
        with pytest.raises(lavoro.LavoroNonValido, match="oggetto aperto"):
            lavoro._libero(db, db.get(Character, KELVIN))


def test_anche_il_riposo_del_gruppo_si_ferma(client, master):
    p1 = login(client, "giocatore1")
    oid, _ = _trappola(client, master)
    _apri(client, p1, copia_id=_dai(client, master, oid))
    p0 = _presente()
    e = _ok(client.post("/api/forge/party/rest", json={"char_ids": [KELVIN], "secondi": 8 * ORA}, headers=master))
    assert e["secondi"] == TURNO() and e["fermata"]["secondi_chiesti"] == 8 * ORA and _presente() == p0 + TURNO()
    # il Master glielo chiude, e la notte passa
    _chiudi(client, master)
    assert _ok(client.post("/api/forge/party/rest", json={"char_ids": [KELVIN], "secondi": 8 * ORA}, headers=master))["fermata"] is None


# ---------------------------------------------------------------- in uno scontro

def _scontro(client, master) -> dict:
    return _ok(client.post(S, headers=master, json={"name": "Prova", "pg_ids": [KELVIN, ERIC]}))


def _gesto(client, h, b, cosa, atteso=200, **kw) -> dict:
    return _ok(client.post(f"{S}/{b['id']}/{cosa}", json={"version": b["version"], **kw}, headers=h), atteso)


def _turno_di(client, master, b, cid) -> dict:
    for _ in range(4):
        if b["state"]["ordine"][b["state"]["turno"]] == cid:
            return b
        b = _gesto(client, master, b, "fine-turno")
    raise AssertionError("non tocca mai a lui")


def test_in_uno_scontro_aprire_costa_l_azione_e_la_trappola_agisce_nei_turni(client, master):
    p1 = login(client, "giocatore1")
    oid, sid = _trappola(client, master)
    copia, cid = _dai(client, master, oid), f"p{KELVIN}"
    _vita(_vita()[1])
    b = _scontro(client, master)
    _apri(client, p1, 409, copia_id=copia)  # si fa da lì
    b = _turno_di(client, master, b, f"p{ERIC}")
    _gesto(client, p1, b, "studio/apri", 409, cid=cid, copia_id=copia)  # non è il suo turno
    b = _turno_di(client, master, b, cid)
    prima = b["state"]["combattenti"][cid]
    b = _gesto(client, p1, b, "studio/apri", cid=cid, copia_id=copia)
    dopo = b["state"]["combattenti"][cid]
    assert dopo["azioni"]["principale"] == prima["azioni"]["principale"] - 1
    assert b["studio"][cid]["aperto"]["oggetto_id"] == oid and sid in {x["status_id"] for x in dopo["status"]}
    b = _turno_di(client, master, _gesto(client, p1, b, "fine-turno"), cid)
    assert b["state"]["combattenti"][cid]["hp"] < dopo["hp"] and _letto() == TURNO()
    # chiudere è gratis; «Annulla» lo riapre com'era
    con = b["state"]["combattenti"][cid]["azioni"]["principale"]
    b = _gesto(client, p1, b, "studio/chiudi", cid=cid)
    assert b["studio"][cid]["aperto"] is None and b["state"]["combattenti"][cid]["azioni"]["principale"] == con
    assert sid not in {x["status_id"] for x in b["state"]["combattenti"][cid]["status"]}
    b = _gesto(client, master, b, "annulla")
    assert _letto() == TURNO() and sid in _addosso()
    # e annullando il round torna indietro anche il tempo letto
    while _letto():
        b = _gesto(client, master, b, "annulla")
    assert _letto() == 0


def test_in_uno_scontro_senza_azione_non_si_apre_e_chi_cade_smette(client, master):
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    oid, _ = _trappola(client, master)
    copia, cid = _dai(client, master, oid), f"p{KELVIN}"
    _vita(_vita()[1])
    b = _turno_di(client, master, _scontro(client, master), cid)
    b = _gesto(client, p1, b, "studio/apri", cid=cid, copia_id=copia, abilita_id=ab["abilita_id"])
    b = _gesto(client, p1, b, "studio/chiudi", cid=cid)
    _gesto(client, p1, b, "studio/apri", 422, cid=cid, copia_id=copia)
    b = _gesto(client, master, b, "studio/apri", cid=cid, oggetto_id=oid, abilita_id=ab["abilita_id"])  # il Master può sempre
    for _ in range(3 * _turni_per_cadere()):
        if _letto() is None:
            break
        b = _gesto(client, master, b, "fine-turno")
    assert _letto() is None and _vita()[0] == 0
    (tk,) = _richieste()
    _gesto(client, master, b, "annulla")
    assert _letto() and [t.status for t in _richieste()] == ["ritirata"]
