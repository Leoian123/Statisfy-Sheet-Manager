"""Passo 8 della migrazione a entità: i modificatori e la funzione unica di calcolo
(docs/migrazione/SCHEMA.md §3.8; DECISIONI.md D9, D17, D25, D27, D33, D50, D53, D57; docs/migrazione/PASSO8.md).

- la funzione unica: base → `imposta` (attivo su passivo, poi l'ultimo attivato) → `+ Σ somma` → `× (1 + Σ aumenta)`,
  con `explain` di applicati e scartati; **i test di D17 alla lettera**, con LCK 1500, usando una specializzazione come
  passiva e gli status come attivi;
- la tabella `modificatore`: una fonte sola, un bersaglio solo e coerente, tutto per id; i vincoli del database;
- le fonti di un portatore: status (con gli stack e l'intensità dell'istanza, e l'eredità dal genitore),
  specializzazioni, e il punto di aggancio per le voci possedute come tratto (passi 9–11);
- ciò che è passato sui modificatori: il malus e il bonus della morte, la potenza dei miracoli, lo status «Modifica»;
- chi legge: totali, derivate, massimi delle risorse, potenza, il motore e lo scontro;
- gli editor (status e specializzazione), la richiesta di specializzazione;
- la revisione 0017, avanti e indietro."""
import pytest
from alembic import command
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import calcolo, catalogo, config, modificatori as MOD, rules
from app import concessioni as CONC
from app import engine as E
from app import status as ST
from app.db import SessionLocal, engine
from app.models import Character, Modificatore, Particolarita, Statistica, Status, StatusIstanza, Voce, VoceFlag
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from conftest import senza_titoli_di_esempio
from test_engine import ab, base_state, use
from test_passo7a import cat, crea, dio
from test_passo7b import conosciute, dai, nodo, nuova, scheda
from test_passo7d import CURA, chiedi, decidi, contesto, fede, miracolo

S = "/api/status"
A = "/api/abilita"


# ---------------------------------------------------------------- aiuti

def pg_id(client, h, nome: str) -> int:
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == nome)


