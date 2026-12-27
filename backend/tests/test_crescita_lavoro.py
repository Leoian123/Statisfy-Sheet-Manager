"""Lavorando si impara (D712, A17): quasi tutto la promessa, un poco il mestiere, secondo la fatica."""
import pytest

from app import conti_lavoro as C, progresso_proposto as PP, studio
from app.db import SessionLocal
from app.models import Passaggio, Pezzo, PgAbilita, Ticket
from app.rules import regola
from test_lavoro import CAT, FORZA, LAV, _pezzo_9001, banco, caso, fa, finito, gradino  # noqa: F401 (le fixture)
from test_ricette import insegna, sa, suo


def aperte(b) -> list[dict]:
    with SessionLocal() as db:
        return [{"id": t.id, **t.contenuto} for t in db.query(Ticket).filter_by(decisione_tipo=PP.TIPO, char_id=b.pid, status="aperta")
                .order_by(Ticket.id)]


def righe(b, pezzo) -> tuple[dict | None, dict | None]:
    """(della promessa, del mestiere) nella sola richiesta aperta."""
    (t,) = aperte(b)
    with SessionLocal() as db:
        m = db.get(Pezzo, pezzo).maestria_id
    per = {r["abilita_id"]: r for r in t["righe"]}
    return per.get(m), per.get(b.abilita)


def istanza(iid) -> tuple[int, float]:
    with SessionLocal() as db:
        r = db.get(PgAbilita, iid)
        return int(r.grado), float(r.pct)


def fatica(passaggi, grado=1) -> float:
    return passaggi * C.fatica(int(gradino(FORZA))) / grado


def opera(client, h, b, caso, progetto, pezzo, tiro=1):
    caso(tiro)
    x = finito(b, caso, progetto, pezzo)
    b.azione(x["id"], "concludi")
    return x["id"]


def scrivi_grado(client, h, b, pezzo, grado):
    with SessionLocal() as db:
        r = db.query(PgAbilita).filter_by(abilita_id=db.get(Pezzo, pezzo).maestria_id).one()
        r.grado, r.pct = grado, 0
        db.commit()


# ---------------------------------------------------------------- i conti

def test_a_promise_gives_most_to_itself_and_less_and_less():
    quota = regola("lavoro_impara_mestiere") / 100
    p, m = C.insegna(10, 1, False)
    assert p + m == pytest.approx(10 * regola("lavoro_impara_fatica")) and m == pytest.approx(quota * (p + m)) and p > m
    assert C.insegna(10, 1, True) == (p, pytest.approx(m * (1 + regola("lavoro_impara_nuovo") / 100)))
    assert C.insegna(10, studio.nuovo(10, 10), True) == (0, 0)


def test_a_trade_takes_at_least_a_year_and_a_half_even_for_who_tires_least():
    """Il mestiere dal I al X portando ogni promessa solo al II, la strada più corta: 900 punti, a grado I, tutto da imparare."""
    anno_e_mezzo = 1.5 * 360
    assert 900 / C.insegna(1, 1, False)[1] / C.regge(1000) >= anno_e_mezzo
    assert 900 / C.insegna(1, 1, True)[1] / 12 >= anno_e_mezzo  # Kelvin, se ogni suo lavoro fosse una promessa nuova


# ---------------------------------------------------------------- un lavoro dopo l'altro

def test_a_work_proposes_what_it_taught_and_the_master_gives_it(client, master, banco, caso):
    p = banco.pezzo()
    x = finito(banco, caso, banco.progetto(p), p)
    assert aperte(banco) == []  # finché il Master non conferma l'opera non c'è niente
    r = banco.azione(x["id"], "concludi")
    assert any("ha imparato" in s for s in r["note"])
    promessa, mestiere = righe(banco, p)
    with SessionLocal() as db:
        n = db.query(Passaggio).count()
    alla, al = C.insegna(fatica(n), 1, True)
    assert promessa["usi"] == mestiere["usi"] == n
    assert (promessa["punti"], mestiere["punti"]) == (pytest.approx(alla, abs=0.02), pytest.approx(al, abs=0.02))
    (t,) = aperte(banco)
    assert t["lavori"] == [x["id"]]
    prima = istanza(mestiere["istanza_id"])
    fa(client, master, "post", f"/api/tickets/{t['id']}/decisione", esito="accettata")
    assert istanza(mestiere["istanza_id"]) > prima and istanza(promessa["istanza_id"]) > (1, 0) and aperte(banco) == []


