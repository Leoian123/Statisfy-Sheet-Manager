"""Oggetti, pacchetto B: ciò che un oggetto fa (docs/migrazione/archivio/OGGETTI_B.md; D163–D166, D170, D140).

- indossare occupa tutti gli slot di un'alternativa e rimette nella borsa ciò che li occupava; due mani è un'alternativa
  con due slot (D163, D6); togliere;
- i requisiti si calcolano e si mostrano, non vietano (D10, D30);
- l'oggetto è una fonte (D113, D164): concessioni e «Statistiche che dà» valgono mentre è indossato o mentre è
  posseduto; la stessa abilità da più oggetti è una sola istanza; vincolata o no come ogni concessione (D80);
- la Fede di un oggetto conta nella potenza dei miracoli (D140);
- l'uso è un'abilità attiva del catalogo; consumare toglie una copia e a zero l'istanza sparisce (D166); l'arma
  attacca con il suo uso, due armi due attacchi, senza armi l'attacco base (D165);
- una fonte concede oggetti, una volta, con la quantità; l'equipaggiamento iniziale è una concessione (D170);
- la revisione 0050 avanti e indietro."""
import logging

import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config
from app import oggetti as OG
from app.db import SessionLocal, engine
from app.models import Character, Classe, OggettoIstanza, PgAbilita
from app.routers.scontri import pg_combatant
from migrations.runner import _config, prepara, verifica
from test_d113_b import contributo
from test_oggetti_a import CAT, O, dai, istanze, nuovo, sezione
from test_passo7a import cat as cat_abilita, crea, dio
from test_passo7b import dai as dai_abilita
from test_passo7b import nodo, nuova, scheda
from test_passo7d import CURA, fede
from test_passo8 import derivata, pg_id, stat_id
from test_passo9 import titolo
from test_passo9 import dai as dai_titolo

PG = "/api/characters"
BERE = {"v": 1, "tipo": "skill", "tiro_colpire": False,
        "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "cura"}, "formula": {"base": "fissa", "min": 5}}]}
FENDENTE = {"v": 1, "tipo": "attacco",
            "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "intervallo", "min": 10, "max": 20,
                                                                 "molt": "moltFis", "tipo": "fisico"}}]}


# ---------------------------------------------------------------- aiuti

