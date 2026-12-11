"""D507, risposte dell'autore dell'8 dicembre al tavolo simulato del 7 dicembre: il testo dell'oggetto a parti. Una
parte si legge con un'abilità a un grado minimo o con una rivelazione del Master («Rivela a…», la visione: dato
`parte`, revisione 0122); si aggiunge al testo letto fin lì o lo sostituisce. Il giocatore legge solo ciò che il suo PG
legge adesso; il Master vede tutte le parti con le condizioni."""
import pytest
from sqlalchemy import select

from app import oggetto_parti as OP
from app.db import SessionLocal
from app.models import OggettoParte, Visione
from conftest import dai_abilita

KELVIN, ERIC = 1, 2  # di giocatore1 e di giocatore2
CAT, O, VIS = "/api/catalogo/oggetti", "/api/oggetti", "/api/visione"
CIFRATO = "Xqv lrr ozb kpt."
CHIARO = "Ci vediamo al molo a mezzanotte."

pytestmark = pytest.mark.usefixtures("client")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _lettera(client, master, parti, descrizione=CIFRATO) -> int:
    oid = _ok(client.post(CAT, json={"nome": "Lettera sigillata", "descrizione": descrizione}, headers=master), 201)["id"]
    _ok(client.put(f"{CAT}/{oid}/parti", json={"parti": parti}, headers=master))
    _ok(client.post(f"{O}/dai", json={"oggetto_id": oid, "portatore": {"tipo": "pg", "id": KELVIN}}, headers=master))
    return oid


def _copia(client, h, oid, pg=KELVIN) -> dict:
    scheda = _ok(client.get(f"/api/characters/{pg}", headers=h))
    return next(x for x in scheda["oggetti"] if x["oggetto_id"] == oid)


def _parti(client, master, oid) -> list[dict]:
    return _ok(client.get(f"{CAT}/{oid}/parti", headers=master))["parti"]


def _rivela(client, h, parte_id, grado=3, pg=KELVIN, atteso=200):
    return client.put(VIS, json={"osservatore": {"tipo": "pg", "id": pg}, "dato": {"tipo": "parte", "id": parte_id},
                                 "grado": grado}, headers=h)


# ---------------------------------------------------------------- l'abilità a un grado minimo