def test_works_gather_in_one_request_until_the_master_decides(client, master, banco, caso):
    p = banco.pezzo()
    g = banco.progetto(p)
    a = opera(client, master, banco, caso, g, p)
    _, uno = righe(banco, p)
    b = opera(client, master, banco, caso, g, p)
    (t,) = aperte(banco)
    _, due = righe(banco, p)
    assert t["lavori"] == [a, b] and due["usi"] == 2 * uno["usi"]
    # la seconda volta non è più una promessa nuova: senza il premio
    assert due["punti"] - uno["punti"] == pytest.approx(uno["punti"] / (1 + regola("lavoro_impara_nuovo") / 100), abs=0.03)
    fa(client, master, "post", f"/api/tickets/{t['id']}/decisione", esito="rifiutata", motivazione="No")
    c = opera(client, master, banco, caso, g, p)
    assert [t["lavori"] for t in aperte(banco)] == [[c]]


def test_a_promise_runs_dry_and_a_new_one_teaches_again(client, master, banco, caso):
    p, altra = banco.pezzo(), banco.pezzo("Filo che non cede")
    g = banco.progetto(p)
    opera(client, master, banco, caso, g, p)
    fa(client, master, "post", f"/api/tickets/{aperte(banco)[0]['id']}/decisione", esito="accettata")
    scrivi_grado(client, master, banco, p, 5)
    opera(client, master, banco, caso, g, p)
    promessa, mestiere = righe(banco, p)
    alla, al = C.insegna(fatica(promessa["usi"], 5), studio.nuovo(5, 10), False)
    assert (promessa["punti"], mestiere["punti"]) == (pytest.approx(alla, abs=0.02), pytest.approx(al, abs=0.02))
    fa(client, master, "post", f"/api/tickets/{aperte(banco)[0]['id']}/decisione", esito="accettata")
    scrivi_grado(client, master, banco, p, 10)
    opera(client, master, banco, caso, g, p)
    assert aperte(banco) == []  # al X non insegna più, nemmeno al mestiere
    opera(client, master, banco, caso, banco.progetto(altra, nome="Un'altra spada"), altra)
    assert all(r["punti"] > 0 for r in righe(banco, altra))


def test_waiting_for_the_master_does_not_teach_more(client, master, banco, caso):
    p = banco.pezzo()
    g = banco.progetto(p)
    opera(client, master, banco, caso, g, p)
    with SessionLocal() as db:  # come se ne avesse già fatte molte
        t = db.get(Ticket, aperte(banco)[0]["id"])
        m = db.get(Pezzo, p).maestria_id
        t.contenuto = {**t.contenuto, "righe": [{**r, "punti": 900.0} if r["abilita_id"] == m else r for r in t.contenuto["righe"]]}
        db.commit()
    prima = righe(banco, p)
    opera(client, master, banco, caso, g, p)
    assert righe(banco, p) == prima


def test_what_does_not_fit_opens_another_request(client, master, banco, caso):
    p = banco.pezzo()
    g = banco.progetto(p)
    opera(client, master, banco, caso, g, p)
    with SessionLocal() as db:
        t = db.get(Ticket, aperte(banco)[0]["id"])
        t.contenuto = {**t.contenuto, "righe": [{**r, "punti": PP.PUNTI_MAX} if r["abilita_id"] == banco.abilita else r
                                                for r in t.contenuto["righe"]]}
        db.commit()
    opera(client, master, banco, caso, g, p)
    assert len(aperte(banco)) == 2


# ---------------------------------------------------------------- chi, e come