def comportamenti(client, h, oid, atteso=200, **corpo) -> dict:
    r = client.patch(f"{CAT}/{oid}/comportamenti", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def indossa(client, h, pid, iid, alternativa=None, atteso=200) -> dict:
    r = client.post(f"{PG}/{pid}/oggetti/{iid}/indossa", json={"alternativa": alternativa}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def togli(client, h, pid, iid, atteso=200) -> dict:
    r = client.post(f"{PG}/{pid}/oggetti/{iid}/togli", headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def copia(client, h, pid, iid) -> dict | None:
    return next((x for x in istanze(client, h, "pg", pid) if x["id"] == iid), None)


def una(client, h, nome, pid, **campi) -> tuple[int, int]:
    """Una definizione nuova e la sua copia data al PG: (id della definizione, id dell'istanza)."""
    oid = nuovo(client, h, nome=nome, **campi)["id"]
    return oid, dai(client, h, oid, "pg", pid)["ids"][0]


def possiede(pid: int, abilita_id: int) -> list[PgAbilita]:
    with SessionLocal() as db:
        return list(db.scalars(select(PgAbilita).where(PgAbilita.pg_id == pid, PgAbilita.abilita_id == abilita_id)))


def passiva(client, h, nome, *mods) -> int:
    return nuova(client, h, "passiva", nome, modificatori=list(mods))


# ---------------------------------------------------------------- indossare e togliere (D163, D6)

def test_wearing_takes_the_whole_alternative_and_sends_the_occupant_to_the_bag(client, master):
    pid = pg_id(client, master, "Kelvin")
    _, spada = una(client, master, "Spada corta", pid, slot=[["manoPrincipale"], ["manoSecondaria"]])
    _, lancia = una(client, master, "Lancia lunga", pid, slot=[["manoPrincipale", "manoSecondaria"]])
    indossa(client, master, pid, spada)  # vuota: la prima alternativa libera
    assert copia(client, master, pid, spada)["indossata"] == ["manoPrincipale"]
    r = indossa(client, master, pid, lancia)  # due mani: un'alternativa con due slot, nessun caso a parte
    assert r["tolte"] == [spada]
    assert copia(client, master, pid, lancia)["indossata"] == ["manoPrincipale", "manoSecondaria"]
    assert copia(client, master, pid, spada)["indossata"] == []
    indossa(client, master, pid, spada, 2)  # nella mano secondaria: la lancia torna nella borsa
    assert copia(client, master, pid, lancia)["indossata"] == [] and copia(client, master, pid, spada)["alternativa"] == 2
    togli(client, master, pid, spada)
    assert copia(client, master, pid, spada)["indossata"] == []
    assert togli(client, master, pid, spada, atteso=422)
    _, sasso = una(client, master, "Sasso", pid)
    assert "non si indossa" in indossa(client, master, pid, sasso, atteso=422)["detail"]
    assert indossa(client, master, pid, spada, 3, atteso=422)


def test_the_owner_wears_and_another_player_cannot(client, master, p1, p2):
    pid = pg_id(client, master, "Kelvin")  # di giocatore1
    _, elmo = una(client, master, "Elmo", pid, slot=[["testa"]])
    assert indossa(client, p1, pid, elmo)["character"]["oggetti"]
    assert client.post(f"{PG}/{pid}/oggetti/{elmo}/togli", headers=p2).status_code == 404


def test_requirements_are_shown_and_never_block_wearing(client, master):
    pid = pg_id(client, master, "Kelvin")
    c = scheda(client, master, pid)
    stra = c["totals"]["STR"]
    oid, iid = una(client, master, "Martello del titano", pid, slot=[["manoPrincipale"]], livello_richiesto=c["level"] + 50,
                   requisiti=[{"statistica_id": stat_id(client, master, "STR"), "valore": stra + 10}])
    x = copia(client, master, pid, iid)
    assert x["requisiti_mancanti"] == [{"statistica_id": None, "codice": "Livello", "richiesto": c["level"] + 50, "attuale": c["level"]},
                                       {"statistica_id": stat_id(client, master, "STR"), "codice": "STR",
                                        "richiesto": stra + 10, "attuale": stra}]
    indossa(client, master, pid, iid)  # non vietano nulla (D10, D30)
    assert copia(client, master, pid, iid)["indossata"] == ["manoPrincipale"]
    client.patch(f"{CAT}/{oid}", json={"requisiti": [], "livello_richiesto": None}, headers=master)
    assert copia(client, master, pid, iid)["requisiti_mancanti"] == []


# ---------------------------------------------------------------- l'oggetto come fonte (D113, D164)

def test_a_bound_grant_while_worn_comes_and_goes_with_wearing(client, master):
    pid = pg_id(client, master, "Kelvin")
    vista = passiva(client, master, "Vista del falco", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                        "tipo": "somma", "valore": 5})
    oid, iid = una(client, master, "Monocolo", pid, slot=[["testa"]])
    r = comportamenti(client, master, oid, concessioni=[{"oggetto_id": vista, "vincolata": True}])
    riga = next(o for o in r["oggetti"] if o["id"] == oid)["concessioni"][0]
    assert riga["vale_se"] == "indossato" and riga["avviso"] is None  # l'editor propone «indossato» (D164)
    assert possiede(pid, vista) == []  # nella borsa non vale
    prima = derivata(scheda(client, master, pid), "critico")["value"]
    indossa(client, master, pid, iid)
    [r] = possiede(pid, vista)
    assert r.concessione_id is not None
    assert derivata(scheda(client, master, pid), "critico")["value"] == pytest.approx(min(75, prima + 5))
    togli(client, master, pid, iid)
    assert possiede(pid, vista) == []


def test_a_grant_while_possessed_holds_from_the_bag_with_a_warning(client, master):
    pid = pg_id(client, master, "Kelvin")
    fortuna = passiva(client, master, "Fortuna del viandante", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                               "tipo": "somma", "valore": 1})
    oid = nuovo(client, master, nome="Quadrifoglio")["id"]
    r = comportamenti(client, master, oid, concessioni=[{"oggetto_id": fortuna, "vincolata": True, "vale_se": "posseduto"}])
    assert "borsa" in next(o for o in r["oggetti"] if o["id"] == oid)["concessioni"][0]["avviso"]
    iid = dai(client, master, oid, "pg", pid)["ids"][0]
    assert len(possiede(pid, fortuna)) == 1
    assert client.delete(f"{O}/istanze/{iid}", headers=master).status_code == 200
    assert possiede(pid, fortuna) == []


def test_the_same_ability_from_two_items_is_one_instance(client, master):
    pid = pg_id(client, master, "Kelvin")
    vista = passiva(client, master, "Occhio acuto", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                     "tipo": "somma", "valore": 2})
    a, ia = una(client, master, "Anello del falco", pid, slot=[["anello1"], ["anello2"]])
    b, ib = una(client, master, "Collana del falco", pid, slot=[["collo"]])
    for oid in (a, b):
        comportamenti(client, master, oid, concessioni=[{"oggetto_id": vista, "vincolata": True}])
    prima = derivata(scheda(client, master, pid), "critico")["value"]
    indossa(client, master, pid, ia)
    indossa(client, master, pid, ib)
    assert len(possiede(pid, vista)) == 1  # una sola istanza: nessun accumulo dalle copie
    assert derivata(scheda(client, master, pid), "critico")["value"] == pytest.approx(min(75, prima + 2))
    togli(client, master, pid, ia)
    assert len(possiede(pid, vista)) == 1  # la collana la dà ancora
    togli(client, master, pid, ib)
    assert possiede(pid, vista) == []


