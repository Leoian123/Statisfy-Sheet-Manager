"""D101 e D103 applicate al codice (docs/migrazione/archivio/D101_D103.md), con i numeri scritti nelle decisioni:
- D101: il progresso assegnato dal Master oltre il 100% del grado X passa uno a uno, senza cambio dei pesi. Spada X
  100% da sola, +10% → nuova Spada al I, 10%; portare la nuova da I a X richiede 900 punti, dati all'una o
  all'altra; l'insight resta com'era (D92): Spada X ricevuta al V → nuova istanza al IV, 34%;
- D103: ricevendo più in alto un'abilità che si ha già si può scegliere di tenere separate le istanze. Spada II 50%
  consegnata al V: predefinito → V, 36,6%; separazione → Spada II 50% e Spada V 0%, senza insight."""
import pytest

from app import pg_abilita as PA
from app import progresso as PR
from app.db import SessionLocal
from app.models import Character, PgAbilita
from test_d61_d73 import riapprendi
from test_d81 import di, nuovo_status
from test_d88_d90 import avanza, avvisi_master, blocca, consegna
from test_d91_d95 import insight_del_master, stato, voci
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nuova, scheda

pytestmark = pytest.mark.usefixtures("senza_esempi")
R = 1.6


# ================================================================ D101: oltre X, uno a uno

def test_d101_sword_x_full_plus_ten_opens_a_new_sword_at_i_ten(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=10, pct=100)["id"]
    r = avanza(client, master, mia, 10)
    a = r["avanzamento"]
    assert (a["grado"], a["pct"], a["avanzo"]) == (10, 100, 0)          # il nodo resta a X, 100%; nulla resta fuori
    [f] = a["flusso"]
    assert (f["nata"], f["punti"], f["grado_prima"], f["pct_prima"], f["grado"], f["pct"]) == (True, 10, 1, 0, 1, 10)
    assert stato(client, master, spada) == [(10, 100), (1, 10)]
    [avviso] = r["avvisi"]                                               # il Master sa dove è finito l'eccesso
    assert "nuova istanza" in avviso and "10 punti" in avviso and "grado 1, 10%" in avviso and "correggila" in avviso


def test_d101_the_advance_that_reaches_x_passes_its_excess_one_to_one(client, master):
    """Vale anche per l'avanzamento che porta l'istanza a X, non solo per i punti dati a un'istanza già piena."""
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=9, pct=50)["id"]
    a = avanza(client, master, mia, 175)["avanzamento"]                  # 50 chiudono il IX, 100 riempiono il X, 25 passano
    [f] = a["flusso"]
    assert (a["grado"], a["pct"], f["nata"], f["punti"], f["grado"], f["pct"]) == (10, 100, True, 25, 1, 25)


def test_d101_from_i_to_x_takes_nine_hundred_points_given_to_either(client, master):
    """Portare la nuova istanza da I a X richiede 900 punti (nove gradi interi), assegnati all'una o all'altra."""
    # tutti al nodo padroneggiato
    spada = nuova(client, master, "skill", "Spada")
    nodo = dai_abilita(client, master, spada, grado=10, pct=100)["id"]
    a = avanza(client, master, nodo, 899)["avanzamento"]
    assert stato(client, master, spada) == [(10, 100), (9, 99)] and a["flusso"][0]["punti"] == 899
    avanza(client, master, nodo, 1)
    assert stato(client, master, spada) == [(10, 100), (10, 0)] and voci(client, master, spada) == [(20, 2)]   # X + X = XX
    # tutti alla nuova istanza
    lancia = nuova(client, master, "skill", "Lancia")
    nodo_l = dai_abilita(client, master, lancia, grado=10, pct=100)["id"]
    nuova_l = riapprendi(client, master, nodo_l)["id"]
    a = avanza(client, master, nuova_l, 899)["avanzamento"]
    assert stato(client, master, lancia) == [(10, 100), (9, 99)] and a["flusso"] == []
    avanza(client, master, nuova_l, 1)
    assert stato(client, master, lancia) == [(10, 100), (10, 0)] and voci(client, master, lancia) == [(20, 2)]
    # un po' all'una e un po' all'altra
    ascia = nuova(client, master, "skill", "Ascia")
    nodo_a = dai_abilita(client, master, ascia, grado=10, pct=100)["id"]
    avanza(client, master, nodo_a, 250)
    nuova_a = avanza(client, master, nodo_a, 250)["avanzamento"]["flusso"][0]["istanza_id"]
    assert stato(client, master, ascia) == [(10, 100), (6, 0)]
    avanza(client, master, nuova_a, 400)
    assert stato(client, master, ascia) == [(10, 100), (10, 0)] and voci(client, master, ascia) == [(20, 2)]


