"""D88, D89 e D90 applicate al codice (docs/migrazione/archivio/D88_D90.md), con i numeri scritti nelle decisioni:
- una sola conversione fra gradi, `peso(g) = r ^ (g − 1)`, con `r` = 1,6 scritto nei dati e modificabile dal Master;
- D88: una concessione non abbassa mai un'abilità; riceverla di nuovo a un grado non superiore è un insight
  (I ricevuto al V → 15%, al IX → 2%, IV su VI → 39%, stesso grado → 100%), applicato da solo, notificato al Master
  che lo cambia o lo annulla, e che resta se la fonte si perde; il giocatore può invece riapprendere;
- D89: il progresso si matura al grado a cui si agisce. Prestito: Spada II 0% concessa a X, +5% → III 72%, +1% →
  III 99%. Blocco: VIII 0% bloccata a III, +10% → VIII 0,95%; V 20% bloccata a III, +50% → V 39,5%. Rami di
  un'abilità a X bloccata: Iaido IV con i rami a 0,5, +10% → 5%; con i rami a 0 nulla, e un avviso;
- D89: specializzazioni e varianti solo sull'istanza personale; l'istanza nata dal prestito al grado I, 0% si toglie;
- D90: uno status riapplicato consegna di nuovo, salvo un limite dichiarato sulla concessione («Morso del
  serpente» / «Veleno», «Trance»); l'editor segnala lo status che consegna un'abilità senza limite;
- la revisione 0024 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select

from app import progresso as PR
from app import regole
from app.db import SessionLocal, engine
from app.models import Consegna, Insight, PgAbilita, Regola, StatusIstanza, Ticket, UsoAbilita
from conftest import consegne_senza_oggetti
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_d61_d73 import riapprendi, usa
from test_d81 import applica, di, nuovo_status, spada_concessa, togli_status
from test_passo7a import cat, sfera
from test_passo7b import BONUS, DARDO, INSEGUE, particolare, scheda
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nuova
from test_passo7c import FENDENTE
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo
from test_passo11 import classe
from test_passo11 import dai as dai_classe
from test_passo8 import pg_id
from test_status_istanze import passa

API = "/api/abilita"
S = "/api/status"
pytestmark = pytest.mark.usefixtures("senza_esempi")
R = 1.6


# ---------------------------------------------------------------- aiuti

def avanza(client, h, iid, punti, atteso=200) -> dict:
    r = client.post(f"{API}/istanze/{iid}/avanza", json={"punti": punti}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def sua(client, h, abilita_id, pg=1) -> dict:
    [r] = di(client, h, abilita_id, pg)["sue"]
    return r


def blocca(client, h, status_id, abilita_id, grado, rami=1, pid=1, atteso=201, **kw) -> dict:
    r = client.post(f"{S}/portatori/pg/{pid}", json={"status": status_id, "blocco": {"abilita_id": abilita_id, "grado": grado,
                                                                                     "rami": rami}, **kw}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def consegna(client, h, abilita_id, grado, nome, pg=1, **extra) -> int:
    """Un titolo che consegna quell'abilità (non vincolata) a quel grado, dato al PG. Ritorna l'id del titolo."""
    tid = titolo(client, h, nome, concessioni=[{"oggetto_id": abilita_id, "vincolata": False,
                                                 "parametri": {"grado": grado}, **extra}])["id"]
    dai_titolo(client, h, pg, tid)
    return tid


def avvisi_master() -> list[Ticket]:
    with SessionLocal() as db:
        return list(db.scalars(select(Ticket).where(Ticket.kind == "avviso").order_by(Ticket.id)))


def vicino(valore: float, atteso: float, entro: float = 0.0051) -> bool:
    return abs(valore - atteso) <= entro


# ================================================================ la conversione unica

def test_the_weight_of_a_grade_and_the_exchange_are_one_function():
    assert PR.peso(1, R) == 1 and PR.peso(2, R) == R and vicino(PR.peso(10, R), 68.72)
    assert PR.cambio(5, 5, R) == 1
    # D89, la tabella «valore di 1% maturato»: agendo al grado X e agendo al grado III, secondo il grado personale
    a_x = {1: 69, 2: 43, 3: 27, 4: 17, 5: 10, 6: 7, 7: 4, 8: 3, 9: 2, 10: 1}
    a_iii = {3: 1, 4: 0.63, 5: 0.39, 6: 0.24, 7: 0.15, 8: 0.10, 9: 0.06, 10: 0.04}
    assert {g: round(PR.cambio(10, g, R)) for g in a_x} == a_x
    assert all(vicino(PR.cambio(3, g, R), v) for g, v in a_iii.items())
    # D89: «per 1% reale al grado VIII agendo al III servono 10,5 punti»
    assert vicino(1 / PR.cambio(3, 8, R), 10.5, 0.05)
    # il cambio si ricalcola a ogni grado raggiunto: superato un grado, il resto vale secondo il peso del grado dopo
    es = PR.avanza(2, 0, 5, x=10, rapporto=R, agito=lambda g: 10)
    assert (es.grado, round(es.pct)) == (3, 72) and [p["grado"] for p in es.passi] == [2, 3]
    assert vicino(es.passi[0]["punti"], 100 / R ** 8, 1e-6)          # i punti che servono a chiudere il grado II
    # l'insight è la stessa funzione: 100 punti maturati al grado ricevuto
    assert round(PR.avanza(5, 0, PR.INSIGHT_PUNTI, x=10, rapporto=R, agito=lambda g: 1).pct) == 15
    # al grado massimo i punti in più non spariscono: tornano indietro
    es = PR.avanza(10, 90, 30, x=10, rapporto=R, agito=lambda g: g)
    assert (es.grado, es.pct, es.avanzo) == (10, 100, 20)


def test_the_ratio_is_a_datum_the_master_changes(client, master, p1):
    with SessionLocal() as db:  # il seed lo scrive nei dati: non è una costante del codice
        assert db.get(Regola, regole.RAPPORTO_GRADI).valore == 1.6 == regole.rapporto_gradi(db)
    r = client.get("/api/regole", headers=master)
    # D345 (revisione 0074): anche la crescita delle specie per rarità
    assert r.status_code == 200 and [(x["chiave"], x["valore"], x["seed"]) for x in r.json()["regole"]] == [
        ("rapporto_gradi", 1.6, 1.6), *((regole.PREFISSO_CRESCITA + k, v, v) for k, v in regole.CRESCITA_SEED.items()),
        (regole.DADI_DEL_TAVOLO, 1.0, 1.0),  # revisione 0079: i dadi del tavolo dei giocatori, sì
        # D371 (revisione 0081): i gradi di partenza della visione, uno per campo
        *((regole.PREFISSO_VISIONE + k, float(v), float(v)) for k, v in regole.VISIONE_SEED.items()),
        (regole.LEGAME_PARTENZA, 50.0, 50.0), (regole.LEGAME_SOGLIA, 80.0, 80.0),  # D377 (revisione 0085)
        (regole.ESPONENTE_RARITA, 3.0, 3.0),  # D506 (revisione 0121): la vita a parole sono le fasce, qui l'esponente
        # D391 (revisione 0095): il backlash
        *((regole.PREFISSO_BACKLASH + "peso_" + k, v, v) for k, v in regole.BACKLASH_PESI.items()),
        (regole.BACKLASH_PCT_PER_PUNTO, 10.0, 10.0), (regole.BACKLASH_MOLT_LIVELLO, 2.0, 2.0), (regole.BACKLASH_BASE, 0.0, 0.0),
        *((regole.PREFISSO_BACKLASH + f"fascia_{k}_max", v, v) for k, v in regole.BACKLASH_SOGLIE.items()),
        *((k, v, v) for k, v in regole.MAGIA_DIVISORE.items()),  # D398 (revisione 0098): il divisore magico
        (regole.INTENSITA_PARTENZA, 1.0, 1.0),  # D443 (revisione 0103): l'intensità di una concessione che non la dice
        (regole.FUSIONE_FONTI_BASE, 2.0, 2.0),  # D446 (revisione 0104): le fonti di una fusione
        *((k, float(v), float(v)) for k, v in regole.EXP.items()),  # D408 (revisione 0100): l'EXP degli scontri
        *((k, float(v[0]), float(v[0])) for k, v in regole.NUMERI_DEL_GIOCO.items()),  # D410 (revisione 0101)
        *((k, float(v[0]), float(v[0])) for k, v in regole.COSTANTI_COME_DATI.items()),  # D461 (revisione 0106)
        (regole.TEMPO_SCARTO_MASSIMO, 0.0, 0.0),  # D471 (revisione 0108): lo scarto massimo dalla frontiera
        *((k, float(v[0]), float(v[0])) for k, v in regole.NUMERI_PNG.items())]  # D515 (revisione 0126): i PNG
    assert client.get("/api/regole", headers=p1).status_code == 403
    assert client.put("/api/regole/rapporto_gradi", json={"valore": 2}, headers=p1).status_code == 403
    assert client.put("/api/regole/rapporto_gradi", json={"valore": 0.5}, headers=master).status_code == 422
    assert client.put("/api/regole/inesistente", json={"valore": 2}, headers=master).status_code == 404
    # con il rapporto a 2, lo stesso prestito vale di più: vale da subito, in un punto solo
    spada, _ = spada_concessa(client, master, grado=3)
    concessa = di(client, master, spada)["concessa"]["id"]
    assert client.put("/api/regole/rapporto_gradi", json={"valore": 2}, headers=master).json()["regola"]["valore"] == 2  # D419
    r = avanza(client, master, concessa, 10)                        # I 0% agendo al III: 10 × 2² = 40%
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"]) == (1, 40)
    assert r["avanzamento"]["passi"][0]["cambio"] == 4


# ================================================================ D89: prestito

def test_loan_sword_ii_granted_at_x_plus_5_then_plus_1(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    mia = dai_abilita(client, master, spada, grado=2)["id"]
    tid = titolo(client, master, "Lama del re", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 10}}])["id"]
    dai_titolo(client, master, 1, tid)
    d = di(client, master, spada)
    # la scheda mostra il grado a cui agisce; la barra personale esiste ma non si vede
    assert (d["concessa"]["grado_abilita"], d["sue"][0]["grado_abilita"], d["sue"][0]["grado_proprio"]) == (10, 10, 2)
    assert d["sue"][0]["prestito"] is True and d["sue"][0]["barra_nascosta"] is True and d["sue"][0]["blocco"] is None
    assert d["concessa"]["barra_nascosta"] is False                  # il livello concesso non ha una barra
    assert avvisi_master() == []                                     # più alta della sua: nessun insight
    # +5% → III, 72%
    r = avanza(client, master, mia, 5)
    assert (r["avanzamento"]["grado_prima"], r["avanzamento"]["agito"]) == (2, 10)
    assert (r["avanzamento"]["grado"], round(r["avanzamento"]["pct"])) == (3, 72) and r["avvisi"] == []
    # +1% → III, 99%. Indicando il livello concesso avanza la sua istanza personale
    r = avanza(client, master, d["concessa"]["id"], 1)
    assert r["id"] == mia and (r["avanzamento"]["grado"], round(r["avanzamento"]["pct"])) == (3, 99)
    # finito il prestito la barra torna visibile com'è: nessuna conversione finale
    prima = sua(client, master, spada)
    togli_titolo(client, master, 1, tid)
    dopo = sua(client, master, spada)
    assert (dopo["grado"], dopo["pct"]) == (prima["grado"], prima["pct"]) == (3, 98.56)
    assert (dopo["barra_nascosta"], dopo["prestito"], dopo["grado_abilita"]) == (False, False, 3)
    # fuori dal prestito un avanzamento vale com'è, e superato il 100% passa al grado dopo
    r = avanza(client, master, mia, 2)
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"]) == (4, 0.56)


def test_a_loan_stops_amplifying_when_the_character_catches_up_and_x_is_just_x(client, master):
    spada, _ = spada_concessa(client, master, grado=3)
    concessa = di(client, master, spada)["concessa"]["id"]
    # I 0% agendo al III: 39,06 punti chiudono il grado I, 62,5 il II; dal III in poi il cambio è 1
    r = avanza(client, master, concessa, 100 / R ** 2 + 100 / R + 10)
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"]) == (3, 10)
    assert [p["agito"] for p in r["avanzamento"]["passi"]] == [3, 3, 3]
    mia = r["id"]
    assert sua(client, master, spada)["barra_nascosta"] is False     # lo ha raggiunto: non è più un prestito
    # arrivare a X durante la concessione non è niente di speciale: resta a X, e nasce la richiesta di sempre
    r = avanza(client, master, mia, 700)
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"], r["avanzamento"]["avanzo"]) == (10, 10, 0)
    assert r.get("richiesta_id") is not None
    # oltre il 100% del grado X i punti non si perdono (D93): passano a una nuova istanza, e il Master lo legge
    r = avanza(client, master, mia, 150)
    assert (r["avanzamento"]["pct"], r["avanzamento"]["avanzo"]) == (100, 0) and "nuova istanza" in r["avvisi"][0]
    assert [(f["nata"], f["punti"]) for f in r["avanzamento"]["flusso"]] == [(True, 60)]
    # solo il Master, solo punti sensati
    assert client.post(f"{API}/istanze/{mia}/avanza", json={"punti": 0}, headers=master).status_code == 422
    assert client.post(f"{API}/istanze/{mia}/avanza", json={"punti": -3}, headers=master).status_code == 422


# ================================================================ D89: blocco

def test_block_sword_viii_at_iii_and_sword_v_20_at_iii(client, master, p1):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    lancia = nuova(client, master, "skill", "Lancia")
    s_id = dai_abilita(client, master, spada, grado=8)["id"]
    l_id = dai_abilita(client, master, lancia, grado=5, pct=20)["id"]
    malus = nuovo_status(client, master, "Braccio spezzato", polarita="cattivo")["id"]
    r = blocca(client, master, malus, spada, 3, durata_s=60)
    riga = next(x for x in r["status"] if x["blocco"])
    assert riga["blocco"] == {"abilita_id": spada, "abilita": "Spada", "grado": 3, "rami": 1} and riga["durata_s"] == 60
    blocca(client, master, malus, lancia, 3, perenne=True)          # lo stesso status, un'altra abilità: un'altra istanza
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(StatusIstanza).where(StatusIstanza.blocco_abilita_id.is_not(None))) == 2
    # la usa al grado III; l'istanza personale non si tocca, e la scheda non mostra la sua barra
    d = sua(client, master, spada)
    assert (d["grado"], d["grado_abilita"], d["grado_proprio"], d["barra_nascosta"]) == (8, 3, 8, True)
    assert (d["blocco"]["grado"], d["blocco"]["status"], d["blocco"]["attivo"]) == (3, "Braccio spezzato", True)
    usa(client, p1, s_id)
    with SessionLocal() as db:
        assert db.scalar(select(UsoAbilita.grado).order_by(UsoAbilita.id.desc())) == 3
    # VIII 0% bloccata a III, dato 10% → VIII 0,95%
    r = avanza(client, master, s_id, 10)
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"], r["avanzamento"]["agito"]) == (8, 0.95, 3)
    # V 20% bloccata a III, dato 50% → V 39,5%
    r = avanza(client, master, l_id, 50)
    assert (r["avanzamento"]["grado"], round(r["avanzamento"]["pct"], 1)) == (5, 39.5)
    # il blocco dura quanto lo status: finito quello, l'abilità torna al suo grado e la barra si vede com'è
    passa(client, master, 60)
    d = sua(client, master, spada)
    assert (d["grado"], d["pct"], d["grado_abilita"], d["barra_nascosta"], d["blocco"]) == (8, 0.95, 8, False, None)
    assert sua(client, master, lancia)["grado_abilita"] == 3         # quello perenne resta finché il Master lo toglie
    # si toglie come ogni status
    togli_status(client, master, next(x["id"] for x in client.get(f"{S}/portatori/pg/1", headers=master).json()["status"] if x["blocco"]))
    assert sua(client, master, lancia)["grado_abilita"] == 5


def test_a_block_is_validated_never_raises_and_hides_a_hidden_status(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    canto = nuova(client, master, "skill", "Canto")
    passiva = nuova(client, master, "passiva", "Pelle dura")
    dai_abilita(client, master, spada, grado=4)
    dai_abilita(client, master, passiva)
    malus = nuovo_status(client, master, "Malocchio", polarita="cattivo")["id"]
    assert "non conosce" in blocca(client, master, malus, canto, 2, atteso=422)["detail"]
    assert "hanno i gradi" in blocca(client, master, malus, passiva, 1, atteso=422)["detail"].replace("\n", " ")
    assert "da 1 a 10" in blocca(client, master, malus, spada, 11, atteso=422)["detail"]
    r = client.post(f"{S}/portatori/pg/1", json={"status": malus, "blocco": {"abilita_id": spada, "grado": 2, "rami": 1.5}}, headers=master)
    assert r.status_code == 422
    assert client.post(f"{S}/portatori/pg/1", json={"status": malus, "blocco": {"abilita_id": spada, "grado": 2}}, headers=p1).status_code == 403
    # un blocco sopra il suo grado non alza nulla: limita e basta
    blocca(client, master, malus, spada, 9, perenne=True, visibile=False)
    d = sua(client, master, spada)
    assert (d["grado_abilita"], d["blocco"]["attivo"], d["barra_nascosta"]) == (4, False, False)
    assert avanza(client, master, d["id"], 10)["avanzamento"]["pct"] == 10   # e non cambia il progresso
    # D53: il giocatore non legge il nome di uno status nascosto, nemmeno come causa di un blocco
    mio = next(a for a in scheda(client, p1)["abilita"] if a["abilita_id"] == spada)
    assert (mio["blocco"]["status"], mio["blocco"]["status_id"], mio["blocco"]["istanza_id"]) == ("un effetto nascosto", None, None)
    assert d["blocco"]["status"] == "Malocchio"
    # due blocchi sulla stessa abilità: vale il grado più basso
    blocca(client, master, malus, spada, 2, perenne=True)
    assert sua(client, master, spada)["grado_abilita"] == 2
    # una concessione non abbassa mai (D88): è il blocco che limita, anche un livello concesso
    tid = titolo(client, master, "Lama", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 7}}])["id"]
    dai_titolo(client, master, 1, tid)
    d = di(client, master, spada)
    assert (d["concessa"]["grado"], d["concessa"]["grado_abilita"], d["sue"][0]["grado_abilita"]) == (7, 2, 2)


def test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    lampo = nuova(client, master, "skill", "Spada: Iaido: Lampo", deriva_da_id=iaido)
    dai_abilita(client, master, spada, grado=10)
    ramo = dai_abilita(client, master, iaido, grado=4)["id"]
    foglia = dai_abilita(client, master, lampo, grado=2)["id"]
    malus = nuovo_status(client, master, "Polso rotto", polarita="cattivo")["id"]
    lento = blocca(client, master, malus, spada, 3, rami=0.5, perenne=True)
    # Spada reale X bloccata a III, rami rallentati a 0,5: su «Spada: Iaido» al grado IV, dato 10% → vale 5%
    d = sua(client, master, iaido)
    assert (d["progresso_rami"], d["blocco"], d["grado_abilita"], d["barra_nascosta"]) == (0.5, None, 4, False)
    r = avanza(client, master, ramo, 10)
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"], r["avanzamento"]["moltiplicatore"]) == (4, 5, 0.5)
    assert "vale 50%" in r["avvisi"][0] and "Polso rotto" in r["avvisi"][0]
    # a qualsiasi profondità. D428: «Lampo» al II sotto Iaido IV (non padroneggiato) prende in prestito il III della
    # Spada bloccata, e agisce come al III (il cambio di D89: 10 × 1,6 = 16), poi rallentato a 0,5 → 8%
    assert avanza(client, master, foglia, 10)["avanzamento"]["pct"] == 8
    # sull'abilità stessa, a X, non c'è progresso da ridurre: resta a X con i suoi cicli
    assert (sua(client, master, spada)["grado"], sua(client, master, spada)["grado_abilita"]) == (10, 3)
    # con i rami bloccati (0): nessun avanzamento, e il Master viene avvisato
    togli_status(client, master, next(x["id"] for x in lento["status"] if x["blocco"]))
    blocca(client, master, malus, spada, 3, rami=0, perenne=True)
    assert sua(client, master, iaido)["progresso_rami"] == 0
    r = avanza(client, master, ramo, 10)
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"], r["avanzamento"]["passi"]) == (4, 5, [])
    assert "non produce nulla" in r["avvisi"][0] and r["avanzamento"]["avvisi"] == r["avvisi"]
    assert sua(client, master, iaido)["pct"] == 5


# ================================================================ D89: particolarità e istanza nata dal prestito

def test_specialisations_and_variants_only_on_the_personal_instance(client, master):
    spada, tid = spada_concessa(client, master, grado=10)
    dardo = nuova(client, master, "incantesimo", "Dardo", sfere=[sfera(cat(client, master), "Vis")], mech=DARDO)
    client.patch(f"/api/titoli/{tid}", json={"concessioni": [
        {"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 10}}, {"oggetto_id": dardo, "vincolata": True}]}, headers=master)
    concessa = di(client, master, spada)["concessa"]
    # un livello concesso a X non chiude cicli: niente specializzazione, niente ramo proposto, niente richiesta
    r = particolare(client, master, concessa["id"], "specializzazioni", BONUS, 422)
    assert "livello concesso" in r["detail"] and "istanza personale" in r["detail"]
    assert concessa["puo_evolvere"] is False and concessa["ciclo_chiuso"] is False
    r = particolare(client, master, di(client, master, dardo)["concessa"]["id"], "varianti", INSEGUE, 422)
    assert "livello concesso" in r["detail"]
    # nascono sull'istanza personale, e restano quando la fonte si perde
    mia = client.post(f"{API}/istanze/{concessa['id']}/personale", headers=master).json()["id"]
    imposta(client, master, mia, grado=10)
    particolare(client, master, mia, "specializzazioni", BONUS)
    mio_dardo = client.post(f"{API}/istanze/{di(client, master, dardo)['concessa']['id']}/personale", headers=master).json()["id"]
    particolare(client, master, mio_dardo, "varianti", INSEGUE)
    togli_titolo(client, master, 1, tid)
    assert [len(a["specializzazioni"]) for a in di(client, master, spada)["sue"]] == [1]
    assert [len(a["varianti"]) for a in di(client, master, dardo)["sue"]] == [1]


def test_the_loan_born_instance_goes_only_if_still_at_grade_i_zero(client, master, p1):
    spada, tid = spada_concessa(client, master, grado=10)
    usa(client, p1, di(client, master, spada)["concessa"]["id"])
    assert sua(client, master, spada)["provvisoria"] is True
    togli_titolo(client, master, 1, tid)
    assert di(client, master, spada) == {"concessa": None, "sue": []}      # grado I, 0%: si toglie con il suo storico
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(UsoAbilita)) == 0
    # resta se contiene un qualsiasi progresso dato dal Master, anche sotto l'1% (non c'è più la soglia)
    dai_titolo(client, master, 1, tid)
    r = avanza(client, master, di(client, master, spada)["concessa"]["id"], 0.01)   # 0,01 × 1,6⁹ = 0,69%
    assert (r["avanzamento"]["grado"], r["avanzamento"]["pct"]) == (1, 0.69)
    togli_titolo(client, master, 1, tid)
    assert [(a["grado"], a["pct"], a["provvisoria"]) for a in di(client, master, spada)["sue"]] == [(1, 0.69, False)]
    # un'abilità che il personaggio aveva già prima non si toglie mai, a qualunque percentuale
    lancia = nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, lancia)
    t2 = titolo(client, master, "Lanciere", concessioni=[{"oggetto_id": lancia, "vincolata": True, "parametri": {"grado": 6}}])["id"]
    dai_titolo(client, master, 1, t2)
    togli_titolo(client, master, 1, t2)
    assert [(a["grado"], a["pct"]) for a in di(client, master, lancia)["sue"]] == [(1, 0)]


# ================================================================ D88: insight

@pytest.mark.parametrize("suo, ricevuto, grado, pct", [
    (5, 1, 5, 15.26),     # grado I ricevuto al grado V → 15%
    (9, 1, 9, 2.33),      # al grado IX → 2%
    (6, 4, 6, 39.06),     # IV su VI → +39%
    (4, 4, 5, 0),         # stesso grado → +100%: un grado
])
def test_insight_values(client, master, suo, ricevuto, grado, pct):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=suo)["id"]
    consegna(client, master, spada, ricevuto, "Maestro d'armi")
    d = sua(client, master, spada)
    assert (d["id"], d["grado"], d["pct"]) == (mia, grado, pct) and round(d["pct"]) == round(pct)
    assert len(di(client, master, spada)["sue"]) == 1                 # non nasce un doppione e non scende


def test_insight_is_applied_alone_notified_and_survives_the_source(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=5, pct=10)["id"]
    tid = consegna(client, master, spada, 1, "Scuola di scherma")
    assert (sua(client, master, spada)["grado"], sua(client, master, spada)["pct"]) == (5, 25.26)
    # il Master ne ha notizia, e la scheda lo dice anche al giocatore
    [tk] = avvisi_master()
    assert tk.char_id == 1 and "Insight" in tk.title and "Spada" in tk.title and "25,26%" in tk.body
    [ins] = scheda(client, p1)["insight"]
    assert (ins["abilita"], ins["fonte"], ins["grado_concesso"], ins["grado_prima"], ins["pct_prima"]) == ("Spada", "Scuola di scherma", 1, 5, 10)
    assert (ins["grado_dopo"], ins["pct_dopo"], ins["stato"], ins["modificabile"], ins["istanza_id"]) == (5, 25.26, "applicato", True, mia)
    assert ins["ticket_id"] is None and ins["concessione_id"] is None            # dettagli del Master
    [m] = client.get("/api/insight", headers=master).json()["insight"]
    assert m["ticket_id"] == tk.id and m["concessione_id"] is not None and m["portatore"]
    assert client.get("/api/insight", headers=p1).status_code == 403
    # resta anche se la fonte si perde
    togli_titolo(client, master, 1, tid)
    assert (sua(client, master, spada)["grado"], sua(client, master, spada)["pct"]) == (5, 25.26)
    # il Master lo cambia…
    assert client.patch(f"/api/insight/{m['id']}", json={"punti": 50}, headers=p1).status_code == 403
    r = client.patch(f"/api/insight/{m['id']}", json={"punti": 50}, headers=master)
    assert r.status_code == 200 and (r.json()["insight"]["punti"], r.json()["insight"]["pct_dopo"]) == (50, 17.63)
    assert sua(client, master, spada)["pct"] == 17.63
    # …o lo annulla: l'istanza torna com'era
    r = client.post(f"/api/insight/{m['id']}/annulla", headers=master)
    assert r.status_code == 200 and r.json()["insight"]["stato"] == "annullato"
    assert (sua(client, master, spada)["grado"], sua(client, master, spada)["pct"]) == (5, 10)
    assert scheda(client, p1)["insight"] == [] and client.post(f"/api/insight/{m['id']}/annulla", headers=master).status_code == 409
    # ripreso il titolo, è una ricezione nuova: un altro insight
    dai_titolo(client, master, 1, tid)
    assert sua(client, master, spada)["pct"] == 25.26
    # se il Master ha già toccato l'istanza non si sa più che cosa togliere: lo corregge lui
    imposta(client, master, mia, pct=80)
    nuovo = client.get("/api/insight", headers=master).json()["insight"][0]
    assert nuovo["modificabile"] is False
    assert "Correggi a mano" in client.post(f"/api/insight/{nuovo['id']}/annulla", headers=master).json()["detail"]


def test_the_player_may_relearn_instead_of_the_insight(client, master, p1, p2):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=5)["id"]
    consegna(client, master, spada, 5, "Scuola di scherma")
    assert (sua(client, master, spada)["grado"], sua(client, master, spada)["pct"]) == (6, 0)
    [ins] = scheda(client, p1)["insight"]
    assert client.post(f"/api/characters/1/insight/{ins['id']}/riapprendi", headers=p2).status_code == 404
    r = client.post(f"/api/characters/1/insight/{ins['id']}/riapprendi", headers=p1)
    assert r.status_code == 201, r.text
    # niente insight: l'istanza di prima torna com'era, e accanto nasce la nuova, al grado I
    sue = {a["id"]: (a["grado"], a["pct"]) for a in r.json()["character"]["abilita"] if a["abilita_id"] == spada}
    assert sue == {mia: (5, 0), r.json()["istanza_id"]: (1, 0)} and r.json()["character"]["insight"] == []
    with SessionLocal() as db:
        i = db.get(Insight, ins["id"])
        assert (i.stato, i.nuova_istanza_id) == ("riappreso", r.json()["istanza_id"])
    assert client.post(f"/api/characters/1/insight/{ins['id']}/riapprendi", headers=p1).status_code == 409


def test_a_grant_never_lowers_and_a_bound_grant_gives_insight_when_the_source_arrives(client, master):
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    mia = dai_abilita(client, master, spada, pid=did, grado=6)["id"]
    scuola = classe(client, master, "Schermidore", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 4}}])["id"]
    erudito = classe(client, master, "Erudito")["id"]
    dai_classe(client, master, did, classe_id=scuola)
    d = di(client, master, spada, did)
    # una concessione più bassa non abbassa: usa il proprio grado; e riceverla è un insight (IV su VI → +39%)
    assert (d["concessa"]["grado"], d["concessa"]["grado_abilita"], d["sue"][0]["grado_abilita"]) == (4, 6, 6)
    assert (d["sue"][0]["id"], d["sue"][0]["grado"], d["sue"][0]["pct"]) == (mia, 6, 39.06)
    assert (d["sue"][0]["prestito"], d["sue"][0]["barra_nascosta"]) == (False, False)
    # lasciare l'albero e tornare non è riceverla di nuovo: la concessione torna a valere, senza un altro insight
    dai_classe(client, master, did, classe_id=erudito)
    assert client.delete(f"/api/classi/pg/{did}/{erudito}", headers=master).status_code == 200
    d = di(client, master, spada, did)
    assert d["concessa"]["grado"] == 4 and d["sue"][0]["pct"] == 39.06
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Insight)) == 1
        assert db.scalars(consegne_senza_oggetti()).all() == [1]


def test_insight_goes_to_the_instance_being_relearned_and_is_not_dropped_at_x(client, master):
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10)["id"]
    # la ha già al grado massimo e non la sta riapprendendo: l'insight va su un nuovo percorso (D92, al posto
    # dell'avviso «Insight non applicato»). 100 punti di grado III su un'istanza al grado I: II, 97,5%
    tid = consegna(client, master, spada, 3, "Scuola di scherma")
    assert [(a["grado"], a["pct"]) for a in di(client, master, spada)["sue"]] == [(10, 0), (2, 97.5)]
    [tk] = avvisi_master()
    assert "non applicato" not in tk.title and "Insight" in tk.title
    [ins] = client.get("/api/insight", headers=master).json()["insight"]
    seconda = ins["istanza_id"]
    assert seconda != prima and ins["istanza_nata"] is True
    # se la sta riapprendendo, l'insight va lì
    imposta(client, master, seconda, grado=4, pct=0)
    togli_titolo(client, master, 1, tid)
    dai_titolo(client, master, 1, tid)
    stato = {a["id"]: (a["grado"], a["pct"]) for a in di(client, master, spada)["sue"]}
    assert stato == {prima: (10, 0), seconda: (4, 62.5)}             # III su IV → 1 / 1,6 = 62,5%


def test_progress_matured_in_a_loan_counts_as_having_the_ability(client, master):
    """Ciò che il personaggio ha maturato sull'istanza nata dal prestito è già suo: riceverla di nuovo più in basso la
    conferma e dà l'insight. Il contenitore ancora vuoto invece non è nulla: la consegna lo riempie e basta."""
    spada, _ = spada_concessa(client, master, grado=6)
    concessa = di(client, master, spada)["concessa"]["id"]
    mia = client.post(f"{API}/istanze/{concessa}/personale", headers=master).json()["id"]
    consegna(client, master, spada, 1, "Scuola di scherma")
    assert [(a["id"], a["grado"], a["pct"], a["provvisoria"]) for a in di(client, master, spada)["sue"]] == [(mia, 1, 0, False)]
    assert avvisi_master() == []                                      # vuoto: confermato, nessun insight
    lancia = nuova(client, master, "skill", "Lancia")
    t2 = titolo(client, master, "Lanciere", concessioni=[{"oggetto_id": lancia, "vincolata": True, "parametri": {"grado": 6}}])["id"]
    dai_titolo(client, master, 1, t2)
    sua_lancia = client.post(f"{API}/istanze/{di(client, master, lancia)['concessa']['id']}/personale", headers=master).json()["id"]
    imposta(client, master, sua_lancia, grado=2, pct=50)
    consegna(client, master, lancia, 1, "Caserma")
    # II 50% + un insight di grado I: 80 punti chiudono il grado II (cambio 0,625), gli altri 20 valgono 0,39 al III
    assert [(a["id"], a["grado"], a["pct"], a["provvisoria"]) for a in di(client, master, lancia)["sue"]] == [(sua_lancia, 3, 7.81, False)]
    assert len(avvisi_master()) == 1


