"""Il lavoro dell'artigiano (D643–D670, D684; docs/migrazione/REGOLE/crafting.md; formule in ALGORITMI.md).

I numeri attesi si calcolano dalle formule (`app/conti_lavoro.py` è controllato a parte sugli esempi dei documenti)."""
import math

import pytest

from app import conti_lavoro as C, lavoro as LV
from app.db import SessionLocal
from app.models import Lavoro, LavoroPezzo, Movimento, Opera
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_oggetti_b import passiva
from test_passo7b import dai, nuova, scheda
from test_passo8 import imposta_stat, pg_id, stat_id

CAT, LAV = "/api/catalogo", "/api/lavori"


# ---------------------------------------------------------------- aiuti

def fa(client, h, metodo, url, atteso=200, **corpo) -> dict:
    r = getattr(client, metodo)(url, headers=h, **({"json": corpo} if metodo != "get" else {}))
    assert r.status_code == atteso, r.text
    return r.json()


def gradino(forza: float) -> float:
    """A3, D708: l'ambizione di quella forza, dentro la scala."""
    return max(1.0, min(8.0, C.gradino_potenza(forza)))


def rarita(client, h, nome) -> int:
    return next(r["id"] for r in fa(client, h, "get", f"{CAT}/pezzi")["scelte"]["rarita"] if r["nome"] == nome)


@pytest.fixture
def caso(monkeypatch):
    """Il caso si decide: `caso(0.5)` per ogni tiro, `caso(0.1, 0.9)` uno dopo l'altro (l'ultimo si ripete)."""
    def metti(*valori):
        coda = list(valori)
        monkeypatch.setattr(LV, "_caso", lambda: coda.pop(0) if len(coda) > 1 else coda[0])
    metti(0.5)
    return metti


@pytest.fixture
def banco(client, master, caso):
    """Una bottega pronta: Kelvin fabbro di grado VI con Forza 100 e Vitalità 100, ferro in borsa, una spada di base."""
    class B:
        pid = pg_id(client, master, "Kelvin")
        abilita = nuova(client, master, "skill", "Forgiare lame")
        forza = stat_id(client, master, "STR")
        ferro = nuovo(client, master, nome="Ferro da bottega", impilabile=True, valore=10)["id"]
        base = nuovo(client, master, nome="Spada liscia", slot=[["manoPrincipale"]], danno_base=10, durabilita_max=30)["id"]

        def pezzo(self, nome="Lama più affilata", atteso=201, **campi):
            corpo = {"abilita_id": self.abilita, "statistica_id": self.forza, "effetti": [{"cosa": "danno"}],
                     "materiali": [{"oggetto_id": self.ferro, "quantita": 2}], **campi}
            r = fa(client, master, "post", f"{CAT}/pezzi", atteso, nome=nome, **corpo)
            return r["id"] if atteso == 201 else r

        def progetto(self, *pezzi, nome="Spada buona", atteso=201, **campi):
            corpo = {"oggetto_id": self.base, "pezzi": list(pezzi), **campi}
            r = fa(client, master, "post", f"{CAT}/progetti", atteso, nome=nome, **corpo)
            return r["id"] if atteso == 201 else r

        def apri(self, progetto, atteso=201, h=None, **campi):
            r = fa(client, h or master, "post", LAV, atteso, portatore={"tipo": "pg", "id": self.pid},
                   progetto_id=progetto, **campi)
            return r["lavoro"] if atteso == 201 else r

        def comincia(self, lav, pezzo, atteso=200, h=None, **campi):
            return fa(client, h or master, "post", f"{LAV}/{lav}/pezzi/{pezzo}/comincia", atteso, **campi)

        def passa(self, lav, pezzo, atteso=200, h=None, **campi):
            return fa(client, h or master, "post", f"{LAV}/{lav}/pezzi/{pezzo}/passa", atteso, **campi)

        def azione(self, lav, che, atteso=200, h=None, **campi):
            return fa(client, h or master, "post", f"{LAV}/{lav}/{che}", atteso, **campi)

        def ha(self, oggetto):
            return sum(i["quantita"] for i in istanze(client, master, "pg", self.pid) if i["oggetto_id"] == oggetto)
    b = B()
    imposta_stat(client, master, b.pid, "STR", 100)
    imposta_stat(client, master, b.pid, "VIT", 100)
    dai(client, master, b.abilita, pid=b.pid, grado=6)
    dai_oggetto(client, master, b.ferro, "pg", b.pid, 40)
    return b


def regge(client, h, b) -> float:
    """Quanta fatica regge Kelvin, con la sua Vitalità di adesso."""
    return C.regge(next(s["total"] for s in scheda(client, h, b.pid)["stats"] if s["code"] == "VIT"))


FORZA = 600.0  # A7: ciò che Kelvin sa dare a una promessa, a qualità di base
PASSO = 1 / 1.05  # A34: la Forza 100 di Kelvin vale il 5% di velocità


# ---------------------------------------------------------------- i conti

