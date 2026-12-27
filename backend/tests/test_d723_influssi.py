"""D723: gli influssi. Un dono può avere una possibilità, un certo numero di usi durante il lavoro, una statistica minima; si
tira solo a mano, il Master ha l'ultima parola e il giocatore non ne sa niente."""
from __future__ import annotations

import json

import pytest

from app.db import SessionLocal
from app.quando import adesso
from app.models import Abilita, Character, Conoscenza, LavoroInflusso, PgAbilita, UsoAbilita
from test_lavoro import CAT, LAV, banco, caso, fa, finito  # noqa: F401
from test_maestria import concesse, passiva
from test_bottega_e_materiali import concede
from test_regni import citta
from test_richieste_lavoro import RL
from test_oggetti_a import dai as dai_oggetto
from test_passo7b import dai, nuova


@pytest.fixture
def filo(client, master):
    return passiva(client, master, "Filo che canta")


def influsso(client, master, dona, nome="Luna di forgia", stato=201, **campi):
    return fa(client, master, "post", "/api/abilita", stato, tipo="passiva", nome=nome, dona_id=dona, **campi)


def con(client, master, banco, dona, nome="Luna di forgia", **campi) -> int:
    i = influsso(client, master, dona, nome, **campi)["id"]
    dai(client, master, i, pid=banco.pid)
    return i


def tiri(lav: int) -> list[LavoroInflusso]:
    with SessionLocal() as db:
        return list(db.query(LavoroInflusso).filter_by(lavoro_id=lav).order_by(LavoroInflusso.passiva_id))


def posto(client, master, passiva_id: int) -> int:
    luogo = citta(client, master, "Fucina di Bram")["id"]
    concede(client, master, "possedimento", luogo, passiva_id)
    return luogo


def al_banco(banco, caso, p, pr=None):
    """Un lavoro con il pezzo già riuscito, da finire: ogni prova decide il tiro."""
    lav = banco.apri(pr or banco.progetto(p))["id"]
    caso(1)
    banco.comincia(lav, p)
    banco.passa(lav, p, stop=3, modo="riposa")
    return lav


def usa(pid: int, abilita_id: int, volte: int) -> None:
    with SessionLocal() as db:
        port = db.get(Character, pid).portatore_id
        i = db.query(PgAbilita).filter_by(portatore_id=port, abilita_id=abilita_id).first()
        db.add_all(UsoAbilita(istanza_id=i.id, bersagli=[], insieme_a=[], grado=1, at=adesso()) for _ in range(volte))
        db.commit()


def test_the_roll_decides_and_the_master_sees_it(client, master, banco, caso, filo):
    i = con(client, master, banco, filo, dono_possibilita=10)
    p = banco.pezzo(difficolta=1)
    pr = banco.progetto(p)
    for tiro, arriva in ((0.05, True), (0.5, False)):
        lav = al_banco(banco, caso, p, pr)
        caso(tiro)
        r = banco.azione(lav, "finisci")["lavoro"]["proposta"]["influssi"]
        assert [(x["passiva_id"], x["dona"], x["possibilita"], x["tiro"], x["vale"]) for x in r] == [
            (i, "Filo che canta", 10, 100 * tiro, arriva)]
        oid = banco.azione(lav, "concludi")["lavoro"]["opera_id"]
        assert (filo in concesse(oid)) is arriva


def test_the_master_has_the_last_word(client, master, banco, caso, filo):
    i = con(client, master, banco, filo, dono_possibilita=10)
    p = banco.pezzo(difficolta=1)
    pr = banco.progetto(p)
    for tiro, scelti, arriva in ((0.05, [], False), (0.5, [i], True)):
        lav = al_banco(banco, caso, p, pr)
        caso(tiro)
        banco.azione(lav, "finisci")
        fa(client, master, "post", f"{LAV}/{lav}/concludi", 404, influssi=[999_999])
        oid = fa(client, master, "post", f"{LAV}/{lav}/concludi", influssi=scelti)["lavoro"]["opera_id"]
        assert (filo in concesse(oid)) is arriva
        assert [x.vale for x in tiri(lav)] == [arriva]


def test_back_to_the_bench_the_roll_is_forgotten(client, master, banco, caso, filo):
    con(client, master, banco, filo, dono_possibilita=10)
    lav = al_banco(banco, caso, banco.pezzo(difficolta=1))
    caso(0.05)
    banco.azione(lav, "finisci")
    assert len(tiri(lav)) == 1
    banco.azione(lav, "riprendi")
    assert tiri(lav) == []
    caso(0.9)
    assert banco.azione(lav, "finisci")["lavoro"]["proposta"]["influssi"][0]["vale"] is False


def test_uses_count_from_opening_to_finishing(client, master, banco, caso, filo):
    fuoco = nuova(client, master, "attiva", "Palla di fuoco")
    dai(client, master, fuoco, pid=banco.pid)
    con(client, master, banco, filo, vale_usando_id=fuoco, dono_volte=2)
    p = banco.pezzo(difficolta=1)
    usa(banco.pid, fuoco, 5)
    with SessionLocal() as db:  # quelle di prima sono di ieri
        db.query(UsoAbilita).update({"at": "2020-01-01T00:00:00+00:00"})
        db.commit()
    lav = al_banco(banco, caso, p)
    usa(banco.pid, fuoco, 1)
    banco.azione(lav, "finisci")
    assert tiri(lav) == []  # una sola volta non basta
    banco.azione(lav, "riprendi")
    usa(banco.pid, fuoco, 1)
    r = banco.azione(lav, "finisci")["lavoro"]["proposta"]["influssi"]
    assert [(x["possibilita"], x["vale"]) for x in r] == [(100, True)]


