"""Passo 6a della migrazione a entità: gli status come voci del catalogo
(docs/migrazione/SCHEMA.md §3.6; D4, D12, D13).

La revisione 0008 su un DB di prima di Alembic, su uno alla 0007 e su uno vuoto; i valori di partenza uguali
all'elenco che stava in status_catalog.py; il servizio app/status.py (derivazione con una sola funzione che risale
i genitori, nomi → id in un punto solo, regole di combinazione); il motore che legge flag e categoria e mai i nomi;
la richiesta di decisione `combinazione_status`; niente status liberi (D4)."""
import logging
import random

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, delete, func, inspect, select, update
from sqlalchemy.exc import IntegrityError

from app import catalogo, config, decisioni, engine as E, mech as MECH, status, tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Modificatore, Sfera, Status, StatusCombinazione, Ticket, Voce, VoceFlag
from conftest import STATUS_AGGIUNTI, STATUS_PASSO9, chiave, pre_alembic, senza_passo9_status, status_per_nome, status_seed
from migrations.runner import _config, prepara, verifica
from test_scontri import give, start

TABELLE = ("status", "status_combinazione")
T = "/api/tickets"

# I modificatori com'erano in status_catalog.MODIFIERS prima del passo 6: chiave → testo mostrato dall'editor.
MODIFICATORI_DI_PRIMA = {
    "salta_turno": "Salta il turno",
    "si_rompe_colpito": "Finisce quando subisce danno",
    "si_rompe_agisce": "Finisce quando agisce",
    "immobilizzato": "Non può muoversi né schivare",
    "silenzio": "Non può lanciare incantesimi o miracoli",
    "disarmo": "Non può attaccare con le armi",
    "provocazione": "Deve bersagliare chi lo ha provocato",
    "charme": "Attacca i propri alleati",
    "confuso": "Sceglie bersagli a caso",
    "non_bersagliabile": "Non può essere scelto come bersaglio",
    "invulnerabile": "Non subisce danni",
    "marchio": "Subisce +valore% danni",
    "vulnerabilita": "Subisce +valore% danni del tipo indicato",
    "resistenza": "Subisce −valore% danni del tipo indicato",
    "anti_cura": "Cure ricevute −valore%",
    "danno_bonus": "Infligge +valore% danni",
    "furto_vita": "Si cura del valore% del danno inflitto",
    "riflesso": "Restituisce il valore% del danno subito",
    "scudo": "Assorbe danni fino a valore",
    "salvavita": "Resta a 1 HP invece di morire (una volta)",
    "legame": "Il valore% del danno subito passa a chi ha creato il legame",
    "azioni_extra": "+valore azioni principali per turno",
    "reazioni_extra": "+valore reazioni per turno",
    "lanci_doppi": "Può lanciare due incantesimi con una sola azione",
    "stat_mod": "Statistica modificata di valore%",
    "non_ostile": "Non attacca per primo",
    "rivelato": "Non può diventare invisibile",
    "tick_danno": "Subisce valore danni (× stack) a inizio turno",
    "tick_cura": "Recupera valore HP (× stack) a inizio turno",
}
# Dal passo 7d (D27): il Master può aumentare o diminuire la potenza dei miracoli di chi porta lo status.
# Il passo 7d aveva aggiunto «potenza_miracoli»; dal passo 8 non è più un flag: è una riga di `modificatore` sulla
# potenza (tests/test_passo8.py). L'elenco torna quello di prima.
MODIFICATORI_DI_OGGI = dict(MODIFICATORI_DI_PRIMA)


def revisione(quale="0008"):
    return ScriptDirectory.from_config(_config()).get_revision(quale).module


def meta_status(client, master):
    r = client.get("/api/forge/meta", headers=master)
    assert r.status_code == 200, r.text
    return status_per_nome(r.json()["mech"]["status"])  # D356: il vocabolario è per id; qui si confronta per nome


def conta(c, tabelle=TABELLE + ("voce", "voce_alias", "voce_flag")):
    return [c.scalar(select(func.count()).select_from(Table(t, MetaData(), autoload_with=c))) for t in tabelle]


def sid(nome: str) -> int:
    with SessionLocal() as db:
        i = status.id_di(db, nome)
    assert i is not None, nome
    return i


def senza_id(tab: dict) -> dict:
    """La tabella del motore confrontabile fra due cataloghi: gli id diventano nomi."""
    nome = {d["id"]: d["nome"] for d in tab["def"].values()}
    n = lambda i: nome.get(i)  # noqa: E731
    tipi = tab["tipi_danno"]  # i tipi di danno sono riferimenti per id (D41): qui diventano i loro nomi
    # le righe di `modificatore` (passo 8) portano id del database: si provano a parte, in tests/test_passo8.py
    return {"def": {d["nome"]: {**{k: v for k, v in d.items() if k not in ("id", "modificatori")}, "diventa_id": n(d["diventa_id"]),
                                "catena": [n(i) for i in d["catena"]], "genitori": [n(i) for i in d["genitori"]],
                                "tipo": TD.nome(tipi, d["tipo"])}
                    for d in tab["def"].values()},
            "nomi": {k: n(v) for k, v in tab["nomi"].items()}, "base": {k: n(v) for k, v in tab["base"].items()},
            "regole": tab["regole"],
            "tipi_danno": [(t["nome"], t["origine"], [TD.nome(tipi, r) for r in t["catena"]]) for t in tipi["tipi"].values()]}


def senza_ramo_maledizione(t: dict) -> dict:
    """Una tabella di `senza_id` senza ciò che semina la revisione 0073 (D340, D341): il ramo delle maledizioni e il
    Maleficium fra i tipi di danno. Non sono fra gli status di partenza del motore (`conftest.status_seed`)."""
    return {**t, "def": {k: d for k, d in t["def"].items() if k not in STATUS_AGGIUNTI},
            "nomi": {k: v for k, v in t["nomi"].items() if v not in STATUS_AGGIUNTI},
            "tipi_danno": [x for x in t["tipi_danno"] if x[0] != "Maleficium"]}


def come_prima(elenco: dict) -> dict:
    """L'elenco di prima nella forma che l'editor riceve ora: l'unica differenza è che `mod` c'è sempre (anche vuoto)."""
    return {k: {**d, "mod": d.get("mod", {})} for k, d in elenco.items()}


