"""D535, revisione 0135: gli elenchi del mondo fuori dal codice (ambienti, categorie di bottino, modi di acquisizione,
rapporti fra razze, categorie delle skill, razze dell'ambientazione, parole dell'affinità)."""
import random

import pytest

from app import elenchi, rules
from app.db import SessionLocal
from app.models import ForgeEntry
from test_forge import SKILL, encounter_draft, save

E = "/api/catalogo/elenchi"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _nomi(d, tipo, archiviate=False):
    return [v["nome"] for v in d["voci"] if v["tipo"] == tipo and (archiviate or not v["archiviata"])]


def _id(tipo, nome):
    with SessionLocal() as db:
        return next(v["id"] for v in elenchi.voci(db, tipo) if v["nome"] == nome)


# ---------------------------------------------------------------- gli elenchi

ELENCHI = {'ambiente': ['Foresta',
              'Montagna',
              'Grotta o dungeon',
              'Città',
              'Deserto',
              'Ghiacci',
              'Mare o costa',
              'Palude',
              'Sottosuolo',
              'Rovine',
              'Piano oscuro'],
 'categoria_bottino': ['Arma', 'Armatura', 'Accessorio', 'Consumabile', 'Materiale raro', 'Pergamena o libro'],
 'modo_acquisizione': [('Level up', 'Level up (abilità di classe ogni 5 livelli)'),
                       ('Libro', 'Libro (tomi rari)'),
                       ('Quest training', 'Quest training con un PNG Maestro'),
                       ('Titolo', 'Inclusa in un titolo'),
                       ('Sviluppo organico', 'Sviluppo organico (rarissimo)')],
 'rapporto_razze': ['Alleati', 'Cordiali', 'Neutrali', 'Diffidenti', 'Ostili']}
RAZZE = {'Drow': "Elfi corrotti dall'oscurità, esiliati nelle caverne: una società crudele e raffinata.\n"
         'Origine: Profondità',
 'Svirfneblin': 'Gnomi delle profondità, minatori che comunicano con vibrazioni nella roccia.\nOrigine: Profondità',
 'Duergar': 'Nani grigi con poteri psionici, forgiano metalli impossibili alla luce dei funghi.\n'
            'Origine: Profondità',
 'Halfling': 'Origine: Eldermoor',
 'Elfo': "Longevi, custodi della magia naturale, legati all'Albero Mondo; saggi ma distaccati dalle faccende dei "
         'mortali.\n'
         'Origine: Eldermoor',
 'Nano': "Artigiani della forgia dalla resistenza leggendaria, in clan patriarcali fondati sull'onore.\n"
         'Origine: Montagne\n'
         'Rapporti: Umani (Alleati)',
 'Dragonide': "Discendenti dei draghi, in tribù dove il potere magico fa la gerarchia; respirano l'elemento del "
              'loro lignaggio.\n'
              'Origine: Regioni vulcaniche',
 'Elementale minore': 'Origine: Qadesh'}


def test_i_valori_di_partenza_sono_quelli_di_prima(client, master):
    d = _ok(client.get(E, headers=master))
    for tipo, valori in ELENCHI.items():
        attesi = [x if isinstance(x, tuple) else (x, "") for x in valori]
        assert [(v["nome"], v["descrizione"]) for v in d["voci"] if v["tipo"] == tipo] == attesi


