"""D112, pacchetto A — fondamenta (docs/migrazione/archivio/PIANO_D112.md §9.2, docs/migrazione/archivio/D112_A.md).

- la revisione 0032 avanti e indietro, con i dati e su un database vuoto; un database nato dalle revisioni ha lo
  stesso schema di uno nato dai modelli (colonne, foreign key, indici, vincoli);
- la condizione d'uso di un'abilità passiva (`vale_usando_id`): si legge e si scrive; su un'abilità che si usa, verso
  sé stessa, verso un'abilità che non c'è o verso un'altra passiva è rifiutata (422);
- una passiva «+5% critico» con «usando Spada»: sulla scheda il critico è quello di base e la spiegazione dice il
  motivo; vale usando Spada o un suo discendente; tace usando un'altra abilità. Con «usando Iaido» tace usando il
  ramo fratello (Scherma) e usando la madre (Spada);
- una passiva «+5% blocco» senza condizione d'uso vale sulla scheda e con qualunque abilità in uso;
- i due bersagli nuovi dei modificatori, `costo` e `intensita_status`: si salvano e si rileggono con i nomi; i vincoli
  del database; i selettori `calcolo.per_costo`, `calcolo.costo`, `calcolo.per_intensita_status`."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, func, inspect, pool, select
from sqlalchemy.exc import IntegrityError

from app import calcolo, config
from app import modificatori as MOD
from app import uso as USO
from app.db import Base, SessionLocal, engine
from app.models import Abilita, Character, Concessione, Modificatore, Particolarita, PgAbilita
from app.routers.scontri import uso_azione
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7a import cat, crea, modifica, sid, una
from test_passo7b import conosciute, dai, nuova, scheda
from test_passo8 import derivata, ris_id, voc
from test_passo10 import talento

pytestmark = pytest.mark.usefixtures("senza_esempi")

CRITICO = {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 5}
BLOCCO = {"bersaglio_tipo": "derivata", "derivata": "blocco", "tipo": "somma", "valore": 5}


def albero(client, master) -> dict:
    """Spada con i suoi due rami, Iaido e Scherma, e Scudo che non c'entra. Il personaggio le conosce tutte."""
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada)
    scudo = nuova(client, master, "skill", "Scudo")
    d = {"spada": spada, "iaido": iaido, "scherma": scherma, "scudo": scudo}
    for k, aid in list(d.items()):
        d[f"i_{k}"] = dai(client, master, aid, grado=10)["id"]
    return d


def in_azione(istanza_id: int, chiave: str):
    """Il valore di una statistica di combattimento per chi agisce con quell'istanza (None = quello del combattente)."""
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        valori = uso_azione(db, pg, USO.paradigma(db, pg, db.get(PgAbilita, istanza_id))).get("valori")
        return None if valori is None else valori["stat"][chiave]


def righe(chiave: str, in_uso=None) -> list[dict]:
    with SessionLocal() as db:
        return [m for m in MOD.del_portatore(db, db.get(Character, 1), in_uso=in_uso) if m.get("derivata") == chiave]


# ================================================================ la condizione d'uso: lettura, scrittura, controlli

def test_vale_usando_is_read_and_written_on_a_passive(client, master):
    spada = nuova(client, master, "skill", "Spada")
    scudo = nuova(client, master, "skill", "Scudo")
    c = crea(client, master, tipo="passiva", nome="Filo perfetto", vale_usando_id=spada, modificatori=[CRITICO])
    a = una(c)
    assert a["vale_usando_id"] == spada and a["vale_usando"] == {"id": spada, "nome": "Spada"}
    assert una(c, spada)["vale_usando_id"] is None and una(c, spada)["vale_usando"] is None
    # si cambia
    a = una(modifica(client, master, a["id"], vale_usando_id=scudo))
    assert a["vale_usando"] == {"id": scudo, "nome": "Scudo"}
    # un'altra modifica non la tocca
    a = una(modifica(client, master, a["id"], descrizione="Il taglio non sbaglia."))
    assert a["vale_usando_id"] == scudo
    # si toglie: vuoto = nessuna condizione d'uso
    a = una(modifica(client, master, a["id"], vale_usando_id=None))
    assert a["vale_usando_id"] is None and a["vale_usando"] is None
    # nata senza: nessuna condizione
    assert una(crea(client, master, tipo="passiva", nome="Guardia alta"))["vale_usando_id"] is None