def applica(nome_status, **kw):
    """Meccanica di un'abilità che applica uno status a un nemico, senza tiro per colpire."""
    return M(EFF("status_applica", status=nome_status, **kw), mp=0, tiro_colpire=False)


def stato(db, *extra_abilita):
    """Uno scontro del motore (senza API) con il catalogo vero: Eric e un lupo."""
    eric = E.combatant("p1", "Eric", "alleati", 2000, mp=5000, sp=500, arma=[50, 50],
                       stat_vals={"precisione": 100, "evasione": 0, "critico": 0, "moltMag": 1, "iniziativa": 50},
                       abilita=[{"nome": n, "grado": 1, "efficacia": 1, "mech": MECH.dump(MECH.parse(m)[0])}
                                for n, m in extra_abilita], rif="pg:1")
    lupo = E.combatant("n1", "Lupo", "nemici", 1000, arma=[30, 30],
                       stat_vals={"precisione": 100, "evasione": 0, "critico": 0, "iniziativa": 30})
    s = E.new_state([eric, lupo], status=status.per_scontro(db))
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
    return s


def usa(s, nome, bersagli=("n1",)):
    return E.act(s, {"attore": "p1", "abilita": nome, "bersagli": list(bersagli), "forza": True}, random.Random(3))


def ctx(s):
    return E.Ctx(s, None, random.Random(1))


def nomi(c):
    return [x["nome"] for x in c["status"]]


# ---------------------------------------------------------------- revisione 0008

def controlla_catalogo(db):
    # lo status «All In» del passo 9 (revisione 0018) si prova in tests/test_passo9.py
    tutti = [s for s in db.scalars(select(Status).order_by(Status.voce_id)) if s.voce.nome not in STATUS_PASSO9 + STATUS_AGGIUNTI]
    rev = revisione()
    r11 = revisione("0011")  # passo 6c-2: tre status in più, durate suggerite, quattro flag
    assert [s.voce.nome for s in tutti] == list(rev.STATUS) + list(r11.NUOVI) and len(tutti) == 38
    assert all(s.voce.tipo == "status" and s.voce.stato == "definita" and s.parent_id is None for s in tutti)
    assert not hasattr(Status, "mech")  # revisione 0033: la colonna `status.mech` non c'è più
    assert [s.voce.nome for s in tutti if not s.dispellabile] == ["Debolezza post-mortem", "Slancio di rinascita"]
    assert {s.voce.nome: s.durata_suggerita_s for s in tutti if s.durata_suggerita_s is not None} == r11.DURATE
    assert [s.voce.nome for s in tutti if s.durata_suggerita_s is None] == ["Neutrale", "Salvavita", "Forma"]
    per = {s.voce.nome: s for s in tutti}
    # il tipo di danno è un riferimento (D41): Veleno a se stesso, Bruciatura alla sfera Ignis, Sanguinamento e Spine
    # sono fisici
    assert (per["Veleno"].polarita, per["Veleno"].stack_max) == ("cattivo", 10)
    ignis = db.scalar(select(Sfera.voce_id).where(Sfera.codice == "Ignis"))
    assert [(s.voce.nome, s.tipo_danno_sistema, s.tipo_danno_voce_id) for s in tutti
            if s.tipo_danno_sistema is not None or s.tipo_danno_voce_id is not None] == [
        ("Veleno", None, per["Veleno"].voce_id), ("Bruciatura", None, ignis), ("Sanguinamento", "fisico", None),
        ("Spine", "fisico", None)]  # D128: il tipo di partenza del danno riflesso (revisione 0044)
    assert per["Veleno"].voce.descrizione == "Danno a inizio turno per ogni stack."
    assert (per["Gelo"].soglia, per["Gelo"].diventa_id) == (3, per["Congelato"].voce_id)
    assert [s.voce.nome for s in tutti if s.soglia is not None] == ["Gelo"]
    assert [s.voce.nome for s in tutti if s.unibile is not None] == ["Forma"] and per["Forma"].unibile is False
    flags = catalogo.flag_di(db, [s.voce_id for s in tutti])
    assert flags[per["Invisibile"].voce_id] == ["invisibilita", "non_bersagliabile", "si_rompe_agisce"]
    assert flags[per["Indebolito"].voce_id] == ["danno_bonus", "valore_negativo"]
    assert flags[per["Sonno"].voce_id] == ["salta_turno", "si_rompe_colpito"]
    assert per["Gelo"].voce_id not in flags and per["Forma"].voce_id not in flags and per["Bagnato"].voce_id not in flags
    assert flags[per["Legame"].voce_id] == ["legame", "termina_con_scontro"]
    assert flags[per["Provocato"].voce_id] == ["provocazione", "termina_con_scontro"]
    assert flags[per["Debolezza post-mortem"].voce_id] == ["malus_morte", "persiste_alla_morte"]
    assert flags[per["Slancio di rinascita"].voce_id] == ["bonus_morte", "persiste_alla_morte"]
    assert (per["Bagnato"].polarita, per["Bagnato"].voce.descrizione[:8]) == ("cattivo", "Fradicio")
    # ogni modificatore di prima è un flag del catalogo chiuso, con lo stesso testo
    assert {f: catalogo.FLAGS[f] for f in status.MODIFICATORI} == MODIFICATORI_DI_OGGI
    assert db.scalar(select(func.count()).select_from(StatusCombinazione)) == 0  # le regole le crea il Master (D12)


def test_revision_seeds_statuses_on_a_pre_alembic_db(client, master):
    prima = meta_status(client, master)
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    assert not set(TABELLE + ("voce",)) & set(inspect(engine).get_table_names())
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and verifica(engine) == []
    with SessionLocal() as db:
        controlla_catalogo(db)
    assert meta_status(client, master) == prima


