"""D81 applicata al codice (docs/migrazione/archivio/D81.md):
- livello concesso e progresso personale sono due dati distinti: al primo uso di un'abilità concessa nasce l'istanza
  personale allo 0%, che raccoglie lo storico; l'abilità si usa al livello concesso;
- quando la concessione vincolata finisce l'accesso sparisce e nulla di personale si cancella, tranne l'istanza
  personale ancora allo 0%, che se ne va con il suo storico; con un qualsiasi progresso resta, con il suo storico
  (D89 ha tolto la soglia dell'1%: vedi test_d88_d90.py);
- cambiare classe verso un altro albero e tornare: il livello concesso va e viene, l'istanza personale non si tocca;
- uno status è una fonte di concessioni: concede per la sua durata, e alla scadenza valgono le stesse regole;
- le concessioni non vincolate non cambiano; un'attiva o una passiva non si sdoppia;
- la revisione 0023 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select

from app import concessioni
from app import pg_abilita as PA
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.models import Character, Concessione, Npc, PgAbilita, UsoAbilita, UsoNodo
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_d61_d73 import riapprendi, storico, usa
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nuova, scheda
from test_passo7c import FENDENTE
from test_passo8 import pg_id, stat_id
from test_passo9 import dai as dai_titolo
from test_passo9 import somma_stat, titolo, togli_titolo
from test_passo11 import classe
from test_passo11 import dai as dai_classe
from test_status_istanze import passa

API = "/api/abilita"
S = "/api/status"
K = "/api/classi"
pytestmark = pytest.mark.usefixtures("senza_esempi")


# ---------------------------------------------------------------- aiuti

def di(client, h, abilita_id, pg=1) -> dict:
    """Le istanze di quell'abilità sulla scheda: {"concessa": riga | None, "sue": [righe]}."""
    righe = [a for a in scheda(client, h, pg)["abilita"] if a["abilita_id"] == abilita_id]
    return {"concessa": next((a for a in righe if a["concessione_id"] is not None), None),
            "sue": [a for a in righe if a["concessione_id"] is None]}


def spada_concessa(client, master, grado=4, nome="Spada", fonte="Maestro d'armi", pg=1) -> tuple[int, int]:
    """Una skill usabile e un titolo che la concede in modo vincolato a quel grado, dato al PG: (abilità, titolo)."""
    aid = nuova(client, master, "skill", nome, mech=FENDENTE)
    tid = titolo(client, master, fonte, concessioni=[{"oggetto_id": aid, "vincolata": True, "parametri": {"grado": grado}}])["id"]
    dai_titolo(client, master, pg, tid)
    return aid, tid


def usi_di(istanza_id: int) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(UsoAbilita).where(UsoAbilita.istanza_id == istanza_id)) or 0


