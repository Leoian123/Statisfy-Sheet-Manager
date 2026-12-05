"""Passo 7c della migrazione a entità: l'uso delle abilità
(docs/migrazione/DECISIONI.md D2, D10, D30, D41, D55, D59; SCHEMA.md §4.6, §4.7, §4.7b, §7; docs/migrazione/archivio/PASSO7C.md).

- si usano solo le abilità del catalogo che il personaggio conosce: scontro, «Usa abilità» e tiri rifiutano le altre;
- le tre letture del grado sono tre funzioni: complessivo, del nodo, padronanza;
- il paradigma: nodo predefinito, nodi combinati solo se padroneggiati (i gradi si sommano), stesso albero;
- ogni uso è in `uso_abilita` con i suoi nodi, l'istanza conta gli usi, «Annulla» li toglie;
- l'overcast si calcola al lancio sul nodo scelto, non blocca nulla, e il Master lo toglie dopo;
- l'origine di uno status è l'istanza che l'ha causato (foreign key), non un nome;
- dentro una meccanica del catalogo non resta nessun nome usato come riferimento, e il registro scrive i nomi;
- i quattro punti di SCHEMA §7: nessun blocco, nessun «forza», niente grado VII per le combinazioni;
- la revisione 0015, avanti e indietro."""
import pytest

from alembic import command
from sqlalchemy import func, inspect, select

from app import abilita, config, rules
from app import engine as E
from app import pg_abilita as PA
from app import tipi_danno as TD
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, Npc, PgAbilita, RollNodo, StatusIstanza, UsoAbilita, UsoNodo
from conftest import dai_abilita, login
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_passo7a import cat, crea, modifica, sfera, una
from test_passo7b import conosciute, dai, imposta, nodo, nuova, particolare
from test_scontri import start as _start

API = "/api/abilita"
TABELLE = {"uso_abilita", "uso_nodo", "roll_nodo"}

DARDO = M(EFF("danno", F("dadi", tipo="Vis", dadi="2d6")), etichette=["Vis", "Proiettile"], tiro_colpire=False)
FENDENTE = M(EFF("danno", F("fissa", tipo="fisico", min=10, molt="efficacia")), tipo="skill", mp=5, tiro_colpire=False)
AVVELENA = M(EFF("status_applica", F("fissa", min=5), status="Veleno", turni=3), tiro_colpire=False)
AVVELENA_ALLEATO = M(EFF("status_applica", F("fissa", min=5), lato="alleato", status="Veleno", turni=3), tiro_colpire=False)
BONUS = {"effetti": [EFF("stat_mod", lato="se", evento="quando_colpisce", stat="precisione", valore=5, turni=2)]}
NIENTE_CRITICO = {"crit:a.0:n1": 100, "crit:a.0:n2": 100}  # il tiro del critico deciso dal test: i numeri non ballano


def start(client, master, pg_ids=(1, 2)):
    """Uno scontro con due lupi robusti: i colpi di prova non li abbattono, così i numeri si leggono per intero."""
    return _start(client, master, pg_ids=pg_ids, creature=[{"name": "Lupo", "count": 2, "level": 200, "rarity": "Epico"}])


def catalogo_voce(db, tipo: str, nome: str):
    from app import catalogo
    return catalogo.trova(db, tipo, nome)


def catalogo_rinomina(db, voce_id: int, nome: str) -> None:
    from app import catalogo
    from app.models import Voce
    catalogo.rinomina(db, db.get(Voce, voce_id), nome)


def conoscenza(client, h, codice: str) -> int:
    """L'id nel catalogo della skill che è la conoscenza di quella sfera (cercata per id della sfera)."""
    c = cat(client, h)
    s = sfera(c, codice)
    return next(a["id"] for a in c["abilita"] if a["sfera_id"] == s)


def azione(client, h, sc, chiave, bersagli=("n1",), atteso=200, attore="p1", **extra):
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": attore, "abilita": chiave, "bersagli": list(bersagli), "forza": True, **extra}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def usi(client, h, iid) -> dict:
    r = client.get(f"{API}/istanze/{iid}/usi", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


# ---------------------------------------------------------------- le tre letture del grado (D10)

def test_the_three_grade_readings_are_three_functions(client, master):
    aqua = conoscenza(client, master, "Aqua")
    flusso = nuova(client, master, "skill", "Aqua: Flusso", deriva_da_id=aqua)
    ghiaccio = nuova(client, master, "skill", "Aqua: Ghiaccio", deriva_da_id=aqua)
    radice = dai(client, master, aqua, grado=10)["id"]
    r1 = dai(client, master, flusso, grado=6)["id"]
    r2 = dai(client, master, ghiaccio, grado=6)["id"]
    with SessionLocal() as db:
        ist = {i: db.get(PgAbilita, i) for i in (radice, r1, r2)}
        # D10, l'esempio: «Aqua X con due specializzazioni a VI → 22»
        assert PA.grado_complessivo(db, ist[radice]) == 22
        assert [PA.grado_nodo(ist[i]) for i in (radice, r1, r2)] == [10, 6, 6]
        assert [PA.padroneggiato(db, ist[i]) for i in (radice, r1, r2)] == [True, False, False]
        # il complessivo di un ramo è il suo sottoalbero; può superare X senza limite e non decide nulla
        assert PA.grado_complessivo(db, ist[r1]) == 6
        assert PA.radice_di(db, ist[r2]).id == radice
    lista = conosciute(client, master)
    assert [(a["nome"], a["padroneggiata"], a["complessivo"], a["radice_id"]) for a in lista] == [
        ("Aqua", True, 22, radice), ("Aqua: Flusso", False, None, radice), ("Aqua: Ghiaccio", False, None, radice)]


def test_mastery_is_literal_current_grade_at_x(client, master):
    """D10: padroneggiato = al grado X. **D62** (la risposta alla domanda del passo 7b): la specializzazione chiude il
    ciclo e l'istanza resta al grado X, quindi resta padroneggiata per sempre. La regola sta in
    `pg_abilita.padroneggiato`, e in nessun altro punto."""
    spada = nuova(client, master, "skill", "Spada", x_ciclo=5)
    iid = dai(client, master, spada, grado=5)["id"]
    with SessionLocal() as db:
        assert PA.padroneggiato(db, db.get(PgAbilita, iid)) is True  # X della definizione: 5, non 10
    particolare(client, master, iid, "specializzazioni", BONUS)
    with SessionLocal() as db:
        r = db.get(PgAbilita, iid)
        assert (r.grado, r.cicli_chiusi) == (5, 1) and PA.padroneggiato(db, r) is True


# ---------------------------------------------------------------- il paradigma (D10)

def test_paradigm_of_a_skill_default_and_combination(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada)
    altra = nuova(client, master, "skill", "Ascia")
    s = dai(client, master, spada, grado=10)["id"]
    i = dai(client, master, iaido, grado=10)["id"]
    c = dai(client, master, scherma, grado=4)["id"]
    a = dai(client, master, altra, grado=10)["id"]
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, s)
        # senza scelta: la skill stessa
        p = USO.paradigma(db, pg, r)
        assert (p["nodi"], p["grado"], p["overcast"], p["note"]) == ([s], 10, False, [])
        # un altro nodo dello stesso albero: D428, sotto Spada X lo Scherma IV prende in prestito il X
        assert USO.paradigma(db, pg, r, [c])["grado"] == 10
        # due nodi padroneggiati si combinano e i gradi si sommano
        p = USO.paradigma(db, pg, r, [s, i])
        assert (p["nodi"], p["grado"]) == ([s, i], 20) and "Spada + Spada: Iaido" in p["note"][0]
        # un nodo non padroneggiato non si combina
        try:
            USO.paradigma(db, pg, r, [s, c])
            raise AssertionError("doveva rifiutare")
        except USO.UsoNonValido as ex:
            assert "non è padroneggiato" in str(ex) and "Spada: Scherma" in str(ex)
        # un nodo di un altro albero non c'entra, anche se padroneggiato
        try:
            USO.paradigma(db, pg, r, [s, a])
            raise AssertionError("doveva rifiutare")
        except USO.UsoNonValido as ex:
            assert "non vale per «Spada»" in str(ex)
        # D64: la specializzazione vale dove serve la disciplina, non il contrario. «Spada: Iaido» non si esegue con
        # «Spada»: fra i suoi nodi validi c'è solo lei (e i suoi rami)
        ramo = db.get(PgAbilita, i)
        assert [n["id"] for n in USO.alberi(db, pg, ramo)[0]["nodi"]] == [i]
        try:
            USO.paradigma(db, pg, ramo, [s])
            raise AssertionError("doveva rifiutare")
        except USO.UsoNonValido as ex:
            assert "non la disciplina da cui deriva" in str(ex)
        # il complessivo dell'albero è la somma dei gradi dei suoi nodi (10 + 10 + 4)
        assert USO.alberi(db, pg, r)[0]["complessivo"] == 24