def test_the_strokes_at_the_bench_are_uses_too(client, master, banco, caso, filo):
    con(client, master, banco, filo, vale_usando_id=banco.abilita, dono_volte=1)
    con(client, master, banco, filo, "Mano instancabile", vale_usando_id=banco.abilita, dono_volte=500)
    lav = al_banco(banco, caso, banco.pezzo(difficolta=1))
    banco.azione(lav, "finisci")
    assert len(tiri(lav)) == 1


def test_the_statistic_of_who_works(client, master, banco, caso, filo):
    si = con(client, master, banco, filo, dono_statistica_id=banco.forza, dono_minimo=100)
    con(client, master, banco, filo, "Braccia da gigante", dono_statistica_id=banco.forza, dono_minimo=5000)
    lav = al_banco(banco, caso, banco.pezzo(difficolta=1))
    banco.azione(lav, "finisci")
    assert [x.passiva_id for x in tiri(lav)] == [si]


def test_points_hide_among_the_other_numbers(client, master, banco, caso):
    forte = fa(client, master, "post", "/api/abilita", 201, tipo="passiva", nome="Braccio di Efesto",
               modificatori=[{"bersaglio_tipo": "statistica", "statistica_id": banco.forza, "tipo": "somma", "valore": 7}])["id"]
    con(client, master, banco, forte, dono_possibilita=100)
    p = banco.pezzo("Bilanciata", difficolta=1, effetti=[{"cosa": "statistica", "statistica_id": banco.forza, "valore": 5}])
    lav = al_banco(banco, caso, p)
    banco.azione(lav, "finisci")
    oid = banco.azione(lav, "concludi")["lavoro"]["opera_id"]
    from app import statistiche_fonte as SF
    with SessionLocal() as db:
        assert [(r["statistica_id"], r["valore"]) for r in SF.di_fonte(db, oid)] == [(banco.forza, 12)]
    assert forte not in concesse(oid)


def test_the_workplace_can_carry_one(client, master, banco, caso, filo):
    i = influsso(client, master, filo, "Fucina antica", dono_possibilita=100)["id"]
    luogo = posto(client, master, i)
    lav = al_banco(banco, caso, banco.pezzo(difficolta=1))
    banco.azione(lav, "finisci")
    assert tiri(lav) == []
    banco.azione(lav, "riprendi")
    fa(client, master, "put", f"{LAV}/{lav}/luogo", possedimento_id=luogo)
    banco.azione(lav, "finisci")
    assert [x.passiva_id for x in tiri(lav)] == [i]


def test_the_button_has_none(client, master, banco, caso, filo):
    con(client, master, banco, filo, dono_possibilita=100)
    p = banco.pezzo(difficolta=1)
    pr = banco.progetto(p)
    mia = banco.azione(finito(banco, caso, pr, p)["id"], "concludi")["lavoro"]["opera_id"]
    with SessionLocal() as db:
        port = db.get(Character, banco.pid).portatore_id
        db.query(Conoscenza).filter_by(portatore_id=port, progetto_id=pr).update({"come": "ricetta"})
        db.commit()
    dai_oggetto(client, master, banco.ferro, "pg", banco.pid, 20)
    r = fa(client, master, "post", LAV, 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=pr, bottone=True)["lavoro"]
    assert filo in concesse(mia) and filo not in concesse(r["opera_id"]) and tiri(r["id"]) == []


def test_the_player_reads_nothing(client, master, banco, caso, filo, p1, p2):
    con(client, master, banco, filo, "Occhio della luna", dono_possibilita=100)
    titolo = fa(client, master, "post", "/api/titoli", 201, nome="Figlio della marea")["id"]
    altra = influsso(client, master, filo, "Sale nelle vene", dono_possibilita=100)["id"]
    fa(client, master, "patch", f"/api/titoli/{titolo}", concessioni=[{"oggetto_id": altra, "vincolata": True}])
    r = client.post(f"/api/titoli/pg/{banco.pid}", headers=master, json={"titolo_id": titolo})
    assert r.status_code in (200, 201) and "Sale nelle vene" not in json.dumps(r.json().get("note") or [], ensure_ascii=False)
    lav = al_banco(banco, caso, banco.pezzo(difficolta=1))
    banco.azione(lav, "finisci")
    suo = next(h for h in (p1, p2) if client.get(f"{LAV}/{lav}", headers=h).status_code == 200)
    posto(client, master, altra)
    for via in (f"/api/characters/{banco.pid}", f"{LAV}/{lav}", LAV, f"/api/novita?pg_id={banco.pid}", "/api/classi/creazione",
                f"{LAV}/conoscenza?tipo=pg&id={banco.pid}", f"{RL}/scelte?pg_id={banco.pid}",
                "/api/tickets/incanti/meta", f"/api/journal/attachables?char_id={banco.pid}"):
        r = client.get(via, headers=suo)
        assert r.status_code == 200, (via, r.text)
        assert "Occhio della luna" not in r.text and "Sale nelle vene" not in r.text, via
    assert "Occhio della luna" in client.get(f"/api/characters/{banco.pid}", headers=master).text


def test_what_does_not_hold_together_is_refused(client, master, banco, filo):
    influsso(client, master, filo, "Da zero", 422, dono_possibilita=0)
    influsso(client, master, filo, "Quale abilità", 422, dono_volte=3)
    influsso(client, master, filo, "Quanto", 422, dono_statistica_id=banco.forza)
    influsso(client, master, None, "Che cosa", 422, dono_possibilita=5)
    i = influsso(client, master, filo, dono_possibilita=5)["id"]
    fa(client, master, "patch", f"/api/abilita/{i}", dona_id=None)
    with SessionLocal() as db:
        assert db.get(Abilita, i).dono_possibilita is None
