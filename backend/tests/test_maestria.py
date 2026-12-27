"""La maestria in una promessa, il posto di un'abilità e il dono ai propri oggetti (D696–D698; REGOLE/crafting.md)."""
import math

import pytest

from app import conti_lavoro as C, rules
from app.db import SessionLocal
from app.models import Abilita, Conoscenza, Opera, Pezzo, PgAbilita
from test_lavoro import CAT, LAV, banco, caso, fa, finito, rarita, regge  # noqa: F401 (le fixture)
from test_oggetti_b import passiva
from test_passo7b import dai
from test_richieste_lavoro import RL, proposta


def maestria_di(pezzo: int) -> int:
    with SessionLocal() as db:
        return db.get(Pezzo, pezzo).maestria_id


def istanza(pezzo: int, pid: int) -> int:
    with SessionLocal() as db:
        return db.query(PgAbilita).filter_by(abilita_id=db.get(Pezzo, pezzo).maestria_id).order_by(PgAbilita.id).first().id


def grado(client, h, iid: int, g: int):
    r = client.patch(f"/api/abilita/istanze/{iid}", headers=h, json={"grado": g})
    assert r.status_code == 200, r.text


def prova(client, h, lav: int, i: int = 0) -> dict:
    return fa(client, h, "get", f"{LAV}/{lav}")["pezzi"][i]["prova"]


def vale(client, h, abilita: int, nome: str):
    r = client.patch(f"/api/abilita/{abilita}", headers=h, json={"rarita_id": rarita(client, h, nome)})
    assert r.status_code == 200, r.text


def test_the_numbers():
    assert C.soglia(1) == 10 and C.soglia(3) == 250
    assert C.sconto(200) == 2 and C.sconto(-50) > 0  # un malus non porta mai a zero né sotto
    assert C.velocita(100, 1000) == 100 + 1000 / rules.regola("lavoro_velocita_statistica")
    assert C.durata(20, 8, 1) == C.durata(20, 8) and C.notte(0.5) > C.notte()


def test_grade_x_takes_a_tenth_of_the_time(client, master, banco, caso):
    p = banco.pezzo()
    pr = banco.progetto(p)
    assert maestria_di(p) is None  # nessuno l'ha ancora fatta
    lav = finito(banco, caso, pr, p)
    banco.azione(lav["id"], "concludi")
    sa = fa(client, master, "get", f"{LAV}/conoscenza?tipo=pg&id={banco.pid}")["pezzi"][0]
    assert sa["maestria"] == 1 and sa["opere"] == 1 and sa["istanza_id"] == istanza(p, banco.pid)
    x = banco.apri(pr)["id"]
    uno = prova(client, master, x)
    for g in (2, 5, 10):
        grado(client, master, sa["istanza_id"], g)
        ora = prova(client, master, x)
        assert ora["fatica"] == pytest.approx(uno["fatica"] / g, abs=0.01)
        assert ora["secondi"] == pytest.approx(uno["secondi"] / g, abs=1)
        assert ora["riesce"] == uno["riesce"] and ora["difficolta"] == uno["difficolta"]  # non rende più facile


def test_a_master_of_the_promise_gets_more_out_of_it(client, master, banco, caso):
    """D712: più forte, non più difficile né più faticoso; e solo in quella promessa."""
    p, altra = banco.pezzo(), banco.pezzo("Filo che non cede")
    pr = banco.progetto(p, altra)
    lav = finito(banco, caso, pr, p, altra)
    prima = {x["pezzo_id"]: x["potenza"] for x in lav["proposta"]["pezzi"]}
    banco.azione(lav["id"], "concludi")
    x = banco.apri(pr)
    uno = {s["pezzo_id"]: s for s in x["stima"]["promesse"]}
    assert uno[p]["rende"] == uno[p]["forza"]  # al grado I non cambia niente
    grado(client, master, istanza(p, banco.pid), 10)
    s = fa(client, master, "get", f"{LAV}/{x['id']}")["stima"]
    ora = {y["pezzo_id"]: y for y in s["promesse"]}
    per = 1 + 9 * rules.regola("lavoro_maestria_forza") / 100
    assert C.resa(10) == per > 1
    assert ora[p]["rende"] == pytest.approx(uno[p]["rende"] * per, abs=0.1) and ora[altra] == uno[altra]
    assert {k: ora[p][k] for k in ("forza", "difficolta", "riesce")} == {k: uno[p][k] for k in ("forza", "difficolta", "riesce")}
    assert s["forza"] == pytest.approx(ora[p]["rende"] + ora[altra]["rende"], abs=0.1)
    banco.azione(x["id"], "annulla")
    dopo = {y["pezzo_id"]: y["potenza"] for y in finito(banco, caso, pr, p, altra)["proposta"]["pezzi"]}
    assert dopo[p] == pytest.approx(prima[p] * per, abs=0.2) and dopo[altra] == prima[altra]