def test_paradigm_of_a_spell_is_the_sphere_tree_and_overcast_is_computed_at_cast(client, master):
    c = cat(client, master)
    vis = conoscenza(client, master, "Vis")
    quantica = nuova(client, master, "skill", "Vis: Fisica quantica", deriva_da_id=vis)
    dardo = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech=DARDO, sfere=[sfera(c, "Vis")],
                 livello_lancio=5)["id"]
    iid = dai(client, master, dardo, grado=2)["id"]
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, iid)
        # D30: si può avere un incantesimo senza conoscerne la sfera. Si lancia lo stesso: grado 0, overcast
        p = USO.paradigma(db, pg, r)
        assert (p["nodi"], p["overcast"], p["livello_lancio"]) == ([], True, 5)
        assert p["grado"] == 2  # il grado con cui l'incantesimo agisce è quello della sua istanza
        assert any("non studiata" in n for n in p["note"]) and any(n.startswith("Overcast: Vis grado 0") for n in p["note"])
    radice = dai(client, master, vis, grado=3)["id"]
    ramo = dai(client, master, quantica, grado=7)["id"]
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, iid)
        # predefinita la radice della sfera: III sotto il livello 5 → overcast
        p = USO.paradigma(db, pg, r)
        assert (p["nodi"], p["alberi"][0]["grado"], p["overcast"]) == ([radice], 3, True)
        # scegliendo il ramo (VII) non lo è più: l'overcast dipende dal nodo scelto
        p = USO.paradigma(db, pg, r, [ramo])
        assert (p["nodi"], p["alberi"][0]["grado"], p["overcast"]) == ([ramo], 7, False)
        # radice e ramo non si combinano: nessuno dei due è padroneggiato
        try:
            USO.paradigma(db, pg, r, [radice, ramo])
            raise AssertionError("doveva rifiutare")
        except USO.UsoNonValido:
            pass
    # senza livello di lancio nel catalogo («non stimato») non c'è overcast
    modifica(client, master, dardo, livello_lancio=None)
    with SessionLocal() as db:
        assert USO.paradigma(db, db.get(Character, 1), db.get(PgAbilita, iid))["overcast"] is False


def test_sphere_grade_comes_from_the_knowledge_instance_never_from_names(client, master):
    """D3, SCHEMA §7: il grado in una sfera è quello dell'istanza della skill con `sfera_id`. Senza quell'istanza il
    personaggio non ha gradi in nessuna sfera (D107: le skill scritte sulla scheda non esistono più)."""
    with SessionLocal() as db:
        assert USO.gradi_sfere(db, db.get(Character, 1)) == {}
    radice = dai(client, master, conoscenza(client, master, "Vis"), grado=4)["id"]
    with SessionLocal() as db:
        g = USO.gradi_sfere(db, db.get(Character, 1))
        assert g == {"Vis": {"istanza_id": radice, "grado": 4, "complessivo": 4, "pct": 0, "istanze": 1}}
    assert not hasattr(rules, "sphere_grade") and not hasattr(rules, "COMBO_GRADE")
    # il confronto con il livello di lancio è solo informazione: nessuna sfera «mancante»
    righe = rules.sphere_reqs([{"s": "Vis"}, {"s": "Aqua"}], 6, {"Vis": {"grado": 4, "complessivo": 4, "pct": 0}})
    assert [(r["s"], r["has"], r["studiata"], r["status"]) for r in righe] == [("Vis", 4, True, "overcast"), ("Aqua", 0, False, "overcast")]
    assert all("need" not in r for r in righe)


# ---------------------------------------------------------------- lo scontro usa solo il catalogo (D59)

