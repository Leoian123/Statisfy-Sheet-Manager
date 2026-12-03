"""D124 (durata «finché l'origine lo mantiene»), D125 (il gruppo), D126 («insieme»). docs/migrazione/archivio/D124_D126.md.

L'«Aura» dei test: un'abilità passiva del paladino (Kelvin, PG 1) che «sempre» applica lo status «Aura di luce» al lato
alleato, forma tutti, con la durata «finché l'origine lo mantiene». I compagni non possiedono la passiva: portano lo
status (D123)."""
import copy
import random

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select

from app import config
from app import engine as E
from app import gruppi
from app import status_istanze as SI
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, M
from app.models import Appartenenza, Character, Scontro, StatusIstanza
from conftest import dai_abilita
from migrations.runner import _config, prepara, verifica
from test_scontri import start
from test_status_istanze import chiudi, fine_turno

NOME = "Aura di luce"


def revisione(quale: str):
    return ScriptDirectory.from_config(_config()).get_revision(quale).module


def aura(client, master, pg: int = 1) -> dict:
    """Lo status «Aura di luce» nel catalogo e la passiva «Aura» al PG. Ritorna {status_id, istanza_id, chiave}."""
    r = client.post("/api/status", json={"nome": NOME, "polarita": "buono"}, headers=master)
    assert r.status_code == 201, r.text
    mech = M(EFF("status_applica", lato="alleato", forma="tutti", evento="passivo", status=NOME, finche_origine=True),
             tipo="passiva", mp=0)
    ab = dai_abilita(client, master, pg, "Aura", mech, tipo="passiva")
    return {"status_id": r.json()["id"], **ab}


def con_aura(client, master, i: int) -> list[dict]:
    """Le istanze di «Aura di luce» sulla scheda del PG `i`."""
    r = client.get(f"/api/characters/{i}", headers=master)
    assert r.status_code == 200, r.text
    return [x for x in r.json()["status"] if x["nome"] == NOME]


def nello_stato(sc: dict, cid: str) -> list[dict]:
    return [x for x in sc["state"]["combattenti"][cid]["status"] if x["nome"] == NOME]


def gruppo(client, master, nome: str, pg: list[int], atteso=201) -> dict:
    r = client.post("/api/gruppi", json={"nome": nome, "membri": [{"tipo": "pg", "id": i} for i in pg]},
                    headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def adjust(client, master, sc, cid, **campi) -> dict:
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/{cid}", json={"version": sc["version"], **campi},
                    headers=master)
    assert r.status_code == 200, r.text
    return r.json()


# ================================================================ D124 — durata «finché l'origine lo mantiene»

def test_the_aura_reaches_the_paladin_and_two_companions_and_remembers_its_origin(client, master):
    """D123/D124: il paladino e due compagni hanno lo status; l'istanza ricorda chi la mantiene e con quale abilità."""
    a = aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    for cid in ("p1", "p2", "p3"):
        [st] = nello_stato(sc, cid)
        assert st["durata_s"] is None and st["finche_origine"]["chi"] == {"pg_id": 1}
    for i in (1, 2, 3):
        [x] = con_aura(client, master, i)
        assert x["finche_origine"] is True and x["durata_s"] is None
        assert x["origine"] == {"tipo": "pg", "id": 1, "nome": "Kelvin"} and x["origine_pg_abilita_id"] == a["istanza_id"]


def test_the_fight_ends_and_the_aura_stays_on_the_three(client, master):
    """D124: la fine di uno scontro non toglie nulla di per sé; D126: l'aura mantenuta dal paladino del gruppo resta."""
    aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    chiudi(client, master, sc)
    assert all(len(con_aura(client, master, i)) == 1 for i in (1, 2, 3))


