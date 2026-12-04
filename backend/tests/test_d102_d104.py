"""D102 e D104 (docs/migrazione/archivio/D102_D104.md; DECISIONI.md).

- D102: una concessione vincolata consuma la sua occasione la prima volta che vale per il personaggio, qualunque forma
  prenda il beneficio (insight se l'abilità era già più alta, prestito se era più bassa o assente). Lasciare e
  riprendere la fonte non la riapre, anche se nel frattempo il personaggio ha superato il grado concesso.
  Guerriero senza Spada, classe che concede Spada III vincolata; impara fino al VI, lascia la classe e la riprende →
  nessun insight.
- D104: gli usi disponibili si calcolano sul momento: usi per ricarica di adesso meno quelli spesi in questa ricarica,
  mai sotto zero, nulla di restituito. Saetta Arcana, 1 uso, ricarica di un giorno: lanciato, poi uno status porta gli
  usi a 2 → 1 uso subito, ricarica invariata; lanciato anche quello, lo status finisce → 0 usi fino alla fine della
  ricarica; alla fine tornano tutti quelli che ha in quel momento.
"""
import pytest
from sqlalchemy import func, select

from app import calcolo
from app import engine as E
from app import ricariche as RIC
from app.db import SessionLocal
from app.models import Character, Concessione, Consegna, Insight, Ricarica
from test_d61_d73 import usa
from test_d81 import applica as applica_vincolante
from test_d81 import di, togli_status
from test_d81 import nuovo_status as status_che_concede
from test_d84_d86 import DUE_TURNI, dardo_arcano, fine_turno, lista, passiva, ricariche_di, usi_mod
from test_d88_d90 import avanza, avvisi_master
from test_d91_d95 import stato as percorsi
from test_d96_d98 import _agisci, _mech, _pubblica
from test_engine import base_state
from test_passo7b import dai, imposta, nuova
from test_passo7c import FENDENTE
from test_passo8 import applica, nuovo_status, pg_id, togli
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo
from test_passo11 import classe
from test_passo11 import dai as dai_classe
from test_status_istanze import passa

API = "/api/abilita"
K = "/api/classi"
pytestmark = pytest.mark.usefixtures("senza_esempi")
UN_GIORNO = {"valore": 1, "unita": "giorni"}
GIORNO = 86400
MINUTO = 60
ORA = 3600


# ================================================================ D102: l'occasione di una vincolata

def _occasioni(abilita_id: int) -> tuple[int, int]:
    """(quanti insight in tutto, quante occasioni segnate per le concessioni di quell'abilità)."""
    with SessionLocal() as db:
        segnate = db.scalar(select(func.count()).select_from(Consegna)
                            .join(Concessione, Concessione.id == Consegna.concessione_id)
                            .where(Concessione.oggetto_id == abilita_id))
        return db.scalar(select(func.count()).select_from(Insight)), segnate


def _personale(client, h, abilita_id, pg) -> int:
    """L'istanza personale di chi ha l'abilità solo in prestito (D81): il suo id."""
    r = client.post(f"{API}/istanze/{di(client, h, abilita_id, pg)['concessa']['id']}/personale", headers=h)
    assert r.status_code in (200, 201), r.text
    return r.json()["id"]


def _lascia(client, h, pg, classe_id) -> None:
    assert client.delete(f"{K}/pg/{pg}/{classe_id}", headers=h).status_code == 200


