"""Le risposte D99 (solo schema) e D100 applicate al codice (docs/migrazione/D99_D100.md):
- D100: per la stessa abilità un personaggio ha al massimo un nodo padroneggiato e le istanze in apprendimento;
  un'istanza che arriva a X si fonde con il nodo (X + X = XX), che porta le passive di tutti i percorsi e ha come
  figli tutti i rami nati da loro; lo storico dei percorsi fusi resta; una passiva vale solo usando il suo nodo o un
  suo discendente, anche quando è un bonus alla scheda (i tre test di D100, con i loro nomi);
- D99: una definizione può avere più di un genitore; chi risale gli antenati non conta due volte quello comune; una
  definizione con due genitori vale dove è richiesto l'uno o l'altro ed eredita le passive di entrambe le linee;
- la revisione 0027 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import abilita as AB
from app import calcolo, config
from app import engine as E
from app import modificatori as MOD
from app import pg_abilita as PA
from app import status as ST
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import AbilitaGenitore, Character, PgAbilita, UsoAbilita
from app.routers.scontri import uso_azione
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_d61_d73 import MANICHINO, riapprendi, stima, storico, usa
from test_d84_d86 import rider
from test_passo7a import cat, sfera
from test_passo7b import conosciute, dai, imposta, nuova, particolare, scheda
from test_passo8 import specializza, stat_id

API = "/api/abilita"
pytestmark = pytest.mark.usefixtures("senza_esempi")
# Una skill che fa 10 danni fissi, con l'etichetta che le passive dei test leggono («ogni colpo di Lama fa anche N»)
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False, etichette=["Lama"])


def lama(quanto) -> dict:
    return rider(quanto, "Lama", "fisico")


def critico(quanto) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": quanto}


def spade(client, master) -> dict:
    """Il catalogo dei test: «Spada» e i suoi due rami. Ritorna gli id delle definizioni."""
    spada = nuova(client, master, "skill", "Spada", mech=COLPO)
    return {"spada": spada, "iaido": nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada, mech=COLPO),
            "scherma": nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada, mech=COLPO)}


def due_percorsi(client, master, d) -> dict:
    """Il primo test di D100: Spada X (passiva A, ramo Iaido) e Spada X (passiva B, ramo Scherma)."""
    s1 = dai(client, master, d["spada"], grado=10)["id"]
    particolare(client, master, s1, "specializzazioni", lama(5))                 # la passiva A
    iaido = dai(client, master, d["iaido"], grado=10)["id"]                      # il ramo del primo percorso
    s2 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s2, grado=10)                                        # arriva a X: si fonde
    particolare(client, master, s2, "specializzazioni", lama(7))                 # la passiva B, sul suo percorso
    scherma = dai(client, master, d["scherma"], grado=10)["id"]                  # il ramo del secondo percorso
    return {"s1": s1, "s2": s2, "iaido": iaido, "scherma": scherma}


def per_id(client, master) -> dict[int, dict]:
    return {a["id"]: a for a in conosciute(client, master)}


def soglia_critico(client, h, iid, nodi=()) -> float:
    """La probabilità di critico con cui l'azione verrebbe eseguita: la legge il motore per chi agisce."""
    r = client.post("/api/characters/1/abilita/anteprima", json={"istanza_id": iid, "nodi": list(nodi), "bersaglio": MANICHINO},
                    headers=h)
    assert r.status_code == 200, r.text
    return next(x["soglia"] for x in r.json()["richieste"] if x["key"].startswith("crit:"))


# ================================================================ D100: la fusione