def voc(client, h) -> dict:
    r = client.get("/api/catalogo/modificatori", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def stat_id(client, h, codice: str) -> int:
    return next(s["id"] for s in voc(client, h)["statistiche"] if s["codice"] == codice)


def ris_id(client, h, codice: str) -> int:
    return next(r["id"] for r in voc(client, h)["risorse"] if r["codice"] == codice)


def nuovo_status(client, h, nome, mods, atteso=201, **campi) -> dict:
    """D82, D112: uno status non porta modificatori. Con il gesto «aggiungi un bonus» nasce l'abilità passiva che
    porta le righe (qui prende il nome dello status) e lo status la concede in modo vincolato."""
    bonus = {"bonus": [{"modificatori": mods}]} if mods else {}
    r = client.post(S, json={"nome": nome, "polarita": "buono", **bonus, **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def status_di(risposta: dict, sid: int | None = None) -> dict:
    return next(s for s in risposta["status"] if s["id"] == (sid if sid is not None else risposta["id"]))


def applica(client, h, pid, status, tipo="pg", **kw) -> int:
    """Il Master dà lo status: ritorna l'id dell'istanza appena nata."""
    r = client.post(f"{S}/portatori/{tipo}/{pid}", json={"status": status, "perenne": True, **kw}, headers=h)
    assert r.status_code == 201, r.text
    return max(x["id"] for x in r.json()["status"])


def togli(client, h, istanza: int) -> None:
    assert client.delete(f"{S}/istanze/{istanza}", headers=h).status_code == 200


def derivata(c: dict, chiave: str) -> dict:
    return next(d for d in c["derived"] if d["key"] == chiave)


def riga(c: dict, codice: str) -> dict:
    return next(s for s in c["stats"] if s["code"] == codice)


def imposta_stat(client, master, pid: int, codice: str, valore: float) -> None:
    """Porta il totale di una statistica a `valore` (tutto nella colonna «iniziale»)."""
    c = scheda(client, master, pid)
    stats = [{**s, "iniziale": valore, "creazione": 0, "investiti": 0, "levelup": 0, "altro": 0, "titoli": 0}
             if s["code"] == codice else s for s in c["stats"]]
    r = client.patch(f"/api/characters/{pid}", json={"stats": stats}, headers=master)
    assert r.status_code == 200, r.text


def specializza(client, h, iid, mods, atteso=201, mech=None) -> dict:
    r = client.post(f"{A}/istanze/{iid}/specializzazioni", json={"mech": mech or {}, "modificatori": mods}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def skill_al_grado_x(client, master, pid, nome="Gioco d'azzardo") -> int:
    return dai(client, master, nuova(client, master, "skill", nome), pid=pid, grado=10)["id"]


def div(valore) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "parametro": "divisore", "tipo": "imposta", "valore": valore}


def pct_fortuna(valore) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "tipo": "aumenta", "valore": valore}


# ---------------------------------------------------------------- la funzione unica, senza database

def m(tipo, valore, fonte="attiva", ordine=0, nome="x") -> dict:
    return {"tipo": tipo, "valore": valore, "fonte": fonte, "ordine": ["", ordine], "origine": {"tipo": "status", "nome": nome}}


def test_single_function_order_and_explain():
    assert calcolo.calcola(100)["valore"] == 100 and calcolo.calcola(100, [])["applicati"] == []
    # base → imposta → + somma → × (1 + Σ aumenta): le percentuali si sommano e si applicano una volta sola
    e = calcolo.calcola(100, [m("aumenta", 20), m("somma", 5), m("imposta", 50), m("aumenta", 30)])
    assert e["valore"] == pytest.approx((50 + 5) * 1.5) and e["imposta"]["valore"] == 50
    assert [x["tipo"] for x in e["applicati"]] == ["imposta", "somma", "aumenta", "aumenta"] and e["scartati"] == []
    # nessun tetto, e una percentuale negativa oltre il 100% non viene fermata
    assert calcolo.calcola(10, [m("aumenta", 5000)])["valore"] == 510
    assert calcolo.calcola(10, [m("aumenta", -150)])["valore"] == -5
    # un attivo prevale su un passivo, qualunque sia l'ordine in cui sono nati
    e = calcolo.calcola(100, [m("imposta", 1, "attiva", 1, "All In"), m("imposta", 50, "passiva", 9, "Re dei Giochi")])
    assert e["valore"] == 1
    [s] = e["scartati"]
    assert calcolo.nome_di(s) == "Re dei Giochi" and s["motivo"] == "un effetto attivo prevale su uno passivo: All In"
    # a parità di fonte vince l'ultimo attivato
    e = calcolo.calcola(100, [m("imposta", 1, "attiva", 1, "primo"), m("imposta", 10, "attiva", 2, "secondo")])
    assert e["valore"] == 10 and e["scartati"][0]["motivo"] == "vince l'ultimo attivato: secondo"
    e = calcolo.calcola(100, [m("imposta", 7, "passiva", 3, "tardi"), m("imposta", 9, "passiva", 2, "presto")])
    assert e["valore"] == 7
    # un imposta non annulla somme e percentuali: è il punto di partenza
    sp = calcolo.spiega(calcolo.calcola(100, [m("imposta", 0), m("somma", 10), m("aumenta", 100)]))
    assert (sp["base"], sp["valore"]) == (100, 20) and [x["effetto"] for x in sp["applicati"]] == ["= 0", "+10", "+100%"]


def test_status_rows_follow_stacks_and_instance_value():
    righe = [{"id": 1, "tipo": "aumenta", "bersaglio_tipo": "statistica", "statistica_id": 3, "valore": -10},
             {"id": 2, "tipo": "imposta", "bersaglio_tipo": "derivata", "derivata": "evasione", "valore": 5},
             {"id": 3, "tipo": "aumenta", "bersaglio_tipo": "potenza", "valore": None}]
    a, b, c = calcolo.da_status(righe, nome="Debolezza", status_id=9, stack=3, valore=40, ordine=["t", 1])
    assert (a["valore"], a["origine"]["nome"], a["fonte"]) == (-30, "Debolezza ×3", "attiva")   # per ogni stack (D57)
    assert b["valore"] == 5                                                                   # un imposta non si moltiplica
    assert (c["valore"], c["origine"]["nome"]) == (40, "Debolezza")                           # l'intensità dell'istanza, com'è
    # ciò che lo scontro ricalcola da solo: gli status sul valore finale di una derivata e sulla potenza
    assert [calcolo.vivo(x) for x in (a, b, c)] == [False, True, True]
    assert calcolo.senza_vivi([a, b, c]) == [a]
    assert calcolo.per_potenza([c], 77) == [c] and calcolo.per_statistica([a, b, c], 3) == [a]
    spec = {**c, "istanza_id": 5, "origine": {"tipo": "specializzazione", "nome": "s"}}
    assert calcolo.per_potenza([spec], 77, 5) == [spec] and calcolo.per_potenza([spec], 77, 6) == []


def test_derived_formulas_declare_their_parameters():
    """SCHEMA §3.8: `bonusFortuna(divisore=100)`, e la formula legge il parametro già modificato."""
    assert rules.DERIVATE["bonusFortuna"]["parametri"] == {"divisore": 100}
    assert rules.DERIVATE["evasione"]["parametri"] == {"divisore": 20} and rules.DERIVATE["carico"]["parametri"] == {}
    c = {"stats": [{"code": "LCK", "iniziale": 1500, "stat_id": 9, "flags": ["fortuna"]}, {"code": "DEX", "iniziale": 100, "stat_id": 2}]}
    d = {x["key"]: x for x in rules.derived(c)}
    assert d["bonusFortuna"]["value"] == 15 and "modificatori" not in d["bonusFortuna"]
    re = {**m("imposta", 50, "passiva", 1, "Re dei Giochi"), "bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "parametro": "divisore"}
    d = {x["key"]: x for x in rules.derived(rules.con_modificatori(c, [re]))}
    assert d["bonusFortuna"]["value"] == 30
    assert (d["bonusFortuna"]["formula"], d["bonusFortuna"]["explain"]) == ("LCK / 50", "1500 / 50")
    assert d["bonusFortuna"]["modificatori"]["applicati"][0] | {"parametro": "divisore", "effetto": "= 50"} == d["bonusFortuna"]["modificatori"]["applicati"][0]
    assert d["evasione"]["value"] == 80   # (100 + 1500) / 20: un'altra derivata non è toccata
    # un divisore portato a zero non rompe nulla
    zero = {**m("somma", -100, "attiva", 1), "bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "parametro": "divisore"}
    assert {x["key"]: x for x in rules.derived(rules.con_modificatori(c, [zero]))}["bonusFortuna"]["value"] == 0


def test_stat_total_keeps_item_and_title_bonuses_under_an_imposta():
    """D25: i bonus fissi (la colonna «Oggetti» e, dal passo 9, i `somma` dei titoli posseduti) si sommano dopo un
    `imposta`, che non li cancella. Un valore scritto nella colonna «Titoli» non conta più (D21)."""
    row = {"code": "STR", "stat_id": 1, "iniziale": 100, "levelup": 20, "titoli": 13, "oggetti": 7}
    assert rules.stat_total(row) == 127 and rules.stat_spiegazione(row) is None
    titolo = {**m("somma", 13, "passiva", nome="Ammazzadraghi"), "bersaglio_tipo": "statistica", "statistica_id": 1,
              "origine": {"tipo": "abilita", "nome": "Ammazzadraghi", "fonte_tipo": "titolo"}}
    mods = [titolo, {**m("imposta", 50), "bersaglio_tipo": "statistica", "statistica_id": 1},
            {**m("aumenta", 10), "bersaglio_tipo": "statistica", "statistica_id": 1}]
    [r] = rules.con_modificatori({"stats": [row]}, mods)["stats"]
    assert rules.stat_total(r) == pytest.approx((50 + 13 + 7) * 1.1) and r["titoli"] == 13  # la colonna calcolata
    sp = rules.stat_spiegazione(r)
    assert sp["base"] == 120 and sorted(x["nome"] for x in sp["applicati"]) == sorted(["x", "Ammazzadraghi", "Oggetti", "x"])


# ---------------------------------------------------------------- D17: i test alla lettera (LCK 1500, base LCK / 100)

def test_d17_cases_with_statuses_and_a_general_passive(client, master):
    """Passiva = una passiva generale del catalogo posseduta dal personaggio (D105: il Bonus Fortuna è un numero della
    scheda, una specializzazione non lo porta); attivi = status del catalogo. Nessun caso speciale per nome: sono
    solo righe di `modificatore`."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1500)
    bf = lambda: derivata(scheda(client, master, did), "bonusFortuna")  # noqa: E731
    # nessun modificatore → 15
    assert bf()["value"] == 15 and "modificatori" not in bf()
    # passiva «Re dei Giochi» (imposta divisore 50) → 30
    iid = skill_al_grado_x(client, master, did)
    assert "passiva generale" in specializza(client, master, iid, [div(50)], atteso=422)["detail"]     # D105
    dai(client, master, nuova(client, master, "passiva", "Gioco d'azzardo vinto", modificatori=[div(50)]), pid=did)
    assert bf()["value"] == 30 and bf()["formula"] == "LCK / 50"
    # più «All In» (imposta divisore 1, attivo) → 1500, con la passiva scartata. Dal passo 9 lo status «All In» c'è
    # già nel catalogo (tests/test_passo9.py lo prova con il titolo vero): qui uno status uguale con un altro nome
    all_in = nuovo_status(client, master, "Tutto o niente", [div(1)])["id"]
    ist = applica(client, master, did, all_in)
    d = bf()
    assert d["value"] == 1500
    [scartata] = d["modificatori"]["scartati"]
    assert (scartata["origine"], scartata["fonte"], scartata["valore"]) == ("abilita", "passiva", 50)
    assert scartata["motivo"] == "un effetto attivo prevale su uno passivo: Tutto o niente"
    assert [(x["nome"], x["fonte"], x["effetto"]) for x in d["modificatori"]["applicati"]] == [("Tutto o niente", "attiva", "= 1")]
    # «All In» scade → 30
    togli(client, master, ist)
    assert bf()["value"] == 30
    # passiva più due status +20% e +30% → 45
    piu20 = nuovo_status(client, master, "Fortuna +20", [pct_fortuna(20)])["id"]
    piu30 = nuovo_status(client, master, "Fortuna +30", [pct_fortuna(30)])["id"]
    a, b = applica(client, master, did, piu20), applica(client, master, did, piu30)
    assert bf()["value"] == 45
    togli(client, master, a), togli(client, master, b)
    # «All In» più un +50% → 2250
    piu50 = nuovo_status(client, master, "Fortuna +50", [pct_fortuna(50)])["id"]
    ist, c = applica(client, master, did, all_in), applica(client, master, did, piu50)
    assert bf()["value"] == 2250
    togli(client, master, ist), togli(client, master, c)
    # due status attivi che impostano il divisore a 1 e poi a 10 → vince il secondo: 150
    dieci = nuovo_status(client, master, "Azzardo prudente", [div(10)])["id"]
    applica(client, master, did, all_in), applica(client, master, did, dieci)
    d = bf()
    assert d["value"] == 150
    assert {(x["nome"], x["motivo"]) for x in d["modificatori"]["scartati"]} == {
        ("Tutto o niente", "vince l'ultimo attivato: Azzardo prudente"),
        ("Gioco d'azzardo vinto", "un effetto attivo prevale su uno passivo: Azzardo prudente")}
    # il tiro sulla Fortuna lo vede: il Bonus Fortuna è quello della scheda
    assert scheda(client, master, did)["totals"]["LCK"] == 1500


# ---------------------------------------------------------------- la tabella: vincoli del database

def test_database_refuses_incoherent_rows(client, master):
    with SessionLocal() as db:
        st = db.scalar(select(Status.voce_id).order_by(Status.voce_id))
        stat = db.scalar(select(Statistica.voce_id).order_by(Statistica.voce_id))

        def rifiutata(**campi) -> bool:
            db.add(Modificatore(**{"tipo": "somma", "fonte": "attiva", "valore": 1, **campi}))
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                return True
            db.rollback()
            return False
        buona = {"voce_id": st, "bersaglio_tipo": "statistica", "statistica_id": stat}
        assert not rifiutata(**buona)
        assert rifiutata(**{**buona, "voce_id": None})                                    # nessuna fonte
        assert rifiutata(**{**buona, "statistica_id": None})                              # nessun bersaglio
        assert rifiutata(**{**buona, "derivata": "evasione"})                             # due bersagli
        assert rifiutata(**{**buona, "bersaglio_tipo": "potenza"})                        # bersaglio non coerente
        assert rifiutata(**{**buona, "bersaglio_tipo": "derivata", "statistica_id": None})  # derivata senza chiave
        assert rifiutata(**{**buona, "tipo": "moltiplica"}) and rifiutata(**{**buona, "fonte": "sempre"})
        assert rifiutata(**{**buona, "bersaglio_tipo": "altro"})
        assert rifiutata(**{**buona, "statistica_id": 10 ** 6})                           # foreign key
        assert rifiutata(voce_id=None, particolarita_id=10 ** 6, bersaglio_tipo="statistica", statistica_id=stat)
        assert not rifiutata(voce_id=st, bersaglio_tipo="potenza", valore=None)           # tutti i miracoli, valore dell'istanza
    with engine.connect() as conn:
        fk = {f["name"]: f for f in inspect(conn).get_foreign_keys("modificatore")}
        assert fk["fk_modificatore_particolarita_id_particolarita"]["options"].get("ondelete") == "CASCADE"
        assert {f["referred_table"] for f in fk.values()} == {"voce", "particolarita", "abilita", "statistica", "risorsa",
                                                                 "status"}  # `status_id`: D112, revisione 0032


# ---------------------------------------------------------------- l'editor degli status

def test_status_editor_writes_rows_by_id(client, master, p1):
    assert client.get("/api/catalogo/modificatori", headers=p1).status_code == 403
    v = voc(client, master)
    assert [t["v"] for t in v["tipi"]] == ["imposta", "somma", "aumenta"]
    assert [b["v"] for b in v["bersagli"]] == ["statistica", "derivata", "risorsa_max", "potenza", "usi_ricarica",
                                             "costo", "intensita_status"]  # gli ultimi due: D112
    assert {"chiave": "bonusFortuna", "nome": "Bonus Fortuna sui tiri", "parametri": [{"nome": "divisore", "predefinito": 100}]} in v["derivate"]
    assert [s["codice"] for s in v["statistiche"]][:4] == ["STR", "DEX", "VIT", "INT"] and {r["codice"] for r in v["risorse"]} >= {"HP", "MP", "SP"}
    s_str, hp = stat_id(client, master, "STR"), ris_id(client, master, "HP")
    r = nuovo_status(client, master, "Furia", [
        {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "aumenta", "valore": 20},
        {"bersaglio_tipo": "risorsa_max", "risorsa_id": hp, "tipo": "somma", "valore": 50},
        {"bersaglio_tipo": "derivata", "derivata": "evasione", "tipo": "aumenta", "valore": None},
        {"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": None}])
    st = status_di(r)
    assert [x["testo"] for x in st["modificatori"]] == ["STR +20%", "HP max +50", "Evasione +valore%", "Potenza dei miracoli +valore%"]
    assert {x["fonte"] for x in st["modificatori"]} == {"passiva"} and st["modificatori_ereditati"] == []
    # D112: le righe sono dell'abilità passiva che lo status concede in modo vincolato; lo status le mostra ricomposte
    [conc] = st["concessioni"]
    passiva = conc["oggetto_id"]
    assert (conc["oggetto"], conc["oggetto_sottotipo"], conc["vincolata"]) == ("Furia", "passiva", True)
    assert {x["passiva"]["id"] for x in st["modificatori"]} == {passiva}
    ids = [x["id"] for x in st["modificatori"]]
    # sullo status non si scrivono: 422 con la spiegazione (D82)
    nuova_riga = {"bersaglio_tipo": "derivata", "derivata": "carico", "tipo": "somma", "valore": 10}
    r = client.patch(f"{S}/{st['id']}", headers=master, json={"modificatori": [nuova_riga]})
    assert r.status_code == 422 and "non porta modificatori diretti" in r.json()["detail"] and "bonus" in r.json()["detail"]
    assert client.patch(f"{S}/{st['id']}", headers=master, json={"modificatori": []}).status_code == 200  # vuoto: nulla da rifiutare
    # si correggono sulla passiva: una riga indicata con il suo id resta quella e cambia; quelle non più indicate
    # spariscono; una senza id nasce
    r = client.patch(f"{A}/{passiva}", headers=master, json={"modificatori": [
        {"id": ids[0], "bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "aumenta", "valore": 25}, nuova_riga]})
    assert r.status_code == 200, r.text
    r = client.get(S, headers=master)
    dopo = status_di(r.json(), st["id"])["modificatori"]
    assert [(x["id"] == ids[0], x["testo"]) for x in dopo] == [(True, "STR +25%"), (False, "Carico massimo +10")]
    # gli altri campi dello status non toccano ciò che concede
    assert status_di(r.json(), st["id"])["nome"] == "Furia"
    r = client.patch(f"{S}/{st['id']}", headers=master, json={"descrizione": "Rabbia cieca"})
    assert len(status_di(r.json(), st["id"])["modificatori"]) == 2
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id == st["id"])) == 0
        righe = list(db.scalars(select(Modificatore).where(Modificatore.voce_id == passiva).order_by(Modificatore.id)))
        assert [(x.statistica_id, x.derivata, x.particolarita_id, x.fonte) for x in righe] == [(s_str, None, None, "passiva"), (None, "carico", None, "passiva")]


@pytest.mark.parametrize("riga_, atteso", [
    ({"bersaglio_tipo": "derivata", "derivata": "fascino", "tipo": "somma", "valore": 1}, "si sceglie dall'elenco"),
    ({"bersaglio_tipo": "derivata", "derivata": "carico", "parametro": "divisore", "tipo": "imposta", "valore": 5}, "non ha il parametro"),
    ({"bersaglio_tipo": "derivata", "derivata": "evasione", "parametro": "divisore", "tipo": "imposta", "valore": 0}, "divisore non può essere 0"),
    ({"bersaglio_tipo": "statistica", "statistica_id": 10 ** 6, "tipo": "somma", "valore": 1}, "non è nel catalogo"),
    ({"bersaglio_tipo": "statistica", "tipo": "somma", "valore": 1}, "si indica con il suo id"),
    ({"bersaglio_tipo": "risorsa_max", "risorsa_id": 10 ** 6, "tipo": "somma", "valore": 1}, "non è nel catalogo"),
    ({"bersaglio_tipo": "potenza", "abilita_id": 10 ** 6, "tipo": "aumenta", "valore": 1}, "miracolo del catalogo"),
])
def test_status_editor_refuses_bad_rows(client, master, riga_, atteso):
    r = nuovo_status(client, master, "Storto", [riga_], atteso=422)
    assert atteso in r["detail"], r["detail"]
    with SessionLocal() as db:  # rifiutato tutto: nemmeno lo status è nato
        assert catalogo.trova(db, "status", "Storto") is None


def test_status_editor_refuses_unknown_shapes_and_duplicates(client, master):
    s = stat_id(client, master, "STR")
    una = {"bersaglio_tipo": "statistica", "statistica_id": s, "tipo": "somma", "valore": 1}
    assert "due righe uguali" in nuovo_status(client, master, "Doppio", [una, {**una, "valore": 2}], atteso=422)["detail"]
    assert client.post(S, json={"nome": "X", "polarita": "buono", "modificatori": [{**una, "fonte": "passiva"}]}, headers=master).status_code == 422
    assert client.post(S, json={"nome": "X", "polarita": "buono", "modificatori": [{**una, "tipo": "moltiplica"}]}, headers=master).status_code == 422
    # potenza di un'abilità che non è un miracolo: rifiutata
    spada = nuova(client, master, "skill", "Spada")
    r = nuovo_status(client, master, "Y", [{"bersaglio_tipo": "potenza", "abilita_id": spada, "tipo": "aumenta", "valore": 1}], atteso=422)
    assert "miracolo del catalogo" in r["detail"]


def test_a_derived_status_inherits_the_modifiers_of_its_parent(client, master):
    kid = pg_id(client, master, "Kelvin")
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, master, kid)["totals"]["STR"]
    madre = nuovo_status(client, master, "Furia", [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "aumenta", "valore": 10}])["id"]
    figlia = nuovo_status(client, master, "Furia cieca", [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5}],
                          parent_id=madre)
    st = status_di(figlia)
    assert [x["testo"] for x in st["modificatori"]] == ["STR +5"]
    assert [(x["testo"], x["da_id"]) for x in st["modificatori_ereditati"]] == [("STR +10%", madre)]
    applica(client, master, kid, st["id"])
    c = scheda(client, master, kid)
    assert c["totals"]["STR"] == pytest.approx((prima + 5) * 1.1)
    assert [x["effetto"] for x in riga(c, "STR")["modificatori"]["applicati"] if x["origine"] == "status"] == ["+5", "+10%"]
    # il motore riceve le stesse righe con la definizione
    with SessionLocal() as db:
        d = ST.definizione(ST.per_scontro(db), st["id"])
        assert [(x["tipo"], x["valore"]) for x in d["modificatori"]] == [("aumenta", 10), ("somma", 5)]


# ---------------------------------------------------------------- statistiche, massimi, derivate sulla scheda

def test_status_changes_totals_maxima_and_derived_and_explains_it(client, master, p1):
    senza_titoli_di_esempio()  # passo 9: senza i titoli di esempio la VIT di Kelvin non ha altri modificatori
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    vit, hp = stat_id(client, master, "VIT"), ris_id(client, master, "HP")
    assert "modificatori" not in riga(prima, "VIT")
    sid = nuovo_status(client, master, "Tempra", [
        {"bersaglio_tipo": "statistica", "statistica_id": vit, "tipo": "aumenta", "valore": 10},
        {"bersaglio_tipo": "risorsa_max", "risorsa_id": hp, "tipo": "somma", "valore": 100},
        {"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "somma", "valore": 5}])["id"]
    ist = applica(client, master, kid, sid, stack=2)
    c = scheda(client, p1, kid)
    v0, v1 = prima["totals"]["VIT"], c["totals"]["VIT"]
    assert v1 == pytest.approx(v0 * 1.2)                                   # due stack: +20%
    sp = riga(c, "VIT")["modificatori"]
    # D112: il bonus porta il nome dell'abilità passiva e, sotto, lo status che la concede con i suoi stack
    assert sp["valore"] == pytest.approx(v1) and [(x["nome"], x["concessa_da"], x["concessa_da_tipo"], x["effetto"])
                                                  for x in sp["applicati"] if x["origine"] == "status"] == [
        ("Tempra", "Tempra ×2", "status", "+20%")]
    assert riga(c, "VIT")["total"] == v1 and "mods" not in riga(c, "VIT") and "stat_id" not in riga(c, "VIT")
    # il massimo degli HP: la formula legge la VIT modificata, poi il bonus fisso dello status (per stack)
    hp_max = lambda x: next(r for r in x["risorse"] if r["codice"] == "HP")["max"]  # noqa: E731
    assert hp_max(c) == pytest.approx(hp_max(prima) + (v1 - v0) * 15 + 200)
    assert derivata(c, "hp")["value"] == pytest.approx(hp_max(c))
    assert [x["effetto"] for x in derivata(c, "hp")["modificatori"]["applicati"] if x["origine"] == "status"] == ["+200"]
    assert derivata(c, "precisione")["value"] == pytest.approx(derivata(prima, "precisione")["value"] + 10)
    # le derivate che leggono la VIT la leggono modificata, senza una spiegazione propria
    assert derivata(c, "resVeleni")["value"] == pytest.approx(v1 / 5) and "modificatori" not in derivata(c, "resVeleni")
    togli(client, master, ist)
    dopo = scheda(client, p1, kid)
    assert dopo["totals"] == prima["totals"] and dopo["derived"] == prima["derived"] and "modificatori" not in riga(dopo, "VIT")


def test_a_hidden_status_acts_but_the_player_does_not_read_its_name(client, master, p1):
    """D53: uno status nascosto cambia i numeri; il suo nome nella spiegazione lo legge solo il Master."""
    kid = pg_id(client, master, "Kelvin")
    s_str = stat_id(client, master, "STR")
    sid = nuovo_status(client, master, "Maledizione segreta", [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "aumenta", "valore": -50}])["id"]
    prima = scheda(client, p1, kid)["totals"]["STR"]
    applica(client, master, kid, sid, visibile=False)
    del_master, del_giocatore = scheda(client, master, kid), scheda(client, p1, kid)
    assert del_giocatore["totals"]["STR"] == del_master["totals"]["STR"] == pytest.approx(prima / 2)
    [vede] = [x for x in riga(del_master, "STR")["modificatori"]["applicati"] if x["origine"] == "status"]
    [non_vede] = [x for x in riga(del_giocatore, "STR")["modificatori"]["applicati"] if x["origine"] == "status"]
    assert vede["nome"] == "Maledizione segreta" and vede["origine_id"] == sid
    assert (non_vede["nome"], non_vede["origine_id"], non_vede["effetto"]) == ("Effetto nascosto", None, "−50%")
    assert "Maledizione" not in str(del_giocatore)


# ---------------------------------------------------------------- la morte (D50, D57, D58)

def test_death_malus_lowers_every_stat_and_stacks(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    assert prima["level"] > 2                                              # non protetto
    r = client.post(f"/api/characters/{kid}/death", json={"respawn": "checkpoint", "hubris": False}, headers=p1)
    assert r.status_code == 200, r.text
    una = r.json()
    for codice, v in prima["totals"].items():
        assert una["totals"][codice] == pytest.approx(v * 0.9), codice        # −10% a tutte le statistiche
    assert [(x["nome"], x["concessa_da"]) for x in riga(una, "STR")["modificatori"]["applicati"] if x["origine"] == "status"] == [
        ("Corpo provato dalla morte", "Debolezza post-mortem")]  # D112: l'abilità passiva, e lo status che la concede
    # il bonus della morte: +50 al Bonus EXP (la INT è scesa del 10%)
    assert derivata(una, "bonusExp")["value"] == pytest.approx(prima["totals"]["INT"] * 0.9 / 20 + 50)
    # si rinasce con la metà dei massimi di adesso, cioè di chi è indebolito
    assert una["resources"]["hp"] == round(next(x for x in una["risorse"] if x["codice"] == "HP")["max"] / 2)
    assert next(x for x in una["risorse"] if x["codice"] == "HP")["max"] < next(x for x in prima["risorse"] if x["codice"] == "HP")["max"]
    client.patch(f"/api/characters/{kid}", json={"level": prima["level"]}, headers=master)
    due = client.post(f"/api/characters/{kid}/death", json={"respawn": "here", "hubris": False}, headers=p1).json()
    for codice, v in prima["totals"].items():
        assert due["totals"][codice] == pytest.approx(v * 0.8), codice        # D57: due morti, −20%
    assert [(x["nome"], x["concessa_da"]) for x in riga(due, "STR")["modificatori"]["applicati"] if x["origine"] == "status"] == [
        ("Corpo provato dalla morte", "Debolezza post-mortem ×2")]
    assert derivata(due, "bonusExp")["value"] == pytest.approx(prima["totals"]["INT"] * 0.8 / 20 + 50)   # D58: il bonus non si somma
    for res in due["risorse"]:                                              # nessuna risorsa oltre il suo nuovo massimo
        assert res["value"] <= res["max"] + 1e-9


def test_seed_of_death_modifiers_equals_the_revision_and_covers_new_statistics(client, master):
    def passiva_di(db, flag: str) -> int:
        """D112: i modificatori di uno status della morte sono dell'abilità passiva che concede in modo vincolato."""
        sid = db.scalar(select(VoceFlag.voce_id).where(VoceFlag.flag == flag))
        [c] = [x for x in CONC.di_fonti(db, [sid])[sid] if x["modificatori"]]
        assert c["vincolata"] and c["oggetto"] == MOD.SEED_PASSIVE_MORTE[flag]["nome"]
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id == sid)) == 0
        return c["oggetto_id"]
    with SessionLocal() as db:
        malus, bonus = passiva_di(db, "malus_morte"), passiva_di(db, "bonus_morte")
        tutte = set(db.scalars(select(Statistica.voce_id)))
        righe = list(db.scalars(select(Modificatore).where(Modificatore.voce_id == malus)))
        assert {x.statistica_id for x in righe} == tutte and {(x.tipo, x.fonte, x.valore) for x in righe} == {("aumenta", "passiva", -10.0)}
        [b] = db.scalars(select(Modificatore).where(Modificatore.voce_id == bonus)).all()
        assert (b.bersaglio_tipo, b.derivata, b.parametro, b.tipo, b.valore) == ("derivata", "bonusExp", None, "somma", 50.0)
    # una statistica creata dopo entra da sola in «tutte le statistiche»
    r = client.post("/api/catalogo/statistiche", json={"codice": "CAR", "nome": "Carisma nuovo"}, headers=master)
    assert r.status_code == 201, r.text
    with SessionLocal() as db:
        nuova_ = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "CAR"))
        [x] = db.scalars(select(Modificatore).where(Modificatore.voce_id == malus, Modificatore.statistica_id == nuova_)).all()
        assert (x.tipo, x.valore) == ("aumenta", -10.0)
        # ma non in uno status che ne modifica solo alcune
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.statistica_id == nuova_)) == 1