def test_the_formulas_match_the_examples_of_the_document():
    assert C.maestria(10, [10, 10, 10]) == pytest.approx(13.5)  # A1
    assert C.punti(0) == (1, False) and C.punti(19.9)[0] == 1 and C.punti(20)[0] == 2 and C.punti(75)[0] == 3  # A4
    assert C.punti(-0.1) == (-1, False) and C.punti(-39)[0] == -2 and C.punti(-40) == (-3, True)
    assert C.potenza(6, 250, 1.5) == 2250 and C.danno(2250) == pytest.approx(155, abs=1)  # A7, A8
    assert C.potenza_di("danno", 310) == pytest.approx(11_300, rel=0.02)
    assert [round(C.punti_statistica(10 * 5 ** k), 1) for k in range(4)] == [2.5, 5, 10, 20]  # A10
    assert [C.rarita_del_gradino(C.gradino_potenza(p))["nome"] for p in (12, 60, 24_400, 1e9)] \
        == ["Comune", "Non comune", "Unico", "Divino"]  # A11
    assert [C.livello_dei_requisiti([x]) for x in (125, 300, 600, 1000, 2000)] == [23, 58, 118, 198, 398]  # A20
    assert C.livello_dei_requisiti([]) == 1 and C.livello_dei_requisiti([10]) == 1
    assert [round(C.gradino_livello(x), 1) for x in (1, 10, 25, 60, 500, 9999)] == [1, 1.4, 2, 3, 8, 8]  # A21
    assert C.difficolta(3, 1) == 30 + 60 + 40 and C.difficolta(3, 5) == 90  # A3, A21
    assert C.difficolta(2.5, 2) == 30 + 50 + 10  # l'ambizione può stare fra due gradini (D708)
    assert [C.sconto_tentativi(n) for n in range(4)] == [0, 5, 10, 10]  # A27
    assert [C.regge(v) for v in (10, 20, 0)] == [4, 6, 1] and C.fatica(5) == 16  # A13, A26
    assert C.durabilita(250) == pytest.approx(240)  # A22


# ---------------------------------------------------------------- ciò che si sa fare

def test_a_piece_and_a_project_are_written_once_and_then_stay(client, master, p1, banco):
    p = banco.pezzo()
    g = banco.progetto(p)
    fa(client, master, "patch", f"{CAT}/pezzi/{p}", difficolta=70)
    lav = banco.apri(g)["id"]
    banco.comincia(lav, p)
    fa(client, master, "patch", f"{CAT}/pezzi/{p}", 422, difficolta=80)
    fa(client, master, "patch", f"{CAT}/progetti/{g}", 422, quanti=2)
    s = fa(client, master, "patch", f"{CAT}/pezzi/{p}", nome="Lama affilata bene")
    x = next(x for x in s["pezzi"] if x["id"] == p)
    assert x["usato"] and x["nome"] == "Lama affilata bene" and x["difficolta"] == 70
    nuovo_p = banco.pezzo("Lama affilata meglio", deriva_da_id=p)
    assert nuovo_p != p
    assert client.get(f"{CAT}/pezzi", headers=p1).status_code == 403


def test_what_a_piece_cannot_be_is_refused(client, master, banco):
    spec = passiva(client, master, "Filo che tiene", {"tipo": "somma", "bersaglio_tipo": "statistica",
                                                      "statistica_id": banco.forza, "valore": 1})
    for campi in ({"effetti": [{"cosa": "danno"}, {"cosa": "durabilita"}]},  # una potenza sola
                  {"effetti": [{"cosa": "requisito", "statistica_id": banco.forza}]},  # senza valore
                  {"effetti": [{"cosa": "statistica"}]}, {"ausiliarie": [banco.abilita]},
                  {"difetto_id": banco.abilita}, {"materiali": [{"oggetto_id": banco.abilita}]}):
        banco.pezzo("Sbagliato", 422, **campi)
    assert banco.pezzo("Giusto", effetti=[{"cosa": "danno"}, {"cosa": "durabilita", "valore": 90},
                                          {"cosa": "abilita", "abilita_id": spec}])
    banco.progetto(atteso=422)  # senza pezzi
    banco.progetto(banco.pezzo("Altro"), atteso=422, oggetto_id=None, quanti=2)


# ---------------------------------------------------------------- il tiro

def test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort(client, master, banco):
    p = banco.pezzo()
    lav = banco.apri(banco.progetto(p, livello_richiesto=500))["id"]
    banco.comincia(lav, p)
    prima = scheda(client, master, banco.pid)
    r = banco.passa(lav, p)
    x = r["lavoro"]["pezzi"][0]["passaggi"][0]
    dado = sum(C.dado(6)) / 2
    d = C.difficolta(gradino(FORZA), 8)  # D708: dove arriva la promessa, per chi non ne resta sotto
    assert x["difficolta"] == pytest.approx(d, abs=0.05) and x["risultato"] == pytest.approx(C.fisso(6) + dado, abs=0.1)
    assert x["punti"] == C.punti(C.fisso(6) + dado - d)[0] and r["perche"] == ("avviso" if x["punti"] < 0 else "uno")
    assert x["secondi"] == C.secondi(4 * PASSO, regge(client, master, banco)) and r["lavoro"]["giornata"]["fatica"] == 4
    st = next(s for s in scheda(client, master, banco.pid)["status"] if s["nome"] == "Stanchezza")
    assert st["valore"] == 4 and prima["id"] == banco.pid
    assert banco.ha(banco.ferro) == 38


def test_a_requirement_raises_the_level_of_who_will_use_it(client, master, banco):
    alto = banco.pezzo("Per braccia forti", effetti=[{"cosa": "requisito", "statistica_id": banco.forza, "valore": 600}])
    lav = banco.apri(banco.progetto(alto))
    assert lav["pezzi"][0]["prova"]["difficolta"] == 50  # nessuna promessa con una forza: un lavoro Comune, e chi è alto non sconta
    semplice = banco.pezzo("Leggera")
    lav = banco.apri(banco.progetto(semplice, nome="Leggera", livello_richiesto=10))
    assert lav["pezzi"][0]["prova"]["difficolta"] == pytest.approx(C.difficolta(gradino(FORZA), C.gradino_livello(10)), abs=0.1)