def test_revision_on_a_0007_db_reuses_entries_and_is_idempotent(client, master):
    prima = meta_status(client, master)
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0007")
    assert not set(TABELLE) & set(inspect(engine).get_table_names())
    voce = Table("voce", MetaData(), autoload_with=engine)
    with engine.connect() as c:  # tornando indietro le voci restano: non si cancellano mai
        voci = c.execute(select(voce.c.id, voce.c.nome).where(voce.c.tipo == "status").order_by(voce.c.id)).all()
    assert len([v for v in voci if v.nome not in STATUS_PASSO9]) == 38  # più «All In» del passo 9
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0007" and verifica(engine) == []
    with engine.connect() as c:  # le stesse voci, riusate (più la «Sfortuna», che la 0039 toglie scendendo e ricrea)
        dopo = c.execute(select(voce.c.id, voce.c.nome).where(voce.c.tipo == "status").order_by(voce.c.id)).all()
        # (D341: e il ramo delle maledizioni, che la 0073 toglie scendendo e rifà salendo dalla scheda di Kelvin)
        assert [v for v in dopo if v.nome not in ("Sfortuna", *STATUS_AGGIUNTI)] == voci
        assert len(dopo) == len(voci) + 1 + len(STATUS_AGGIUNTI)
    with SessionLocal() as db:
        controlla_catalogo(db)
    assert meta_status(client, master) == prima
    # ciò che il Master ha cambiato non viene riscritto, e rieseguire la trasformazione non aggiunge nulla
    with SessionLocal() as db:
        veleno = db.get(Status, status.id_di(db, "Veleno"))
        veleno.stack_max = 7
        catalogo.togli_flag(db, veleno.voce, "tick_danno")
        db.commit()
    with engine.begin() as c:
        conti = conta(c)
        assert revisione().trasforma(c) == {"status": 0, "flag": 0}
        assert conta(c) == conti
    m = meta_status(client, master)["status"]["Veleno"]
    assert m["stack_max"] == 7 and m["mod"] == {}


def test_revision_on_an_empty_db_seeds_the_catalog(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url)
    eng = create_engine(url)
    with eng.connect() as c:
        # più «All In», che la 0018 scrive (passo 9), e «Maledizione», che la 0073 semina (D341), e «Legame permanente», che la 0074 semina (D344)
        assert conta(c, TABELLE) == [38 + len(STATUS_PASSO9) + 2, 0]
        st, v = Table("status", MetaData(), autoload_with=c), Table("voce", MetaData(), autoload_with=c)
        assert c.execute(select(v.c.nome, st.c.polarita).join(st, st.c.voce_id == v.c.id).order_by(v.c.id)).first() \
            == ("Veleno", "cattivo")
    assert verifica(eng) == []
    eng.dispose()


@pytest.mark.usefixtures("senza_maledizioni")  # svuota il catalogo degli status: nessuna istanza addosso
def test_seed_of_dev_db_equals_the_revision_and_the_old_constants(client, master):
    """Il seed dell'app (DB di sviluppo e di test) e la revisione scrivono lo stesso catalogo, ed è l'elenco di prima."""
    rev, r11 = revisione(), revisione("0011")
    # i 35 di sempre, nello stesso ordine, poi i tre del passo 6c-2 (0011)
    assert list(status.SEED_STATUS) == list(rev.STATUS) + list(r11.NUOVI)
    assert {k: status.SEED_STATUS[k] for k in rev.STATUS} == rev.STATUS
    # D122: la categoria di «Forma» è diventata «unibile» = no (revisione 0042)
    assert {k: status.SEED_AGGIUNTE[k] for k in rev.AGGIUNTE if k != "Forma"} == \
        {k: v for k, v in rev.AGGIUNTE.items() if k != "Forma"}
    assert rev.AGGIUNTE["Forma"] == {"categoria": "forma"} and status.SEED_AGGIUNTE["Forma"] == {"unibile": False}
    assert status.SEED_DURATE == r11.DURATE
    for nome, (polarita, descrizione, stack_max, dispellabile, flags) in r11.NUOVI.items():
        d = status.SEED_STATUS[nome]
        if "malus_morte" in flags:  # D57 (revisione 0012): il malus della morte non ha più il limite di uno stack
            stack_max = None
        assert (d["polarita"], d["desc"], d.get("stack_max"), d.get("dispellabile", True)) == (polarita, descrizione, stack_max, dispellabile)
        assert tuple(status.SEED_AGGIUNTE.get(nome, {}).get("flags", ())) == flags
    assert {k: tuple(status.SEED_AGGIUNTE[k]["flags"]) for k in r11.FLAG} == r11.FLAG
    with SessionLocal() as db:
        dalla_revisione = status.per_scontro(db)
        # «All In» (passo 9) non è fra gli status di partenza del motore: lo scrive la 0018 o il seed dei titoli
        assert senza_ramo_maledizione(senza_passo9_status(senza_id(dalla_revisione))) == senza_id(status_seed())  # ciò che i test del motore usano senza database
        # svuotato il catalogo, il seed dell'app ricrea le stesse definizioni
        ids = list(db.scalars(select(Status.voce_id)))
        db.execute(delete(Modificatore).where(Modificatore.voce_id.in_(ids)))  # passo 8: le righe dei due status della morte
        db.execute(update(Status).values(diventa_id=None))
        db.execute(delete(Status))
        db.execute(delete(VoceFlag).where(VoceFlag.voce_id.in_(ids)))
        db.execute(delete(Voce).where(Voce.id.in_(ids)))
        db.expire_all()
        status.assicura_seed(db)
        # (il ramo delle maledizioni non è fra gli status di partenza: lo semina app/maledizioni.py)
        assert senza_ramo_maledizione(senza_id(status.per_scontro(db))) == senza_ramo_maledizione(
            senza_passo9_status(senza_id(dalla_revisione)))
        db.rollback()
    # l'editor delle meccaniche riceve ciò che riceveva: stessi status, stessi campi, stesso ordine
    m = meta_status(client, master)
    for k in STATUS_PASSO9 + STATUS_AGGIUNTI:  # passo 9: si prova in tests/test_passo9.py; D341: test_d340_d343.py
        m["status"].pop(k)
    nuovi = {k: m["status"].pop(k) for k in r11.NUOVI}  # i tre del passo 6c-2, in coda: senza modificatori
    assert nuovi == {"Bagnato": {"polarita": "cattivo", "mod": {}, "desc": r11.NUOVI["Bagnato"][1]},
                     "Debolezza post-mortem": {"polarita": "cattivo", "mod": {}, "desc": "−10% a tutte le statistiche."},
                     "Slancio di rinascita": {"polarita": "buono", "stack_max": 1, "mod": {}, "desc": "+50% EXP."}}
    # D128 (revisione 0044): «Spine» ha ora il tipo di partenza del danno riflesso
    assert m["status"]["Spine"].pop("tipo") == status.SEED_AGGIUNTE["Spine"]["tipo"]
    assert m == {"status": come_prima(rev.STATUS), "modifiers": MODIFICATORI_DI_OGGI}
    assert list(m["status"]) == list(rev.STATUS) and list(m["modifiers"]) == list(MODIFICATORI_DI_OGGI)
    assert list(m["status"]["Veleno"]) == ["polarita", "stack_max", "mod", "tipo", "desc"]
    assert list(m["status"]["Gelo"]) == ["polarita", "stack_max", "soglia", "diventa", "mod", "desc"]
    assert list(m["status"]["Indebolito"]) == ["polarita", "mod", "negativo", "desc"]
    assert list(m["status"]["Invisibile"]["mod"]) == ["non_bersagliabile", "si_rompe_agisce"]  # niente flag interni