def test_battle_uses_only_catalog_instances(client, master, p1):
    iid = dai_abilita(client, master, 1, "Fendente", FENDENTE, grado=3)["istanza_id"]
    sc = start(client, master)
    mie = sc["state"]["combattenti"]["p1"]["abilita"]
    assert [(a["id"], a["nome"], a["istanza_id"]) for a in mie if not a["base"]] == [(f"ist:{iid}", "Fendente", iid)]
    assert mie[0]["base"] and mie[0]["id"] == "Attacco"
    # il costo si mostra con il codice della risorsa, e la plancia riceve gli alberi del paradigma
    fend = next(a for a in mie if a["nome"] == "Fendente")
    assert fend["costi"][0]["risorsa"] == "SP" and fend["paradigma"][0]["predefinito"] == [iid]
    # il server rifiuta un nome, anche quello dell'abilità del catalogo: vale solo la chiave dell'istanza
    for nome in ("Colpo Vecchio", "Fendente", "ist:999999"):
        r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": nome,
                                                                 "bersagli": ["n1"], "forza": True}, headers=master)
        assert r.status_code == 422, (nome, r.text)
    # l'istanza di un altro personaggio non si usa con il proprio
    altra = dai_abilita(client, master, 2, "Fendente", FENDENTE)["chiave"]
    assert azione(client, master, sc, altra, atteso=422)["detail"].endswith("non conosce questa abilità.")
    hp0 = sc["state"]["combattenti"]["n1"]["hp"]
    sc = azione(client, master, sc, f"ist:{iid}", tiri=NIENTE_CRITICO)
    assert sc["state"]["combattenti"]["n1"]["hp"] == hp0 - 30  # 10 × efficacia, che senza altro è il grado (3)
    assert not any("voce:" in r["t"] or "ist:" in r["t"] for r in sc["state"]["registro"])
    # l'attacco base resta: non è un'abilità, non ha paradigma e non lascia storico
    sc = azione(client, master, sc, "Attacco", tiri={"colpo:n1": 1})
    assert azione(client, master, sc, "Attacco", nodi=[iid], atteso=422)["detail"].startswith("Il paradigma")
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(UsoAbilita)) == 1


def test_every_use_is_recorded_with_its_nodes_and_undo_removes_it(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    s = dai(client, master, spada, grado=10)["id"]
    i = dai(client, master, iaido, grado=10)["id"]
    sc = start(client, master)
    hp0 = sc["state"]["combattenti"]["n1"]["hp"]
    # anteprima con il paradigma: il server dice il grado prima di confermare
    p = client.post(f"/api/scontri/{sc['id']}/anteprima", json={"attore": "p1", "abilita": f"ist:{s}", "bersagli": ["n1"],
                                                                "nodi": [s, i]}, headers=master).json()
    assert p["paradigma"]["grado"] == 20 and p["stima"]["n1"]["danno"] == [200, 200]
    sc = azione(client, master, sc, f"ist:{s}", nodi=[s, i], tiri=NIENTE_CRITICO)
    assert sc["state"]["combattenti"]["n1"]["hp"] == hp0 - 200  # 10 × grado 20: i gradi si sommano
    assert any(r["t"] == "Paradigma: Spada + Spada: Iaido (grado 20)." for r in sc["state"]["registro"])
    st = usi(client, master, s)
    assert st["complessivo"] == 20 and st["padroneggiata"] is True
    [u] = st["usi"]
    assert (u["grado"], u["scontro_id"], u["turno"], u["overcast"]) == (20, sc["id"], 1, False)
    assert [n["nome"] for n in u["nodi"]] == ["Spada", "Spada: Iaido"] and "Kelvin usa Spada" in u["esito"]
    with SessionLocal() as db:
        # D64: l'uso si registra sui nodi scelti come paradigma, tutti e due
        assert db.get(PgAbilita, s).usi == 1 and db.get(PgAbilita, i).usi == 1
        riga = db.get(UsoAbilita, u["id"])
        assert riga.bersagli == [{"creatura_id": db.get(UsoAbilita, u["id"]).bersagli[0]["creatura_id"]}]
        assert sorted(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id == riga.id))) == [s, i]
    # un secondo uso nello stesso round ricorda il primo («insieme a cosa»)
    sc = azione(client, master, sc, f"ist:{s}", bersagli=["n2"])
    secondo = usi(client, master, s)["usi"][0]
    with SessionLocal() as db:
        assert [x["istanza_id"] for x in db.get(UsoAbilita, secondo["id"]).insieme_a] == [s]
        assert db.get(PgAbilita, s).usi == 2
    # «Annulla» toglie l'ultima azione: il suo uso non è mai avvenuto
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        assert db.get(PgAbilita, s).usi == 1 and db.get(UsoAbilita, secondo["id"]) is None
        assert db.scalar(select(func.count()).select_from(UsoAbilita)) == 1
    # togliere l'abilità al personaggio porta via il suo storico (è un dato suo, scelta 224)
    assert client.delete(f"{API}/istanze/{s}?rami=true", headers=master).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(UsoAbilita)) == 0
        assert db.scalar(select(func.count()).select_from(UsoNodo)) == 0


def test_overcast_at_cast_is_automatic_never_blocks_and_the_master_can_remove_it(client, master, p1):
    c = cat(client, master)
    dardo = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech=DARDO, sfere=[sfera(c, "Vis")],
                 livello_lancio=5)["id"]
    iid = dai(client, master, dardo, grado=1)["id"]
    radice = dai(client, master, conoscenza(client, master, "Vis"), grado=2)["id"]
    body = {"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem"}}
    p = client.post("/api/characters/1/abilita/anteprima", json=body, headers=p1).json()
    assert p["paradigma"]["overcast"] is True and p["paradigma"]["alberi"][0]["nodi"] == [radice]
    r = client.post("/api/characters/1/abilita", json=body, headers=p1)  # il giocatore lancia: nulla lo blocca
    assert r.status_code == 200, r.text
    assert any(line.startswith("Overcast: Vis grado 2, sotto il livello richiesto 5") for line in r.json()["eventi"])
    u = r.json()["uso"]
    assert (u["overcast"], u["overcast_calcolato"], u["livello_lancio"], [n["nome"] for n in u["nodi"]]) == (True, True, 5, ["Vis"])
    # solo il Master lo toglie dopo il lancio; ciò che il programma aveva calcolato resta scritto
    assert client.patch(f"{API}/usi/{u['id']}", json={"overcast": False}, headers=p1).status_code == 403
    r = client.patch(f"{API}/usi/{u['id']}", json={"overcast": False}, headers=master)
    assert r.status_code == 200 and (r.json()["uso"]["overcast"], r.json()["uso"]["overcast_calcolato"]) == (False, True)
    # D391: il backlash dell'uso si ricalcola senza lo scarto (3 punti → 0); il tiro e ciò che era stato deciso restano
    b0, b1 = u["backlash"], r.json()["uso"]["backlash"]
    assert (b0["punti"], b0["probabilita"], b0["gravita"]) == (3, 30, 13) and b0["tiro"] is not None
    assert (b1["punti"], b1["probabilita"], b1["gravita"]) == (0, 0, 10) and (b1["tiro"], b1["calcolato"]) == (b0["tiro"], b0["calcolato"])
    assert client.patch(f"{API}/usi/999999", json={"overcast": False}, headers=master).status_code == 404


