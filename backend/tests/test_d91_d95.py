"""D91–D95 applicate al codice (docs/migrazione/archivio/D91_D95.md), con i numeri scritti nelle decisioni:
- D91: consegnata più in alto, si sale e il proprio percorso diventa insight. Spada II 0% consegnata al V → V, 24,4%;
  nessuna Spada consegnata al V → V, 0%; Spada VI consegnata al IV → VI, +39%; II 50% consegnata al V → V, 36,6%;
- D92: un insight a chi ha l'abilità solo a X va su un nuovo percorso. Spada X + insight di grado I → nuova Spada al
  II, 0%; Spada X e Spada IV 10% → nessuna nuova istanza, la IV sale di circa 24 punti;
- D93: il progresso oltre X, 100% passa allo stesso modo; dal Master, uno a uno (D101: tests/test_d101_d103.py);
- D94: riapprendere matura uno a uno. Spada X e nuova Spada I 0%, +10% → I, 10%;
- D95: una concessione vincolata dà l'insight una volta sola, la prima volta che vale. Guerriero con Spada VI, il
  Master aggiunge «Spada III» vincolata alla classe → insight una volta; lascia e riprende la classe → nessuno;
- la revisione 0028 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select

from app import pg_abilita as PA
from app import progresso as PR
from app.db import SessionLocal, engine
from app.models import Character, Consegna, Insight, PgAbilita
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_d61_d73 import riapprendi
from test_d81 import applica, di, nuovo_status, togli_status
from test_d88_d90 import avanza, avvisi_master, blocca, consegna, sua, vicino
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nuova, scheda
from test_passo7c import FENDENTE
from test_passo8 import pg_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo
from test_passo11 import classe
from test_passo11 import dai as dai_classe

API = "/api/abilita"
K = "/api/classi"
pytestmark = pytest.mark.usefixtures("senza_esempi")
R = 1.6


def stato(client, h, abilita_id, pg=1) -> list[tuple]:
    """[(grado, pct)] delle istanze personali di quell'abilità, dalla più vecchia. Sono le righe: di un nodo
    padroneggiato con cui altre istanze si sono fuse (D100) ci sono tutti i percorsi, ognuno con il suo grado (1..X)."""
    righe = [g for a in di(client, h, abilita_id, pg)["sue"] for g in a["percorsi"]]
    return [(g["grado"], g["pct"]) for g in sorted(righe, key=lambda g: g["id"])]


def voci(client, h, abilita_id, pg=1) -> list[tuple]:
    """[(grado del nodo, quanti percorsi)] delle voci personali di quell'abilità sulla scheda, dalla più vecchia (D100)."""
    return [(a["grado_nodo"], len(a["percorsi"])) for a in sorted(di(client, h, abilita_id, pg)["sue"], key=lambda a: a["id"])]


def insight_del_master(client, h) -> list[dict]:
    return client.get("/api/insight", headers=h).json()["insight"]


# ================================================================ D91: consegnata più in alto

def test_the_value_of_ones_own_path_is_one_isolated_function():
    # l'ipotesi di chi implementa: il grado intero più la percentuale già maturata, in punti del proprio grado
    assert PR.punti_del_percorso(0) == 100 and PR.punti_del_percorso(50) == 150 and PR.punti_del_percorso(100) == 200
    # peso(II) × (1 + 0,5) / peso(V) = 36,6%
    assert vicino(PR.punti_del_percorso(50) * PR.cambio(2, 5, R), 36.62)