def test_d100_two_mastered_instances_are_one_node_with_both_passives_and_both_branches(client, master):
    """Spada X (passiva A, ramo Iaido) e Spada X (passiva B, ramo Scherma) → un solo nodo Spada XX con passive A e B,
    e due rami."""
    d = spade(client, master)
    i = due_percorsi(client, master, d)
    lista = conosciute(client, master)
    [nodo] = [a for a in lista if a["abilita_id"] == d["spada"]]                 # una voce sola
    assert (nodo["id"], nodo["grado_nodo"], nodo["grado_abilita"], nodo["istanze"], nodo["istanza_n"]) == (i["s1"], 20, 20, 1, 1)
    assert (nodo["grado"], nodo["a_x"], nodo["padroneggiata"], nodo["ciclo_chiuso"]) == (10, True, True, True)
    assert [(p["id"], p["n"], p["grado"], p["ciclo_chiuso"], p["rami"]) for p in nodo["percorsi"]] == \
        [(i["s1"], 1, 10, True, 1), (i["s2"], 2, 10, True, 1)]
    # le passive A e B, ognuna con il percorso e il ciclo da cui è nata
    assert [(s["percorso_id"], s["percorso_n"], s["ciclo"], s["ciclo_nodo"]) for s in nodo["specializzazioni"]] == \
        [(i["s1"], 1, 1, 1), (i["s2"], 2, 1, 2)]
    # i due rami stanno sotto il nodo; ognuno ricorda il percorso da cui è nato
    rami = {a["nome"]: (a["parent_id"], a["nato_da_id"], a["profondita"]) for a in lista if a["parent_id"] is not None}
    assert rami == {"Spada: Iaido": (i["s1"], i["s1"], 1), "Spada: Scherma": (i["s1"], i["s2"], 1)}
    assert nodo["complessivo"] == 40 and (nodo["chiudi_id"], nodo["evolve_id"]) == (None, None)
    with SessionLocal() as db:
        s1, s2 = db.get(PgAbilita, i["s1"]), db.get(PgAbilita, i["s2"])
        assert (s1.fuso_in_id, s2.fuso_in_id, s1.grado, s2.grado) == (None, i["s1"], 10, 10)   # le righe restano
        pg = db.get(Character, 1)
        assert PA.nodo_padroneggiato(db, pg, d["spada"]).id == i["s1"] and PA.nodo_di(db, s2).id == i["s1"]
        assert [g.id for g in PA.percorsi(db, s2)] == [i["s1"], i["s2"]]
        assert [g.id for g in PA.voci(db, pg, d["spada"])] == [i["s1"]]
        assert PA.grado_abilita(db, s2) == PA.grado_abilita(db, s1) == 20 and PA.grado_complessivo(db, s1) == 40
        assert [f.id for f in PA.figli_del_nodo(db, s2)] == [i["iaido"], i["scherma"]]
        assert PA.riallinea(db, pg, d["spada"]).id == i["s1"] and not db.dirty      # rieseguita non cambia nulla
        # nel motore è una voce sola, con le due passive
        voci = [(a["id"], a["nome"], a["grado"]) for a in USO.per_motore(db, pg) if a["abilita_id"] == d["spada"]]
    assert voci[0] == (f"ist:{i['s1']}", "Spada", 20)
    assert [n for _, n, _ in voci[1:]] == ["Spada: specializzazione del ciclo 1", "Spada: specializzazione del ciclo 2"]
    assert stima(client, master, i["s1"])["danno"] == [22, 22]                   # 10 + A + B: i rami tacciono


def test_d100_using_iaido_applies_a_and_b_and_the_passives_of_iaido(client, master):
    """Usando Iaido valgono A e B, più le passive di Iaido. Le passive di un nodo fuso valgono per tutti i rami sotto
    di esso, qualunque sia il percorso da cui ciascun ramo è nato."""
    d = spade(client, master)
    i = due_percorsi(client, master, d)
    particolare(client, master, i["iaido"], "specializzazioni", lama(11))
    particolare(client, master, i["scherma"], "specializzazioni", lama(100))
    assert stima(client, master, i["iaido"])["danno"] == [33, 33]                # 10 + A 5 + B 7 + Iaido 11
    assert stima(client, master, i["scherma"])["danno"] == [122, 122]            # Scherma è nata dal secondo percorso: A e B lo stesso
    assert stima(client, master, i["s1"], [i["iaido"]])["danno"] == [33, 33]     # Spada eseguita con Iaido
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        par = USO.paradigma(db, pg, db.get(PgAbilita, i["iaido"]))
        assert par["attivi"] == [d["iaido"], d["spada"]] and par["esclusi"] == [i["scherma"]]
        # un percorso fuso si usa come il suo nodo
        assert USO.paradigma(db, pg, db.get(PgAbilita, i["s2"]))["nodi"] == [i["s1"]]
        assert USO.paradigma(db, pg, db.get(PgAbilita, i["s1"]), [i["s2"]])["nodi"] == [i["s1"]]


def test_d100_a_mastered_instance_and_one_at_five_stay_two(client, master):
    """Spada X e Spada V → restano due: nodo a X e istanza al V."""
    d = spade(client, master)
    s1 = dai(client, master, d["spada"], grado=10)["id"]
    s2 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s2, grado=5)
    lista = [a for a in conosciute(client, master) if a["abilita_id"] == d["spada"]]
    assert [(a["id"], a["grado"], a["grado_nodo"], a["istanze"], a["istanza_n"], a["grado_abilita"]) for a in lista] == \
        [(s1, 10, 10, 2, 1, 10), (s2, 5, 5, 2, 2, 10)]
    assert [len(a["percorsi"]) for a in lista] == [1, 1]
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        assert [db.get(PgAbilita, x).fuso_in_id for x in (s1, s2)] == [None, None]
        assert PA.nodo_padroneggiato(db, pg, d["spada"]).id == s1
        assert PA.istanza_in_apprendimento(db, pg, d["spada"], crea=False).id == s2
    assert stima(client, master, s2)["danno"] == stima(client, master, s1)["danno"] == [10, 10]