def test_combined_spell_needs_no_grade_seven(client, master):
    """D30, A23: un incantesimo combinato non richiede più il Grado VII in ogni sfera. Sotto il livello di lancio conta
    come overcast, come ogni altro: una sfera per volta, ognuna con il suo albero."""
    c = cat(client, master)
    combo = crea(client, master, tipo="incantesimo", nome="Vapore", mech=DARDO, sfere=[sfera(c, "Vis"), sfera(c, "Aqua")],
                 livello_lancio=4)["id"]
    iid = dai(client, master, combo)["id"]
    v = dai(client, master, conoscenza(client, master, "Vis"), grado=4)["id"]
    a = dai(client, master, conoscenza(client, master, "Aqua"), grado=1)["id"]
    with SessionLocal() as db:
        p = USO.paradigma(db, db.get(Character, 1), db.get(PgAbilita, iid))
        assert sorted(p["nodi"]) == sorted([v, a]) and p["overcast"] is True  # Aqua I sotto il livello 4
        assert [n for n in p["note"] if n.startswith("Overcast")] == [
            "Overcast: Aqua grado 1, sotto il livello richiesto 4 (scarto 3). Il Master può toglierlo."]
    r = client.post("/api/characters/1/abilita", json={"istanza_id": iid, "bersaglio": {"tipo": "voce"}}, headers=master)
    assert r.status_code == 200, r.text


# ---------------------------------------------------------------- l'origine di uno status è l'istanza (D55)

def test_status_origin_is_a_foreign_key_to_the_instance(client, master):
    iid = dai_abilita(client, master, 1, "Morso Velenoso", AVVELENA_ALLEATO)["istanza_id"]
    sc = start(client, master, pg_ids=(1, 2))
    azione(client, master, sc, f"ist:{iid}", bersagli=["p2"])
    with SessionLocal() as db:
        [r] = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 2)).all()
        assert (r.veicolo, r.origine_pg_abilita_id, r.usata_da_pg_id) == ("abilita", iid, 1)
        assert r.origine_voce_id == db.get(PgAbilita, iid).abilita_id  # la voce dell'abilità
        assert "origine_abilita" not in {c.name for c in StatusIstanza.__table__.columns}  # nessun nome salvato
    s = client.get("/api/characters/2", headers=master).json()["status"][0]
    assert (s["origine_pg_abilita_id"], s["origine_abilita"], s["usata_da"]) == (iid, "Morso Velenoso", "Kelvin")
    # rinominata nel catalogo, il nome mostrato cambia: non era una copia
    with SessionLocal() as db:
        aid = db.get(PgAbilita, iid).abilita_id
    modifica(client, master, aid, nome="Morso Tossico")
    assert client.get("/api/characters/2", headers=master).json()["status"][0]["origine_abilita"] == "Morso Tossico"
    # tolta l'istanza, lo status resta: l'origine si svuota (SET NULL), la definizione no
    assert client.delete(f"{API}/istanze/{iid}", headers=master).status_code == 200
    with SessionLocal() as db:
        [r] = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 2)).all()
        assert (r.veicolo, r.origine_pg_abilita_id, r.origine_voce_id) == ("abilita", None, aid)


# ---------------------------------------------------------------- nessun nome usato come riferimento (D41)

def test_stored_mechanics_hold_only_references(client, master):
    c = cat(client, master)
    dardo = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech=DARDO, sfere=[sfera(c, "Vis")])["id"]
    combo = M(EFF("danno", F("dadi", tipo="Vis", dadi="1d6")),
              EFF("risorsa", F("fissa", min=5), lato="se", risorsa="mp", modo="dai"),
              EFF("danno", F("fissa", min=3), evento="dopo_abilita", trig={"abilita": "Saetta Arcana"}),
              EFF("stat_mod", lato="se", stat="str", valore=10, turni=2),
              EFF("stat_mod", lato="se", stat="difesa", valore=10, turni=2),
              EFF("status_applica", lato="se", status="Resistente", stat="Ignis", valore=40, turni=3),
              EFF("evoca", F("intervallo", min=5, max=9), lato="se", nome="Spirito  Guardiano", hp=200, turni=3),
              etichette=["#Vis", "Tuono"], fusione=["Saetta Arcana", "Attacco"],
              interazioni=[{"dopo": "#vis", "entro_turni": 2, "effetto": EFF("danno", F("fissa", min=4))}],
              rider=[{"etichetta": "Vis", "grado": 1}], durata={"tipo": "mantenuto"})
    aid = crea(client, master, tipo="incantesimo", nome="Tuono Arcano", mech=combo)["id"]
    a = una(cat(client, master), aid)
    m = a["mech"]
    s_vis = TD.rif_voce(sfera(c, "Vis"))
    with SessionLocal() as db:
        from app import risorse
        mp = TD.rif_voce(risorse.codici(db)["MP"])
        assert abilita.solo_riferimenti(db.get(Abilita, aid).mech) == []
    assert m["costi"][0]["risorsa"] == mp and m["effetti"][1]["azione"]["risorsa"] == mp
    with SessionLocal() as db:                                     # D368: anche il resto è una voce (nata abbozzo)
        tuono = catalogo_voce(db, "etichetta", "Tuono")
        assert tuono.stato == "abbozzo"
    assert m["etichette"] == [s_vis, TD.rif_voce(tuono.id)]        # una sfera resta la sfera
    assert m["effetti"][2]["trigger"]["abilita"] == TD.rif_voce(dardo)
    assert m["fusione"] == [TD.rif_voce(dardo), "attacco"]            # l'attacco base è vocabolario del motore
    assert m["interazioni"][0]["dopo"] == "#" + s_vis and m["rider"][0]["etichetta"] == s_vis
    # la statistica modificata: una del catalogo è un riferimento, una di combattimento è vocabolario del motore
    with SessionLocal() as db:
        from app import creature, statistiche
        forza = statistiche.per_codice(db, "STR").voce_id
        spirito = catalogo_voce(db, "creatura", "Spirito Guardiano")
        assert creature.specie(db, spirito.id) is not None and spirito.stato == "abbozzo"  # nata nel bestiario (D6)
    assert [e["azione"]["stat"] for e in m["effetti"][3:6]] == [TD.rif_voce(forza), "difesa", TD.rif_voce(sfera(c, "Ignis"))]
    assert m["effetti"][6]["azione"]["nome"] == TD.rif_voce(spirito.id)  # la specie evocata, per id
    # D368: all'editor tutto arriva per id (`mech_nomi`); a schermo tornano i nomi (`mech_con_nomi` con la tabella)
    assert a["mech_nomi"] == m
    with SessionLocal() as db:
        n = abilita.mech_con_nomi(abilita.tabella(db), m)
    assert n["costi"][0]["risorsa"] == "MP" and n["effetti"][1]["azione"]["risorsa"] == "mp"
    assert n["etichette"] == ["Vis", "Tuono"] and n["fusione"] == ["Saetta Arcana", "Attacco"]
    assert n["effetti"][2]["trigger"]["abilita"] == "Saetta Arcana" and n["interazioni"][0]["dopo"] == "#Vis"
    assert [e["azione"]["stat"] for e in n["effetti"][3:6]] == ["STR", "difesa", "Ignis"]
    assert n["effetti"][6]["azione"]["nome"] == "Spirito Guardiano"
    assert "voce:" not in a["mech_testo"]
    # rimandata com'è (con i nomi, come fa l'editor) si salva uguale: i riferimenti restano gli stessi
    assert una(modifica(client, master, aid, mech=n), aid)["mech"] == m
    # un'abilità citata che non è nel catalogo non si salva per nome: è rifiutata
    r = crea(client, master, 422, tipo="incantesimo", nome="Eco", mech=M(
        EFF("danno", F("fissa", min=3), evento="dopo_abilita", trig={"abilita": "Palla di Fuoco"}), durata={"tipo": "mantenuto"}))
    assert "non è un'abilità del catalogo" in r["detail"]
    assert "né una statistica del catalogo" in crea(client, master, 422, tipo="skill", nome="Storta", mech=M(
        EFF("stat_mod", lato="se", stat="simpatia", valore=10), tipo="skill"))["detail"]
    assert "risorsa" in crea(client, master, 422, tipo="skill", nome="Strana", mech={
        **FENDENTE, "costi": [{"risorsa": "voce:999999", "valore": 1, "per": "lancio"}]})["detail"]
    # rinominata la citata, la citazione la segue: è un id
    modifica(client, master, dardo, nome="Dardo Maggiore")
    assert "Dardo Maggiore" in una(cat(client, master), aid)["mech_testo"]
    with SessionLocal() as db:
        assert abilita.mech_con_nomi(abilita.tabella(db), m)["fusione"][0] == "Dardo Maggiore"