def test_vale_usando_on_an_ability_that_is_used_or_towards_itself_is_rejected(client, master):
    spada = nuova(client, master, "skill", "Spada")
    # su un'attiva, una skill, un incantesimo: 422
    for tipo, nome in (("attiva", "Colpo netto"), ("skill", "Ascia")):
        r = crea(client, master, 422, tipo=tipo, nome=nome, vale_usando_id=spada)
        assert "abilità passiva" in r["detail"]
    attiva = nuova(client, master, "attiva", "Colpo netto")
    assert "abilità passiva" in modifica(client, master, attiva, 422, vale_usando_id=spada)["detail"]
    # verso sé stessa
    passiva = nuova(client, master, "passiva", "Filo perfetto")
    assert "sé stessa" in modifica(client, master, passiva, 422, vale_usando_id=passiva)["detail"]
    # verso un'abilità che non c'è
    assert "non è nel catalogo" in modifica(client, master, passiva, 422, vale_usando_id=999999)["detail"]
    assert "non è nel catalogo" in crea(client, master, 422, tipo="passiva", nome="Altra", vale_usando_id=999999)["detail"]
    # verso un'altra passiva: non si usa, la condizione non sarebbe mai vera
    altra = nuova(client, master, "passiva", "Guardia alta")
    assert "non sarebbe mai vera" in modifica(client, master, passiva, 422, vale_usando_id=altra)["detail"]
    # nulla è stato scritto
    assert una(cat(client, master), passiva)["vale_usando_id"] is None
    # verso un'attiva sì: un'attiva si usa
    assert una(modifica(client, master, passiva, vale_usando_id=attiva))["vale_usando"] == {"id": attiva, "nome": "Colpo netto"}


def test_the_database_itself_refuses_a_condition_on_a_non_passive_or_towards_itself(client, master):
    spada = nuova(client, master, "skill", "Spada")
    scudo = nuova(client, master, "skill", "Scudo")
    passiva = nuova(client, master, "passiva", "Filo perfetto")
    for aid, usando in ((scudo, spada), (passiva, passiva)):
        with SessionLocal() as db:
            db.get(Abilita, aid).vale_usando_id = usando
            with pytest.raises(IntegrityError):
                db.commit()


# ================================================================ la condizione d'uso nel calcolo

def test_a_passive_with_usando_spada_is_silent_on_the_sheet_and_holds_using_spada_or_a_descendant(client, master):
    d = albero(client, master)
    prima = derivata(scheda(client, master), "critico")["value"]
    filo = nuova(client, master, "passiva", "Filo perfetto", vale_usando_id=d["spada"], modificatori=[CRITICO])
    dai(client, master, filo)
    # sulla scheda: il numero è quello di base, e la spiegazione mostra il bonus con il motivo
    riga = derivata(scheda(client, master), "critico")
    assert riga["value"] == prima
    assert [x for x in riga["modificatori"]["applicati"] if x["origine"] == "abilita"] == []
    [scartato] = riga["modificatori"]["scartati"]
    assert (scartato["nome"], scartato["effetto"], scartato["origine"]) == ("Filo perfetto", "+5", "abilita")
    assert scartato["motivo"] == "vale solo usando «Spada» o un suo discendente"
    # la riga per il calcolo porta la condizione, per id e con il nome
    [m] = righe("critico")
    assert m["condizione"] == {"abilita_id": d["spada"], "nome": "Spada"}
    assert m["tace"] == calcolo.motivo_condizione("Spada") and "nodo" not in m
    # con Spada in uso vale; con Iaido (un discendente) vale: Spada è fra i suoi antenati
    for in_uso in ([d["spada"]], [d["iaido"], d["spada"]], [d["scherma"], d["spada"]]):
        [m] = righe("critico", in_uso)
        assert not m.get("tace")
    assert in_azione(d["i_spada"], "critico") == prima + 5
    assert in_azione(d["i_iaido"], "critico") == prima + 5
    assert in_azione(d["i_scherma"], "critico") == prima + 5
    # con un'abilità che non discende da Spada tace
    assert righe("critico", [d["scudo"]])[0]["tace"] == "vale solo usando «Spada» o un suo discendente"
    assert in_azione(d["i_scudo"], "critico") is None  # nessun valore ricalcolato: valgono quelli del combattente