def test_d102_a_loan_spends_the_occasion_no_insight_when_the_class_is_taken_again(client, master):
    """Il test di D102: Guerriero senza Spada, classe che concede Spada III vincolata. Impara fino al VI, lascia la
    classe e la riprende → nessun insight."""
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    guerriero = classe(client, master, "Guerriero di D102",
                       concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}])["id"]
    assert di(client, master, spada, did) == {"concessa": None, "sue": []}
    dai_classe(client, master, did, classe_id=guerriero)
    # la prima volta che vale: il beneficio è il prestito. Nessun insight, ma l'occasione è spesa
    assert di(client, master, spada, did)["concessa"]["grado"] == 3 and percorsi(client, master, spada, did) == []
    assert _occasioni(spada) == (0, 1) and avvisi_master() == []
    # impara fino al VI, di suo, mentre ha il prestito
    mia = _personale(client, master, spada, did)
    imposta(client, master, mia, grado=6, pct=0)
    assert percorsi(client, master, spada, did) == [(6, 0)]
    # lascia la classe e la riprende: adesso la ha più in alto del grado concesso, ma l'occasione non si riapre
    _lascia(client, master, did, guerriero)
    assert di(client, master, spada, did)["concessa"] is None and percorsi(client, master, spada, did) == [(6, 0)]
    dai_classe(client, master, did, classe_id=guerriero)
    assert di(client, master, spada, did)["concessa"]["grado"] == 3
    assert percorsi(client, master, spada, did) == [(6, 0)]
    assert _occasioni(spada) == (0, 1) and avvisi_master() == []
    # e non si riapre mai: ancora una volta, dopo essere salito ancora
    imposta(client, master, mia, grado=8, pct=40)
    _lascia(client, master, did, guerriero)
    dai_classe(client, master, did, classe_id=guerriero)
    assert percorsi(client, master, spada, did) == [(8, 40)] and _occasioni(spada) == (0, 1)


def test_d102_the_occasion_is_spent_even_if_the_ability_is_learned_while_the_source_is_away(client, master):
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    guerriero = classe(client, master, "Guerriero di D102",
                       concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}])["id"]
    dai_classe(client, master, did, classe_id=guerriero)
    _lascia(client, master, did, guerriero)
    dai(client, master, spada, pid=did, grado=6)                          # imparata senza la classe
    dai_classe(client, master, did, classe_id=guerriero)
    assert percorsi(client, master, spada, did) == [(6, 0)] and _occasioni(spada) == (0, 1)


def test_d102_a_loan_above_a_lower_own_grade_spends_the_occasion_whatever_the_source(client, master):
    """Più bassa, non assente: Spada II di suo, concessa al V in prestito. Sale di suo al VII; tolta e ridata la
    fonte → nessun insight. Con un titolo e con uno status."""
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    mia = dai(client, master, spada, grado=2)["id"]
    t = titolo(client, master, "Schermidore", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 5}}])["id"]
    dai_titolo(client, master, 1, t)
    assert percorsi(client, master, spada) == [(2, 0)] and _occasioni(spada) == (0, 1)   # un prestito (D89)
    imposta(client, master, mia, grado=7, pct=10)
    togli_titolo(client, master, 1, t)
    dai_titolo(client, master, 1, t)
    assert percorsi(client, master, spada) == [(7, 10)] and _occasioni(spada) == (0, 1)
    # uno status che concede in modo vincolato: una nuova applicazione non è una nuova occasione
    canto = nuova(client, master, "skill", "Canto")
    c1 = dai(client, master, canto, grado=1)["id"]
    trance = status_che_concede(client, master, "Trance",
                                concessioni=[{"oggetto_id": canto, "vincolata": True, "parametri": {"grado": 4}}])["id"]
    i1 = applica_vincolante(client, master, trance, perenne=True)
    assert percorsi(client, master, canto) == [(1, 0)] and _occasioni(canto) == (0, 1)
    imposta(client, master, c1, grado=6, pct=0)
    togli_status(client, master, i1)
    applica_vincolante(client, master, trance, perenne=True)
    assert percorsi(client, master, canto) == [(6, 0)] and _occasioni(canto) == (0, 1)
    assert avvisi_master() == []


