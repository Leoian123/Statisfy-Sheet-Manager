"""D726: la partenza di un server vero, e la copia di sicurezza del suo database (D726-T)."""
import sqlite3
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.orm import Session

from app import accounts, config, quadro, seed
from app.models import Campaign, Character, MezzoViaggio, Npc, Regno, RegnoRelazione, SessioneTavolo, User, Voce
from migrations.runner import prepara
from scripts import copia_db


@pytest.fixture()
def nuovo(tmp_path, monkeypatch):
    """Un DB nuovo in produzione, prima del primo avvio."""
    monkeypatch.setattr(config, "PRODUCTION", True)
    url = f"sqlite:///{(tmp_path / 'prod.db').as_posix()}"
    prepara(url)
    eng = create_engine(url)
    with Session(eng) as db:
        yield db
    eng.dispose()


def _quanti(db, modello):
    return db.scalar(select(func.count()).select_from(modello))


def test_d726_un_server_nuovo_ha_mondo_e_campagna_ma_nessuna_persona(nuovo):
    seed.seed_if_empty(nuovo)
    c = nuovo.scalars(select(Campaign)).one()
    assert (c.ora_gioco, c.session, c.mondo) == (0, 1, "Aethermoor")
    assert c.moneta_conto_id and c.categoria_monete_id
    s = nuovo.scalars(select(SessioneTavolo)).one()
    assert (s.numero, s.ora_inizio) == (1, 0)
    regni = {v["nome"] for v in quadro.file_del_mondo()["voci"]}
    assert regni == set(nuovo.scalars(select(Voce.nome).where(Voce.tipo == "regno")))
    assert _quanti(nuovo, Regno) == len(regni) and _quanti(nuovo, MezzoViaggio)
    assert [_quanti(nuovo, m) for m in (User, Character, Npc)] == [0, 0, 0]


def test_d726_riavviare_non_riscrive_cio_che_il_master_ha_cambiato(nuovo):
    seed.seed_if_empty(nuovo)
    c = nuovo.scalars(select(Campaign)).one()
    c.name, c.mondo, c.ora_gioco = "La mia", None, 500
    nuovo.execute(delete(RegnoRelazione))
    nuovo.commit()
    seed.seed_if_empty(nuovo)
    c = nuovo.scalars(select(Campaign)).one()
    assert (c.name, c.mondo, c.ora_gioco) == ("La mia", None, 500)
    assert _quanti(nuovo, RegnoRelazione) == 0


def test_d726_la_campagna_prende_il_nome_del_primo_master(nuovo):
    """Il Master può nascere dopo il primo avvio o prima: la campagna c'è in tutti e due i casi."""
    accounts.create(nuovo, "capo", "una-password-lunga", "master", "Il Capo")
    nuovo.commit()
    seed.seed_if_empty(nuovo)
    assert nuovo.scalars(select(Campaign)).one().master_name == "Il Capo"
    accounts.create(nuovo, "altro", "una-password-lunga", "master", "Un Altro")
    seed.nome_del_master(nuovo)
    assert nuovo.scalars(select(Campaign)).one().master_name == "Il Capo"


def test_d726_il_master_cambia_il_nome_della_campagna(client, master, p1):
    url = "/api/table/campagna"
    prima = client.get(url, headers=p1).json()
    assert client.patch(url, json={"nome": "Altra"}, headers=p1).status_code == 403
    r = client.patch(url, json={"nome": "  I Registri  "}, headers=master)
    assert r.status_code == 200 and r.json() == {"nome": "I Registri", "mondo": prima["mondo"]}
    assert client.get("/api/admin/log", headers=master).json()[0]["action"] == "campagna"
    assert client.patch(url, json={"nome": "  "}, headers=master).status_code == 422
    assert client.patch(url, json={"nome": prima["nome"]}, headers=master).json() == prima


def test_copia_db_a_server_acceso_in_due_cartelle_e_tiene_le_ultime(tmp_path):
    db, a, b = tmp_path / "vivo.db", tmp_path / "a", tmp_path / "b"
    vivo = sqlite3.connect(db)
    vivo.execute("create table t (x)")
    vivo.execute("insert into t values (7)")
    vivo.commit()
    a.mkdir()
    (a / "statisfy-ripristino.db").write_text("non mia")
    t = datetime(2026, 12, 29)
    for i in range(4):
        fatte = copia_db.copia(db, [a, b], tieni=2, adesso=t + timedelta(days=i))
    vivo.close()
    assert sorted(f.name for f in b.iterdir()) == ["statisfy-2026-12-31-000000.db", "statisfy-2027-01-01-000000.db"]
    assert len(list(a.iterdir())) == 3 and (a / "statisfy-ripristino.db").exists()
    for f in fatte:
        c = sqlite3.connect(f)
        assert c.execute("select x from t").fetchone() == (7,)
        c.close()


def test_copia_db_rotta_non_toglie_quelle_buone(tmp_path):
    copie = tmp_path / "copie"
    copie.mkdir()
    buona = copie / "statisfy-2026-01-01-000000.db"
    buona.write_bytes(b"x")
    rotto = tmp_path / "rotto.db"
    rotto.write_bytes(b"non e' un database" * 100)
    assert copia_db.main([str(rotto), str(copie), "--tieni", "1"]) == 1
    assert copia_db.main([str(tmp_path / "manca.db"), str(copie)]) == 1
    assert list(copie.iterdir()) == [buona]
