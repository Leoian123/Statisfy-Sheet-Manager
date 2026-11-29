"""D120 (effetto aggiunto sull'istanza di uno status), D121 (il dato di un comportamento sta sull'abilità), D122 (la
regola di ramo). docs/migrazione/archivio/D120_D122.md."""
import copy
import random
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select

from app import abilita as AB
from app import config, status
from app import dati_comportamento as DC
from app import engine as E
from app import modificatori as MOD
from app import status_istanze as SI
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import AbilitaDato, Character, Scontro, Status, StatusIstanzaAggiunta, VoceFlag
from conftest import dai_abilita
from migrations.runner import _config, prepara, verifica
from test_scontri import start
from test_status import sid
from test_status_istanze import T, addosso, azione, dai, decisioni_aperte, scheda

PASSIVA_VUOTA = {"v": 1, "tipo": "passiva"}


def revisione(quale: str):
    return ScriptDirectory.from_config(_config()).get_revision(quale).module


def catalogo(client, master) -> dict:
    return client.get("/api/abilita", headers=master).json()


def crea_abilita(client, master, atteso=201, **corpo) -> dict:
    r = client.post("/api/abilita", json=corpo, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


# ================================================================ D120 — effetto aggiunto

def test_a_reflective_shield_on_an_ally_reflects_and_goes_away_with_the_shield(client, master):
    """La passiva «Scudo riflettente» (usando «Barriera»): lo Scudo che Kelvin lancia su un alleato porta anche ciò
    che fa «Spine», al 30%. L'alleato riflette; dissolto lo Scudo, la riflessione se ne va con lui."""
    scudo, spine = sid("Scudo"), sid("Spine")
    barriera = dai_abilita(client, master, 1, "Barriera", M(EFF("status_applica", F("fissa", min=10), lato="alleato",
                                                                status="Scudo", turni=5), mp=0, tiro_colpire=False))
    dai_abilita(client, master, 1, "Dissolvi", M(EFF("dispel", lato="alleato", modo="buoni"), mp=0, tiro_colpire=False))
    dai_abilita(client, master, 1, "Scudo riflettente", tipo="passiva", vale_usando_id=barriera["abilita_id"],
                aggiunte=[{"status_id": scudo, "aggiunge_status_id": spine, "valore": 30}])
    cat = catalogo(client, master)
    passiva = next(a for a in cat["abilita"] if a["nome"] == "Scudo riflettente")
    assert passiva["aggiunte"] == [{"status_id": scudo, "aggiunge_status_id": spine, "valore": 30.0}]
    sc = start(client, master)
    sc = azione(client, master, sc, "Barriera", bersaglio="p2", attore="p1")
    alleato = sc["state"]["combattenti"]["p2"]
    [st] = [x for x in alleato["status"] if x["status_id"] == scudo]
    assert [(a["status_id"], a["valore"], a["mod"]) for a in st["aggiunte"]] == [(spine, 30, {"riflesso": True})]
    # scritto sull'istanza, una volta, alla nascita: la riga c'è nel database, e la scheda la mostra
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(StatusIstanzaAggiunta)) == 1
    [riga] = [x for x in scheda(client, master, 2)["status"] if x["status_id"] == scudo]
    assert [(a["nome"], a["valore"]) for a in riga["aggiunte"]] == [("Spine", 30)]

    def colpisci() -> float:
        """Il lupo colpisce l'alleato con 100 danni puri (niente difese né scudi): quanto gli torna indietro. Lo stato
        è quello dello scontro, riletto dalle tabelle come prima di ogni azione."""
        with SessionLocal() as db:
            s = copy.deepcopy(db.get(Scontro, sc["id"]).state)
            SI.carica(db, s)
        lupo, al = s["combattenti"]["n1"], s["combattenti"]["p2"]
        prima = lupo["hp"]
        E.deal(E.Ctx(s, None, random.Random(0)), lupo, al, 100, TD.PURO, can_crit=False)
        return prima - lupo["hp"]
    assert colpisci() == 30  # l'alleato riflette il 30% del danno che subisce
    # chi non porta lo scudo di Kelvin non riflette: l'effetto è dell'istanza, non di chi la porta
    assert not E.statuses(sc["state"]["combattenti"]["p1"], "riflesso")
    sc = azione(client, master, sc, "Dissolvi", bersaglio="p2", attore="p1")
    assert not [x for x in sc["state"]["combattenti"]["p2"]["status"] if x["status_id"] == scudo]
    assert colpisci() == 0
    with SessionLocal() as db:  # finisce con l'istanza (ON DELETE CASCADE)
        assert db.scalar(select(func.count()).select_from(StatusIstanzaAggiunta)) == 0


