"""D112, pacchetto C, riscritto per D113 — lo status agisce in proprio e può anche concedere abilità
(docs/migrazione/archivio/PIANO_D113.md §4, docs/migrazione/archivio/D113_A.md).

Il pacchetto C di D112 aveva spostato comportamenti e modificatori degli status su abilità passive concesse. D113
lo corregge: ciò che succede da solo a chi porta lo status è dello status; ciò che il personaggio possiede o usa è
un'abilità concessa. Qui restano le prove del pacchetto C che valgono ancora, con le parole di D113:
- i sette casi di D17 su «Re dei Giochi» e «All In»: la riga di «All In» è dello status;
- uno status derivato eredita flag, righe e concessioni del genitore;
- una riga senza valore di una passiva vale l'intensità con cui la fonte la concede (`parametri.valore`);
- `flags` di uno status accetta i comportamenti; i flag di uno status non stanno su un'abilità e viceversa.
Le prove della revisione 0036 e di ciò che D113 cambia sono in tests/test_d113_a.py."""
import pytest
from sqlalchemy import func, select

from app import abilita as AB
from app import status
from app.db import SessionLocal
from app.models import Modificatore
from test_passo7b import dai, nuova, scheda
from test_passo8 import (applica, derivata, imposta_stat, nuovo_status, pct_fortuna, pg_id, riga, stat_id,
                         status_di, togli)
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo

S = "/api/status"
A = "/api/abilita"


# ---------------------------------------------------------------- aiuti

def sid(nome: str) -> int:
    with SessionLocal() as db:
        i = status.id_di(db, nome)
    assert i is not None, nome
    return i


def passiva_id(nome: str) -> int:
    with SessionLocal() as db:
        a = AB.per_nome(db, "passiva", nome)
    assert a is not None, nome
    return a.voce_id


