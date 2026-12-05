"""Passo 6c-1 della migrazione a entità: le risposte D37, D38, D39 (ricariche), D40, D41 e D43 applicate al codice
dei passi 4–6 (docs/migrazione/DECISIONI.md, docs/migrazione/archivio/PASSO6C1.md).

- D38: la rigenerazione è esatta e non dipende da come il tempo viene diviso;
- D37: statistica e risorsa che la segue vanno insieme;
- D39: il tempo che il Master fa passare consuma le ricariche della plancia;
- D40 e D41: la revisione 0010 (sfere senza analoga e opposta, domini divini, tipi di danno per riferimento);
- D43: le cariche sono risorse del catalogo, con massimo fisso, rigenerazione anche negativa e aspetto a tacche."""
import random

import pytest
from alembic import command
from sqlalchemy import MetaData, Table, func, insert, inspect, select, update

from app import catalogo, config, dei, engine as E, mech as MECH, risorse, rules, sfere, statistiche, status, tempo
from app import status_istanze as SI
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M, TEMPLATES
from app.models import Character, Dio, Dominio, Npc, PgRisorsa, PgStatistica, Risorsa, Sfera, Status, StatusIstanza, Voce
from conftest import CONTESTI_FINTI, con_risorse, dai_abilita, pre_alembic, senza_id_risorse, status_per_nome, status_seed, senza_titoli_di_esempio
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica

TIPI_DI_SEMPRE = ["fisico", "magico", "puro", "Ignis", "Aqua", "Terra", "Ventus", "Mens", "Anima", "Vis", "Vita",
                  "Spatium", "Tempus", "Luce", "Ombra", "Sole", "Natura", "Forgia", "Morte", "Tempesta", "Sussurro",
                  "Veleno"]  # l'elenco che stava in mech.DAMAGE_TYPES, con i domini di D152 (uno per dio)
DOMINI_D152 = TIPI_DI_SEMPRE[13:21]
# D340 (revisione 0073): il Maleficium, il dominio senza dio, è un tipo di danno dopo i domini degli dei
TIPI_DI_OGGI = [*TIPI_DI_SEMPRE[:-1], "Maleficium", "Veleno"]


def cid(client, h, name):
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == name)


def get(client, h, i):
    r = client.get(f"/api/characters/{i}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def ctx_id(db, nome):
    return catalogo.trova(db, "contesto", nome).id


def avanza(client, master, ids, secondi, contesto):
    r = client.post("/api/tempo/avanza", headers=master, json={"char_ids": list(ids), "secondi": secondi, "contesto_id": contesto})
    assert r.status_code == 200, r.text
    return {p["name"]: p for p in r.json()["personaggi"]}


def ctx(s):
    return E.Ctx(s, None, random.Random(1))


# ================================================================ D38: rigenerazione esatta

def scheda_vit(vit: int, hp: float = 0) -> dict:
    c = con_risorse({"stats": [{"code": k, "iniziale": n} for k, n in dict(STR=10, DEX=10, VIT=vit, INT=10).items()]})
    for r in c["risorse"]:
        r["attuale"] = hp if r["code"] == "hp" else 0
    return c


def test_vit_4_recovers_24_hp_in_an_hour_however_time_is_split():
    """La prova chiesta dall'autore: VIT 4 → 0,4 HP al minuto. Un'ora = 24 HP, in una volta o un minuto per volta."""
    fuori = CONTESTI_FINTI["fuori"]
    c = scheda_vit(4)
    assert rules.resource_maxes(c)["hp"] == 160
    tutta = rules.regenerate(c, 3600, fuori)["hp"]
    assert tutta == {"gain": 24, "value": 24, "label": "HP"}
    hp = 0
    for _ in range(60):  # un minuto per 60 volte: ogni volta si riparte dal valore salvato, esatto
        g = rules.regenerate(c, 60, fuori, {"hp": hp})["hp"]
        assert g["gain"] == 0.4
        hp = g["value"]
    assert hp == 24
    # un minuto dà 0,4 HP: a schermo è «+<1», non «+0», e il valore resta esatto
    assert rules.regenerate(c, 60, fuori)["hp"]["value"] == 0.4 and rules.fmt_delta(0.4) == "+<1" and rules.fmt_n(0.4) == "0"
    # prima di D38 ogni minuto era arrotondato all'intero: 0,4 → 0, e in un'ora non si recuperava nulla
    assert rules.js_round(0.4) * 60 == 0


def test_regeneration_does_not_depend_on_how_time_is_split():
    """Proprietà: per qualunque ritmo (anche negativo), valore di partenza e divisione del tempo, il risultato è
    quello del tempo passato tutto insieme. Compresi il massimo e lo zero, dove la risorsa si ferma."""
    rng = random.Random(20261124)
    for _ in range(300):
        top = rng.choice([5, 37.5, 160, 2890, 5932])
        per_tick = rng.choice([0.4, 16.83, 18.6, 136.5, -0.25, -7, 1 / 3])
        ogni = rng.choice([6, 60, 7, 3600])
        totale = rng.randint(1, 20000)
        cur0 = rng.uniform(0, top)
        insieme = rules.regen_step(cur0, top, rules.regen_gain(per_tick, ogni, totale))[1]
        resto, cur = totale, cur0
        while resto > 0:
            pezzo = min(resto, rng.choice([1, 5, 6, 59, 60, 61, 600, 3600]))
            cur = rules.regen_step(cur, top, rules.regen_gain(per_tick, ogni, pezzo))[1]
            resto -= pezzo
        assert cur == pytest.approx(insieme, abs=1e-6), (top, per_tick, ogni, totale, cur0)
        assert 0 <= cur <= top


def test_time_api_gives_the_same_result_at_once_and_minute_by_minute(client, master):
    kelvin = cid(client, master, "Kelvin")  # VIT 186: 18,6 HP al minuto fuori combattimento
    with SessionLocal() as db:
        fuori = ctx_id(db, "fuori")
    parti = lambda: client.patch(f"/api/characters/{kelvin}", json={"resources": {"hp": 100}}, headers=master)
    parti()
    in_una_volta = avanza(client, master, [kelvin], 3600, fuori)["Kelvin"]
    assert in_una_volta["recuperato"] == {"hp": 1116} and in_una_volta["resources"]["hp"] == 1216  # prima: 60 × 19 = 1.140
    parti()
    for _ in range(60):
        ultimo = avanza(client, master, [kelvin], 60, fuori)["Kelvin"]
    assert ultimo["recuperato"] == {"hp": 18.6} and ultimo["resources"]["hp"] == pytest.approx(1216, abs=1e-6)
    # anche una frazione di minuto conta: 59 secondi non sono più «nulla»
    parti()
    assert avanza(client, master, [kelvin], 59, fuori)["Kelvin"]["recuperato"] == {"hp": rules.clean(18.6 * 59 / 60)}
    # il valore salvato è esatto; la riga del registro lo mostra intero
    k = get(client, master, kelvin)
    assert k["resources"]["hp"] == rules.clean(100 + 18.6 * 59 / 60) and k["combat"]["log"][-1].endswith("HP +18.")
    assert k["risorse"][0]["value"] == k["resources"]["hp"]


def test_end_of_turn_is_the_same_computation_on_the_sheet_and_in_a_fight(client, master):
    """Una sola strada: fine turno sulla scheda e fine turno nello scontro danno gli stessi numeri, esatti."""
    corax = cid(client, master, "Corax")  # VIT 505: KI 16,83 a turno; MP 15% di 7330; SP 25% di 6365
    zero = lambda: client.patch(f"/api/characters/{corax}", json={"resources": {"mp": 0, "sp": 0, "ki": 0}}, headers=master)
    attesi = {"mp": 1099.5, "sp": 1591.25, "ki": rules.clean(505 / 30)}
    zero()
    h = {"Authorization": master["Authorization"]}
    r = client.post(f"/api/characters/{corax}/combat/end-turn", headers=h).json()
    assert {k: r["resources"][k] for k in attesi} == attesi
    assert r["combat"]["log"][-1].endswith("Fine turno: MP +1.100, SP +1.591, KI +17.")  # a schermo, interi come sempre
    assert [x["turno"] for x in r["risorse"]] == [None, 1099.5, 1591.25, rules.clean(505 / 30)]
    zero()
    sc = client.post("/api/scontri", headers=master, json={"pg_ids": [corax], "creature": [{"name": "Lupo", "count": 1, "level": 1}],
                                                           "tiri": {f"ini:p{corax}": 20, "ini:n1": 1}}).json()
    sc = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master).json()
    cb = sc["state"]["combattenti"][f"p{corax}"]
    ki = next(e for e in cb["risorse"].values() if e["codice"] == "KI")
    assert (cb["mp"], cb["sp"]) == (1099.5, 1591.25) and ki["att"] == pytest.approx(505 / 30)
    assert {k: get(client, master, corax)["resources"][k] for k in attesi} == attesi  # sulla scheda arriva lo stesso valore