def test_il_master_cura_un_elenco(client, master, p1):
    assert client.get(E, headers=p1).status_code == 403
    n = _ok(client.post(E, json={"tipo": "ambiente", "nome": "Vulcano"}, headers=master), 201)
    assert _nomi(n, "ambiente")[-1] == "Vulcano"
    v = n["id"]
    assert client.post(E, json={"tipo": "ambiente", "nome": "vulcano"}, headers=master).status_code == 422
    assert client.post(E, json={"tipo": "regno", "nome": "X"}, headers=master).status_code == 422
    d = _ok(client.patch(f"{E}/{v}", json={"sposta": -1, "nome": "Cratere"}, headers=master))
    assert _nomi(d, "ambiente")[-2:] == ["Cratere", "Piano oscuro"]
    d = _ok(client.patch(f"{E}/{v}", json={"archiviata": True}, headers=master))
    assert "Cratere" not in _nomi(d, "ambiente") and "Cratere" in _nomi(d, "ambiente", True)
    assert client.patch(f"{E}/999999", json={"nome": "X"}, headers=master).status_code == 404
    razza = next(x for x in client.get("/api/razze", headers=master).json()["razze"])["id"]
    assert client.patch(f"{E}/{razza}", json={"nome": "X"}, headers=master).status_code == 404
    # la via unica (D426)
    r = _ok(client.post("/api/catalogo/voci", json={"tipo": "rapporto_razze", "nome": "Vassalli"}, headers=master), 201)
    assert r["voce"]["nome"] == "Vassalli" and r["voce"]["tipo"] == "rapporto_razze"


# ---------------------------------------------------------------- il bottino

CREATURE = [{"name": "Lupo", "level": 10, "rarity": "Raro", "count": 8}]


def test_il_profilo_di_drop_pesca_come_prima(client, master):
    """Con l'elenco di partenza, e lo stesso seme, le categorie sono quelle che pescava l'elenco nel codice."""
    di_prima = ["Arma", "Armatura", "Accessorio", "Consumabile", "Materiale raro", "Pergamena o libro"]
    for seme in range(5):
        rng = random.Random(seme)
        rng.choice(rules.drop_kinds())
        attese = rng.sample(di_prima, 3)
        p = _ok(client.post("/api/forge/drop-profile", json={"creatures": CREATURE, "seed": seme}, headers=master))
        assert [r["what"].split("(")[1].rstrip(")") for r in p["rows"][:3]] == attese
        assert [r["categoria_id"] for r in p["rows"][:3]] == [_id("categoria_bottino", n) for n in attese]
        assert p["rows"][3]["categoria_id"] is None


@pytest.mark.parametrize("quante", [2, 1, 0])
def test_meno_di_tre_categorie_non_rompono_il_profilo(client, master, quante):
    ids = [v["id"] for v in _ok(client.get(E, headers=master))["voci"] if v["tipo"] == "categoria_bottino"]
    for vid in ids[quante:]:
        _ok(client.patch(f"{E}/{vid}", json={"archiviata": True}, headers=master))
    p = _ok(client.post("/api/forge/drop-profile", json={"creatures": CREATURE, "seed": 1}, headers=master))
    pescate = {r["categoria_id"] for r in p["rows"][:3]}
    assert pescate == (set(ids[:quante]) or {None})
    assert quante or p["rows"][0]["what"] == f"Oggetto {p['rows'][0]['rarity']}"


# ---------------------------------------------------------------- la Forgia

def test_una_skill_sceglie_la_categoria_per_id(client, master):
    meta = _ok(client.get("/api/forge/meta", headers=master))
    cat = {c["nome"]: c for c in meta["categorie_skill"]}
    assert cat["Combattimento"]["primo_grado"] == "Al primo uso vero in combattimento."
    assert "race_templates" not in meta and "skill_types" not in meta
    metodo = _id("modo_acquisizione", "Libro")
    d = {k: v for k, v in SKILL.items() if k not in ("type", "method")}
    r = _ok(save(client, master, "skills", {**d, "categoria_id": cat["Raccolta"]["id"], "metodo_id": str(metodo)}), 201)
    assert r["entry"]["data"]["categoria"] == "Raccolta" and r["entry"]["summary"].startswith("Raccolta · ")
    with SessionLocal() as db:
        salvata = db.get(ForgeEntry, r["entry"]["id"]).data
        assert salvata["metodo_id"] == metodo and not {"method", "type", "categoria_id"} & set(salvata)
    # il Master rinomina: la voce la segue
    _ok(client.patch(f"{E}/{metodo}", json={"nome": "Tomo"}, headers=master))
    assert _ok(client.get("/api/forge/library", headers=master))[0]["data"]["method"] == "Tomo"
    # senza categoria il wizard si ferma
    assert save(client, master, "skills", {**d, "name": "Altra"}).status_code == 422
    assert save(client, master, "skills", {**d, "name": "Altra", "categoria_id": 999999}).status_code == 422