def test_a_passive_with_usando_iaido_is_silent_using_the_sibling_branch_and_the_parent(client, master):
    d = albero(client, master)
    prima = derivata(scheda(client, master), "critico")["value"]
    dai(client, master, nuova(client, master, "passiva", "Estrazione fulminea", vale_usando_id=d["iaido"],
                              modificatori=[CRITICO]))
    assert derivata(scheda(client, master), "critico")["value"] == prima
    assert in_azione(d["i_iaido"], "critico") == prima + 5
    assert in_azione(d["i_scherma"], "critico") is None    # il ramo fratello
    assert in_azione(d["i_spada"], "critico") is None      # la madre: Iaido non è un suo antenato
    assert righe("critico", [d["scherma"], d["spada"]])[0]["tace"] == "vale solo usando «Spada: Iaido» o un suo discendente"


def test_the_condition_belongs_to_the_ability_and_covers_every_row(client, master):
    """La condizione è dell'abilità, non della singola riga: vale per tutte le sue righe."""
    d = albero(client, master)
    dai(client, master, nuova(client, master, "passiva", "Posa della spada", vale_usando_id=d["spada"],
                              modificatori=[CRITICO, BLOCCO]))
    with SessionLocal() as db:
        mods = [m for m in MOD.del_portatore(db, db.get(Character, 1)) if m["origine"]["tipo"] == "abilita"]
        assert len(mods) == 2 and all(m["condizione"]["abilita_id"] == d["spada"] and m["tace"] for m in mods)
        mods = [m for m in MOD.del_portatore(db, db.get(Character, 1), in_uso=[d["spada"]]) if m["origine"]["tipo"] == "abilita"]
        assert len(mods) == 2 and not any(m.get("tace") for m in mods)


def test_a_passive_without_a_condition_holds_on_the_sheet_and_with_any_ability_in_use(client, master):
    d = albero(client, master)
    prima = derivata(scheda(client, master), "blocco")["value"]
    dai(client, master, nuova(client, master, "passiva", "Guardia alta", modificatori=[BLOCCO]))
    riga = derivata(scheda(client, master), "blocco")
    assert riga["value"] == prima + 5
    assert [(x["nome"], x["effetto"]) for x in riga["modificatori"]["applicati"]] == [("Guardia alta", "+5")]
    assert riga["modificatori"]["scartati"] == []
    for in_uso in (None, [d["spada"]], [d["iaido"], d["spada"]], [d["scudo"]]):
        [m] = righe("blocco", in_uso)
        assert m["condizione"] is None and not m.get("tace")


def test_nel_contesto_reads_the_condition_and_nothing_else():
    """Il solo motivo per cui una riga tace è la condizione d'uso della sua abilità (D112): la chiave `nodo` di
    prima, se è rimasta su una riga, non si legge più."""
    con = {"tipo": "somma", "valore": 5, "condizione": {"abilita_id": 7, "nome": "Spada"}}
    senza = {"tipo": "somma", "valore": 3, "condizione": None}
    di_prima = {"tipo": "somma", "valore": 2, "nodo": {"abilita_id": 9, "nome": "Scudo"}}
    fuori = calcolo.nel_contesto([con, senza, di_prima])
    assert [m.get("tace") for m in fuori] == ["vale solo usando «Spada» o un suo discendente", None, None]
    assert calcolo.calcola(10, fuori)["valore"] == 15
    dentro = calcolo.nel_contesto(fuori, [7])              # una riga che taceva torna a valere
    assert [m.get("tace") for m in dentro] == [None, None, None]
    assert calcolo.calcola(10, dentro)["valore"] == 20
    assert [m.get("tace") for m in calcolo.nel_contesto(dentro, [9])][0]   # e una che valeva torna a tacere
    assert calcolo.condizione_vera(None, []) and calcolo.condizione_vera({"abilita_id": 7}, [3, 7])
    assert not calcolo.condizione_vera({"abilita_id": 7}, []) and not calcolo.condizione_vera({"abilita_id": 7}, None)