def test_a_close_craft_helps_only_the_fixed_part(client, master, banco):
    altra = nuova(client, master, "skill", "Fare anelli")
    p = banco.pezzo("Anello liscio", abilita_id=altra)
    g = banco.progetto(p)
    senza = banco.apri(g)["pezzi"][0]["prova"]
    assert senza["da"] == pytest.approx(C.fisso(1) + C.dado(1)[0], abs=0.1)  # non ce l'ha: tira da grado I
    fa(client, master, "put", f"{CAT}/compatibilita",
       righe=[{"abilita_id": altra, "altra_id": banco.abilita, "legame": "compatibili"}])
    con = banco.apri(g)["pezzi"][0]["prova"]
    assert con["da"] == pytest.approx(C.fisso(3.6) + C.dado(1)[0], abs=0.1)
    fa(client, master, "put", f"{CAT}/compatibilita", 422,
       righe=[{"abilita_id": altra, "altra_id": banco.abilita, "legame": "diverse"},
              {"abilita_id": banco.abilita, "altra_id": altra, "legame": "gemelle"}])


def test_a_run_stops_at_its_stop_and_always_below_zero(client, master, banco, caso):
    p = banco.pezzo(difficolta=60)
    lav = banco.apri(banco.progetto(p))["id"]
    banco.comincia(lav, p)
    caso(1)
    r = banco.passa(lav, p, stop=6)
    assert r["perche"] == "stop" and r["lavoro"]["pezzi"][0]["punti"] >= 6 and len(r["passaggi"]) == 2
    banco.passa(lav, p, 422, stop=3)
    duro = banco.pezzo("Dura", difficolta=C.fisso(6) + 10)
    lav = banco.apri(banco.progetto(duro, nome="Dura"))["id"]
    banco.comincia(lav, duro)
    caso(0)
    r = banco.passa(lav, duro, stop=6, modo="riposa")
    assert r["perche"] == "avviso" and len(r["passaggi"]) == 1 and r["lavoro"]["pezzi"][0]["sotto_zero"]


def test_a_lost_piece_costs_its_materials_and_teaches_a_little(client, master, banco, caso):
    p, altro = banco.pezzo(difficolta=300), banco.pezzo("Manico", effetti=[], materiali=[])
    lav = banco.apri(banco.progetto(p, altro))["id"]
    banco.comincia(lav, altro)
    banco.comincia(lav, p)
    r = banco.passa(lav, p)
    x = r["lavoro"]["pezzi"][0]
    assert r["perche"] == "perso" and x["passaggi"][0]["critico"] and x["persi"] == 1 and not x["cominciato"]
    assert r["lavoro"]["pezzi"][1]["cominciato"] and x["prova"]["difficolta"] == 295
    banco.passa(lav, p, 422)
    banco.comincia(lav, p)
    assert banco.ha(banco.ferro) == 36
    for atteso in (290, 290):
        banco.passa(lav, p, modo="riposa")
        x = banco.comincia(lav, p)["lavoro"]["pezzi"][0]
        assert x["prova"]["difficolta"] == atteso  # il tetto


# ---------------------------------------------------------------- la giornata