@pytest.mark.parametrize("suo, pct, consegnato, grado, atteso", [
    (2, 0, 5, 5, 24.41),      # Spada II 0%, consegnata al V → V, 24,4%
    (None, 0, 5, 5, 0),       # nessuna Spada, consegnata al V → V, 0%
    (6, 0, 4, 6, 39.06),      # Spada VI, consegnata al IV → VI, +39% (D88, invariato)
    (2, 50, 5, 5, 36.62),     # l'ipotesi: II 50% consegnata al V → V, 36,6%
    (5, 0, 5, 6, 0),          # uguali → +100%, un grado
    (9, 100, 10, 10, 100),    # IX 100% consegnata al X: 200 punti di grado IX valgono 125 al X. L'eccesso non si perde (D93)
])
def test_delivered_higher_the_character_climbs_and_its_path_becomes_insight(client, master, suo, pct, consegnato, grado, atteso):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=suo, pct=pct)["id"] if suo else None
    consegna(client, master, spada, consegnato, "Maestro d'armi")
    d = sua(client, master, spada) if (suo, consegnato) != (9, 10) else min(di(client, master, spada)["sue"], key=lambda a: a["id"])
    assert (d["grado"], d["pct"]) == (grado, atteso)
    assert mia is None or d["id"] == mia                              # è la sua istanza che sale: non nasce un doppione
    if (suo, consegnato) == (9, 10):                                  # 25 punti di grado X in più = 40 di grado IX: nuovo percorso
        [_, nuova_istanza] = stato(client, master, spada)
        atteso_nuovo = PR.avanza(1, 0, 40, x=10, rapporto=R, agito=lambda g: 9)
        assert nuova_istanza == (atteso_nuovo.grado, round(atteso_nuovo.pct, 2)) and atteso_nuovo.avanzo == 0


def test_whoever_had_the_ability_never_ends_below_or_level_with_who_did_not(client, master):
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada")
    dai_abilita(client, master, spada, grado=1)                       # il PG 1 la aveva appena cominciata; Dante no
    tid = titolo(client, master, "Maestro d'armi", concessioni=[{"oggetto_id": spada, "parametri": {"grado": 5}}])["id"]
    dai_titolo(client, master, 1, tid)
    dai_titolo(client, master, did, tid)
    con, senza = sua(client, master, spada), sua(client, master, spada, did)
    assert (senza["grado"], senza["pct"]) == (5, 0) and (con["grado"], con["pct"]) == (5, 15.26)


def test_the_climb_is_registered_notified_changed_and_undone(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=2, pct=50)["id"]
    tid = consegna(client, master, spada, 5, "Scuola di scherma")
    assert stato(client, master, spada) == [(5, 36.62)]
    [tk] = avvisi_master()
    assert tk.char_id == 1 and "sale al grado 5" in tk.title and "36,62%" in tk.body and "grado 2, 50%" in tk.body
    [ins] = scheda(client, p1)["insight"]
    assert (ins["verso"], ins["istanza_nata"], ins["grado_concesso"], ins["punti"], ins["istanza_id"]) == ("percorso", False, 5, 150, mia)
    assert (ins["grado_prima"], ins["pct_prima"], ins["grado_dopo"], ins["pct_dopo"]) == (2, 50, 5, 36.62)
    # resta anche se la fonte si perde
    togli_titolo(client, master, 1, tid)
    assert stato(client, master, spada) == [(5, 36.62)]
    # qui non c'è un insight da scambiare con un nuovo percorso dal grado I: il giocatore è salito. Ciò che può
    # scegliere è tenere separate le due istanze (D103: tests/test_d101_d103.py)
    r = client.post(f"/api/characters/1/insight/{ins['id']}/riapprendi", headers=p1)
    assert r.status_code == 409 and "D103" in r.json()["detail"]
    # il Master cambia quanto vale il percorso (punti maturati al grado di prima)…
    r = client.patch(f"/api/insight/{ins['id']}", json={"punti": 100}, headers=master)
    assert r.status_code == 200 and (r.json()["insight"]["grado_dopo"], r.json()["insight"]["pct_dopo"]) == (5, 24.41)
    # …o annulla: torna al grado che aveva prima della consegna
    assert client.post(f"/api/insight/{ins['id']}/annulla", headers=master).status_code == 200
    assert stato(client, master, spada) == [(2, 50)]