# ---------------------------------------------------------------- servizio: derivazione, nomi, regole

def test_derived_status_inherits_through_the_whole_chain(client):
    with SessionLocal() as db:
        veleno = status.id_di(db, "Veleno")
        forte = status.crea(db, "Veleno forte", parent_id=veleno, flags=["anti_cura"], descrizione="Più tenace.")
        letale = status.crea(db, "Veleno letale", parent_id=forte.voce_id, stack_max=20, flags=["marchio"])
        db.commit()
        defs = {d["nome"]: d for d in status.definizioni(db)}
        f, l = defs["Veleno forte"], defs["Veleno letale"]
        assert f["flags"] == ["anti_cura", "tick_danno"] and f["flags_propri"] == ["anti_cura"]
        assert l["flags"] == ["anti_cura", "marchio", "tick_danno"] and l["flags_propri"] == ["marchio"]
        assert l["catena"] == [letale.voce_id, forte.voce_id, veleno]
        # i campi lasciati vuoti sono quelli del genitore; polarità e «dissolvibile» nascono uguali
        assert (f["stack_max"], f["tipo_danno"], f["polarita"], f["dispellabile"]) == (10, TD.rif_voce(veleno), "cattivo", True)
        assert (l["stack_max"], l["tipo_danno"]) == (20, TD.rif_voce(veleno))  # il danno di un derivato è quello del genitore
        # una sola domanda per i flag, che risale la catena (anche da app/catalogo.py)
        assert status.ha_flag(db, letale.voce_id, "tick_danno") and catalogo.ha_flag(db, letale.voce_id, "tick_danno")
        assert catalogo.ha_flag(db, letale.voce_id, "anti_cura") and not catalogo.ha_flag(db, forte.voce_id, "marchio")
        assert not status.ha_flag(db, veleno, "anti_cura")  # il genitore non eredita dai figli
        assert status.deriva_da(db, letale.voce_id, veleno) and status.deriva_da(db, veleno, veleno)
        assert not status.deriva_da(db, veleno, letale.voce_id)
        with pytest.raises(status.StatusNonValido, match="Flag sconosciuto"):
            status.ha_flag(db, veleno, "volare")
        # la catena si risale con una sola funzione, che non gira in tondo nemmeno se i dati fossero rotti
        assert status.catena_di({1: 2, 2: 3, 3: None}, 1) == [1, 2, 3]
        assert status.catena_di({1: 2, 2: 1}, 1) == [1, 2] and status.catena_di({1: None}, 9) == []
        # per il motore un derivato è anche il suo genitore
        s = stato(db)
        lupo = s["combattenti"]["n1"]
        st = E.add_status(ctx(s), s["combattenti"]["p1"], lupo, "Veleno letale", valore=10)
        assert st["status_id"] == letale.voce_id and st["mod"] == {"anti_cura": True, "marchio": True, "tick_danno": True}
        assert st["stat"] == TD.rif_voce(veleno)  # il danno di «Veleno letale» è danno da Veleno, per riferimento (D41)
        assert E.portati(s, lupo, "Veleno") == [st] and E.portati(s, lupo, veleno) == [st]
        assert E.portati(s, lupo, "Veleno forte") == [st] and not E.portati(s, lupo, "Bruciatura")
        cond = MECH.Condizione(soggetto="bersaglio", test="ha_status", status="Veleno")
        assert E.cond_ok(ctx(s), cond, s["combattenti"]["p1"], lupo, None)
        # ma un Veleno non è un Veleno letale
        base = E.add_status(ctx(s), s["combattenti"]["p1"], s["combattenti"]["p1"], "Veleno", valore=1)
        assert E.portati(s, s["combattenti"]["p1"], "Veleno letale") == [] and base["mod"] == {"tick_danno": True}
        assert E.togli(s, lupo, "Veleno") == [st] and lupo["status"] == []  # togliere il Veleno toglie anche i derivati


def test_names_become_ids_in_one_place(client):
    with SessionLocal() as db:
        tab = status.per_scontro(db)
        veleno = status.risolvi(tab, "Veleno")
        assert isinstance(veleno, int) and db.get(Status, veleno).voce.nome == "Veleno"
        # come ogni voce del catalogo: senza maiuscole, accenti, spazi doppi
        assert status.risolvi(tab, "veleno") == status.risolvi(tab, "  VELENO ") == veleno
        assert status.risolvi(tab, "ferita  grave") == status.risolvi(tab, "Ferita grave") is not None
        assert status.risolvi(tab, veleno) == veleno  # un id resta se stesso
        for no in ("Unto", "", None, True, 999999, "Forma: Lupo"):
            assert status.risolvi(tab, no) is None
        # un alias trova lo status, ma non copre mai il nome di un altro
        catalogo.aggiungi_alias(db, db.get(Status, veleno).voce, "Tossina")
        db.flush()
        tab = status.per_scontro(db)
        assert status.risolvi(tab, "tossina") == veleno and status.id_di(db, "Tossina") == veleno
        assert status.risolvi(tab, "Gelo") != veleno
        db.rollback()


