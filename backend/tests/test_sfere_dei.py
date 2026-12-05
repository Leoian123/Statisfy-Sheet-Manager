"""Passo 5 della migrazione a entità: sfere e dei come voci del catalogo
(docs/migrazione/SCHEMA.md §3.3; D3, D6, D16).

La revisione 0007 su un DB di prima di Alembic, su uno alla 0006 e su uno vuoto; i valori di partenza uguali agli
elenchi che stavano in rules.py; i servizi app/sfere.py e app/dei.py; nessun elenco fisso: una sfera o un dio nuovi
del catalogo funzionano nei wizard senza toccare il programma, e la sfera pura si riconosce dal flag."""
import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import catalogo, config, dei, forge, mech as MECH, regole, rules, sfere, status, tipi_danno as TD
from app.db import SessionLocal, engine
from app.models import Dio, Sfera, SferaCompatibilita, Voce, VoceAlias, VoceFlag
from conftest import dei_seed, pre_alembic, senza_id_risorse, sfere_seed, senza_titoli_di_esempio
from migrations.runner import _config, prepara, verifica
from test_api import kelvin_id
from test_forge import preview, save

TABELLE = ("sfera", "sfera_compatibilita", "dio")
CHIAVI_MAGIA = ("spheres", "compat_notes", "sphere_meta", "sphere_meta_lv", "gods")
DOMINI = ["Luce", "Ombra", "Sole", "Natura", "Forgia", "Morte", "Tempesta", "Sussurro"]  # D152, nell'ordine del catalogo


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def senza_radice(dei_: list[dict]) -> list[dict]:
    """Gli dei della Forgia senza `domain_root` (D152, aggiunto): il resto è ciò che la Forgia ha sempre ricevuto."""
    return [{k: v for k, v in g.items() if k != "domain_root"} for g in dei_]

# Come il programma giudicava una coppia prima del passo 5 (rules._judge su COMPAT_RAW): serve a provare che la
# tabella dei giudizi dà gli stessi risultati.
def giudizio_di_prima(a: str, b: str) -> str:
    r = sfere.SEED_COMPAT.get(a, {})
    strong = b in r.get("strong", [])
    if b in r.get("dangerous", []) or (r.get("dangerous_all") and not strong):
        return "D"
    if b in r.get("weak", []):
        return "W"
    if strong or r.get("strong_all"):
        return "S"
    return "N"