def test_progress_matured_in_a_loan_is_a_path_too(client, master):
    """Ciò che ha maturato sull'istanza nata dal prestito è suo: consegnata più in alto, sale e quel percorso conta
    (prima la consegna la portava al grado consegnato allo 0%, e il percorso si perdeva)."""
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    t = titolo(client, master, "Lama del re", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 8}}])["id"]
    dai_titolo(client, master, 1, t)
    mia = client.post(f"{API}/istanze/{di(client, master, spada)['concessa']['id']}/personale", headers=master).json()["id"]
    imposta(client, master, mia, grado=2, pct=50)
    consegna(client, master, spada, 5, "Caserma")
    assert [(a["id"], a["grado"], a["pct"], a["provvisoria"]) for a in di(client, master, spada)["sue"]] == [(mia, 5, 36.62, False)]
    # una concessione vincolata più alta non è un insight: è un prestito (D89). Nulla sale
    lancia = nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, lancia, grado=2)
    t2 = titolo(client, master, "Lanciere", concessioni=[{"oggetto_id": lancia, "vincolata": True, "parametri": {"grado": 6}}])["id"]
    dai_titolo(client, master, 1, t2)
    assert stato(client, master, lancia) == [(2, 0)] and len(insight_del_master(client, master)) == 1


# ================================================================ D92: un insight a chi ha l'abilità a X

def test_insight_at_x_opens_a_new_path(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10)["id"]
    consegna(client, master, spada, 1, "Scuola di scherma")
    # Spada X, insight di grado I → nuova Spada al grado II, 0%
    assert stato(client, master, spada) == [(10, 0), (2, 0)]
    [tk] = avvisi_master()                                             # la normale notizia, non «insight non applicato»
    assert "non applicato" not in tk.title and "nuovo percorso" in tk.body
    [ins] = insight_del_master(client, master)
    assert (ins["verso"], ins["istanza_nata"], ins["grado_prima"], ins["pct_prima"], ins["grado_dopo"]) == ("ricevuto", True, 1, 0, 2)
    assert ins["istanza_id"] != prima
    with SessionLocal() as db:                                         # la nuova istanza non ha una destinazione (D62)
        n = db.get(PgAbilita, ins["istanza_id"])
        assert (n.parent_id, n.cicli_chiusi, n.concessione_id, n.provvisoria) == (None, 0, None, False)
    # il Master può correggere: annullato l'insight, il nuovo percorso resta aperto, da zero
    assert client.post(f"/api/insight/{ins['id']}/annulla", headers=master).status_code == 200
    assert stato(client, master, spada) == [(10, 0), (1, 0)]


def test_insight_at_x_goes_to_the_highest_instance_below_x(client, master):
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10)["id"]
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=4, pct=10)
    terza = riapprendi(client, master, prima)["id"]
    imposta(client, master, terza, grado=2)
    consegna(client, master, spada, 1, "Scuola di scherma")
    # Spada X e Spada IV al 10%, insight di grado I → nessuna nuova istanza; la IV sale di circa 24 punti
    assert stato(client, master, spada) == [(10, 0), (4, 34.41), (2, 0)]
    [ins] = insight_del_master(client, master)
    assert (ins["istanza_id"], ins["istanza_nata"]) == (seconda, False)
    with SessionLocal() as db:
        assert PA.istanza_in_apprendimento(db, db.get(Character, 1), spada, crea=False).id == seconda


def test_the_learning_instance_helper(client, master):
    spada = nuova(client, master, "skill", "Spada")
    with SessionLocal() as db:
        p = db.get(Character, 1)
        assert PA.istanza_in_apprendimento(db, p, spada, crea=False) is None
        n = PA.istanza_in_apprendimento(db, p, spada)                  # non la conosce: nasce, al grado I e allo 0%
        assert (n.grado, n.pct, n.concessione_id) == (1, 0, None)
        assert PA.istanza_in_apprendimento(db, p, spada).id == n.id    # c'è già: è lei
        n.grado = 10
        db.flush()
        assert PA.istanza_in_apprendimento(db, p, spada, crea=False) is None
        m = PA.istanza_in_apprendimento(db, p, spada)                  # la ha solo a X: una nuova, accanto
        assert m.id != n.id and (m.grado, m.pct, m.abilita_id) == (1, 0, spada)
        db.rollback()


# ================================================================ D93: il progresso oltre X