def catalogo_status(client, h) -> dict:
    r = client.get(S, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def per_nome(risposta: dict, nome: str) -> dict:
    return next(s for s in risposta["status"] if s["nome"] == nome)


def dello_status(c: dict, chiave_riga: str = "STR") -> list[dict]:
    """Le righe della spiegazione di una statistica che vengono da uno status."""
    return [x for x in riga(c, chiave_riga)["modificatori"]["applicati"] if x["origine"] == "status"]


# ================================================================ D17: i sette casi, alla lettera

def test_d17_seven_cases_on_re_dei_giochi_and_all_in(client, master):
    """LCK 1500, base LCK / 100. La passiva è «Re dei Giochi»; «All In» è lo status del catalogo, che porta le sue
    righe (D113: lo status agisce in proprio). Le parole della spiegazione sono del pacchetto B. Dalla 0039 (D113 §4)
    le righe sono sul **contributo della Fortuna**: la passiva «fattore = 2», «All In» «divisore = 1» e «fattore = 1»."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1500)
    bf = lambda: derivata(scheda(client, master, did), "bonusFortuna")  # noqa: E731
    # 1. nessun modificatore → 15
    assert bf()["value"] == 15 and "modificatori" not in bf()
    # 2. passiva «Re dei Giochi» (imposta fattore 2 sul contributo della Fortuna) → 30
    dai(client, master, passiva_id("Re dei Giochi"), pid=did)
    assert bf()["value"] == 30 and bf()["formula"] == "LCK / 100" and bf()["explain"] == "1500×2 / 100"
    # 3. più «All In» (imposta divisore 1 e fattore 1, dello status) → 1500, con la passiva scartata
    all_in = sid("All In")
    ist = applica(client, master, did, all_in)
    d = bf()
    assert d["value"] == 1500
    [scartata] = d["modificatori"]["scartati"]
    assert (scartata["nome"], scartata["valore"]) == ("Re dei Giochi", 2) and scartata["motivo"].endswith(": All In")
    assert sorted((a["nome"], a["parametro"], a["effetto"], a["origine"], a["origine_id"]) for a in d["modificatori"]["applicati"]) == [
        ("All In", "divisore", "= 1", "status", all_in), ("All In", "fattore", "= 1", "status", all_in)]
    assert not [a for a in d["modificatori"]["applicati"] if "concessa_da" in a]     # nessuna abilità in mezzo
    # 4. «All In» scade → 30
    togli(client, master, ist)
    assert bf()["value"] == 30
    # 5. passiva più due status +20% e +30% → 45
    piu20 = nuovo_status(client, master, "Fortuna +20", [pct_fortuna(20)])["id"]
    piu30 = nuovo_status(client, master, "Fortuna +30", [pct_fortuna(30)])["id"]
    a, b = applica(client, master, did, piu20), applica(client, master, did, piu30)
    assert bf()["value"] == 45
    togli(client, master, a), togli(client, master, b)
    # 6. «All In» più un +50% → 2250
    piu50 = nuovo_status(client, master, "Fortuna +50", [pct_fortuna(50)])["id"]
    ist, c = applica(client, master, did, all_in), applica(client, master, did, piu50)
    assert bf()["value"] == 2250
    togli(client, master, ist), togli(client, master, c)
    # 7. due status che impostano il divisore del contributo a 1 e poi a 10 → vince il secondo: 150 (il fattore resta
    #    quello di «All In», in corso, che prevale sul fattore 2 della passiva)
    lck = stat_id(client, master, "LCK")
    dieci = nuovo_status(client, master, "Azzardo prudente", [{"bersaglio_tipo": "contributo", "statistica_id": lck,
                                                                "parametro": "divisore", "tipo": "imposta", "valore": 10}])["id"]
    applica(client, master, did, all_in), applica(client, master, did, dieci)
    d = bf()
    assert d["value"] == 150
    assert {(x["nome"], x["motivo"].rsplit(": ", 1)[1]) for x in d["modificatori"]["scartati"]} == {
        ("All In", "Azzardo prudente"), ("Re dei Giochi", "All In")}


# ================================================================ un derivato eredita

def test_a_derived_status_inherits_flags_rows_and_grants(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)["totals"]["STR"]
    deb, veleno = sid("Debolezza post-mortem"), sid("Veleno")
    vigore = nuova(client, master, "passiva", "Vigore antico")
    r = client.post(S, json={"nome": "Debolezza profonda", "parent_id": deb, "flags": ["anti_cura"],
                             "concessioni": [{"oggetto_id": vigore, "vincolata": True}]}, headers=master)
    assert r.status_code == 201, r.text
    figlia = status_di(r.json())
    assert figlia["modificatori"] == [] and len(figlia["modificatori_ereditati"]) == 11
    assert {m["da_id"] for m in figlia["modificatori_ereditati"]} == {deb}
    assert figlia["flags"] == ["anti_cura", "malus_morte", "persiste_alla_morte"] and "flags_propri" not in figlia
    assert "comportamenti" not in figlia
    assert [x["oggetto"] for x in figlia["concessioni"]] == ["Vigore antico"] and figlia["concessioni_ereditate"] == []
    applica(client, master, kid, figlia["id"])
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == pytest.approx(prima * 0.9)
    [x] = dello_status(c)
    assert (x["nome"], x["effetto"]) == ("Debolezza profonda", "−10%")
    # chi lo porta ha l'abilità che concede, finché lo status è addosso
    assert {a["nome"] for a in c["abilita"] if (a["concessa_da"] or {}).get("fonte_tipo") == "status"} == {"Vigore antico"}
    # un derivato di Veleno fa danno a ogni turno senza nulla di suo
    r = client.post(S, json={"nome": "Veleno di vipera", "parent_id": veleno}, headers=master)
    vipera = status_di(r.json())
    assert vipera["flags"] == ["tick_danno"] and vipera["concessioni"] == []


# ================================================================ i flag dello status

def test_a_status_writes_its_behaviours_in_flags(client, master):
    """D113: l'editor dello status mette e toglie ogni flag di `FLAG_STATUS`, comportamenti compresi. Un flag che non
    è degli status (o un comportamento su un'abilità che non è passiva) resta rifiutato."""
    r = client.post(S, json={"nome": "Furia", "polarita": "buono", "flags": ["salta_turno", "avvisa_scadenza"]},
                    headers=master)
    assert r.status_code == 201, r.text
    furia = status_di(r.json())
    assert furia["flags"] == ["avvisa_scadenza", "salta_turno"] and furia["concessioni"] == []
    r = client.patch(f"{S}/{furia['id']}", json={"flags": ["scudo"]}, headers=master)
    assert status_di(r.json(), furia["id"])["flags"] == ["scudo"]
    r = client.post(S, json={"nome": "Strano", "polarita": "buono", "flags": ["incantatore"]}, headers=master)
    assert r.status_code == 422 and "non è un flag degli status" in r.json()["detail"]
    # un comportamento su un'abilità passiva resta valido (D119: il sistema non limita i pezzi)
    assert client.post(A, json={"tipo": "passiva", "nome": "Pelle di pietra", "flags": ["invulnerabile"]},
                       headers=master).status_code == 201
    assert client.post(A, json={"tipo": "attiva", "nome": "Colpo", "flags": ["invulnerabile"]},
                       headers=master).status_code == 422
    cat = catalogo_status(client, master)
    assert {f["key"] for f in cat["flags"]} == set(status.FLAG_STATUS)
    assert {f["key"] for f in cat["flags"] if f["modificatore"]} == set(status.COMPORTAMENTI)
    assert "comportamenti" not in cat


# ================================================================ l'intensità di un'abilità concessa

def test_a_valueless_row_takes_the_intensity_from_the_grant(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, p1, kid)["totals"]["STR"]
    vigore = nuova(client, master, "passiva", "Vigore", modificatori=[
        {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": None}])
    # il titolo la concede con `parametri.valore = 20`: vale 20
    t = titolo(client, master, "Braccio di ferro", concessioni=[{"oggetto_id": vigore, "vincolata": True,
                                                                 "parametri": {"valore": 20}}])
    tid = t["id"]
    [conc] = next(x for x in t["titoli"] if x["id"] == tid)["concessioni"]
    assert conc["parametri"] == {"valore": 20} and "intensità 20" in conc["testo"]
    dai_titolo(client, master, kid, tid)
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == prima + 20
    [x] = [x for x in riga(c, "STR")["modificatori"]["applicati"] if x["nome"] == "Vigore"]
    assert (x["effetto"], x["concessa_da"], x["concessa_da_tipo"]) == ("+20", "Braccio di ferro", "titolo")
    togli_titolo(client, master, kid, tid)
    # D443: senza `valore` vale la regola `intensita_partenza` (1)
    t2 = titolo(client, master, "Braccio stanco", concessioni=[{"oggetto_id": vigore, "vincolata": True}])["id"]
    dai_titolo(client, master, kid, t2)
    assert scheda(client, p1, kid)["totals"]["STR"] == prima + 1
    # con la regola a 0 non dà nulla, e la spiegazione lo dice
    assert client.put("/api/regole/intensita_partenza", json={"valore": 0}, headers=master).status_code == 200
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == prima
    [x] = [x for x in riga(c, "STR")["modificatori"]["scartati"] if x["nome"] == "Vigore"]
    assert "manca l'intensità" in x["motivo"] and x["concessa_da"] == "Braccio stanco"
    assert client.put("/api/regole/intensita_partenza", json={"valore": 1}, headers=master).status_code == 200
    # un'intensità che non è un numero è rifiutata
    r = client.post("/api/titoli", json={"nome": "Storto", "concessioni": [
        {"oggetto_id": vigore, "vincolata": True, "parametri": {"valore": "tanto"}}]}, headers=master)
    assert r.status_code == 422 and "intensità" in r.json()["detail"]
    with SessionLocal() as db:  # la riga resta della passiva: nessuna fonte di concessioni porta righe sue
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id == tid)) == 0