def nuovo_status(client, h, nome, atteso=201, **campi) -> dict:
    r = client.post(S, json={"nome": nome, "polarita": "buono", **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def applica(client, h, status_id, pid=1, tipo="pg", **kw) -> int:
    r = client.post(f"{S}/portatori/{tipo}/{pid}", json={"status": status_id, **kw}, headers=h)
    assert r.status_code == 201, r.text
    return max(x["id"] for x in r.json()["status"] if x["status_id"] == status_id and x["id"] is not None)


def togli_status(client, h, istanza_id) -> None:
    r = client.delete(f"{S}/istanze/{istanza_id}", headers=h)
    assert r.status_code == 200, r.text


# ================================================================ livello concesso e progresso personale

def test_first_use_of_a_granted_ability_creates_the_personal_instance_at_zero(client, master, p1):
    spada, _ = spada_concessa(client, master, grado=4)
    prima = di(client, master, spada)
    # prima dell'uso: solo il livello concesso, nessun progresso personale
    assert prima["sue"] == [] and prima["concessa"]["grado"] == prima["concessa"]["livello_concesso"] == 4
    assert prima["concessa"]["personale"] is None and prima["concessa"]["grado_abilita"] == 4
    concessa = prima["concessa"]["id"]
    usa(client, p1, concessa)
    dopo = di(client, master, spada)
    [sua] = dopo["sue"]
    # nasce l'istanza personale, allo 0% e al grado I, provvisoria; l'uso è contato su di lei, non sul livello concesso
    assert (sua["grado"], sua["pct"], sua["usi"], sua["provvisoria"], sua["concessa_id"]) == (1, 0, 1, True, concessa)
    assert dopo["concessa"]["usi"] == 0 and dopo["concessa"]["grado"] == 4
    assert dopo["concessa"]["personale"] == {"id": sua["id"], "grado": 1, "pct": 0, "usi": 1, "provvisoria": True, "istanze": 1}
    # l'abilità si usa al livello concesso: lo dice la scheda e lo dice lo storico
    assert sua["grado_abilita"] == dopo["concessa"]["grado_abilita"] == 4
    with SessionLocal() as db:
        [u] = db.scalars(select(UsoAbilita)).all()
        assert (u.istanza_id, u.grado) == (sua["id"], 4)
        assert db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id == u.id)).all() == [sua["id"]]
    # lo storico è quello dell'istanza personale, anche chiesto dal livello concesso
    assert [x["istanza_id"] for x in storico(client, master, sua["id"])] == [sua["id"]]
    assert [x["id"] for x in storico(client, master, concessa)] == [x["id"] for x in storico(client, master, sua["id"])]
    # il secondo uso non fa nascere nulla, e l'uso da solo non fa crescere nulla (D66)
    usa(client, p1, concessa)
    [sua] = di(client, master, spada)["sue"]
    assert (sua["grado"], sua["pct"], sua["usi"]) == (1, 0, 2)
    # il giocatore non vede un'abilità in più da usare: l'istanza nata al primo uso non è una voce a sé
    with SessionLocal() as db:
        from app import uso as USO
        assert [a["nome"] for a in USO.per_motore(db, db.get(Character, 1)) if a["abilita_id"] == spada] == ["Spada"]


def test_the_master_raises_the_personal_instance_not_the_granted_level(client, master):
    spada, tid = spada_concessa(client, master, grado=4)
    concessa = di(client, master, spada)["concessa"]["id"]
    # il livello concesso è della fonte: non si corregge a mano
    r = client.patch(f"{API}/istanze/{concessa}", json={"grado": 7}, headers=master)
    assert r.status_code == 422 and "livello concesso" in r.json()["detail"]
    # il Master apre l'istanza personale anche prima del primo uso, e alza quella
    r = client.post(f"{API}/istanze/{concessa}/personale", headers=master)
    assert r.status_code == 200, r.text
    sua = r.json()["id"]
    assert sua != concessa and client.post(f"{API}/istanze/{concessa}/personale", headers=master).json()["id"] == sua
    assert client.post(f"{API}/istanze/{sua}/personale", headers=master).json()["id"] == sua
    imposta(client, master, sua, grado=2, pct=40)
    d = di(client, master, spada)
    assert (d["concessa"]["grado"], d["concessa"]["personale"]["grado"], d["concessa"]["personale"]["pct"]) == (4, 2, 40)
    assert d["concessa"]["grado_abilita"] == 4            # sotto il livello concesso si usa al livello concesso
    imposta(client, master, sua, grado=6)
    assert di(client, master, spada)["concessa"]["grado_abilita"] == 6   # se da sé è arrivato più in alto, vale il suo
    # il livello concesso segue la concessione: cambiando il grado nella fonte cambia per chi la ha
    riga = next(t for t in client.get("/api/titoli", headers=master).json()["titoli"] if t["id"] == tid)["concessioni"][0]
    r = client.patch(f"/api/titoli/{tid}", json={"concessioni": [{"id": riga["id"], "oggetto_id": spada, "vincolata": True,
                                                                  "parametri": {"grado": 8}}]}, headers=master)
    assert r.status_code == 200, r.text
    d = di(client, master, spada)
    assert (d["concessa"]["id"], d["concessa"]["grado"], d["concessa"]["grado_abilita"], d["sue"][0]["grado"]) == (concessa, 8, 8, 6)


