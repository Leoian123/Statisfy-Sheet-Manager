"""D702, D702-T (revisione 0169; A35): un libro dice quanto è difficile, chi legge ne capisce una parte, e il programma
propone i punti di studio al Master."""
import pytest

from conftest import dai_abilita, login

from app import oggetto_insegna as OI
from app import rules, studio, visione
from app.db import SessionLocal
from app.models import Character, PgAbilita
from app.quadro import regola
from test_d541_recupero import ORA, _decidi, _presente, _routine
from test_d699_manuale import _grado, _oggetto
from test_oggetti_b import passiva
from test_passo7b import dai
from test_presenti import GIORNO, KELVIN, _ok
from test_routine_esiti import _salta
from test_routine_modello import R

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _libro(client, master, abilita_id, grado_max, difficolta, nome="Libro di prova") -> int:
    oid = _oggetto(client, master, nome)
    _scrivi(client, master, oid, abilita_id, grado_max, difficolta)
    return oid


def _scrivi(client, master, oid, abilita_id, grado_max, difficolta):
    r = _ok(client.put(f"/api/catalogo/oggetti/{oid}/insegna", headers=master, json={
        "insegna": [{"abilita_id": abilita_id, "grado_max": grado_max, "difficolta": difficolta}]}))
    assert r["insegna"][0]["difficolta"] == difficolta


def _comprensione(abilita_id) -> float:
    with SessionLocal() as db:
        return studio.comprensione(db, db.get(Character, KELVIN), abilita_id)


def test_la_comprensione_viene_da_intelligenza_grado_e_passive(client, master):
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    _grado(ab["istanza_id"], 2)
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        base = visione.derivata(db, pg, rules.COMPRENSIONE)
        assert base > 0
        assert studio.comprensione(db, pg, ab["abilita_id"]) == pytest.approx(base + 2 * regola("studio_grado"))
    # una passiva che dà Comprensione è un dato del catalogo, come per ogni derivata
    dai(client, master, passiva(client, master, "Lettore attento", {"bersaglio_tipo": "derivata", "derivata": "comprensione",
                                                                    "tipo": "somma", "valore": 15}), pid=KELVIN)
    assert _comprensione(ab["abilita_id"]) == pytest.approx(base + 2 * regola("studio_grado") + 15)


def test_un_libro_ermetico_insegna_meno_e_i_punti_sono_una_proposta(client, master):
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    c = _comprensione(ab["abilita_id"])
    oid = _libro(client, master, ab["abilita_id"], 3, c)
    p0 = _presente()
    _routine(client, master, [{"abilita_id": ab["abilita_id"], "oggetto_id": oid, "durata_s": ORA}], ogni_s=GIORNO)
    assert _ok(client.get(R, params={"pg_id": KELVIN}, headers=p1))[0]["passi"][0]["capito"] == 100

    def riga(fino_a):
        e = _salta(client, master, fino_a)
        t = _ok(client.get(f"/api/tickets/{e['richiesta_progresso_id']}", headers=master))
        return t["id"], t["contenuto"]["righe"][0]
    _, facile = riga(p0 + GIORNO)
    assert facile["fonti"][0]["capito"] == 100
    assert facile["punti"] == pytest.approx(facile["usi"] * regola("studio_punti_ora"), abs=0.01)
    # lo stesso testo, ermetico: il doppio della sua Comprensione, quindi la metà
    _scrivi(client, master, oid, ab["abilita_id"], 3, 2 * c)
    tid, ermetico = riga(p0 + 2 * GIORNO)
    assert ermetico["fonti"][0]["capito"] == 50 and ermetico["punti"] == pytest.approx(facile["punti"] / 2, abs=0.01)
    # il Master può accettare la proposta com'è (D66)
    prima = _pct(ab["istanza_id"])
    _decidi(client, master, tid, esito="accettata")
    assert _pct(ab["istanza_id"]) > prima


def _pct(iid) -> float:
    with SessionLocal() as db:
        return db.get(PgAbilita, iid).pct


def test_vicino_al_limite_del_libro_c_e_poco_di_nuovo(client, master):
    assert [studio.nuovo(g, 3) for g in (0, 1, 2, 3, 5)] == [1, 1, 0.5, 0, 0]
    assert studio.nuovo(0, 1) == 1 and studio.nuovo(1, 1) == 0
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    facile = _libro(client, master, ab["abilita_id"], 3, 1)
    avanzato = _libro(client, master, ab["abilita_id"], 9, 1, "Libro avanzato")
    _grado(ab["istanza_id"], 2)
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        a, b = (studio.punti(db, pg, o, ab["abilita_id"], ORA) for o in (facile, avanzato))
        assert 0 < a < b  # un libro più avanzato riapre la crescita (D381)


def test_senza_difficolta_non_si_propone_niente(client, master):
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    oid = _libro(client, master, ab["abilita_id"], 3, None)
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        assert studio.capito(db, pg, oid, ab["abilita_id"]) is None
        assert studio.punti(db, pg, oid, ab["abilita_id"], ORA) is None
        assert OI.riga(db, oid, ab["abilita_id"]).grado_max == 3
    for d in (0, -1):
        assert client.put(f"/api/catalogo/oggetti/{oid}/insegna", headers=master, json={
            "insegna": [{"abilita_id": ab["abilita_id"], "grado_max": 3, "difficolta": d}]}).status_code == 422


def test_revision_0169_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)
    with eng.begin() as c:  # un catalogo che c'è già, senza la derivata: la riceve dalla revisione
        c.execute(text("INSERT INTO derivata (chiave, nome, formato, fonte, ordine, prima_delle_rigenerazioni, coda_formula, "
                       "coda_spiegazione, nota, parametri, formula) SELECT 'altra', 'Altra', 'int', '', 1, 0, '', '', '', '{}', '{}' "
                       "WHERE NOT EXISTS (SELECT 1 FROM derivata)"))
    for verso, rev, c_e in (("downgrade", "0168", False), ("upgrade", "0169", True), ("downgrade", "0168", False)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
            assert c.scalar(text("SELECT count(*) FROM derivata WHERE chiave = 'comprensione'")) == int(c_e)
        assert ("difficolta" in {x["name"] for x in inspect(eng).get_columns("oggetto_insegna")}) is c_e
    eng.dispose()
