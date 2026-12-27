"""D699, D699-T (studio delle routine, passo R-5; revisione 0167): un oggetto dice che cosa insegna e fino a che grado;
chi c'è arrivato l'ha finito, e la sua routine si ferma."""
import pytest

from conftest import dai_abilita, login

from app.db import SessionLocal
from app.models import PgAbilita
from test_d541_recupero import ORA, _decidi, _presente, _routine
from test_presenti import GIORNO, KELVIN, _ok
from test_routine_esiti import _salta, _voci
from test_routine_modello import R

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _oggetto(client, master, nome) -> int:
    return _ok(client.post("/api/catalogo/oggetti", json={"nome": nome}, headers=master), 201)["id"]


def _manuale(client, master, abilita_id, grado_max, nome="Manuale di prova") -> int:
    oid = _oggetto(client, master, nome)
    r = _ok(client.put(f"/api/catalogo/oggetti/{oid}/insegna",
                       json={"insegna": [{"abilita_id": abilita_id, "grado_max": grado_max}]}, headers=master))
    assert [(x["abilita_id"], x["grado_max"]) for x in r["insegna"]] == [(abilita_id, grado_max)]
    return oid


def _grado(istanza_id, grado):
    with SessionLocal() as db:
        db.get(PgAbilita, istanza_id).grado = grado
        db.commit()


def test_chi_arriva_al_grado_ha_finito_il_manuale_e_la_routine_si_ferma(client, master):
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    oid = _manuale(client, master, ab["abilita_id"], 2)
    p0 = _presente()
    r = _routine(client, master, [{"abilita_id": ab["abilita_id"], "oggetto_id": oid, "durata_s": ORA}], ogni_s=GIORNO)
    assert r["passi"][0]["finito"] is None
    e = _salta(client, master, p0 + GIORNO)
    assert e["routine"][0]["usi"][0]["volte"] == 2 and "fonti" not in e["routine"][0]
    # il Master vede con che cosa ha studiato e fino a dove porta; i punti li scrive lui, senza tagli (D10, D66)
    tk = _ok(client.get(f"/api/tickets/{e['richiesta_progresso_id']}", headers=master))
    c = tk["contenuto"]
    assert c["righe"][0]["fonti"] == [{"oggetto_id": oid, "nome": "Manuale di prova", "grado_max": 2, "capito": None}]
    c["righe"][0]["punti"] = 150
    _decidi(client, master, tk["id"], esito="accettata_modificata", contenuto=c)
    with SessionLocal() as db:
        assert db.get(PgAbilita, ab["istanza_id"]).grado == 2
    # arrivato al grado II il manuale è finito: il blocco dopo non si vive, e l'esito dice perché
    assert "fino al grado II" in _ok(client.get(R, params={"pg_id": KELVIN}, headers=p1))[0]["passi"][0]["finito"]
    e = _salta(client, master, p0 + 2 * GIORNO)
    assert e["routine"][0]["usi"] == [] and e["richiesta_progresso_id"] is None
    x = _voci(client, p1, p0 + GIORNO, p0 + 2 * GIORNO)[0]["esito"]
    assert x["giri"] == 0 and x["stop"] == {"nome": "Manuale di prova", "risorsa_id": None, "sotto_pct": None,
                                            "oggetto_id": oid, "grado": 2}
    # un limite più alto lo riapre: il dato è del manuale, non del personaggio
    _ok(client.put(f"/api/catalogo/oggetti/{oid}/insegna",
                   json={"insegna": [{"abilita_id": ab["abilita_id"], "grado_max": 3}]}, headers=master))
    assert _salta(client, master, p0 + 3 * GIORNO)["routine"][0]["usi"][0]["volte"] == 2


def test_un_oggetto_che_non_dice_niente_non_finisce(client, master):
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")
    altra = dai_abilita(client, master, KELVIN, "Altra di prova")
    _grado(ab["istanza_id"], 5)
    muto, altro = _oggetto(client, master, "Quaderno"), _manuale(client, master, altra["abilita_id"], 3)
    p0 = _presente()
    # il secondo insegna un'altra abilità: su questa non dice niente
    _routine(client, master, [{"abilita_id": ab["abilita_id"], "oggetto_id": o, "durata_s": ORA} for o in (muto, altro)])
    assert _salta(client, master, p0 + GIORNO)["routine"][0]["usi"][0]["volte"] == 2


def test_che_cosa_si_puo_insegnare(client, master):
    ab = dai_abilita(client, master, KELVIN, "Conoscenza di prova")["abilita_id"]
    passiva = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Passiva di prova"}, headers=master), 201)["id"]
    oid = _oggetto(client, master, "Manuale di prova")
    url = f"/api/catalogo/oggetti/{oid}/insegna"
    for righe in ([(passiva, 1)], [(ab, 0)], [(ab, 99)], [(ab, 1), (ab, 2)], [(10 ** 6, 1)]):
        corpo = {"insegna": [{"abilita_id": a, "grado_max": g} for a, g in righe]}
        assert client.put(url, json=corpo, headers=master).status_code == 422, righe
    assert client.get(url, headers=login(client, "giocatore1")).status_code == 403
    assert client.get("/api/catalogo/oggetti/1000000/insegna", headers=master).status_code == 404
    _manuale(client, master, ab, 3, "Altro manuale")
    assert _ok(client.put(url, json={"insegna": []}, headers=master))["insegna"] == []


def test_revision_0167_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)
    for verso, rev, c_e in (("downgrade", "0166", False), ("upgrade", "0167", True), ("downgrade", "0166", False)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
        i = inspect(eng)
        assert ("oggetto_insegna" in i.get_table_names()) is c_e
        assert ("stop_oggetto_id" in {x["name"] for x in i.get_columns("routine_esito")}) is c_e
    eng.dispose()