def test_the_granted_level_does_not_enter_the_sum_of_mastered_instances(client, master):
    """D62 somma le istanze del personaggio a X; il livello concesso non è un suo ciclo (scelta 1300)."""
    spada, tid = spada_concessa(client, master, grado=10)
    concessa = di(client, master, spada)["concessa"]["id"]
    sua = client.post(f"{API}/istanze/{concessa}/personale", headers=master).json()["id"]
    imposta(client, master, sua, grado=10)
    assert di(client, master, spada)["concessa"]["grado_abilita"] == 10      # non 20
    seconda = riapprendi(client, master, sua)["id"]
    imposta(client, master, seconda, grado=10)
    d = di(client, master, spada)
    # D100: le sue due istanze a X sono un nodo solo, Spada XX; il livello concesso resta una riga a sé
    assert d["concessa"]["grado_abilita"] == 20 and [(a["id"], a["istanze"], a["istanza_n"], a["grado_nodo"]) for a in d["sue"]] == [(sua, 1, 1, 20)]
    assert [p["id"] for p in d["sue"][0]["percorsi"]] == [sua, seconda]
    assert (d["concessa"]["istanze"], d["concessa"]["istanza_n"]) == (1, 1)
    # il livello concesso non si riapprende: non è un ciclo del personaggio
    assert client.post(f"{API}/istanze/{concessa}/riapprendi", headers=master).status_code == 422
    togli_titolo(client, master, 1, tid)
    d = di(client, master, spada)
    assert d["concessa"] is None and [a["grado_abilita"] for a in d["sue"]] == [20]


# ================================================================ quando la concessione finisce

def test_source_lost_with_no_progress_removes_the_personal_instance_and_its_history(client, master, p1):
    spada, tid = spada_concessa(client, master)
    usa(client, p1, di(client, master, spada)["concessa"]["id"])
    [sua] = di(client, master, spada)["sue"]
    assert usi_di(sua["id"]) == 1
    togli_titolo(client, master, 1, tid)
    assert di(client, master, spada) == {"concessa": None, "sue": []}
    with SessionLocal() as db:  # con il suo storico
        assert db.scalar(select(func.count()).select_from(UsoAbilita)) == 0
        assert db.scalar(select(func.count()).select_from(UsoNodo)) == 0
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.abilita_id == spada)) == 0
    # D89: non c'è più la soglia dell'1%. Un qualsiasi progresso dato dal Master è progresso, e l'istanza resta
    dai_titolo(client, master, 1, tid)
    usa(client, p1, di(client, master, spada)["concessa"]["id"])
    imposta(client, master, di(client, master, spada)["sue"][0]["id"], pct=0.5)
    togli_titolo(client, master, 1, tid)
    assert [(a["grado"], a["pct"], a["provvisoria"]) for a in di(client, master, spada)["sue"]] == [(1, 0.5, False)]


def test_source_lost_with_any_progress_keeps_the_personal_instance_and_its_history(client, master, p1):
    spada, tid = spada_concessa(client, master)
    usa(client, p1, di(client, master, spada)["concessa"]["id"])
    [sua] = di(client, master, spada)["sue"]
    imposta(client, master, sua["id"], pct=1)  # un progresso qualunque: la soglia dell'1% non c'è più (D89)
    togli_titolo(client, master, 1, tid)
    d = di(client, master, spada)
    # l'accesso concesso sparisce; resta un'istanza propria a quel progresso, con il suo storico, e nient'altro
    assert d["concessa"] is None
    [resta] = d["sue"]
    assert (resta["id"], resta["grado"], resta["pct"], resta["usi"], resta["provvisoria"]) == (sua["id"], 1, 1, 1, False)
    assert resta["grado_abilita"] == 1 and resta["livello_concesso"] is None and resta["concessa_da"] is None
    assert usi_di(sua["id"]) == 1 and len(storico(client, master, sua["id"])) == 1
    # ripreso il titolo e riperso: è sua per sempre, anche se il Master la riporta a zero
    dai_titolo(client, master, 1, tid)
    assert di(client, master, spada)["concessa"]["personale"]["id"] == sua["id"]
    imposta(client, master, sua["id"], pct=0)
    togli_titolo(client, master, 1, tid)
    assert [a["id"] for a in di(client, master, spada)["sue"]] == [sua["id"]]