def test_d100_the_base_grade_is_the_node_else_the_highest_instance(client, master):
    """Sostituisce la somma di D62: il grado della skill di base è quello del nodo padroneggiato; se non c'è, quello
    dell'istanza più alta."""
    d = spade(client, master)
    s1 = dai(client, master, d["spada"], grado=4)["id"]
    s2 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s2, grado=3)
    with SessionLocal() as db:
        assert PA.grado_abilita(db, db.get(PgAbilita, s2)) == 4 and PA.nodo_padroneggiato(db, db.get(Character, 1), d["spada"]) is None
    imposta(client, master, s2, grado=10)                                        # la seconda arriva a X per prima: è lei il nodo
    with SessionLocal() as db:
        assert PA.nodo_padroneggiato(db, db.get(Character, 1), d["spada"]).id == s2
        assert PA.grado_abilita(db, db.get(PgAbilita, s1)) == 10
    imposta(client, master, s1, grado=10)                                        # la prima la raggiunge: si fonde con il nodo che c'è
    s3 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s3, grado=10)
    with SessionLocal() as db:
        assert [db.get(PgAbilita, x).fuso_in_id for x in (s1, s2, s3)] == [s2, None, s2]
        assert PA.grado_abilita(db, db.get(PgAbilita, s3)) == 30
    assert [a["grado_nodo"] for a in conosciute(client, master)] == [30]


def test_d100_an_instance_that_reaches_x_by_progress_fuses_and_one_that_goes_back_leaves(client, master):
    d = spade(client, master)
    s1 = dai(client, master, d["spada"], grado=10)["id"]
    s2 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s2, grado=9, pct=50)
    r = client.post(f"{API}/istanze/{s2}/avanza", json={"punti": 60}, headers=master)   # il Master dà un avanzamento: arriva a X
    assert r.status_code == 200, r.text
    assert [(a["id"], a["grado_nodo"]) for a in r.json()["abilita"]] == [(s1, 20)]
    with SessionLocal() as db:
        assert db.get(PgAbilita, s2).fuso_in_id == s1
    # il percorso appena fuso deve ancora chiudere il suo ciclo: la passiva nasce su di lui, e ha il suo ramo da aprire
    a = per_id(client, master)[s1]
    assert (a["ciclo_chiuso"], a["chiudi_id"], a["evolve_id"], a["puo_evolvere"]) == (False, s1, s1, True)
    particolare(client, master, s1, "specializzazioni", lama(5))
    a = per_id(client, master)[s1]
    assert (a["chiudi_id"], a["evolve_id"]) == (s2, s1)
    particolare(client, master, s2, "specializzazioni", lama(7))
    assert "ha già chiuso il suo ciclo" in particolare(client, master, s2, "specializzazioni", lama(1), 422)["detail"]
    # una correzione del Master riporta il percorso sotto X: torna un'istanza in apprendimento, con ciò che ha
    imposta(client, master, s2, grado=9)
    assert [(a["id"], a["grado_nodo"], a["istanze"]) for a in conosciute(client, master)] == [(s1, 10, 2), (s2, 9, 2)]
    imposta(client, master, s2, grado=10)
    # se scende il nodo, il nodo diventa il percorso rimasto a X
    imposta(client, master, s1, grado=8)
    with SessionLocal() as db:
        assert [db.get(PgAbilita, x).fuso_in_id for x in (s1, s2)] == [None, None]
        assert PA.nodo_padroneggiato(db, db.get(Character, 1), d["spada"]).id == s2
    # un grado fuori da 1…X non si scrive: il grado di una riga non supera X, la somma è del nodo
    assert "va da 1 a 10" in imposta(client, master, s2, 422, grado=20)["detail"]


def test_d100_the_use_history_of_fused_paths_is_kept(client, master):
    d = spade(client, master)
    s1 = dai(client, master, d["spada"], grado=10)["id"]
    usa(client, master, s1)
    s2 = riapprendi(client, master, s1)["id"]
    usa(client, master, s2)
    usa(client, master, s2)                                                      # la seconda istanza si usa al grado di Spada
    imposta(client, master, s2, grado=10)
    with SessionLocal() as db:                                                   # le righe dello storico indicano ancora il loro percorso
        assert db.execute(select(UsoAbilita.istanza_id, func.count()).group_by(UsoAbilita.istanza_id)
                          .order_by(UsoAbilita.istanza_id)).all() == [(s1, 1), (s2, 2)]
    assert len(storico(client, master, s1)) == 3                                 # il nodo: lo storico di tutti i suoi percorsi
    assert [u["istanza_id"] for u in storico(client, master, s2)] == [s2, s2]    # il percorso: il suo solo (per la sua passiva)
    usa(client, master, s2)                                                      # chi indica il percorso usa il nodo
    nodo = per_id(client, master)[s1]
    assert nodo["usi"] == 4 and [p["usi"] for p in nodo["percorsi"]] == [2, 2]
    assert len(storico(client, master, s1)) == 4 and len(storico(client, master, s2)) == 2