def test_engine_matches_cited_abilities_by_id_and_logs_names(client, master):
    c = cat(client, master)
    dardo = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech=DARDO, sfere=[sfera(c, "Vis")])["id"]
    eco = M(EFF("status_applica", F("fissa", min=1), status="Veleno", turni=2, evento="dopo_abilita", trig={"abilita": "Saetta Arcana"}),
            tipo="passiva", mp=0)
    crea(client, master, tipo="skill", nome="Eco Velenosa", mech=eco)
    ricarica = M(EFF("risorsa", F("fissa", min=7), lato="se", risorsa="mp", modo="dai"),
                 EFF("status_rimuovi", lato="se", status="Veleno"), mp=40, tiro_colpire=False)
    i_dardo = dai(client, master, dardo, grado=1)["id"]
    dai_abilita(client, master, 1, "Eco Velenosa")
    i_ric = dai_abilita(client, master, 1, "Respiro", ricarica)["istanza_id"]
    # rinominato dopo essere stato citato: il motore non guarda i nomi
    modifica(client, master, dardo, nome="Dardo Minore")
    sc = start(client, master)
    sc = azione(client, master, sc, f"ist:{i_dardo}")
    testo = [r["t"] for r in sc["state"]["registro"]]
    assert "Eco Velenosa si attiva dopo Dardo Minore." in testo and any(t.startswith("Lupo A: Veleno") for t in testo)
    # le etichette dell'incantesimo comprendono la sua sfera anche se non fosse scritta (D3), e si mostrano per nome
    ab = next(a for a in sc["state"]["combattenti"]["p1"]["abilita"] if a["nome"] == "Dardo Minore")
    assert ab["etichette"] == ["Vis", "Proiettile"]
    # costo insufficiente e risorse: nel registro e negli errori i codici, mai `voce:<id>`
    client.patch("/api/characters/1", json={"resources": {"mp": 5}}, headers=master)
    sc = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": f"ist:{i_ric}",
                                                             "bersagli": []}, headers=master)
    assert r.status_code == 422 and r.json()["detail"].startswith("MP insufficienti per Respiro")
    client.patch("/api/characters/1", json={"resources": {"mp": 60}}, headers=master)
    sc = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    sc = azione(client, master, sc, f"ist:{i_ric}", bersagli=[])
    testo = [r["t"] for r in sc["state"]["registro"]]
    assert "Kelvin recupera 7 MP." in testo and not any("voce:" in t for t in testo)


def test_summon_and_stat_change_reach_the_engine_by_id(client, master):
    """Passo 7c: la specie evocata e la statistica del catalogo modificata sono riferimenti. Il combattente evocato
    porta l'id della specie; lo status «Modifica» salva la statistica con una foreign key, e a schermo si legge il nome."""
    evoca = M(EFF("evoca", F("intervallo", min=5, max=9), lato="se", nome="Spirito", hp=200, turni=3),
              EFF("stat_mod", lato="se", stat="STR", valore=10, turni=4), mp=0)
    iid = dai_abilita(client, master, 1, "Richiamo dello Spirito", evoca)["istanza_id"]
    with SessionLocal() as db:
        from app import statistiche
        forza = statistiche.per_codice(db, "STR").voce_id
        specie = catalogo_voce(db, "creatura", "Spirito").id
    sc = start(client, master)
    sc = azione(client, master, sc, f"ist:{iid}", bersagli=[])
    spirito = next(x for x in sc["state"]["combattenti"].values() if x["tipo"] == "evocazione")
    assert (spirito["nome"], spirito["specie_id"]) == ("Spirito", specie)
    testo = [r["t"] for r in sc["state"]["registro"]]
    assert "Kelvin evoca Spirito (200 HP, 3 turni)." in testo and not any("voce:" in t for t in testo)
    [st] = sc["state"]["combattenti"]["p1"]["status"]
    assert (st["nome"], st["stat"]) == ("Modifica: STR", TD.rif_voce(forza))
    with SessionLocal() as db:
        [r] = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)).all()
        assert (r.statistica_id, r.chiave, r.tipo_danno_voce_id) == (forza, None, None)
    s = client.get("/api/characters/1", headers=master).json()["status"][0]
    assert (s["statistica_id"], s["nome"]) == (forza, "Modifica: STR") and s["chiave"]
    # rinominata la specie nel bestiario, il prossimo evocato si chiama come lei: non era una copia del nome
    with SessionLocal() as db:
        catalogo_rinomina(db, specie, "Spirito Antico")
        db.commit()
    assert "Evoca Spirito Antico" in next(a for a in client.get("/api/characters/1", headers=master).json()["abilita"]
                                          if a["id"] == iid)["mech_testo"]