def test_the_paladin_falls_and_the_aura_leaves_the_companions(client, master):
    """D124: l'origine muore (in scontro: va a terra) → lo status sparisce dai compagni, con `rimuovi`."""
    aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    sc = adjust(client, master, sc, "p1", vivo=False)
    assert not any(nello_stato(sc, c) for c in ("p1", "p2", "p3"))
    assert not any(con_aura(client, master, i) for i in (1, 2, 3))


def test_a_real_fall_in_the_engine_ends_what_the_fallen_maintained(client, master):
    """Il motore: chi cade per un colpo (`check_death`) smette di mantenere, su di sé e sugli altri."""
    aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    with SessionLocal() as db:
        s = copy.deepcopy(db.get(Scontro, sc["id"]).state)
        SI.carica(db, s)
    E.deal(E.Ctx(s, None, random.Random(0)), s["combattenti"]["n1"], s["combattenti"]["p1"], 1e9, TD.PURO,
           can_crit=False)
    assert not s["combattenti"]["p1"]["vivo"]
    assert not any(x.get("finche_origine") for c in ("p1", "p2", "p3") for x in s["combattenti"][c]["status"])


def test_the_paladin_loses_the_ability_and_the_aura_leaves_everyone(client, master):
    """D124: l'origine perde l'abilità che lo mantiene → lo status sparisce da tutti (anche fuori dallo scontro)."""
    a = aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    chiudi(client, master, sc)
    assert client.delete(f"/api/abilita/istanze/{a['istanza_id']}", headers=master).status_code == 200
    assert not any(con_aura(client, master, i) for i in (1, 2, 3))


def test_time_never_expires_it_and_the_master_can_change_its_duration(client, master):
    """D124: il tempo che passa non lo fa scadere; il Master ne cambia la durata a mano (e la rimette)."""
    aura(client, master)
    chiudi(client, master, start(client, master, pg_ids=(1, 2)))
    contesto = client.get("/api/tempo/contesti", headers=master).json()["contesti"][0]["id"]
    r = client.post("/api/tempo/avanza", json={"char_ids": [1, 2], "secondi": 30 * 86400, "contesto_id": contesto},
                    headers=master)
    assert r.status_code == 200, r.text
    [x] = con_aura(client, master, 2)
    r = client.patch(f"/api/status/istanze/{x['id']}", json={"durata_s": 60}, headers=master)
    assert r.status_code == 200, r.text
    [y] = con_aura(client, master, 2)
    assert (y["finche_origine"], y["durata_s"]) == (False, 60)
    r = client.patch(f"/api/status/istanze/{x['id']}", json={"finche_origine": True}, headers=master)
    assert r.status_code == 200, r.text
    [y] = con_aura(client, master, 2)
    assert (y["finche_origine"], y["durata_s"]) == (True, None)
    r = client.patch(f"/api/status/istanze/{x['id']}", json={"finche_origine": True, "perenne": True}, headers=master)
    assert r.status_code == 422


def test_reapplying_from_the_same_origin_does_not_stack(client, master):
    """Una passiva «sempre» che riparte (lo scontro dopo) non somma stack: l'istanza mantenuta è una per origine."""
    aura(client, master)
    chiudi(client, master, start(client, master, pg_ids=(1, 2)))
    sc = start(client, master, pg_ids=(1, 2))
    assert [x["stack"] for x in nello_stato(sc, "p2")] == [1]
    assert [x["stack"] for x in con_aura(client, master, 2)] == [1]