def test_una_bozza_di_prima_si_apre_ancora(client, master):
    """`type`, `method`, `env` e `rel` scritti come testo diventano gli id delle voci con quel nome o altro nome."""
    r = _ok(save(client, master, "skills", SKILL), 201)
    assert r["entry"]["data"]["categoria"] == "Combattimento" and r["entry"]["data"]["method"] == "Level up"
    r = _ok(save(client, master, "races", {"name": "Uomini lupo", "rel": [{"race": "Umani", "rel": "Ostili"}, {"race": "Elfi"}]}), 201)
    razza = next(x for x in _ok(client.get("/api/razze", headers=master))["razze"] if x["nome"] == "Uomini lupo")
    assert razza["descrizione"] == "Rapporti: Umani (Ostili), Elfi"
    assert r["entry"]["data"]["relations"][0]["rel"] == "Ostili"
    pg = [c["id"] for c in _ok(client.get("/api/characters", headers=master))][:1]
    r = _ok(save(client, master, "encounters", encounter_draft(pg)), 201)
    assert r["entry"]["data"]["ambiente_id"] == _id("ambiente", "Foresta") and r["entry"]["data"]["env"] == "Foresta"


def test_il_grado_i_di_una_categoria_e_un_testo_del_master(client, master):
    cat = _ok(client.get("/api/abilita", headers=master))["categorie"]
    lingua = next(c for c in cat if c["nome"] == "Lingua")
    assert lingua["primo_grado"] == ""
    _ok(client.patch(f"/api/abilita/categorie/{lingua['id']}", json={"primo_grado": "Vivendo fra chi la parla."},
                     headers=master))
    meta = _ok(client.get("/api/forge/meta", headers=master))
    assert next(c for c in meta["categorie_skill"] if c["id"] == lingua["id"])["primo_grado"] == "Vivendo fra chi la parla."


# ---------------------------------------------------------------- le razze e l'affinità

def test_le_razze_dell_ambientazione_sono_nel_catalogo(client, master):
    razze = {r["nome"]: r for r in _ok(client.get("/api/razze", headers=master))["razze"]}
    for nome, descr in RAZZE.items():
        assert razze[nome]["descrizione"] == descr and not razze[nome]["abbozzo"]
    assert "Elfi di Eldermoor" not in razze  # D538: niente doppioni


def test_le_parole_dell_affinita_sono_fasce(client, master):
    f = _ok(client.get("/api/png/catalogo", headers=master))["fasce_affinita"]

    def parola(v):
        return next((x["nome"] for x in reversed(f) if v >= x["da"]), f[0]["nome"])
    attese = {-12: "odio mortale", -10: "odio mortale", -9: "ostilità", -8: "ostilità", -7: "diffidenza",
              -5: "diffidenza", -4: "sospetto", -2: "sospetto", -1: "indifferenza", 0: "neutralità", 1: "simpatia",
              2: "apprezzamento", 4: "apprezzamento", 5: "rispetto", 7: "rispetto", 8: "devozione", 9: "devozione",
              10: "adorazione", 15: "adorazione"}
    assert {v: parola(v) for v in attese} == attese
    s = next(x for x in _ok(client.get("/api/reputazione/scale", headers=master)) if x["bersaglio"] == "affinita")
    _ok(client.patch(f"/api/reputazione/scale/{s['id']}", json={"fasce": [{"nome": "no", "da": -10}, {"nome": "sì", "da": 0}]},
                     headers=master))
    assert _ok(client.get("/api/png/catalogo", headers=master))["fasce_affinita"] == [{"nome": "no", "da": -10},
                                                                                     {"nome": "sì", "da": 0}]
