"""I contenuti d'esempio del crafting in un DB nuovo (D692: solo esempi, il catalogo resta aperto): `app/seme/catalogo.json` per
mestieri, materiali, passive e difetti, `app/seme/lavoro.json` per pezzi e progetti."""
import pytest

from app import conti_lavoro as C, pezzi as PZ, quadro
from app.db import SessionLocal
from app.models import Abilita, Oggetto

CHI_IMPARA = 40  # la potenza di un grado I con 40 nella statistica, a qualità base (A7)


def _sezione():
    with SessionLocal() as db, quadro.con(db):
        return PZ.pezzi(db), PZ.progetti(db), PZ.compatibilita(db)


def test_the_file_is_all_in_the_catalogue(client):
    dati = quadro.file_del_lavoro()
    pezzi, progetti, legami = _sezione()
    assert {p["nome"] for p in pezzi} == {p["nome"] for p in dati["pezzi"]}
    assert {p["nome"] for p in progetti} == {p["nome"] for p in dati["progetti"]}
    usati = {x["nome"] for p in progetti for x in p["pezzi"]}
    assert not any(p["usato"] for p in pezzi) and usati <= {p["nome"] for p in pezzi}
    coppie = {frozenset((x["abilita_nome"], x["altra_nome"])): x["legame"] for x in legami}
    assert coppie[frozenset(("Forgia", "Intaglio"))] == "compatibili" and coppie[frozenset(("Forgia", "Alchimia"))] == "diverse"
    assert frozenset(("Cucina", "Forgia")) not in coppie


def test_every_example_can_be_made_and_has_a_cost(client):
    pezzi, progetti, _ = _sezione()
    per = {p["id"]: p for p in pezzi}
    with SessionLocal() as db, quadro.con(db):
        for g in progetti:
            suoi = [per[x["id"]] for x in g["pezzi"]]
            for m in g["materiali"] + [m for p in suoi for m in p["materiali"]]:
                assert db.get(Oggetto, m["oggetto_id"]).valore, m["nome"]  # senza valore il costo dell'opera non si sa (D6)
            somma = 0.0
            for e in (e for p in suoi for e in p["effetti"]):
                if e["cosa"] == "abilita":
                    assert db.get(Abilita, e["abilita_id"]).rarita_id is not None, e["nome"]  # il suo posto è fisso (D697)
                    somma += C.soglia(C.gradino(e["rarita_id"]))
                elif e["cosa"] in PZ.CALCOLATI:
                    somma += CHI_IMPARA if e["valore"] is None else C.potenza_di(e["cosa"], e["valore"])
                if e["cosa"] == "uso":  # che cosa succede a usarlo lo dice la base (D694)
                    assert db.get(Oggetto, g["oggetto_id"]).uso_id is not None
            assert somma < C.limite(C.gradino(g["rarita_id"])), g["nome"]  # chi impara non deve togliere niente


def test_a_name_that_is_not_there_stops_the_seed(client):
    from app.seed import pezzi as moduli
    with SessionLocal() as db, quadro.con(db):
        riga = {**quadro.file_del_lavoro()["pezzi"][0], "nome": "Prova", "abilita": "Mestiere che non c'è"}
        with pytest.raises(RuntimeError, match="Mestiere che non c'è"):
            moduli.semina(db, {"pezzi": [riga], "progetti": []})
        db.rollback()