def test_d100_removing_the_node_removes_its_paths_and_a_learning_instance_stays(client, master):
    d = spade(client, master)
    i = due_percorsi(client, master, d)
    s3 = riapprendi(client, master, i["s1"])["id"]
    r = client.delete(f"{API}/istanze/{i['s1']}", headers=master)
    assert r.status_code == 409 and "2 rami" in r.json()["detail"]               # i rami di tutti i percorsi
    # togliere un solo percorso: lui e il ramo nato da lui; il nodo resta
    assert client.delete(f"{API}/istanze/{i['s2']}?rami=true", headers=master).status_code == 200
    assert [(a["id"], a["grado_nodo"]) for a in conosciute(client, master)] == [(i["s1"], 10), (i["iaido"], 10), (s3, 1)]
    s2 = riapprendi(client, master, i["s1"])["id"]
    imposta(client, master, s2, grado=10)
    assert client.delete(f"{API}/istanze/{i['s1']}?rami=true", headers=master).status_code == 200
    assert [a["id"] for a in conosciute(client, master)] == [s3]                 # l'istanza in apprendimento non si tocca


def test_d100_where_progress_goes_when_the_ability_is_mastered(client, master):
    """D92, D93, D100: ciò che andrebbe su un nodo padroneggiato va all'istanza in apprendimento, o ne nasce una."""
    c = cat(client, master)
    d = spade(client, master)
    s1 = dai(client, master, d["spada"], grado=10)["id"]
    passiva = nuova(client, master, "passiva", "Occhio di falco")
    dai(client, master, passiva)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        assert PA.istanza_in_apprendimento(db, pg, d["spada"], crea=False) is None
        nuova_ist = PA.istanza_in_apprendimento(db, pg, d["spada"])             # nasce accanto al nodo, al grado I
        assert (nuova_ist.grado, nuova_ist.pct, nuova_ist.parent_id, nuova_ist.fuso_in_id, nuova_ist.provvisoria) == (1, 0, None, None, False)
        assert PA.istanza_in_apprendimento(db, pg, d["spada"]).id == nuova_ist.id   # la seconda volta è lei
        altra = PA.riapprendi(db, nuova_ist)
        altra.grado, altra.pct = 4, 10.0
        db.flush()
        assert PA.istanza_in_apprendimento(db, pg, d["spada"]).id == altra.id       # fra più d'una, la più alta
        assert PA.istanza_in_apprendimento(db, pg, passiva) is None                 # una passiva non matura progresso
        assert PA.istanza_in_apprendimento(db, pg, sfera(c, "Vis")) is None         # non è un'abilità
        assert PA.nodo_padroneggiato(db, pg, d["spada"]).id == s1
        db.rollback()


def test_d100_a_granted_level_never_fuses(client, master):
    """Il livello concesso è della fonte: accanto a un nodo padroneggiato resta una riga a sé (D81)."""
    from test_passo9 import dai as dai_titolo
    from test_passo9 import titolo
    d = spade(client, master)
    s1 = dai(client, master, d["spada"], grado=10)["id"]
    tid = titolo(client, master, "Maestro d'armi",
                 concessioni=[{"oggetto_id": d["spada"], "vincolata": True, "parametri": {"grado": 10}}])["id"]
    dai_titolo(client, master, 1, tid)
    # (la concessione vincolata dà il suo insight, che per chi ha l'abilità a X apre un nuovo percorso: D92, D95)
    lista = [a for a in conosciute(client, master) if a["abilita_id"] == d["spada"] and a["grado"] == 10]
    assert len(lista) == 2 and all(len(a["percorsi"]) == 1 for a in lista)
    assert {a["grado_abilita"] for a in lista} == {10}                           # non si sommano (scelta 1300)
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.fuso_in_id.is_not(None))) == 0
        with pytest.raises(IntegrityError):                                      # e il database lo rifiuta
            concessa = db.scalar(select(PgAbilita).where(PgAbilita.concessione_id.is_not(None)))
            concessa.fuso_in_id = s1
            db.flush()
        db.rollback()


# ================================================================ D100: una passiva vale solo sotto il suo nodo