def test_d102_an_insight_spends_the_occasion_and_taking_the_class_again_gives_nothing(client, master):
    """La prima volta il beneficio è stato un insight: riprendere la fonte non dà più nulla."""
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    mia = dai(client, master, spada, pid=did, grado=6)["id"]
    guerriero = classe(client, master, "Guerriero di D102",
                       concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 3}}])["id"]
    dai_classe(client, master, did, classe_id=guerriero)
    assert percorsi(client, master, spada, did) == [(6, 24.41)]           # III su VI: 1,6² / 1,6⁵
    assert _occasioni(spada) == (1, 1) and len(avvisi_master()) == 1
    _lascia(client, master, did, guerriero)
    dai_classe(client, master, did, classe_id=guerriero)
    assert percorsi(client, master, spada, did) == [(6, 24.41)] and _occasioni(spada) == (1, 1)
    # nemmeno dopo che il suo grado è cambiato, in su o in giù rispetto a quello concesso
    for grado in (9, 2):
        _lascia(client, master, did, guerriero)
        imposta(client, master, mia, grado=grado, pct=0)
        dai_classe(client, master, did, classe_id=guerriero)
        assert percorsi(client, master, spada, did) == [(grado, 0)]
    assert _occasioni(spada) == (1, 1) and len(avvisi_master()) == 1


def test_d102_progress_matured_in_the_loan_does_not_reopen_it_either(client, master):
    """Impara davvero «di suo» durante il prestito (l'avanzamento dato dal Master), supera il grado concesso, lascia
    e riprende il titolo: nessun insight."""
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    t = titolo(client, master, "Lama del re", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 2}}])["id"]
    dai_titolo(client, master, 1, t)
    mia = _personale(client, master, spada, 1)
    avanza(client, master, mia, 100)
    imposta(client, master, mia, grado=4, pct=30)
    togli_titolo(client, master, 1, t)
    assert percorsi(client, master, spada) == [(4, 30)]
    dai_titolo(client, master, 1, t)
    assert percorsi(client, master, spada) == [(4, 30)] and _occasioni(spada) == (0, 1) and avvisi_master() == []


# ================================================================ D104: gli usi disponibili si calcolano sul momento

def stato(client, h, iid) -> tuple:
    """(secondi che mancano, usi per ricarica, usi disponibili) di un'abilità, come li dice il pannello."""
    a = lista(client, h)[iid]
    return a["ricarica_secondi"], a["usi_per_ricarica"], a["usi_disponibili"]


def _status_due_usi(client, master, abilita_id, nome="Furia arcana") -> int:
    return nuovo_status(client, master, nome, [usi_mod(abilita_id)])["id"]


def test_d104_the_count_is_current_uses_minus_spent_never_below_zero():
    # spesi 1; gli usi per ricarica salgono a 2 → 1 subito; scendono a 1 → 0
    assert calcolo.usi_disponibili(1, 2, True) == 1 and calcolo.usi_disponibili(1, 1, True) == 0
    # spesi 2 con 2 usi; gli usi scendono a 1 → 0, non −1. Nulla si restituisce: il conto resta 2
    assert calcolo.usi_disponibili(2, 1, True) == 0 and calcolo.usi_spesi(2, 1, True) == 2
    assert [calcolo.usi_disponibili(5, n, True) for n in (1, 2, 3, 5, 6)] == [0, 0, 0, 0, 1]
    # un uso fatto mentre scorre non fa mai ripartire la ricarica, qualunque sia il numero di usi di adesso
    assert all(calcolo.conta_uso(f, n, True) == (f + 1, False) for f in (1, 2, 3) for n in (1, 2, 3))
    # finita la ricarica tornano tutti gli usi di quel momento
    assert [calcolo.usi_disponibili(2, n, False) for n in (1, 2, 3)] == [1, 2, 3]