# ================================================================ D37: statistica e risorsa vanno insieme

def test_stat_and_resource_that_follows_it_are_assigned_and_removed_together(client, master):
    kid = cid(client, master, "Kelvin")
    with SessionLocal() as db:
        ki_ris, ki_stat = risorse.per_codice(db, "KI")["id"], statistiche.per_codice(db, "KI").voce_id
        ha = lambda k: (ki_stat in {r["stat_id"] for r in statistiche.righe(k)},
                        db.scalar(select(func.count()).select_from(PgRisorsa).where(PgRisorsa.pg_id == k.id, PgRisorsa.risorsa_id == ki_ris)))
        k = db.get(Character, kid)
        assert ha(k) == (False, 0)
        # 1. assegnare la risorsa dà anche la statistica: in fondo, a zero, «avanzata»
        v0 = k.version
        risorse.assegna(db, k, ki_ris)
        db.commit()
        assert ha(k) == (True, 1) and k.version > v0  # la scheda è cambiata: chi aveva la versione vecchia riceve 409
        riga = statistiche.righe(k)[-1]
        assert (riga["code"], riga["kind"]) == ("KI", "avanzata") and all(riga[c] == 0 for c in statistiche.COLONNE)
    c = get(client, master, kid)
    assert c["resources"]["ki"] == 100 and c["stats"][-1]["code"] == "KI" and c["totals"]["KI"] == 0  # 100 + KI×8, KI 0
    with SessionLocal() as db:
        k = db.get(Character, kid)
        # 2. togliere la risorsa toglie anche la statistica
        risorse.togli(db, k, ki_ris)
        db.commit()
        assert ha(k) == (False, 0)
        # 3. assegnare la statistica dà anche la risorsa (la riga c'è subito, al massimo)
        assert statistiche.assegna(db, k, ki_stat) is True and statistiche.assegna(db, k, ki_stat) is False
        db.commit()
        assert ha(k) == (True, 1)
        # 4. togliere la statistica toglie anche la risorsa
        assert statistiche.togli(db, k, ki_stat) is True and statistiche.togli(db, k, ki_stat) is False
        db.commit()
        assert ha(k) == (False, 0)
        with pytest.raises(statistiche.StatisticaNonValida, match="non si può rimuovere"):
            statistiche.togli(db, k, statistiche.per_codice(db, "VIT").voce_id)
        with pytest.raises(statistiche.StatisticaNonValida):
            statistiche.assegna(db, k, 10 ** 6)
        db.rollback()
    assert "ki" not in get(client, master, kid)["resources"]


def test_master_edit_of_the_stats_moves_the_resource_row_at_once(client, master):
    """Anche dalla scheda (PATCH del Master): aggiungere la statistica KI crea subito la riga della risorsa, toglierla
    la cancella. Prima la riga nasceva o spariva solo alla scrittura successiva delle risorse."""
    kid = cid(client, master, "Kelvin")
    c = get(client, master, kid)
    conta = lambda: (lambda db: db.scalar(select(func.count()).select_from(PgRisorsa).join(Risorsa, Risorsa.voce_id == PgRisorsa.risorsa_id)
                                           .where(PgRisorsa.pg_id == kid, Risorsa.codice == "KI")))
    stats = c["stats"] + [{"code": "KI", "name": "KI", "kind": "avanzata", "iniziale": 50}]
    r = client.patch(f"/api/characters/{kid}", json={"stats": stats}, headers=master)
    assert r.status_code == 200 and r.json()["resources"]["ki"] == 500 and r.json()["risorse"][-1]["codice"] == "KI"
    with SessionLocal() as db:
        assert conta()(db) == 1
    r = client.patch(f"/api/characters/{kid}", json={"stats": c["stats"]}, headers=master)
    assert r.status_code == 200 and "ki" not in r.json()["resources"]
    with SessionLocal() as db:
        assert conta()(db) == 0