@pytest.mark.parametrize("grado, pct, punti", [(1, 0, 10), (4, 37.5, 280), (9, 50, 100), (9, 50, 1200), (2, 0, 33.3)])
def test_d101_given_to_the_mastered_node_or_to_the_new_instance_is_the_same(client, master, grado, pct, punti):
    esiti = []
    for nome, al_nodo in (("Spada", True), ("Lancia", False)):
        abilita = nuova(client, master, "skill", nome)
        nodo = dai_abilita(client, master, abilita, grado=10, pct=100)["id"]
        altra = riapprendi(client, master, nodo)["id"]
        imposta(client, master, altra, grado=grado, pct=pct)
        avanza(client, master, nodo if al_nodo else altra, punti)
        esiti.append((stato(client, master, abilita), voci(client, master, abilita)))
    assert esiti[0] == esiti[1]


def test_d101_a_block_weighs_the_same_whichever_instance_receives_the_points(client, master):
    """Il cambio dei pesi resta per ciò che arriva da fuori: un blocco (D89) vale su chi riceve i punti come se il
    Master li avesse dati a lui. Dati al nodo o alla nuova istanza, lo stesso."""
    malus = nuovo_status(client, master, "Braccio spezzato", polarita="cattivo")["id"]
    esiti = []
    for nome, al_nodo in (("Spada", True), ("Lancia", False)):
        abilita = nuova(client, master, "skill", nome)
        nodo = dai_abilita(client, master, abilita, grado=10, pct=100)["id"]
        altra = riapprendi(client, master, nodo)["id"]
        blocca(client, master, malus, abilita, 3, perenne=True)
        avanza(client, master, nodo if al_nodo else altra, 500)
        esiti.append(stato(client, master, abilita))
    atteso = PR.avanza(1, 0, 500, x=10, rapporto=R, agito=lambda g: min(g, 3))   # dal IV il blocco al III riduce: senza, sarebbe al VI
    assert esiti[0] == esiti[1] == [(10, 100), (atteso.grado, round(atteso.pct, 2))] and atteso.grado == 5


def test_d101_an_insight_at_x_is_still_converted_with_the_weights(client, master, p1):
    """D92, invariato: l'insight non è progresso assegnato, è il valore di una concessione ricevuta."""
    spada = nuova(client, master, "skill", "Spada")
    dai_abilita(client, master, spada, grado=10)
    consegna(client, master, spada, 5, "Scuola di scherma")             # Spada X, ricevuta al V
    atteso = PR.avanza(1, 0, PR.INSIGHT_PUNTI, x=10, rapporto=R, agito=lambda g: 5)
    assert (atteso.grado, round(atteso.pct)) == (4, 34)
    assert stato(client, master, spada) == [(10, 0), (4, round(atteso.pct, 2))]
    [ins] = scheda(client, p1)["insight"]
    assert (ins["verso"], ins["istanza_nata"], ins["grado_concesso"], ins["grado_dopo"]) == ("ricevuto", True, 5, 4)