def test_the_addition_is_written_once_at_birth_and_only_with_the_use_condition(client):
    """Senza l'azione indicata da «Vale usando» non c'è; riapplicato, lo status resta com'è nato (D114)."""
    with SessionLocal() as db:
        tab = status.per_scontro(db)
    scudo, spine = status.risolvi(tab, "Scudo"), status.risolvi(tab, "Spine")
    passiva = {"nome": "Scudo riflettente", "mech": PASSIVA_VUOTA, "vale_usando": {"abilita_id": 900, "nome": "Barriera"},
               "aggiunte": [{"status_id": scudo, "aggiunge_status_id": spine, "valore": None}]}
    eric = E.combatant("p1", "Eric", "alleati", 1000, abilita=[passiva])
    s = E.new_state([eric, E.combatant("p2", "Ada", "alleati", 1000)], status=tab)
    ctx = E.Ctx(s, None, random.Random(0))
    ada = s["combattenti"]["p2"]
    with ctx.agisce(eric, {"nome": "Altro", "abilita_id": 901}):
        E.add_status(ctx, eric, ada, scudo, valore=50, turni=3)
    assert "aggiunte" not in ada["status"][0]
    ada["status"] = []
    with ctx.agisce(eric, {"nome": "Barriera", "abilita_id": 900}):
        E.add_status(ctx, eric, ada, scudo, valore=50, turni=3)
    # intensità vuota = quella dell'istanza
    assert [(a["status_id"], a["valore"]) for a in ada["status"][0]["aggiunte"]] == [(spine, 50)]
    assert E.statuses(ada, "riflesso")[0]["valore"] == 50
    E.add_status(ctx, eric, ada, scudo, valore=70, turni=3)  # riapplicato fuori dall'azione: si somma, nient'altro
    assert len(ada["status"]) == 1 and len(ada["status"][0]["aggiunte"]) == 1