# ================================================================ i due bersagli nuovi

def test_a_cost_row_and_a_status_intensity_row_are_saved_and_read_back_with_names(client, master):
    dardo = nuova(client, master, "skill", "Dardo")
    mp, veleno = ris_id(client, master, "MP"), sid("veleno")
    c = crea(client, master, tipo="passiva", nome="Dardo velenoso", vale_usando_id=dardo, modificatori=[
        {"bersaglio_tipo": "costo", "risorsa_id": mp, "tipo": "somma", "valore": -10},
        {"bersaglio_tipo": "costo", "tipo": "aumenta", "valore": -50},
        {"bersaglio_tipo": "intensita_status", "status_id": veleno, "tipo": "aumenta", "valore": 20}])
    per_mp, ogni, intensita = una(c)["modificatori"]
    assert (per_mp["bersaglio_tipo"], per_mp["risorsa_id"], per_mp["risorsa"], per_mp["status_id"]) == ("costo", mp, "MP", None)
    assert per_mp["testo"] == "Costo dell'azione (MP) −10"
    assert (ogni["risorsa_id"], ogni["risorsa"], ogni["testo"]) == (None, None, "Costo dell'azione −50%")
    assert (intensita["bersaglio_tipo"], intensita["status_id"], intensita["status"]) == ("intensita_status", veleno, "Veleno")
    assert intensita["testo"] == "Intensità di «Veleno» applicato +20%" and intensita["risorsa_id"] is None
    # riletti dal catalogo, e corretti per id
    aid = c["id"]
    assert [m["testo"] for m in una(cat(client, master), aid)["modificatori"]] == [per_mp["testo"], ogni["testo"], intensita["testo"]]
    dopo = una(modifica(client, master, aid, modificatori=[{"id": intensita["id"], "bersaglio_tipo": "intensita_status",
                                                            "status_id": veleno, "tipo": "aumenta", "valore": 30}]))
    assert [(m["id"], m["testo"]) for m in dopo["modificatori"]] == [(intensita["id"], "Intensità di «Veleno» applicato +30%")]
    # il vocabolario li propone, e dice quali valori un'azione legge
    v = voc(client, master)
    assert {"v": "costo", "nome": "Costo dell'azione"} in v["bersagli"]
    assert {"v": "intensita_status", "nome": "Intensità di uno status applicato"} in v["bersagli"]
    assert v["in_azione"] == {"bersagli": ["statistica", "potenza", "usi_ricarica", "costo", "intensita_status", "contributo"],
                              "derivate": ["precisione", "critico", "moltFis", "moltMag", "bonusFortuna"]}  # D113 §7.1, D117
    # le righe per il calcolo portano risorsa, status e condizione
    dai(client, master, aid)
    with SessionLocal() as db:
        [m] = [x for x in MOD.del_portatore(db, db.get(Character, 1), in_uso=[dardo]) if x["bersaglio_tipo"] == "intensita_status"]
        assert m["status_id"] == veleno and m["valore"] == 30 and m["condizione"] == {"abilita_id": dardo, "nome": "Dardo"}
        assert not m.get("tace")