# ================================================================ D90: consegne degli status

def test_snake_bite_delivers_poison_again_at_every_new_application(client, master):
    veleno = next(s["id"] for s in client.get(S, headers=master).json()["status"] if s["nome"] == "Veleno")
    r = nuovo_status(client, master, "Morso del serpente", polarita="cattivo",
                     concessioni=[{"oggetto_id": veleno, "parametri": {"durata_s": 600}}])
    morso = r["id"]
    voce = next(s for s in r["status"] if s["id"] == morso)
    assert voce["concessioni"][0]["limite_consegne"] is None and voce["concessioni"][0]["avviso"] is None  # non è un'abilità

    def addosso(sid):
        return [x for x in client.get(f"{S}/portatori/pg/1", headers=master).json()["status"] if x["status_id"] == sid]
    m1 = applica(client, master, morso, perenne=True)
    [v] = addosso(veleno)
    # un altro stack del Morso non è un'applicazione nuova: non consegna di nuovo
    applica(client, master, morso, perenne=True)
    assert len(addosso(veleno)) == 1
    # curato il Veleno, finito il Morso, riapplicato: il Veleno torna
    togli_status(client, master, v["id"])
    for x in addosso(morso):
        togli_status(client, master, x["id"])
    assert addosso(veleno) == [] and m1
    applica(client, master, morso, perenne=True)
    assert len(addosso(veleno)) == 1
    with SessionLocal() as db:  # il programma conta le consegne, per personaggio e per concessione
        # (D112: Morso e Veleno concedono anche le loro abilità passive, vincolate: sono altre righe)
        [c] = db.scalars(select(Consegna).where(Consegna.concessione_id == voce["concessioni"][0]["id"])).all()
        assert (c.pg_id, c.npc_id, c.quante, c.concessione_id) == (1, None, 2, voce["concessioni"][0]["id"])