def test_service_validates_and_database_enforces_the_shape(client):
    with SessionLocal() as db:
        a, b, c = (status.id_di(db, n) for n in ("Gelo", "Bruciatura", "Stordito"))
        with pytest.raises(status.StatusNonValido, match="polarità"):
            status.crea(db, "Unto", polarita="strano")
        assert status.crea(db, "Unto").polarita == "neutro"  # D466: senza polarità né genitore
        db.rollback()
        with pytest.raises(status.StatusNonValido, match="Esiste già"):
            status.crea(db, "veleno", polarita="cattivo")
        with pytest.raises(status.StatusNonValido, match="non è un flag degli status"):
            status.crea(db, "Unto", polarita="cattivo", flags=["sfera_pura"])
        with pytest.raises(status.StatusNonValido, match="Genitore"):
            status.crea(db, "Unto", parent_id=999999)
        with pytest.raises(status.StatusNonValido, match="soglia"):
            status.crea(db, "Unto", polarita="cattivo", diventa_id=a)
        with pytest.raises(status.StatusNonValido, match="intero"):
            status.crea(db, "Unto", polarita="cattivo", stack_max=0)
        bagnato = status.crea(db, "Unto", polarita="cattivo", descrizione="Fradicio.", durata_suggerita_s=18)
        assert bagnato.voce.stato == "definita" and bagnato.dispellabile is True
        # regole: l'ordine non conta, niente doppioni, due status diversi, tutti del catalogo
        r = status.crea_regola(db, max(a, bagnato.voce_id), min(a, bagnato.voce_id), c)
        assert (r.status_a_id, r.status_b_id) == (min(a, bagnato.voce_id), max(a, bagnato.voce_id))
        with pytest.raises(status.StatusNonValido, match="esiste già"):
            status.crea_regola(db, a, bagnato.voce_id, c)
        status.crea_regola(db, a, bagnato.voce_id, b)  # stessi due status, altro risultato: un'alternativa in più
        with pytest.raises(status.StatusNonValido, match="due status diversi"):
            status.crea_regola(db, a, a, c)
        with pytest.raises(status.StatusNonValido, match="Risultato"):
            status.crea_regola(db, a, b, 999999)
        assert len(status.regole(db)) == 2 and status.elimina_regola(db, r.id) and not status.elimina_regola(db, r.id)
        db.commit()
    for riga in (StatusCombinazione(status_a_id=b, status_b_id=a, risultato_id=c) if a < b else
                 StatusCombinazione(status_a_id=a, status_b_id=b, risultato_id=c),
                 StatusCombinazione(status_a_id=a, status_b_id=a, risultato_id=c)):
        with SessionLocal() as db, pytest.raises(IntegrityError):  # il database stesso impone a < b
            db.add(riga)
            db.commit()
    with SessionLocal() as db, pytest.raises(IntegrityError):
        v = catalogo.crea(db, "status", "Storto")
        db.add(Status(voce_id=v.id, polarita="strano"))
        db.commit()
    with SessionLocal() as db, pytest.raises(IntegrityError):
        v = catalogo.crea(db, "status", "Storto")
        db.add(Status(voce_id=v.id, polarita="buono", diventa_id=a))  # trasformarsi senza soglia
        db.commit()


# ---------------------------------------------------------------- motore: flag e categoria, mai nomi

def test_threshold_transformation_is_still_automatic(client):
    with SessionLocal() as db:
        s = stato(db, ("Gelata", applica("Gelo", turni=3)))
        lupo = s["combattenti"]["n1"]
        gelo, congelato = status.id_di(db, "Gelo"), status.id_di(db, "Congelato")
    usa(s, "Gelata")
    usa(s, "Gelata")
    assert [(x["nome"], x["stack"], x["turni"], x["status_id"]) for x in lupo["status"]] == [("Gelo", 2, 3, gelo)]
    usa(s, "Gelata")  # al terzo stack Gelo sparisce e diventa Congelato per un turno, senza chiedere a nessuno
    assert [(x["nome"], x["stack"], x["turni"], x["status_id"]) for x in lupo["status"]] == [("Congelato", 1, 1, congelato)]
    assert lupo["status"][0]["mod"] == {"salta_turno": True} and "combinazioni" not in s
    assert any("3 stack di Gelo → Congelato" in r["t"] for r in s["registro"])


def test_engine_reads_flags_and_category_never_names(client):
    """Rinominati tutti gli status che il motore riconosceva dal nome, tutto funziona come prima."""
    with SessionLocal() as db:
        for vecchio, nuovo in (("Invisibile", "Occultato"), ("Rivelato", "Scoperto"), ("Scudo", "Barriera"),
                               ("Salvavita", "Ultimo respiro"), ("Legame", "Patto"), ("Spine", "Rovi"),
                               ("Forma", "Aspetto"), ("Modifica", "Alterazione")):
            catalogo.rinomina(db, db.get(Status, status.id_di(db, vecchio)).voce, nuovo)
        # D122: una forma è uno status derivato da «Forma» (qui «Aspetto»), applicato per id
        for forma in ("Forma del lupo", "Forma dell'orso"):
            status.crea(db, forma, parent_id=status.id_di(db, "Aspetto"))
        db.commit()
        s = stato(db,
                  ("Sparisci", M(EFF("status_applica", lato="se", status="Occultato", turni=3), mp=0)),
                  ("Svela", M(EFF("rivela", turni=2), mp=0, tiro_colpire=False)),
                  ("Scherma", M(EFF("scudo", F("fissa", min=100), lato="se", turni=2), mp=0)),
                  ("Ancora", M(EFF("salvavita", lato="se"), mp=0)),
                  ("Rovo", M(EFF("riflesso", lato="se", pct=30, turni=3), mp=0)),
                  ("Lupo", M(EFF("status_applica", lato="se", status="Forma del lupo", turni=5), mp=0)),
                  ("Orso", M(EFF("status_applica", lato="se", status="Forma dell'orso", turni=5), mp=0)),
                  ("Fiacca", M(EFF("stat_mod", stat="precisione", valore=-20, turni=2), mp=0, tiro_colpire=False)))
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    # scudo, salvavita, riflesso: lo status di base si trova dal flag
    for ab in ("Scherma", "Ancora", "Rovo"):
        usa(s, ab, ["p1"])
    assert nomi(eric) == ["Barriera", "Ultimo respiro", "Rovi"]
    assert [list(x["mod"]) for x in eric["status"]] == [["scudo"], ["salvavita"], ["riflesso"]]
    # una forma toglie quella di prima: lo dice il ramo da cui discendono («unibile» = no, D122), non un nome
    usa(s, "Lupo", ["p1"])
    usa(s, "Orso", ["p1"])
    assert nomi(eric)[3:] == ["Forma dell'orso"] and eric["status"][3]["polarita"] == "buono"
    assert E.portati(s, eric, "Aspetto") and E.portati(s, eric, "Forma dell'orso") \
        and not E.portati(s, eric, "Forma del lupo")
    # la modifica di una statistica: etichetta con la statistica, polarità decisa dal segno
    usa(s, "Fiacca")
    assert [(x["nome"], x["polarita"], x["stat"], x["mod"]) for x in lupo["status"]] \
        == [("Alterazione: precisione", "cattivo", "precisione", {"stat_mod": True})]
    # chi è rivelato non diventa invisibile: lo dicono due flag, non due nomi
    usa(s, "Svela", ["n1"])
    assert "Scoperto" in nomi(lupo)
    E.add_status(ctx(s), eric, eric, "Scoperto", turni=2)
    eric["status"] = [x for x in eric["status"] if x["nome"] == "Scoperto"]
    usa(s, "Sparisci", ["p1"])
    assert nomi(eric) == ["Scoperto"] and any("niente invisibilità" in r["t"] for r in s["registro"])
    eric["status"] = []
    usa(s, "Sparisci", ["p1"])
    assert nomi(eric) == ["Occultato"] and E.has(eric, "non_bersagliabile")
    # senza lo status di base il motore lo dice, invece di inventarne uno
    s["catalogo_status"]["base"].pop("scudo")
    with pytest.raises(E.EngineError, match="status di base"):
        usa(s, "Scherma", ["p1"])