# ---------------------------------------------------------------- specializzazioni (D33)

def test_a_specialization_acts_through_modifiers(client, master, p1):
    """Una specializzazione può essere fatta di soli modificatori (D33), e modifica solo ciò che un'azione legge per
    chi agisce con il suo nodo (D105): qui il critico. Statistiche e massimi li rifiuta (tests/test_d105_d106.py)."""
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    iid = skill_al_grado_x(client, master, kid, "Spada")
    s_str, sp = stat_id(client, master, "STR"), ris_id(client, master, "SP")
    for vietata in ({"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5},
                    {"bersaglio_tipo": "risorsa_max", "risorsa_id": sp, "tipo": "aumenta", "valore": 10}):
        assert "passiva generale" in specializza(client, master, iid, [vietata], atteso=422)["detail"]
    r = specializza(client, master, iid, [
        {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 5},
        {"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "aumenta", "valore": 10}])
    spec = nodo(r, iid)["specializzazioni"][0]
    assert spec["mech"] == {"v": 1, "effetti": [], "interazioni": [], "rider": [], "etichette": []}   # solo modificatori
    assert [x["testo"] for x in spec["modificatori"]] == ["Prob. critico +5", "Precisione +10%"]
    assert {x["fonte"] for x in spec["modificatori"]} == {"passiva"} and {x["non_ammesso"] for x in spec["modificatori"]} == {None}
    assert nodo(r, iid)["grado"] == 10 and nodo(r, iid)["cicli_chiusi"] == 1              # ha chiuso il ciclo e resta a X (D62)
    c = scheda(client, p1, kid)
    assert c["totals"] == prima["totals"]                                                  # la scheda non cambia (D100)
    [m_] = [x for x in derivata(c, "critico")["modificatori"]["scartati"] if x["origine"] == "specializzazione"]
    assert (m_["nome"], m_["fonte"], m_["effetto"]) == ("Spada: specializzazione del ciclo 1", "passiva", "+5")
    # si corregge: le righe diventano quelle indicate
    r = client.patch(f"{A}/particolarita/{spec['id']}", headers=master,
                     json={"modificatori": [{"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 8}]})
    assert r.status_code == 200, r.text
    assert [x["effetto"] for x in derivata(scheda(client, p1, kid), "critico")["modificatori"]["scartati"]] == ["+8"]
    r = client.patch(f"{A}/particolarita/{spec['id']}", headers=master,
                     json={"modificatori": [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 8}]})
    assert r.status_code == 422 and "passiva generale" in r.json()["detail"]
    # senza più nulla non resta una specializzazione vuota
    r = client.patch(f"{A}/particolarita/{spec['id']}", headers=master, json={"modificatori": []})
    assert r.status_code == 422 and "non aggiungerebbe più nulla" in r.json()["detail"]
    # tolta la specializzazione le sue righe spariscono con lei (ON DELETE CASCADE)
    assert client.delete(f"{A}/particolarita/{spec['id']}", headers=master).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.particolarita_id == spec["id"])) == 0
    assert "modificatori" not in derivata(scheda(client, p1, kid), "critico")


def test_only_a_specialization_carries_modifiers_and_power_only_on_its_miracle(client, master):
    kid = pg_id(client, master, "Kelvin")
    c = cat(client, master)
    s_str = stat_id(client, master, "STR")
    una = [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 1}]
    dardo = dai(client, master, crea(client, master, tipo="incantesimo", nome="Dardo", sfere=[c["sfere"][0]["id"]],
                                     mech={"v": 1, "tipo": "incantesimo", "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 5}}]})["id"],
                pid=kid, grado=10)["id"]
    # una variante cambia come si usa l'abilità: non porta modificatori
    r = client.post(f"{A}/istanze/{dardo}/varianti", headers=master,
                    json={"mech": {"effetti": [{"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 1}}]}, "modificatori": una})
    assert r.status_code == 422 and "Solo una specializzazione" in r.json()["detail"]
    # la specializzazione di un incantesimo non agisce sulla potenza dei miracoli
    pot = [{"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": 10}]
    assert "solo la specializzazione di un miracolo" in specializza(client, master, dardo, pot, atteso=422)["detail"]
    # senza effetti e senza modificatori non nasce
    assert "almeno un effetto o un modificatore" in specializza(client, master, dardo, [], atteso=422)["detail"]
    # una specializzazione non prende il valore da un'istanza
    assert "manca il valore" in specializza(client, master, dardo, [{**una[0], "valore": None}], atteso=422)["detail"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Particolarita)) == 0   # nessun rifiuto ha lasciato qualcosa


def test_miracle_power_goes_through_the_single_function(client, master, p1):
    """D27: specializzazioni e status agiscono sulla potenza con imposta, somma e aumenta; il favore è uno status."""
    kid = pg_id(client, master, "Kelvin")
    fede(client, master, kid, 1000)
    c = cat(client, master)
    # c = 0: qui il grado non conta (D67), per provare i soli modificatori; il grado è in tests/test_d61_d73.py
    cura = crea(client, master, tipo="miracolo", nome="Cura Solare", dio_id=dio(c, "Solaria"), mech=CURA, potenza_a=50, potenza_b=0.1,
                potenza_c=0)["id"]
    luce = crea(client, master, tipo="miracolo", nome="Luce", dio_id=dio(c, "Solaria"), mech=CURA, potenza_a=10, potenza_b=0)["id"]
    i_cura = dai(client, master, cura, pid=kid, grado=10)["id"]
    i_luce = dai(client, master, luce, pid=kid)["id"]
    pot = lambda iid, h=p1: nodo({"abilita": scheda(client, h, kid)["abilita"]}, iid)["potenza"]  # noqa: E731
    assert pot(i_cura) == {"a": 50, "b": 0.1, "c": 0, "fede": 1000, "grado": 10, "valore": 150}
    # la specializzazione di «Cura»: +30 fisso alla sua potenza, e solo alla sua
    r = specializza(client, master, i_cura, [{"bersaglio_tipo": "potenza", "tipo": "somma", "valore": 30}])
    riga_ = nodo(r, i_cura)["specializzazioni"][0]["modificatori"][0]
    assert (riga_["abilita_id"], riga_["testo"]) == (cura, "Potenza di «Cura Solare» +30")
    assert pot(i_cura)["valore"] == 180 and pot(i_luce)["valore"] == 10
    # il favore del dio: uno status con un modificatore sulla potenza, il valore lo decide chi lo applica
    favore = nuovo_status(client, master, "Favore di Solaria", [{"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": None}])["id"]
    ist = applica(client, master, kid, favore, valore=50)
    p = pot(i_cura)
    assert p["valore"] == pytest.approx((150 + 30) * 1.5) and pot(i_luce)["valore"] == 15
    assert (p["modificatori"]["base"], [x["effetto"] for x in p["modificatori"]["applicati"]]) == (150, ["+30", "+50%"])
    togli(client, master, ist)
    # uno sfavore su un solo miracolo
    sfavore = nuovo_status(client, master, "Sfavore", [{"bersaglio_tipo": "potenza", "abilita_id": luce, "tipo": "aumenta", "valore": -50}])["id"]
    applica(client, master, kid, sfavore)
    assert pot(i_cura)["valore"] == 180 and pot(i_luce)["valore"] == 5
    # la Fede è un totale come gli altri: chi ha −10% a tutte le statistiche ha meno Fede, quindi meno potenza
    with SessionLocal() as db:
        malus = db.scalar(select(VoceFlag.voce_id).where(VoceFlag.flag == "malus_morte"))
    applica(client, master, kid, malus)
    assert pot(i_cura)["fede"] == 900 and pot(i_cura)["valore"] == pytest.approx(50 + 90 + 30)


# ---------------------------------------------------------------- il motore

def con_catalogo(s: dict, righe_per_status: dict[str, list[dict]]) -> dict:
    """Aggiunge al catalogo dello stato le righe di modificatore di uno status, com'è dopo `status.per_scontro`."""
    tab = s["catalogo_status"]
    for nome, righe in righe_per_status.items():
        tab["def"][str(ST.risolvi(tab, nome))]["modificatori"] = righe
    return s


def addosso(s: dict, cid: str, nome: str, **campi) -> None:
    tab = s["catalogo_status"]
    s["combattenti"][cid]["status"].append({"nome": nome, "status_id": ST.risolvi(tab, nome), "stack": 1, "turni": 3, "valore": 0,
                                            "mod": {}, **campi})


def test_engine_reads_live_modifiers_from_the_statuses_in_the_state():
    s = con_catalogo(base_state(), {"Potenziato": [{"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "aumenta", "valore": 10},
                                                 {"bersaglio_tipo": "derivata", "derivata": "difesa", "tipo": "somma", "valore": None}],
                                    "Forma": [{"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "imposta", "valore": 40}]})
    p1 = s["combattenti"]["p1"]
    assert E.stat(p1, "precisione", s) == 100
    addosso(s, "p1", "Potenziato", stack=2, valore=7)
    assert E.stat(p1, "precisione", s) == pytest.approx(120)          # +10% per stack
    assert E.stat(p1, "difesa", s) == 7                               # l'intensità dell'istanza
    addosso(s, "p1", "Forma")
    assert E.stat(p1, "precisione", s) == pytest.approx(40 * 1.2)     # imposta, poi le percentuali
    # lo status «Modifica» è un aumenta attivo come gli altri: le percentuali si sommano una volta sola
    addosso(s, "p1", "Modifica", valore=-20, stat="precisione", mod={"stat_mod": True})
    assert E.stat(p1, "precisione", s) == pytest.approx(40 * 1.0)
    p1["status"] = [x for x in p1["status"] if x["nome"] == "Modifica"]
    assert E.stat(p1, "precisione", s) == pytest.approx(80)           # com'era prima del passo 8: base × (1 − 20%)
    assert E.stat(p1, "precisione") == pytest.approx(80)              # anche senza lo stato: «Modifica» sta sull'istanza
    # immobilizzato azzera l'evasione: resta un effetto del combattimento, non un modificatore
    addosso(s, "p1", "Immobilizzato", mod={"immobilizzato": True})
    assert E.stat(p1, "evasione", s) == 0


def test_engine_combines_sheet_modifiers_and_live_ones_in_one_pass():
    """Un PG arriva con ciò che la scheda ha già calcolato (`calcolo`): il motore riparte dalla base con tutti i
    modificatori insieme, così le percentuali passive e attive si sommano e un imposta attivo scarta quello passivo."""
    s = con_catalogo(base_state(), {"Potenziato": [{"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "aumenta", "valore": 30}],
                                    "Forma": [{"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "imposta", "valore": 10}]})
    p1 = s["combattenti"]["p1"]
    passivi = [{**m("aumenta", 20, "passiva", 1, "spec"), "bersaglio_tipo": "derivata", "derivata": "precisione"},
               {**m("imposta", 50, "passiva", 1, "spec"), "bersaglio_tipo": "derivata", "derivata": "precisione"}]
    p1["stat"]["precisione"] = 60                                      # 50 × 1,2: com'è sulla scheda
    p1["calcolo"] = {"precisione": {"base": 100, "mods": passivi}}
    assert E.stat(p1, "precisione", s) == 60
    addosso(s, "p1", "Potenziato")
    assert E.stat(p1, "precisione", s) == pytest.approx(50 * 1.5)      # +20% e +30% danno +50%, non 1,2 × 1,3
    addosso(s, "p1", "Forma")
    assert E.stat(p1, "precisione", s) == pytest.approx(10 * 1.5)      # l'imposta attivo scarta quello passivo


def test_engine_power_uses_the_single_function():
    s = con_catalogo(base_state([miracolo(fede=1000)]), {"Potenziato": [{"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": None}],
                                                        "Forma": [{"bersaglio_tipo": "potenza", "tipo": "imposta", "valore": 400}]})
    s["combattenti"]["p2"]["hp"] = 100
    addosso(s, "p1", "Potenziato", valore=50)
    r = use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 325                         # 150 × (1 + 50%): com'era con il flag del passo 7d
    assert any("potenza 225 (50 + 0,1 × Fede 1.000; Potenziato +50%)" in p for p in r["passi"]), r["passi"]
    # i modificatori che arrivano con l'abilità (una specializzazione) e quelli vivi passano insieme
    a = miracolo(fede=1000)
    a["potenza"]["mods"] = [{**m("somma", 50, "passiva", 1, "spec"), "bersaglio_tipo": "potenza"}]
    s = con_catalogo(base_state([a]), {"Potenziato": [{"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": None}],
                                       "Forma": [{"bersaglio_tipo": "potenza", "tipo": "imposta", "valore": 400}]})
    s["combattenti"]["p2"]["hp"] = 100
    addosso(s, "p1", "Potenziato", valore=-50)
    use(s, "Cura", bersagli=("p2",))
    assert s["combattenti"]["p2"]["hp"] == 200                         # (150 + 50) × 0,5
    # con un `imposta` attivo la base non conta più, somma e percentuale restano: ciò che il motore passa al calcolo
    addosso(s, "p1", "Forma")
    vivi = calcolo.per_potenza(E.modificatori_vivi(s, s["combattenti"]["p1"]), None)
    assert rules.potenza_esito(50, 0.1, 1000, [*a["potenza"]["mods"], *vivi])["valore"] == pytest.approx((400 + 50) * 0.5)


def test_pure_combat_effects_stay_in_the_engine():
    """Ciò che non è una statistica, una derivata, un massimo o la potenza non è un modificatore: Potenziato e
    Indebolito (danni inflitti), Marchio, resistenze… restano flag letti dal motore, e non hanno righe."""
    assert "potenza_miracoli" not in ST.MODIFICATORI and "potenza_miracoli" not in catalogo.FLAGS
    assert {"danno_bonus", "marchio", "resistenza", "vulnerabilita", "anti_cura", "furto_vita", "riflesso", "scudo", "stat_mod"} <= set(ST.MODIFICATORI)


# ---------------------------------------------------------------- lo scontro rilegge la scheda

def test_an_open_fight_follows_the_sheet_at_the_next_action(client, master):
    kid = pg_id(client, master, "Kelvin")
    vit, hp = stat_id(client, master, "VIT"), ris_id(client, master, "HP")
    r = client.post("/api/scontri", json={"pg_ids": [kid], "creature": [{"name": "Lupo", "level": 3, "rarity": "Comune"}]}, headers=master)
    assert r.status_code in (200, 201), r.text
    sc = r.json()
    cb = sc["state"]["combattenti"][f"p{kid}"]
    hp_prima, prec = cb["hp_max"], cb["stat"]["precisione"]
    sid = nuovo_status(client, master, "Fiacca", [
        {"bersaglio_tipo": "risorsa_max", "risorsa_id": hp, "tipo": "aumenta", "valore": -50},
        {"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "aumenta", "valore": -10}])["id"]
    applica(client, master, kid, sid)
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    cb = r.json()["state"]["combattenti"][f"p{kid}"]
    assert cb["hp_max"] == pytest.approx(hp_prima / 2) and cb["hp"] <= cb["hp_max"]
    # la precisione sulla scheda dello scontro resta quella ferma: lo status la cambia dal vivo, una volta sola
    assert cb["stat"]["precisione"] == prec and any(x["nome"] == "Fiacca" for x in cb["status"])
    with SessionLocal() as db:
        from app.models import Scontro
        stato = db.get(Scontro, sc["id"]).state
        assert E.stat(stato["combattenti"][f"p{kid}"], "precisione", stato) == pytest.approx(prec * 0.9)
    # e la scheda mostra lo stesso numero
    assert derivata(scheda(client, master, kid), "precisione")["value"] == pytest.approx(prec * 0.9)
    assert vit  # (id letto solo per controllare che il vocabolario risponda)


# ---------------------------------------------------------------- la richiesta di specializzazione

def test_specialization_request_carries_modifiers(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    iid = dai(client, master, nuova(client, master, "skill", "Spada"), pid=kid, grado=10)["id"]
    with SessionLocal() as db:
        from app.models import Ticket
        tid = db.scalar(select(Ticket.id).where(Ticket.decisione_tipo == "specializzazione"))
    s_str = stat_id(client, master, "STR")
    assert decidi(client, master, tid, "accettata", 422)                       # ancora da definire
    r = decidi(client, master, tid, "accettata_modificata", 422, contenuto={
        "istanza_id": iid, "modificatori": [{"bersaglio_tipo": "derivata", "derivata": "inventata", "tipo": "somma", "valore": 1}]})
    assert "si sceglie dall'elenco" in r["detail"]
    # D105: anche da una richiesta, una specializzazione non porta un bonus a una statistica
    r = decidi(client, master, tid, "accettata_modificata", 422, contenuto={
        "istanza_id": iid, "modificatori": [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "aumenta", "valore": 10}]})
    assert "passiva generale" in r["detail"]
    t = decidi(client, master, tid, "accettata_modificata", contenuto={
        "istanza_id": iid, "modificatori": [{"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 10}]})
    finale = t["esito"]["contenuto"]["modificatori"]
    assert [(x["bersaglio_tipo"], x["derivata"], x["tipo"], x["valore"]) for x in finale] == [("derivata", "critico", "somma", 10)]
    ctx = contesto(client, master, tid)
    assert ["Modifica", "Prob. critico +10"] in ctx["righe"] and ctx["modificatori"][0]["derivata"] == "critico"
    with SessionLocal() as db:
        [part] = db.scalars(select(Particolarita)).all()
        [mod] = db.scalars(select(Modificatore).where(Modificatore.particolarita_id == part.id)).all()
        assert (part.ticket_id, mod.derivata, mod.fonte) == (tid, "critico", "passiva")


# ---------------------------------------------------------------- l'aggancio per i passi 9–11

def test_a_known_passive_carries_modifiers_and_a_source_never_does(client, master):
    """SCHEMA §3.8, D82: i modificatori stanno solo su ciò che agisce. Una passiva che il personaggio conosce porta le
    sue righe, fonte passiva; un titolo, un talento, una classe, una razza no: il loro bonus è una passiva concessa."""
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, master, kid)
    with SessionLocal() as db:
        s_str = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "STR"))
        for tipo in ("titolo", "talento", "classe", "razza"):
            fonte = catalogo.crea(db, tipo, "Ammazzadraghi", stato="definita")
            with pytest.raises(MOD.ModificatoreNonValido, match="non porta modificatori diretti"):
                MOD.imposta_di_voce(db, fonte, [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 10}])
        with pytest.raises(MOD.ModificatoreNonValido):
            MOD.imposta_di_voce(db, db.get(Voce, s_str), [])                # una statistica non concede modificatori
        db.rollback()
    r = client.post("/api/abilita", json={"tipo": "passiva", "nome": "Braccio forte", "modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 10}]}, headers=master)
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    with SessionLocal() as db:
        [riga_] = MOD.righe_della_voce(db, aid)
        assert riga_.fonte == "passiva"                                    # lo decide il tipo della voce, non chi scrive
        # D112: una riga senza valore è ammessa: vale l'intensità di chi concede la passiva (tests/test_d112_c.py)
        [senza] = MOD.imposta_di_voce(db, aid, [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": None}])
        assert senza.valore is None
        db.rollback()
        with pytest.raises(MOD.ModificatoreNonValido, match="non porta modificatori diretti"):  # nemmeno uno status
            MOD.imposta_di_voce(db, db.scalar(select(Status.voce_id)), [{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 1}])
    assert client.post(f"/api/abilita/portatori/pg/{kid}", json={"abilita_id": aid}, headers=master).status_code == 201
    c = scheda(client, master, kid)
    assert c["totals"]["STR"] == prima["totals"]["STR"] + 10
    [x] = [v for v in riga(c, "STR")["modificatori"]["applicati"] if v["nome"] == "Braccio forte"]
    assert (x["fonte"], x["effetto"], x["origine"], x["origine_id"]) == ("passiva", "+10", "abilita", aid)
    assert "concessa_da" not in x  # la conosce per conto suo: nessuna fonte gliela concede

# ---------------------------------------------------------------- la revisione 0017

def test_revision_0017_back_and_forth(client, master):
    kid = pg_id(client, master, "Kelvin")
    favore = nuovo_status(client, master, "Favore", [{"bersaglio_tipo": "potenza", "tipo": "aumenta", "valore": None}])["id"]
    with SessionLocal() as db:
        malus = db.scalar(select(VoceFlag.voce_id).where(VoceFlag.flag == "malus_morte"))
        statistiche = db.scalar(select(func.count()).select_from(Statistica))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0015")
    engine.dispose()
    with engine.connect() as conn:
        assert "modificatore" not in inspect(conn).get_table_names()
        from sqlalchemy import MetaData, Table
        vf = Table("voce_flag", MetaData(), autoload_with=conn)
        # per il programma di prima: lo status che agiva sulla potenza riprende il flag del passo 7d
        assert conn.execute(select(vf.c.flag).where(vf.c.voce_id == favore)).scalars().all() == ["potenza_miracoli"]
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0015", ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        # il flag è tornato una riga, e non c'è più; i due status della morte hanno i loro modificatori
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.flag == "potenza_miracoli")) == 0
        # D112 (revisione 0033): le righe sono delle abilità passive che gli status concedono, non degli status
        def righe_di(sid: int) -> list[Modificatore]:
            [c] = [x for x in CONC.di_fonti(db, [sid])[sid] if x["modificatori"]]
            assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id == sid)) == 0
            return list(db.scalars(select(Modificatore).where(Modificatore.voce_id == c["oggetto_id"])))
        [r] = righe_di(favore)
        assert (r.bersaglio_tipo, r.tipo, r.fonte, r.valore, r.abilita_id) == ("potenza", "aumenta", "passiva", None, None)
        assert len(righe_di(malus)) == statistiche
        prima = db.scalar(select(func.count()).select_from(Modificatore))
    engine.dispose()
    # la trasformazione dei dati eseguita di nuovo non aggiunge nulla
    with SessionLocal() as db:
        MOD.assicura_seed(db)
        db.commit()
        assert db.scalar(select(func.count()).select_from(Modificatore)) == prima
    assert scheda(client, master, kid)["totals"]["STR"] > 0


def test_revision_0017_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert "modificatore" in inspect(c).get_table_names()
        assert {x["name"] for x in inspect(c).get_check_constraints("modificatore")} == {
            "ck_modificatore_una_fonte", "ck_modificatore_bersaglio_tipo", "ck_modificatore_bersaglio", "ck_modificatore_tipo",
            "ck_modificatore_fonte", "ck_modificatore_valore",
            "ck_modificatore_status_id"}  # D112, revisione 0032
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0017_has_no_app_imports_and_no_textual_sql():
    from pathlib import Path
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0017_modificatori.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo


# ---------------------------------------------------------------- lo status «Modifica» e i massimi che scendono

def test_modifica_status_on_a_catalog_statistic_now_changes_the_sheet(client, master):
    """Dal passo 7c lo status «Modifica» salvava il riferimento alla statistica del catalogo (`statistica_id`) senza
    toccare i numeri. Ora è un `aumenta` attivo come gli altri: bersaglio e valore li porta l'istanza."""
    from conftest import dai_abilita
    from app.mech_templates import E as EFF, M
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, master, kid)
    grido = M(EFF("stat_mod", lato="se", stat="STR", valore=10, turni=4), EFF("stat_mod", lato="se", stat="precisione", valore=-20, turni=4), mp=0)
    iid = dai_abilita(client, master, kid, "Grido di guerra", grido)["istanza_id"]
    r = client.post(f"/api/characters/{kid}/abilita", headers=master,
                    json={"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Manichino", "difesa": 0, "resistenza": 0}})
    assert r.status_code == 200, r.text
    c = scheda(client, master, kid)
    assert sorted(x["nome"] for x in c["status"]) == ["Modifica: STR", "Modifica: precisione"]
    assert c["totals"]["STR"] == pytest.approx(prima["totals"]["STR"] * 1.1)
    [x] = [v for v in riga(c, "STR")["modificatori"]["applicati"] if v["origine"] == "istanza_status"]
    # D112: è l'abilità passiva «Statistica modificata», concessa dallo status; bersaglio e valore sono dell'istanza
    assert (x["nome"], x["concessa_da"], x["tipo"], x["fonte"], x["effetto"]) == (
        "Statistica modificata", "Modifica: STR", "aumenta", "attiva", "+10%")
    assert derivata(c, "precisione")["value"] == pytest.approx(derivata(prima, "precisione")["value"] * 0.8)
    # nello scontro la precisione arriva ferma e lo status la cambia dal vivo: una volta sola, come sulla scheda
    with SessionLocal() as db:
        from app.routers.scontri import pg_combatant
        from app import status_istanze as SI
        k = db.get(Character, kid)
        cb = pg_combatant(k)
        stato = E.new_state([cb], status=ST.per_scontro(db))
        SI.carica(db, stato)
        assert cb["stat"]["precisione"] == pytest.approx(derivata(prima, "precisione")["value"])
        assert E.stat(stato["combattenti"][cb["id"]], "precisione", stato) == pytest.approx(derivata(c, "precisione")["value"])
        # il moltiplicatore fisico legge la STR aumentata: quello sì arriva già calcolato dalla scheda
        assert cb["stat"]["moltFis"] == pytest.approx(derivata(c, "moltFis")["value"])


def test_a_value_is_never_read_above_a_lowered_maximum(client, master, p1):
    """Un massimo che scende per uno status non lascia il valore salvato sopra di sé: si legge entro il nuovo
    massimo (come togliendo un oggetto), così il giocatore può continuare a salvare la sua plancia."""
    kid = pg_id(client, master, "Kelvin")
    hp = ris_id(client, master, "HP")
    prima = scheda(client, p1, kid)
    client.patch(f"/api/characters/{kid}", json={"resources": {"hp": prima["risorse"][0]["max"]}}, headers=master)
    sid = nuovo_status(client, master, "Fiacca", [{"bersaglio_tipo": "risorsa_max", "risorsa_id": hp, "tipo": "aumenta", "valore": -50}])["id"]
    ist = applica(client, master, kid, sid)
    c = scheda(client, p1, kid)
    hp_max = next(r for r in c["risorse"] if r["codice"] == "HP")["max"]
    assert hp_max == pytest.approx(next(r for r in prima["risorse"] if r["codice"] == "HP")["max"] / 2)
    assert c["resources"]["hp"] == hp_max
    r = client.patch(f"/api/characters/{kid}", json={"resources": c["resources"]}, headers=p1)   # ciò che legge lo può salvare
    assert r.status_code == 200, r.text
    r = client.patch(f"/api/characters/{kid}", json={"resources": {**c["resources"], "hp": hp_max + 1}}, headers=p1)
    assert r.status_code == 422 and "HP oltre il massimo" in r.json()["detail"]
    togli(client, master, ist)
    assert scheda(client, p1, kid)["resources"]["hp"] == hp_max   # tolto lo status il massimo torna, i punti persi no


def test_public_fight_state_does_not_carry_the_calculation(client, master):
    kid = pg_id(client, master, "Kelvin")
    iid = skill_al_grado_x(client, master, kid, "Occhio di falco")
    specializza(client, master, iid, [{"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "aumenta", "valore": 10}])
    prec = derivata(scheda(client, master, kid), "precisione")
    # D100: il bonus di una specializzazione a un valore che un'azione legge vale solo usando il suo nodo. Sulla
    # scheda tace: è elencato con il motivo, e il numero è quello di base
    assert [(x["effetto"], x["motivo"]) for x in prec["modificatori"]["scartati"] if x["origine"] == "specializzazione"] == \
        [("+10%", "vale solo usando «Occhio di falco» o un suo ramo")]
    assert not [x for x in prec["modificatori"]["applicati"] if x["origine"] == "specializzazione"]
    r = client.post("/api/scontri", json={"pg_ids": [kid], "creature": [{"name": "Lupo", "level": 3, "rarity": "Comune"}]}, headers=master)
    cb = r.json()["state"]["combattenti"][f"p{kid}"]
    assert cb["stat"]["precisione"] == pytest.approx(prec["value"]) and "calcolo" not in cb
    with SessionLocal() as db:
        from app.models import Scontro
        salvato = db.get(Scontro, r.json()["id"]).state["combattenti"][f"p{kid}"]
        assert salvato["calcolo"]["precisione"]["base"] == pytest.approx(prec["base"])   # il motore riparte da qui