def meta(client, master):
    r = client.get("/api/forge/meta", headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def magia(client, master):
    m = meta(client, master)
    return {k: m[k] for k in CHIAVI_MAGIA}


def schede(client, master):
    return {c["id"]: senza_id_risorse(client.get(f"/api/characters/{c['id']}", headers=master).json())
            for c in client.get("/api/characters", headers=master).json()}


def conta(c, tabelle=TABELLE + ("voce", "voce_alias", "voce_flag")):
    return [c.scalar(select(func.count()).select_from(Table(t, MetaData(), autoload_with=c))) for t in tabelle]


def senza_id(defs: list[dict]) -> list[dict]:
    """Definizioni di sfere confrontabili fra due cataloghi: gli id diventano codici."""
    codice = {d["id"]: d["key"] for d in defs}
    return [{**{k: v for k, v in d.items() if k != "id"}, "giudizi": {codice[i]: g for i, g in d["giudizi"].items()}}
            for d in defs]


SPELL = {"name": "Prova", "effect": "Un effetto di prova", "origin": "grimorio", "combo": False, "level": 2, "meta": [],
         "env": {"zone": "", "ley": 0, "anti": False}, "risk": {}, "assign": False,
         "mech": {"v": 1, "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "incantesimo", "tipo": "Vis"}}]}}
MIRACLE = {"name": "Prodigio", "nature": "castigo", "effect": "Un effetto di prova", "level": 1, "potenzaA": 50,
           "potenzaB": 0.1, "cost": None, "cd": None, "vows": [], "customVows": "Un voto", "against": "cessa", "assign": False,
           "mech": {"v": 1, "effetti": [{"bersaglio": {"lato": "alleato", "forma": "singolo"}, "azione": {"op": "cura"},
                                         "formula": {"base": "potenza", "pct": 100}}]}}


def sfere_di(*codici, **extra):
    return {**SPELL, "spheres": [{"s": k, "role": "forma", "trav": False} for k in codici], **extra}


# ---------------------------------------------------------------- revisione 0007

def test_revision_seeds_spheres_and_gods_on_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima, prima_pg = magia(client, master), schede(client, master)
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    assert not set(TABELLE + ("voce",)) & set(inspect(engine).get_table_names())
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and verifica(engine) == []
    with SessionLocal() as db:
        sf = list(db.scalars(select(Sfera).order_by(Sfera.voce_id)))
        assert [s.codice for s in sf] == ["Ignis", "Aqua", "Terra", "Ventus", "Mens", "Anima", "Vis", "Vita", "Spatium", "Tempus"]
        assert all(s.voce.tipo == "sfera" and s.voce.stato == "definita" and s.voce.nome == s.codice for s in sf)
        assert [s.elemento for s in sf[:4]] == ["Fuoco", "Acqua", "Terra", "Aria"]
        assert sf[0].voce.descrizione == "Combustione, calore, passione, trasformazione rapida"
        # le note sui gradi oggi non esistono; analoga, opposta e tipo di danno non sono più colonne (D40, D41)
        assert all(s.note_gradi is None for s in sf)
        assert not {"analoga_id", "opposta_id", "tipo_danno"} & {c["name"] for c in inspect(engine).get_columns("sfera")}
        # sfera pura: un flag sulla voce, solo Spatium e Tempus
        pure = db.scalars(select(VoceFlag.voce_id).where(VoceFlag.flag == "sfera_pura").order_by(VoceFlag.voce_id)).all()
        assert pure == [s.voce_id for s in sf if s.codice in ("Spatium", "Tempus")]
        # l'elemento è anche un alias per la ricerca («Fuoco» trova Ignis); «Terra» e «Vita» sono già il nome
        assert catalogo.trova(db, "sfera", "fuoco").id == sf[0].voce_id
        assert db.scalar(select(func.count()).select_from(VoceAlias).join(Voce, Voce.id == VoceAlias.voce_id)
                         .where(Voce.tipo == "sfera")) == 8
        # «forte con tutte» e «pericolosa con tutte le altre» sono il giudizio predefinito, il resto righe
        assert {s.codice: s.compat_predefinita for s in sf if s.compat_predefinita != "N"} == {"Mens": "S", "Tempus": "D"}
        assert db.scalar(select(func.count()).select_from(SferaCompatibilita)) == 21
        cod = {s.voce_id: s.codice for s in sf}
        assert {(cod[g.sfera_id], cod[g.altra_id]): g.giudizio for s in sf for g in s.giudizi if s.codice in ("Anima", "Tempus")} \
            == {("Anima", "Vita"): "S", ("Anima", "Tempus"): "S", ("Anima", "Vis"): "D", ("Tempus", "Spatium"): "S"}
        dd = list(db.scalars(select(Dio).order_by(Dio.voce_id)))
        assert [g.chiave for g in dd] == ["luxor", "solaria", "verdania", "ferrum", "umbranis", "morteus", "tempestus", "venenum"]
        assert all(g.voce.tipo == "dio" and g.voce.stato == "definita" for g in dd)
        assert (dd[0].voce.nome, dd[0].dominio, dd[0].epiteto) == ("Luxor", "Luce", "Il Padre Luminoso")
        assert not hasattr(dd[0], "originario")  # D155: lo dice l'albero dei domini
        # D41: il dominio è una voce del catalogo e ogni dio vi è collegato per id
        domini = {d["id"]: d["nome"] for d in dei.domini(db)}
        assert list(domini.values()) == [*DOMINI, "Maleficium"] and all(  # D340: più il dominio senza dio
            db.get(Voce, i).tipo == "dominio" for i in domini)
        assert [domini[g.dominio_id] for g in dd] == [g["domain"] for g in dei.SEED_DEI]  # D152: uno per dio
        assert dd[0].voce.descrizione == "Ordine e giustizia; i suoi templi sono di cristallo puro"
        assert dd[1].affini == ["protezione", "guarigione", "benedizione"]
        assert dd[7].voti == ["Non rivelare i segreti del culto", "Ripagare ogni debito, anche con l'inganno"]
        assert catalogo.trova(db, "dio", "umbris").id == dd[4].voce_id and dd[4].chiave == "umbranis"  # l'alias dell'epiteto
    # la Forgia riceve esattamente ciò che riceveva, e le schede non cambiano
    assert magia(client, master) == prima
    assert schede(client, master) == prima_pg


def test_revision_on_a_0006_db_reuses_entries_and_is_idempotent(client, master):
    prima = magia(client, master)
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0006")
    assert not set(TABELLE) & set(inspect(engine).get_table_names())
    voce = Table("voce", MetaData(), autoload_with=engine)
    with engine.connect() as c:  # tornando indietro le voci restano: non si cancellano mai
        voci = c.execute(select(voce.c.id, voce.c.nome).where(voce.c.tipo.in_(("sfera", "dio"))).order_by(voce.c.id)).all()
    assert len(voci) == 18
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0006" and verifica(engine) == []
    with engine.connect() as c:  # le stesse voci, riusate
        assert c.execute(select(voce.c.id, voce.c.nome).where(voce.c.tipo.in_(("sfera", "dio"))).order_by(voce.c.id)).all() == voci
    assert magia(client, master) == prima
    # ciò che il Master ha cambiato non viene riscritto, e rieseguire la trasformazione non aggiunge nulla
    with SessionLocal() as db:
        vis, anima = sfere.per_codice(db, "Vis"), sfere.per_codice(db, "Anima")
        vis.nota_compat = "cambiata dal Master"
        sfere.imposta_giudizio(db, anima, vis.voce_id, None)
        dei.per_chiave(db, "luxor").epiteto = "Il Giudice"
        db.commit()
    rev = ScriptDirectory.from_config(_config()).get_revision("0007").module
    with engine.begin() as c:
        conti = conta(c)
        assert rev.trasforma(c) == {"sfere": 0, "giudizi": 0, "dei": 0}
        assert conta(c) == conti
    m = magia(client, master)
    assert m["compat_notes"]["Vis"] == "cambiata dal Master" and m["gods"][0]["epithet"] == "Il Giudice"
    with SessionLocal() as db:
        assert rules.pair_compat("Anima", "Vis", sfere.definizioni(db))["level"] == "N"


def test_revision_on_an_empty_db_seeds_the_catalog(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url)
    eng = create_engine(url)
    with eng.connect() as c:
        assert conta(c, TABELLE) == [10, 21, 8]
        d = Table("dio", MetaData(), autoload_with=c)
        assert c.execute(select(d.c.chiave, d.c.dominio).order_by(d.c.voce_id)).first() == ("luxor", "Luce")
    assert verifica(eng) == []
    eng.dispose()


def test_seed_of_dev_db_equals_the_revision(client, master):
    """Il DB dei test è ricreato da `sfere.assicura_seed` e `dei.assicura_seed`: devono dare le stesse definizioni
    della revisione."""
    # gli altri nomi si confrontano più sotto, tutti insieme
    senza = lambda defs: [{k: v for k, v in d.items() if k not in ("id", "domain_id", "alias")} for d in defs]
    with SessionLocal() as db:
        app_sfere, app_dei = sfere.definizioni(db), dei.definizioni(db)
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    prepara(config.DATABASE_URL, copia=False)
    with SessionLocal() as db:
        assert senza_id(sfere.definizioni(db)) == senza_id(app_sfere) == senza_id(sfere_seed())
        assert senza(dei.definizioni(db)) == senza(app_dei) == senza(dei_seed())
        assert catalogo.trova(db, "dio", "Umbris").nome == "Umbranis"
    with SessionLocal() as db:  # e gli stessi alias: gli elementi delle sfere e «Umbris»
        alias = lambda: sorted(db.execute(select(Voce.nome, VoceAlias.testo).join(VoceAlias, VoceAlias.voce_id == Voce.id)
                                          .where(Voce.tipo.in_(("sfera", "dio")))).all())
        dopo = alias()
    from app.seed import reset
    engine.dispose()
    reset()
    with SessionLocal() as db:
        assert alias() == dopo and len(dopo) == 9


# ---------------------------------------------------------------- i valori di partenza sono quelli di prima

def test_forge_receives_the_lists_it_always_received(client, master):
    m = meta(client, master)
    # gli elenchi di partenza sono quelli che stavano in rules.py, copiati come erano
    assert m["spheres"] == sfere.SEED_SFERE and senza_radice(m["gods"]) == dei.SEED_DEI and m["sphere_meta"] == sfere.SEED_METAMAGIE
    # D152: e da quale dominio deriva per primo quello di ogni dio, per raggrupparli
    assert [g["domain_root"] for g in m["gods"]] == ["Luce"] * 4 + ["Ombra"] * 4
    assert m["compat_notes"] == {k: v["note"] for k, v in sfere.SEED_COMPAT.items() if v.get("note")}
    assert m["spheres"][8] == {"key": "Spatium", "it": "Spazio", "field": "Distanza, portali, teletrasporto · sfera pura", "pure": True}
    assert list(m["spheres"][0]) == ["key", "it", "field"] and "pure" not in m["spheres"][0]
    assert list(m["gods"][0]) == ["key", "name", "domain", "domain_root", "epithet", "sphere", "tone", "affine", "vows"]
    assert [g["domain"] for g in m["gods"]] == [g["domain"] for g in dei.SEED_DEI]
    assert m["sphere_meta"]["Vis"] == {"name": "Sovraccarica", "text": "Potenza molto aumentata"} and m["sphere_meta_lv"] == 2
    # nel programma non resta nessun elenco di sfere o di dei
    assert not any(hasattr(rules, k) for k in ("SPHERES", "SPHERE_KEYS", "COMPAT_RAW", "SPHERE_META", "GODS"))


def test_every_pair_is_judged_as_before(client):
    with SessionLocal() as db:
        defs = sfere.definizioni(db)
    codici = [d["key"] for d in defs] + ["Gravità", None]  # anche un codice che non è nel catalogo
    rank = {k: v["rank"] for k, v in rules.COMPAT_LEVELS.items()}
    for a in codici:
        for b in codici:
            x, y = giudizio_di_prima(a, b), giudizio_di_prima(b, a)
            p = rules.pair_compat(a, b, defs)
            assert p["level"] == max(x, y, key=rank.get) and p["disagree"] == (x != y), (a, b)
            assert p["views"] == [f"{a} → {b}: {rules.COMPAT_LEVELS[x]['name']}", f"{b} → {a}: {rules.COMPAT_LEVELS[y]['name']}"]
    # senza database le definizioni di prova danno gli stessi giudizi
    assert all(rules.pair_compat(a, b, sfere_seed())["level"] == rules.pair_compat(a, b, defs)["level"]
               for a in codici for b in codici)
    p = rules.pair_compat("Vis", "Anima", defs)  # Anima → Vis pericolosa, Vis → Anima neutra: vale la più severa
    assert p == {"a": "Vis", "b": "Anima", "level": "D", "name": "Pericolosa", "tone": "bad",
                 "views": ["Vis → Anima: Neutra", "Anima → Vis: Pericolosa"], "disagree": True}


def test_backlash_and_metamagic_texts_are_todays():
    sf = sfere_seed()
    R = regole.backlash_di({})
    b = rules.backlash_fattori([{"s": "Tempus"}, {"s": "Ignis"}], 4, None, sf, R)
    assert b["fattori"] == [{"tipo": "sfera_pura", "label": "Sfera pura (Tempus)", "v": 2},
                            {"tipo": "coppia", "label": "Coppia pericolosa Tempus + Ignis", "v": 2}]
    b = rules.backlash_esito(rules.backlash_fattori([{"s": "Ignis"}, {"s": "Aqua"}], 1, None, sf, R), R)
    assert b["fattori"][-1] == {"tipo": "coppia", "label": "Coppia debole Ignis + Aqua", "v": 1} and b["gravita"] == 3
    assert rules.backlash_esito(rules.backlash_fattori([{"s": "Mens"}, {"s": "Vis"}], 1, None, sf, R), R)["gravita"] == 2
    assert rules.spell_meta_names(["sph:Ignis", "empower", "sph:Gravità", "sph:Tempus"], sf) == [
        "Ustionante (Ignis)", "Potenziata", "Sincronizzata (Tempus)"]


# ---------------------------------------------------------------- servizi

def test_service_shapes(client):
    with SessionLocal() as db:
        sf, dd = sfere.definizioni(db), dei.definizioni(db)
        ids = {d["key"]: d["id"] for d in sf}
        assert set(sf[0]) == {"id", "key", "name", "it", "field", "flags", "compat", "giudizi", "nota", "meta",
                              "note_gradi", "archiviata"}
        assert sf[0]["giudizi"] == {ids["Terra"]: "S", ids["Ventus"]: "S", ids["Aqua"]: "W"} and sf[0]["compat"] == "N"
        assert [d["key"] for d in sf if "sfera_pura" in d["flags"]] == ["Spatium", "Tempus"]
        assert sfere.pubbliche(sf) == sfere.SEED_SFERE and sfere.per_forgia(db)["spheres"] == sfere.SEED_SFERE
        assert all(db.get(Voce, d["id"]).tipo == "sfera" for d in sf)
        # il codice di una bozza diventa una definizione (e un id) in un punto solo
        assert rules.sphere_of(sf, "Vis")["id"] == ids["Vis"] and rules.sphere_of(sf, "Gravità") is None
        assert rules.sphere_of(sf, None) is None and rules.sphere_keys(sf) == [s["key"] for s in sfere.SEED_SFERE]
        # ogni sfera è un tipo di danno, per id (D41): l'elenco dei tipi è quello che le meccaniche accettavano
        tipi = status.tipi_danno(db)
        assert TD.scelte(tipi) == ["fisico", "magico", "puro", *[s["key"] for s in sfere.SEED_SFERE], *DOMINI, "Maleficium", "Veleno"]  # D340: il dominio senza dio
        assert [TD.risolvi(tipi, s["key"]) for s in sfere.SEED_SFERE] == [TD.rif_voce(d["id"]) for d in sf]

        assert set(dd[0]) == {"id", "key", "name", "alias", "domain", "domain_id", "domain_root", "epithet",
                              "sphere", "tone", "affine", "vows", "archiviata"}
        assert db.get(Voce, dd[0]["domain_id"]).nome == dd[0]["domain"] == "Luce"
        assert (dd[1]["domain"], dd[1]["domain_root"]) == ("Sole", "Luce")  # D152
        assert senza_radice(dei.pubblici(dd)) == dei.SEED_DEI and all(db.get(Voce, d["id"]).tipo == "dio" for d in dd)
        # la chiave di una bozza diventa una definizione in `rules.god_of`; il nome scritto in una voce di prima
        # diventa un id solo in `dei.per_nome` (forma di confronto del catalogo)
        luxor = rules.god_of(dd, key="luxor")
        assert luxor["id"] == dei.per_chiave(db, "luxor").voce_id == dei.per_nome(db, "Luxor").voce_id == dei.per_nome(db, "luxor").voce_id
        assert rules.god_of(dd, key="Luxor") is None and dei.per_nome(db, "Lux") is None
        assert rules.god_of(dd, key="") is None and dei.per_nome(db, None) is None and rules.god_of(None, key="luxor") is None


def test_service_validates_and_database_enforces_the_shape(client):
    with SessionLocal() as db:
        vis, anima = sfere.per_codice(db, "Vis"), sfere.per_codice(db, "Anima")
        vis_id, anima_id, vita_id = vis.voce_id, anima.voce_id, sfere.per_codice(db, "Vita").voce_id
        for sbagliata in (lambda: sfere.crea(db, ""), lambda: sfere.crea(db, "x" * 41), lambda: sfere.crea(db, "Vis"),
                          lambda: sfere.crea(db, "Forza", nome="vis"), lambda: sfere.crea(db, "Nuova", compat_predefinita="X"),
                          lambda: sfere.imposta_giudizio(db, vis, vis.voce_id, "S"),
                          lambda: sfere.imposta_giudizio(db, vis, 10 ** 6, "S"),
                          lambda: sfere.imposta_giudizio(db, vis, anima.voce_id, "forte")):
            with pytest.raises(sfere.SferaNonValida):
                sbagliata()
            db.rollback()
        for sbagliato in (lambda: dei.crea(db, "", "Nessuno", dominio="Vuoto"), lambda: dei.crea(db, "luxor", "Altro", dominio="Vuoto"),
                          lambda: dei.crea(db, "altro", "Luxor", dominio="Vuoto"),
                          lambda: dei.crea(db, "altro", "Altro", dominio="Vuoto", voti=["", "x"]),
                          lambda: dei.crea(db, "altro", "Altro", dominio="Vuoto", affini="castigo"),
                          lambda: dei.crea(db, "altro", "Altro", dominio="Vuoto", dominio_genitore_id=10 ** 6),
                          lambda: dei.crea(db, "altro", "Altro"),  # D158: senza il nome del dominio
                          lambda: dei.crea(db, "altro", "Altro", dominio="Luce")):  # D152: Luce è di Luxor
            with pytest.raises(dei.DioNonValido):
                sbagliato()
            db.rollback()
    for riga in (SferaCompatibilita(sfera_id=vis_id, altra_id=vis_id, giudizio="S"),
                 SferaCompatibilita(sfera_id=vis_id, altra_id=anima_id, giudizio="X"),
                 SferaCompatibilita(sfera_id=vis_id, altra_id=10 ** 6, giudizio="S")):
        with SessionLocal() as db, pytest.raises(IntegrityError):
            db.add(riga)
            db.commit()
    with SessionLocal() as db, pytest.raises(IntegrityError):
        db.get(Sfera, vis_id).compat_predefinita = "X"
        db.commit()


# ---------------------------------------------------------------- nessun elenco fisso

def test_a_new_sphere_works_in_the_wizard_without_touching_the_code(client, master):
    assert preview(client, master, "spells", sfere_di("Gravitas"))["steps"][2] == "Sfera sconosciuta."
    with SessionLocal() as db:
        g = sfere.crea(db, "Gravitas", elemento="Gravità", campo="Peso, attrazione, orbite",
                       metamagia=("Schiacciante", "Il bersaglio resta a terra"), nota_compat="pesante da combinare")
        sfere.imposta_giudizio(db, g, sfere.per_codice(db, "Ventus").voce_id, "W")
        db.commit()
    m = meta(client, master)
    assert m["spheres"][-1] == {"key": "Gravitas", "it": "Gravità", "field": "Peso, attrazione, orbite"}
    assert m["sphere_meta"]["Gravitas"]["name"] == "Schiacciante" and m["compat_notes"]["Gravitas"] == "pesante da combinare"
    # 2026-12-04: nessun numero massimo di sfere; quattro vanno, e ogni coppia è giudicata (6 coppie)
    pv = preview(client, master, "spells", sfere_di("Gravitas", "Ventus", "Mens", "Tempus", meta=["sph:Gravitas"]))
    assert pv["steps"][2] == "" and len(pv["computed"]["pairs"]) == 6 and pv["computed"]["worst"]["level"] == "D"
    pv = preview(client, master, "spells", sfere_di("Gravitas", "Ventus", "Mens", meta=["sph:Gravitas"]))
    c = pv["computed"]
    assert pv["first_bad"] == -1 and c["meta_names"] == ["Schiacciante (Gravitas)"]
    # la sfera nuova è giudicata da tutte: debole con Ventus (la sua riga); Mens la trova forte come ogni altra,
    # lei trova Mens neutra, e fra i due punti di vista vale il più severo (come già per Ventus e Mens)
    assert {(p["a"], p["b"]): (p["level"], p["views"][1]) for p in c["pairs"]} == {
        ("Gravitas", "Ventus"): ("W", "Ventus → Gravitas: Neutra"), ("Gravitas", "Mens"): ("N", "Mens → Gravitas: Forte"),
        ("Ventus", "Mens"): ("N", "Mens → Ventus: Forte")}
    assert c["worst"]["level"] == "W" and {"tipo": "coppia", "label": "Coppia debole Gravitas + Ventus", "v": 1} in c["backlash"]["fattori"]
    # e pericolosa per Tempus, che lo è con tutte tranne Spatium
    pv = preview(client, master, "spells", sfere_di("Gravitas", "Tempus"))
    assert pv["computed"]["worst"]["level"] == "D"


def test_pure_sphere_is_a_flag_never_a_name(client, master):
    fattore = lambda *codici: [f for f in preview(client, master, "spells", sfere_di(*codici))["computed"]["backlash"]["fattori"]
                               if f["label"].startswith("Sfera pura")]
    assert fattore("Spatium") == [{"tipo": "sfera_pura", "label": "Sfera pura (Spatium)", "v": 2}] and fattore("Vis") == []
    with SessionLocal() as db:
        vis, spatium = sfere.per_codice(db, "Vis"), sfere.per_codice(db, "Spatium")
        catalogo.imposta_flag(db, vis.voce, "sfera_pura")      # una sfera diventa pura: basta il flag
        catalogo.togli_flag(db, spatium.voce, "sfera_pura")    # e Spatium smette di esserlo, senza cambiare nome
        catalogo.rinomina(db, sfere.per_codice(db, "Tempus").voce, "Chronos")  # il nome non conta
        db.commit()
    assert fattore("Vis") == [{"tipo": "sfera_pura", "label": "Sfera pura (Vis)", "v": 2}]
    assert fattore("Tempus") == [{"tipo": "sfera_pura", "label": "Sfera pura (Tempus)", "v": 2}] and fattore("Spatium") == []
    sp = meta(client, master)["spheres"]
    assert {s["key"] for s in sp if s.get("pure")} == {"Vis", "Tempus"}


def test_archived_sphere_and_god_are_no_longer_offered(client, master):
    with SessionLocal() as db:
        catalogo.archivia(db, sfere.per_codice(db, "Terra").voce)
        catalogo.archivia(db, dei.per_chiave(db, "ferrum").voce)
        db.commit()
        tipi = status.tipi_danno(db)  # non si propone più come tipo di danno, ma chi lo usa lo trova ancora
        assert "Terra" not in TD.scelte(tipi) and TD.risolvi(tipi, "Terra") is not None
        # chi ha già un incantesimo di quella sfera lo conserva: la definizione resta raggiungibile
        assert rules.sphere_of(sfere.definizioni(db), "Terra")["archiviata"] is True
    m = meta(client, master)
    assert "Terra" not in [s["key"] for s in m["spheres"]] and "Terra" not in m["sphere_meta"]
    assert "ferrum" not in [g["key"] for g in m["gods"]] and len(m["gods"]) == 7
    assert preview(client, master, "spells", sfere_di("Terra"))["steps"][2] == "Sfera sconosciuta."
    assert preview(client, master, "miracles", {**MIRACLE, "god": "ferrum"})["steps"][0] == "Scegli la divinità che concede il miracolo."


def test_a_new_god_works_in_the_wizard_and_is_found_by_key_and_by_name(client, master):
    kid = kelvin_id(client, master)
    assert preview(client, master, "miracles", {**MIRACLE, "god": "aurora"})["first_bad"] == 0
    with SessionLocal() as db:
        dei.crea(db, "aurora", "Aurora", dominio="Alba", epiteto="La Prima Luce", tono="Mite", ambito="L'alba e gli inizi",
                 voti=["Salutare il sole"], affini=["castigo"])
        db.commit()
    m = meta(client, master)
    assert m["gods"][-1] == {"key": "aurora", "name": "Aurora", "domain": "Alba", "domain_root": "Luce", "epithet": "La Prima Luce",
                             "sphere": "L'alba e gli inizi", "tone": "Mite", "affine": ["castigo"], "vows": ["Salutare il sole"]}
    bozza = {**MIRACLE, "god": "aurora", "vows": ["Salutare il sole", "Un voto che non è suo"], "customVows": ""}
    pv = preview(client, master, "miracles", bozza)
    c = pv["computed"]
    # castigo è fra le nature del dio; i voti validi sono solo i suoi. Nessun favore richiesto (D16)
    assert pv["first_bad"] == -1 and c["affine"] is True and "sugg_favor_name" not in c and c["vows"] == ["Salutare il sole"]
    assert preview(client, master, "miracles", {**bozza, "nature": "guarigione"})["computed"]["affine"] is False
    # salvato nella libreria, il miracolo tiene il nome del dio: l'assegnazione lo ritrova per nome
    r = save(client, master, "miracles", bozza)
    assert r.status_code == 201 and r.json()["entry"]["data"]["god"] == "Aurora" and r.json()["entry"]["data"]["domain"] == "Alba"
    eid = r.json()["entry"]["id"]
    pv = client.get(f"/api/forge/entries/{eid}/assign-preview", params={"char_id": kid}, headers=master).json()
    # nessun requisito per assegnarlo (D16): né il favore del dio né la classe
    assert pv["error"] == "" and pv["issues"] == []
    # il favore è la reputazione verso il dio (D333, per id) e non entra in nessun calcolo
    aurora = next(g["id"] for g in client.get("/api/catalogo/magia", headers=master).json()["dei"] if g["nome"] == "Aurora")
    assert client.post(f"/api/reputazione/pg/{kid}", json={"bersaglio": {"tipo": "dio", "id": aurora}, "valore": -3},
                       headers=master).status_code == 200
    pv = client.get(f"/api/forge/entries/{eid}/assign-preview", params={"char_id": kid}, headers=master).json()
    assert pv["error"] == "" and pv["issues"] == []
    c = preview(client, master, "miracles", {**bozza, "charId": kid, "assign": True})["computed"]
    assert "char_favor" not in c and c["power"]["valore"] == 50 and c["issues"] == []


def test_player_wizard_uses_the_catalog_too(client, p1, master):
    m = client.get("/api/tickets/incanti/meta", headers=p1).json()
    assert m["spheres"] == sfere.SEED_SFERE and senza_radice(m["gods"]) == dei.SEED_DEI
    kid = kelvin_id(client, master)
    r = client.post("/api/tickets/incanti/preview", json={"kind": "spells", "draft": sfere_di("Tempus", "Ignis", charId=kid)}, headers=p1)
    assert r.status_code == 200, r.text
    c = r.json()["computed"]
    assert c["worst"]["level"] == "D" and {"tipo": "sfera_pura", "label": "Sfera pura (Tempus)", "v": 2} in c["backlash"]["fattori"]
    r = client.post("/api/tickets/incanti/preview", json={"kind": "miracles", "draft": {**MIRACLE, "god": "luxor", "charId": kid}}, headers=p1)
    assert r.status_code == 200 and r.json()["steps"][0] == "" and r.json()["computed"]["affine"] is True


def test_forge_functions_need_the_catalog_in_the_context():
    """Senza le definizioni nel contesto nessuna sfera e nessun dio sono noti: non c'è un elenco di riserva."""
    assert forge.spell_check(sfere_di("Vis"), {})[1] == "Sfera sconosciuta."
    assert forge.spell_check(sfere_di("Vis"), {"sfere": sfere_seed()})[1] == ""
    assert forge.miracle_check({**MIRACLE, "god": "luxor"}, {})[0] != ""
    assert forge.miracle_check({**MIRACLE, "god": "luxor"}, {"dei": dei_seed()})[0] == ""