def test_progress_beyond_x_flows_to_a_new_instance(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=10, pct=90)["id"]
    r = avanza(client, master, mia, 30)
    a = r["avanzamento"]
    assert (a["grado"], a["pct"], a["avanzo"]) == (10, 100, 0)           # l'istanza a X resta a X, 100%; nulla resta fuori
    [f] = a["flusso"]                                                    # D101: i 20 punti in più passano uno a uno
    assert (f["nata"], f["punti"], f["grado_prima"], f["pct_prima"], f["grado"], f["pct"]) == (True, 20, 1, 0, 1, 20)
    assert stato(client, master, spada) == [(10, 100), (1, 20)]
    [avviso] = r["avvisi"]                                               # il Master sa dove è finito l'eccesso
    assert "nuova istanza" in avviso and "20 punti" in avviso and "correggila" in avviso
    # di nuovo: l'istanza a X è piena, tutto passa a quella che sta riapprendendo. Nessuna terza istanza
    a = avanza(client, master, mia, 1)["avanzamento"]
    [f] = a["flusso"]
    assert (f["nata"], f["istanza_id"], f["grado_prima"], f["pct"]) == (False, r["avanzamento"]["flusso"][0]["istanza_id"], 1, 21)
    assert len(stato(client, master, spada)) == 2


def test_progress_beyond_x_goes_to_the_instance_being_relearned_and_keeps_flowing(client, master):
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10, pct=100)["id"]
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=9, pct=50)
    # 100 punti, uno a uno (D101): 50 chiudono il IX, 50 al X; poi nulla in più
    a = avanza(client, master, prima, 100)["avanzamento"]
    [f] = a["flusso"]
    assert (f["istanza_id"], f["nata"], f["grado"], f["pct"]) == (seconda, False, 10, 50)
    # altri 100: la seconda è arrivata a X, non è più «sotto X». Tutto apre un terzo percorso
    a = avanza(client, master, prima, 100)["avanzamento"]
    assert [(f["nata"], f["punti"]) for f in a["flusso"]] == [(True, 100)] and a["avanzo"] == 0
    assert stato(client, master, spada) == [(10, 100), (10, 50), (2, 0)]
    # D100: la seconda, arrivata a X, si è fusa con il nodo (X + X = XX); il terzo percorso è una voce a sé
    assert voci(client, master, spada) == [(20, 2), (2, 1)]
    # un avanzamento che attraversa più percorsi: nulla si perde. 950 punti riempiono il terzo (900) e aprono un quarto
    a = avanza(client, master, prima, 950)["avanzamento"]
    assert [(f["nata"], f["punti"]) for f in a["flusso"]] == [(False, 900), (True, 50)] and a["avanzo"] == 0
    assert stato(client, master, spada) == [(10, 100), (10, 50), (10, 100), (1, 50)]
    assert [v for v in voci(client, master, spada)][0] == (30, 3) and len(voci(client, master, spada)) == 2   # XXX e il quarto


def test_a_block_weighs_on_whoever_receives_as_if_given_directly(client, master):
    """D101 con un blocco (D89): i punti passano uno a uno, e su chi li riceve il blocco vale come se il Master li
    avesse dati a lui. Sotto il grado usabile non riduce nulla; sopra sì."""
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=10, pct=100)["id"]
    malus = nuovo_status(client, master, "Braccio spezzato", polarita="cattivo")["id"]
    blocca(client, master, malus, spada, 3, perenne=True)
    a = avanza(client, master, mia, 10)["avanzamento"]
    [f] = a["flusso"]
    assert (f["nata"], f["punti"], f["grado"], f["pct"]) == (True, 10, 1, 10)   # la nuova è al I, sotto il blocco al III
    # dati al nodo o alla nuova istanza: lo stesso, anche oltre il grado usabile (dal IV il blocco riduce)
    atteso = PR.avanza(1, 10, 400, x=10, rapporto=R, agito=lambda g: min(g, 3))
    assert atteso.grado == 4 and 0 < atteso.pct < 100
    a = avanza(client, master, mia, 400)["avanzamento"]
    [f] = a["flusso"]
    assert (f["grado"], f["pct"]) == (atteso.grado, round(atteso.pct, 2))
    # l'istanza a X sotto blocco si riempie più piano; ciò che non usa passa com'è
    altra = nuova(client, master, "skill", "Lancia")
    sua_l = dai_abilita(client, master, altra, grado=10, pct=90)["id"]
    blocca(client, master, malus, altra, 3, perenne=True)
    servono = 10 / PR.cambio(3, 10, R)                                          # i punti che la portano al 100%
    a = avanza(client, master, sua_l, 300)["avanzamento"]
    [f] = a["flusso"]
    assert (a["grado"], a["pct"]) == (10, 100) and vicino(f["punti"], 300 - servono, 1e-3)
    assert (f["grado"], f["pct"]) == (1, round(300 - servono, 2))