def test_public_state_hides_the_catalog_and_instances_carry_the_id(client, master):
    tossina = give(client, master, 1, "Tossina", applica("Veleno", valore=5, turni=3))
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": tossina, "bersagli": ["n1"], "forza": True}, headers=master)
    assert r.status_code == 200, r.text
    st = r.json()["state"]
    usata = next(a for a in st["combattenti"]["p1"]["abilita"] if a["id"] == tossina)
    assert "catalogo_status" not in st and "combinazioni" not in st
    istanza = st["combattenti"]["n1"]["status"][0].pop("istanza")  # passo 6b: l'id della riga salvata sul portatore
    assert isinstance(istanza, int)
    assert st["combattenti"]["n1"]["status"] == [{
        "nome": "Veleno", "polarita": "cattivo", "stack": 1, "turni": 3, "valore": 5, "stat": "Veleno", "fonte": "p1",
        "mod": {"tick_danno": True}, "dispellabile": True, "negativo": False, "status_id": sid("Veleno"),
        # D55: lo status ricorda l'abilità da cui nasce, per id (l'istanza e la sua definizione), mai per nome
        "durata_s": 18, "abilita": {"istanza": usata["istanza_id"], "voce": usata["abilita_id"]},
        "durata": "3 turni"}]  # D503: la durata come la legge la plancia


# ---------------------------------------------------------------- D4: niente status liberi

def test_no_free_status_can_be_created_from_an_ability(client, master):
    """D4: non può esistere un «veleno» dentro un'abilità che non sia il Veleno del catalogo. Un nome che non è nel
    catalogo, in un'abilità già scritta su una scheda, resta un'etichetta senza meccanica e non diventa mai una voce;
    la Forgia, che è un editor, lo rifiuta: lì uno status si sceglie dal catalogo (scelta tecnica 300)."""
    with SessionLocal() as db:
        prima = db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo == "status"))
    unto = M(EFF("status_applica", status="Unto", turni=2, polarita="cattivo"), mp=0, tiro_colpire=False)
    # le abilità che si usano sono del catalogo (passo 7c): lì «veleno» è il Veleno, e «Unto» è rifiutato
    give(client, master, 1, "Morso", applica("veleno", valore=7, turni=2))
    r = client.post("/api/abilita", json={"tipo": "incantesimo", "nome": "Secchiata", "mech": unto}, headers=master)
    assert r.status_code == 422 and "«Unto» non è uno status del catalogo" in r.json()["detail"]
    spell = {"name": "Pioggia", "effect": "Bagna tutti.", "origin": "grimorio",
             "spheres": [{"s": "Aqua", "role": "forma", "trav": False}], "combo": False, "level": 1, "meta": [],
             "env": {"zone": "", "ley": 0, "anti": False}, "risk": {}, "cost": None, "cd": None, "charId": 1,
             "assign": True, "force": True, "mech": M(EFF("status_applica", status="Fradicio", turni=2), mp=0)}
    r = client.post("/api/forge/entries", json={"kind": "spells", "draft": spell}, headers=master)
    assert r.status_code == 422 and "«Fradicio» non è uno status del catalogo" in r.json()["detail"]
    r = client.post("/api/forge/preview", json={"kind": "spells", "draft": spell}, headers=master)
    assert any("«Fradicio» non è uno status del catalogo" in m for m in r.json()["steps"])
    spell["mech"] = M(EFF("status_applica", status="bagnato", turni=2), mp=0)  # scelto dal catalogo: passa
    assert client.post("/api/forge/entries", json={"kind": "spells", "draft": spell}, headers=master).status_code == 201
    sc = start(client, master)
    # «Secchiata» non è nata: un nome non indica nessuna abilità, e l'etichetta «Unto» non arriva addosso a nessuno
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": "Secchiata", "bersagli": ["n1"], "forza": True}, headers=master)
    assert r.status_code == 422
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": chiave(client, "p1", "Morso"), "bersagli": ["n1"], "forza": True}, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    [veleno] = sc["state"]["combattenti"]["n1"]["status"]
    # «veleno» è il Veleno del catalogo: stesso id, stesso nome, stessa meccanica
    assert (veleno["nome"], veleno["status_id"], veleno["mod"], veleno["stat"]) \
        == ("Veleno", sid("Veleno"), {"tick_danno": True}, "Veleno")
    with SessionLocal() as db:  # nessuna voce è nata: né da una scheda, né dalla Forgia, né dallo scontro
        assert db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo == "status")) == prima
        assert status.id_di(db, "Unto") is None and status.id_di(db, "Fradicio") is None
    assert set(meta_status(client, master)["status"]) == set(status.SEED_STATUS) | set(STATUS_PASSO9) | set(STATUS_AGGIUNTI)