def test_modifier_collection_reads_the_added_definitions(client, master):
    """`modificatori._da_status` e il motore leggono anche le righe dello status aggiunto."""
    with SessionLocal() as db:
        fiacco = status.crea(db, "Fiacco", polarita="cattivo", modificatori=[
            {"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "aumenta", "valore": None}])
        db.commit()
        tab = status.per_scontro(db)
        fiacco_id = fiacco.voce_id
    passiva = {"nome": "Veleno che indebolisce", "mech": PASSIVA_VUOTA,
               "aggiunte": [{"status_id": sid("Veleno"), "aggiunge_status_id": fiacco_id, "valore": -20}]}
    eric = E.combatant("p1", "Eric", "alleati", 1000, abilita=[passiva])
    lupo = E.combatant("n1", "Lupo", "nemici", 1000, stat_vals={"precisione": 100})
    s = E.new_state([eric, lupo], status=tab)
    ctx = E.Ctx(s, None, random.Random(0))
    with ctx.agisce(eric, {"nome": "Morso", "abilita_id": 1}):
        E.add_status(ctx, eric, s["combattenti"]["n1"], sid("Veleno"), valore=5, turni=3)
    assert E.stat(s["combattenti"]["n1"], "precisione", s) == 80
    # sulla scheda: dall'istanza salvata
    with SessionLocal() as db:
        p = db.get(Character, 1)
        r = SI.applica(db, p, sid("Veleno"), valore=5, aggiunte=[{"status_id": fiacco_id, "valore": -20}])
        db.commit()
        righe = [m for m in MOD.del_portatore(db, p) if m["origine"].get("id") == fiacco_id]
        assert [(m["derivata"], m["valore"], m["origine"]["istanza"]) for m in righe] == [("precisione", -20, r.id)]


# ================================================================ D121 — il dato di un comportamento

def test_a_behaviour_is_saved_only_with_its_datum_and_a_sketch_stays_allowed(client, master):
    cat = catalogo(client, master)
    veleno = TD.rif_voce(sid("Veleno"))
    # la voce abbozzata: solo il nome, nessun comportamento
    crea_abilita(client, master, tipo="passiva", nome="Da definire")
    r = crea_abilita(client, master, 422, tipo="passiva", nome="Resistenza", flags=["resistenza"])
    assert "tipi di danno" in r["detail"]
    crea_abilita(client, master, 422, tipo="passiva", nome="Resistenza", flags=["resistenza"], dati={"resistenza": []})
    crea_abilita(client, master, 422, tipo="passiva", nome="Resistenza", flags=["resistenza"],
                 dati={"resistenza": [{"tipo_danno": "Veleno"}]})  # un nome non è un riferimento
    r = crea_abilita(client, master, tipo="passiva", nome="Resistenza al Veleno", flags=["resistenza"],
                     dati={"resistenza": [{"tipo_danno": veleno}, {"tipo_danno": "fisico"}]})
    a = next(x for x in r["abilita"] if x["id"] == r["id"])
    assert [e["tipo_danno"] for e in a["dati"]["resistenza"]] == [veleno, "fisico"] and a["senza_dato"] == []
    assert a["dati"]["resistenza"][0]["nome"] == "Veleno"
    # «ogni tipo di danno»: esplicito, solo per la resistenza, mai insieme ad altri
    crea_abilita(client, master, tipo="passiva", nome="Resistenza a tutto", flags=["resistenza"],
                 dati={"resistenza": [{"tipo_danno": TD.OGNI}]})
    crea_abilita(client, master, 422, tipo="passiva", nome="Vulnerabile a tutto", flags=["vulnerabilita"],
                 dati={"vulnerabilita": [{"tipo_danno": TD.OGNI}]})
    crea_abilita(client, master, 422, tipo="passiva", nome="Troppo", flags=["resistenza"],
                 dati={"resistenza": [{"tipo_danno": TD.OGNI}, {"tipo_danno": "fisico"}]})
    # «Statistica modificata»: una statistica del catalogo o una derivata
    stat = cat["statistiche"][0]["id"]
    crea_abilita(client, master, tipo="passiva", nome="Più mira", flags=["stat_mod"],
                 dati={"stat_mod": [{"derivata": "precisione"}, {"statistica_id": stat}]})
    crea_abilita(client, master, 422, tipo="passiva", nome="Mira?", flags=["stat_mod"], dati={"stat_mod": [{"derivata": "boh"}]})
    # un dato per un comportamento che non c'è
    crea_abilita(client, master, 422, tipo="passiva", nome="Spaiata", flags=[], dati={"resistenza": [{"tipo_danno": "fisico"}]})
    # provocazione e legame: il dato lo sa solo l'istanza di uno status
    assert "status" in crea_abilita(client, master, 422, tipo="passiva", nome="Provoca", flags=["provocazione"])["detail"]
    # modifica: un comportamento tolto perde il suo dato; uno nuovo senza dato non si salva
    aid = a["id"]
    r = client.patch(f"/api/abilita/{aid}", json={"flags": ["resistenza", "vulnerabilita"]}, headers=master)
    assert r.status_code == 422
    r = client.patch(f"/api/abilita/{aid}", json={"nome": "Resistenza al Veleno e al fisico"}, headers=master)
    assert r.status_code == 200, r.text
    r = client.patch(f"/api/abilita/{aid}", json={"flags": []}, headers=master)
    assert r.status_code == 200 and next(x for x in r.json()["abilita"] if x["id"] == aid)["dati"] == {}
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(AbilitaDato).where(AbilitaDato.abilita_id == aid)) == 0


def test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage(client):
    with SessionLocal() as db:  # «Veleno forte» infligge un danno suo, che è anche danno da Veleno (D41)
        forte = status.crea(db, "Veleno forte", parent_id=sid("Veleno"), danno_proprio=True).voce_id
        db.commit()
        tab = status.tipi_danno(db)
    veleno, v_forte = TD.rif_voce(sid("Veleno")), TD.rif_voce(forte)
    assert v_forte in tab["tipi"]  # un derivato di un tipo di danno è anche lui un tipo di danno
    assert TD.coperto(tab, veleno, v_forte, resistenza=True)  # resistere al Veleno copre il Veleno forte
    assert not TD.coperto(tab, v_forte, veleno, resistenza=True)  # non il contrario
    assert TD.coperto(tab, TD.OGNI, v_forte, resistenza=True) and TD.coperto(tab, TD.OGNI, "fisico", resistenza=True)
    # il danno puro (comportamento di sempre): nessuna resistenza lo copre, nemmeno «ogni tipo»; una vulnerabilità sì
    assert not TD.coperto(tab, TD.OGNI, TD.PURO, resistenza=True) and not TD.coperto(tab, TD.PURO, TD.PURO, resistenza=True)
    assert TD.coperto(tab, TD.OGNI, TD.PURO, resistenza=False) and TD.coperto(tab, TD.PURO, TD.PURO, resistenza=False)


def _passiva(flags, valore, dati=None):
    return {"nome": "P", "mech": PASSIVA_VUOTA, "comportamenti": {"flags": flags, "valore": valore, "dati": dati or {}}}


def _danno(tab, bersaglio_abilita, tipo, *, resistenze=None) -> float:
    a = E.combatant("a", "A", "nemici", 1000)
    b = E.combatant("b", "B", "alleati", 1000, abilita=bersaglio_abilita, resistenze=resistenze)
    s = E.new_state([a, b], status=tab)
    return E.deal(E.Ctx(s, None, random.Random(0)), s["combattenti"]["a"], s["combattenti"]["b"], 100, tipo,
                  can_crit=False, dot=True)


def test_a_passive_resistance_reads_its_datum_and_without_it_does_nothing(client):
    with SessionLocal() as db:
        forte = status.crea(db, "Veleno forte", parent_id=sid("Veleno"), danno_proprio=True).voce_id
        db.commit()
        tab = status.per_scontro(db)
    veleno, v_forte = TD.rif_voce(sid("Veleno")), TD.rif_voce(forte)
    assert _danno(tab, [], v_forte) == 100
    assert _danno(tab, [_passiva(["resistenza"], 50, {"resistenza": [veleno]})], v_forte) == 50  # derivazione
    assert _danno(tab, [_passiva(["resistenza"], 50, {"resistenza": [veleno]})], "fisico") == 100
    assert _danno(tab, [_passiva(["resistenza"], 50, {"resistenza": [TD.OGNI]})], "fisico") == 50
    # 2413 tolta: una resistenza senza il suo dato non vale per ogni tipo, non fa nulla
    assert _danno(tab, [_passiva(["resistenza"], 50, {})], "fisico") == 100
    # il danno puro resta com'era: le resistenze non lo toccano (né quelle dei comportamenti, né quelle fisse)
    assert _danno(tab, [_passiva(["resistenza"], 50, {"resistenza": [TD.OGNI]})], TD.PURO) == 100
    assert _danno(tab, [], TD.PURO, resistenze={"puro": 50, "fisico": 50}) == 100
    assert _danno(tab, [], "fisico", resistenze={"fisico": 50}) == 50
    assert _danno(tab, [_passiva(["vulnerabilita"], 50, {"vulnerabilita": [TD.PURO]})], TD.PURO) == 150


def test_old_passives_without_datum_are_listed_and_do_not_act(client, master):
    """Migrazione (D121): le abilità con un comportamento senza il suo dato si elencano, non si completano e non
    agiscono. Una passiva scritta prima (il flag c'è, il dato no) arriva al motore senza quel comportamento."""
    r = crea_abilita(client, master, tipo="passiva", nome="Vecchia resistenza")
    aid = r["id"]
    with SessionLocal() as db:  # com'era prima di D121: il flag senza dato
        db.add(VoceFlag(voce_id=aid, flag="resistenza", valore=None))
        db.commit()
        assert DC.senza_dato(db) == [{"id": aid, "nome": "Vecchia resistenza", "comportamento": "resistenza"}]
    with engine.connect() as conn:
        assert revisione("0041").elenca(conn) == [(aid, "Vecchia resistenza", "resistenza")]
        # D127, D128 (revisione 0044): danno a turno e danno riflesso chiedono anche loro il dato
        # D127 (0044) aggiunge i comportamenti con un tipo solo, D4/D41 (0052) l'immunità
    assert revisione("0041").RICHIEDONO_DATO == tuple(f for f in DC.RICHIESTI if f not in DC.UN_SOLO and f not in ("immunita", "portata"))
    a = next(x for x in catalogo(client, master)["abilita"] if x["id"] == aid)
    assert a["senza_dato"] == ["resistenza"]
    assert {"id": aid, "nome": "Vecchia resistenza", "comportamento": "resistenza"} in catalogo(client, master)["senza_dato"]
    dai_abilita(client, master, 1, "Vecchia resistenza", tipo="passiva")
    from app import uso
    with SessionLocal() as db:
        per = uso.per_motore(db, db.get(Character, 1))
    assert not any(x.get("comportamenti") for x in per if x["abilita_id"] == aid)


def test_a_stat_modified_passive_acts_on_the_statistics_of_its_datum(client, master):
    r = crea_abilita(client, master, tipo="passiva", nome="Occhio fino", flags=["stat_mod"],
                     dati={"stat_mod": [{"derivata": "precisione"}, {"derivata": "critico"}]})
    dai_abilita(client, master, 1, "Occhio fino", tipo="passiva")
    with SessionLocal() as db:
        righe = [m for m in MOD.del_portatore(db, db.get(Character, 1)) if m["origine"].get("id") == r["id"]]
    assert sorted(m["derivata"] for m in righe) == ["critico", "precisione"]
    assert all(m["tipo"] == "aumenta" and m["effetto"] == "permanente" for m in righe)


# ================================================================ D122 — la regola di ramo

@pytest.fixture
def albero(client):
    """L'albero di riferimento di D122 e quello della simulazione dell'autore.
    Afflizione (sì) → Veleno (no) → Veleno debole, Veleno forte; Afflizione → Tossina (no) → Tossina nera;
    Afflizione → Veleno raro (non dichiara) → Raro A, Raro B; Forma (no) → Lupo, Drago, Rana;
    Ustione da freddo ← Assiderato, Scottato; X, Y ← Afflizione, Forma; Scudo."""
    with SessionLocal() as db:
        n = {}

        def c(nome, *genitori, **kw):
            s = status.crea(db, nome, polarita="cattivo", parent_id=genitori[0] if genitori else None,
                            genitori_ids=list(genitori[1:]), **kw)
            n[nome] = s.voce_id
        c("Afflizione", unibile=True)
        status.modifica(db, sid("Veleno"), parent_id=n["Afflizione"], unibile=False)
        n["Veleno"] = sid("Veleno")
        c("Veleno debole", n["Veleno"])
        c("Veleno forte", n["Veleno"])
        c("Tossina", n["Afflizione"], unibile=False)
        c("Tossina nera", n["Tossina"])
        c("Veleno raro", n["Afflizione"])
        c("Raro A", n["Veleno raro"])
        c("Raro B", n["Veleno raro"])
        n["Forma"] = sid("Forma")
        for f in ("Lupo", "Drago", "Rana"):
            c(f, n["Forma"])
        c("Assiderato")
        c("Scottato")
        c("Ustione da freddo", n["Assiderato"], n["Scottato"])
        c("X", n["Afflizione"], n["Forma"])
        c("Y", n["Afflizione"], n["Forma"])
        n["Scudo"] = sid("Scudo")
        db.commit()
    return n


def portatore(db):
    s = E.new_state([E.combatant("p1", "Eric", "alleati", 1000), E.combatant("n1", "Lupo", "nemici", 1000)],
                    status=status.per_scontro(db))
    return s, E.Ctx(s, None, random.Random(0)), s["combattenti"]["p1"]


def applica_in_fila(db, *nomi, eccezioni=None):
    """Applica gli status in fila sullo stesso portatore, con le regole del motore, agendo; `eccezioni` = {nome:
    priorità}: l'eccezione «si unisce comunque» che una passiva di chi applica dà a quello status (sull'istanza).
    Ritorna i nomi rimasti, in ordine."""
    s, ctx, c = portatore(db)
    tab = E.catalogo(s)
    for nome in nomi:
        p = (eccezioni or {}).get(nome)
        c["abilita"] = [] if p is None else [{"nome": "Passiva", "mech": PASSIVA_VUOTA,
                                              "eccezioni": [{"status_id": status.risolvi(tab, nome), "priorita": p}]}]
        with ctx.agisce(c, {"nome": "Azione", "abilita_id": 1}):
            E.add_status(ctx, c, c, nome, turni=3)
    return [x["nome"] for x in c["status"]]


def test_branch_rule_table_of_d122(albero):
    with SessionLocal() as db:
        assert applica_in_fila(db, "Veleno debole", "Veleno forte") == ["Veleno forte"]
        assert applica_in_fila(db, "Veleno forte", "Veleno") == ["Veleno forte"]  # resta il derivato
        assert applica_in_fila(db, "Veleno forte", "Veleno debole") == ["Veleno debole"]  # a parità, il nuovo
        assert applica_in_fila(db, "Veleno forte", "Tossina nera") == ["Veleno forte", "Tossina nera"]
        s, ctx, c = portatore(db)
        E.add_status(ctx, c, c, "Veleno", turni=3)
        E.add_status(ctx, c, c, "Veleno", turni=3)
        assert [(x["nome"], x["stack"]) for x in c["status"]] == [("Veleno", 2)]  # logica degli stack
        assert applica_in_fila(db, "Lupo", "Drago") == ["Drago"]
        assert applica_in_fila(db, "Lupo", "Drago", eccezioni={"Lupo": 0, "Drago": 0}) == ["Lupo", "Drago"]
        assert applica_in_fila(db, "Assiderato", "Ustione da freddo") == ["Ustione da freddo"]
        assert applica_in_fila(db, "Assiderato", "Scottato", "Ustione da freddo") == ["Ustione da freddo"]
        assert applica_in_fila(db, "Ustione da freddo", "Assiderato") == ["Ustione da freddo"]
        assert len(applica_in_fila(db, "X", "Y")) == 1  # due genitori discordi: vale «no»
        assert applica_in_fila(db, "X", "Y") == ["Y"]
        # la priorità: il forte con priorità più alta resta
        status.modifica(db, albero["Veleno forte"], priorita=0)
        db.flush()
        assert applica_in_fila(db, "Veleno forte", "Veleno debole") == ["Veleno forte"]
        assert applica_in_fila(db, "Veleno debole", "Veleno forte") == ["Veleno forte"]
        db.rollback()
        # l'eccezione dichiarata dallo status: a priorità 0 convive, a priorità 1 vince «no» e resta il nuovo
        status.modifica(db, albero["Tossina nera"], eccezione_priorita=0)
        db.flush()
        assert applica_in_fila(db, "Tossina", "Tossina nera") == ["Tossina", "Tossina nera"]
        status.modifica(db, albero["Tossina nera"], eccezione_priorita=1)
        db.flush()
        assert applica_in_fila(db, "Tossina", "Tossina nera") == ["Tossina nera"]
        db.rollback()


def test_assiderato_and_scottato_live_together_and_propose_the_combination(client, master, albero):
    with SessionLocal() as db:
        status.crea_regola(db, albero["Assiderato"], albero["Scottato"], albero["Ustione da freddo"])
        db.commit()
        s, ctx, c = portatore(db)
        E.add_status(ctx, c, c, "Assiderato", turni=3)
        E.add_status(ctx, c, c, "Scottato", turni=3)
    assert [x["nome"] for x in c["status"]] == ["Assiderato", "Scottato"]
    assert s["combinazioni"][0]["alternative"][0]["risultato_id"] == albero["Ustione da freddo"]


def test_the_eighteen_cases_of_the_authors_simulation(albero):
    """La simulazione dell'autore (allegati/simulazione_unibile.py), con la regola «chi resta». I casi 12 e 13 usavano
    l'eccezione opposta («non si unisce mai»), che D122 non prevede: qui c'è ciò che si può descrivere."""
    with SessionLocal() as db:
        casi = [
            (("Veleno debole", "Veleno forte"), None, ["Veleno forte"]),  # 1
            (("Veleno forte", "Veleno debole"), None, ["Veleno debole"]),  # 2 declassamento: a parità il nuovo
            (("Veleno forte", "Veleno"), None, ["Veleno forte"]),  # 3 resta il derivato
            (("Veleno forte", "Tossina nera"), None, ["Veleno forte", "Tossina nera"]),  # 4 rami fratelli
            (("Lupo", "Drago"), None, ["Drago"]),  # 6
            (("Lupo", "Drago"), {"Lupo": 0, "Drago": 0}, ["Lupo", "Drago"]),  # 7 druido
            # 8: le forme del druido portano l'eccezione: la Rana nemica convive con loro (vale anche l'eccezione
            # dell'istanza già addosso)
            (("Lupo", "Drago", "Rana"), {"Lupo": 0, "Drago": 0}, ["Lupo", "Drago", "Rana"]),
            (("Lupo", "Rana"), None, ["Rana"]),  # 9
            (("Tossina", "Tossina nera"), {"Tossina nera": 0}, ["Tossina", "Tossina nera"]),  # 10
            (("Tossina", "Tossina nera"), {"Tossina nera": 1}, ["Tossina nera"]),  # 11 a parità vince «no»
            (("Tossina", "Tossina nera"), {"Tossina": 0, "Tossina nera": 0}, ["Tossina", "Tossina nera"]),  # 12
            (("Scudo", "Veleno"), None, ["Scudo", "Veleno"]),  # 13 estranei: nessun antenato comune
            (("Assiderato", "Scottato"), None, ["Assiderato", "Scottato"]),  # 14
            (("Assiderato", "Scottato", "Ustione da freddo"), None, ["Ustione da freddo"]),  # 15 due genitori
            (("Ustione da freddo", "Assiderato"), None, ["Ustione da freddo"]),  # 16
            (("X", "Y"), None, ["Y"]),  # 17 due genitori discordi (Afflizione sì, Forma no)
            (("Raro A", "Raro B"), None, ["Raro A", "Raro B"]),  # 18 ramo intermedio che non dichiara: eredita «sì»
        ]
        for seq, ecc, atteso in casi:
            assert applica_in_fila(db, *seq, eccezioni=ecc) == atteso, seq
        s, ctx, c = portatore(db)  # 5: stesso status, logica degli stack
        E.add_status(ctx, c, c, "Veleno", turni=3)
        E.add_status(ctx, c, c, "Veleno", turni=3)
        assert [(x["nome"], x["stack"]) for x in c["status"]] == [("Veleno", 2)]


def test_a_passive_gives_the_exception_to_the_statuses_its_owner_applies(client, master, albero):
    """«Le mie forme si uniscono comunque» (priorità 0): il valore sta sull'istanza, e resta nel database."""
    lupo = dai_abilita(client, master, 1, "Lupo mannaro", M(EFF("status_applica", lato="se", status="Lupo", turni=0), mp=0))
    drago = dai_abilita(client, master, 1, "Drago interiore", M(EFF("status_applica", lato="se", status="Drago", turni=0), mp=0))
    dai_abilita(client, master, 1, "Druido", tipo="passiva", eccezioni=[{"status_id": albero["Forma"], "priorita": 0}])
    sc = start(client, master)
    sc = azione(client, master, sc, "Lupo mannaro", bersaglio="p1", attore="p1")
    sc = azione(client, master, sc, "Drago interiore", bersaglio="p1", attore="p1")
    assert [x["nome"] for x in sc["state"]["combattenti"]["p1"]["status"]] == ["Lupo", "Drago"]
    assert [x["eccezione"] for x in scheda(client, master)["status"]] == [0, 0]
    assert lupo and drago


def test_the_master_applying_by_hand_follows_the_branch_rule(client, master, albero):
    dai(client, master, "Lupo", durata_s=600)
    out = dai(client, master, "Drago", durata_s=600)
    assert [x[0] for x in addosso(client, master)] == ["Drago"]
    assert any("lascia il posto a Drago" in r for r in out["registro"])
    out = dai(client, master, "Forma", durata_s=600)  # il genitore arriva dopo il derivato: resta il derivato
    assert [x[0] for x in addosso(client, master)] == ["Drago"] and any("non si unisce" in r for r in out["registro"])


def test_a_combination_with_an_empty_result_removes_both(client, master, albero):
    r = client.post("/api/status/combinazioni", json={"status_a": "Assiderato", "status_b": "Scottato", "risultato": None},
                    headers=master)
    assert r.status_code == 201, r.text
    [regola] = r.json()["combinazioni"]
    assert (regola["risultato"], regola["risultato_nome"]) == (None, None)
    r = client.post("/api/status/combinazioni", json={"status_a": "Scottato", "status_b": "Assiderato"}, headers=master)
    assert r.status_code == 422  # la stessa regola non si scrive due volte, anche con il risultato vuoto
    dai(client, master, "Assiderato", durata_s=600)
    out = dai(client, master, "Scottato", durata_s=600)
    assert len(out["richieste"]) == 1
    t = decisioni_aperte(client, master)[0]
    assert t["contenuto"]["regola_id"] == regola["id"] and t["contenuto"]["risultato_id"] is None
    assert "nulla" in t["title"]
    r = client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    assert addosso(client, master) == []  # si annullano: nessuno dei due, e niente di nuovo


def test_category_is_gone_for_everyone_and_forma_declares_no(client, master):
    r = client.post("/api/status", json={"nome": "Postura", "polarita": "buono", "categoria": "forma"}, headers=master)
    assert r.status_code == 422 and "categoria" in r.json()["detail"]
    with SessionLocal() as db:
        forma = db.get(Status, sid("Forma"))
        assert forma.unibile is False and not hasattr(forma, "categoria")
        tab = status.per_scontro(db)
    assert "forma" not in tab and all("categoria" not in d for d in tab["def"].values())
    assert not hasattr(status, "CATEGORIA_FORMA") and not hasattr(status, "CATEGORIE")
    from app import mech as MECH
    assert "trasforma" not in MECH.OPS


def test_multiple_parents_inherit_flags_and_rows_and_never_loop(client, albero):
    with SessionLocal() as db:
        status.modifica(db, albero["Assiderato"], flags=["salta_turno"])
        status.modifica(db, albero["Scottato"], flags=["tick_danno"], tipo_danno="fisico", modificatori=[
            {"bersaglio_tipo": "derivata", "derivata": "evasione", "tipo": "somma", "valore": -5}])
        db.commit()
        d = next(x for x in status.definizioni(db) if x["id"] == albero["Ustione da freddo"])
        assert {"salta_turno", "tick_danno"} <= set(d["flags"])
        assert [r["da_id"] for r in d["modificatori_ereditati"]] == [albero["Scottato"]]
        assert set(d["catena"]) >= {albero["Assiderato"], albero["Scottato"]} and d["genitori_ids"] == [
            albero["Assiderato"], albero["Scottato"]]
        assert MOD.per_status(db, [albero["Ustione da freddo"]])[albero["Ustione da freddo"]]
        with pytest.raises(status.StatusNonValido):  # mai un ciclo, per nessuna linea
            status.imposta_genitori(db, albero["Veleno"], [albero["Veleno forte"]])
        with pytest.raises(status.StatusNonValido):  # un genitore in più solo per un derivato
            status.imposta_genitori(db, albero["Scottato"], [albero["Assiderato"]])
        with pytest.raises(status.StatusNonValido):  # mai il primo genitore due volte
            status.imposta_genitori(db, albero["Ustione da freddo"], [albero["Assiderato"]])


def test_revision_0042_converts_categories_and_goes_back_and_forth(client, master):
    """Ogni categoria diventa un albero: il capostipite dichiara «unibile» = no, gli altri della categoria senza genitore
    ne derivano. Riconosciuti dalla colonna, mai dal nome."""
    giu = revisione("0042").down_revision
    forma_id = sid("Forma")
    with SessionLocal() as db:
        altra = status.crea(db, "Postura del gatto", polarita="buono").voce_id
        db.commit()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), giu)
    with engine.begin() as conn:
        st = Table("status", MetaData(), autoload_with=conn)
        assert "unibile" not in st.c and conn.scalar(select(st.c.categoria).where(st.c.voce_id == forma_id)) == "forma"
        conn.execute(st.update().where(st.c.voce_id == altra).values(categoria="forma"))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == giu and verifica(engine) == []
    with SessionLocal() as db:
        forma, postura = db.get(Status, forma_id), db.get(Status, altra)
        assert (forma.unibile, forma.parent_id, postura.parent_id) == (False, None, forma_id)
    with engine.connect() as conn:
        assert revisione("0042").converti(conn) == []  # rieseguita non trova nulla
    # indietro fino a prima delle tre revisioni, e di nuovo su
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), revisione("0040").down_revision)
    with engine.connect() as conn:
        tabelle = set(inspect(conn).get_table_names())
        assert not {"aggiunta_status", "status_istanza_aggiunta", "abilita_dato", "eccezione_status",
                    "status_genitore"} & tabelle
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == []


def test_the_branch_rule_also_where_a_status_is_applied_without_the_engine(client, master, albero):
    """Una concessione che consegna uno status, il blocco di un'abilità: la stessa regola (`status_istanze`)."""
    with SessionLocal() as db:
        p = db.get(Character, 1)
        SI.applica(db, p, albero["Lupo"])
        assert SI.regola_di_ramo(db, p, albero["Forma"]) is None  # resta il derivato: il genitore non si applica
        assert [r.status_id for r in SI._righe(db, p)] == [albero["Lupo"]]
        assert SI.regola_di_ramo(db, p, albero["Drago"]) == ["Lupo"]  # il Lupo lascia il posto
        assert SI._righe(db, p) == []
        db.rollback()


def test_only_one_module_reads_and_writes_each_new_table():
    app = Path(__file__).resolve().parent.parent / "app"
    padroni = {"AbilitaDato": "dati_comportamento.py", "AggiuntaStatus": "passive_status.py",
               "EccezioneStatus": "passive_status.py", "StatusGenitore": "status.py",
               "StatusIstanzaAggiunta": "status_istanze.py"}
    for f in app.rglob("*.py"):
        if f.name == "models.py":
            continue
        testo = f.read_text(encoding="utf-8")
        for modello, padrone in padroni.items():
            if f.name != padrone:
                assert modello not in testo, (modello, f.name)