def test_the_origin_stops_maintaining_voluntarily_out_of_a_fight(client, master, p1):
    """D124: l'origine smette volontariamente di mantenerlo, fuori con la rotta del gruppo (il giocatore per il proprio
    PG; non per quello di un altro). Qui lo mantiene perché il Master lo ha applicato indicando l'origine; ciò che
    applica una passiva non si smette (D190: test_pacchetto_c.py), e in scontro si smette ciò che mantiene un'attiva
    (test_pacchetto_c.py::test_what_an_active_ability_maintains_is_stopped_voluntarily)."""
    r = client.post("/api/status", json={"nome": NOME, "polarita": "buono"}, headers=master)
    assert r.status_code == 201, r.text
    for pg in (2, 3):
        r = client.post(f"/api/status/portatori/pg/{pg}", json={"status": NOME, "origine": {"tipo": "pg", "id": 1}},
                        headers=master)
        assert r.status_code == 201, r.text
    assert con_aura(client, master, 2) and con_aura(client, master, 3)
    r = client.post("/api/gruppi/mantenuti/smetti", json={"tipo": "pg", "id": 2}, headers=p1)
    assert r.status_code == 404  # Eric non è il PG di questo giocatore
    r = client.post("/api/gruppi/mantenuti/smetti", json={"tipo": "pg", "id": 1}, headers=p1)
    assert r.status_code == 200 and len(r.json()["tolti"]) == 2
    assert not con_aura(client, master, 2) and not con_aura(client, master, 3)


def test_the_master_applies_it_by_hand_naming_who_maintains_it(client, master, p1):
    """Il Master applica a mano con la durata «finché l'origine lo mantiene», indicando l'origine; un'origine che non è
    insieme al portatore è rifiutata. Il giocatore non applica nulla a mano (D55)."""
    r = client.post("/api/status", json={"nome": NOME, "polarita": "buono"}, headers=master)
    assert r.status_code == 201
    corpo = {"status": NOME, "origine": {"tipo": "pg", "id": 1}}
    r = client.post("/api/status/portatori/pg/2", json=corpo, headers=master)
    assert r.status_code == 201, r.text
    [x] = con_aura(client, master, 2)
    assert x["finche_origine"] and x["origine"]["id"] == 1 and x["veicolo"] == "mano"
    assert client.post("/api/status/portatori/pg/3", json=corpo, headers=p1).status_code == 403
    assert client.post("/api/status/portatori/pg/3", json={**corpo, "durata_s": 60}, headers=master).status_code == 422
    r = client.post("/api/npcs", json={"name": "Viandante"}, headers=master)
    assert r.status_code == 201, r.text
    # un PNG fuori dal gruppo, e senza uno scontro in comune, non è insieme a Eric
    r = client.post("/api/status/portatori/pg/2", json={"status": NOME, "origine": {"tipo": "npc", "id": r.json()["id"]}},
                    headers=master)
    assert r.status_code == 422 and "insieme" in r.json()["detail"]


def test_the_bearer_dies_and_loses_it_like_any_other_status(client, master):
    """D124: morte del portatore come per gli altri status (D50); e chi muore smette di mantenere."""
    aura(client, master)
    chiudi(client, master, start(client, master, pg_ids=(1, 2)))
    r = client.post("/api/characters/2/death", json={"respawn": "here"}, headers=master)
    assert r.status_code == 200, r.text
    assert not con_aura(client, master, 2) and con_aura(client, master, 1)
    r = client.post("/api/characters/1/death", json={"respawn": "here"}, headers=master)
    assert r.status_code == 200, r.text
    assert not con_aura(client, master, 1)


# ================================================================ D125 — il gruppo

def test_the_initial_group_has_all_the_characters(client, master):
    """I dati di esempio hanno il gruppo dei PG, come la revisione 0043 sui dati veri."""
    r = client.get("/api/gruppi", headers=master)
    assert r.status_code == 200, r.text
    [g] = r.json()["gruppi"]
    with SessionLocal() as db:
        pg = list(db.scalars(select(Character.id).order_by(Character.id)))
    assert g["nome"] == gruppi.NOME_SEED and [m["id"] for m in g["membri"]] == pg
    assert {m["tipo"] for m in g["membri"]} == {"pg"}


