"""Smontare un oggetto e le versioni di una ricetta (D665, D666, D671, D718; A17, A23, A29)."""
import math

import pytest

from app import conti_lavoro as C, lavoro as LV, rules
from app.db import SessionLocal
from app.models import Conoscenza, Oggetto, Opera, Progetto, ProgettoVersione
from test_lavoro import CAT, LAV, banco, caso, fa, rarita  # noqa: F401
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_ricette import SA, chi, insegna, sa


def dato(client, h, b, oggetto) -> int:
    """Una copia di quell'oggetto a Kelvin."""
    return dai_oggetto(client, h, oggetto, "pg", b.pid)["ids"][0]


def a_fondo(b, caso, lav, pezzo, valore):
    """Il pezzo fino in fondo con quel tiro, e il Master che conferma se il lavoro è ancora aperto."""
    b.comincia(lav, pezzo)
    caso(valore)
    r = b.passa(lav, pezzo, stop=3, modo="riposa")["lavoro"]
    if r["stato"] == "in_corso" and any(p["cominciato"] for p in r["pezzi"]):  # se si è rotto non c'è niente da finire
        r = b.azione(lav, "finisci")["lavoro"]
    return b.azione(lav, "concludi")["lavoro"] if r["stato"] == "da_confermare" else r


@pytest.fixture
def smonta(client, master, banco):
    """Un pezzo e un progetto che smontano, e Kelvin che sa fare la spada di ferro liscia."""
    class S:
        pezzo = banco.pezzo("Rivetti via", effetti=[{"cosa": "smonta"}], materiali=[], difficolta=40)
        progetto = banco.progetto(pezzo, nome="Smontare la lama", oggetto_id=None)
        spada = banco.progetto(banco.pezzo(), nome="Spada da smontare", materiali=[{"oggetto_id": banco.ferro, "quantita": 6}])

        def fatta(self):
            """Una spada fatta con la ricetta, da smontare: (copia, oggetto)."""
            insegna(client, master, banco, progetto_id=self.spada, come="ricetta")
            r = banco.apri(self.spada, bottone=True)
            o = r["opera_id"]
            return next(i for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == o)["id"], o
    return S()


# ---------------------------------------------------------------- smontare

def test_a_piece_that_dismantles_does_only_that(client, master, banco):
    banco.pezzo("Fa due cose", 422, effetti=[{"cosa": "smonta"}, {"cosa": "danno"}])
    via, lama = banco.pezzo("Via tutto", effetti=[{"cosa": "smonta"}], materiali=[]), banco.pezzo()
    banco.progetto(via, lama, nome="Smonta e affila", atteso=422, oggetto_id=None)
    banco.progetto(via, nome="Smonta e rifà", atteso=422)


def test_with_the_recipe_half_the_materials_come_back_and_the_object_is_gone(client, master, banco, smonta):
    copia, o = smonta.fatta()
    insegna(client, master, banco, progetto_id=smonta.progetto, come="ricetta")
    prima = banco.ha(banco.ferro)
    r = banco.apri(smonta.progetto, bottone=True, istanza_id=copia)
    assert r["stato"] == "concluso" and r["opera_id"] is None and r["smonta"]
    attesi = math.floor(8 * rules.regola("lavoro_smonta_resa") / 100)
    assert banco.ha(banco.ferro) - prima == attesi
    assert [m["quantita"] for m in r["tornano"]] == [attesi]
    assert banco.ha(o) == 0


@pytest.mark.parametrize("tiro, quota", [(1, 1), (0, 0)])
def test_by_hand_the_roll_decides_the_materials_and_the_base_is_learned_anyway(client, master, banco, smonta, caso, tiro, quota):
    copia, o = smonta.fatta()
    prima = banco.ha(banco.ferro)
    if not quota:
        fa(client, master, "patch", f"{CAT}/pezzi/{smonta.pezzo}", difficolta=400)
    r = a_fondo(banco, caso, banco.apri(smonta.progetto, istanza_id=copia)["id"], smonta.pezzo, tiro)
    assert r["stato"] == "concluso", r
    assert banco.ha(o) == 0
    assert banco.ha(banco.ferro) - prima == math.floor(8 * quota * rules.regola("lavoro_smonta_resa") / 100)
    assert len(sa(client, master, banco)["basi"]) == 1