def test_d100_a_sheet_bonus_of_a_sibling_branch_is_silent(client, master):
    """«Sì, tace»: il bonus alla scheda di un ramo vale usando quel ramo o un suo discendente. Sulla scheda, dove non
    c'è un'azione, si legge il valore di base e la spiegazione dice che cosa tace e perché."""
    d = spade(client, master)
    s = dai(client, master, d["spada"], grado=10)["id"]
    iaido = dai(client, master, d["iaido"], grado=10)["id"]
    scherma = dai(client, master, d["scherma"], grado=10)["id"]
    arco = dai(client, master, nuova(client, master, "skill", "Arco", mech=COLPO), grado=10)["id"]
    base = soglia_critico(client, master, s)
    prima = next(x for x in scheda(client, master)["derived"] if x.get("key") == "critico")["value"]
    specializza(client, master, s, [critico(3)])
    specializza(client, master, iaido, [critico(5)])
    specializza(client, master, scherma, [critico(7)])
    # la scheda: il critico è quello di base; i tre bonus sono elencati, non applicati, con il nodo a cui appartengono
    riga = next(x for x in scheda(client, master)["derived"] if x.get("key") == "critico")
    assert riga["value"] == prima and not [x for x in riga["modificatori"]["applicati"] if x["origine"] == "specializzazione"]
    assert [(x["effetto"], x["motivo"]) for x in riga["modificatori"]["scartati"]] == [
        ("+3", "vale solo usando «Spada» o un suo ramo"), ("+5", "vale solo usando «Spada: Iaido» o un suo ramo"),
        ("+7", "vale solo usando «Spada: Scherma» o un suo ramo")]
    # l'azione: con Iaido valgono il suo e quello di Spada; quello di Scherma tace. E viceversa
    assert soglia_critico(client, master, iaido) == base + 8
    assert soglia_critico(client, master, scherma) == base + 10
    assert soglia_critico(client, master, s) == base + 3                         # i rami sono discendenti: tacciono
    assert soglia_critico(client, master, s, [iaido]) == base + 8                # Spada eseguita con Iaido
    assert soglia_critico(client, master, arco) == base                          # un altro albero: tacciono tutti
    # ogni specializzazione dice quali suoi modificatori sono legati al nodo
    assert [m["sotto_il_nodo"] for m in per_id(client, master)[iaido]["specializzazioni"][0]["modificatori"]] == [True]
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        mods = MOD.del_portatore(db, pg)
        assert [(m["nodo"]["abilita_id"], bool(m.get("tace"))) for m in mods if m.get("nodo")] == \
            [(d["spada"], True), (d["iaido"], True), (d["scherma"], True)]
        nel = MOD.del_portatore(db, pg, in_uso=[d["iaido"], d["spada"]])
        assert [bool(m.get("tace")) for m in nel if m.get("nodo")] == [False, False, True]
        par = USO.paradigma(db, pg, db.get(PgAbilita, iaido))
        uso = uso_azione(db, pg, par)
        assert uso["valori"]["stat"]["critico"] == pytest.approx(prima + 8) and "valori" not in uso_azione(db, pg, USO.paradigma(db, pg, db.get(PgAbilita, arco)))


def test_d100_other_bonuses_of_a_specialization_keep_counting_until_the_author_answers(client, master):
    """Solo i valori che un'azione legge per chi agisce sono legati al nodo. Un bonus a una statistica, a un massimo
    o a una difesa non sarebbe mai letto da un'azione: resta sempre attivo (DOMANDE_IN_SOSPESO, «Dopo D91–D100»)."""
    assert calcolo.DERIVATE_DI_AZIONE == ("precisione", "critico", "moltFis", "moltMag")
    assert set(calcolo.DERIVATE_DI_AZIONE) <= set(E_STAT())
    d = spade(client, master)
    s = dai(client, master, d["spada"], grado=10)["id"]
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, master)["totals"]["STR"]
    blocco = next(x for x in scheda(client, master)["derived"] if x.get("key") == "blocco")["value"]
    r = specializza(client, master, s, [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5},
                                        {"bersaglio_tipo": "derivata", "derivata": "blocco", "tipo": "somma", "valore": 4}])
    assert [m["sotto_il_nodo"] for m in next(a for a in r["abilita"] if a["id"] == s)["specializzazioni"][0]["modificatori"]] == [False, False]
    c = scheda(client, master)
    assert c["totals"]["STR"] == prima + 5
    assert next(x for x in c["derived"] if x.get("key") == "blocco")["value"] == blocco + 4


def E_STAT() -> tuple:
    from app.routers.scontri import STAT_SCONTRO
    return STAT_SCONTRO