def test_aura_with_two_companions_in_the_same_group_out_of_a_fight(client, master):
    """D125: paladino con «Aura» e due compagni nello stesso gruppo, fuori dallo scontro → i tre hanno lo status."""
    aura(client, master)
    assert not any(con_aura(client, master, i) for i in (1, 2, 3))  # la passiva da sola, fuori dagli scontri, non agisce
    out = gruppo(client, master, "Scorta", [1, 2, 3])
    assert {x["nome"] for x in out["spostati"]} == {"Kelvin", "Eric", "Corax"}  # erano nel gruppo di partenza
    assert all(len(con_aura(client, master, i)) == 1 for i in (1, 2, 3))
    assert not con_aura(client, master, 4)  # Deniel resta nell'altro gruppo
    # un portatore sta in un gruppo solo
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Appartenenza).where(Appartenenza.pg_id == 1)) == 1


def test_a_companion_removed_from_the_group_loses_the_status(client, master):
    """D125: un compagno viene tolto dal gruppo → perde lo status. Chi esce smette anche di mantenere i suoi."""
    aura(client, master)
    g = gruppo(client, master, "Scorta", [1, 2, 3])
    r = client.patch(f"/api/gruppi/{g['id']}", json={"membri": [{"tipo": "pg", "id": 1}, {"tipo": "pg", "id": 2}]},
                     headers=master)
    assert r.status_code == 200, r.text
    assert con_aura(client, master, 2) and not con_aura(client, master, 3)
    r = client.patch(f"/api/gruppi/{g['id']}", json={"membri": [{"tipo": "pg", "id": 2}]}, headers=master)
    assert r.status_code == 200
    assert not con_aura(client, master, 2) and con_aura(client, master, 1)  # sul paladino resta: è insieme a sé stesso


def test_an_ally_entering_on_the_third_turn_receives_the_status(client, master):
    """D125 in scontro: una passiva «sempre» raggiunge anche gli alleati che entrano dopo l'inizio."""
    aura(client, master)
    sc = start(client, master, pg_ids=(1,))
    while sc["state"]["round"] < 3:
        sc = fine_turno(client, master, sc)
    assert "p2" not in sc["state"]["combattenti"]
    r = client.post(f"/api/scontri/{sc['id']}/aggiungi", json={"version": sc["version"], "pg_ids": [2]}, headers=master)
    assert r.status_code == 200, r.text
    assert len(nello_stato(r.json(), "p2")) == 1 and len(nello_stato(r.json(), "p1")) == 1
    assert len(con_aura(client, master, 2)) == 1


def test_only_the_master_composes_groups_and_a_missing_member_is_refused(client, master, p1):
    assert client.get("/api/gruppi", headers=p1).status_code == 403
    assert client.post("/api/gruppi", json={"nome": "X"}, headers=p1).status_code == 403
    gruppo(client, master, "Fantasmi", [999], atteso=404)
    g = gruppo(client, master, "Vuoto", [])
    r = client.patch(f"/api/gruppi/{g['id']}", json={"nome": "Pieno"}, headers=master)
    assert r.status_code == 200 and any(x["nome"] == "Pieno" for x in r.json()["gruppi"])
    assert client.post(f"/api/gruppi/{g['id']}/sciogli", headers=master).status_code == 200


def test_rest_and_time_propose_the_group_members(client, master):
    """D125: il riposo del gruppo e la scelta dei personaggi per `avanza_tempo` propongono i membri del gruppo."""
    gruppo(client, master, "Scorta", [2, 3])
    with SessionLocal() as db:
        tutti = list(db.scalars(select(Character.id).order_by(Character.id)))
        primo = gruppi.proposti(db)
    assert primo == [i for i in tutti if i not in (2, 3)]  # il primo gruppo con dei PG: quello di partenza
    assert client.get("/api/tempo/contesti", headers=master).json()["proposti"] == primo
    r = client.post("/api/forge/party/rest", json={"secondi": 60}, headers=master)
    assert r.status_code == 200, r.text
    assert sorted(x["id"] for x in r.json()["rested"]) == sorted(primo)


# ================================================================ D126 — «insieme»