def test_tired_you_stop_push_on_or_sleep(client, master, banco, caso):
    p = banco.pezzo(difficolta=1)
    lav = banco.apri(banco.progetto(p))["id"]
    banco.comincia(lav, p)
    r_ = regge(client, master, banco)
    r = banco.passa(lav, p, stop=1000)
    assert r["perche"] == "stanco" and len(r["passaggi"]) == int(r_ // 4)
    oggi = r["lavoro"]["giornata"]["fatica"]
    x = banco.passa(lav, p, modo="insisti")["lavoro"]
    assert x["pezzi"][0]["passaggi"][-1]["malus"] == pytest.approx((oggi + 4 - r_) * 10, abs=0.1)
    assert x["giornata"]["fatica"] == oggi + 4
    x = banco.passa(lav, p, modo="riposa")["lavoro"]
    ultimo = x["pezzi"][0]["passaggi"][-1]
    assert ultimo["malus"] == 0 and ultimo["secondi"] >= C.notte() and x["giornata"]["fatica"] <= 4


def test_a_huge_pass_spreads_over_the_days(client, master, banco):
    imposta_stat(client, master, banco.pid, "STR", 1000)  # più forza ci si mette, più ci si stanca (D697)
    p = banco.pezzo(difficolta=1)
    lav = banco.apri(banco.progetto(p))["id"]
    fatica, passo = C.fatica(math.floor(gradino(6000))), 1 / 1.5
    banco.comincia(lav, p)
    x = banco.passa(lav, p)["lavoro"]
    giorni = math.ceil(fatica / regge(client, master, banco)) - 1
    fatto = x["pezzi"][0]["passaggi"][0]
    assert fatto["secondi"] == pytest.approx(giorni * C.notte(passo) + C.secondi(fatica * passo, regge(client, master, banco)), abs=3) and fatto["malus"] == 0


def test_a_talent_softens_tiredness_and_flaws(client, master, banco, caso):
    for chiave, valore in (("malus_stanchezza", -4), ("rischio_difetto", -100)):
        pas = passiva(client, master, f"Mano ferma {chiave}",
                      {"bersaglio_tipo": "derivata", "derivata": chiave, "tipo": "somma", "valore": valore})
        dai(client, master, pas, pid=banco.pid)
    p = banco.pezzo(difficolta=C.fisso(6) + 10)
    lav = banco.apri(banco.progetto(p))
    assert lav["giornata"]["malus"] == 6
    banco.comincia(lav["id"], p)
    caso(0)
    banco.passa(lav["id"], p)
    banco.azione(lav["id"], "finisci")
    with SessionLocal() as db:
        t = db.query(LavoroPezzo).filter_by(lavoro_id=lav["id"]).one()
        assert t.rischio_difetto == 0 and t.tiro_difetto == 0
    assert not banco.azione(lav["id"], "riprendi")["lavoro"]["pezzi"][0]["passaggi"][0]["critico"]


# ---------------------------------------------------------------- l'opera

def finito(banco, caso, progetto, *pezzi, stop=3):
    lav = banco.apri(progetto)["id"]
    caso(1)
    for p in pezzi:
        banco.comincia(lav, p)
        banco.passa(lav, p, stop=stop, modo="riposa")
    return banco.azione(lav, "finisci")["lavoro"]


def test_the_master_confirms_and_the_work_is_born_with_its_cost(client, master, banco, caso):
    des = stat_id(client, master, "DEX")
    a = banco.pezzo(difficolta=40)
    b = banco.pezzo("Bilanciata", difficolta=40, effetti=[{"cosa": "statistica", "statistica_id": des}])
    g = banco.progetto(a, b, quanti=2, materiali=[{"oggetto_id": banco.ferro, "quantita": 4}],
                       requisiti=[{"statistica_id": banco.forza, "valore": 40}])
    lav = finito(banco, caso, g, a, b)
    prop = lav["proposta"]
    P = C.potenza(6, 100, 1)
    assert lav["stato"] == "da_confermare" and [x["potenza"] for x in prop["pezzi"]] == [P, P]
    assert prop["somma"] == 2 * P and prop["costo"] == 80
    r = banco.azione(lav["id"], "concludi", nome="La spada di Kelvin", pagato=20)["lavoro"]
    assert r["stato"] == "concluso" and r["opera_nome"] == "La spada di Kelvin" and banco.ha(r["opera_id"]) == 2
    o = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == r["opera_id"])
    assert o["danno_base"] == round(C.danno(P)) and o["requisiti"][0]["valore"] == 40
    assert o["rarita_id"] == C.rarita_del_gradino(C.gradino_potenza(2 * P))["id"]
    assert [x["promessa"] for x in o["opera"]["promesse"]] == ["Lama più affilata", "Bilanciata"]
    assert o["opera"]["fatta_da"]["id"] == banco.pid and o["opera"]["qualita"]["nome"] == "Base"
    assert o["statistiche"][0]["valore"] == round(C.punti_statistica(P), 1)
    with SessionLocal() as db:
        riga = db.get(Opera, r["opera_id"])
        assert (riga.lavoro_id, riga.progetto_id) == (lav["id"], g)
        entra = db.query(Movimento).filter_by(lavoro_id=lav["id"], a_portatore_id=riga.fatta_da_id).one()
        assert entra.causa == "lavoro" and entra.costo == 50  # (80 + 20) / 2
        from app import guadagno
        assert guadagno.costi_di(db, riga.fatta_da_id)[r["opera_id"]].medio == 50
        assert guadagno.differenze(db) == []
    banco.azione(lav["id"], "concludi", 422)


def test_the_master_can_change_how_much_a_promise_weighs(client, master, banco, caso):
    a, b = banco.pezzo(difficolta=40), banco.pezzo("Più robusta", difficolta=40, effetti=[{"cosa": "durabilita"}])
    lav = finito(banco, caso, banco.progetto(a, b), a, b)
    r = banco.azione(lav["id"], "concludi", pezzi=[{"pezzo_id": a, "potenza": 200}, {"pezzo_id": b, "riuscito": False}])
    o = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == r["lavoro"]["opera_id"])
    assert o["danno_base"] == round(C.danno(200)) and o["durabilita_max"] == 30 and len(o["opera"]["promesse"]) == 1


def test_going_below_zero_can_leave_a_flaw_the_master_picks(client, master, p1, banco, caso):
    pas = passiva(client, master, "Filo storto", {"tipo": "somma", "bersaglio_tipo": "statistica",
                                                  "statistica_id": banco.forza, "valore": -1})
    p = banco.pezzo(difficolta=C.fisso(6) + 10)
    lav = banco.apri(banco.progetto(p))["id"]
    banco.comincia(lav, p)
    caso(0)
    assert banco.passa(lav, p)["perche"] == "avviso"
    caso(1)
    while banco.passa(lav, p, stop=3, modo="riposa")["perche"] == "avviso":
        pass
    caso(0.99)
    r = banco.azione(lav, "finisci")["lavoro"]
    assert r["proposta"]["pezzi"][0]["difetto"] and r["proposta"]["pezzi"][0]["difetto_id"] is None
    visto = fa(client, p1, "get", f"{LAV}/{lav}")
    assert visto["proposta"] is None and visto["costo"] is None and visto["pezzi"][0]["sotto_zero"]
    banco.azione(lav, "concludi", 422)  # quale difetto?
    r = banco.azione(lav, "concludi", pezzi=[{"pezzo_id": p, "difetto_id": pas}])["lavoro"]
    o = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == r["opera_id"])
    assert o["opera"]["promesse"][0]["difetto"]["id"] == pas and o["opera"]["qualita"]["nome"] == "Povero"