def test_d100_the_single_calculation_skips_a_silent_modifier_and_says_why():
    def m(valore, tipo="somma", **kw):
        return {"tipo": tipo, "fonte": "passiva", "valore": valore, "bersaglio_tipo": "derivata", "derivata": "critico",
                "origine": {"tipo": "specializzazione", "id": 1, "nome": "Spada: specializzazione del ciclo 1"}, **kw}
    nodo = {"abilita_id": 7, "nome": "Spada"}
    mods = [m(5, nodo=nodo), m(2), m(50, "imposta", nodo={"abilita_id": 8, "nome": "Arco"})]
    fuori = calcolo.nel_contesto(mods)
    e = calcolo.calcola(10, fuori)
    assert e["valore"] == 12 and [x["valore"] for x in e["applicati"]] == [2]
    assert [(x["valore"], x["motivo"]) for x in e["scartati"]] == [(5, "vale solo usando «Spada» o un suo ramo"),
                                                                    (50, "vale solo usando «Arco» o un suo ramo")]
    dentro = calcolo.nel_contesto(fuori, [7, 3])                                 # ricalcolato: ciò che taceva torna a valere
    assert calcolo.calcola(10, dentro)["valore"] == 17 and "tace" not in dentro[0] and dentro[2]["tace"]
    assert calcolo.calcola(10, calcolo.nel_contesto(mods, [8]))["valore"] == 52  # un `imposta` che vale sostituisce la base
    assert calcolo.spiega(e)["scartati"][0]["motivo"] == "vale solo usando «Spada» o un suo ramo"
    assert calcolo.legato_al_nodo(mods[0]) and not calcolo.legato_al_nodo({"bersaglio_tipo": "derivata", "derivata": "blocco"})
    # D98 + D100: gli usi per ricarica dati da una specializzazione valgono per il suo nodo e i suoi discendenti
    madri = {1: [], 2: [1], 3: [1], 9: []}
    assert [MOD.fuori_dal_nodo(madri, 1, x) for x in (1, 2, 9, None)] == [False, False, True, True]
    assert MOD.fuori_dal_nodo(madri, 2, 1) and MOD.fuori_dal_nodo(madri, 2, 3)   # la madre e il ramo fratello: fuori
    assert not calcolo.legato_al_nodo({"bersaglio_tipo": "statistica", "statistica_id": 1})
    # il motore: chi agisce usa i valori calcolati per l'azione; ogni altro combattente i suoi
    c = {"id": "p1", "stat": {"critico": 10, "blocco": 3}, "status": []}
    valori = {"stat": {"critico": 15}, "calcolo": {}, "tetti": {"critico": 12}}
    assert E.stat(c, "critico") == 10 and E.stat(c, "critico", None, valori) == 15
    assert E.stat(c, "blocco", None, valori) == 3                                # ciò che il contesto non porta resta il suo
    # ciò che dura oltre l'azione non porta i valori dell'azione, e una finestra in attesa non li mostra a un client
    assert E.uso_di({"_uso": {"grado": 2, "valori": valori, "note": ["x"]}}) == {"grado": 2}
    w = {"id": "r1", "tipo": "reazione", "uso": {"grado": 2, "valori": valori}}
    assert E.finestra_pubblica(w) == {"id": "r1", "tipo": "reazione", "uso": {"grado": 2}} and "valori" in w["uso"]
    stato = E.new_state([E.combatant("p1", "A", "alleati", 10)], {}, {})
    stato["in_attesa"] = [w]
    assert E.public(stato)["in_attesa"] == [{"id": "r1", "tipo": "reazione", "uso": {"grado": 2}}] and "valori" in stato["in_attesa"][0]["uso"]


# ================================================================ D99: più genitori (solo schema)

def test_d99_the_ancestor_walk_handles_several_parents_and_counts_a_common_ancestor_once():
    # un solo genitore: l'esito di sempre (status derivati, rami)
    assert ST.catena_di({1: None, 2: 1, 3: 2}, 3) == [3, 2, 1] and ST.catena_di({1: None}, 9) == []
    assert ST.catena_di({1: 2, 2: 1}, 1) == [1, 2]                               # un ciclo non blocca
    # una sintesi: due genitori con un antenato comune
    g = {1: [], 2: [1], 3: [1], 4: [2, 3], 5: [4], 6: [], 7: [3, 6]}
    assert ST.catena_di(g, 4) == [4, 2, 3, 1]                                    # per livelli, il comune una volta sola
    assert ST.catena_di(g, 5) == [5, 4, 2, 3, 1]
    assert ST.catena_di(g, 7) == [7, 3, 6, 1]                                    # rami di alberi diversi: due radici


def sintesi(client, master, d) -> int:
    """«Iai-Scherma»: deriva da Iaido (il primo genitore) e ha Scherma come genitore in più."""
    sint = nuova(client, master, "skill", "Iai-Scherma", deriva_da_id=d["iaido"], mech=COLPO)
    with SessionLocal() as db:
        assert AB.imposta_genitori(db, sint, [d["scherma"]]) == [d["scherma"]]
        db.commit()
    return sint