def test_d101_overflow_function_one_to_one_without_a_grade_and_converted_with_it(client, master):
    """`oltre_x` è il solo punto che fa passare il progresso oltre X: senza grado uno a uno (D101), con il grado
    ricevuto il cambio dei pesi (un insight, D92)."""
    spada = nuova(client, master, "skill", "Spada")
    dai_abilita(client, master, spada, grado=10, pct=100)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        flusso, fuori = PA.oltre_x(db, pg, spada, 20)
        assert fuori == 0 and [(f["nata"], f["punti"], f["grado"], f["pct"]) for f in flusso] == [(True, 20, 1, 20)]
        db.rollback()
        flusso, fuori = PA.oltre_x(db, pg, spada, 20, grado=10)
        atteso = PR.avanza(1, 0, 20, x=10, rapporto=R, agito=lambda g: 10)
        assert fuori == 0 and [(f["grado"], f["pct"]) for f in flusso] == [(atteso.grado, round(atteso.pct, 2))]
        assert atteso.grado == 5
        db.rollback()


# ================================================================ D103: tenere separate le istanze

def _spada_ii_50_consegnata_al_v(client, master) -> tuple[int, int]:
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=2, pct=50)["id"]
    consegna(client, master, spada, 5, "Scuola di scherma")
    return spada, mia


def test_d103_default_climbs_and_separation_keeps_both(client, master, p1):
    spada, mia = _spada_ii_50_consegnata_al_v(client, master)
    # predefinito (D91): una Spada al V, 36,6%, e il Master legge che il giocatore può tenerle separate
    assert stato(client, master, spada) == [(5, 36.62)]
    [tk] = avvisi_master()
    assert "tenere separate" in tk.body and "riapprendere l'abilità da zero" not in tk.body
    [ins] = scheda(client, p1)["insight"]
    assert (ins["verso"], ins["modificabile"]) == ("percorso", True)
    # il giocatore sceglie la separazione: Spada II 50% e Spada V 0%, senza insight
    r = client.post(f"/api/characters/1/insight/{ins['id']}/separa", headers=p1)
    assert r.status_code == 201, r.text
    nata = r.json()["istanza_id"]
    assert nata != mia and r.json()["character"]["insight"] == []
    assert stato(client, master, spada) == [(2, 50), (5, 0)] and voci(client, master, spada) == [(2, 1), (5, 1)]
    with SessionLocal() as db:
        n = db.get(PgAbilita, nata)                                      # è sua: non vincolata, non provvisoria
        assert (n.pg_id, n.abilita_id, n.concessione_id, n.provvisoria, n.fuso_in_id) == (1, spada, None, False, None)
    # l'insight non è più applicato, e ricorda l'istanza nata; il Master ne ha notizia
    assert insight_del_master(client, master) == []
    [fatto] = client.get("/api/insight?stato=riappreso", headers=master).json()["insight"]
    assert (fatto["id"], fatto["verso"], fatto["nuova_istanza_id"], fatto["modificabile"]) == (ins["id"], "percorso", nata, False)
    avviso = avvisi_master()[-1]
    assert "Istanze separate" in avviso.title and "grado 2, 50%" in avviso.body and "grado 5, 0%" in avviso.body
    # la scelta è una: dopo non c'è più nulla da separare, né da annullare o cambiare
    assert client.post(f"/api/characters/1/insight/{ins['id']}/separa", headers=p1).status_code == 409
    assert client.post(f"/api/insight/{ins['id']}/annulla", headers=master).status_code == 409
    assert client.patch(f"/api/insight/{ins['id']}", json={"punti": 100}, headers=master).status_code == 409