def test_the_new_targets_are_checked(client, master):
    passiva = nuova(client, master, "passiva", "Prova")
    prova = lambda riga: modifica(client, master, passiva, 422, modificatori=[riga])["detail"]  # noqa: E731
    assert "risorsa indicata non è nel catalogo" in prova({"bersaglio_tipo": "costo", "risorsa_id": 999999, "tipo": "somma", "valore": -1})
    assert "lo status si indica con il suo id" in prova({"bersaglio_tipo": "intensita_status", "tipo": "aumenta", "valore": 20})
    assert "status indicato non è nel catalogo" in prova({"bersaglio_tipo": "intensita_status", "status_id": 999999,
                                                          "tipo": "aumenta", "valore": 20})
    # D112 (pacchetto C): una riga senza valore è ammessa su una passiva: vale l'intensità di chi concede l'abilità
    assert modifica(client, master, passiva, modificatori=[{"bersaglio_tipo": "costo", "tipo": "somma"}])["id"] == passiva
    # due righe uguali per bersaglio e tipo: una per risorsa va bene, due sulla stessa no
    mp, hp = ris_id(client, master, "MP"), ris_id(client, master, "HP")
    costo = lambda r: {"bersaglio_tipo": "costo", "risorsa_id": r, "tipo": "somma", "valore": -1}  # noqa: E731
    assert "due righe uguali" in modifica(client, master, passiva, 422, modificatori=[costo(mp), costo(mp)])["detail"]
    assert len(una(modifica(client, master, passiva, modificatori=[costo(mp), costo(hp), costo(None)]))["modificatori"]) == 3
    # ciò che il bersaglio non usa non si salva
    veleno = sid("veleno")
    [m] = una(modifica(client, master, passiva, modificatori=[
        {"bersaglio_tipo": "intensita_status", "status_id": veleno, "risorsa_id": mp, "abilita_id": passiva,
         "tipo": "somma", "valore": 2}]))["modificatori"]
    assert (m["status_id"], m["risorsa_id"], m["abilita_id"]) == (veleno, None, None)


def test_the_database_checks_the_new_targets(client, master):
    passiva = nuova(client, master, "passiva", "Prova")
    veleno, mp = sid("veleno"), ris_id(client, master, "MP")
    base = {"voce_id": passiva, "tipo": "somma", "valore": 1.0}
    rifiutate = [{"bersaglio_tipo": "intensita_status"},                                   # manca lo status
                 {"bersaglio_tipo": "intensita_status", "status_id": veleno, "risorsa_id": mp},
                 {"bersaglio_tipo": "costo", "status_id": veleno},                         # lo status solo per l'intensità
                 {"bersaglio_tipo": "costo", "abilita_id": passiva},
                 {"bersaglio_tipo": "derivata", "derivata": "critico", "status_id": veleno},
                 {"bersaglio_tipo": "intensita_status", "status_id": 999999},              # foreign key vera
                 {"bersaglio_tipo": "altro"}]
    for r in rifiutate:
        with SessionLocal() as db:
            db.add(Modificatore(**base, **r))
            with pytest.raises(IntegrityError):
                db.commit()
    with SessionLocal() as db:
        db.add_all([Modificatore(**base, bersaglio_tipo="costo"), Modificatore(**base, bersaglio_tipo="costo", risorsa_id=mp),
                    Modificatore(**base, bersaglio_tipo="intensita_status", status_id=veleno)])
        db.commit()