def test_a_draft_knows_the_mastery_of_a_promise_already_made(client, master, banco, caso):
    p = banco.pezzo()
    lav = finito(banco, caso, banco.progetto(p), p)
    banco.azione(lav["id"], "concludi")
    grado(client, master, istanza(p, banco.pid), 5)
    corpo = {**proposta(client, master, banco), "pezzi": [{"pezzo_id": p}]}
    (s,) = fa(client, master, "post", f"{RL}/stima", **corpo)["promesse"]
    assert s["rende"] == pytest.approx(s["forza"] * C.resa(5), abs=0.1) and s["rende"] > s["forza"]


def test_every_promise_has_its_own_grade(client, master, banco, caso):
    a, b = banco.pezzo(), banco.pezzo("Lama spessa", effetti=[{"cosa": "durabilita"}])
    banco.azione(finito(banco, caso, banco.progetto(a, b), a, b)["id"], "concludi")
    assert maestria_di(a) != maestria_di(b)
    x = banco.apri(banco.progetto(a, b, nome="Altra"))["id"]
    prima = [prova(client, master, x, i)["secondi"] for i in (0, 1)]
    grado(client, master, istanza(a, banco.pid), 10)
    dopo = [prova(client, master, x, i)["secondi"] for i in (0, 1)]
    assert dopo[0] == pytest.approx(prima[0] / 10, abs=1) and dopo[1] == prima[1]


def test_tools_save_time_and_tiredness_apart(client, master, banco):
    p = banco.pezzo()
    x = banco.apri(banco.progetto(p))["id"]
    prima = prova(client, master, x)
    dai(client, master, passiva(client, master, "Passo svelto", {"bersaglio_tipo": "derivata", "derivata": "velocita_lavoro",
                                                                "tipo": "somma", "valore": 100}), pid=banco.pid)
    svelto = prova(client, master, x)
    assert svelto["fatica"] == prima["fatica"] and svelto["secondi"] < prima["secondi"]
    dai(client, master, passiva(client, master, "Schiena forte", {"bersaglio_tipo": "derivata", "derivata": "tenuta_lavoro",
                                                                 "tipo": "somma", "valore": 100}), pid=banco.pid)
    forte = prova(client, master, x)
    assert forte["fatica"] == pytest.approx(prima["fatica"] / 2) and forte["secondi"] == pytest.approx(svelto["secondi"], abs=1)


def test_an_ability_weighs_the_same_whoever_makes_it(client, master, banco, caso):
    dono = passiva(client, master, "Taglio netto")
    p = banco.pezzo(effetti=[{"cosa": "abilita", "abilita_id": dono}])
    pr = banco.progetto(p)
    lav = finito(banco, caso, pr, p)
    prima = fa(client, master, "get", f"{LAV}/{lav['id']}")["proposta"]["pezzi"][0]["potenza"]
    vale(client, master, dono, "Non comune")
    dopo = fa(client, master, "get", f"{LAV}/{lav['id']}")["proposta"]["pezzi"][0]["potenza"]
    assert dopo == C.soglia(2) and prima != dopo
    assert "Non comune" in fa(client, master, "get", f"{CAT}/pezzi")["pezzi"][0]["effetti"][0]["testo"]
    # e un'abilità più debole costa meno tempo, nella stessa opera
    x = banco.apri(pr)["id"]
    debole = prova(client, master, x)
    vale(client, master, dono, "Raro")
    assert prova(client, master, x)["fatica"] == pytest.approx(debole["fatica"] * C.fatica(3) / C.fatica(2))
    vale(client, master, dono, "Leggendario")  # nessun tetto: pesa per quello che vale (D708)
    assert prova(client, master, x)["fatica"] == pytest.approx(C.fatica(6))


def test_the_weight_of_an_ability_does_not_raise_the_damage(client, master, banco, caso):
    dono = passiva(client, master, "Taglio netto")
    vale(client, master, dono, "Non comune")
    solo, con = banco.pezzo("Affilata bene", difficolta=1), banco.pezzo("Affilata e netta", difficolta=1, effetti=[{"cosa": "danno"}, {"cosa": "abilita", "abilita_id": dono}])
    danni = []
    for i, p in enumerate((solo, con)):
        lav = finito(banco, caso, banco.progetto(p, nome=f"Spada {i}"), p)
        oid = banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"]
        danni.append(next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == oid)["danno_base"])
    assert danni[0] == danni[1]


def _firma(client, master, banco, pezzo: int, dono: int) -> dict:
    iid = istanza(pezzo, banco.pid)
    grado(client, master, iid, 10)
    t = next(t for t in client.get("/api/tickets", headers=master).json()["items"]
             if t["decisione_tipo"] == "specializzazione" and t["deciso_at"] is None)
    r = client.post(f"/api/tickets/{t['id']}/decisione", headers=master,
                    json={"esito": "accettata_modificata", "contenuto": {"istanza_id": iid, "abilita_id": dono}})
    assert r.status_code == 200, r.text
    return t