def test_d99_a_definition_can_have_more_than_one_parent(client, master):
    d = spade(client, master)
    arco = nuova(client, master, "skill", "Arco")
    sint = sintesi(client, master, d)
    with SessionLocal() as db:
        assert AB.genitori(db)[sint] == [d["iaido"], d["scherma"]] and AB.altri_genitori(db, sint) == [d["scherma"]]
        assert AB.catena(db, sint) == [sint, d["iaido"], d["scherma"], d["spada"]]
        assert AB.radici(db, sint) == [d["spada"]] and AB.con_piu_genitori(db)
        assert AB.e_un(db, sint, d["scherma"]) and AB.e_un(db, sint, d["iaido"]) and AB.e_un(db, sint, d["spada"])
        assert not AB.e_un(db, d["scherma"], sint) and not AB.e_un(db, sint, arco)
        assert AB.discendenti(db, d["scherma"]) == {sint} and AB.discendenti(db, d["spada"]) == {d["iaido"], d["scherma"], sint}
        defs = {x["id"]: x for x in AB.definizioni(db)}
        assert defs[sint]["genitori_ids"] == [d["iaido"], d["scherma"]] and defs[sint]["deriva_da_id"] == d["iaido"]
        assert defs[sint]["deriva_catena"] == [sint, d["iaido"], d["scherma"], d["spada"]]
        assert (defs[d["iaido"]]["rami"], defs[d["scherma"]]["rami"], defs[d["spada"]]["rami"]) == (1, 1, 2)
        # le regole dello schema, tutte verificate dal servizio
        for genitori, atteso in (([sint], "non può derivare da se stessa"), ([d["iaido"]], "già la skill da cui deriva"),
                                 ([999999], "deriva da una skill del catalogo"), ("x", "un elenco di id"), ([True], "un elenco di id")):
            with pytest.raises(AB.AbilitaNonValida, match=atteso):
                AB.imposta_genitori(db, sint, genitori)
        with pytest.raises(AB.AbilitaNonValida, match="non può derivare da se stessa"):
            AB.imposta_genitori(db, d["scherma"], [sint])                        # un ciclo passando dal genitore in più
        with pytest.raises(AB.AbilitaNonValida, match="indica prima la skill da cui deriva"):
            AB.imposta_genitori(db, arco, [d["spada"]])
        with pytest.raises(AB.AbilitaNonValida, match="non può derivare da se stessa"):
            AB.modifica(db, d["spada"], deriva_da_id=sint)                       # nemmeno cambiando il primo genitore
        db.rollback()
        assert AB.imposta_genitori(db, sint, [arco, d["scherma"]]) == [arco, d["scherma"]]
        assert AB.radici(db, sint) == [arco, d["spada"]]                         # rami di alberi diversi: due radici
        assert AB.imposta_genitori(db, sint, []) == [] and AB.catena(db, sint) == [sint, d["iaido"], d["spada"]]
        db.rollback()
        # foreign key vere: un genitore che non esiste non si scrive, e togliere la definizione toglie le sue righe
        with pytest.raises(IntegrityError):
            db.add(AbilitaGenitore(abilita_id=sint, genitore_id=999999))
            db.flush()
        db.rollback()
        with pytest.raises(IntegrityError):
            db.add(AbilitaGenitore(abilita_id=sint, genitore_id=sint))
            db.flush()
        db.rollback()


def test_d99_a_two_parent_definition_is_valid_where_either_parent_is_required_and_inherits_both_lines_once(client, master):
    d = spade(client, master)
    sint = sintesi(client, master, d)
    s = dai(client, master, d["spada"], grado=10)["id"]
    iaido = dai(client, master, d["iaido"], grado=10)["id"]
    scherma = dai(client, master, d["scherma"], grado=10)["id"]
    nodo = dai(client, master, sint, grado=10)["id"]                             # sta sotto il primo genitore
    for iid, quanto in ((s, 5), (iaido, 7), (scherma, 11), (nodo, 13)):
        particolare(client, master, iid, "specializzazioni", lama(quanto))
    lista = per_id(client, master)
    assert (lista[nodo]["parent_id"], lista[nodo]["genitori_ids"]) == (iaido, [d["iaido"], d["scherma"]])
    assert lista[s]["complessivo"] == 40                                         # la sintesi si conta una volta sola
    with SessionLocal() as db:
        assert PA.grado_complessivo(db, db.get(PgAbilita, s)) == 40
        pg = db.get(Character, 1)
        # vale dove è richiesto l'uno o l'altro genitore (D64), e dove è richiesta la radice; una volta sola
        for richiesta, attesi in ((scherma, [scherma, nodo]), (iaido, [iaido, nodo]), (s, [s, iaido, nodo, scherma]), (nodo, [nodo])):
            [albero] = USO.alberi(db, pg, db.get(PgAbilita, richiesta))
            assert [n["id"] for n in albero["nodi"]] == attesi
        par = USO.paradigma(db, pg, db.get(PgAbilita, scherma), [nodo])
        assert par["attivi"] == [sint, d["iaido"], d["scherma"], d["spada"]] and par["esclusi"] == []
        assert USO.paradigma(db, pg, db.get(PgAbilita, iaido))["esclusi"] == [scherma, nodo]
    # eredita le passive di entrambe le linee, e quella dell'antenato comune una volta sola
    assert stima(client, master, nodo)["danno"] == [46, 46]                      # 10 + 13 + Iaido 7 + Scherma 11 + Spada 5
    assert stima(client, master, scherma, [nodo])["danno"] == [46, 46]           # Scherma eseguita con la sintesi
    assert stima(client, master, iaido, [nodo])["danno"] == [46, 46]
    assert stima(client, master, scherma)["danno"] == [26, 26]                   # non vale il contrario
    # nel motore: chi cita Scherma trova anche la sintesi
    with SessionLocal() as db:
        voce = next(a for a in USO.per_motore(db, db.get(Character, 1)) if a["id"] == f"ist:{nodo}")
    assert voce["antenati"] == [d["iaido"], d["scherma"], d["spada"]]