def test_an_unbound_grant_is_delivered_when_first_worn_and_stays(client, master):
    pid = pg_id(client, master, "Kelvin")
    spada = nuova(client, master, "skill", "Scherma del maestro")
    oid, iid = una(client, master, "Manuale indossabile", pid, slot=[["cintura"]])
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": spada, "vincolata": False, "parametri": {"grado": 2}}])
    assert possiede(pid, spada) == []
    r = indossa(client, master, pid, iid)
    assert any("Scherma del maestro" in n for n in r["note"])
    [x] = possiede(pid, spada)
    assert (x.grado, x.concessione_id) == (2, None)
    togli(client, master, pid, iid)
    assert len(possiede(pid, spada)) == 1  # non vincolata: è sua (D80)


def test_vale_se_is_only_for_items(client, master):
    vista = passiva(client, master, "Sguardo", {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma",
                                                "valore": 1})
    r = client.post("/api/titoli", json={"nome": "Osservatore",
                                         "concessioni": [{"oggetto_id": vista, "vale_se": "indossato"}]}, headers=master)
    assert r.status_code == 422 and "oggetto" in r.json()["detail"]
    oid = nuovo(client, master, nome="Lente")["id"]
    assert comportamenti(client, master, oid, atteso=422, concessioni=[{"oggetto_id": vista, "vale_se": "sempre"}])


def test_stat_rows_and_armour_defence_through_existing_pieces(client, master):
    """Le «Statistiche che dà» di un oggetto valgono mentre è indossato e riempiono la colonna «Oggetti»; la difesa
    di un'armatura è una passiva concessa con un `somma` sul parametro «armatura» della derivata (D171), che la
    formula fa crescere con VIT/100."""
    pid = pg_id(client, master, "Kelvin")
    vit = stat_id(client, master, "VIT")
    corazza = passiva(client, master, "Difesa della corazza", {"bersaglio_tipo": "derivata", "derivata": "difesa",
                                                               "parametro": "armatura", "tipo": "somma", "valore": 5})
    oid, iid = una(client, master, "Corazza di prova", pid, slot=[["torso"]])
    comportamenti(client, master, oid, statistiche=[{"statistica_id": vit, "valore": 4, "vincolata": True}],
                  concessioni=[{"oggetto_id": corazza, "vincolata": True}])
    c0 = scheda(client, master, pid)
    v0 = c0["totals"]["VIT"]
    indossa(client, master, pid, iid)
    c = scheda(client, master, pid)
    assert c["totals"]["VIT"] == v0 + 4
    assert next(s for s in c["stats"] if s["code"] == "VIT")["oggetti"] == 4
    assert derivata(c, "difesa")["value"] == pytest.approx((v0 + 4) / 10 + 5 * (1 + (v0 + 4) / 100), abs=0.06)
    togli(client, master, pid, iid)
    c = scheda(client, master, pid)
    assert c["totals"]["VIT"] == v0 and next(s for s in c["stats"] if s["code"] == "VIT")["oggetti"] == 0


