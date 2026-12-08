"""Passo 7a della migrazione a entità: il catalogo delle abilità
(docs/migrazione/DECISIONI.md D1, D3, D16, D20, D34, D36, D41, D59, D60; docs/migrazione/archivio/PASSO7A.md).

- `abilita`, `incantesimo_sfera`, `categoria_skill`: le definizioni di base, una sola per tutti, con le regole che il
  database stesso impone (dio dei miracoli, potenza, campi delle sole skill, tipo uguale a quello della voce);
- le categorie delle skill come elenco curato dal Master (D60);
- dentro la meccanica salvata tipi di danno e status sono riferimenti; i nomi si accettano solo dalle API (D41);
- «Gravità» è Spatium (D36); una conoscenza per sfera (D3); i rami hanno una sola definizione (D20);
- la Forgia scrive le definizioni nel catalogo; le abilità di oggi sulle schede non si convertono (D59);
- la revisione 0013 su un DB di prima di Alembic, su uno alla 0012 e ritorno, su uno vuoto."""
import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import abilita, catalogo, config, status
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, Dio, IncantesimoSfera, Sfera, Voce
from conftest import pre_alembic, senza_id_risorse, senza_titoli_di_esempio, ABILITA_PASSO9, MIRACOLI_SEED, PASSIVE_D83, PASSIVE_D112, PASSIVE_BACKLASH, ABILITA_MAGO, ABILITA_PARTENZA, ABILITA_OGGETTI, ABILITA_PRESET
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_forge import SKILL, save
from test_passo6c3 import usa
from test_scontri import give

API = "/api/abilita"


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0013").module