def test_combat_statistics_are_the_engine_closed_vocabulary():
    from app import mech as MECH
    assert set(MECH.STAT_COMBATTIMENTO) == set(E.default_stats())


def test_specialization_is_a_passive_of_its_node_in_battle(client, master):
    """Nel motore l'abilità concessa da una specializzazione è un'abilità passiva del personaggio, con la sua istanza
    (D112). Qui ha la condizione «usando Spada»: quando lo scontro comincia nessuno sta agendo, e non fa nulla.
    Agisce nelle azioni compiute con Spada (tests/test_d105_d106.py, tests/test_d112_b.py)."""
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    iid = dai(client, master, spada, grado=10)["id"]
    r = particolare(client, master, iid, "specializzazioni", BONUS)
    [concessa] = [a for a in r["abilita"] if a["abilita_id"] == r["abilita_id"]]
    with SessionLocal() as db:
        ab = sorted(USO.per_motore(db, db.get(Character, 1)), key=lambda a: a["istanza_id"])
        assert [(a["id"], a["mech"]["tipo"]) for a in ab] == [(f"ist:{iid}", "skill"), (f"ist:{concessa['id']}", "passiva")]
        assert ab[1]["vale_usando"] == {"abilita_id": spada, "nome": "Spada"} and ab[0]["vale_usando"] is None
        assert not [a for a in ab if "particolarita_id" in a]
    sc = start(client, master)
    assert sc["state"]["combattenti"]["p1"]["status"] == []
    with SessionLocal() as db:
        assert db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)).all() == []


def test_ability_changes_in_the_catalog_reach_an_open_battle(client, master):
    iid = dai_abilita(client, master, 1, "Fendente", FENDENTE, grado=2)["istanza_id"]
    sc = start(client, master)
    hp0 = sc["state"]["combattenti"]["n1"]["hp"]
    with SessionLocal() as db:
        aid = db.get(PgAbilita, iid).abilita_id
    modifica(client, master, aid, mech=M(EFF("danno", F("fissa", tipo="fisico", min=7)), tipo="skill", mp=0, tiro_colpire=False))
    sc = azione(client, master, sc, f"ist:{iid}", tiri=NIENTE_CRITICO)
    assert sc["state"]["combattenti"]["n1"]["hp"] == hp0 - 7  # la definizione è una sola (D1)
    # l'efficacia della definizione, se indicata, vale al posto del grado
    modifica(client, master, aid, mech=FENDENTE, efficacia=4)
    sc = azione(client, master, sc, f"ist:{iid}", bersagli=["n2"], tiri=NIENTE_CRITICO)
    assert sc["state"]["combattenti"]["n2"]["hp"] == sc["state"]["combattenti"]["n2"]["hp_max"] - 40
    # tolta al personaggio a scontro aperto: non si usa più
    assert client.delete(f"{API}/istanze/{iid}", headers=master).status_code == 200
    assert azione(client, master, sc, f"ist:{iid}", atteso=422)


def test_miracle_power_reaches_the_engine_from_the_catalog(client, master):
    """D16, D27 (passo 7d) dentro l'uso del passo 7c: un miracolo del catalogo cura `a + b × Fede` di chi lo invoca,
    in scontro e da «Usa abilità». Chi prepara le abilità per il motore porta con sé la potenza."""
    cura = {"v": 1, "tipo": "miracolo", "tiro_colpire": False, "effetti": [
        {"bersaglio": {"lato": "se"}, "azione": {"op": "cura"}, "formula": {"base": "potenza"}}]}
    iid = dai_abilita(client, master, 1, "Cura", cura, tipo="miracolo", potenza_a=50, potenza_b=0.1)["istanza_id"]
    c = client.get("/api/characters/1", headers=master).json()
    stats = c["stats"] + [{"code": "FED", "name": "Fede", "kind": "avanzata", "iniziale": 200}]
    assert client.patch("/api/characters/1", json={"stats": stats, "resources": {"hp": 10}}, headers=master).status_code == 200
    with SessionLocal() as db:
        [ab] = [a for a in USO.per_motore(db, db.get(Character, 1)) if a["nome"] == "Cura"]
        assert (ab["potenza"]["a"], ab["potenza"]["b"], ab["potenza"]["fede"]) == (50, 0.1, 200)
    p = client.post("/api/characters/1/abilita/anteprima", json={"istanza_id": iid}, headers=master).json()
    assert p["stima"]["Kelvin"]["cura"] == [70, 70]  # 50 + 0,1 × 200
    sc = start(client, master)
    sc = azione(client, master, sc, f"ist:{iid}", bersagli=[])
    assert sc["state"]["combattenti"]["p1"]["hp"] == 80
    assert not any("non ha la potenza definita" in r["t"] for r in sc["state"]["registro"])


# ---------------------------------------------------------------- i tiri: roll_nodo