@pytest.mark.usefixtures("senza_esempi")
def test_an_item_with_faith_raises_the_miracle_power(client, master, p1):
    """D140: la Fede data da un oggetto conta tutta nella potenza di un miracolo, per la stessa via di ogni fonte."""
    from test_api import kelvin_id
    kid = kelvin_id(client, master)
    aid = crea(client, master, tipo="miracolo", nome="Cura Leggera", dio_id=dio(cat_abilita(client, master), "Solaria"),
               mech=CURA, potenza_a=50, potenza_b=0.1)["id"]
    iid = dai_abilita(client, master, aid, pid=kid)["id"]
    fede(client, master, kid, 120)
    fed = stat_id(client, master, "FED")
    oid, ist = una(client, master, "Simbolo della luce", kid, slot=[["collo"]])
    comportamenti(client, master, oid, statistiche=[{"statistica_id": fed, "valore": 30, "vincolata": True}])
    a, b = 50.0, 0.1
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"]["valore"] == pytest.approx(a + b * 120)
    indossa(client, master, kid, ist)
    c = scheda(client, master, kid)
    assert next(s for s in c["stats"] if s["code"] == "FED")["oggetti"] == 30
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"]["valore"] == pytest.approx(a + b * 150)


# ---------------------------------------------------------------- l'uso (D165, D166)

def test_using_a_consumable_removes_a_copy_and_at_zero_the_instance(client, master, p1):
    pid = pg_id(client, master, "Kelvin")
    bere = nuova(client, master, "attiva", "Bere la pozione", mech=BERE)
    oid = nuovo(client, master, nome="Pozione minore", impilabile=True)["id"]
    r = comportamenti(client, master, oid, uso={"abilita_id": bere, "consuma": True})
    assert next(o for o in r["oggetti"] if o["id"] == oid)["uso"] == {"abilita_id": bere, "nome": "Bere la pozione",
                                                                    "consuma": True, "vale_se": "posseduto",
                                                                    "grado": None, "cariche": None,
                                                                    "ricarica_s": None,
                                                                    "valore": None, "costo": False}  # D506
    iid = dai(client, master, oid, "pg", pid, 2)["ids"][0]
    assert copia(client, master, pid, iid)["uso"]["usabile"]  # dalla borsa: non si indossa
    r = client.post(f"{PG}/{pid}/oggetti/{iid}/usa", json={}, headers=p1)
    assert r.status_code == 200, r.text
    assert r.json()["consumata"] and r.json()["eventi"]
    assert copia(client, master, pid, iid)["quantita"] == 1
    assert client.post(f"{PG}/{pid}/oggetti/{iid}/usa", json={}, headers=p1).status_code == 200
    assert copia(client, master, pid, iid) is None  # a zero l'istanza sparisce
    passiva_ = passiva(client, master, "Non si beve", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                       "tipo": "somma", "valore": 1})
    assert "non si usa" in comportamenti(client, master, oid, atteso=422, uso={"abilita_id": passiva_})["detail"]


def test_a_weapon_attacks_with_its_use_two_weapons_two_attacks(client, master):
    pid = pg_id(client, master, "Kelvin")
    colpo = nuova(client, master, "attiva", "Colpo di spada", mech=FENDENTE)
    oid = nuovo(client, master, nome="Spada gemella", slot=[["manoPrincipale"], ["manoSecondaria"]])["id"]
    comportamenti(client, master, oid, uso={"abilita_id": colpo})  # vuoto: si usa mentre è indossata
    a, b = (dai(client, master, oid, "pg", pid)["ids"][0] for _ in range(2))

    def attacchi():
        with SessionLocal() as db:
            cb = pg_combatant(db.get(Character, pid))
        return sorted(x["nome"] for x in cb["abilita"] if (x.get("mech") or {}).get("tipo") == "attacco"), \
            [x for x in cb["abilita"] if x.get("base")]
    nomi, basi = attacchi()
    assert nomi == ["Attacco"] and basi  # senza armi impugnate, l'attacco base
    indossa(client, master, pid, a, 1)
    indossa(client, master, pid, b, 2)
    nomi, basi = attacchi()
    assert len(nomi) == 2 and all(n.startswith("Spada gemella") for n in nomi) and basi == []
    with SessionLocal() as db:  # la ricarica e gli usi sono dell'abilità (D86)
        cb = pg_combatant(db.get(Character, pid))
    uso = next(x for x in cb["abilita"] if x.get("oggetto_istanza_id") == a)
    assert uso["abilita_id"] == colpo and OG.istanza_di_chiave(uso["id"]) == a


# ---------------------------------------------------------------- una fonte concede oggetti (D170)