def test_d104_dardo_arcano_one_use_one_day_a_status_raises_the_uses_to_two_and_then_ends(client, master):
    """Il test di D104. Saetta Arcana, 1 uso, ricarica di un giorno. Lanciato, poi uno status porta gli usi a 2 → 1
    uso disponibile subito, ricarica invariata. Lanciato anche quello, poi lo status finisce → 0 usi disponibili fino
    alla fine della ricarica."""
    dardo = dardo_arcano(client, master, UN_GIORNO)
    d1 = dai(client, master, dardo)["id"]
    furia = _status_due_usi(client, master, dardo)
    assert stato(client, master, d1) == (0, 1, 1)
    usa(client, master, d1)
    assert stato(client, master, d1) == (GIORNO, 1, 0) and ricariche_di() == [(dardo, float(GIORNO), True, 1)]
    passa(client, master, ORA)                                            # la ricarica è già avanti di un'ora
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    # lo status porta gli usi a 2: l'uso in più c'è subito, e la ricarica non riparte e non si allunga
    istanza = applica(client, master, 1, furia)
    assert stato(client, master, d1) == (GIORNO - ORA, 2, 1)
    assert ricariche_di() == [(dardo, float(GIORNO - ORA), True, 1)]
    r = usa(client, master, d1)                                           # lanciato anche quello
    assert any("uso 2 di 2 in questa ricarica" in x for x in r["eventi"])
    assert ricariche_di() == [(dardo, float(GIORNO - ORA), True, 2)]      # contato; la ricarica non si è mossa
    assert stato(client, master, d1) == (GIORNO - ORA, 2, 0)
    # lo status finisce: 1 uso per ricarica, 2 spesi → 0 disponibili, non −1. Nulla viene restituito né tolto
    togli(client, master, istanza)
    assert stato(client, master, d1) == (GIORNO - ORA, 1, 0)
    a = lista(client, master)[d1]
    assert a["usi_disponibili"] == 0 and 0 <= a["usi_fatti"] <= a["usi_per_ricarica"]
    assert ricariche_di() == [(dardo, float(GIORNO - ORA), True, 2)]
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    # lo status torna mentre la ricarica scorre: i due usi spesi restano spesi
    istanza = applica(client, master, 1, furia)
    assert stato(client, master, d1) == (GIORNO - ORA, 2, 0)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    togli(client, master, istanza)
    # fino alla fine della ricarica resta a zero
    passa(client, master, GIORNO - ORA - MINUTO)
    assert stato(client, master, d1) == (MINUTO, 1, 0)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    # alla fine tornano tutti gli usi che ha in quel momento: senza lo status, uno
    assert "Saetta Arcana" in passa(client, master, MINUTO)[0]["pronte"]
    assert ricariche_di() == [] and stato(client, master, d1) == (0, 1, 1)
    usa(client, master, d1)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    assert ricariche_di() == [(dardo, float(GIORNO), True, 1)]


def test_d104_at_the_end_of_the_cooldown_all_the_uses_of_that_moment_come_back(client, master):
    dardo = dardo_arcano(client, master, UN_GIORNO)
    d1 = dai(client, master, dardo)["id"]
    furia = _status_due_usi(client, master, dardo)
    usa(client, master, d1)                                               # partita con 1 uso per ricarica
    istanza = applica(client, master, 1, furia)
    usa(client, master, d1)
    assert stato(client, master, d1) == (GIORNO, 2, 0)
    passa(client, master, GIORNO)                                         # finisce con lo status ancora addosso: 2
    assert ricariche_di() == [] and stato(client, master, d1) == (0, 2, 2)
    usa(client, master, d1)                                               # la nuova ricarica parte con 2 usi
    assert stato(client, master, d1) == (GIORNO, 2, 1)
    togli(client, master, istanza)                                        # lo status finisce: 1 − 1 = 0
    assert stato(client, master, d1) == (GIORNO, 1, 0) and ricariche_di() == [(dardo, float(GIORNO), True, 1)]
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    passa(client, master, GIORNO)
    assert stato(client, master, d1) == (0, 1, 1)                         # tornano quelli di adesso: uno


def test_d104_holds_for_a_passive_gained_and_lost_and_for_a_cooldown_in_turns(client, master):
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo)["id"]
    usa(client, master, d1)
    assert ricariche_di() == [(dardo, 12.0, False, 1)] and lista(client, master)[d1]["usi_disponibili"] == 0
    doppio = dai(client, master, passiva(client, master, "Doppio dardo", [usi_mod(dardo)])["id"])["id"]
    a = lista(client, master)[d1]
    assert (a["ricarica"], a["usi_per_ricarica"], a["usi_disponibili"]) == (2, 2, 1)   # subito, ricarica invariata
    usa(client, master, d1)
    assert ricariche_di() == [(dardo, 12.0, False, 2)]
    assert client.delete(f"{API}/istanze/{doppio}", headers=master).status_code == 200   # la passiva persa
    a = lista(client, master)[d1]
    assert (a["ricarica"], a["usi_per_ricarica"], a["usi_disponibili"]) == (2, 1, 0)
    assert "è in ricarica" in usa(client, master, d1, atteso=422)["detail"]
    fine_turno(client, master)
    assert lista(client, master)[d1]["usi_disponibili"] == 0
    fine_turno(client, master)
    a = lista(client, master)[d1]
    assert ricariche_di() == [] and (a["ricarica"], a["usi_per_ricarica"], a["usi_disponibili"]) == (0, 1, 1)