def test_d103_separated_instances_follow_the_ordinary_rules(client, master, p1):
    """All'uso vale la più alta, avanzano uno a uno, e si fondono quando sono tutte e due a X (D100)."""
    spada, mia = _spada_ii_50_consegnata_al_v(client, master)
    [ins] = scheda(client, p1)["insight"]
    nata = client.post(f"/api/characters/1/insight/{ins['id']}/separa", headers=p1).json()["istanza_id"]
    assert {v["grado_abilita"] for v in di(client, master, spada)["sue"]} == {5}     # il grado dell'abilità: la più alta
    # uno a uno, ognuna per conto suo (D94): nessun cambio dei pesi fra le due
    a = avanza(client, master, mia, 10)["avanzamento"]
    assert (a["grado"], a["pct"], a["agito"]) == (2, 60, 2)
    a = avanza(client, master, nata, 10)["avanzamento"]
    assert (a["grado"], a["pct"], a["agito"]) == (5, 10, 5)
    assert stato(client, master, spada) == [(2, 60), (5, 10)]
    # la prima a X è il nodo; quando ci arriva anche l'altra si fondono (X + X = XX)
    avanza(client, master, nata, 490)
    assert voci(client, master, spada) == [(2, 1), (10, 1)]
    avanza(client, master, mia, 740)
    assert stato(client, master, spada) == [(10, 0), (10, 0)] and voci(client, master, spada) == [(20, 2)]


def test_d103_delivered_at_x_the_separated_instance_is_the_mastered_node(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=2)["id"]
    consegna(client, master, spada, 10, "Scuola di scherma")
    [ins] = insight_del_master(client, master)
    # il Master può fare la scelta al posto del giocatore
    r = client.post(f"/api/characters/1/insight/{ins['id']}/separa", headers=master)
    assert r.status_code == 201, r.text
    assert stato(client, master, spada) == [(2, 0), (10, 0)] and voci(client, master, spada) == [(2, 1), (10, 1)]
    with SessionLocal() as db:
        assert PA.nodo_padroneggiato(db, db.get(Character, 1), spada).id == r.json()["istanza_id"]
        assert PA.istanza_in_apprendimento(db, db.get(Character, 1), spada, crea=False).id == mia


def test_d103_only_for_a_climb_only_while_untouched_only_for_ones_own_character(client, master, p1, p2):
    # un insight sul grado che aveva (D88) non è una salita: lì la scelta resta «riapprendi»
    lancia = nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, lancia, grado=6)
    consegna(client, master, lancia, 4, "Scuola di lancia")
    [ricevuto] = scheda(client, p1)["insight"]
    r = client.post(f"/api/characters/1/insight/{ricevuto['id']}/separa", headers=p1)
    assert r.status_code == 409 and "non è salito" in r.json()["detail"]
    # la salita: «riapprendi» resta rifiutato, e dice che cosa si può scegliere
    spada, mia = _spada_ii_50_consegnata_al_v(client, master)
    ins = next(i for i in scheda(client, p1)["insight"] if i["abilita_id"] == spada)
    r = client.post(f"/api/characters/1/insight/{ins['id']}/riapprendi", headers=p1)
    assert r.status_code == 409 and "tenere separate" in r.json()["detail"]
    # non per il personaggio di un altro, né con l'insight di un altro personaggio
    assert client.post(f"/api/characters/1/insight/{ins['id']}/separa", headers=p2).status_code in (403, 404)
    assert client.post(f"/api/characters/2/insight/{ins['id']}/separa", headers=p2).status_code == 404
    assert client.post("/api/characters/1/insight/999999/separa", headers=p1).status_code == 404
    # se l'istanza è cambiata dopo la salita non si sa più che cosa separare: lo corregge il Master a mano
    avanza(client, master, mia, 5)
    r = client.post(f"/api/characters/1/insight/{ins['id']}/separa", headers=p1)
    assert r.status_code == 409 and "cambiata" in r.json()["detail"]
    assert len(stato(client, master, spada)) == 1


def test_d103_the_function_that_gives_the_separated_instance(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=2, pct=50)["id"]
    with SessionLocal() as db:
        r = db.get(PgAbilita, mia)
        n = PA.ricevi_separata(db, r, 5)
        assert n.id != r.id and (n.grado, n.pct, n.parent_id, n.concessione_id) == (5, 0, r.parent_id, None)
        assert (r.grado, r.pct) == (2, 50)
        with pytest.raises(PA.IstanzaNonValida):
            PA.ricevi_separata(db, r, 11)                                # mai oltre il grado X
        db.rollback()