def test_below_the_lowest_step_the_piece_breaks(client, master, banco, caso):
    """D687: fermarsi sotto zero con un difetto rompe il pezzo; senza il difetto resta una promessa scadente."""
    p, liscio = banco.pezzo(difficolta=C.fisso(6) + 10), banco.pezzo("Manico", effetti=[{"cosa": "durabilita"}])

    g = banco.progetto(p, liscio, nome="Spada incerta")

    def fermo_sotto_zero():
        lav = banco.apri(g)["id"]
        banco.comincia(lav, p)
        banco.comincia(lav, liscio)  # cominciato e mai toccato: non è niente
        caso(0)
        x = banco.passa(lav, p, modo="riposa")["lavoro"]["pezzi"][0]
        assert -2 <= x["punti"] < 0 and x["qualita"] == "Scadente"
        [x, y] = banco.azione(lav, "finisci")["lavoro"]["proposta"]["pezzi"]
        assert x["rotto"] and x["difetto"] and not x["riuscito"] and not y["riuscito"] and y["qualita_id"] is None
        return lav, x["qualita_id"]

    def uscita(r):
        return next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == r["opera_id"])
    lav, _ = fermo_sotto_zero()
    r = banco.azione(lav, "concludi")["lavoro"]
    assert r["opera_nome"] == r["nome"]  # senza un nome scritto, quello del progetto
    assert uscita(r)["opera"]["promesse"] == [] and uscita(r)["danno_base"] == 10
    lav, scadente = fermo_sotto_zero()
    pas = passiva(client, master, "Crepa nel filo", {"tipo": "somma", "bersaglio_tipo": "statistica",
                                                     "statistica_id": banco.forza, "valore": -1})
    banco.azione(lav, "concludi", 422, pezzi=[{"pezzo_id": p, "riuscito": True, "difetto_id": pas}])
    r = banco.azione(lav, "concludi", pezzi=[{"pezzo_id": p, "riuscito": True, "difetto_id": None}])["lavoro"]
    assert uscita(r)["opera"]["qualita"] == {"id": scadente, "nome": "Scadente"}


def test_a_flaw_takes_a_step_of_rarity(client, master, banco, caso):
    pas = passiva(client, master, "Tempra storta", {"tipo": "somma", "bersaglio_tipo": "statistica",
                                                    "statistica_id": banco.forza, "valore": -1})
    p = banco.pezzo(difficolta=40)
    lav = finito(banco, caso, banco.progetto(p), p)
    piena = lav["proposta"]["rarita_id"]
    r = banco.azione(lav["id"], "concludi", pezzi=[{"pezzo_id": p, "difetto_id": pas}])["lavoro"]
    o = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == r["opera_id"])
    assert C.gradino(piena) > 1 and C.gradino(o["rarita_id"]) == C.gradino(piena) - 1


# ---------------------------------------------------------------- rielaborare

def test_reworking_adds_to_one_copy_and_to_its_cost(client, master, banco, caso):
    iid = dai_oggetto(client, master, banco.base, "pg", banco.pid)["ids"][0]
    p = banco.pezzo(difficolta=40)
    g = banco.progetto(p, nome="Rifare il filo", oggetto_id=None)
    banco.apri(g, 422)
    lav = banco.apri(g, istanza_id=iid)["id"]
    banco.apri(g, 422, istanza_id=iid)
    caso(1)
    banco.comincia(lav, p)
    banco.passa(lav, p, stop=3)
    banco.azione(lav, "finisci")
    r = banco.azione(lav, "concludi")["lavoro"]
    copia = next(i for i in istanze(client, master, "pg", banco.pid) if i["id"] == iid)
    assert copia["oggetto_id"] == r["opera_id"] and copia["nome"] == "Spada liscia" and copia["opera"]
    # la stessa copia si lavora ancora: le promesse di prima restano e occupano il loro posto
    lav = banco.apri(g, istanza_id=iid)["id"]
    banco.comincia(lav, p)
    banco.passa(lav, p, stop=3, modo="riposa")
    assert banco.azione(lav, "finisci")["lavoro"]["proposta"]["somma"] == 2 * C.potenza(6, 100, 1)


@pytest.mark.parametrize("come", ("critico", "troppo sotto", "difetto"))
def test_below_the_lowest_step_what_you_rework_breaks(client, master, banco, caso, come):
    iid = dai_oggetto(client, master, banco.base, "pg", banco.pid)["ids"][0]
    p = banco.pezzo(difficolta=400 if come == "critico" else C.fisso(6) + 10)
    lav = banco.apri(banco.progetto(p, nome="Rifare tutto", oggetto_id=None), istanza_id=iid)["id"]
    banco.comincia(lav, p)
    if come != "critico":
        caso(0)
        assert banco.passa(lav, p)["perche"] == "avviso"
    if come == "difetto":
        banco.azione(lav, "finisci")
        r = banco.azione(lav, "concludi")
        assert r["lavoro"]["opera_id"] is None
    else:
        while (r := banco.passa(lav, p, modo="riposa"))["perche"] == "avviso":
            pass
        assert r["perche"] == "rotto"
        assert come == "critico" or not any(x["critico"] for x in r["lavoro"]["pezzi"][0]["passaggi"])
    assert r["lavoro"]["stato"] == "perso"
    assert all(i["id"] != iid for i in istanze(client, master, "pg", banco.pid))
    banco.comincia(lav, p, 422)
    with SessionLocal() as db:
        from app import registro
        assert registro.squilibri(db) == []


# ---------------------------------------------------------------- chi può

def test_the_player_works_only_on_their_own(client, master, p1, p2, banco, caso):
    p = banco.pezzo(difficolta=40)
    g = banco.progetto(p)
    banco.apri(g, 404, h=p1)  # non lo conosce, o il PG non è suo
    lav = banco.apri(g)["id"]
    mio = next(h for h in (p1, p2) if client.get(f"{LAV}/{lav}", headers=h).status_code == 200)
    altrui = p2 if mio is p1 else p1
    assert client.get(f"{LAV}/{lav}", headers=altrui).status_code == 404
    assert lav in [x["id"] for x in fa(client, mio, "get", LAV)["lavori"]]
    assert lav not in [x["id"] for x in fa(client, altrui, "get", LAV)["lavori"]]
    banco.comincia(lav, p, h=mio)
    banco.passa(lav, p, h=mio)
    banco.passa(lav, p, 404, h=altrui)
    banco.azione(lav, "annulla", 422, h=mio)
    banco.azione(lav, "finisci", h=mio)
    banco.azione(lav, "concludi", 403, h=mio)