def test_the_cost_and_status_intensity_selectors():
    m = lambda **kw: {"tipo": "somma", "effetto": "permanente", "valore": -10, **kw}  # noqa: E731
    mods = [m(bersaglio_tipo="costo", risorsa_id=11), m(bersaglio_tipo="costo", risorsa_id=None, tipo="aumenta", valore=-50),
            m(bersaglio_tipo="costo", risorsa_id=12), m(bersaglio_tipo="intensita_status", status_id=5, tipo="aumenta", valore=20),
            m(bersaglio_tipo="derivata", derivata="critico")]
    # il costo in una risorsa: le righe per quella risorsa e quelle per ogni costo
    assert [x.get("risorsa_id") for x in calcolo.per_costo(mods, 11)] == [11, None]
    assert [x.get("risorsa_id") for x in calcolo.per_costo(mods, 99)] == [None]
    assert [x.get("risorsa_id") for x in calcolo.per_costo(mods)] == [None]
    assert calcolo.per_costo(None, 11) == []
    # D17 come sempre, e mai sotto zero
    assert calcolo.costo(40, calcolo.per_costo(mods, 11))["valore"] == 15      # (40 − 10) × 0,5
    assert calcolo.costo(40, calcolo.per_costo(mods, 12))["valore"] == 15
    assert calcolo.costo(40, [])["valore"] == 40
    esito = calcolo.costo(5, [m(bersaglio_tipo="costo")])
    assert esito["valore"] == 0 and esito["base"] == 5 and len(esito["applicati"]) == 1
    # una riga che tace (la condizione d'uso non è vera) non cambia il costo
    zitta = calcolo.nel_contesto([m(bersaglio_tipo="costo", condizione={"abilita_id": 3, "nome": "Dardo Arcano"})], [4])
    assert calcolo.costo(40, calcolo.per_costo(zitta, 11))["valore"] == 40
    assert calcolo.costo(40, calcolo.per_costo(calcolo.nel_contesto(zitta, [3]), 11))["valore"] == 30
    # l'intensità di uno status applicato: lo status indicato e i suoi derivati
    assert len(calcolo.per_intensita_status(mods, 5)) == 1
    assert len(calcolo.per_intensita_status(mods, 6, antenati=[5])) == 1        # un derivato di quello status
    assert calcolo.per_intensita_status(mods, 6) == [] and calcolo.per_intensita_status(mods, None) == []
    assert calcolo.calcola(10, calcolo.per_intensita_status(mods, 5))["valore"] == 12
    # che cosa un'azione legge per chi agisce: solo un'informazione
    assert calcolo.letto_in_azione({"bersaglio_tipo": "costo"}) and calcolo.letto_in_azione({"bersaglio_tipo": "derivata", "derivata": "critico"})
    assert not calcolo.letto_in_azione({"bersaglio_tipo": "risorsa_max"})
    assert not calcolo.letto_in_azione({"bersaglio_tipo": "derivata", "derivata": "iniziativa"})


def test_the_vocabulary_of_the_code_and_of_the_models_is_the_same():
    from app import models
    assert set(calcolo.BERSAGLI) == set(models._BERSAGLI_MODIFICATORE) == set(revisione().BERSAGLI) | {"contributo"}  # D113: la 0037 aggiunge `contributo`
    assert set(calcolo.NOMI_BERSAGLI) == set(calcolo.BERSAGLI)
    assert set(MOD.RigaIn.model_fields["bersaglio_tipo"].annotation.__args__) == set(calcolo.BERSAGLI)


# ================================================================ la revisione 0032

FILE_REVISIONE = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0032_d112_fondamenta.py"
NUOVE = {"abilita": "vale_usando_id", "particolarita": "abilita_id", "pg_abilita": "particolarita_id",
         "modificatore": "status_id"}


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0032").module


def forma(eng, tabella: str) -> dict:
    """Una tabella com'è nel database: colonne, foreign key, indici, vincoli (il testo senza differenze di spazi)."""
    i = inspect(eng)
    piano = lambda s: " ".join(str(s).replace("(", " ( ").replace(")", " ) ").split())  # noqa: E731
    return {"colonne": sorted((c["name"], str(c["type"]), c["nullable"]) for c in i.get_columns(tabella)),
            "fk": sorted((f["name"], tuple(f["constrained_columns"]), f["referred_table"], tuple(f["referred_columns"]),
                          (f.get("options") or {}).get("ondelete")) for f in i.get_foreign_keys(tabella)),
            "indici": sorted((x["name"], tuple(x["column_names"]), bool(x["unique"])) for x in i.get_indexes(tabella)),
            "vincoli": sorted((c["name"], piano(c["sqltext"])) for c in i.get_check_constraints(tabella)),
            "unici": sorted((u["name"], tuple(u["column_names"])) for u in i.get_unique_constraints(tabella))}