def concesse(oid: int) -> set[int]:
    from app import concessioni
    with SessionLocal() as db:
        return {r["oggetto_id"] for r in concessioni.di_fonti(db, [oid]).get(oid, [])}


def test_at_x_only_my_objects_have_it(client, master, banco, caso):
    p, altro = banco.pezzo(), banco.pezzo("Lama spessa", effetti=[{"cosa": "durabilita"}])
    pr = banco.progetto(p)
    prima = banco.azione(finito(banco, caso, pr, p)["id"], "concludi")["lavoro"]["opera_id"]
    dono = passiva(client, master, "Filo di Kelvin")
    _firma(client, master, banco, p, dono)
    with SessionLocal() as db:
        f = db.query(Abilita).filter(Abilita.dona_id.is_not(None)).one()
        assert f.dona_id == dono and f.vale_usando_id == db.get(Pezzo, p).maestria_id
        suoi = {r.abilita_id for r in db.query(PgAbilita).all()}
        assert f.voce_id in suoi and dono not in suoi  # l'effetto è della lama, non del fabbro
    mia = banco.azione(finito(banco, caso, pr, p)["id"], "concludi")["lavoro"]["opera_id"]
    senza = banco.azione(finito(banco, caso, banco.progetto(altro, nome="Senza"), altro)["id"], "concludi")["lavoro"]["opera_id"]
    assert dono in concesse(mia) and dono not in concesse(prima) and dono not in concesse(senza)


def test_a_recipe_carries_the_gift_only_for_its_maker(client, master, banco, caso):
    p = banco.pezzo()
    pr = banco.progetto(p)
    banco.azione(finito(banco, caso, pr, p)["id"], "concludi")
    dono = passiva(client, master, "Filo di Kelvin")
    _firma(client, master, banco, p, dono)
    from test_passo8 import pg_id
    eric = pg_id(client, master, "Eric")
    from test_oggetti_a import dai as dai_oggetto
    for pid in (banco.pid, eric):
        with SessionLocal() as db:
            from app.models import Character
            port = db.get(Character, pid).portatore_id
            k = db.query(Conoscenza).filter_by(portatore_id=port, progetto_id=pr).first()
            if k is None:
                db.add(Conoscenza(portatore_id=port, progetto_id=pr, come="ricetta"))
            else:
                k.come = "ricetta"
            db.commit()
    dai_oggetto(client, master, banco.ferro, "pg", eric, 20)
    dai(client, master, banco.abilita, pid=eric, grado=5)

    def bottone(pid):
        r = fa(client, master, "post", LAV, 201, portatore={"tipo": "pg", "id": pid}, progetto_id=pr, bottone=True)
        return r["lavoro"]["opera_id"]
    mia, sua = bottone(banco.pid), bottone(eric)
    assert dono in concesse(mia) and dono not in concesse(sua) and mia != sua
    assert bottone(banco.pid) == mia and bottone(eric) == sua  # le copie restano la stessa opera
    with SessionLocal() as db:
        assert db.get(Opera, mia).fatta_da_id is not None and db.get(Opera, sua).fatta_da_id is None


def test_a_gift_without_a_condition_is_on_everything(client, master, banco, caso):
    dono = passiva(client, master, "Marchio di bottega")
    r = client.post("/api/abilita", headers=master, json={"tipo": "passiva", "nome": "Mano maestra", "dona_id": dono})
    assert r.status_code == 201, r.text
    p = banco.pezzo()
    dai(client, master, r.json()["id"], pid=banco.pid)
    oid = banco.azione(finito(banco, caso, banco.progetto(p), p)["id"], "concludi")["lavoro"]["opera_id"]
    assert dono in concesse(oid)
    r = client.post("/api/abilita", headers=master, json={"tipo": "skill", "nome": "Non può", "dona_id": dono})
    assert r.status_code == 422 and "passiva" in r.text


def test_the_mastery_follows_the_name(client, master, banco, caso):
    p = banco.pezzo()
    banco.azione(finito(banco, caso, banco.progetto(p), p)["id"], "concludi")
    client.patch(f"{CAT}/pezzi/{p}", headers=master, json={"nome": "Lama affilatissima"})
    with SessionLocal() as db:
        assert db.get(Pezzo, p).voce.nome in db.get(Abilita, maestria_di(p)).voce.nome


def test_a_fast_worker_still_waits_for_the_morning():
    pieno, r = C.secondi(8 * 0.5, 8), 0.5
    assert math.isclose(C.durata(16, 8, r), pieno + C.notte(r) + pieno, abs_tol=2) and pieno + C.notte(r) == C.GIORNO