def test_the_pair_holds_for_an_npc_and_for_any_resource_that_follows_a_stat(client, master):
    with SessionLocal() as db:
        png = db.scalar(select(Npc).order_by(Npc.id))
        # una risorsa nuova che segue una statistica nuova: nessun nome nel programma, solo il flag
        ira = statistiche.trova_o_crea(db, "IRA", "Ira")
        furia = risorse.crea(db, "FUR", "Furia", base=3, termini=[{"statistica_id": ira.voce_id, "moltiplicatore": 1}],
                             segue_statistica=True)
        db.flush()
        ha = lambda: ([r["code"] for r in statistiche.righe_png(db, png.id)],
                      [r.risorsa_id for r in db.scalars(select(PgRisorsa).where(PgRisorsa.npc_id == png.id))])
        assert ha() == ([], [])
        risorse.assegna(db, png, furia.voce_id, attuale=2)
        assert ha() == (["IRA"], [furia.voce_id])
        assert db.scalar(select(PgRisorsa.attuale).where(PgRisorsa.npc_id == png.id)) == 2
        statistiche.togli(db, png, ira.voce_id)
        assert ha() == ([], [])
        statistiche.assegna(db, png, ira.voce_id)
        assert ha() == (["IRA"], [furia.voce_id])
        risorse.togli(db, png, furia.voce_id)
        assert ha() == ([], [])
        # una risorsa che non segue nessuna statistica resta indipendente
        mp = risorse.per_codice(db, "MP")["id"]
        risorse.assegna(db, png, mp)
        assert ha() == ([], [mp])
        db.rollback()


# ================================================================ D39: il tempo consuma le ricariche

def ricariche(client, master, kid):
    return [(x["name"], x["turns"]) for x in get(client, master, kid)["combat"]["cooldowns"]]


def _comandi(client, master, kid):
    """Due abilità del catalogo in ricarica (prima erano promemoria scritti a mano sulla plancia, tolti dalla
    revisione 0058): «Comando: Battaglia» per 2 turni, «Comando: Sottomissione» per 4."""
    from conftest import dai_abilita
    from app import ricariche as RIC
    ids = [dai_abilita(client, master, kid, n, M(EFF("danno", F("fissa", min=1, tipo="fisico")), tipo="skill", mp=0))["abilita_id"]
           for n in ("Comando: Battaglia", "Comando: Sottomissione")]
    with SessionLocal() as db:
        for aid, turni in zip(ids, (2, 4)):
            RIC.imposta(db, db.get(Character, kid), aid, turni * 6)
        db.commit()


def test_time_advanced_by_the_master_wears_cooldowns(client, master):
    kid = cid(client, master, "Kelvin")
    _comandi(client, master, kid)
    with SessionLocal() as db:
        fuori, med = ctx_id(db, "fuori"), ctx_id(db, "Meditazione")
    assert ricariche(client, master, kid) == [("Comando: Battaglia", 2), ("Comando: Sottomissione", 4)]
    # un turno (6 secondi): tutte scalano di uno; il contesto non conta, il tempo passa comunque
    p = avanza(client, master, [kid], 6, med)["Kelvin"]
    assert p["pronte"] == [] and ricariche(client, master, kid) == [("Comando: Battaglia", 1), ("Comando: Sottomissione", 3)]
    # 9 secondi: la prima finisce (ne restavano 6), la seconda resta con 9 secondi, cioè ancora 2 turni
    p = avanza(client, master, [kid], 9, fuori)["Kelvin"]
    assert p["pronte"] == ["Comando: Battaglia"] and ricariche(client, master, kid) == [("Comando: Sottomissione", 2)]
    assert get(client, master, kid)["combat"]["log"][-1].endswith("di nuovo pronte: Comando: Battaglia.")
    # altri 3 secondi: ne restano 6, un turno tondo; poi un minuto e anche questa è pronta
    avanza(client, master, [kid], 3, fuori)
    assert ricariche(client, master, kid) == [("Comando: Sottomissione", 1)]
    assert avanza(client, master, [kid], 60, fuori)["Kelvin"]["pronte"] == ["Comando: Sottomissione"]
    assert ricariche(client, master, kid) == []


def test_cooldowns_do_not_depend_on_how_time_is_split_and_end_turn_counts_once(client, master):
    """Le ricariche (righe per abilità, app/ricariche.py) scalano del tempo che passa, comunque lo si divida."""
    from conftest import dai_abilita
    from app import ricariche as RIC
    ids = {n: dai_abilita(client, master, 1, n, M(EFF("danno", F("fissa", min=1, tipo="fisico")), tipo="skill", mp=0))["abilita_id"]
           for n in ("A", "B", "C")}

    def nuove(db):
        k = db.get(Character, 1)
        for n, t in (("A", 3), ("B", 1), ("C", 10)):
            RIC.imposta(db, k, ids[n], t * 6)
        return k
    with SessionLocal() as db:
        k = nuove(db)
        pronte = RIC.passa(db, k, 20)
        insieme = [(r["name"], r["secondi"]) for r in RIC.di(db, k)]
        db.rollback()
    with SessionLocal() as db:
        k, viste = nuove(db), []
        for pezzo in (1, 5, 6, 7, 1):
            viste += RIC.passa(db, k, pezzo)
        a_pezzi = [(r["name"], r["secondi"]) for r in RIC.di(db, k)]
        db.rollback()
    assert sorted(pronte) == sorted(viste) == ["A", "B"]
    assert insieme == a_pezzi == [("C", 40)]  # 40 s: ancora 7 turni
    with SessionLocal() as db:  # la fine turno è il tempo di un turno: ogni ricarica scala di uno, una volta sola
        k = nuove(db)
        assert RIC.passa(db, k, rules.turno_secondi()) == ["B"]
        assert [(r["name"], r["turns"]) for r in RIC.di(db, k)] == [("A", 2), ("C", 9)]
        db.rollback()
    assert [n for n, _ in tempo.REAZIONI] == ["rigenerazione", "durata_status", "ricariche"]