def test_another_craftsman_makes_a_piece_with_his_own_hands(client, master, banco, caso):
    altro = pg_id(client, master, "Thorn") if any(
        c["name"] == "Thorn" for c in client.get("/api/characters", headers=master).json()) else next(
        c["id"] for c in client.get("/api/characters", headers=master).json() if c["id"] != banco.pid)
    p = banco.pezzo(difficolta=40)
    lav = banco.apri(banco.progetto(p))["id"]
    r = banco.comincia(lav, p, altro={"tipo": "pg", "id": altro})
    assert r["lavoro"]["pezzi"][0]["chi"]["id"] == altro and banco.ha(banco.ferro) == 38
    x = banco.passa(lav, p)["lavoro"]
    assert x["giornata"]["fatica"] == 0  # si è stancato l'altro


def test_cancelling_before_the_first_pass_gives_everything_back(client, master, banco):
    p = banco.pezzo()
    lav = banco.apri(banco.progetto(p, materiali=[{"oggetto_id": banco.ferro, "quantita": 5}]))["id"]
    banco.comincia(lav, p)
    assert banco.ha(banco.ferro) == 33
    assert banco.azione(lav, "annulla")["lavoro"]["stato"] == "annullato" and banco.ha(banco.ferro) == 40
    with SessionLocal() as db:
        from app import guadagno
        pid = db.get(Lavoro, lav).portatore_id
        c = guadagno.costi_di(db, pid, [banco.ferro])[banco.ferro]
        assert (c.copie, c.medio, c.ignote) == (40, 10, 0)


def test_without_materials_nothing_moves(client, master, banco):
    p = banco.pezzo(materiali=[{"oggetto_id": banco.ferro, "quantita": 99}])
    lav = banco.apri(banco.progetto(p))["id"]
    assert "40 su 99" in banco.comincia(lav, p, 422)["detail"] and banco.ha(banco.ferro) == 40


# ---------------------------------------------------------------- la revisione

def test_the_revision_goes_forward_and_back(tmp_path):
    """Un DB che ha già un catalogo riceve il contesto, lo status e le derivate; all'indietro le tabelle spariscono."""
    from alembic import command
    from sqlalchemy import create_engine, inspect, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()

    def conta(q):
        with eng.connect() as c:
            return c.execute(text(q)).scalar()
    sposta("downgrade", "0158")
    with eng.begin() as c:
        c.execute(text("INSERT INTO voce (tipo, nome, nome_norm) VALUES ('oggetto', 'Spada', 'spada')"))
        c.execute(text("INSERT INTO derivata (chiave, nome, formato, fonte, ordine, parametri, formula) "
                       "VALUES ('precisione', 'Precisione', 'pct', '', 1, '{}', '0')"))
    for _ in range(2):
        sposta("upgrade", "0159")
        assert conta("SELECT count(*) FROM voce_flag WHERE flag IN ('lavoro', 'stanchezza', 'rimosso_dal_riposo')") == 3
        assert conta("SELECT count(*) FROM derivata") == 3 and inspect(eng).has_table("passaggio")
        sposta("downgrade", "0158")
        assert conta("SELECT count(*) FROM derivata") == 1 and not inspect(eng).has_table("lavoro")
    # 0160: la scala in sei gradini; ciò che il Master ha ritoccato resta suo
    sposta("upgrade", "0159")
    with eng.begin() as c:
        for i, (nome, da, m) in enumerate((("Scadente", None, .8), ("Base", 3, 1), ("Fatta bene", 6, 1.1),
                                           ("Eccellente", 9, 1.25), ("Capolavoro", 12, 1.5))):
            c.execute(text("DELETE FROM qualita WHERE ordine = :i"), {"i": i})
            c.execute(text("INSERT INTO voce (id, tipo, nome, nome_norm) VALUES (:v, 'qualita', :n, lower(:n))"),
                      {"v": 9000 + i, "n": nome})
            c.execute(text("INSERT INTO qualita (voce_id, ordine, punti_minimi, moltiplicatore) VALUES (:v, :i, :d, :m)"),
                      {"v": 9000 + i, "i": i, "d": da, "m": m})

    def scala():
        with eng.connect() as c:
            return [tuple(x) for x in c.execute(text(
                "SELECT v.nome, q.punti_minimi FROM qualita q JOIN voce v ON v.id = q.voce_id ORDER BY q.ordine"))]
    prima = scala()
    for _ in range(2):
        sposta("upgrade", "0160")
        assert scala() == [("Scadente", -2), ("Povero", 0), ("Base", 3), ("Fatta bene", 6), ("Eccelso", 9),
                           ("Capolavoro", 12)]
        sposta("downgrade", "0159")
        assert scala() == prima
    # 0161: le ricette e ciò che si sa fare
    for _ in range(2):
        sposta("upgrade", "0161")
        assert inspect(eng).has_table("conoscenza")
        assert {"qualita_id", "opera_id", "classe_id", "grado_richiesto"} <= {c["name"] for c in inspect(eng).get_columns("progetto")}
        sposta("downgrade", "0160")
        assert not inspect(eng).has_table("conoscenza")
        assert "bottone" not in {c["name"] for c in inspect(eng).get_columns("lavoro")}
    eng.dispose()