def test_the_base_is_one_rarity_below_without_the_merits(client, master, banco, smonta):
    alta = nuovo(client, master, nome="Lancia che non sbaglia", slot=[["manoPrincipale"]], danno_base=80, durabilita_max=240,
                 rarita=rarita(client, master, "Leggendario"), valore=9000)["id"]
    copia = dato(client, master, banco, alta)
    insegna(client, master, banco, progetto_id=smonta.progetto, come="ricetta")
    r = banco.apri(smonta.progetto, bottone=True, istanza_id=copia)
    assert r["tornano"] == []  # nessuno sa di che cosa è fatta (D6)
    b = sa(client, master, banco)["basi"][0]
    db = SessionLocal()
    try:
        o, volte = db.get(Oggetto, b["id"]), rules.regola("lavoro_numero_passo")
        assert C.gradino(o.rarita_id) == C.gradino(rarita(client, master, "Leggendario")) - 1
        assert o.danno_base == round(80 / volte) and o.durabilita_max == round(240 / volte)
        assert db.get(Opera, o.voce_id).base_id == alta
    finally:
        db.close()
    assert "grado" in b["manca"]  # Kelvin è al VI: la base si ha e non si usa ancora (D666)
    # non è una voce del catalogo del Master
    assert b["id"] not in {x["id"] for x in fa(client, master, "get", f"{CAT}/oggetti")["oggetti"]}


def test_only_a_new_base_teaches_a_lot(client, master, banco, smonta):
    insegna(client, master, banco, progetto_id=smonta.progetto, come="ricetta")

    def punti():
        db = SessionLocal()
        try:
            from app import progresso_proposto as PP
            from app.models import Character
            return dict(PP.in_attesa(db, db.get(Character, banco.pid)))
        finally:
            db.close()
    visti = []
    for _ in range(2):
        alta = visti and visti[0][0] or nuovo(client, master, nome="Lama antica", slot=[["manoPrincipale"]], danno_base=40,
                                             rarita=rarita(client, master, "Epico"))["id"]
        copia = dato(client, master, banco, alta)
        prima = sum(punti().values())
        banco.apri(smonta.progetto, bottone=True, istanza_id=copia)
        visti.append((alta, sum(punti().values()) - prima))
    assert visti[0][1] > 5 * visti[1][1] > 0
    assert len(sa(client, master, banco)["basi"]) == 1


def test_a_learned_base_starts_a_project_once_the_grade_is_there(client, master, banco, smonta):
    copia = nuovo(client, master, nome="Ascia vecchia", slot=[["manoPrincipale"]], danno_base=12)["id"]
    i = dato(client, master, banco, copia)
    insegna(client, master, banco, progetto_id=smonta.progetto, come="ricetta")
    banco.apri(smonta.progetto, bottone=True, istanza_id=i)
    b = sa(client, master, banco)["basi"][0]
    assert b["id"] == copia and b["manca"] is None  # un oggetto semplice è già la sua base
    banco.progetto(banco.pezzo("Filo nuovo"), nome="Ascia mia", oggetto_id=b["id"])


def test_who_dismantles_well_keeps_the_way_to_do_it(client, master, banco, smonta, caso):
    copia, _ = smonta.fatta()
    a_fondo(banco, caso, banco.apri(smonta.progetto, istanza_id=copia)["id"], smonta.pezzo, 1)
    p = next(x for x in sa(client, master, banco)["progetti"] if x["id"] == smonta.progetto)
    assert p["come"] == "preset" and p["smonta"]


# ---------------------------------------------------------------- le versioni

@pytest.fixture
def ricetta(client, master, banco):
    class R:
        pezzo = banco.pezzo(materiali=[{"oggetto_id": banco.ferro, "quantita": 4}], difficolta=40)
        progetto = banco.progetto(pezzo, nome="Spada da bottega di prova", grado_richiesto=3)
    dai_oggetto(client, master, banco.ferro, "pg", banco.pid, 60)
    insegna(client, master, banco, progetto_id=R.progetto, come="ricetta")
    return R()


def voci(client, h, b, progetto):
    return {v["voce"]: v for v in fa(client, h, "get", f"{LAV}/versioni?tipo=pg&id={b.pid}&progetto={progetto}")["voci"]}


def cerca(b, r, caso, migliora="tempo", peggiora="materiali", valore=1, progetto=None):
    lav = b.apri(progetto or r.progetto, versione={"migliora": migliora, "peggiora": peggiora})
    a_fondo(b, caso, lav["id"], r.pezzo, valore)
    return lav