def _somma_usi(abilita_id: int, valore: int) -> dict:
    return {"mods": [{"tipo": "somma", "valore": valore, "effetto": "permanente", "ordine": ["", 0], "bersaglio_tipo": "usi_ricarica",
                      "abilita_id": abilita_id, "origine": {"tipo": "abilita", "nome": "Doppio"}}]}


def test_d104_in_a_fight_the_engine_counts_on_the_spot():
    """Nello scontro: gli usi per ricarica cambiano mentre la ricarica scorre (qui cambiando ciò che l'abilità porta
    con sé), e il motore conta quelli di adesso meno gli spesi, senza toccare la ricarica."""
    ab = {"id": "ist:9", "istanza_id": 9, "abilita_id": 40, "nome": "Fendente", "grado": 1, "efficacia": 1,
          "mech": _mech(DUE_TURNI)}
    s = base_state([ab])
    p1 = s["combattenti"]["p1"]
    mia = E.ability(p1, "ist:9")
    _agisci(s)
    assert p1["cooldown"] == {"voce:40": 2} and p1["usi_ricarica"] == {"voce:40": 1} and _pubblica(s) == (1, 0)
    mia["usi_ricarica"] = _somma_usi(40, 1)                               # gli usi salgono a 2
    assert _pubblica(s) == (2, 1) and p1["cooldown"] == {"voce:40": 2}
    _agisci(s)
    assert p1["cooldown"] == {"voce:40": 2} and p1["usi_ricarica"] == {"voce:40": 2} and _pubblica(s) == (2, 0)
    mia.pop("usi_ricarica")                                               # tornano a 1: 1 − 2 → 0, mai sotto
    assert _pubblica(s) == (1, 0)
    with pytest.raises(E.EngineError, match=r"è in ricarica \(2 turni\)"):
        _agisci(s)
    mia["usi_ricarica"] = _somma_usi(40, 2)                               # a 3: uno solo in più, gli spesi restano spesi
    assert _pubblica(s) == (3, 1)
    mia.pop("usi_ricarica")
    E.end_turn_of(E.Ctx(s, None, None), p1)                              # D229: il turno dell'uso conta
    assert p1["cooldown"] == {"voce:40": 1}
    E.end_turn_of(E.Ctx(s, None, None), p1)
    assert p1["cooldown"] == {} and p1["usi_ricarica"] == {} and _pubblica(s) == (1, 1)


def test_d104_the_cooldown_row_keeps_the_spent_count_and_nothing_else(client, master):
    """La riga ricorda solo ciò che è stato speso e quanto manca: mai gli usi per ricarica di quando è partita."""
    dardo = dardo_arcano(client, master, UN_GIORNO)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        assert RIC.usa(db, pg, dardo, UN_GIORNO, 1) is True               # parte con 1 uso per ricarica
        RIC.passa(db, pg, ORA)
        assert RIC.usa(db, pg, dardo, UN_GIORNO, 2) is False              # ora sono 2: si conta, la ricarica non cambia
        riga = db.scalar(select(Ricarica).where(Ricarica.pg_id == 1))
        assert (riga.secondi, riga.lunga, riga.usi) == (GIORNO - ORA, True, 2)
        assert RIC.usi_fatti(db, pg) == {dardo: 2}
        assert [calcolo.usi_disponibili(riga.usi, n, True) for n in (1, 2, 3)] == [0, 0, 1]
        assert RIC.passa(db, pg, GIORNO - ORA) == ["Saetta Arcana"] and RIC.usi_fatti(db, pg) == {}
        db.rollback()