# ================================================================ la revisione 0027

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0027").module


def test_revision_0027_constants_equal_the_app(client):
    rev = revisione()
    from app import models
    assert (rev.revision, rev.down_revision) == ("0027", "0026")
    assert rev.X_PREDEFINITO == AB.X_PREDEFINITO and rev.CON_CICLI == PA.CON_SPECIALIZZAZIONI
    assert rev.CK_FUSO_IN in {str(c.sqltext) for c in models.PgAbilita.__table__.constraints if hasattr(c, "sqltext")}
    assert {rev.FK_PG, rev.FK_NPC} <= {c.name for c in models.PgAbilita.__table__.constraints}


def test_revision_0027_picks_one_node_per_ability_and_is_idempotent():
    rev = revisione()
    # (id, è a X, concessione, fuso in)
    assert rev.nodi([(1, True, None, None), (2, True, None, None), (3, False, None, None)]) == {1: None, 2: 1, 3: None}
    assert rev.nodi([(1, True, None, 2), (2, True, None, None), (3, True, None, 2)]) == {1: 2, 2: None, 3: 2}   # il nodo che c'è resta
    assert rev.nodi([(1, False, None, None), (2, True, None, 1), (3, True, None, 1)]) == {1: None, 2: None, 3: 2}  # il nodo è sceso
    assert rev.nodi([(1, True, 9, None), (2, True, None, None)]) == {1: None, 2: None}                          # il livello concesso non entra
    assert rev.nodi([(5, False, None, None)]) == {5: None} and rev.nodi([]) == {}


def test_revision_0027_back_and_forth(client, master):
    rev = revisione()
    d = spade(client, master)
    i = due_percorsi(client, master, d)
    sint = sintesi(client, master, d)
    s3 = riapprendi(client, master, i["s1"])["id"]
    prima = conosciute(client, master)
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    insp = inspect(engine)
    assert "fuso_in_id" not in {c["name"] for c in insp.get_columns("pg_abilita")}
    assert "abilita_genitore" not in insp.get_table_names()
    assert not {rev.FK_PG, rev.FK_NPC} & {f["name"] for f in insp.get_foreign_keys("pg_abilita")}
    with engine.begin() as conn:                                                 # le istanze sono tutte lì, con il loro grado
        assert conn.execute(select(rev.pg_abilita.c.id, rev.pg_abilita.c.grado).where(rev.pg_abilita.c.abilita_id == d["spada"])
                            .order_by(rev.pg_abilita.c.id)).all() == [(i["s1"], 10), (i["s2"], 10), (s3, 1)]
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    dopo = conosciute(client, master)
    assert dopo == prima                                                         # la fusione rinasce uguale, dai dati
    with SessionLocal() as db:
        assert [db.get(PgAbilita, x).fuso_in_id for x in (i["s1"], i["s2"], s3)] == [None, i["s1"], None]
        assert AB.altri_genitori(db, sint) == []                                 # i genitori in più si perdono tornando indietro
    engine.dispose()
    with engine.begin() as conn:
        assert rev.fondi(conn) == 0                                              # rieseguita non fa nulla
    # il programma funziona: una nuova istanza arriva a X e si fonde, senza riusare un id
    imposta(client, master, s3, grado=10)
    assert next(a for a in conosciute(client, master) if a["id"] == i["s1"])["grado_nodo"] == 30
    assert riapprendi(client, master, i["s1"])["id"] > s3


def test_revision_0027_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert "fuso_in_id" in {x["name"] for x in inspect(c).get_columns("pg_abilita")}
        assert "ck_pg_abilita_fuso_in" in {x["name"] for x in inspect(c).get_check_constraints("pg_abilita")}
        assert {x["name"] for x in inspect(c).get_columns("abilita_genitore")} == {"abilita_id", "genitore_id"}
        assert {x["name"] for x in inspect(c).get_foreign_keys("abilita_genitore")} == \
            {"fk_abilita_genitore_abilita_id_abilita", "fk_abilita_genitore_genitore_id_abilita"}
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.connect() as c:
        command.downgrade(_config(c), revisione().down_revision)
    with eng.connect() as c:
        assert "fuso_in_id" not in {x["name"] for x in inspect(c).get_columns("pg_abilita")}
        assert "abilita_genitore" not in inspect(c).get_table_names()
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0027_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0027_fusione_nodi.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo


def test_only_the_ability_modules_touch_the_new_structures():
    """Un modulo per tabella: `abilita_genitore` la legge e la scrive solo app/abilita.py; `fuso_in_id` lo scrive solo
    app/pg_abilita.py."""
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        testo = f.read_text(encoding="utf-8")
        if f.name not in ("abilita.py", "models.py"):
            assert "AbilitaGenitore" not in testo, f.name
        if f.name not in ("pg_abilita.py", "models.py"):
            assert "fuso_in_id =" not in testo and "fuso_in_id=" not in testo, f.name