def test_a_piece_that_breaks_teaches_the_trade_but_no_promise_never_mastered(client, master, banco, caso):
    rotta, buona = banco.pezzo("Rotta"), banco.pezzo("Buona")
    lav = banco.apri(banco.progetto(rotta, buona))["id"]
    banco.comincia(lav, rotta)
    caso(0)
    for _ in range(50):
        r = banco.passa(lav, rotta, modo="riposa")
        if r["perche"] == "perso":
            break
    assert r["perche"] == "perso"
    banco.comincia(lav, buona)
    caso(1)
    banco.passa(lav, buona, stop=3, modo="riposa")
    banco.azione(lav, "finisci")
    banco.azione(lav, "concludi")
    promessa, mestiere = righe(banco, buona)
    assert righe(banco, rotta)[0] is None and mestiere["usi"] > promessa["usi"]


def test_what_was_spent_counts_whatever_changes_later(client, master, banco, caso):
    """D713: chi fatica meno mentre lavora impara meno, anche se prima di finire posa gli attrezzi."""
    p = banco.pezzo()
    x = finito(banco, caso, banco.progetto(p), p)
    with SessionLocal() as db:
        tiri = db.query(Passaggio).all()
        assert [t.fatica for t in tiri] == [pytest.approx(fatica(1))] * len(tiri)
        for t in tiri:
            t.fatica = fatica(1) / 4  # come con attrezzi che poi ha posato
        db.commit()
    banco.azione(x["id"], "concludi")
    promessa, _ = righe(banco, p)
    assert promessa["usi"] == len(tiri)
    assert promessa["punti"] == pytest.approx(C.insegna(fatica(len(tiri)) / 4, 1, True)[0], abs=0.02)


def test_an_old_pass_counts_with_what_one_has_now(client, master, banco, caso):
    p = banco.pezzo()
    x = finito(banco, caso, banco.progetto(p), p)
    with SessionLocal() as db:
        db.query(Passaggio).first().fatica = None
        db.commit()
    banco.azione(x["id"], "concludi")
    promessa, _ = righe(banco, p)
    assert promessa["punti"] == pytest.approx(C.insegna(fatica(promessa["usi"]), 1, True)[0], abs=0.02)


def test_revision_0175_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)
    _pezzo_9001(eng)
    with eng.begin() as c:
        for q in ("INSERT INTO portatore (id, tipo) VALUES (1, 'pg')",
                  "INSERT INTO voce (id, tipo, nome, nome_norm) VALUES (9004, 'progetto', 'Spada', 'spada')",
                  "INSERT INTO progetto (voce_id) VALUES (9004)",
                  "INSERT INTO lavoro (id, portatore_id, progetto_id, created_at) VALUES (1, 1, 9004, '2026-12-27')",
                  "INSERT INTO lavoro_pezzo (id, lavoro_id, pezzo_id) VALUES (1, 1, 9001)"):
            c.execute(text(q))
        c.execute(text("INSERT INTO passaggio (id, lavoro_pezzo_id, maestria, dado, risultato, difficolta, punti, secondi, fatica) "
                       "VALUES (7, 1, 1, 1, 1, 1, 1, 60, 4)"))
    for verso, rev, c_e in (("downgrade", "0174", False), ("upgrade", "0175", True)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
        assert ("fatica" in {x["name"] for x in inspect(eng).get_columns("passaggio")}) is c_e
    with eng.connect() as c:
        assert tuple(c.execute(text("SELECT id, secondi, fatica FROM passaggio")).one()) == (7, 60, None)
    eng.dispose()


def test_the_button_teaches_like_a_single_pass(client, master, banco):
    p = banco.pezzo()
    g = banco.progetto(p)
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    banco.apri(g, bottone=True)
    promessa, mestiere = righe(banco, p)
    alla, al = C.insegna(fatica(1), 1, False)
    assert promessa["usi"] == 1
    assert (promessa["punti"], mestiere["punti"]) == (pytest.approx(alla, abs=0.02), pytest.approx(al, abs=0.02))


def test_the_player_presses_the_button_and_the_master_finds_the_request(client, master, p1, p2, banco):
    p = banco.pezzo()
    g = banco.progetto(p)
    mio = suo(client, p1, p2, banco)
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    banco.apri(g, bottone=True, h=mio)
    (t,) = aperte(banco)
    x = fa(client, mio, "get", f"/api/tickets/{t['id']}")
    assert x["autore_tipo"] == "sistema"
    fa(client, mio, "post", f"/api/tickets/{t['id']}/decisione", 403, esito="accettata")