def test_trance_delivers_once_and_then_neither_delivery_nor_insight(client, master):
    canto = nuova(client, master, "skill", "Canto")
    r = nuovo_status(client, master, "Trance", concessioni=[{"oggetto_id": canto, "limite_consegne": 1}])
    trance = r["id"]
    riga = next(s for s in r["status"] if s["id"] == trance)["concessioni"][0]
    assert riga["limite_consegne"] == 1 and riga["avviso"] is None and "al massimo 1 volta" in riga["testo"]
    i1 = applica(client, master, trance, perenne=True)
    assert [(a["grado"], a["pct"]) for a in di(client, master, canto)["sue"]] == [(1, 0)]
    togli_status(client, master, i1)
    # alla seconda applicazione: nessuna consegna e nessun insight
    i2 = applica(client, master, trance, perenne=True)
    assert [(a["grado"], a["pct"]) for a in di(client, master, canto)["sue"]] == [(1, 0)]
    assert avvisi_master() == []
    with SessionLocal() as db:
        assert db.scalars(consegne_senza_oggetti()).all() == [1] and db.scalar(select(func.count()).select_from(Insight)) == 0
    # senza limite, la stessa riapplicazione è un insight: stesso grado → un grado. Per questo l'editor lo segnala
    togli_status(client, master, i2)
    r = client.patch(f"{S}/{trance}", json={"nome": "Trance", "polarita": "buono",
                                           "concessioni": [{"id": riga["id"], "oggetto_id": canto}]}, headers=master)
    assert r.status_code == 200, r.text
    riga = next(s for s in r.json()["status"] if s["id"] == trance)["concessioni"][0]
    assert riga["limite_consegne"] is None and "insight" in riga["avviso"]
    assert [(a["grado"], a["pct"]) for a in di(client, master, canto)["sue"]] == [(1, 0)]   # cambiare il limite non consegna
    applica(client, master, trance, perenne=True)
    assert [(a["grado"], a["pct"]) for a in di(client, master, canto)["sue"]] == [(2, 0)]
    assert len(avvisi_master()) == 1
    # vuoto vuol dire «senza limite», non zero: lo zero è rifiutato
    r = client.patch(f"{S}/{trance}", json={"nome": "Trance", "polarita": "buono",
                                           "concessioni": [{"id": riga["id"], "oggetto_id": canto, "limite_consegne": 0}]}, headers=master)
    assert r.status_code == 422