# ================================================================ D91–D93 con la fusione dei nodi (D100)

def _fusioni(abilita_id: int) -> dict[int, int | None]:
    """{id dell'istanza: il nodo con cui si è fusa} per le istanze di quell'abilità."""
    with SessionLocal() as db:
        return dict(db.execute(select(PgAbilita.id, PgAbilita.fuso_in_id).where(PgAbilita.abilita_id == abilita_id)).all())


def test_a_climb_that_reaches_x_merges_with_the_mastered_node(client, master):
    """D91 con D100: l'istanza che sale fino a X si fonde con il nodo padroneggiato che c'è già (X + X = XX)."""
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=8)["id"]
    consegna(client, master, spada, 9, "Scuola di scherma")            # VIII 0% consegnata al IX → IX, 62,5%
    assert stato(client, master, spada) == [(9, 62.5)]
    nodo = riapprendi(client, master, mia)["id"]
    imposta(client, master, nodo, grado=10)                            # intanto un altro percorso arriva a X: è il nodo
    assert _fusioni(spada) == {mia: None, nodo: None} and voci(client, master, spada) == [(9, 1), (10, 1)]
    [ins] = insight_del_master(client, master)
    # il Master cambia quanto vale il percorso: 208 punti di grado VIII chiudono il IX (160) e ne lasciano 48, 18,75% al X
    r = client.patch(f"/api/insight/{ins['id']}", json={"punti": 208}, headers=master)
    assert r.status_code == 200 and (r.json()["insight"]["grado_dopo"], r.json()["insight"]["pct_dopo"]) == (10, 18.75)
    assert _fusioni(spada) == {mia: nodo, nodo: None}                  # salita a X: fusa con il nodo, che resta lui
    assert voci(client, master, spada) == [(20, 2)] and stato(client, master, spada) == [(10, 18.75), (10, 0)]
    # annullato l'insight torna al grado che aveva prima della consegna, in apprendimento
    assert client.post(f"/api/insight/{ins['id']}/annulla", headers=master).status_code == 200
    assert _fusioni(spada) == {mia: None, nodo: None} and stato(client, master, spada) == [(8, 0), (10, 0)]
    # la funzione che scrive la salita riallinea da sé, chiunque la chiami
    with SessionLocal() as db:
        a = db.get(PgAbilita, mia)
        PA.sale_a(db, a, 10)
        assert (a.grado, a.fuso_in_id) == (10, nodo) and PA.grado_abilita(db, a) == 20
        assert PA.nodo_padroneggiato(db, db.get(Character, 1), spada).id == nodo
        db.rollback()