def test_rolls_attach_instances_as_nodes(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    s = dai(client, master, spada, grado=10)["id"]
    i = dai(client, master, iaido, grado=3)["id"]
    altra = dai_abilita(client, master, 1, "Atletica", grado=2)["istanza_id"]
    tira = lambda mods, h=p1: client.post("/api/table/characters/1/rolls", json={"call": "sopra", "reason": "Prova", "mods": mods}, headers=h)  # noqa: E731
    r = tira([{"kind": "Abilità", "istanza_id": s, "mod": 20, "text": "taglio"}, {"kind": "Abilità", "istanza_id": altra, "mod": 4}])
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["total"] == t["natural"] + 24
    assert [(m["kind"], m["istanza_id"], m["name"], m["grado"], m["mod"]) for m in t["mods"]] == [
        ("Abilità", s, "Spada", 10, 20), ("Abilità", altra, "Atletica", 2, 4)]
    with SessionLocal() as db:
        assert sorted(db.scalars(select(RollNodo.istanza_id).where(RollNodo.roll_id == t["id"]))) == sorted([s, altra])
    # due nodi dello stesso albero solo se ciascuno è padroneggiato: Iaido è al grado III
    r = tira([{"kind": "Abilità", "istanza_id": s, "mod": 1}, {"kind": "Abilità", "istanza_id": i, "mod": 1}])
    assert r.status_code == 422 and "non è padroneggiato" in r.json()["detail"]
    imposta(client, master, i, grado=10)
    assert tira([{"kind": "Abilità", "istanza_id": s, "mod": 1}, {"kind": "Abilità", "istanza_id": i, "mod": 1}]).status_code == 201
    # le skill della scheda non si allegano più; l'istanza di un altro PG nemmeno
    assert tira([{"kind": "Skill", "name": "Spada", "mod": 1}]).status_code == 422
    di_eric = dai_abilita(client, master, 2, "Atletica")["istanza_id"]
    r = tira([{"kind": "Abilità", "istanza_id": di_eric, "mod": 1}])
    assert r.status_code == 422 and "non conosce" in r.json()["detail"]
    assert tira([{"kind": "Abilità", "mod": 1}]).status_code == 422
    # il tiro rifiutato non è rimasto scritto
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(RollNodo)) == 4
    # nell'elenco dei tiri il nome è quello di adesso
    modifica(client, master, spada, nome="Spada Lunga")
    elenco = client.get("/api/table/rolls", headers=p1).json()
    assert elenco[-1]["mods"][0]["name"] == "Spada Lunga"


# ---------------------------------------------------------------- un PNG: l'uso registrato dal Master

def test_master_records_a_use_for_an_npc(client, master, p1):
    with SessionLocal() as db:
        png = Npc(name="Marta la Locandiera", level=3)
        db.add(png)
        db.commit()
        nid = png.id
    spada = nuova(client, master, "skill", "Spada")
    iid = dai(client, master, spada, tipo="npc", pid=nid, grado=6)["id"]
    r = client.post(f"{API}/istanze/{iid}/usi", json={"esito": "Disarma l'ubriaco"}, headers=master)
    assert r.status_code == 201, r.text
    assert (r.json()["uso"]["grado"], [n["nome"] for n in r.json()["uso"]["nodi"]]) == (6, ["Spada"])
    assert usi(client, master, iid)["usi"][0]["esito"] == "Disarma l'ubriaco"
    with SessionLocal() as db:
        assert db.get(PgAbilita, iid).usi == 1
        # le abilità di un PNG si preparano per il motore come quelle di un PG (nessuna meccanica: nessuna da usare)
        assert USO.per_motore(db, db.get(Npc, nid)) == []
    assert client.post(f"{API}/istanze/{iid}/usi", json={}, headers=p1).status_code == 403
    assert client.get(f"{API}/istanze/{iid}/usi", headers=p1).status_code == 403


# ---------------------------------------------------------------- SCHEMA §7: avvisi al posto dei blocchi

SPELL = {"name": "Getto d'Acqua", "effect": "Un getto che spinge via il bersaglio.", "origin": "grimorio",
         "spheres": [{"s": "Aqua", "role": "forma", "trav": False}], "level": 3, "meta": [], "combo": False,
         "env": {"zone": "", "ley": 0, "anti": False}, "risk": {"overcast": "auto", "protections": 0},
         "cost": None, "cd": None, "charId": "1", "assign": True,
         "mech": M(EFF("danno", F("incantesimo", tipo="Aqua")))}


def test_forge_no_longer_blocks_or_forces_on_missing_spheres(client, master):
    # punto 2: Kelvin non conosce Aqua. Prima serviva «forza»; ora si assegna, con un avviso
    r = client.post("/api/forge/preview", json={"kind": "spells", "draft": SPELL}, headers=master)
    assert r.status_code == 200, r.text
    pv = r.json()
    assert pv["first_bad"] == -1 and pv["steps"][-1] == ""  # nessun passo bloccato, nemmeno quello dell'assegnazione
    comp = pv["computed"]
    assert comp["avvisi"] == ["Kelvin non ha ancora studiato Aqua"]
    assert [(x["s"], x["has"], x["studiata"]) for x in comp["reqs"]] == [("Aqua", 0, False)]
    assert "missing" not in comp and "overcast_auto" not in comp
    r = client.post("/api/forge/entries", json={"kind": "spells", "draft": SPELL}, headers=master)
    assert r.status_code == 201, r.text
    entry = r.json()["entry"]
    assert entry["assigned_to"] == 1 and "forced" not in entry["data"]
    # la definizione porta livello di lancio ed efficacia calcolati dal wizard: servono al lancio
    a = una(cat(client, master), entry["abilita_id"])
    assert (a["livello_lancio"], a["efficacia"]) == (3, 3)
    # punto 3: assegnando dalla libreria a un altro PG, il grado è solo un'informazione
    dai(client, master, conoscenza(client, master, "Aqua"), pid=2, grado=5)
    pv = client.get(f"/api/forge/entries/{entry['id']}/assign-preview?char_id=2", headers=master).json()
    assert pv["issues"] == [] and pv["info"] == ["Aqua: complessivo 5, radice 5 (livello di lancio 3)"]
    pv3 = client.get(f"/api/forge/entries/{entry['id']}/assign-preview?char_id=3", headers=master).json()
    assert pv3["issues"] == [] and "non ha ancora studiato Aqua" in pv3["info"][0]
    r = client.post(f"/api/forge/entries/{entry['id']}/assign", json={"char_id": 3}, headers=master)  # senza «force»
    assert r.status_code == 200, r.text
    assert "combo_grade" not in client.get("/api/forge/meta", headers=master).json()


# ---------------------------------------------------------------- la revisione 0015

def tabelle() -> set[str]:
    with engine.connect() as conn:
        return set(inspect(conn).get_table_names())


def colonne(tabella: str) -> set[str]:
    with engine.connect() as conn:
        return {c["name"] for c in inspect(conn).get_columns(tabella)}