def test_the_limit_is_a_field_of_every_grant_and_the_warning_is_only_for_statuses(client, master):
    canto = nuova(client, master, "skill", "Canto")
    dai_abilita(client, master, canto, grado=3)
    t = titolo(client, master, "Cantore", concessioni=[{"oggetto_id": canto, "limite_consegne": 1}])
    riga = next(x for x in t["titoli"] if x["id"] == t["id"])["concessioni"][0]
    assert (riga["limite_consegne"], riga["avviso"]) == (1, None)      # l'avviso è per gli status (D90)
    dai_titolo(client, master, 1, t["id"])
    assert (sua(client, master, canto)["grado"], sua(client, master, canto)["pct"]) == (3, 39.06)   # I su III: 39%, ma…
    assert len(avvisi_master()) == 1
    togli_titolo(client, master, 1, t["id"])
    dai_titolo(client, master, 1, t["id"])                                                          # …una volta sola
    assert sua(client, master, canto)["pct"] == 39.06 and len(avvisi_master()) == 1


# ================================================================ la revisione 0024

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0024").module


def test_revision_0024_back_and_forth(client, master, p1):
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0024", "0023")
    assert rev.RAPPORTO_GRADI == regole.REGOLE[rev.REGOLA_RAPPORTO]["seed"] and rev.REGOLA_RAPPORTO == regole.RAPPORTO_GRADI
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=5)["id"]
    consegna(client, master, spada, 1, "Scuola di scherma", limite_consegne=3)
    malus = nuovo_status(client, master, "Braccio spezzato", polarita="cattivo")["id"]
    blocca(client, master, malus, spada, 2, rami=0.5, perenne=True)
    client.put("/api/regole/rapporto_gradi", json={"valore": 2}, headers=master)
    engine.dispose()
    with engine.begin() as conn:
        assert rev.particolarita_su_concesse(conn) == [] and rev.regola_di_partenza(conn) is False
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    insp = inspect(engine)
    assert not {"regola", "consegna", "insight"} & set(insp.get_table_names())
    assert not set(rev.COLONNE_BLOCCO) & {c["name"] for c in insp.get_columns("status_istanza")}
    assert "limite_consegne" not in {c["name"] for c in insp.get_columns("concessione")}
    with engine.begin() as conn:
        # l'avanzamento dell'insight resta al personaggio; lo status che bloccava resta addosso come status qualsiasi
        from sqlalchemy import Column, Float, Integer, MetaData, Table
        md = MetaData()
        pa = Table("pg_abilita", md, Column("id", Integer, primary_key=True), Column("grado", Integer), Column("pct", Float))
        si = Table("status_istanza", md, Column("id", Integer, primary_key=True), Column("status_id", Integer))
        assert conn.execute(select(pa.c.grado, pa.c.pct).where(pa.c.id == mia)).one() == (5, pytest.approx(15.2588, abs=1e-3))
        assert conn.scalars(select(si.c.status_id)).all() == [malus]
    engine.dispose()
    esito = prepara(__import__("app.config", fromlist=["x"]).DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        assert db.get(Regola, regole.RAPPORTO_GRADI).valore == 1.6              # il valore scelto si è perso: torna il seed
        assert db.scalar(select(func.count()).select_from(Insight)) == 0
        assert db.scalar(select(func.count()).select_from(Consegna)) == 0
        assert db.get(PgAbilita, mia).pct == pytest.approx(15.2588, abs=1e-3)
        assert db.scalars(select(StatusIstanza.blocco_abilita_id)).all() == [None]
    # il programma funziona: un blocco nuovo, un avanzamento
    engine.dispose()
    blocca(client, master, malus, spada, 2, perenne=True)
    assert sua(client, master, spada)["grado_abilita"] == 2
    assert avanza(client, master, mia, 10)["avanzamento"]["agito"] == 2


def test_revision_0024_lists_particularities_on_granted_levels_without_moving_them(client, master):
    """D89: ciò che oggi è agganciato a un livello concesso va elencato, non spostato."""
    rev = revisione()
    spada, _ = spada_concessa(client, master, grado=10)
    concessa = di(client, master, spada)["concessa"]["id"]
    vecchia = nuova(client, master, "passiva", "Vecchia")   # D112: una specializzazione concede sempre un'abilità
    with SessionLocal() as db:  # una particolarità nata prima di D89, quando sul livello concesso si poteva
        from app.models import Particolarita, User
        db.add(Particolarita(istanza_id=concessa, tipo="specializzazione", mech={"v": 1, "effetti": [], "interazioni": [],
                                                                                "rider": [], "etichette": ["Vecchia"]},
                             mech_versione=1, concessa_da=db.scalar(select(User.id).where(User.role == "master")),
                             grado_nascita=10, ciclo=1, abilita_id=vecchia))
        db.commit()
    engine.dispose()
    with engine.begin() as conn:
        [x] = rev.particolarita_su_concesse(conn)
        assert (x["tipo"], x["istanza_id"], x["abilita"], x["pg_id"]) == ("specializzazione", concessa, "Spada", 1)
    engine.dispose()
    assert len(di(client, master, spada)["concessa"]["specializzazioni"]) == 1     # resta dov'è


def test_revision_0024_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    rev = revisione()
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        insp = inspect(c)
        assert {"regola", "consegna", "insight"} <= set(insp.get_table_names())
        assert set(rev.COLONNE_BLOCCO) <= {x["name"] for x in insp.get_columns("status_istanza")}
        assert {f["referred_table"] for f in insp.get_foreign_keys("consegna")} == {"concessione", "characters", "npcs"}
        assert {f["referred_table"] for f in insp.get_foreign_keys("insight")} == {"concessione", "characters", "npcs", "pg_abilita",
                                                                                 "abilita", "tickets"}
        assert "abilita" in {f["referred_table"] for f in insp.get_foreign_keys("status_istanza")}
        # D345 (revisione 0074): più la crescita delle specie per rarità
        assert set(c.execute(select(rev.regola.c.chiave, rev.regola.c.valore)).all()) == {
            ("rapporto_gradi", 1.6), *((regole.PREFISSO_CRESCITA + k, v) for k, v in regole.CRESCITA_SEED.items())}
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.begin() as c:
        assert rev.regola_di_partenza(c) is False                                         # idempotente
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)
    with eng.connect() as c:
        assert not {"regola", "consegna", "insight"} & set(inspect(c).get_table_names())
        command.downgrade(_config(c), rev.down_revision)                                  # rieseguita: non fa nulla
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()


def test_each_new_table_has_one_module():
    """Entità, non stringhe: una tabella, un modulo che la legge e la scrive."""
    app = Path(__file__).resolve().parent.parent / "app"
    for modello, modulo in (("Regola", "regole.py"), ("Consegna", "consegne.py"), ("Insight", "insight.py")):
        usano = sorted(f.name for f in app.rglob("*.py") if f.name != "models.py"
                       and any(modello in riga for riga in f.read_text(encoding="utf-8").splitlines()
                               if riga.startswith(("from .models import", "from ..models import"))))
        assert usano == [modulo], (modello, usano)