def test_una_parte_si_legge_con_l_abilita_al_grado_minimo(client, master, p1, p2):
    ab = dai_abilita(client, master, KELVIN, "Decifrare", grado=1)
    oid = _lettera(client, master, [{"testo": CHIARO, "modo": "sostituisce", "abilita_id": ab["abilita_id"],
                                     "grado_min": 3}])
    # al grado 1 legge ancora il cifrato
    assert _copia(client, p1, oid)["descrizione"] == CIFRATO
    # al grado 3 il chiaro sostituisce il cifrato
    _ok(client.patch(f"/api/abilita/istanze/{ab['istanza_id']}", json={"grado": 3}, headers=master))
    assert _copia(client, p1, oid)["descrizione"] == CHIARO
    # Eric, senza l'abilità, con una copia della stessa lettera legge il cifrato
    _ok(client.post(f"{O}/dai", json={"oggetto_id": oid, "portatore": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert _copia(client, p2, oid, ERIC)["descrizione"] == CIFRATO


def test_senza_grado_minimo_basta_avere_l_abilita(client, master, p1):
    ab = dai_abilita(client, master, KELVIN, "Analisi dei documenti", grado=1)
    oid = _lettera(client, master, [{"testo": "Inchiostro di Valeria.", "abilita_id": ab["abilita_id"]}])
    assert _copia(client, p1, oid)["descrizione"] == f"{CIFRATO}\n\nInchiostro di Valeria."


# ---------------------------------------------------------------- la rivelazione del Master

def test_una_parte_senza_abilita_si_legge_solo_per_rivelazione(client, master, p1):
    oid = _lettera(client, master, [{"testo": "Nota a margine: è un falso.", "modo": "aggiunge"}])
    assert _copia(client, p1, oid)["descrizione"] == CIFRATO
    pid = _parti(client, master, oid)[0]["id"]
    v = _ok(_rivela(client, master, pid))
    assert v["dato"] == {"tipo": "parte", "id": pid, "nome": "«Lettera sigillata», parte 1"}
    assert _copia(client, p1, oid)["descrizione"] == f"{CIFRATO}\n\nNota a margine: è un falso."
    # la rivelazione è del PG, non della copia: passata a Eric, Eric non la legge
    ist = _copia(client, master, oid)["id"]
    _ok(client.post(f"{O}/istanze/{ist}/sposta", json={"portatore": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert _copia(client, master, oid, ERIC)["descrizione"] == CIFRATO
    # di nuovo da Kelvin, e tolta la riga torna nascosta
    _ok(client.post(f"{O}/istanze/{ist}/sposta", json={"portatore": {"tipo": "pg", "id": KELVIN}}, headers=master))
    assert _copia(client, p1, oid)["descrizione"] != CIFRATO
    assert client.delete(f"{VIS}/{v['id']}", headers=master).status_code in (200, 204)
    assert _copia(client, p1, oid)["descrizione"] == CIFRATO


def test_la_riga_del_master_a_non_lo_sa_vince_sull_abilita(client, master, p1):
    ab = dai_abilita(client, master, KELVIN, "Decifrare", grado=5)
    oid = _lettera(client, master, [{"testo": CHIARO, "modo": "sostituisce", "abilita_id": ab["abilita_id"]}])
    assert _copia(client, p1, oid)["descrizione"] == CHIARO
    _ok(_rivela(client, master, _parti(client, master, oid)[0]["id"], grado=0))
    assert _copia(client, p1, oid)["descrizione"] == CIFRATO


def test_il_giocatore_non_rivela(client, master, p1):
    oid = _lettera(client, master, [{"testo": "Segreto."}])
    pid = _parti(client, master, oid)[0]["id"]
    assert _rivela(client, p1, pid).status_code == 403
    assert client.get(f"{CAT}/{oid}/parti", headers=p1).status_code == 403
    assert client.put(f"{CAT}/{oid}/parti", json={"parti": []}, headers=p1).status_code == 403
    assert _copia(client, p1, oid)["descrizione"] == CIFRATO


# ---------------------------------------------------------------- ordine: sostituisce e aggiunge

def test_ordine_di_aggiunte_e_sostituzioni(client, master, p1):
    oid = _lettera(client, master, [
        {"testo": "Prima analisi: carta di Ironhold."},
        {"testo": CHIARO, "modo": "sostituisce"},
        {"testo": "Seconda analisi: firmata da Merrow."},
    ])
    a, b, c = (x["id"] for x in _parti(client, master, oid))
    _ok(_rivela(client, master, a))
    _ok(_rivela(client, master, c))
    # la sostituzione non letta si salta: descrizione + prima + seconda analisi
    assert _copia(client, p1, oid)["descrizione"] == (
        f"{CIFRATO}\n\nPrima analisi: carta di Ironhold.\n\nSeconda analisi: firmata da Merrow.")
    _ok(_rivela(client, master, b))
    # letta, sostituisce tutto il testo fin lì; la terza si aggiunge dopo
    assert _copia(client, p1, oid)["descrizione"] == f"{CHIARO}\n\nSeconda analisi: firmata da Merrow."


def test_componi_senza_descrizione():
    p = [OggettoParte(id=1, ordine=1, testo="A", modo="aggiunge"), OggettoParte(id=2, ordine=2, testo="B", modo="aggiunge")]
    assert OP.componi("", [(p[0], True), (p[1], True)]) == "A\n\nB"
    assert OP.componi("base", [(p[0], False), (p[1], True)]) == "base\n\nB"


# ---------------------------------------------------------------- chi vede che cosa

def test_il_giocatore_vede_solo_le_parti_lette_il_master_tutte(client, master, p1):
    ab = dai_abilita(client, master, KELVIN, "Decifrare", grado=1)
    oid = _lettera(client, master, [
        {"testo": CHIARO, "modo": "sostituisce", "abilita_id": ab["abilita_id"], "grado_min": 4},
        {"testo": "Nota segreta del Master."},
    ])
    mia = _copia(client, p1, oid)
    assert "parti" not in mia
    assert CHIARO not in str(_ok(client.get(f"/api/characters/{KELVIN}", headers=p1)))
    assert "Nota segreta" not in str(_ok(client.get(f"/api/characters/{KELVIN}", headers=p1)))
    # il Master: nella scheda del PG e nelle copie del portatore, tutte le parti con le condizioni e chi le legge
    for copia in (_copia(client, master, oid),
                  next(x for x in _ok(client.get(f"{O}/pg/{KELVIN}", headers=master))["istanze"] if x["oggetto_id"] == oid)):
        assert copia["descrizione"] == CIFRATO  # ciò che Kelvin legge adesso
        uno, due = copia["parti"]
        assert (uno["testo"], uno["modo"], uno["abilita_id"], uno["grado_min"], uno["letta"]) == (
            CHIARO, "sostituisce", ab["abilita_id"], 4, False)
        assert uno["abilita_nome"] == "Decifrare" and "almeno al grado 4" in uno["condizione"]
        assert (due["letta"], due["abilita_id"]) == (False, None) and "Master" in due["condizione"]
    _ok(_rivela(client, master, _parti(client, master, oid)[1]["id"]))
    due = _copia(client, master, oid)["parti"][1]
    assert due["letta"] and "Master" in due["perche"]


# ---------------------------------------------------------------- l'editor del catalogo

def test_riscrivere_le_parti_tiene_id_e_rivelazioni(client, master, p1):
    oid = _lettera(client, master, [{"testo": "Uno."}, {"testo": "Due."}])
    uno, due = _parti(client, master, oid)
    _ok(_rivela(client, master, uno["id"]))
    _ok(_rivela(client, master, due["id"]))
    # «Due» sale in cima e cambia testo; «Uno» resta con il suo id; una nuova in fondo
    dopo = _ok(client.put(f"{CAT}/{oid}/parti", json={"parti": [
        {"id": due["id"], "testo": "Due, corretto."}, {"id": uno["id"], "testo": "Uno."}, {"testo": "Tre."}]},
        headers=master))["parti"]
    assert [(x["id"], x["ordine"], x["testo"]) for x in dopo[:2]] == [(due["id"], 1, "Due, corretto."), (uno["id"], 2, "Uno.")]
    assert _copia(client, p1, oid)["descrizione"] == f"{CIFRATO}\n\nDue, corretto.\n\nUno."
    # togliere una parte toglie le sue rivelazioni
    _ok(client.put(f"{CAT}/{oid}/parti", json={"parti": [{"id": uno["id"], "testo": "Uno."}]}, headers=master))
    with SessionLocal() as db:
        assert db.scalars(select(Visione).where(Visione.di_parte_id == due["id"])).all() == []
        assert len(db.scalars(select(Visione).where(Visione.di_parte_id == uno["id"])).all()) == 1


@pytest.mark.parametrize("parte, atteso", [
    ({"testo": "x", "grado_min": 2}, 422),  # il grado minimo solo con un'abilità
    ({"testo": "x", "abilita_id": 999999}, 422),
    ({"testo": "x", "modo": "cancella"}, 422),
    ({"testo": ""}, 422),
    ({"id": 999999, "testo": "x"}, 422),
])
def test_parti_non_valide(client, master, parte, atteso):
    oid = _ok(client.post(CAT, json={"nome": "Biglietto"}, headers=master), 201)["id"]
    assert client.put(f"{CAT}/{oid}/parti", json={"parti": [parte]}, headers=master).status_code == atteso
    assert client.get(f"{CAT}/999999/parti", headers=master).status_code == 404


def test_anche_un_png_legge_con_la_sua_abilita(client, master):
    """Chi legge è il portatore della copia: un PNG con l'abilità legge la parte (la visione guarda anche i PNG)."""
    png = _ok(client.post("/api/npcs", json={"name": "Merrow"}, headers=master), 201)["id"]
    ab = dai_abilita(client, master, png, "Decifrare", grado=2, portatore="npc")
    oid = _ok(client.post(CAT, json={"nome": "Cifrario", "descrizione": CIFRATO}, headers=master), 201)["id"]
    _ok(client.put(f"{CAT}/{oid}/parti", json={"parti": [{"testo": CHIARO, "modo": "sostituisce",
                                                         "abilita_id": ab["abilita_id"], "grado_min": 2}]},
                   headers=master))
    _ok(client.post(f"{O}/dai", json={"oggetto_id": oid, "portatore": {"tipo": "npc", "id": png}}, headers=master))
    copia = next(x for x in _ok(client.get(f"{O}/npc/{png}", headers=master))["istanze"] if x["oggetto_id"] == oid)
    assert copia["descrizione"] == CHIARO and copia["parti"][0]["letta"]
    with SessionLocal() as db:
        assert [x.testo for x in OP.di(db, [oid])[oid]] == [CHIARO]


# ---------------------------------------------------------------- «Difesa N» fuori dai testi del seme

def test_il_seme_non_ha_difesa_nei_testi(client, master):
    dati = _ok(client.get(CAT, headers=master))
    for nome in ("Armatura di Cuoio Rinforzato", "Vesti Sacre"):
        o = next(x for x in dati["oggetti"] if x["nome"] == nome)
        assert "Difesa" not in (o["descrizione"] or ""), o


def test_le_parti_viaggiano_con_il_catalogo(client, master):
    """Le parti sono del catalogo (D507): l'export JSON le porta con l'oggetto, l'abilità per riferimento."""
    from app import catalogo_json
    ab = dai_abilita(client, master, KELVIN, "Decifrare", grado=1)
    _lettera(client, master, [{"testo": CHIARO, "modo": "sostituisce", "abilita_id": ab["abilita_id"], "grado_min": 2}])
    with SessionLocal() as db:
        voce = next(v for v in catalogo_json.esporta(db)["voci"] if v["nome"] == "Lettera sigillata")
    (riga,) = voce["righe"]["oggetto_parte"]
    assert (riga["testo"], riga["modo"], riga["grado_min"]) == (CHIARO, "sostituisce", 2)
    assert riga["abilita_id"]["nome"] == "Decifrare"


@pytest.mark.revisione
def test_revisione_0122_avanti_e_indietro(client, master, caplog):
    """All'indietro le rivelazioni e le parti si tolgono; avanti tornano tabella, colonna e indice."""
    import importlib.util
    import logging
    from pathlib import Path

    from alembic import command
    from sqlalchemy import inspect

    from app import config
    from app.db import engine
    from migrations.runner import _config, prepara, verifica
    f = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0122_testo_a_parti.py"
    spec = importlib.util.spec_from_file_location("rev0122_test", f)
    rev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rev)
    oid = _lettera(client, master, [{"testo": "Uno."}])
    _ok(_rivela(client, master, _parti(client, master, oid)[0]["id"]))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), rev.down_revision)
    assert any("0122" in r.getMessage() for r in caplog.records)
    with engine.begin() as conn:
        assert "di_parte_id" not in {c["name"] for c in inspect(conn).get_columns("visione")}
        assert "oggetto_parte" not in inspect(conn).get_table_names()
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == []
    with engine.begin() as conn:
        assert "di_parte_id" in {c["name"] for c in inspect(conn).get_columns("visione")}
        assert "ix_visione_di_parte_id" in {i["name"] for i in inspect(conn).get_indexes("visione")}
        assert "oggetto_parte" in inspect(conn).get_table_names()
