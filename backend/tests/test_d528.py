"""D528: gli ultimi numeri di regola escono dal codice. Ogni regola nuova nasce col valore di prima, vale anche senza la
sua riga nel database, e cambiarla cambia il gioco. I vocabolari e i numeri che il client mostra arrivano dal server."""
import copy
import random
from contextlib import contextmanager

import pytest
from sqlalchemy import delete, select

from app import engine as E
from app import mech as MECH, pg_abilita as PA, preset, quadro, regole, rules, vocabolari
from app.db import SessionLocal
from app.models import Character, Regola
from app.png import dati as D
from app.png import genera as G
from app.png.componi import componi
from app.routers.table import crit_of
from test_engine import TPL, ab, base_state, con_nome, ctx, use
from test_api import kelvin_id
from test_forge import SKILL, char, preview, save
from test_passo7a import cat
from test_passo7d import CURA, bozza_miracolo, chiedi, decidi
from test_passo7b import dai as dai_abilita
from test_passo7b import nuova

ALBA = {"zona": "alba-chiara"}


@contextmanager
def con(**valori):
    """Il quadro con quelle regole, come dentro una richiesta."""
    q = copy.deepcopy(quadro.seme())
    q["regole"].update(valori)
    segno = quadro._QUADRO.set(q)
    try:
        yield
    finally:
        quadro._QUADRO.reset(segno)


def imposta(**valori) -> None:
    with SessionLocal() as db:
        for k, v in valori.items():
            regole.imposta(db, k, v)
        db.commit()


# ================================================================ il seme

def test_le_regole_nuove_valgono_anche_senza_la_loro_riga(client, master):
    """Nessuna revisione: in un database di prima la riga manca, vale il seme, e nasce quando il Master la cambia."""
    nuove = [*regole.NUMERI_RIMASTI, "png_cognome"]
    with SessionLocal() as db:
        db.execute(delete(Regola).where(Regola.chiave.in_(nuove)))
        db.commit()
    with SessionLocal() as db, quadro.con(db):
        assert all(regole.valore(db, k) == quadro.regola(k) == float(v[0]) for k, v in regole.NUMERI_RIMASTI.items())
        assert preset.per_motore(db).regole.dati["cognome"] == 75
    righe = {r["chiave"]: r for r in client.get("/api/regole", headers=master).json()["regole"]}
    assert set(nuove) <= set(righe)
    assert client.put("/api/regole/insight_punti", json={"valore": 50}, headers=master).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(Regola.valore).where(Regola.chiave == "insight_punti")) == 50
    assert client.put("/api/regole/iniziativa_dado", json={"valore": 0}, headers=master).status_code == 422


# ================================================================ le abilità