def test_what_can_move_and_why_not(client, master, banco, ricetta):
    v = voci(client, master, banco, ricetta.progetto)
    assert set(v) == {"tempo", "materiali", "grado", "requisiti", "qualita"}
    assert v["tempo"]["migliora"] and v["grado"]["migliora"] == "grado 3 → 2"
    assert v["requisiti"]["migliora"] is None and v["requisiti"]["non_migliora"]
    corpo = dict(portatore=chi(banco), progetto_id=ricetta.progetto)
    fa(client, master, "post", LAV, 422, **corpo, versione={"migliora": "tempo", "peggiora": "tempo"})
    fa(client, master, "post", LAV, 422, **corpo, versione={"migliora": "requisiti", "peggiora": "tempo"})
    fa(client, master, "post", LAV, 422, **corpo, versione={"migliora": "tempo", "peggiora": "materiali"}, bottone=True)


def test_a_version_that_works_is_a_recipe_without_asking_the_master(client, master, banco, ricetta, caso):
    lav = cerca(banco, ricetta, caso)
    sue = {p["id"]: p for p in sa(client, master, banco)["progetti"]}
    v = sue[lav["progetto_id"]]
    assert v["come"] == "ricetta" and v["versione"] == "meno tempo, più materiali"
    assert sue[ricetta.progetto]["come"] == "ricetta"  # quella di prima resta
    prima, dopo = sue[ricetta.progetto]["materiali"][0]["quantita"], v["materiali"][0]["quantita"]
    passo = rules.regola("lavoro_versione_passo") / 100
    assert dopo == math.floor(prima / (1 - passo) + 0.5) > prima
    r = banco.apri(lav["progetto_id"], bottone=True)
    assert r["stato"] == "concluso" and r["opera_nome"] == "Spada da bottega di prova"


def test_a_version_that_fails_costs_the_materials_and_leaves_the_recipe(client, master, banco, ricetta, caso):
    prima = banco.ha(banco.ferro)
    fa(client, master, "patch", f"{CAT}/pezzi/{ricetta.pezzo}", difficolta=400)
    lav = cerca(banco, ricetta, caso, valore=0)
    sue = {p["id"]: p["come"] for p in sa(client, master, banco)["progetti"]}
    assert sue[ricetta.progetto] == "ricetta" and sue.get(lav["progetto_id"]) != "ricetta"
    assert banco.ha(banco.ferro) < prima


def test_nobody_skips_the_roll_while_looking_for_a_version(client, master, banco, ricetta):
    fa(client, master, "post", SA, 201, portatore=chi(banco), pezzo_id=ricetta.pezzo)
    lav = banco.apri(ricetta.progetto, versione={"migliora": "tempo", "peggiora": "materiali"})
    assert lav["versione"] and lav["qualita_versione"]
    banco.comincia(lav["id"], ricetta.pezzo, 422, senza_tirare=True)


def test_same_steps_same_version_and_two_steps_at_most(client, master, banco, ricetta, caso):
    provata = banco.apri(ricetta.progetto, versione={"migliora": "tempo", "peggiora": "materiali"})
    banco.azione(provata["id"], "annulla")
    a = provata["progetto_id"]
    b = cerca(banco, ricetta, caso)["progetto_id"]
    assert a == b
    due = cerca(banco, ricetta, caso, progetto=b)["progetto_id"]
    v = voci(client, master, banco, due)
    assert v["tempo"]["passi"] == 2 and v["tempo"]["migliora"] is None and v["materiali"]["passi"] == -2
    fa(client, master, "post", LAV, 422, portatore=chi(banco), progetto_id=b, versione={"migliora": "materiali", "peggiora": "tempo"})
    db = SessionLocal()
    try:
        assert db.query(ProgettoVersione).filter_by(progetto_id=due).count() == 2
        assert db.get(Progetto, due).deriva_da_id == b
    finally:
        db.close()


def test_less_time_really_takes_less_time(client, master, banco, ricetta, caso):
    v = cerca(banco, ricetta, caso)["progetto_id"]
    t = {p["id"]: p["secondi"] for p in sa(client, master, banco)["progetti"]}
    assert t[v] < t[ricetta.progetto]


def test_only_who_has_the_recipe_looks_for_a_version(client, master, banco):
    g = banco.progetto(banco.pezzo("Lama qualunque"), nome="Spada mai fatta")
    r = client.get(f"{LAV}/versioni?tipo=pg&id={banco.pid}&progetto={g}", headers=master)
    assert r.status_code == 404
    fa(client, master, "post", LAV, 422, portatore=chi(banco), progetto_id=g, versione={"migliora": "tempo", "peggiora": "materiali"})