def test_the_menu_tells_the_master_how_many_jobs_wait_for_him(client, master, p1, banco):
    """D664: un lavoro finito aspetta la conferma, e il conto sta nel menu del Master; al giocatore non arriva."""
    conta = lambda h: fa(client, h, "get", "/api/tickets/summary")["lavori"]  # noqa: E731
    prima = conta(master)
    a = banco.pezzo(difficolta=40)
    lav = banco.apri(banco.progetto(a))["id"]
    banco.comincia(lav, a)
    banco.passa(lav, a)
    assert conta(master) == prima  # sul banco: tocca ancora a chi lavora
    banco.azione(lav, "finisci")
    assert (conta(master), conta(p1)) == (prima + 1, 0)
    banco.azione(lav, "riprendi")
    assert conta(master) == prima


# ---------------------------------------------------------------- D694: quanto fa l'oggetto quando lo si usa

def _vita(client, h, pid, scrivi=None) -> float:
    if scrivi is not None:
        from app import risorse
        from app.models import Character
        with SessionLocal() as db:
            risorse.assegna(db, db.get(Character, pid), risorse.per_codice(db, "HP")["id"], attuale=scrivi)
            db.commit()
    return client.get(f"/api/characters/{pid}", headers=h).json()["resources"]["hp"]


def test_a_better_cook_makes_a_stew_that_does_more(client, master, banco, caso):
    from test_gesto import gesto
    from test_oggetti_b import BERE, comportamenti
    stufato = nuovo(client, master, nome="Zuppa", impilabile=True)["id"]
    cotto = banco.pezzo("Cotta piano", difficolta=40, effetti=[{"cosa": "uso"}])
    g = banco.progetto(cotto, nome="Stufato di bosco", oggetto_id=stufato)
    lav = finito(banco, caso, g, cotto)
    # la base non si usa ancora: il Master scrive che cosa succede a mangiarla, e il lavoro resta lì ad aspettarlo
    assert "non si usa ancora" in banco.azione(lav["id"], "concludi", 422)["detail"]
    mangiare = nuova(client, master, "attiva", "Mangiare la zuppa", mech=BERE)
    comportamenti(client, master, stufato, uso={"abilita_id": mangiare, "consuma": True, "valore": 5})
    pot = lav["proposta"]["pezzi"][0]["potenza"]
    oid = banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"]
    fatto = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == oid)
    assert pot == C.potenza(6, 100, 1) and fatto["uso"]["valore"] == round(C.uso(pot))
    assert fatto["uso"]["abilita_id"] == mangiare and fatto["uso"]["consuma"] is True
    # e chi lo mangia guarisce di quel numero
    _vita(client, master, banco.pid, 1)
    ist = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == oid)
    gesto(client, master, chi={"tipo": "pg", "id": banco.pid}, abilita=f"ogg:{ist}", bersagli=[], modo="applica")
    assert _vita(client, master, banco.pid) == pytest.approx(1 + round(C.uso(pot)), abs=1) and banco.ha(oid) == 0


def test_a_written_use_number_weighs_what_it_is_worth_and_never_lowers_the_base(client, master, banco, caso):
    from test_oggetti_b import BERE, comportamenti
    assert C.potenza_di("uso", C.uso(600)) == pytest.approx(600)
    tonico = nuovo(client, master, nome="Infuso", impilabile=True)["id"]
    comportamenti(client, master, tonico, uso={"abilita_id": nuova(client, master, "attiva", "Bere un sorso", mech=BERE),
                                               "consuma": True, "valore": 90})
    p = banco.pezzo("Allungato", difficolta=40, effetti=[{"cosa": "uso", "valore": 60}])
    lav = finito(banco, caso, banco.progetto(p, nome="Tonico allungato", oggetto_id=tonico), p)
    assert lav["proposta"]["pezzi"][0]["potenza"] == pytest.approx(C.potenza_di("uso", 60), abs=0.1)
    oid = banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"]
    fatto = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == oid)
    assert fatto["uso"]["valore"] == 90


def _pezzo_9001(eng) -> None:
    """Un pezzo (9001) con la sua abilità e la sua statistica (9003), in un DB appena migrato: un valore qualunque dove la
    colonna è obbligatoria."""
    from sqlalchemy import inspect, text

    def riempi(c, tabella, **campi):
        """Una riga con un valore qualunque dove la colonna è obbligatoria."""
        for x in inspect(c).get_columns(tabella):
            if not x["nullable"] and x["default"] is None and x["name"] not in campi:
                campi[x["name"]] = 1 if x["type"].python_type in (int, float, bool) else "attiva"
        c.execute(text(f"INSERT INTO {tabella} ({', '.join(campi)}) VALUES ({', '.join(':' + k for k in campi)})"), campi)

    with eng.begin() as c:
        for i, tipo, sotto in ((9001, "pezzo", ""), (9002, "abilita", "attiva"), (9003, "statistica", "")):
            c.execute(text("INSERT INTO voce (id, tipo, sottotipo, nome, nome_norm) VALUES (:i, :t, :s, :t, :t)"),
                      {"i": i, "t": tipo, "s": sotto})
        riempi(c, "abilita", voce_id=9002)
        riempi(c, "statistica", voce_id=9003)
        riempi(c, "pezzo", voce_id=9001, abilita_id=9002, statistica_id=9003)


def test_revision_0164_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import IntegrityError
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()

    def scrivi(cosa):
        with eng.begin() as c:
            c.execute(text("INSERT INTO pezzo_effetto (pezzo_id, cosa) VALUES (9001, :c)"), {"c": cosa})
    sposta("downgrade", "0163")
    _pezzo_9001(eng)
    with pytest.raises(IntegrityError):
        scrivi("uso")
    for _ in range(2):
        sposta("upgrade", "0164")
        scrivi("uso")
        scrivi("danno")
        sposta("downgrade", "0163")
        with eng.begin() as c:
            assert c.execute(text("SELECT cosa FROM pezzo_effetto")).scalars().all() == ["danno"]
            c.execute(text("DELETE FROM pezzo_effetto"))
    eng.dispose()