def test_il_progresso_iniziale_di_cio_che_si_assegna(client, master):
    """La Forgia (skill, incantesimo, miracolo) e le richieste accettate leggono le stesse regole."""
    imposta(skill_progresso_iniziale=11, incantesimo_progresso_iniziale=12, miracolo_progresso_iniziale=13.5)
    kid = kelvin_id(client, master)
    assert save(client, master, "skills", {**SKILL, "charId": kid}).status_code == 201
    incanto = {"name": "Dardo di Prova", "effect": "Un proiettile di energia pura", "origin": "grimorio", "level": 1,
               "mech": {"v": 1, "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "incantesimo", "tipo": "Vis"}}]},
               "spheres": [{"s": "Vis", "role": "forma"}], "meta": [], "env": {}, "risk": {}, "charId": kid, "assign": True}
    r = save(client, master, "spells", incanto)
    assert r.status_code == 201 and r.json()["messages"][-1].endswith("Grado I · 12%.")
    miracolo = {"god": "luxor", "name": "Luce di Prova", "nature": "guarigione", "effect": "Chiude le ferite di un alleato",
                "level": 1, "potenzaA": 50, "potenzaB": 0.1, "cost": None, "cd": None, "customVows": "",
                "vows": ["Non mentire sotto giuramento"], "againstNote": "", "against": "indebolito", "charId": kid, "assign": True,
                "mech": CURA}
    assert save(client, master, "miracles", miracolo).status_code == 201
    tid = chiedi(client, master, "miracolo", **bozza_miracolo(cat(client, master), kid))["id"]
    decidi(client, master, tid, "accettata")
    pct = {a["nome"]: a["pct"] for a in char(client, master, kid)["abilita"]}
    assert (pct["Lancia del Gelo"], pct["Dardo di Prova"], pct["Luce di Prova"]) == (11, 12, 13.5)
    assert list(pct.values()).count(13.5) == 2  # anche quello accettato


def test_quanto_vale_un_insight(client, master):
    spada = nuova(client, master, "skill", "Spada di prova")
    dai_abilita(client, master, spada, grado=3)
    imposta(insight_punti=50)
    with SessionLocal() as db:
        p = db.get(Character, 1)
        PA.insight_su(db, PA.tenute(db, p, spada)[0], 3)
        r = PA.tenute(db, p, spada)[0]
        assert (r.grado, round(r.pct, 3)) == (3, 50)


def test_skill_d_arma(client):
    assert [r["vals"][0] for r in rules.weapon_grade_rows()] == [2, 1]
    with con(skill_arma_precisione=3, skill_arma_danno=4):
        assert [r["vals"][9] for r in rules.weapon_grade_rows()] == [30, 40]


# ================================================================ lo scontro

def test_azioni_e_iniziativa():
    with con(scontro_azioni_principali=2, scontro_azioni_bonus=3, scontro_reazioni=4):
        assert E.combatant("x", "X", "a", 10)["azioni"] == {"principale": 2, "bonus": 3, "reazione": 4}
        s = base_state()
        E.next_turn(s, random.Random(1))
        assert E.current(s)["azioni"] == {"principale": 2, "bonus": 3, "reazione": 4}
    with con(iniziativa_dado=1):
        s = E.new_state([E.combatant("x", "X", "a", 10), E.combatant("y", "Y", "b", 10)])
        E.start(s, random.Random(1))
        assert [c["iniziativa_dado"] for c in s["combattenti"].values()] == [1, 1]


def test_cura_in_eccesso_e_danno_e_cura():
    def scudo():
        s = base_state()
        E.heal(ctx(s), s["combattenti"]["p1"], s["combattenti"]["p2"], 30, overshield=True)
        return con_nome(s["combattenti"]["p2"], "Scudo")[0]["durata_s"]
    uno = scudo()
    with con(cura_eccesso_turni=6):
        assert scudo() == 2 * uno == 36

    def cura():
        m = copy.deepcopy(TPL[6])
        m["effetti"][0]["azione"]["pct"] = 0
        s = base_state([ab("Morso", m)])
        s["combattenti"]["p1"]["hp"] = 100
        use(s, "Morso")
        return s["combattenti"]["p1"]["hp"] - 100
    intera = cura()
    with con(danno_cura_quota=50):
        assert cura() == pytest.approx(intera / 2, abs=1) and intera > 0


def test_resurrezione_legame_doma_rivela():
    def senza_pct(n, **campi):
        m = copy.deepcopy(TPL[n])
        m["effetti"][0]["azione"].update(pct=0)
        m["effetti"][0].update(campi)
        return m

    def risorto():
        s = base_state([ab("Rinascita", senza_pct(40))])
        s["combattenti"]["p2"].update(vivo=False, hp=0)
        use(s, "Rinascita", [])
        return s["combattenti"]["p2"]["hp"]
    assert risorto() == 150
    with con(resurrezione_vita=20):
        assert risorto() == 300

    def legame():
        s = base_state([ab("Legame", senza_pct(44))])
        use(s, "Legame", ["p2"])
        return con_nome(s["combattenti"]["p2"], "Legame")[0]["valore"]
    assert legame() == 50
    with con(legame_danno_diviso=30):
        assert legame() == 30

    def domato(hp, tiro):
        s = base_state([ab("Doma", senza_pct(66, probabilita=100))])
        s["combattenti"]["n1"]["hp"] = hp
        use(s, "Doma", tiri={"doma:a.0:n1": tiro})
        return s["combattenti"]["n1"]["lato"] == "alleati"
    assert domato(250, 50) and not domato(260, 50) and not domato(250, 51)
    with con(doma_vita_massima=50, doma_probabilita=80):
        assert domato(500, 80) and not domato(510, 80) and not domato(500, 81)

    def rivelato():
        s = base_state([ab("Analisi", TPL[61])])
        use(s, "Analisi")
        return max(x.get("durata_s") or 0 for x in con_nome(s["combattenti"]["n1"], "Rivelato"))
    uno = rivelato()
    with con(rivela_turni=4):
        assert rivelato() == 4 * uno > 0


def test_lo_status_della_soglia_dura_quanto_dice_la_regola():
    def congelato():
        s = base_state([ab("Gelo", TPL[36])], hp=100000)
        for i in range(3):
            s["combattenti"]["p1"]["azioni"]["principale"] = 1
            use(s, "Gelo", seed=i)
        return con_nome(s["combattenti"]["n1"], "Congelato")[0]["durata_s"]
    uno = congelato()
    with con(soglia_stack_turni=3):
        assert congelato() == 3 * uno > 0


def test_le_descrizioni_dicono_i_numeri_delle_regole():
    m, _ = MECH.parse({**TPL[44], "effetti": [{**TPL[44]["effetti"][0],
                                               "azione": {**TPL[44]["effetti"][0]["azione"], "pct": 0}}]})
    assert "50%" in MECH.describe(m)
    with con(legame_danno_diviso=35, incantesimo_danno_min=7, incantesimo_danno_max=9):
        assert "35%" in MECH.describe(m)
        assert "7–9" in MECH.basi_formula()["incantesimo"]


# ================================================================ la magia, la morte, i tiri, il bottino

def test_uso_traverso_e_livelli():
    sfere = [{"s": "Ignis", "trav": True}, {"s": "Glacies", "trav": True}]
    assert rules.spell_levels(sfere, 3, [])["cast"] == 5
    with con(magia_via_traversa=2):
        assert rules.spell_levels(sfere, 3, [])["cast"] == 7


@pytest.mark.parametrize("dove, regola, valore", [("checkpoint", "morte_rinascita_checkpoint", 25),
                                                  ("here", "morte_rinascita_sul_posto", 7)])
def test_la_rinascita(client, master, dove, regola, valore):
    imposta(**{regola: valore})
    r = client.post("/api/characters/1/death", json={"hubris": False, "respawn": dove}, headers=master).json()
    righe = " ".join(x if isinstance(x, str) else str(x) for x in r["combat"]["log"])
    assert ("(25%)" if dove == "checkpoint" else "7 HP") in righe


def test_i_critici_del_tavolo():
    prima = [(100, "sopra", "supercritico"), (91, "sopra", "critico"), (90, "sopra", None), (1, "sotto", "supercritico"),
             (9, "sotto", "critico"), (10, "sotto", None), (100, None, None)]
    assert [(n, c, crit_of(n, c)) for n, c, _ in prima] == prima
    with con(tiro_sopra_critico=80, tiro_sopra_supercritico=95, tiro_sotto_critico=0, tiro_sotto_supercritico=0):
        assert [crit_of(n, "sopra") for n in (79, 80, 95)] == [None, "critico", "supercritico"]
        assert crit_of(1, "sotto") is None


def test_il_bottino_della_forgia():
    c = [{"name": "Lupo", "count": 10, "rarity": "Raro"}]
    fermo = dict(bottino_corone_divisore=1, bottino_corone_min=1, bottino_corone_max=1, bottino_scellini_max=0,
                 bottino_materiali_min=3, bottino_materiali_max=3)
    with con(**fermo):
        p = rules.make_drop_profile(c, random.Random(1))
        assert (p["corone"], p["scellini"]) == (90, 0) and p["mats"][0]["qty"] == 30
    with con(**{**fermo, "bottino_corone_divisore": 9, "bottino_corone_max": 2, "bottino_corone_min": 2,
                "bottino_scellini_max": 500}):
        p = rules.make_drop_profile(c, random.Random(1))
        assert p["corone"] == 20 and p["scellini"] > 19
    with con(**{**fermo, "bottino_materiali_min": 1, "bottino_materiali_max": 1}):
        assert rules.make_drop_profile(c, random.Random(1))["mats"][0]["qty"] == 10


# ================================================================ i PNG

@pytest.fixture
def mondo(client):
    def leggi(**valori):
        imposta(**valori)
        with SessionLocal() as db:
            return preset.per_motore(db)
    return leggi


def test_il_generatore_legge_le_sue_regole(mondo):
    cat = mondo()
    eta = {k: 0.0 for k in D.COMPARSE_ETA}
    assert {r["eta"] for r in G.comparse(ALBA, 12, ["cittadino"], seme=1, cat=cat)["comparse"]} > {"adulto"}
    cat = mondo(**{f"png_comparsa_{k}": (1 if k == "anziano" else v) for k, v in eta.items()})
    assert {r["eta"] for r in G.comparse(ALBA, 12, ["cittadino"], seme=1, cat=cat)["comparse"]} == {"anziano"}
    stile = {"uomo": ["Aldo", "Berto"], "cognomi": ["Rossi"]}
    assert G.nome_per(stile, "uomo", random.Random(1), set(), 0).count(" ") == 0
    assert G.nome_per(stile, "uomo", random.Random(1), set(), 100).endswith(" Rossi")
    dati = mondo(png_cognome=0, png_adulto_anni_min=60, png_adulto_anni_max=30).regole.dati
    assert dati["cognome"] == 0 and dati["anni_adulto"] == [30, 60]


def test_gli_anni_e_la_razza_rara(mondo):
    luogo = {"regno": "frostland", "insediamento": "citta"}
    cat = mondo(png_razza_rara=0)
    quota = cat.regni.dati["frostland"]["popoli"]["nano"]
    assert "rara_nel_luogo" not in componi("fabbro", "adulto", "nano", luogo, cat=cat).campi
    cat = mondo(png_razza_rara=min(100, quota + 1))
    assert "rara_nel_luogo" in componi("fabbro", "adulto", "nano", luogo, cat=cat).campi


def test_l_affinita_che_costa(mondo):
    cat = mondo(png_affinita_costo_oltre=0, png_affinita_prima_impressione=5)
    s = G.nuovo("contadino", "adulto", "umano", ALBA, seme=3, cat=cat)["scheda"]
    out = G.aggiorna(s, "1", {"giorno": 1, "affinita": 1, "prima_impressione": True}, cat=cat)
    assert out["scheda"]["stato"]["1"]["affinita"] > 0 and any("oltre +0 servono" in a for a in out["avvisi"])
    out = G.aggiorna(s, "2", {"giorno": 1, "affinita": 1, "prima_impressione": True}, cat=cat)
    assert out["scheda"]["stato"]["2"]["registro"][0]["regola"] == "prima impressione ×5"


# ================================================================ una fonte sola

def test_gli_atteggiamenti_hanno_una_fonte_sola():
    assert [x["v"] for x in vocabolari.statici()["atteggiamenti"]] == D.ATTEGGIAMENTI
    assert [k for k in regole.REGOLE if k.startswith("png_primo_contatto_")] == \
        [f"png_primo_contatto_{a}" for a in D.ATTEGGIAMENTI]


def test_il_client_riceve_i_valori_delle_regole_che_cita(client, p1):
    imposta(morte_livelli_persi=2, skill_arma_danno=9)
    r = client.get("/api/rules", headers=p1).json()["vocabolari"]["regole"]
    assert set(r) == set(vocabolari.REGOLE_PER_IL_CLIENT) and set(r) <= set(regole.REGOLE)
    assert (r["morte_livelli_persi"], r["skill_arma_danno"]) == (2, 9)


def test_i_livelli_di_magia_seguono_la_loro_regola(client, master):
    imposta(magia_livello_massimo=12)
    passi = preview(client, master, "miracles", {"name": "Prova", "effect": "Una prova di livello", "level": 13})["steps"]
    assert any("da 1 a 12" in x for x in passi)