def test_unknown_names_still_work_as_plain_labels(client):
    """Un nome di status che non è nel catalogo (il modello della Forgia con «Unto», o un nome qualsiasi) funziona
    come prima: l'etichetta si applica, si conta, si consuma e si controlla. Le «cariche» non sono più un esempio di
    etichetta: sono risorse del catalogo (D43, tests/test_passo6c1.py); pagare consumando gli stack di uno status
    resta (`costi.status`)."""
    with SessionLocal() as db:
        s = stato(db, ("Scarica", M(EFF("danno", F("fissa", min=10, tipo="puro")), mp=0, tiro_colpire=False,
                                    costi=[{"risorsa": "stack", "status": "Fradicio", "valore": 2}])))
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    with pytest.raises(E.EngineError, match="stack di Fradicio"):
        E.act(s, {"attore": "p1", "abilita": "Scarica", "bersagli": ["n1"]}, random.Random(3))
    c = E.add_status(ctx(s), eric, eric, "Fradicio", stack=3, polarita="buono")
    assert (c["status_id"], c["mod"], c["polarita"], c["stack"]) == (None, {}, "buono", 3)
    E.add_status(ctx(s), eric, eric, "Fradicio")
    assert [x["stack"] for x in eric["status"]] == [4]  # stessa etichetta: si accumula
    E.act(s, {"attore": "p1", "abilita": "Scarica", "bersagli": ["n1"]}, random.Random(3))
    assert eric["status"][0]["stack"] == 2 and lupo["hp"] == 990
    E.add_status(ctx(s), eric, lupo, "Unto")
    cond = MECH.Condizione(soggetto="bersaglio", test="ha_status", status="Unto")
    assert E.cond_ok(ctx(s), cond, eric, lupo, None) and not E.cond_ok(ctx(s), cond, eric, eric, None)
    assert "combinazioni" not in s  # un'etichetta non entra nelle regole di combinazione


# ---------------------------------------------------------------- combinazioni (D12) e decisione (D13)