def test_fight_close_keeps_the_group_aura_and_removes_the_enemy_one_but_not_a_timed_poison(client, master):
    """D126: fine scontro → l'aura mantenuta dal paladino del gruppo resta, un'aura mantenuta da un nemico sparisce,
    un veleno da 60 secondi applicato da un nemico resta (in secondi o perenni non si toccano mai)."""
    aura(client, master)
    sc = start(client, master, pg_ids=(1, 2))
    lupo = sc["state"]["combattenti"]["n1"]["creatura_id"]
    r = client.post("/api/status/portatori/pg/2", json={"status": NOME, "origine": {"tipo": "creatura", "id": lupo}},
                    headers=master)
    assert r.status_code == 201, r.text  # il lupo e Eric sono nello stesso scontro: sono insieme
    assert len(con_aura(client, master, 2)) == 2
    r = client.post("/api/status/portatori/pg/2", json={"status": "Veleno", "durata_s": 60, "valore": 1},
                    headers=master)
    assert r.status_code == 201, r.text
    sc = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    chiudi(client, master, sc)
    [x] = con_aura(client, master, 2)
    assert x["origine"]["tipo"] == "pg" and x["origine"]["id"] == 1
    r = client.get("/api/characters/2", headers=master).json()
    assert any(s["nome"] == "Veleno" and s["durata_s"] == 60 for s in r["status"])


def test_a_combatant_leaves_the_fight_and_what_it_maintained_on_others_goes(client, master, p1):
    """D126: «esce dallo scontro» → gli status che manteneva sugli altri spariscono; perde quelli che gli altri
    combattenti mantenevano su di lui; tiene quelli che mantiene su di sé. Esce dall'ordine dei turni."""
    aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    r = client.post("/api/status/portatori/pg/1", json={"status": NOME, "origine": {"tipo": "pg", "id": 2}},
                    headers=master)
    assert r.status_code == 201, r.text
    sc = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/p1/esce", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    st = r.json()["state"]
    assert st["combattenti"]["p1"]["uscito"] and "p1" not in st["ordine"]
    assert not nello_stato(r.json(), "p2") and not nello_stato(r.json(), "p3")
    assert [x["finche_origine"]["chi"] for x in nello_stato(r.json(), "p1")] == [{"pg_id": 1}]
    assert not con_aura(client, master, 2) and not con_aura(client, master, 3)
    assert [x["origine"]["id"] for x in con_aura(client, master, 1)] == [1]
    again = client.post(f"/api/scontri/{sc['id']}/combattenti/p1/esce", json={"version": r.json()["version"]},
                        headers=master)
    assert again.status_code == 422
    # è un'azione del Master: un giocatore non fa uscire nessuno
    giocatore = client.post(f"/api/scontri/{sc['id']}/combattenti/p2/esce", json={"version": r.json()["version"]},
                            headers=p1)
    assert giocatore.status_code == 403


def test_together_out_of_fights_is_the_same_group_and_everyone_is_with_themselves(client, master):
    gruppo(client, master, "Scorta", [1, 2])
    with SessionLocal() as db:
        k, e, c = (db.get(Character, i) for i in (1, 2, 3))
        assert gruppi.insieme(db, k, k, None) and gruppi.insieme(db, k, e, None)
        assert not gruppi.insieme(db, k, c, None)
        # in uno scontro: insieme finché nessuno dei due esce, gruppo o no
        stato = {"combattenti": {"p1": {"rif": "pg:1"}, "p3": {"rif": "pg:3"}}}
        assert gruppi.insieme(db, k, c, stato)
        stato["combattenti"]["p3"]["uscito"] = True
        assert not gruppi.insieme(db, k, c, stato)