def test_overflow_that_brings_the_learning_instance_to_x_merges_it(client, master):
    """D93 con D100: l'eccesso oltre il 100% della riga a X del nodo porta a X l'istanza in apprendimento, che si
    fonde (X + X = XX). Ciò che resta oltre apre un nuovo percorso accanto al nodo."""
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10, pct=100)["id"]
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=9, pct=50)
    r = avanza(client, master, prima, 100)
    [f] = r["avanzamento"]["flusso"]
    assert (f["istanza_id"], f["grado"], f["pct"]) == (seconda, 10, 50)
    assert _fusioni(spada) == {prima: None, seconda: prima}
    [v] = di(client, master, spada)["sue"]                             # una voce sola: «Spada XX»
    assert (v["id"], v["grado"], v["pct"], v["grado_nodo"], v["grado_abilita"]) == (prima, 10, 100, 20, 20)
    assert [(g["id"], g["grado"], g["pct"]) for g in v["percorsi"]] == [(prima, 10, 100), (seconda, 10, 50)]
    # «oltre X» è oltre il 100% della riga del nodo: un altro avanzamento sul nodo XX non tocca il percorso fuso
    # (resta a X, 50%) e apre un terzo percorso accanto al nodo
    a = avanza(client, master, prima, 10)["avanzamento"]
    [f] = a["flusso"]
    assert (a["grado"], a["pct"], f["nata"], f["punti"]) == (10, 100, True, 10) and f["istanza_id"] not in (prima, seconda)
    assert stato(client, master, spada)[:2] == [(10, 100), (10, 50)]
    assert _fusioni(spada) == {prima: None, seconda: prima, f["istanza_id"]: None}
    # un solo avanzamento che riempie il terzo (I 10% → X 100%: 990 punti) e va oltre: il terzo si fonde (XXX) e ne
    # nasce un quarto
    a = avanza(client, master, prima, 1000)["avanzamento"]
    assert [x["nata"] for x in a["flusso"]] == [False, True] and a["avanzo"] == 0
    terzo, quarto = (x["istanza_id"] for x in a["flusso"])
    assert _fusioni(spada) == {prima: None, seconda: prima, terzo: prima, quarto: None}
    assert voci(client, master, spada)[0] == (30, 3) and len(voci(client, master, spada)) == 2
    # dare l'avanzamento indicando un percorso fuso scrive sulla sua riga, e oltre il suo 100% passa allo stesso modo
    a = avanza(client, master, seconda, 60)["avanzamento"]
    assert (a["istanza_id"], a["grado"], a["pct"]) == (seconda, 10, 100) and [x["istanza_id"] for x in a["flusso"]] == [quarto]
    assert (a["flusso"][0]["punti"], a["flusso"][0]["pct"]) == (10, 20)


def test_an_insight_that_overflows_x_merges_and_flows_on(client, master):
    """D92, D93 con D100: l'insight che porta a X l'istanza in apprendimento la fonde con il nodo."""
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10)["id"]
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=9, pct=50)
    consegna(client, master, spada, 10, "Scuola di scherma")           # 100 punti di grado X: 31,25 chiudono il IX
    assert _fusioni(spada)[seconda] == prima and voci(client, master, spada) == [(20, 2)]
    assert stato(client, master, spada) == [(10, 0), (10, 68.75)]


# ================================================================ D94: riapprendere matura uno a uno

def test_relearning_matures_one_to_one(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    prima = dai_abilita(client, master, spada, grado=10)["id"]
    seconda = riapprendi(client, master, prima)["id"]
    a = avanza(client, master, seconda, 10)["avanzamento"]
    # Spada X e nuova Spada al grado I, 0%. Dato 10% → grado I, 10%
    assert (a["grado"], a["pct"], a["agito"], a["passi"][0]["cambio"], a["flusso"]) == (1, 10, 1, 1, [])
    assert stato(client, master, spada) == [(10, 0), (1, 10)]
    # all'uso la Spada vale X (D62): riguarda la potenza, non la velocità con cui cresce la nuova istanza
    assert next(x for x in di(client, master, spada)["sue"] if x["id"] == seconda)["grado_abilita"] == 10
    # una concessione più bassa del suo grado non è un grado a cui agisce: resta uno a uno
    t = titolo(client, master, "Scuola", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 5}}])["id"]
    dai_titolo(client, master, 1, t)
    a = avanza(client, master, seconda, 10)["avanzamento"]
    # (ricevendo il titolo la nuova istanza ha avuto un insight di grado V, D88 e D92: è salita, ma matura ancora uno a uno)
    assert a["grado_prima"] == a["agito"] < 5 and a["passi"][0]["cambio"] == 1 and a["pct"] == a["pct_prima"] + 10


# ================================================================ D95: l'insight di una vincolata, una volta sola

def _conto(abilita_id: int | None = None) -> tuple[int, list[int]]:
    """(quanti insight, il conto delle consegne): di tutto, o delle sole concessioni di quell'abilità."""
    from app.models import Concessione
    with SessionLocal() as db:
        from conftest import consegne_senza_oggetti
        q = consegne_senza_oggetti()  # le consegne dell'equipaggiamento iniziale degli esempi non contano (D170)
        if abilita_id is not None:
            q = q.where(Concessione.oggetto_id == abilita_id)
        return db.scalar(select(func.count()).select_from(Insight)), db.scalars(q).all()