def cat(client, h) -> dict:
    r = client.get(API, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def crea(client, h, atteso=201, **corpo):
    r = client.post(API, json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def modifica(client, h, aid, atteso=200, **corpo):
    r = client.patch(f"{API}/{aid}", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def una(c: dict, aid: int | None = None) -> dict:
    return next(a for a in c["abilita"] if a["id"] == (aid if aid is not None else c["id"]))


def sfera(c: dict, codice: str) -> int:
    return next(s["id"] for s in c["sfere"] if s["codice"] == codice)


def dio(c: dict, nome: str) -> int:
    return next(g["id"] for g in c["dei"] if g["nome"] == nome)


def categoria(c: dict, nome: str) -> dict:
    return next(x for x in c["categorie"] if x["nome"] == nome)


def sid(nome: str) -> int:
    with SessionLocal() as db:
        return status.id_di(db, nome)


FUOCO = M(EFF("danno", F("dadi", tipo="ignis", dadi="2d6")),
          EFF("status_applica", F("fissa", min=5), status="veleno", turni=3, condizioni=[{"soggetto": "bersaglio", "test": "non_ha_status", "status": "bagnato"}]))


# ---------------------------------------------------------------- valori di partenza

def controlla_seed(db) -> None:
    cats = abilita.categorie(db)
    assert [c["nome"] for c in cats] == sorted((c["nome"] for c in abilita.SEED_CATEGORIE), key=catalogo.norm)
    assert {c["nome"]: c["alias"] for c in cats} == {c["nome"]: c["alias"] for c in abilita.SEED_CATEGORIE}
    assert not any(c["archiviata"] for c in cats)
    # passo 9: tests/test_passo9.py; il miracolo di partenza (D61): tests/test_d61_d73.py; «Incantatore» (D83): tests/test_d83.py
    defs = [d for d in abilita.definizioni(db) if d["nome"] not in ABILITA_PASSO9 + MIRACOLI_SEED + PASSIVE_D83 + PASSIVE_D112 + PASSIVE_BACKLASH + ABILITA_MAGO + ABILITA_PARTENZA + ABILITA_OGGETTI + ABILITA_PRESET]
    sfere = {s.voce_id: s for s in db.scalars(select(Sfera))}
    assert len(defs) == len(sfere) == 10 and {d["sfera_id"] for d in defs} == set(sfere)
    cat_sfere = next(c for c in cats if c["nome"] == "Sfera della magia")
    assert cat_sfere["skill"] == 10
    for d in defs:
        s = sfere[d["sfera_id"]]
        assert (d["tipo"], d["nome"], d["sfera"], d["categoria_id"], d["mech"], d["stato"]) == \
            ("skill", s.voce.nome, s.codice, cat_sfere["id"], None, "definita")
        assert d["descrizione"].startswith(f"Conoscenza della sfera {s.voce.nome}")
        assert d["alias"] == (["Gravità"] if s.codice == "Spatium" else [])


def test_seed_categories_and_one_knowledge_per_sphere(client, master):
    with SessionLocal() as db:
        controlla_seed(db)
        abilita.assicura_seed(db)  # una seconda volta non aggiunge nulla
        controlla_seed(db)
        # D60: i doppioni delle schede sono alias; D36: «Gravità» è la conoscenza di Spatium
        assert abilita.categoria_per_nome(db, "combat").voce.nome == "Combattimento"
        assert abilita.categoria_per_nome(db, "MARZIALE").voce.nome == "Combattimento"
        assert abilita.categoria_per_nome(db, "Language").voce.nome == "Lingua"
        assert abilita.categoria_per_nome(db, "Inesistente") is None
        spatium = db.scalar(select(Sfera).where(Sfera.codice == "Spatium"))
        assert catalogo.trova(db, "abilita", "gravita", "skill").id == abilita.conoscenza_della_sfera(db, spatium.voce_id).voce_id
        db.rollback()


def test_seed_of_dev_db_equals_the_revision(client, master):
    rev = revisione()
    assert [(c["nome"], tuple(c["alias"]), c["descrizione"]) for c in abilita.SEED_CATEGORIE] == list(rev.CATEGORIE)
    assert (abilita.CATEGORIA_SFERE, {k: tuple(v) for k, v in abilita.ALIAS_CONOSCENZE.items()}, tuple(abilita.TIPI)) == \
        (rev.CATEGORIA_SFERE, rev.ALIAS_CONOSCENZE, rev.TIPI_ABILITA)


def test_today_sheet_abilities_are_not_converted(client, master):
    """D59, D107: le abilità che erano scritte sulle schede non sono entrate nel catalogo."""
    with SessionLocal() as db:
        # solo le conoscenze delle sfere, più la passiva e l'attiva di «Re dei Giochi» (passo 9) e «Cura» (D61)
        assert db.scalar(select(func.count()).select_from(Abilita)) == 10 + len(ABILITA_PASSO9) + len(MIRACOLI_SEED) + len(PASSIVE_D83) + len(PASSIVE_D112) + len(PASSIVE_BACKLASH) + len(ABILITA_MAGO) + len(ABILITA_PARTENZA) + len(ABILITA_OGGETTI) + len(ABILITA_PRESET)
        assert db.scalar(select(func.count()).select_from(IncantesimoSfera)) == 1  # D397: «Dardo arcano» (Vis)


# ---------------------------------------------------------------- API: permessi

def test_catalog_is_master_only(client, master, p1):
    for metodo, percorso in (("get", API), ("post", API), ("patch", f"{API}/1"), ("post", f"{API}/1/archivia"),
                             ("post", f"{API}/1/ripristina"), ("post", f"{API}/categorie"),
                             ("patch", f"{API}/categorie/1"), ("post", f"{API}/categorie/1/archivia")):
        r = getattr(client, metodo)(percorso, headers=p1, **({} if metodo == "get" else {"json": {}}))
        assert r.status_code == 403, (metodo, percorso, r.text)
    assert client.get(API).status_code == 401
    c = cat(client, master)
    assert [t["key"] for t in c["tipi"]] == list(abilita.TIPI) and c["x_predefinito"] == 10
    assert len(c["sfere"]) == 10 and len(c["dei"]) == 8 and all({"id", "nome", "dominio"} <= set(g) for g in c["dei"])


# ---------------------------------------------------------------- incantesimi, meccanica per riferimenti

def test_spell_mechanics_are_saved_by_reference(client, master):
    c = cat(client, master)
    ignis, vis = sfera(c, "Ignis"), sfera(c, "Vis")
    c = crea(client, master, tipo="incantesimo", nome="Lancia di Fuoco", descrizione="Un dardo ardente",
             sfere=[ignis, vis], mech=FUOCO, alias=["Lancia ignea"])
    a = una(c)
    assert (a["tipo"], a["stato"], a["x_ciclo"], a["mech_versione"], a["alias"]) == ("incantesimo", "definita", None, 1, ["Lancia ignea"])
    assert [(s["id"], s["codice"], s["grado_richiesto"]) for s in a["sfere"]] == sorted([(ignis, "Ignis", None), (vis, "Vis", None)])
    assert a["tipi_danno"] == [x["codice"] for x in sorted(a["sfere"], key=lambda s: s["id"])]  # derivati dalle sfere (D3)
    # dentro la meccanica salvata non c'è un solo nome: il tipo di danno è la sfera, lo status è il suo id (D41)
    veleno = sid("Veleno")
    effs = a["mech"]["effetti"]
    assert effs[0]["formula"]["tipo"] == TD.rif_voce(ignis) and effs[1]["formula"]["tipo"] == "magico"
    assert effs[1]["azione"]["applicazione"]["status_id"] == veleno  # D131: l'applicazione, con l'id
    assert effs[1]["condizioni"][0]["status"] == TD.rif_voce(sid("Bagnato"))
    # uno status che non è nel catalogo è rifiutato: negli editor si sceglie, non si scrive (D4, scelta tecnica 300)
    r = crea(client, master, 422, tipo="incantesimo", nome="Macchia d'olio",
             mech=M(EFF("status_applica", status="Unto", turni=2)))
    assert "«Unto» non è uno status del catalogo" in r["detail"]
    with SessionLocal() as db:
        assert db.get(Abilita, a["id"]).mech == a["mech"]
    # D368: all'editor tutto resta per id (D356 per gli status); per mostrarla tornano i nomi
    assert a["mech_nomi"] == a["mech"]
    with SessionLocal() as db:
        nomi = abilita.mech_con_nomi(abilita.tabella(db), a["mech"])["effetti"]
    assert nomi[0]["formula"]["tipo"] == "Ignis" and a["mech_nomi"]["effetti"][1]["azione"]["applicazione"]["status_id"] == veleno
    assert "2d6 Ignis" in a["mech_testo"] and "Applica Veleno" in a["mech_testo"] and "voce:" not in a["mech_testo"]
    # chi rimanda i riferimenti li ritrova uguali; un tipo di danno o una risorsa che non esistono sono rifiutati
    assert una(modifica(client, master, a["id"], mech=a["mech"]))["mech"] == a["mech"]
    assert una(modifica(client, master, a["id"], mech=a["mech_nomi"]))["mech"] == a["mech"]
    r = modifica(client, master, a["id"], 422, mech=M(EFF("danno", F("fissa", tipo="Plasma", min=3))))
    assert "Tipo di danno sconosciuto «Plasma»" in r["detail"]
    r = modifica(client, master, a["id"], 422, mech=M(EFF("danno", F("fissa", min=3)), costi=[{"risorsa": "ZZ", "valore": 1}]))
    assert "«ZZ» non esiste" in r["detail"]
    r = modifica(client, master, a["id"], 422, mech={"v": 1, "effetti": [{"azione": {"op": "danno"}}]})
    assert "formula" in r["detail"]
    assert una(cat(client, master), a["id"])["mech"] == a["mech"]  # i rifiuti non hanno cambiato nulla
    # la meccanica si può svuotare: torna «non ancora definita»
    assert una(modifica(client, master, a["id"], mech=None))["mech"] is None


def test_engine_reads_mechanics_written_by_reference(client, master, p1):
    """Il motore di oggi capisce già una meccanica scritta con i riferimenti: stesso effetto di quella con i nomi."""
    c = crea(client, master, tipo="incantesimo", nome="Tossina del Catalogo",
             mech=M(EFF("status_applica", F("fissa", min=5), lato="se", status="Veleno", turni=3), mp=0))
    salvata = una(c)["mech"]
    assert salvata["effetti"][0]["azione"]["applicazione"]["status_id"] == sid("Veleno")  # D131
    give(client, master, 1, "Tossina", salvata)
    usa(client, p1, 1, "Tossina")
    st = client.get("/api/characters/1", headers=master).json()["status"]
    assert [(x["nome"], x["turni"]) for x in st] == [("Veleno", 3)]
    with SessionLocal() as db:
        tab = status.per_scontro(db)
        assert status.risolvi(tab, TD.rif_voce(sid("Veleno"))) == sid("Veleno")
        assert status.risolvi(tab, "voce:999999") is None and status.risolvi(tab, "voce:x") is None


def test_names_are_unique_inside_the_same_kind(client, master):
    """D34: un miracolo e un incantesimo con lo stesso nome coesistono; due miracoli no, nemmeno di dei diversi."""
    c = cat(client, master)
    crea(client, master, tipo="incantesimo", nome="Cura")
    r = crea(client, master, 422, tipo="incantesimo", nome="  CÙRA ")
    assert "Esiste già" in r["detail"]
    # il miracolo «Cura» è di partenza ed è di Luxor (D61): convive con l'incantesimo dello stesso nome
    assert "Esiste già" in crea(client, master, 422, tipo="miracolo", nome="Cura", dio_id=dio(c, "Luxor"), potenza_a=50, potenza_b=0.1)["detail"]
    c = cat(client, master)
    cura = next(a for a in c["abilita"] if a["nome"] == "Cura" and a["tipo"] == "miracolo")
    assert (cura["dio"], cura["potenza_a"], cura["potenza_b"], cura["potenza_c"], cura["tipi_danno"]) == ("Luxor", 50, 0.1, 1, ["Luce"])
    r = crea(client, master, 422, tipo="miracolo", nome="Cura", dio_id=next(g["id"] for g in c["dei"] if g["nome"] != "Luxor"))
    assert "Esiste già" in r["detail"]
    # rinominare su un nome preso è rifiutato; un alias è un nome preso
    altro = una(crea(client, master, tipo="incantesimo", nome="Rigenera", alias=["Ricrescita"]))
    assert "Esiste già" in modifica(client, master, altro["id"], 422, nome="cura")["detail"]
    assert "Esiste già" in crea(client, master, 422, tipo="incantesimo", nome="ricrescita")["detail"]
    assert una(modifica(client, master, altro["id"], nome="Rigenerazione"))["nome"] == "Rigenerazione"


# ---------------------------------------------------------------- miracoli

def test_a_miracle_always_has_its_god_and_only_it_has_power(client, master):
    c = cat(client, master)
    luxor = dio(c, "Luxor")
    assert "ha sempre il dio" in crea(client, master, 422, tipo="miracolo", nome="Senza dio")["detail"]
    assert "non è nel catalogo" in crea(client, master, 422, tipo="miracolo", nome="Dio finto", dio_id=999999)["detail"]
    assert "Solo un miracolo ha un dio" in crea(client, master, 422, tipo="skill", nome="Preghiera", dio_id=luxor)["detail"]
    assert "Solo un miracolo ha la potenza" in crea(client, master, 422, tipo="incantesimo", nome="Lampo", potenza_a=5)["detail"]
    m = una(crea(client, master, tipo="miracolo", nome="Luce che Risana", dio_id=luxor))
    assert (m["potenza_a"], m["potenza_b"]) == (None, None)  # nessun valore predefinito (D16)
    m = una(modifica(client, master, m["id"], potenza_a=50, potenza_b=0.1))
    assert (m["potenza_a"], m["potenza_b"]) == (50, 0.1)
    assert una(modifica(client, master, m["id"], potenza_b=None))["potenza_b"] is None
    assert "ha sempre il dio" in modifica(client, master, m["id"], 422, dio_id=None)["detail"]
    assert "Solo un incantesimo" in modifica(client, master, m["id"], 422, sfere=[sfera(c, "Vis")])["detail"]
    assert client.patch(f"{API}/{m['id']}", json={"tipo": "skill"}, headers=master).status_code == 422  # il tipo non cambia
    assert client.patch(f"{API}/{m['id']}", json={"potenza_a": "tanta"}, headers=master).status_code == 422


def test_database_enforces_the_rules_of_each_kind(client, master):
    """Le stesse regole valgono anche se il programma sbaglia: le impone il database."""
    def rifiutata(**campi) -> bool:
        with SessionLocal() as db:
            v = catalogo.crea(db, "abilita", f"Prova {len(campi)}{sorted(campi)}", sottotipo=campi.pop("voce", "skill"))
            db.add(Abilita(voce_id=v.id, **{"sottotipo": "skill", **campi}))
            try:
                db.flush()
            except IntegrityError:
                return True
            finally:
                db.rollback()
            return False
    with SessionLocal() as db:
        luxor, vis = db.scalar(select(Dio.voce_id)), db.scalar(select(Sfera.voce_id))
    assert not rifiutata()
    assert rifiutata(voce="incantesimo")                                  # il tipo scritto accanto non è quello della voce
    assert rifiutata(voce="miracolo", sottotipo="miracolo")              # miracolo senza dio
    assert not rifiutata(voce="miracolo", sottotipo="miracolo", dio_id=luxor, potenza_a=1.0)
    assert rifiutata(dio_id=luxor)                                        # dio su una skill
    assert rifiutata(potenza_b=0.5)                                       # potenza su una skill
    assert rifiutata(voce="incantesimo", sottotipo="incantesimo", categoria_id=1)
    assert rifiutata(voce="incantesimo", sottotipo="incantesimo", deriva_da_id=1)
    assert rifiutata(sfera_id=vis)                                        # la conoscenza di quella sfera c'è già
    assert rifiutata(voce="passiva", sottotipo="strana")
    assert rifiutata(mech_versione=0)


# ---------------------------------------------------------------- skill: categorie, sfere, rami

def test_skill_category_sphere_and_branches(client, master):
    c = cat(client, master)
    combattimento = categoria(c, "Combattimento")["id"]
    spada = una(crea(client, master, tipo="skill", nome="Spada", categoria_id=combattimento, x_ciclo=12))
    assert (spada["categoria"], spada["x_ciclo"], spada["deriva_da_id"], spada["rami"]) == ("Combattimento", 12, None, 0)
    # D20: il ramo è una voce di catalogo che deriva da Spada; una sola definizione per ramo
    iaido = una(crea(client, master, tipo="skill", nome="Spada: Iaido", deriva_da_id=spada["id"], categoria_id=combattimento))
    fulmine = una(crea(client, master, tipo="skill", nome="Spada Iaido: Fulmine", deriva_da_id=iaido["id"]))
    c = cat(client, master)
    assert (una(c, iaido["id"])["deriva_da"], una(c, spada["id"])["rami"], una(c, fulmine["id"])["deriva_da"]) == ("Spada", 1, "Spada: Iaido")
    assert "Esiste già" in crea(client, master, 422, tipo="skill", nome="spada: iaido", deriva_da_id=spada["id"])["detail"]
    # niente giri, e un ramo deriva da una skill
    assert "derivare da se stessa" in modifica(client, master, spada["id"], 422, deriva_da_id=fulmine["id"])["detail"]
    incanto = una(crea(client, master, tipo="incantesimo", nome="Lama di Vento"))
    assert "deriva da una skill" in modifica(client, master, iaido["id"], 422, deriva_da_id=incanto["id"])["detail"]
    assert "solo delle skill" in modifica(client, master, incanto["id"], 422, categoria_id=combattimento)["detail"]
    assert modifica(client, master, iaido["id"], 422, categoria_id=999999)["detail"] == "La categoria indicata non è nel catalogo."
    # D3: una conoscenza per sfera; un ramo eredita la sfera della radice
    aqua = next(a for a in c["abilita"] if a["sfera"] == "Aqua")
    assert "Ce n'è una per sfera" in crea(client, master, 422, tipo="skill", nome="Acqua", sfera_id=aqua["sfera_id"])["detail"]
    flusso = una(crea(client, master, tipo="skill", nome="Acqua: Flusso", deriva_da_id=aqua["id"]))
    assert (flusso["sfera_id"], flusso["sfera_radice_id"]) == (None, aqua["sfera_id"])
    assert "eredita la sfera" in modifica(client, master, flusso["id"], 422, sfera_id=aqua["sfera_id"])["detail"]
    with SessionLocal() as db:
        assert abilita.conoscenza_della_sfera(db, aqua["sfera_id"]).voce_id == aqua["id"]
    # il ramo torna una skill di base
    assert una(modifica(client, master, iaido["id"], deriva_da_id=None))["deriva_da"] is None


def test_patch_changes_only_what_is_sent_and_nothing_is_deleted(client, master):
    c = cat(client, master)
    vis, ignis = sfera(c, "Vis"), sfera(c, "Ignis")
    a = una(crea(client, master, tipo="incantesimo", nome="Saetta Arcana", descrizione="Un proiettile", sfere=[vis],
                 mech=M(EFF("danno", F("incantesimo", tipo="Vis"))), x_ciclo=8))
    b = una(modifica(client, master, a["id"], descrizione="Un proiettile di energia pura"))
    assert {k: b[k] for k in ("nome", "sfere", "mech", "x_ciclo")} == {k: a[k] for k in ("nome", "sfere", "mech", "x_ciclo")}
    assert b["descrizione"] == "Un proiettile di energia pura" and b["id"] == a["id"]
    b = una(modifica(client, master, a["id"], sfere=[ignis, vis], x_ciclo=None, descrizione=None, alias=["Saetta Magica"]))
    assert [s["codice"] for s in b["sfere"]] == ["Ignis", "Vis"] and b["x_ciclo"] is None and b["descrizione"] == ""
    assert una(modifica(client, master, a["id"], sfere=[]))["sfere"] == []
    assert "non è nel catalogo" in modifica(client, master, a["id"], 422, sfere=[999999])["detail"]
    assert modifica(client, master, 999999, 404, nome="X")["detail"] == "Abilità non trovata."
    assert client.patch(f"{API}/{a['id']}", json={"nome": None}, headers=master).status_code == 422
    assert client.patch(f"{API}/{a['id']}", json={"inventato": 1}, headers=master).status_code == 422
    # archiviare non cancella: resta nel catalogo, con il suo id e il suo nome, e si può riportare
    r = client.post(f"{API}/{a['id']}/archivia", headers=master).json()
    assert una(r, a["id"])["archiviata"] and una(r, a["id"])["stato"] == "archiviata"
    assert "Esiste già" in crea(client, master, 422, tipo="incantesimo", nome="Saetta Arcana")["detail"]
    assert "Esiste già" in crea(client, master, 422, tipo="incantesimo", nome="Saetta Magica")["detail"]  # il suo alias
    with SessionLocal() as db:
        assert catalogo.cerca(db, "saetta arcana", "abilita") == []
        assert [v.nome for v in catalogo.cerca(db, "saetta arcana", "abilita", archiviate=True)] == ["Saetta Arcana"]
    r = client.post(f"{API}/{a['id']}/ripristina", headers=master).json()
    assert not una(r, a["id"])["archiviata"] and una(r, a["id"])["stato"] == "definita"
    assert client.post(f"{API}/999999/archivia", headers=master).status_code == 404


def test_categories_are_a_list_curated_by_the_master(client, master):
    def post(percorso, atteso=200, **corpo):
        r = client.post(f"{API}/categorie{percorso}", json=corpo or None, headers=master)
        assert r.status_code == atteso, r.text
        return r.json()

    def patch(cid, atteso=200, **corpo):
        r = client.patch(f"{API}/categorie/{cid}", json=corpo, headers=master)
        assert r.status_code == atteso, r.text
        return r.json()
    c = post("", 201, nome="Furtività", descrizione="Muoversi senza farsi notare", alias=["Ombre e dottrina"])
    furt = categoria(c, "Furtività")
    assert (furt["id"], furt["alias"], furt["skill"], furt["archiviata"]) == (c["id"], ["Ombre e dottrina"], 0, False)
    assert "Esiste già" in post("", 422, nome="furtivita")["detail"]
    assert "Esiste già" in post("", 422, nome="Combat")["detail"]          # è un alias di Combattimento
    assert "indica già" in patch(furt["id"], 422, alias=["Marziale"])["detail"]
    c = patch(furt["id"], nome="Furtività e inganno", alias=["Ombre e dottrina", "Stealth"])
    assert categoria(c, "Furtività e inganno")["alias"] == ["Ombre e dottrina", "Stealth"]
    assert categoria(patch(furt["id"], alias=["Stealth"]), "Furtività e inganno")["alias"] == ["Stealth"]
    assert patch(999999, 404, nome="X")["detail"] == "Categoria non trovata."
    # una skill la usa; archiviata, la skill la conserva e la categoria non sparisce
    s = una(crea(client, master, tipo="skill", nome="Passo Felpato", categoria_id=furt["id"]))
    assert s["categoria"] == "Furtività e inganno"
    c = post(f"/{furt['id']}/archivia")
    assert categoria(c, "Furtività e inganno")["archiviata"] and categoria(c, "Furtività e inganno")["skill"] == 1
    assert una(c, s["id"])["categoria"] == "Furtività e inganno"
    assert not categoria(post(f"/{furt['id']}/ripristina"), "Furtività e inganno")["archiviata"]
    assert una(modifica(client, master, s["id"], categoria_id=None))["categoria"] is None
    assert post("/999999/archivia", 404)["detail"] == "Categoria non trovata."


# ---------------------------------------------------------------- la Forgia scrive nel catalogo

SPELL = {"name": "Dardo di Forza", "effect": "Un proiettile di energia pura", "origin": "grimorio",
         "mech": {"v": 1, "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "incantesimo", "tipo": "Vis"}}]},
         "spheres": [{"s": "Vis", "role": "forma", "trav": False}], "combo": False, "level": 1, "meta": [],
         "env": {"zone": "", "ley": 0, "anti": False}, "risk": {"overcast": "auto", "protections": 0},
         "cost": None, "cd": None, "assign": False, "force": False}
MIRACLE = {"god": "luxor", "name": "Luce che Risana", "nature": "guarigione", "effect": "Chiude le ferite di un alleato",
           "level": 1, "cost": None, "cd": None, "vows": ["Non mentire sotto giuramento"],
           "customVows": "", "against": "indebolito", "againstNote": "", "assign": False, "force": False,
           "mech": {"v": 1, "effetti": [{"bersaglio": {"lato": "alleato", "forma": "singolo"}, "azione": {"op": "cura"},
                                         "formula": {"base": "fissa", "min": 50, "tipo": "Luce"}}]}}  # un valore fisso: non usa la potenza


def test_forge_writes_definitions_into_the_catalog(client, master):
    r = save(client, master, "skills", {**SKILL, "charId": 1})
    assert r.status_code == 201, r.text
    corpo = r.json()
    assert corpo["messages"][1] == "«Lancia del Gelo» è nel catalogo delle abilità (Mondo → Abilità)."
    c = cat(client, master)
    skill = una(c, corpo["entry"]["abilita_id"])
    # la definizione è una colonna con foreign key, non un campo scritto dentro `data` (revisione 0016)
    assert "abilita_id" not in corpo["entry"]["data"] and corpo["entry"]["data"]["categoria_id"] == skill["categoria_id"]
    assert (skill["tipo"], skill["nome"], skill["descrizione"], skill["categoria"], skill["mech"]) == \
        ("skill", "Lancia del Gelo", "Affondo che rallenta il bersaglio", "Combattimento", None)
    # dal passo 7b assegnare al PG è dargli questa definizione: nessuna copia scritta sulla scheda
    scheda = client.get("/api/characters/1", headers=master).json()
    assert [(a["nome"], a["abilita_id"], a["grado"]) for a in scheda["abilita"]] == [("Lancia del Gelo", skill["id"], 1)]
    assert "active_skills" not in scheda

    r = save(client, master, "spells", SPELL)
    assert r.status_code == 201, r.text
    spell = una(cat(client, master), r.json()["entry"]["abilita_id"])
    assert (spell["tipo"], [s["codice"] for s in spell["sfere"]], spell["tipi_danno"]) == ("incantesimo", ["Vis"], ["Vis"])
    assert spell["mech"]["effetti"][0]["formula"]["tipo"] == TD.rif_voce(spell["sfere"][0]["id"])   # riferimento
    # D368: la libreria la riapre nell'editor, che sceglie per id; i nomi li dice il riepilogo
    assert r.json()["entry"]["data"]["mech"]["effetti"][0]["formula"]["tipo"] == TD.rif_voce(spell["sfere"][0]["id"])
    assert spell["mech_nomi"] == spell["mech"] and "Vis" in spell["mech_testo"]
    assert spell["mech"]["etichette"] == [TD.rif_voce(spell["sfere"][0]["id"])]  # passo 7c: anche l'etichetta-sfera

    r = save(client, master, "miracles", MIRACLE)
    assert r.status_code == 201, r.text
    mir = una(cat(client, master), r.json()["entry"]["abilita_id"])
    assert (mir["tipo"], mir["dio"], mir["potenza_a"], mir["potenza_b"], mir["tipi_danno"]) == ("miracolo", "Luxor", None, None, ["Luce"])
    with SessionLocal() as db:
        luce = catalogo.trova(db, "dominio", "Luce").id
    assert mir["mech"]["effetti"][0]["formula"]["tipo"] == TD.rif_voce(luce) and mir["mech"]["tipo"] == "miracolo"

    # un nome già nel catalogo (per quel tipo) ferma il wizard al passo del nome, prima di salvare
    for kind, bozza, passo in (("skills", SKILL, 0), ("spells", SPELL, 0), ("miracles", MIRACLE, 1)):
        doppio = {**bozza, "name": bozza["name"].upper()}
        pv = client.post("/api/forge/preview", json={"kind": kind, "draft": doppio}, headers=master).json()
        assert pv["first_bad"] == passo and "esiste già" in pv["steps"][passo], pv["steps"]
        assert save(client, master, kind, doppio).status_code == 422
    # lo stesso nome con un altro tipo va bene (D34)
    assert save(client, master, "spells", {**SPELL, "name": "Luce che Risana"}).status_code == 201
    # togliere la voce dalla libreria non tocca il catalogo: la definizione resta, e il nome resta suo
    eid = corpo["entry"]["id"]
    assert client.delete(f"/api/forge/entries/{eid}", headers=master).status_code == 204
    assert una(cat(client, master), skill["id"])["nome"] == "Lancia del Gelo"
    r = save(client, master, "skills", SKILL)
    assert r.status_code == 422 and "esiste già nel catalogo delle abilità" in r.json()["detail"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Abilita)) == 10 + len(ABILITA_PASSO9) + len(MIRACOLI_SEED) + len(PASSIVE_D83) + len(PASSIVE_D112) + len(PASSIVE_BACKLASH) + len(ABILITA_MAGO) + len(ABILITA_PARTENZA) + len(ABILITA_OGGETTI) + len(ABILITA_PRESET) + 4


def test_an_approved_spell_request_enters_the_catalog_once(client, master, p1, p2):
    """Una richiesta di incantesimo accettata (D6, D13: una richiesta di decisione) scrive la definizione nel catalogo;
    la stessa richiesta fatta da un altro giocatore non è un errore e non crea un doppione: usa la definizione che c'è
    (D1)."""
    from test_incanti import decidi, send, spell
    primo = send(client, p1, "spells", spell(1)).json()
    assert cat(client, master)["abilita"] and not [a for a in cat(client, master)["abilita"] if a["nome"] == "Dardo di Forza"]
    r = decidi(client, master, primo["id"], "accettata")
    assert r.status_code == 200, r.text
    assert r.json()["esito"]["risultato"]["definizione_creata"] is True
    definizione = next(a for a in cat(client, master)["abilita"] if a["nome"] == "Dardo di Forza")
    secondo = send(client, p2, "spells", spell(2))
    assert secondo.status_code == 201, secondo.text          # chiedere un incantesimo che esiste già non è un errore
    r = decidi(client, master, secondo.json()["id"], "accettata")
    assert r.status_code == 200, r.text
    assert r.json()["esito"]["risultato"]["definizione_creata"] is False
    assert [a["id"] for a in cat(client, master)["abilita"] if a["nome"] == "Dardo di Forza"] == [definizione["id"]]
    lib = client.get("/api/forge/library?kind=spells", headers=master).json()
    assert [e["abilita_id"] for e in lib] == [definizione["id"]] * 2
    for pg in (1, 2):  # i due PG conoscono la stessa definizione (D1), ognuno con la sua istanza
        sue = client.get(f"/api/characters/{pg}", headers=master).json()["abilita"]
        assert [a["abilita_id"] for a in sue if a["nome"] == "Dardo di Forza"] == [definizione["id"]]


def test_forge_skill_with_unknown_category_stays_uncategorised(client, master):
    with SessionLocal() as db:
        a = abilita.da_forgia(db, "skills", {"name": "Canto", "type": "Musica", "effect": "Intona"})
        assert (a.sottotipo, a.categoria_id, a.voce.descrizione) == ("skill", None, "Intona")
        # `da_forgia` prende solo id: un codice di sfera o il nome di un dio non li risolve più (audit, A1)
        with pytest.raises(abilita.AbilitaNonValida, match="le sfere si indicano per id"):
            abilita.da_forgia(db, "spells", {"name": "X", "spheres": [{"sphere": "Vis"}]})
        with pytest.raises(abilita.AbilitaNonValida, match="il dio si indica per id"):
            abilita.da_forgia(db, "miracles", {"name": "Y", "god": "Luxor"})
        db.rollback()


# ---------------------------------------------------------------- revisione 0013

def tabelle() -> set[str]:
    with engine.connect() as c:
        return set(inspect(c).get_table_names())


def test_revision_on_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [client.get(f"/api/characters/{i}", headers=master).json() for i in (1, 2, 3)]
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    assert not {"abilita", "incantesimo_sfera", "categoria_skill"} & tabelle()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and esito["a"] == ultima_revisione() and esito["a"] >= "0013" and verifica(engine) == []
    with SessionLocal() as db:
        controlla_seed(db)
    engine.dispose()
    dopo = [client.get(f"/api/characters/{i}", headers=master).json() for i in (1, 2, 3)]
    assert [senza_id_risorse(c) for c in dopo] == [senza_id_risorse(c) for c in prima]  # nessun valore dei personaggi cambia


def test_revision_on_a_0012_db_and_back(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    c = cat(client, master)
    spell = una(crea(client, master, tipo="incantesimo", nome="Saetta Arcana", sfere=[sfera(c, "Vis")]))
    prima = [client.get(f"/api/characters/{i}", headers=master).json() for i in (1, 2, 3)]
    with SessionLocal() as db:
        voci_prima = db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo.not_in(
            ("abilita", "categoria_skill", "categoria_oggetto", "oggetto", "regno", "forma_governo", "tipo_possedimento",
             "tipo_relazione", "legge_successione", "misura", "piano", "tipo_organizzazione", "scala_reputazione"))))
        # gli oggetti nascono con la 0049, i regni con la 0067, i tipi di organizzazione con la 0070, le scale della reputazione con la 0071
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0012")
    engine.dispose()
    assert not {"abilita", "incantesimo_sfera", "categoria_skill"} & tabelle()
    with engine.connect() as conn:
        v, va = (Table(n, MetaData(), autoload_with=conn) for n in ("voce", "voce_alias"))
        # le voci delle abilità e delle categorie se ne vanno con le loro tabelle; tutte le altre restano
        assert conn.scalar(select(func.count()).select_from(v).where(v.c.tipo.in_(("abilita", "categoria_skill")))) == 0
        # (tranne la «Sfortuna», che la 0039 cancella scendendo e ricrea salendo, e il ramo delle maledizioni con il
        # Maleficium, che la 0073 toglie scendendo: senza esempi nessuno ha addosso «Braccio degli antichi», D343)
        # (D344: e «Legame permanente», che la 0074 toglie scendendo)
        assert conn.scalar(select(func.count()).select_from(v)) == voci_prima - 1 - 3 - 1
        assert conn.scalar(select(func.count()).select_from(va).where(va.c.testo == "Gravità")) == 0
        assert "uq_voce_id_sottotipo" not in {u["name"] for u in inspect(conn).get_unique_constraints("voce")}
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0012", ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        controlla_seed(db)                                  # le voci di partenza rinascono, l'incantesimo creato no
        assert db.get(Abilita, spell["id"]) is None or db.get(Abilita, spell["id"]).sottotipo == "skill"
    engine.dispose()
    dopo = [client.get(f"/api/characters/{i}", headers=master).json() for i in (1, 2, 3)]
    assert [senza_id_risorse(x) for x in dopo] == [senza_id_risorse(x) for x in prima]
    with engine.begin() as conn:
        assert revisione().semina(conn) == {"categorie": 0, "conoscenze": 0}


def test_revision_seed_respects_what_the_master_changed(client, master):
    """Rieseguita, la semina non rimette le categorie tolte dall'elenco né tocca una conoscenza rinominata."""
    c = cat(client, master)
    client.post(f"{API}/categorie/{categoria(c, 'Raccolta')['id']}/archivia", headers=master)
    vis = next(a for a in c["abilita"] if a["sfera"] == "Vis")
    modifica(client, master, vis["id"], nome="Teoria della Forza")
    engine.dispose()
    with engine.begin() as conn:
        assert revisione().semina(conn) == {"categorie": 0, "conoscenze": 0}
    c = cat(client, master)
    assert categoria(c, "Raccolta")["archiviata"] and una(c, vis["id"])["nome"] == "Teoria della Forza"
    with SessionLocal() as db:
        assert abilita.assicura_conoscenze(db) == []


def test_revision_on_an_empty_db(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        v, ab, cs = (Table(n, MetaData(), autoload_with=c) for n in ("voce", "abilita", "categoria_skill"))
        assert c.scalar(select(func.count()).select_from(cs)) == 10
        righe = c.execute(select(v.c.nome, ab.c.sottotipo, ab.c.sfera_id).join(ab, ab.c.voce_id == v.c.id)
                          .where(ab.c.sottotipo == "skill")).all()  # passiva e attiva di «Re dei Giochi»: passo 9
        assert len(righe) == 10 and all(r.sottotipo == "skill" and r.sfera_id is not None for r in righe)
    with eng.begin() as c:
        assert revisione().semina(c) == {"categorie": 0, "conoscenze": 0}
    assert verifica(eng) == []
    eng.dispose()


# I PG di esempio senza i titoli del seed: i loro bonus sono passive concesse (D82), e qui si contano le abilità.
pytestmark = pytest.mark.usefixtures("senza_esempi")