def test_revision_0015_back_and_forth_keeps_origins_and_mechanics(client, master):
    c = cat(client, master)
    dardo = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech=DARDO, sfere=[sfera(c, "Vis")], livello_lancio=4)["id"]
    eco = crea(client, master, tipo="incantesimo", nome="Eco", mech=M(
        EFF("danno", F("fissa", min=3), evento="dopo_abilita", trig={"abilita": "Saetta Arcana"}),
        EFF("stat_mod", lato="se", stat="STR", valore=10, turni=2),
        EFF("evoca", F("intervallo", min=5, max=9), lato="se", nome="Famiglio", hp=50, turni=3), etichette=["Vis"],
        fusione=["Saetta Arcana", "Attacco"], durata={"tipo": "mantenuto"}))["id"]
    veleno = dai_abilita(client, master, 1, "Morso Velenoso", AVVELENA_ALLEATO)["istanza_id"]
    sc = start(client, master, pg_ids=(1, 2))
    azione(client, master, sc, f"ist:{veleno}", bersagli=["p2"])
    with SessionLocal() as db:
        salvata = db.get(Abilita, eco).mech
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0014")
    engine.dispose()
    assert not TABELLE & tabelle()
    assert "origine_abilita" in colonne("status_istanza") and "origine_pg_abilita_id" not in colonne("status_istanza")
    assert not {"livello_lancio", "efficacia"} & colonne("abilita")
    from sqlalchemy import MetaData, Table
    with engine.connect() as conn:
        md = MetaData()
        si = Table("status_istanza", md, autoload_with=conn)
        ab = Table("abilita", md, autoload_with=conn)
        # per il programma di prima: il nome dell'abilità torna un testo, e le meccaniche tornano con nomi e codici
        assert conn.execute(select(si.c.origine_abilita).where(si.c.pg_id == 2)).scalar() == "Morso Velenoso"
        prima = conn.execute(select(ab.c.mech).where(ab.c.voce_id == eco)).scalar()
        assert prima["costi"][0]["risorsa"] == "MP" and prima["etichette"] == ["Vis"]
        assert prima["effetti"][0]["trigger"]["abilita"] == "Saetta Arcana" and prima["fusione"] == ["Saetta Arcana", "Attacco"]
        assert (prima["effetti"][1]["azione"]["stat"], prima["effetti"][2]["azione"]["nome"]) == ("STR", "Famiglio")
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0014", ultima_revisione()) and verifica(engine) == []
    assert TABELLE <= tabelle()
    with SessionLocal() as db:
        assert db.get(Abilita, eco).mech == salvata                 # la revisione le riporta ai riferimenti, identiche
        assert abilita.solo_riferimenti(db.get(Abilita, eco).mech) == []
        assert db.get(Abilita, dardo).livello_lancio is None        # colonna nuova: il valore di prima si è perso tornando indietro
        [r] = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 2)).all()
        # il nome scritto dal programma di prima non è un'istanza: non c'è nulla a cui collegarlo
        assert (r.veicolo, r.origine_pg_abilita_id) == ("abilita", None)
        assert db.scalar(select(func.count()).select_from(UsoAbilita)) == 0
    with engine.connect() as conn:
        fk = {f["name"]: f for f in inspect(conn).get_foreign_keys("status_istanza")}
        assert fk["fk_status_istanza_origine_pg_abilita_id_pg_abilita"]["options"].get("ondelete") == "SET NULL"
    engine.dispose()
    # eseguita due volte non cambia nulla
    from alembic.script import ScriptDirectory
    rev = ScriptDirectory.from_config(_config()).get_revision("0015").module
    with engine.begin() as conn:
        assert rev.traduci_meccaniche(conn)["cambiate"] == 0
    engine.dispose()


def test_engine_keys_abilities_by_id_not_by_name():
    """Due abilità del catalogo con lo stesso nome (un miracolo e un incantesimo, D34) non si confondono: ricariche,
    usi e contatori sono per chiave (D86: quella dell'abilità, il riferimento alla definizione), e una chiave del
    catalogo non si trova mai con il nome."""
    def ab(i, tipo):
        return {"id": f"ist:{i}", "istanza_id": i, "abilita_id": 100 + i, "nome": "Cura", "grado": 1, "efficacia": 1,
                "mech": {"v": 1, "tipo": tipo, "tiro_colpire": False, "cooldown": {"valore": 2, "unita": "turni"},
                         "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "cura"}, "formula": {"base": "fissa", "min": 5}}]}}
    a = E.combatant("a", "Aldo", "alleati", 100, abilita=[ab(1, "incantesimo"), ab(2, "miracolo")])
    a["hp"] = 50
    st = E.new_state([a, E.combatant("b", "Bruto", "nemici", 100)])
    st["ordine"] = ["a", "b"]
    assert E.ability(a, "Cura") is None and E.ability(a, "ist:2")["mech"]["tipo"] == "miracolo"
    E.act(st, {"attore": "a", "abilita": "ist:1", "bersagli": [], "forza": True})
    assert st["combattenti"]["a"]["cooldown"] == {"voce:101": 2}
    E.act(st, {"attore": "a", "abilita": "ist:2", "bersagli": [], "forza": True})  # l'altra «Cura» non è in ricarica
    assert set(st["combattenti"]["a"]["cooldown"]) == {"voce:101", "voce:102"}
    try:
        E.act(st, {"attore": "a", "abilita": "Cura", "bersagli": [], "forza": True})
        raise AssertionError("doveva rifiutare")
    except E.EngineError as ex:
        assert "solo le abilità del catalogo" in str(ex)


# I PG di esempio senza i titoli del seed: i loro bonus sono passive concesse (D82), e qui si contano le abilità.
pytestmark = pytest.mark.usefixtures("senza_esempi")


def test_with_scarto_the_effect_stops_at_the_casters_grade(client, master, p1):
    """D391 (Magic.txt, «Creare è libero, applicare no»; prova «Magia»): con lo scarto l'efficacia dell'effetto si
    ferma al grado più basso fra le sfere, minimo 1; senza scarto resta quella della definizione."""
    c = cat(client, master)
    bomba = crea(client, master, tipo="incantesimo", nome="Bomba", mech=DARDO, sfere=[sfera(c, "Vis")],
                 livello_lancio=5, efficacia=5)["id"]
    iid = dai(client, master, bomba, grado=1)["id"]
    body = {"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem"}}
    # Vis non studiata: grado 0, l'effetto è irrisorio ma non nullo
    p = client.post("/api/characters/1/abilita/anteprima", json=body, headers=p1).json()["paradigma"]
    assert p["efficacia"] == 1 and "Scarto: l'effetto si ferma al grado 1 (efficacia 5 → 1)." in p["note"]
    vis = dai(client, master, conoscenza(client, master, "Vis"), grado=2)["id"]
    r = client.post("/api/characters/1/abilita", json=body, headers=p1)
    assert r.status_code == 200, r.text
    assert "Scarto: l'effetto si ferma al grado 2 (efficacia 5 → 2)." in r.json()["eventi"]
    # al livello richiesto non c'è scarto: l'efficacia è quella della definizione
    imposta(client, master, vis, grado=5)
    p = client.post("/api/characters/1/abilita/anteprima", json=body, headers=p1).json()["paradigma"]
    assert p["efficacia"] == 5 and not any(n.startswith("Scarto:") for n in p["note"])