def test_revision_0032_only_adds(client):
    rev = revisione()
    assert rev.revision == "0032"
    for tabella, colonna in NUOVE.items():
        assert colonna in {c["name"] for c in inspect(engine).get_columns(tabella)}
    fk = {t: {(f["name"], f["referred_table"], (f.get("options") or {}).get("ondelete"))
              for f in inspect(engine).get_foreign_keys(t)} for t in NUOVE}
    assert (rev.FK_VALE_USANDO, "abilita", None) in fk["abilita"]
    assert (rev.FK_PART_ABILITA, "abilita", None) in fk["particolarita"]
    assert (rev.FK_PG_PART, "particolarita", "CASCADE") in fk["pg_abilita"]       # si cancella con la specializzazione
    assert (rev.FK_MOD_STATUS, "status", None) in fk["modificatore"]
    assert verifica(engine) == []


def test_a_db_born_from_the_revisions_has_the_same_schema_as_one_born_from_the_models(tmp_path):
    """`verifica` non confronta i vincoli CHECK: qui si confronta tutto, tabella per tabella."""
    url_rev = f"sqlite:///{(tmp_path / 'revisioni.db').as_posix()}"
    assert prepara(url_rev)["a"] == ultima_revisione()
    dalle_revisioni = create_engine(url_rev, poolclass=pool.NullPool)
    dai_modelli = create_engine(f"sqlite:///{(tmp_path / 'modelli.db').as_posix()}", poolclass=pool.NullPool)
    Base.metadata.create_all(dai_modelli)
    try:
        assert set(inspect(dalle_revisioni).get_table_names()) - {"alembic_version"} == set(inspect(dai_modelli).get_table_names())
        for tabella in sorted(Base.metadata.tables):
            assert forma(dalle_revisioni, tabella) == forma(dai_modelli, tabella), tabella
    finally:
        dalle_revisioni.dispose()
        dai_modelli.dispose()


def test_revision_0032_back_and_forth_with_data(client, master):
    rev = revisione()
    d = albero(client, master)
    mp, veleno = ris_id(client, master, "MP"), sid("veleno")
    filo = nuova(client, master, "passiva", "Filo perfetto", vale_usando_id=d["spada"], modificatori=[
        CRITICO, {"bersaglio_tipo": "costo", "risorsa_id": mp, "tipo": "somma", "valore": -10},
        {"bersaglio_tipo": "intensita_status", "status_id": veleno, "tipo": "aumenta", "valore": 20}])
    dai(client, master, filo)
    prima = derivata(scheda(client, master), "critico")["value"]
    with SessionLocal() as db:
        ultimo = db.scalar(select(func.max(PgAbilita.id)))
        righe_prima = db.scalar(select(func.count()).select_from(Modificatore))
        istanze = db.scalar(select(func.count()).select_from(PgAbilita))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    for tabella, colonna in NUOVE.items():
        assert colonna not in {c["name"] for c in inspect(engine).get_columns(tabella)}
    testo = " ".join(c["sqltext"] for c in inspect(engine).get_check_constraints("modificatore"))
    assert "costo" not in testo and "intensita_status" not in testo
    with engine.begin() as conn:
        from sqlalchemy import column, table
        m = table("modificatore", column("bersaglio_tipo"), column("voce_id"))
        # i due bersagli nuovi si perdono (lo dice la revisione); il resto resta
        assert [r[0] for r in conn.execute(select(m.c.bersaglio_tipo).where(m.c.voce_id == filo))] == ["derivata"]
        # (e la 0039, tornando indietro, toglie la riga «fattore» di «All In» e le due della «Sfortuna», cancellata)
        assert conn.scalar(select(func.count()).select_from(m)) == righe_prima - 2 - 3
        assert conn.scalar(select(func.count()).select_from(table("pg_abilita"))) == istanze
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    # la condizione d'uso si è persa: la passiva ora vale sempre
    assert una(cat(client, master), filo)["vale_usando_id"] is None
    assert derivata(scheda(client, master), "critico")["value"] == prima + 5
    # l'id di un'istanza non si riusa: il contatore è quello di prima
    assert dai(client, master, nuova(client, master, "skill", "Ascia"))["id"] == ultimo + 1
    assert prepara(config.DATABASE_URL, copia=False)["a"] == ultima_revisione()   # rieseguita