def test_removing_the_grant_from_the_source_follows_the_same_rules(client, master, p1):
    spada, tid = spada_concessa(client, master)
    lancia = nuova(client, master, "skill", "Lancia", mech=FENDENTE)
    tutte = [{"id": c["id"], "oggetto_id": c["oggetto_id"], "vincolata": True, "parametri": c["parametri"]}
             for c in next(t for t in client.get("/api/titoli", headers=master).json()["titoli"] if t["id"] == tid)["concessioni"]]
    client.patch(f"/api/titoli/{tid}", json={"concessioni": [*tutte, {"oggetto_id": lancia, "vincolata": True}]}, headers=master)
    for aid in (spada, lancia):
        usa(client, p1, di(client, master, aid)["concessa"]["id"])
    imposta(client, master, di(client, master, lancia)["sue"][0]["id"], grado=2)
    r = client.patch(f"/api/titoli/{tid}", json={"concessioni": []}, headers=master)
    assert r.status_code == 200, r.text
    assert di(client, master, spada) == {"concessa": None, "sue": []}
    assert [(a["grado"], a["provvisoria"]) for a in di(client, master, lancia)["sue"]] == [(2, False)]
    assert di(client, master, lancia)["concessa"] is None
    # una concessione che smette di essere vincolata è una consegna: il livello concesso diventa suo (scelta 1005)
    r = client.patch(f"/api/titoli/{tid}", json={"concessioni": [{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}]}, headers=master)
    riga = next(t for t in r.json()["titoli"] if t["id"] == tid)["concessioni"][0]
    concessa = di(client, master, spada)["concessa"]["id"]
    usa(client, p1, concessa)
    client.patch(f"/api/titoli/{tid}", json={"concessioni": [{"id": riga["id"], "oggetto_id": spada, "vincolata": False,
                                                              "parametri": {"grado": 3}}]}, headers=master)
    d = di(client, master, spada)
    assert d["concessa"] is None and [(a["id"], a["grado"]) for a in d["sue"]] == [(concessa, 3)]


def test_a_personal_branch_under_a_granted_skill_is_not_deleted_with_it(client, master):
    spada, tid = spada_concessa(client, master, grado=10)
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    ramo = dai_abilita(client, master, iaido, grado=3)["id"]           # un ramo suo, aperto sotto il livello concesso
    togli_titolo(client, master, 1, tid)
    d = di(client, master, spada)
    [madre] = d["sue"]                                                  # la madre personale nasce per reggerlo, e resta
    assert d["concessa"] is None and (madre["grado"], madre["provvisoria"]) == (1, False)
    [r] = di(client, master, iaido)["sue"]
    assert (r["id"], r["grado"], r["parent_id"]) == (ramo, 3, madre["id"])


# ================================================================ cambio di classe

def test_class_change_ends_bound_grants_and_coming_back_restores_them(client, master, p1):
    did = pg_id(client, master, "Dante")
    h = master
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    guerriero = classe(client, master, "Combattente", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 5}}])["id"]
    erudito = classe(client, master, "Erudito")["id"]
    dai_classe(client, master, did, classe_id=guerriero)
    concessa = di(client, h, spada, did)["concessa"]
    assert concessa["grado"] == 5
    usa(client, master, concessa["id"], pg=did)
    [sua] = di(client, h, spada, did)["sue"]
    imposta(client, master, sua["id"], grado=2, pct=30)
    foto = lambda: [(a["id"], a["grado"], a["pct"], a["usi"]) for a in di(client, h, spada, did)["sue"]]  # noqa: E731
    attesa = [(sua["id"], 2, 30, 1)]
    # passa a un altro albero: l'accesso concesso smette di valere, l'istanza personale non si tocca
    dai_classe(client, master, did, classe_id=erudito)
    d = di(client, h, spada, did)
    assert d["concessa"] is None and foto() == attesa and d["sue"][0]["grado_abilita"] == 2
    with SessionLocal() as db:  # la concessione non si cancella: si calcola in lettura
        assert db.scalar(select(func.count()).select_from(Concessione).where(Concessione.fonte_id == guerriero)) == 1
    # torna a quella classe: il livello concesso rinasce, l'istanza personale è rimasta com'era
    r = client.delete(f"{K}/pg/{did}/{erudito}", headers=master)
    assert r.status_code == 200, r.text
    d = di(client, h, spada, did)
    assert d["concessa"]["grado"] == 5 and d["concessa"]["grado_abilita"] == 5 and foto() == attesa
    assert d["concessa"]["personale"]["id"] == sua["id"] and len(storico(client, master, sua["id"])) == 1
    # e un nuovo uso va ancora sull'istanza personale
    usa(client, master, d["concessa"]["id"], pg=did)
    assert foto() == [(sua["id"], 2, 30, 2)]