# ---------------------------------------------------------------- D700, D701

def _opera(client, master, oid) -> dict:
    return next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == oid)


@pytest.mark.parametrize("chiede, resta", [(75, 60), (300, 240), (1000, 800)])
def test_a_piece_takes_a_part_off_a_requirement(client, master, banco, caso, chiede, resta):
    leggera = banco.pezzo("Lama alleggerita", difficolta=40,
                          effetti=[{"cosa": "alleggerisce", "statistica_id": banco.forza, "valore": 20}])
    req = [{"statistica_id": banco.forza, "valore": chiede}]
    # la difficoltà guarda a ciò che l'oggetto chiederà davvero (A21)
    normale = banco.pezzo("Lama")
    prova = banco.apri(banco.progetto(normale, leggera, nome="Prova", requisiti=req))["pezzi"][0]["prova"]
    assert prova["difficolta"] == pytest.approx(C.difficolta(gradino(FORZA), C.fascia(None, [resta])), abs=0.1)
    lav = finito(banco, caso, banco.progetto(leggera, requisiti=req), leggera)
    assert lav["proposta"]["pezzi"][0]["potenza"] is None  # chiedere meno è un obiettivo, non un pregio (D658)
    o = _opera(client, master, banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"])
    assert [r["valore"] for r in o["requisiti"]] == [resta]


def test_a_requirement_that_is_not_there_does_not_drop_and_never_reaches_zero(client, master, banco, caso):
    from app import pezzi as PZ
    meno = lambda v, s=1: {"cosa": "alleggerisce", "statistica_id": s, "valore": v}
    assert PZ.requisiti_dopo({}, [meno(20)]) == {} and PZ.requisiti_dopo({2: 50}, [meno(20)]) == {2: 50}
    assert PZ.requisiti_dopo({1: 100}, [meno(20), meno(50)]) == {1: 40}
    assert PZ.requisiti_dopo({1: 3}, [meno(99)]) == {1: 1} and PZ.requisiti_dopo({1: 0.5}, [meno(99)]) == {1: 0.5}
    assert PZ.requisiti_dopo({1: 100}, [meno(20), {"cosa": "requisito", "statistica_id": 1, "valore": 200}]) == {1: 160}
    for v in (None, 100, 150):
        banco.pezzo("Sbagliato", 422, effetti=[{"cosa": "alleggerisce", "statistica_id": banco.forza, "valore": v}])
    banco.pezzo("Di che cosa", 422, effetti=[{"cosa": "alleggerisce", "valore": 20}])
    # se il pezzo non riesce, il requisito resta quello di prima
    lama = banco.pezzo(difficolta=40)
    leggera = banco.pezzo("Lama alleggerita", difficolta=40, effetti=[meno(20, banco.forza)])
    g = banco.progetto(lama, leggera, requisiti=[{"statistica_id": banco.forza, "valore": 75}])
    lav = finito(banco, caso, g, lama)
    o = _opera(client, master, banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"])
    assert [r["valore"] for r in o["requisiti"]] == [75]


def test_two_pieces_on_the_same_number_add_their_strength(client, master, banco, caso):
    lama, punta = banco.pezzo(difficolta=40), banco.pezzo("Punta sottile", difficolta=40)
    scritto = banco.pezzo("Tempra di casa", difficolta=40, effetti=[{"cosa": "danno", "valore": 40}])

    def fatta(*pezzi, nome):
        lav = finito(banco, caso, banco.progetto(*pezzi, nome=nome), *pezzi)
        o = _opera(client, master, banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"])
        return o["danno_base"], [r["potenza"] for r in lav["proposta"]["pezzi"]]
    uno, (p1,) = fatta(lama, nome="Una")
    due, (a, b) = fatta(lama, punta, nome="Due")
    assert uno == round(C.danno(p1)) and due == round(C.danno(a + b)) and uno < due < 2 * uno
    assert fatta(scritto, nome="Scritta")[0] == 40  # da solo, un numero scritto resta quello
    misto, _ = fatta(lama, scritto, nome="Mista")
    assert misto == round(C.danno(p1 + C.potenza_di("danno", 40)))


def test_strengths_add_for_durability_and_use_too():
    for cosa, conto in (("durabilita", C.durabilita), ("uso", C.uso)):
        assert LV._somma_forze(cosa, [(500, None), (500, None)]) == round(conto(1000))
    assert LV._somma_forze("danno", [(500, None), (500, None)]) == 109 and round(C.danno(500)) == 81  # l'esempio di D701


def test_revision_0168_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import IntegrityError
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()

    def scrivi(cosa, statistica=9003, valore=20):
        with eng.begin() as c:
            c.execute(text("INSERT INTO pezzo_effetto (pezzo_id, cosa, statistica_id, valore) VALUES (9001, :c, :s, :v)"),
                      {"c": cosa, "s": statistica, "v": valore})
    sposta("downgrade", "0167")
    _pezzo_9001(eng)
    for _ in range(2):
        with pytest.raises(IntegrityError):
            scrivi("alleggerisce")
        sposta("upgrade", "0168")
        scrivi("alleggerisce")
        scrivi("requisito")
        for male in ({"statistica": None}, {"valore": None}, {"valore": 100}):
            with pytest.raises(IntegrityError):
                scrivi("alleggerisce", **male)
        sposta("downgrade", "0167")
        with eng.begin() as c:
            assert c.execute(text("SELECT cosa FROM pezzo_effetto")).scalars().all() == ["requisito"]
            c.execute(text("DELETE FROM pezzo_effetto"))
    eng.dispose()