def test_an_evocation_maintains_only_inside_the_fight(client, master):
    """Chi non è un portatore salvato (un'evocazione) mantiene uno status solo dentro lo scontro: sulla riga è perenne,
    lo stato lo segue (`solo_scontro`), la rilettura dalle tabelle non lo perde e la chiusura lo toglie."""
    aura(client, master)
    with SessionLocal() as db:
        tab = SI.ST.per_scontro(db)
        sid = SI.ST.risolvi(tab, NOME)
        p = db.get(Character, 2)
        st = {"nome": NOME, "polarita": "buono", "stack": 1, "turni": 0, "valore": 0, "stat": "", "fonte": "e1",
              "mod": {}, "dispellabile": True, "negativo": False, "status_id": sid, "durata_s": None,
              "finche_origine": {"cb": "e1", "chi": {}, "chiave": "Luce"}}
        SI.sincronizza(db, p, [st], tab)
        [r] = SI._righe(db, p)
        assert (r.finche_origine, r.durata_s) == (False, None) and st["finche_origine"]["solo_scontro"]
        cb = {"id": "p2", "nome": "Eric", "rif": "pg:2", "status": [st]}
        SI.carica_su(db, p, cb, tab)
        assert cb["status"][0]["finche_origine"]["cb"] == "e1"
        state = {"combattenti": {"p2": cb, "e1": {"id": "e1", "nome": "Spirito", "rif": "evocazione:e1", "status": []}},
                 "catalogo_status": tab}
        E.fine_scontro(state, lambda c, x: False)
        assert cb["status"] == []
        db.rollback()


# ================================================================ revisione 0043

def test_revision_0043_goes_back_and_forth_and_builds_the_initial_group(client, master):
    """Avanti e indietro: tabelle e colonne nuove; un'istanza mantenuta diventa perenne tornando indietro; risalendo
    il gruppo iniziale nasce con tutti i PG (per id), nessun PNG."""
    aura(client, master)
    chiudi(client, master, start(client, master, pg_ids=(1, 2)))
    with SessionLocal() as db:
        mantenute = db.scalar(select(func.count()).select_from(StatusIstanza).where(StatusIstanza.finche_origine.is_(True)))
        pg = list(db.scalars(select(Character.id).order_by(Character.id)))
        ultimo = db.scalar(select(func.max(StatusIstanza.id)))
    assert mantenute == 2
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0042")
    with engine.connect() as conn:
        tabelle = set(inspect(conn).get_table_names())
        assert not {"gruppo", "gruppo_membro"} & tabelle
        ist = Table("status_istanza", MetaData(), autoload_with=conn)
        assert not {"finche_origine", "usata_da_npc_id", "usata_da_creatura_id"} & set(ist.c.keys())
        assert conn.scalar(select(func.count()).select_from(ist).where(ist.c.durata_s.is_(None))) >= 2
        assert "durata_suggerita_origine" not in Table("status", MetaData(), autoload_with=conn).c
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0042" and verifica(engine) == []
    with SessionLocal() as db:
        [g] = gruppi.tutti(db)  # D332 (revisione 0070): il gruppo è un'organizzazione di tipo Party
        gid = g.voce_id
        membri = list(db.scalars(select(Appartenenza).where(Appartenenza.regno_id == g.voce_id).order_by(Appartenenza.id)))
        assert g.voce.nome == "Gruppo di Alba Chiara" and [m.pg_id for m in membri] == pg
        assert all(m.npc_id is None and m.creatura_id is None for m in membri)
        nuovo = SI.applica(db, db.get(Character, 1), db.scalar(select(StatusIstanza.status_id)))
        assert nuovo.id > ultimo  # la ricostruzione della tabella tiene il contatore degli id
        db.rollback()
    # rieseguita non fa nulla: il gruppo è già un'organizzazione (la 0043 non rifà le sue tabelle)
    with engine.connect() as conn:
        with Operations.context(MigrationContext.configure(conn)):
            revisione("0043").upgrade()
        conn.commit()
        assert not {"gruppo", "gruppo_membro"} & set(inspect(conn).get_table_names())
    engine.dispose()
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert [x.voce_id for x in gruppi.tutti(db)] == [gid]