def regola(client, master, a, b, risultato, atteso=201):
    r = client.post("/api/status/combinazioni", json={"status_a": a, "status_b": b, "risultato": risultato}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def azione(client, master, sc, abilita, bersaglio="n1"):
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": chiave(client, "p1", abilita), "bersagli": [bersaglio], "forza": True}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def decisioni_aperte(client, master):
    return [t for t in client.get(T, headers=master).json()["items"] if t.get("decisione_tipo") == "combinazione_status"
            and t["status"] in ("aperta", "in_esame")]


def scontro_con_combinazione(client, master, *altre_regole):
    """Regola Bruciatura + Gelo → Stordito; uno scontro in cui il lupo riceve prima Bruciatura e poi Gelo."""
    regola(client, master, "Bruciatura", "Gelo", "Stordito")
    for r in altre_regole:
        regola(client, master, *r)
    give(client, master, 1, "Fiammata", applica("Bruciatura", valore=5, turni=4))
    give(client, master, 1, "Gelata", applica("Gelo", turni=4))
    sc = start(client, master)
    sc = azione(client, master, sc, "Fiammata")
    assert decisioni_aperte(client, master) == []  # un solo status: nessuna combinazione
    return azione(client, master, sc, "Gelata")


def test_combination_rule_routes(client, master, p1):
    assert client.get("/api/status", headers=p1).status_code == 403
    assert client.post("/api/status/combinazioni", json={"status_a": 1, "status_b": 2, "risultato": 3},
                       headers=p1).status_code == 403
    cat = client.get("/api/status", headers=master).json()
    assert len(cat["status"]) == 38 + len(STATUS_PASSO9) + len(STATUS_AGGIUNTI) and cat["combinazioni"] == []  # più «All In» (passo 9)
    gelo = next(d for d in cat["status"] if d["nome"] == "Gelo")
    assert gelo["soglia"] == 3 and gelo["flags"] == [] and gelo["parent_id"] is None
    out = regola(client, master, "bruciatura", gelo["id"], "Stordito")  # per nome (come nelle meccaniche) o per id
    r = out["combinazioni"][0]
    assert {r["a_nome"], r["b_nome"]} == {"Bruciatura", "Gelo"} and r["risultato_nome"] == "Stordito" and r["a"] < r["b"]
    assert "esiste già" in regola(client, master, "Gelo", "Bruciatura", "Stordito", 422)["detail"]
    assert "non è uno status del catalogo" in regola(client, master, "Gelo", "Unto", "Stordito", 422)["detail"]
    assert "due status diversi" in regola(client, master, "Gelo", "gelo", "Stordito", 422)["detail"]
    assert client.delete(f"/api/status/combinazioni/{r['id']}", headers=master).json()["combinazioni"] == []
    assert client.delete(f"/api/status/combinazioni/{r['id']}", headers=master).status_code == 404


def test_matching_rule_opens_a_request_without_blocking_the_fight(client, master):
    sc = scontro_con_combinazione(client, master)
    bruciatura, gelo, stordito = sid("Bruciatura"), sid("Gelo"), sid("Stordito")
    lupo = sc["state"]["combattenti"]["n1"]
    # lo status si applica comunque: il lupo li ha addosso tutti e due, e lo scontro prosegue
    assert [x["nome"] for x in lupo["status"]] == ["Bruciatura", "Gelo"]
    assert "combinazioni" not in sc["state"]
    assert any("combinazione possibile, Bruciatura + Gelo → Stordito" in r["t"] for r in sc["state"]["registro"])
    aperte = decisioni_aperte(client, master)
    assert len(aperte) == 1
    t = aperte[0]
    assert (t["kind"], t["autore_tipo"], t["status"]) == ("decisione", "sistema", "aperta")
    assert "Lupo A" in t["title"] and "Bruciatura + Gelo → Stordito" in t["title"]
    with SessionLocal() as db:
        regola_id = status.regole(db)[0]["id"]
    assert t["contenuto"] == {  # soli id: il portatore (l'esemplare della creatura), scontro, status, alternative
        "pg_id": None, "npc_id": None, "creatura_id": lupo["creatura_id"],
        "scontro_id": sc["id"], "combattente_id": "n1", "in_arrivo_id": gelo,
        "alternative": [{"regola_id": regola_id, "presente_id": bruciatura, "risultato_id": stordito}],
        "presente_id": bruciatura, "risultato_id": stordito, "regola_id": None, "durata_s": None, "valore": 0.0}
    # la stessa combinazione ancora in attesa non apre una seconda richiesta
    sc = azione(client, master, sc, "Gelata")
    assert len(decisioni_aperte(client, master)) == 1
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    # in anteprima non nasce nulla
    client.post(f"/api/scontri/{sc['id']}/anteprima", json={"attore": "p1", "abilita": "Gelata", "bersagli": ["n2"]},
                headers=master)
    assert len(decisioni_aperte(client, master)) == 1


def test_accepting_removes_the_two_and_applies_the_result(client, master):
    sc = scontro_con_combinazione(client, master)
    t = decisioni_aperte(client, master)[0]
    r = client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "risolta"
    assert r.json()["esito"]["risultato"] == {
        "creatura_id": sc["state"]["combattenti"]["n1"]["creatura_id"], "scontro_id": sc["id"], "combattente_id": "n1",
        "applicato_id": sid("Stordito"), "durata_s": 6}  # un turno, come la trasformazione a soglia
    dopo = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    lupo = dopo["state"]["combattenti"]["n1"]
    assert [(x["nome"], x["turni"], x["status_id"]) for x in lupo["status"]] == [("Stordito", 1, sid("Stordito"))]
    assert dopo["version"] > sc["version"] and dopo["can_undo"]
    assert any("Bruciatura + Gelo si combinano" in x["t"] for x in dopo["state"]["registro"])
    # annullando torna lo stato di prima della combinazione
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": dopo["version"]}, headers=master)
    assert [x["nome"] for x in r.json()["state"]["combattenti"]["n1"]["status"]] == ["Bruciatura", "Gelo"]


def test_rejecting_changes_nothing(client, master):
    sc = scontro_con_combinazione(client, master)
    t = decisioni_aperte(client, master)[0]
    r = client.post(f"{T}/{t['id']}/decisione", json={"esito": "rifiutata", "motivazione": "No"}, headers=master)
    assert r.status_code == 200 and r.json()["status"] == "respinta"
    dopo = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    assert [x["nome"] for x in dopo["state"]["combattenti"]["n1"]["status"]] == ["Bruciatura", "Gelo"]
    assert dopo["version"] == sc["version"]


def test_accepting_modified_applies_the_chosen_result(client, master):
    scontro_con_combinazione(client, master)
    t = decisioni_aperte(client, master)[0]
    url = f"{T}/{t['id']}/decisione"
    finale = {**t["contenuto"], "risultato_id": sid("Sonno"), "durata_s": 18}
    r = client.post(url, json={"esito": "accettata_modificata", "contenuto": {**finale, "risultato_id": 999999}}, headers=master)
    assert r.status_code == 422 and "non è uno status del catalogo" in r.json()["detail"]
    r = client.post(url, json={"esito": "accettata_modificata", "contenuto": finale}, headers=master)
    assert r.status_code == 200, r.text
    lupo = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["state"]["combattenti"]["n1"]
    assert [(x["nome"], x["turni"]) for x in lupo["status"]] == [("Sonno", 3)]


def test_several_alternatives_are_all_proposed_and_one_is_chosen(client, master):
    sc = scontro_con_combinazione(client, master, ("Gelo", "Bruciatura", "Sonno"))
    aperte = decisioni_aperte(client, master)
    assert len(aperte) == 1  # una sola richiesta, con tutte le alternative
    c = aperte[0]["contenuto"]
    assert [a["risultato_id"] for a in c["alternative"]] == [sid("Stordito"), sid("Sonno")]
    assert c["presente_id"] is None and c["risultato_id"] is None and "(+1)" in aperte[0]["title"]
    url = f"{T}/{aperte[0]['id']}/decisione"
    r = client.post(url, json={"esito": "accettata"}, headers=master)  # quale? va scelta
    assert r.status_code == 422 and "più di una" in r.json()["detail"]
    scelta = {**c, "presente_id": c["alternative"][1]["presente_id"], "risultato_id": c["alternative"][1]["risultato_id"]}
    assert client.post(url, json={"esito": "accettata_modificata", "contenuto": scelta}, headers=master).status_code == 200
    lupo = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["state"]["combattenti"]["n1"]
    assert [x["nome"] for x in lupo["status"]] == ["Sonno"] and sc["id"] == c["scontro_id"]


def test_late_decisions_fail_cleanly_and_stay_open(client, master):
    sc = scontro_con_combinazione(client, master)
    t = decisioni_aperte(client, master)[0]
    url = f"{T}/{t['id']}/decisione"
    # il Master toglie a mano uno dei due status: la combinazione non si può più fare
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n1", json={"version": sc["version"], "remove_status": "Gelo"},
                    headers=master)
    assert r.status_code == 200
    r2 = client.post(url, json={"esito": "accettata"}, headers=master)
    assert r2.status_code == 422 and "non ha più addosso" in r2.json()["detail"]
    assert client.get(f"{T}/{t['id']}", headers=master).json()["status"] == "aperta"
    # a scontro chiuso resta solo da rifiutarla
    assert client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": r.json()["version"]}, headers=master).status_code == 200
    r3 = client.post(url, json={"esito": "accettata"}, headers=master)
    assert r3.status_code == 422 and "Lo scontro è chiuso" in r3.json()["detail"]
    assert client.post(url, json={"esito": "rifiutata"}, headers=master).json()["status"] == "respinta"


def test_rules_hold_for_derived_statuses(client, master):
    with SessionLocal() as db:
        forte = status.crea(db, "Gelo profondo", parent_id=status.id_di(db, "Gelo"), soglia=9).voce_id
        db.commit()
    regola(client, master, "Bruciatura", "Gelo", "Stordito")
    give(client, master, 1, "Fiammata", applica("Bruciatura", valore=5, turni=4))
    give(client, master, 1, "Abisso", applica("Gelo profondo", turni=4))
    sc = azione(client, master, azione(client, master, start(client, master), "Fiammata"), "Abisso")
    t = decisioni_aperte(client, master)[0]
    assert t["contenuto"]["in_arrivo_id"] == forte  # lo status che c'è davvero addosso, non il genitore
    assert client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=master).status_code == 200
    lupo = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["state"]["combattenti"]["n1"]
    assert [x["nome"] for x in lupo["status"]] == ["Stordito"] and sc["id"]


def test_decision_type_is_registered_with_its_schema(client):
    assert "combinazione_status" in decisioni.attivi()
    with SessionLocal() as db, pytest.raises(decisioni.DecisioneNonValida, match="Contenuto non valido"):
        decisioni.proponi(db, "combinazione_status", {"pg_id": 1, "in_arrivo_id": 2,
                                                      "alternative": []}, autore_tipo="sistema", autore_id=1, titolo="x")
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Ticket).where(Ticket.decisione_tipo == "combinazione_status")) == 0