def test_a_source_grants_items_once_with_quantity_never_bound(client, master):
    pid = pg_id(client, master, "Kelvin")
    freccia = nuovo(client, master, nome="Freccia di prova", impilabile=True)["id"]
    r = client.post("/api/titoli", json={"nome": "Arciere", "concessioni": [{"oggetto_id": freccia, "vincolata": True}]},
                    headers=master)
    assert r.status_code == 422 and "vincolata" in r.json()["detail"]
    t = titolo(client, master, "Arciere", concessioni=[{"oggetto_id": freccia, "parametri": {"quantita": 20}}])
    dai_titolo(client, master, pid, t["id"])
    [x] = [i for i in istanze(client, master, "pg", pid) if i["oggetto_id"] == freccia]
    assert x["quantita"] == 20
    assert client.delete(f"/api/titoli/pg/{pid}/{t['id']}", headers=master).status_code == 200
    assert [i["quantita"] for i in istanze(client, master, "pg", pid) if i["oggetto_id"] == freccia] == [20]  # resta


def test_creation_delivers_the_class_starting_equipment(client, p2):
    from conftest import KIT_COMUNE, id_classe, id_regno
    body = {"name": "Elmira", "classe_id": id_classe("Mago"), "stats": {"STR": 10, "DEX": 15, "VIT": 15, "INT": 20},
            "regno_id": id_regno("valeria")}
    r = client.post(PG, json=body, headers=p2)
    assert r.status_code == 201, r.text
    oggetti = r.json()["oggetti"]
    # … e, dalla revisione 0105 (D459), il kit comune
    assert sorted(x["nome"] for x in oggetti) == sorted(["Bastone di Frassino", "Grimorio Basilare", "Vesti di Stoffa",
                                                         *KIT_COMUNE])
    bastone = next(x for x in oggetti if x["nome"] == "Bastone di Frassino")
    # D485 (revisione 0109): la dotazione nasce indossata; il Grimorio non trova mani libere e resta in borsa
    assert bastone["slot"] == [["manoPrincipale", "manoSecondaria"]] and bastone["indossata"] == ["manoPrincipale", "manoSecondaria"]
    assert next(x for x in oggetti if x["nome"] == "Vesti di Stoffa")["indossata"] == ["torso"]
    assert next(x for x in oggetti if x["nome"] == "Grimorio Basilare")["indossata"] == []
    with SessionLocal() as db:
        assert not hasattr(Classe, "equip_iniziale")


# ---------------------------------------------------------------- revisione 0050

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0050").module


def test_revision_0050_goes_back_and_forth(client, master, caplog):
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0050", "0049")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    assert rev.SLOT_DI_PRIMA == OG.SLOT_DI_PRIMA and rev.CATEGORIA_DI_PRIMA == OG.CATEGORIA_DI_PRIMA
    from app import classi
    assert {n: x for s in classi.SEED for x in s["equip_iniziale"] for n in [x["name"]]} == rev.EQUIP_SEED
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0049")
    assert "concessioni di oggetti o da oggetti si tolgono" in caplog.text
    with engine.connect() as conn:
        assert "equip_iniziale" in {c["name"] for c in inspect(conn).get_columns("classe")}
        assert "vale_se" not in {c["name"] for c in inspect(conn).get_columns("concessione")}
        import sqlalchemy as sa
        k = sa.Table("classe", sa.MetaData(), autoload_with=conn)
        v = sa.Table("voce", sa.MetaData(), autoload_with=conn)
        equip = dict(conn.execute(sa.select(v.c.nome, k.c.equip_iniziale).join(k, k.c.voce_id == v.c.id)).all())
    assert {s["nome"]: s["equip_iniziale"] for s in classi.SEED}.items() <= equip.items()  # i dati di prima
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0049"
    assert verifica(engine) == []
    with SessionLocal() as db:
        nomi = [o["nome"] for o in OG.definizioni(db)]
        assert len(nomi) == len(set(nomi)) and "Spada di Ferro" in nomi
        spada = OG.per_nome(db, "Spada di Ferro")
        assert OG.alternative_di(db, [spada.voce_id])[spada.voce_id] == [["manoPrincipale"], ["manoSecondaria"]]
    with engine.connect() as conn:  # rieseguita: tutto c'è già, nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
    k = client.get("/api/classi", headers=master).json()["classi"]
    guerriero = next(x for x in k if x["nome"] == "Guerriero")
    assert sorted(x["oggetto"] for x in guerriero["concessioni"] if x["oggetto_tipo"] == "oggetto") == \
        ["Armatura di Cuoio Rinforzato", "Scudo di Legno", "Spada di Ferro"]  # una volta sola