def test_revision_0032_on_an_empty_db(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url, poolclass=pool.NullPool)
    rev = revisione()
    assert verifica(eng) == []
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)
    for tabella, colonna in NUOVE.items():
        assert colonna not in {c["name"] for c in inspect(eng).get_columns(tabella)}
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    with eng.begin() as c:                                                       # rieseguita a mano non fa nulla
        with Operations.context(MigrationContext.configure(c)):
            rev.downgrade()
    for tabella, colonna in NUOVE.items():
        assert colonna not in {c["name"] for c in inspect(eng).get_columns(tabella)}
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []  # l'upgrade rieseguito: test_revision_0032_run_twice_on_a_db_that_already_has_the_columns
    eng.dispose()


def test_revision_0032_run_twice_on_a_db_that_already_has_the_columns(tmp_path):
    """Idempotente davvero: le sue istruzioni, rieseguite su un database che ha già le colonne, non fanno nulla."""
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    url = f"sqlite:///{(tmp_path / 'due.db').as_posix()}"
    prepara(url)
    eng = create_engine(url, poolclass=pool.NullPool)
    rev = revisione()
    prima = {t: forma(eng, t) for t in NUOVE}
    with eng.begin() as c:
        with Operations.context(MigrationContext.configure(c)):
            rev.upgrade()
    assert {t: forma(eng, t) for t in NUOVE} == prima and verifica(eng) == []
    eng.dispose()


def test_revision_0032_has_no_app_imports_and_no_textual_sql():
    testo = FILE_REVISIONE.read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo


def test_removing_a_specialization_removes_the_instance_it_grants(client, master):
    """La colonna nuova di `pg_abilita` si comporta come dice lo schema: l'istanza che esiste perché una
    specializzazione la concede sparisce con lei, e non può avere insieme una concessione del catalogo."""
    d = albero(client, master)
    filo = nuova(client, master, "passiva", "Filo perfetto")
    with SessionLocal() as db:
        utente = db.scalar(select(Particolarita.concessa_da).limit(1)) or 1
        part = Particolarita(istanza_id=d["i_spada"], tipo="specializzazione", mech={}, concessa_da=utente, grado_nascita=10,
                             ciclo=1, abilita_id=filo)
        db.add(part)
        db.flush()
        db.add(PgAbilita(pg_id=1, abilita_id=filo, particolarita_id=part.id))
        db.commit()
        pid = part.id
    assert filo in [a["abilita_id"] for a in conosciute(client, master)]
    # mai insieme a una concessione del catalogo: lo rifiuta il database (CHECK)
    talento(client, master, "Filato", rarita="comune", concessioni=[{"oggetto_id": filo, "vincolata": True}])
    with SessionLocal() as db:
        conc = db.scalar(select(Concessione.id).where(Concessione.oggetto_id == filo))
        db.add(PgAbilita(pg_id=2, abilita_id=filo, particolarita_id=pid, concessione_id=conc))
        with pytest.raises(IntegrityError):
            db.commit()
    with SessionLocal() as db:
        db.delete(db.get(Particolarita, pid))
        db.commit()
    assert filo not in [a["abilita_id"] for a in conosciute(client, master)]


def test_the_words_of_d112_only(client):
    """Ciò che questo pacchetto aggiunge usa solo «abilità passiva», «abilità attiva», «specializzazione»."""
    radice = Path(__file__).resolve().parent.parent
    vietate = ("passiva generale", "passiva di nodo", "passiva di fine ciclo")
    for f in (FILE_REVISIONE, radice / "app" / "abilita.py", radice / "app" / "routers" / "abilita.py",
              radice.parent / "docs" / "migrazione" / "archivio" / "D112_A.md"):
        testo = f.read_text(encoding="utf-8").lower()
        assert not any(v in testo for v in vietate), f.name