def test_end_turn_on_the_sheet_still_wears_cooldowns_by_one(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    _comandi(client, master, kid)
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert {c["name"]: c["turns"] for c in r["combat"]["cooldowns"]} == {"Comando: Battaglia": 1, "Comando: Sottomissione": 3}
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert {c["name"]: c["turns"] for c in r["combat"]["cooldowns"]} == {"Comando: Sottomissione": 2}
    assert r["combat"]["log"][-1].endswith("Di nuovo pronte: Comando: Battaglia.") and r["combat"]["turn"] == 3


# ================================================================ D40 e D41: la revisione 0010

def colonne(nome):
    return {c["name"] for c in inspect(engine).get_columns(nome)}


def controlla_0010(db):
    assert not {"analoga_id", "opposta_id", "tipo_danno"} & colonne("sfera")
    assert {"tipo_danno_sistema", "tipo_danno_voce_id"} <= colonne("status") and "tipo_danno" not in colonne("status")
    assert "tipo_danno_voce_id" in colonne("status_istanza") and "aspetto" in colonne("risorsa")
    domini = list(db.scalars(select(Dominio).order_by(Dominio.voce_id)))
    # D340 (revisione 0073): più il Maleficium, il dominio senza dio
    assert [(d.voce.nome, d.voce.tipo, d.voce.stato) for d in domini] == [(n, "dominio", "definita") for n in [*DOMINI_D152, "Maleficium"]]
    per_nome = {d.voce.nome: d.voce_id for d in domini}
    # D152 (0047): ogni dio ha il suo dominio; quelli dei figli derivano da Luce e da Ombra
    assert [(g.chiave, g.dominio_rif.voce.nome, g.dominio_rif.genitore_id) for g in db.scalars(select(Dio).order_by(Dio.voce_id))] == [
        ("luxor", "Luce", None), ("solaria", "Sole", per_nome["Luce"]), ("verdania", "Natura", per_nome["Luce"]),
        ("ferrum", "Forgia", per_nome["Luce"]), ("umbranis", "Ombra", None), ("morteus", "Morte", per_nome["Ombra"]),
        ("tempestus", "Tempesta", per_nome["Ombra"]), ("venenum", "Sussurro", per_nome["Ombra"])]
    ignis = db.scalar(select(Sfera.voce_id).where(Sfera.codice == "Ignis"))
    st = {s.voce.nome: s for s in db.scalars(select(Status))}
    assert (st["Veleno"].tipo_danno_sistema, st["Veleno"].tipo_danno_voce_id) == (None, st["Veleno"].voce_id)
    assert (st["Bruciatura"].tipo_danno_sistema, st["Bruciatura"].tipo_danno_voce_id) == (None, ignis)
    assert (st["Sanguinamento"].tipo_danno_sistema, st["Sanguinamento"].tipo_danno_voce_id) == ("fisico", None)
    # più «Spine», a cui la revisione 0044 dà il tipo di partenza del danno riflesso (D128)
    assert (st["Spine"].tipo_danno_sistema, st["Spine"].tipo_danno_voce_id) == ("fisico", None)
    # più «Maledizione», il cui danno è del Maleficium (D341, revisione 0073)
    assert sum(1 for s in st.values() if s.tipo_danno_sistema or s.tipo_danno_voce_id) == 4 + 1
    assert [r.aspetto for r in db.scalars(select(Risorsa).order_by(Risorsa.voce_id))] == ["barra"] * 4
    assert TD.scelte(status.tipi_danno(db)) == TIPI_DI_OGGI


def test_revision_on_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [senza_id_risorse(get(client, master, i)) for i in (1, 2, 3)]
    meta = client.get("/api/forge/meta", headers=master).json()
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and esito["a"] == ultima_revisione() and verifica(engine) == []
    with SessionLocal() as db:
        controlla_0010(db)
    engine.dispose()
    # nessun valore dei personaggi cambia, e la Forgia riceve gli stessi elenchi (dei con il loro dominio, tipi di danno)
    assert [senza_id_risorse(get(client, master, i)) for i in (1, 2, 3)] == prima
    dopo = client.get("/api/forge/meta", headers=master).json()
    assert dopo["gods"] == meta["gods"] and dopo["spheres"] == meta["spheres"]
    assert dopo["mech"]["damage_types"] == meta["mech"]["damage_types"] == TIPI_DI_OGGI
    assert status_per_nome(dopo["mech"]["status"]) == status_per_nome(meta["mech"]["status"])  # D356: gli id rinascono


def a_0009():
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0009")
    engine.dispose()


@pytest.mark.usefixtures("senza_maledizioni")  # D341: conta gli status addosso a Kelvin
def test_revision_on_a_0009_db_turns_names_into_references_and_back(client, master):
    """Su un DB alla 0009 con status addosso: il nome di un tipo di danno scritto in `chiave` diventa l'id della sua
    voce; una statistica di combattimento e un tipo di sistema restano dove sono. Tornando indietro tornano i nomi."""
    with SessionLocal() as db:
        k = db.get(Character, 1)
        ids = {n: status.id_di(db, n) for n in ("Resistente", "Vulnerabile", "Modifica", "Veleno", "Sanguinamento")}
        ignis, luce = sfere.per_codice(db, "Ignis").voce_id, next(d["id"] for d in dei.domini(db) if d["nome"] == "Luce")
        SI.applica(db, k, ids["Resistente"], valore=40, tipo_danno_voce_id=ignis)
        SI.applica(db, k, ids["Vulnerabile"], valore=20, tipo_danno_voce_id=luce)
        SI.applica(db, k, ids["Veleno"], valore=5, tipo_danno_voce_id=ids["Veleno"])
        SI.applica(db, k, ids["Sanguinamento"], valore=3, chiave="fisico")
        SI.applica(db, k, ids["Modifica"], valore=10, chiave="precisione", etichetta="Modifica: precisione")
        SI.applica(db, k, ids["Resistente"], valore=10)  # a tutti i tipi: nessun riferimento
        db.commit()
        vis = sfere.per_codice(db, "Vis").voce_id
    prima = [(x["nome"], x["chiave"], x["tipo_danno"]) for x in get(client, master, 1)["status"]]
    assert prima == [("Resistente", "Ignis", f"voce:{ignis}"), ("Vulnerabile", "Luce", f"voce:{luce}"),
                     ("Veleno", "Veleno", f"voce:{ids['Veleno']}"), ("Sanguinamento", "fisico", "fisico"),
                     ("Modifica: precisione", "precisione", None), ("Resistente", "", None)]
    a_0009()
    assert {"analoga_id", "opposta_id", "tipo_danno"} <= colonne("sfera") and "tipo_danno" in colonne("status")
    assert "tipo_danno_voce_id" not in colonne("status_istanza") and "aspetto" not in colonne("risorsa")
    assert "dominio" not in inspect(engine).get_table_names() and "dominio_id" not in colonne("dio")
    with engine.connect() as c:
        si, sf, stt = (Table(n, MetaData(), autoload_with=c) for n in ("status_istanza", "sfera", "status"))
        assert [r.chiave for r in c.execute(select(si.c.chiave).order_by(si.c.id))] == ["Ignis", "Luce", "Veleno", "fisico", "precisione", None]
        assert all(r.tipo_danno == r.codice and r.analoga_id is None for r in c.execute(select(sf)))
        assert sorted(t for t, in c.execute(select(stt.c.tipo_danno).where(stt.c.tipo_danno.is_not(None)))) == ["Ignis", "Veleno", "fisico"]
        # una «Modifica» su una statistica che si chiama come una sfera non è un tipo di danno: resta com'è
        c.execute(insert(si).values(status_id=ids["Modifica"], pg_id=2, stack=1, valore=5, chiave="Vis", applicata_at=""))
        c.commit()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0009" and verifica(engine) == []
    with SessionLocal() as db:
        controlla_0010(db)
        righe = [(r.chiave, r.tipo_danno_voce_id) for r in db.scalars(select(StatusIstanza).order_by(StatusIstanza.id))]
        assert righe == [(None, ignis), (None, luce), (None, ids["Veleno"]), ("fisico", None), ("precisione", None),
                         (None, None), ("Vis", None)] and vis != ignis
    engine.dispose()
    assert [(x["nome"], x["chiave"], x["tipo_danno"]) for x in get(client, master, 1)["status"]] == prima
    # rieseguire la trasformazione non cambia nulla
    rev = __import__("alembic.script", fromlist=["ScriptDirectory"]).ScriptDirectory.from_config(_config()).get_revision("0010").module
    with engine.begin() as c:
        assert rev.semina_domini(c) == {"domini": 0, "dei": 0} and rev.trasforma_istanze(c) == 0
    engine.dispose()


def test_revision_stops_if_a_sphere_has_an_analogue_or_a_damage_type_of_its_own(client, master):
    """D40: le colonne si tolgono solo se vuote. Se non lo sono la migrazione si ferma e nulla cambia."""
    for cambia, messaggio in (({"analoga_id": 0}, "analoga o opposta"), ({"opposta_id": 0}, "analoga o opposta"),
                              ({"tipo_danno": "Lava"}, "tipo di danno suo")):
        a_0009()
        with engine.connect() as c:
            sf = Table("sfera", MetaData(), autoload_with=c)
            ignis, aqua = (c.scalar(select(sf.c.voce_id).where(sf.c.codice == k)) for k in ("Ignis", "Aqua"))
            c.execute(update(sf).where(sf.c.voce_id == ignis).values({k: (aqua if v == 0 else v) for k, v in cambia.items()}))
            c.commit()
        engine.dispose()
        with pytest.raises(Exception, match=messaggio):
            prepara(config.DATABASE_URL, copia=False)
        engine.dispose()
        with engine.connect() as c:  # nulla è cambiato: ancora alla 0009, con le colonne e senza la tabella dei domini
            sf = Table("sfera", MetaData(), autoload_with=c)
            assert {"analoga_id", "opposta_id", "tipo_danno"} <= set(sf.c.keys()) and "dominio" not in inspect(c).get_table_names()
            c.execute(update(sf).where(sf.c.voce_id == ignis).values(analoga_id=None, opposta_id=None, tipo_danno="Ignis"))
            c.commit()
        engine.dispose()
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0009" and verifica(engine) == []


def test_revision_stops_on_a_status_damage_type_that_does_not_exist(client, master):
    a_0009()
    with engine.connect() as c:
        st = Table("status", MetaData(), autoload_with=c)
        c.execute(update(st).where(st.c.tipo_danno == "fisico").values(tipo_danno="Acido"))
        c.commit()
    engine.dispose()
    with pytest.raises(Exception, match="Acido"):
        prepara(config.DATABASE_URL, copia=False)
    engine.dispose()
    assert "tipo_danno" in colonne("status") and "dominio" not in inspect(engine).get_table_names()
    engine.dispose()


def test_database_enforces_the_new_shapes(client):
    from sqlalchemy.exc import IntegrityError
    with SessionLocal() as db:
        veleno, ignis = status.id_di(db, "Veleno"), sfere.per_codice(db, "Ignis").voce_id
        hp = risorse.per_codice(db, "HP")["id"]
    for cambia in (lambda db: setattr(db.get(Status, veleno), "tipo_danno_sistema", "acido"),
                   lambda db: setattr(db.get(Status, veleno), "tipo_danno_sistema", "fisico"),  # insieme alla voce: no
                   lambda db: setattr(db.get(Status, veleno), "tipo_danno_voce_id", 10 ** 6),
                   lambda db: setattr(db.get(Risorsa, hp), "aspetto", "cerchi"),
                   lambda db: db.add(Voce(tipo="pianeta", nome="X", nome_norm="x")),
                   lambda db: db.add(Dominio(voce_id=10 ** 6)),
                   lambda db: setattr(db.scalar(select(Dio)), "dominio_id", ignis)):  # una sfera non è un dominio
        with SessionLocal() as db, pytest.raises(IntegrityError):
            cambia(db)
            db.commit()


# ================================================================ D41: tipi di danno per riferimento

def test_one_catalog_source_for_damage_types(client, master):
    with SessionLocal() as db:
        tipi = status.tipi_danno(db)
        assert TD.scelte(tipi) == TIPI_DI_OGGI
        origini = [(t["nome"], t["origine"]) for t in tipi["tipi"].values()]
        assert origini[:3] == [("fisico", "sistema"), ("magico", "sistema"), ("puro", "sistema")]
        assert [o for _, o in origini[3:]] == ["sfera"] * 10 + ["dominio"] * 9 + ["status"]  # D340: più il Maleficium
        # un nome diventa un riferimento in un punto solo; maiuscole e accenti non contano; un nome qualsiasi no
        ignis, veleno = sfere.per_codice(db, "Ignis").voce_id, status.id_di(db, "Veleno")
        assert TD.risolvi(tipi, "Ignis") == TD.risolvi(tipi, " ignis ") == TD.rif_voce(ignis) == f"voce:{ignis}"
        assert TD.risolvi(tipi, "veleno") == TD.rif_voce(veleno) and TD.risolvi(tipi, "fisico") == "fisico"
        assert TD.risolvi(tipi, f"voce:{ignis}") == f"voce:{ignis}" and TD.nome(tipi, f"voce:{ignis}") == "Ignis"
        assert TD.risolvi(tipi, "Acido") is None and TD.risolvi(tipi, "") is None and TD.risolvi(tipi, "Bruciatura") is None
        assert TD.a_colonne("magico") == ("magico", None) and TD.a_colonne(f"voce:{ignis}") == (None, ignis)
        assert TD.da_colonne(None, ignis) == f"voce:{ignis}" and TD.da_colonne("puro", None) == "puro" and TD.da_colonne(None, None) is None
        # nessun elenco nel programma: una sfera e un dominio nuovi sono subito tipi di danno
        sfere.crea(db, "Gravitas", elemento="Gravità")
        dei.crea(db, "nox", "Nox", dominio="Crepuscolo")
        db.commit()
        assert TD.scelte(status.tipi_danno(db)) == [*TIPI_DI_SEMPRE[:13], "Gravitas", *DOMINI_D152, "Maleficium", "Crepuscolo", "Veleno"]
        assert [d["nome"] for d in dei.domini(db)] == [*DOMINI_D152, "Maleficium", "Crepuscolo"]
        assert rules.god_of(dei.definizioni(db), key="nox")["domain"] == "Crepuscolo"
        with pytest.raises(dei.DioNonValido, match="già il dominio di Nox"):  # un dominio è di un dio solo (D152)
            dei.crea(db, "nox2", "Nox Seconda", dominio="crepuscolo")
    v = client.get("/api/forge/meta", headers=master).json()
    assert v["mech"]["damage_types"] == [*TIPI_DI_SEMPRE[:13], "Gravitas", *DOMINI_D152, "Maleficium", "Crepuscolo", "Veleno"]
    assert [g["domain"] for g in v["gods"]] == ["Luce", "Sole", "Natura", "Forgia", "Ombra", "Morte", "Tempesta", "Sussurro", "Crepuscolo"]
    assert [g["domain_root"] for g in v["gods"]] == ["Luce"] * 4 + ["Ombra"] * 4 + ["Luce"]  # Crepuscolo deriva da Luce
    # senza catalogo esistono solo i tre di sistema
    assert MECH.vocabulary()["damage_types"] == ["fisico", "magico", "puro"] and not hasattr(MECH, "DAMAGE_TYPES")


def test_mech_damage_types_are_checked_where_the_catalog_is(client, master):
    danno = lambda tipo: M(EFF("danno", F("fissa", min=10, tipo=tipo)), mp=0)
    # la forma si controlla senza catalogo (come sempre); che il tipo esista, dove il catalogo c'è
    m, errs = MECH.parse(danno("Acido"))
    assert errs == [] and MECH.damage_type_errors(m, None) == ["Tipo di danno sconosciuto «Acido»."]
    with SessionLocal() as db:
        tipi, codici = status.tipi_danno(db), risorse.codici(db)
    assert MECH.damage_type_errors(m, tipi) == ["Tipo di danno sconosciuto «Acido»."]
    assert all(MECH.catalog_errors(MECH.parse(danno(t))[0], codici, tipi) == [] for t in TIPI_DI_SEMPRE)
    assert all(MECH.catalog_errors(MECH.parse(t["mech"])[0], codici, tipi) == [] for t in TEMPLATES)  # tutti i 74 modelli
    # salvare un'abilità con un tipo di danno che non esiste viene rifiutato; con uno del catalogo passa
    # (D107: un'abilità si scrive solo nel catalogo; sulla scheda non ce ne sono più)
    skill = lambda tipo: {"tipo": "skill", "nome": f"Prova {tipo}", "mech": danno(tipo)}
    r = client.post("/api/abilita", json=skill("Acido"), headers=master)
    assert r.status_code == 422 and "Tipo di danno sconosciuto «Acido»" in r.json()["detail"]
    assert client.post("/api/abilita", json=skill("Ombra"), headers=master).status_code == 201
    # nella Forgia: il passo Meccanica lo segnala
    from app import forge
    assert forge.mech_msg({"mech": danno("Acido")}, ctx={"tipi_danno": tipi}) == "Tipo di danno sconosciuto «Acido»."
    assert forge.mech_msg({"mech": danno("Luce")}, ctx={"tipi_danno": tipi, "risorse": []}) == ""


def test_resistances_point_to_the_same_reference_and_follow_derivation(client):
    """Resistenze e debolezze puntano al tipo di danno con lo stesso riferimento del danno. Il danno di «Veleno forte»
    è anche danno da Veleno: chi resiste al Veleno resiste anche a quello."""
    with SessionLocal() as db:
        veleno = status.id_di(db, "Veleno")
        forte = status.crea(db, "Veleno forte", parent_id=veleno, danno_proprio=True)
        db.commit()
        tab = status.per_scontro(db)
        ignis, forte_id = sfere.per_codice(db, "Ignis").voce_id, forte.voce_id
        luce = next(d["id"] for d in dei.domini(db) if d["nome"] == "Luce")
        with pytest.raises(status.StatusNonValido, match="non è un tipo di danno"):
            status.crea(db, "Acido corrosivo", polarita="cattivo", tipo_danno="Acido")
        with pytest.raises(status.StatusNonValido, match="non entrambi"):
            status.crea(db, "Doppio", polarita="cattivo", tipo_danno="Ignis", danno_proprio=True)
        db.rollback()
        brace = status.crea(db, "Brace", polarita="cattivo", flags=["tick_danno"], tipo_danno="ignis")  # il danno di una sfera
        assert (brace.tipo_danno_sistema, brace.tipo_danno_voce_id) == (None, ignis)
        db.rollback()
    tipi = tab["tipi_danno"]
    assert TD.catena(tipi, f"voce:{forte_id}") == [f"voce:{forte_id}", f"voce:{veleno}"]
    assert TD.copre(tipi, f"voce:{veleno}", f"voce:{forte_id}") and not TD.copre(tipi, f"voce:{forte_id}", f"voce:{veleno}")

    def danno(resistenze, tipo, **status_kw):
        a = E.combatant("a", "A", "alleati", 1000)
        b = E.combatant("b", "B", "nemici", 1000)
        s = E.new_state([a, b], status=tab)
        for nome, valore, a_cosa in resistenze:
            E.add_status(ctx(s), a, b, nome, valore=valore, stat_key=a_cosa)
        return round(E.deal(ctx(s), a, b, 100, tipo, can_crit=False, dot=True), 6), [x["stat"] for x in b["status"]]

    # il nome scritto in una meccanica e il riferimento sono la stessa cosa; l'istanza porta il riferimento
    assert danno([("Resistente", 40, "Ignis")], "Ignis") == (60, [f"voce:{ignis}"])
    assert danno([("Resistente", 40, f"voce:{ignis}")], "ignis")[0] == 60
    assert danno([("Resistente", 40, "Ignis")], "Aqua")[0] == 100 and danno([("Resistente", 40, "Luce")], "Luce") == (60, [f"voce:{luce}"])
    assert danno([("Vulnerabile", 50, "Ombra")], "Ombra")[0] == 150 and danno([("Vulnerabile", 50, "Ombra")], "Luce")[0] == 100
    assert danno([("Resistente", 30, "")], "Terra")[0] == 70  # senza tipo: vale per tutti
    assert danno([("Resistente", 30, "fisico")], "fisico") == (70, ["fisico"])
    # derivazione: resistere al Veleno vale per il Veleno forte, non il contrario
    assert danno([("Resistente", 50, "Veleno")], "Veleno forte")[0] == 50
    assert danno([("Resistente", 50, "Veleno forte")], "Veleno forte")[0] == 50
    assert danno([("Resistente", 50, "Veleno forte")], "Veleno")[0] == 100
    # il puro ignora le resistenze, come sempre
    assert danno([("Resistente", 50, "")], "puro")[0] == 100
    # il danno a turno di uno status porta il suo tipo: Veleno forte infligge danno da Veleno forte
    a, b = E.combatant("a", "A", "alleati", 1000), E.combatant("b", "B", "nemici", 1000)
    s = E.new_state([a, b], status=tab)
    st = E.add_status(ctx(s), a, b, "Veleno forte", valore=10)
    assert st["stat"] == f"voce:{forte_id}"
    # ciò che il client vede è il nome, non il riferimento
    assert [x["stat"] for x in E.public(s)["combattenti"]["b"]["status"]] == ["Veleno forte"]
    # le resistenze proprie di un combattente (bersaglio «a voce»): per riferimento, e ancora per nome negli stati vecchi
    for chiave in (f"voce:{ignis}", "Ignis"):
        b = E.combatant("b", "B", "nemici", 1000, resistenze={chiave: 25})
        s = E.new_state([a, b], status=tab)
        assert E.deal(ctx(s), a, b, 100, "Ignis", can_crit=False, dot=True) == 75


def test_engine_without_a_catalog_knows_only_the_system_types():
    a, b = E.combatant("a", "A", "alleati", 1000), E.combatant("b", "B", "nemici", 1000, resistenze={"Ignis": 50, "fisico": 10})
    s = E.new_state([a, b])
    assert E.tipi_danno(s) is TD.VUOTA and E.tipo_danno(s, "Ignis") == "Ignis" and E.tipo_danno(s, "fisico") == "fisico"
    assert E.deal(ctx(s), a, b, 100, "Ignis", can_crit=False, dot=True) == 50  # un testo uguale corrisponde ancora
    # con il catalogo di partenza (senza database) i nomi sono riferimenti
    s = E.new_state([a, b], status=status_seed())
    assert E.tipo_danno(s, "Ignis").startswith("voce:") and E.deal(ctx(s), a, b, 100, "Ignis", can_crit=False, dot=True) == 50


@pytest.mark.usefixtures("senza_maledizioni")  # D341: conta gli status addosso a Kelvin
def test_master_applies_a_resistance_and_the_row_holds_the_reference(client, master):
    with SessionLocal() as db:
        ignis = sfere.per_codice(db, "Ignis").voce_id
    r = client.post("/api/status/portatori/pg/1", headers=master, json={"status": "Resistente", "durata_s": 60, "valore": 40, "chiave": "ignis"})
    assert r.status_code == 201, r.text
    x = r.json()["status"][0]
    assert (x["nome"], x["chiave"], x["tipo_danno"]) == ("Resistente", "Ignis", f"voce:{ignis}")
    client.post("/api/status/portatori/pg/1", headers=master, json={"status": "Modifica", "durata_s": 60, "valore": 10, "chiave": "precisione"})
    with SessionLocal() as db:
        assert [(r.chiave, r.tipo_danno_voce_id) for r in db.scalars(select(StatusIstanza).order_by(StatusIstanza.id))] == [
            (None, ignis), ("precisione", None)]
    # entra in uno scontro con il riferimento e si vede con il nome
    sc = client.post("/api/scontri", headers=master, json={"pg_ids": [1], "creature": [{"name": "Lupo", "count": 1, "level": 1}],
                                                           "tiri": {"ini:p1": 20, "ini:n1": 1}}).json()
    assert [(s["nome"], s["stat"]) for s in sc["state"]["combattenti"]["p1"]["status"]] == [("Resistente", "Ignis"), ("Modifica", "precisione")]
    assert get(client, master, 1)["status"][0]["chiave"] == "Ignis"


def test_generic_resistance_of_a_spoken_target_covers_every_catalog_type(client, master):
    with SessionLocal() as db:
        tipi = status.tipi_danno(db)
    tutti = TD.tutti(tipi, senza_puro=True)
    assert len(tutti) == len(TIPI_DI_OGGI) - 1 and "puro" not in tutti and tutti[:2] == ["fisico", "magico"]
    # Kelvin colpisce con un danno fisso di ogni tipo del catalogo
    for t in tutti:
        dai_abilita(client, master, 1, f"Colpo {t}", M(EFF("danno", F("fissa", min=100, tipo=t)), tiro_colpire=False))

    def stima(resistenza) -> dict[str, float]:
        r = client.post("/api/gesto", headers=master, json={  # D224: il Simulatore è la stima del gesto
            "chi": {"tipo": "pg", "id": 1}, "bersagli": [{"tipo": "voce", "nome": "Manichino", "resistenza": resistenza}]})
        assert r.status_code == 200, r.text
        return {x["abilita"]: x["medio"] for x in r.json()["risultati"] if x["abilita"].startswith("Colpo ")}

    senza, con = stima(0), stima(50)
    assert set(senza) == {f"Colpo {t}" for t in tutti}
    for nome, medio in senza.items():  # la resistenza generica dimezza ogni tipo, nessuno escluso
        assert medio > 0 and con[nome] == pytest.approx(medio / 2, abs=1), nome  # valori interi


# ================================================================ D43: le cariche sono risorse

def test_carica_is_not_a_status_and_template_47_pays_in_a_catalog_resource(client, master):
    with SessionLocal() as db:
        assert status.id_di(db, "Carica") is None and catalogo.trova(db, "risorsa", "Carica") is None
        codici, tipi = risorse.codici(db), status.tipi_danno(db)
    t47 = next(t for t in TEMPLATES if t["cat"] == 47)
    m = MECH.parse(t47["mech"])[0]
    assert t47["nome"] == "Costo alternativo" and [k.risorsa for k in m.costi] == ["MP"] and m.tipo == "skill"
    assert MECH.catalog_errors(m, codici, tipi) == [] and m.costi[0].risorsa in codici  # una risorsa che esiste
    # nessun modello nomina più «Carica», né paga in stack di uno status
    assert not any("Carica" in str(t["mech"]) for t in TEMPLATES)
    assert not any(k.get("risorsa") == "stack" for t in TEMPLATES for k in t["mech"].get("costi") or [])
    assert "stack" in client.get("/api/forge/meta", headers=master).json()["mech"]["resources"]  # `costi.status` resta


def test_charges_are_a_catalog_resource_with_fixed_max_pips_and_decay(client, master):
    """Una «carica» è una risorsa creata dal Master con il suo significato (qui «Furia», di prova): massimo fisso,
    aspetto a tacche, si disperde fuori combattimento, non scende sotto zero, si spende come costo e si accumula con
    l'azione «risorsa». Nessun campo nuovo oltre all'aspetto."""
    kid = cid(client, master, "Kelvin")
    with SessionLocal() as db:
        fuori, turno = ctx_id(db, "fuori"), risorse.contesto_turno(db)
        furia = risorse.crea(db, "FUR", "Furia", base=5, colore="#aa3322", aspetto="tacche")  # massimo: il numero 5
        risorse.imposta_rigenerazione(db, furia, fuori, base=-1, ogni_secondi=60)            # −1 al minuto
        risorse.assegna(db, db.get(Character, kid), furia.voce_id, attuale=3)
        with pytest.raises(risorse.RisorsaNonValida, match="aspetto"):
            risorse.crea(db, "XX", "Altra", aspetto="cerchi")
        db.commit()
        fid = furia.voce_id
    c = get(client, master, kid)
    fur = c["risorse"][-1]
    assert (fur["codice"], fur["value"], fur["max"], fur["aspetto"], fur["turno"]) == ("FUR", 3, 5, "tacche", None)
    assert [r["aspetto"] for r in c["risorse"][:3]] == ["barra"] * 3
    assert next(d for d in c["derived"] if d["key"] == "fur")["formula"] == "5"
    # si disperde: 90 secondi → −1,5; poi mai sotto zero
    p = avanza(client, master, [kid], 90, fuori)["Kelvin"]
    assert p["recuperato"]["fur"] == -1.5 and p["resources"]["fur"] == 1.5
    assert "FUR −2" in get(client, master, kid)["combat"]["log"][-1]  # a schermo, intero
    p = avanza(client, master, [kid], 3600, fuori)["Kelvin"]
    assert p["recuperato"]["fur"] == -1.5 and p["resources"]["fur"] == 0
    assert "fur" not in avanza(client, master, [kid], 60, fuori)["Kelvin"]["recuperato"]  # a zero non c'è più nulla da perdere
    # si accumula e si spende per id, dalla plancia
    # D225: un numero deciso al tavolo è una rettifica del Master (prima: «Recupera» e «Spendi» della plancia)
    from conftest import rettifica
    assert rettifica(client, master, kid, "FUR", 9)["character"]["resources"]["fur"] == 5  # mai oltre il massimo
    assert rettifica(client, master, kid, "FUR", 3)["character"]["resources"]["fur"] == 3
    # in uno scontro: un'abilità che costa Furia e una che la dà; senza regola per il turno non si rigenera
    from conftest import chiave
    from test_scontri import give
    give(client, master, kid, "Sfogo", M(EFF("danno", F("fissa", min=10, tipo="fisico")), tipo="skill", mp=0, tiro_colpire=False,
                                         costi=[{"risorsa": "FUR", "valore": 2, "per": "lancio"}]))
    give(client, master, kid, "Montare", M(EFF("risorsa", F("fissa", min=1), lato="se", risorsa="fur", modo="dai"), tipo="skill", mp=0))
    sc = client.post("/api/scontri", headers=master, json={"pg_ids": [kid], "creature": [{"name": "Lupo", "count": 1, "level": 1}],
                                                           "tiri": {f"ini:p{kid}": 20, "ini:n1": 1}}).json()
    e = sc["state"]["combattenti"][f"p{kid}"]["risorse"][str(fid)]
    assert (e["att"], e["max"], e["aspetto"], e["regen"]) == (3, 5, "tacche", None)
    usa = lambda nome, bers: client.post(f"/api/scontri/{sc['id']}/azione", headers=master, json={
        "version": sc["version"], "attore": f"p{kid}", "abilita": chiave(client, f"p{kid}", nome), "bersagli": [bers], "forza": True})
    r = usa("Sfogo", "n1")
    assert r.status_code == 200, r.text
    sc = r.json()
    assert sc["state"]["combattenti"][f"p{kid}"]["risorse"][str(fid)]["att"] == 1 and get(client, master, kid)["resources"]["fur"] == 1
    assert "FUR insufficienti" in usa("Sfogo", "n1").json()["detail"]
    sc = usa("Montare", f"p{kid}").json()
    assert sc["state"]["combattenti"][f"p{kid}"]["risorse"][str(fid)]["att"] == 2
    # l'aspetto si cambia senza toccare altro
    with SessionLocal() as db:
        risorse.imposta_aspetto(db, db.get(Risorsa, fid), "barra")
        db.commit()
    assert get(client, master, kid)["risorse"][-1]["aspetto"] == "barra"
    assert turno != fuori


def test_negative_regeneration_in_the_engine_never_goes_below_zero():
    reg = {"9": {"id": 9, "codice": "FUR", "nome": "Furia", "colore": "", "aspetto": "tacche", "campo": None, "att": 2, "max": 5,
                 "regen": {"ogni": 6, "quanto": -1.5}}}
    a = E.combatant("a", "A", "alleati", 100, risorse=reg)
    assert E.rigenera(a, 6) == [] and a["risorse"]["9"]["att"] == 0.5
    E.rigenera(a, 6)
    assert a["risorse"]["9"]["att"] == 0