def test_a_bound_grant_added_later_gives_insight_once_and_never_again(client, master):
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    dai_abilita(client, master, spada, pid=did, grado=6)
    catalogo = client.get(K, headers=master).json()["classi"]
    g = next(k for k in catalogo if k["nome"] == "Guerriero")             # la classe del seed
    guerriero = g["id"]
    gia = [{"id": x["id"], "oggetto_id": x["oggetto_id"], "vincolata": x["vincolata"], "parametri": x["parametri"]} for x in g["concessioni"]]
    erudito = classe(client, master, "Erudito")["id"]
    dai_classe(client, master, did, classe_id=guerriero)
    assert _conto(spada) == (0, [])
    # il Master aggiunge alla classe la concessione vincolata «Spada III»: l'insight arriva in quel momento, una volta
    r = client.patch(f"{K}/{guerriero}", json={"concessioni": [*gia, {"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}]},
                     headers=master)
    assert r.status_code == 200, r.text
    d = di(client, master, spada, did)
    assert d["concessa"]["grado"] == 3 and stato(client, master, spada, did) == [(6, 24.41)]     # III su VI: 1,6² / 1,6⁵
    assert _conto(spada) == (1, [1]) and len(avvisi_master()) == 1
    # salvare di nuovo la classe com'è non è una prima volta
    riga = next(x for x in next(k for k in r.json()["classi"] if k["id"] == guerriero)["concessioni"] if x["oggetto_id"] == spada)
    r = client.patch(f"{K}/{guerriero}", json={"concessioni": [*gia, {"id": riga["id"], "oggetto_id": spada, "vincolata": True,
                                                                    "parametri": {"grado": 3}}]}, headers=master)
    assert r.status_code == 200 and _conto(spada) == (1, [1])
    # lascia l'albero e torna: la concessione smette di valere e riprende. Nessun nuovo insight
    dai_classe(client, master, did, classe_id=erudito)
    assert di(client, master, spada, did)["concessa"] is None
    assert client.delete(f"{K}/pg/{did}/{erudito}", headers=master).status_code == 200
    assert di(client, master, spada, did)["concessa"]["grado"] == 3 and stato(client, master, spada, did) == [(6, 24.41)]
    # lascia la classe del tutto e la riprende: è la stessa relazione che continua
    assert client.delete(f"{K}/pg/{did}/{guerriero}", headers=master).status_code == 200
    assert di(client, master, spada, did)["concessa"] is None
    dai_classe(client, master, did, classe_id=guerriero)
    assert di(client, master, spada, did)["concessa"]["grado"] == 3 and stato(client, master, spada, did) == [(6, 24.41)]
    assert _conto(spada) == (1, [1]) and len(avvisi_master()) == 1


def test_a_bound_grant_gives_insight_at_the_first_arrival_whatever_the_source(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    dai_abilita(client, master, spada, grado=6)
    # un titolo: dato, tolto, ridato → un solo insight
    t = titolo(client, master, "Schermidore", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 4}}])["id"]
    dai_titolo(client, master, 1, t)
    assert stato(client, master, spada) == [(6, 39.06)]
    togli_titolo(client, master, 1, t)
    dai_titolo(client, master, 1, t)
    assert stato(client, master, spada) == [(6, 39.06)] and _conto(spada) == (1, [1])
    # uno status che concede in modo vincolato: applicato, tolto, riapplicato → un solo insight (non è una consegna: D90)
    canto = nuova(client, master, "skill", "Canto")
    dai_abilita(client, master, canto, grado=3)
    trance = nuovo_status(client, master, "Trance", concessioni=[{"oggetto_id": canto, "vincolata": True, "parametri": {"grado": 3}}])["id"]
    i1 = applica(client, master, trance, perenne=True)
    assert stato(client, master, canto) == [(4, 0)]
    togli_status(client, master, i1)
    applica(client, master, trance, perenne=True)
    assert stato(client, master, canto) == [(4, 0)] and _conto()[0] == 2
    # la specializzazione acquisita senza la madre: le vincolate della madre valgono per la prima volta adesso
    lancia = nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, lancia, grado=2)
    madre = classe(client, master, "Combattente", concessioni=[{"oggetto_id": lancia, "vincolata": True, "parametri": {"grado": 2}}])["id"]
    figlia = classe(client, master, "Furioso", parent_id=madre)["id"]
    dai_classe(client, master, 1, classe_id=figlia)
    assert stato(client, master, lancia) == [(3, 0)]
    dai_classe(client, master, 1, classe_id=madre)                    # acquisita poi anche la madre: era già valsa
    assert stato(client, master, lancia) == [(3, 0)] and _conto()[0] == 3
    # chi non la aveva quando la concessione è valsa la prima volta non riceve l'insight più tardi
    arco = nuova(client, master, "skill", "Arco")
    t2 = titolo(client, master, "Arciere", concessioni=[{"oggetto_id": arco, "vincolata": True, "parametri": {"grado": 2}}])["id"]
    dai_titolo(client, master, 1, t2)
    togli_titolo(client, master, 1, t2)
    dai_abilita(client, master, arco, grado=5)
    dai_titolo(client, master, 1, t2)
    assert stato(client, master, arco) == [(5, 0)] and _conto()[0] == 3