# ================================================================ lo status come fonte

def test_a_status_grants_an_ability_for_its_duration(client, master, p1):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    canto = nuova(client, master, "skill", "Canto")
    r = nuovo_status(client, master, "Possessione", concessioni=[
        {"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 6}}, {"oggetto_id": canto, "parametri": {"grado": 2}}])
    sid = r["id"]
    # l'editor del catalogo degli status ha le concessioni, e da dove sceglierle
    voce = next(s for s in r["status"] if s["id"] == sid)
    assert {(c["oggetto"], c["vincolata"]) for c in voce["concessioni"]} == {("Spada", True), ("Canto", False)}
    assert {"abilita", "status"} <= set(r["concedibili"]) and voce["concessioni_ereditate"] == []
    assert di(client, master, spada)["concessa"] is None
    applica(client, master, sid, durata_s=60)
    d = di(client, master, spada)
    assert d["concessa"]["grado"] == 6
    assert (d["concessa"]["concessa_da"]["fonte"], d["concessa"]["concessa_da"]["fonte_tipo"]) == ("Possessione", "status")
    # la non vincolata è consegnata una volta, quando lo status arriva: è sua
    assert [(a["grado"], a["concessione_id"]) for a in di(client, master, canto)["sue"]] == [(2, None)]
    usa(client, p1, d["concessa"]["id"])
    assert len(di(client, master, spada)["sue"]) == 1
    passa(client, master, 30)
    assert di(client, master, spada)["concessa"] is not None
    # alla scadenza valgono le stesse regole: l'accesso sparisce, l'istanza personale allo 0% se ne va
    passa(client, master, 30)
    assert di(client, master, spada) == {"concessa": None, "sue": []}
    assert [a["grado"] for a in di(client, master, canto)["sue"]] == [2]        # ciò che è stato consegnato resta
    # con un progresso, resta
    iid = applica(client, master, sid, perenne=True)
    usa(client, p1, di(client, master, spada)["concessa"]["id"])
    [sua] = di(client, master, spada)["sue"]
    imposta(client, master, sua["id"], pct=12)
    # un secondo stack dello stesso status va sulla stessa istanza: non consegna e non toglie nulla
    assert applica(client, master, sid, perenne=True) == iid
    assert len(di(client, master, canto)["sue"]) == 1
    d = di(client, master, spada)
    assert d["concessa"] is not None and [a["id"] for a in d["sue"]] == [sua["id"]]
    togli_status(client, master, iid)
    d = di(client, master, spada)
    assert d["concessa"] is None and [(a["id"], a["pct"], a["usi"], a["provvisoria"]) for a in d["sue"]] == [(sua["id"], 12, 1, False)]


def test_status_grants_follow_the_definition_the_parent_and_the_chain(client, master):
    did = pg_id(client, master, "Dante")
    spada, scudo, passo = (nuova(client, master, "skill", n) for n in ("Spada", "Scudo", "Passo felpato"))
    madre = nuovo_status(client, master, "Trance")["id"]
    figlia = nuovo_status(client, master, "Trance profonda", parent_id=madre,
                          concessioni=[{"oggetto_id": scudo, "vincolata": True}])["id"]
    applica(client, master, figlia, pid=did, perenne=True)
    ha = lambda aid: di(client, master, aid, did)["concessa"] is not None  # noqa: E731
    assert ha(scudo) and not ha(spada)
    # aggiunta dopo alla definizione del genitore: chi ha addosso il derivato la riceve subito
    r = client.patch(f"{S}/{madre}", json={"concessioni": [{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}]}, headers=master)
    assert r.status_code == 200, r.text
    assert [c["oggetto"] for c in next(s for s in r.json()["status"] if s["id"] == figlia)["concessioni_ereditate"]] == ["Spada"]
    assert ha(spada) and di(client, master, spada, did)["concessa"]["concessa_da"]["fonte"] == "Trance"
    assert client.patch(f"{S}/{madre}", json={"concessioni": []}, headers=master).status_code == 200
    assert not ha(spada) and ha(scudo)
    # uno status che si ha senza riga, perché un titolo lo concede in modo vincolato, concede a sua volta
    aura = nuovo_status(client, master, "Aura", concessioni=[{"oggetto_id": passo, "vincolata": True}])["id"]
    tid = titolo(client, master, "Eletto", concessioni=[{"oggetto_id": aura, "vincolata": True}])["id"]
    dai_titolo(client, master, did, tid)
    assert ha(passo) and di(client, master, passo, did)["concessa"]["concessa_da"]["fonte"] == "Aura"
    togli_titolo(client, master, did, tid)
    assert not ha(passo)
    # D113: il servizio del «bonus» vale per ogni fonte e la concessione nasce non vincolata, anche da uno status
    # (D82; l'API degli status non lo espone). Non concede se stesso
    with SessionLocal() as db:
        concessioni.aggiungi_bonus(db, aura, [{"modificatori": [somma_stat(stat_id(client, master, "STR"), 1)]}])
        assert [(c["oggetto"], c["vincolata"]) for c in concessioni.di_fonti(db, [aura])[aura]][-1] == ("Aura", False)
        db.rollback()
    assert client.patch(f"{S}/{aura}", json={"concessioni": [{"oggetto_id": aura}]}, headers=master).status_code == 422
    assert client.patch(f"{S}/{aura}", json={"concessioni": [{"oggetto_id": 999999}]}, headers=master).status_code == 422


def test_a_status_on_an_npc_grants_too_and_a_hidden_status_keeps_its_name(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    sid = nuovo_status(client, master, "Sigillo oscuro", concessioni=[{"oggetto_id": spada, "vincolata": True}])["id"]
    with SessionLocal() as db:
        npc = db.scalar(select(Npc.id).order_by(Npc.id))
    iid = applica(client, master, sid, pid=npc, tipo="npc", perenne=True)
    conosce = lambda: [a["concessione_id"] is not None for a in client.get(f"{API}/portatori/npc/{npc}", headers=master).json()["abilita"]  # noqa: E731
                       if a["abilita_id"] == spada]
    assert conosce() == [True]
    togli_status(client, master, iid)
    assert conosce() == []
    # D53: lo status nascosto agisce (l'abilità c'è), ma il giocatore non ne legge il nome nemmeno come fonte
    applica(client, master, sid, perenne=True, visibile=False)
    del_master = di(client, master, spada)["concessa"]["concessa_da"]
    del_giocatore = di(client, p1, spada)["concessa"]["concessa_da"]
    assert del_master["fonte"] == "Sigillo oscuro" and del_master["fonte_id"] == sid
    assert del_giocatore["fonte"] == PA.FONTE_NASCOSTA and del_giocatore["fonte_id"] is None and del_giocatore["nascosta"] is True
    with SessionLocal() as db:
        assert SI.fonti_nascoste(db, db.get(Character, 1)) == {sid}


# ================================================================ ciò che non cambia

def test_unbound_grants_are_untouched_and_a_passive_is_never_doubled(client, master):
    did = pg_id(client, master, "Dante")
    s_str = stat_id(client, master, "STR")
    canto = nuova(client, master, "skill", "Canto")
    prima = scheda(client, master, did)["totals"]["STR"]
    tid = titolo(client, master, "Veterano", concessioni=[{"oggetto_id": canto, "parametri": {"grado": 3}}],
                 bonus=[{"nome": "Tempra", "vincolata": True, "modificatori": [somma_stat(s_str, 10)]}])["id"]
    dai_titolo(client, master, did, tid)
    d = di(client, master, canto, did)
    # una non vincolata è consegnata: è un'istanza sua, non provvisoria, senza livello concesso
    assert d["concessa"] is None and [(a["grado"], a["provvisoria"], a["livello_concesso"]) for a in d["sue"]] == [(3, False, None)]
    c = scheda(client, master, did)
    tempra = next(a for a in c["abilita"] if a["nome"] == "Tempra")
    assert c["totals"]["STR"] == prima + 10 and tempra["concessione_id"] is not None
    # una passiva non matura progresso: darla a chi la ha per una concessione non la sdoppia, diventa sua
    r = dai_abilita(client, master, tempra["abilita_id"], pid=did)
    assert r["id"] == tempra["id"]
    c = scheda(client, master, did)
    assert [a["concessione_id"] for a in c["abilita"] if a["nome"] == "Tempra"] == [None] and c["totals"]["STR"] == prima + 10
    togli_titolo(client, master, did, tid)
    c = scheda(client, master, did)
    assert c["totals"]["STR"] == prima + 10 and [a["grado"] for a in di(client, master, canto, did)["sue"]] == [3]
    # chi la conosce già di suo e riceve la fonte che la concede vincolata non ne ha due
    dai_titolo(client, master, did, tid)
    assert len([a for a in scheda(client, master, did)["abilita"] if a["nome"] == "Tempra"]) == 1
    assert scheda(client, master, did)["totals"]["STR"] == prima + 10


def test_giving_a_granted_skill_makes_it_personal_beside_the_grant(client, master, p1):
    spada, tid = spada_concessa(client, master, grado=4)
    usa(client, p1, di(client, master, spada)["concessa"]["id"])
    [sua] = di(client, master, spada)["sue"]
    # il Master la dà: l'istanza nata al primo uso viene confermata, al grado indicato
    r = dai_abilita(client, master, spada, grado=2)
    assert r["id"] == sua["id"]
    dai_abilita(client, master, spada, atteso=422)                     # ora la conosce già di suo
    togli_titolo(client, master, 1, tid)
    assert [(a["id"], a["grado"], a["usi"], a["provvisoria"]) for a in di(client, master, spada)["sue"]] == [(sua["id"], 2, 1, False)]


# ================================================================ la revisione 0023

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0023").module


def test_revision_0023_back_and_forth(client, master, p1):
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0023", "0022") and rev.FONTE_NUOVA in concessioni._fonti_registrate()
    spada, tid = spada_concessa(client, master, grado=4)
    canto = nuova(client, master, "skill", "Canto")
    sid = nuovo_status(client, master, "Possessione", concessioni=[{"oggetto_id": canto, "vincolata": True}])["id"]
    applica(client, master, sid, perenne=True)
    concessa = di(client, master, spada)["concessa"]["id"]
    usa(client, p1, concessa)
    sua = di(client, master, spada)["sue"][0]["id"]
    dallo_status = di(client, master, canto)["concessa"]["id"]
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    assert "provvisoria" not in {c["name"] for c in inspect(engine).get_columns("pg_abilita")}
    with engine.begin() as conn:
        # nulla si cancella: l'istanza nata al primo uso resta, e ciò che lo status concedeva resta a chi lo aveva
        assert conn.execute(select(rev.pg_abilita.c.id, rev.pg_abilita.c.concessione_id).where(
            rev.pg_abilita.c.id.in_([sua, dallo_status])).order_by(rev.pg_abilita.c.id)).all() == sorted([(sua, None), (dallo_status, None)])
        assert conn.scalar(select(rev.pg_abilita.c.concessione_id).where(rev.pg_abilita.c.id == concessa)) is not None
        assert conn.scalar(select(func.count()).select_from(rev.concessione).where(rev.concessione.c.fonte_id == sid)) == 0
        assert rev.concessioni_degli_status(conn) == (0, 0)             # rieseguita non fa nulla
    engine.dispose()
    esito = prepara(__import__("app.config", fromlist=["x"]).DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        assert db.get(PgAbilita, sua).provvisoria is False and db.get(PgAbilita, concessa).concessione_id is not None
    engine.dispose()
    with engine.begin() as conn:
        assert rev.vincolate_con_usi(conn) == 0
    # il programma funziona: l'uso va ancora sull'istanza personale, che ora è del personaggio e resta
    usa(client, p1, concessa)
    togli_titolo(client, master, 1, tid)
    assert [(a["id"], a["usi"]) for a in di(client, master, spada)["sue"]] == [(sua, 2)]


def test_revision_0023_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        col = next(x for x in inspect(c).get_columns("pg_abilita") if x["name"] == "provvisoria")
        assert col["nullable"] is False
        assert {u["name"] for u in inspect(c).get_unique_constraints("pg_abilita")} == {"uq_pg_abilita_id_pg_id", "uq_pg_abilita_id_npc_id"}
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.connect() as c:
        command.downgrade(_config(c), revisione().down_revision)
    with eng.connect() as c:
        assert "provvisoria" not in {x["name"] for x in inspect(c).get_columns("pg_abilita")}
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0023_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0023_istanza_personale.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