def test_a_grant_row_that_changes_object_is_a_new_grant(client, master):
    spada, lancia = nuova(client, master, "skill", "Spada"), nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, spada, grado=6)
    dai_abilita(client, master, lancia, grado=3)
    t = titolo(client, master, "Scuola", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}])
    riga = next(x for x in t["titoli"] if x["id"] == t["id"])["concessioni"][0]["id"]
    dai_titolo(client, master, 1, t["id"])
    assert stato(client, master, spada) == [(6, 24.41)] and _conto() == (1, [1])
    # la stessa riga passa a concedere la Lancia: per chi ha il titolo vale per la prima volta, e il conto riparte
    r = client.patch(f"/api/titoli/{t['id']}", json={"concessioni": [{"id": riga, "oggetto_id": lancia, "vincolata": True,
                                                                      "parametri": {"grado": 3}}]}, headers=master)
    assert r.status_code == 200, r.text
    assert stato(client, master, lancia) == [(4, 0)] and stato(client, master, spada) == [(6, 24.41)] and _conto() == (2, [1])


# ================================================================ la revisione 0028

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0028").module


def test_revision_0028_back_and_forth(client, master):
    rev = revisione()
    assert rev.revision == "0028" and rev.VERSI == ("ricevuto", "percorso")
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=2)["id"]
    consegna(client, master, spada, 5, "Scuola di scherma")             # un insight `percorso`
    lancia = nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, lancia, grado=10)
    consegna(client, master, lancia, 1, "Caserma")                      # un insight su un'istanza nata
    with SessionLocal() as db:
        ultimo = db.scalar(select(func.max(Insight.id)))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    assert not set(rev.COLONNE) & {c["name"] for c in inspect(engine).get_columns("insight")}
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)             # rieseguita: non fa nulla
        assert conn.scalar(select(func.count(rev.insight.c.id))) == 2      # il registro resta
    engine.dispose()
    esito = prepara(__import__("app.config", fromlist=["x"]).DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        # il registro resta; la distinzione si è persa: tornano tutti `ricevuto`, su un'istanza che c'era già
        assert db.execute(select(Insight.verso, Insight.istanza_nata).order_by(Insight.id)).all() == [("ricevuto", False)] * 2
        assert (db.get(PgAbilita, mia).grado, round(db.get(PgAbilita, mia).pct, 2)) == (5, 24.41)   # l'avanzamento resta
    engine.dispose()
    # il programma funziona, e gli id non si riusano
    arco = nuova(client, master, "skill", "Arco")
    dai_abilita(client, master, arco, grado=2)
    consegna(client, master, arco, 5, "Poligono")
    nuovo = insight_del_master(client, master)[0]
    assert nuovo["verso"] == "percorso" and nuovo["id"] > ultimo


def test_revision_0028_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    rev = revisione()
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert set(rev.COLONNE) <= {x["name"] for x in inspect(c).get_columns("insight")}
        assert any("verso" in (k["sqltext"] or "") for k in inspect(c).get_check_constraints("insight"))
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)
    with eng.connect() as c:
        assert not set(rev.COLONNE) & {x["name"] for x in inspect(c).get_columns("insight")}
        command.downgrade(_config(c), rev.down_revision)                                  # rieseguita: non fa nulla
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0028_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0028_insight_d91_d95.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
