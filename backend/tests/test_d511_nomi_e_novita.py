"""D511, i punti aperti dopo la notte dell'8 dicembre:
- il nome di un PNG che il giocatore conosce (D508, app/png_nomi.py) arriva anche nello scontro, nel gesto, nel
  diario (il racconto della sessione), nelle novità (la scheda) e nelle pagine dei regni del giocatore; il Master
  continua a vedere il nome di sempre;
- «Status finito» nelle Novità dice che cosa torna;
- le righe del registro della plancia hanno l'ora del mondo (`combat.log_gioco`), come i tiri."""
import re

import pytest
from sqlalchemy import select

from app import novita as NV
from app import rules, sessioni
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, Npc, TempoVissuto
from conftest import dai_abilita
from test_regni import R, citta, regno

pytestmark = pytest.mark.usefixtures("senza_maledizioni")

KELVIN = 1  # di giocatore1
S = "/api/scontri"
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=5)), tipo="skill", mp=0, tiro_colpire=False)
NOTO = "Merrow (Merren)"
# «Merren» da solo, non dentro «Merrow (Merren)»: il nome che il PG non dovrebbe leggere così
NUDO = re.compile(r"(?<!\()Merren")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _merren_noto_come_merrow(client, master) -> int:
    """Il PNG Merren, con l'alias «Merrow» rivelato a Kelvin."""
    with SessionLocal() as db:
        n = Npc(name="Merren", level=3)
        db.add(n)
        db.commit()
        nid = n.id
    a = _ok(client.post(f"/api/png/schede/{nid}/alias", json={"nome": "Merrow"}, headers=master), 201)["alias"]
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "alias", "id": a["id"]}, "grado": 3}, headers=master))
    return nid


def _testi(x) -> list[str]:
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [t for v in x.values() for t in _testi(v)]
    if isinstance(x, list):
        return [t for v in x for t in _testi(v)]
    return []


# ---------------------------------------------------------------- il nome noto: lo scontro

def test_lo_scontro_mostra_al_giocatore_il_nome_che_conosce(client, master, p1):
    nid = _merren_noto_come_merrow(client, master)
    k = dai_abilita(client, master, KELVIN, "Colpo secco", COLPO)["chiave"]
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN], "png": [{"id": nid, "lato": "nemici"}]}, headers=master))
    cid = next(k_ for k_, c in sc["state"]["combattenti"].items() if c.get("rif") == f"npc:{nid}")
    pid = next(k_ for k_, c in sc["state"]["combattenti"].items() if c.get("rif") == f"pg:{KELVIN}")
    assert sc["state"]["combattenti"][cid]["nome"] == "Merren"  # il Master: il nome di sempre
    # l'anteprima e l'azione del giocatore, con il registro
    p = _ok(client.post(f"{S}/{sc['id']}/anteprima", json={"attore": pid, "abilita": k, "bersagli": [cid]},
                        headers=p1))
    assert not any(NUDO.search(t) for t in _testi(p))
    out = _ok(client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": pid, "abilita": k,
                                                         "bersagli": [cid]}, headers=p1))
    assert out["state"]["combattenti"][cid]["nome"] == NOTO
    righe = [r["t"] for r in out["state"]["registro"]]
    assert any(NOTO in t for t in righe) and not any(NUDO.search(t) for t in righe)
    assert not any(NUDO.search(t) for t in _testi(out["result"]))
    # la lettura del giocatore e del Master
    g = _ok(client.get(f"{S}/attivo", headers=p1))["scontro"]
    assert g["state"]["combattenti"][cid]["nome"] == NOTO
    m = _ok(client.get(f"{S}/attivo", headers=master))["scontro"]
    assert m["state"]["combattenti"][cid]["nome"] == "Merren"
    assert not any(NOTO in t for t in _testi(m["state"]["registro"]))
    # il Master che guarda come Kelvin vede ciò che vede lui
    gc = _ok(client.get(f"{S}/attivo", params={"guarda_pg": KELVIN}, headers=master))["scontro"]
    assert gc["state"]["combattenti"][cid]["nome"] == NOTO


def test_un_nome_che_il_pg_non_conosce_e_un_segnaposto_nello_scontro(client, master, p1):
    nid = _merren_noto_come_merrow(client, master)
    with SessionLocal() as db:
        from app.models import PngAlias
        db.delete(db.scalar(select(PngAlias).where(PngAlias.npc_id == nid)))
        db.commit()
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "npc", "id": nid}, "grado": 0}, headers=master))
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN], "png": [{"id": nid, "lato": "nemici"}]}, headers=master))
    cid = next(k_ for k_, c in sc["state"]["combattenti"].items() if c.get("rif") == f"npc:{nid}")
    g = _ok(client.get(f"{S}/attivo", headers=p1))["scontro"]
    assert "Merren" not in _testi(g["state"]["combattenti"].get(cid, {}))


# ---------------------------------------------------------------- il gesto, il diario (racconto), il registro

def test_il_gesto_e_il_racconto_dicono_il_nome_noto(client, master, p1):
    nid = _merren_noto_come_merrow(client, master)
    k = dai_abilita(client, master, KELVIN, "Colpo secco", COLPO)["chiave"]
    ent = _ok(client.get("/api/gesto/entita", headers=p1))
    assert next(v["nome"] for v in ent["bersagli"] if v["tipo"] == "npc" and v["id"] == nid) == NOTO
    assert next(v["nome"] for v in _ok(client.get("/api/gesto/entita", headers=master))["bersagli"]
                if v["tipo"] == "npc" and v["id"] == nid) == "Merren"
    corpo = {"chi": {"tipo": "pg", "id": KELVIN}, "abilita": k, "bersagli": [{"tipo": "npc", "id": nid}]}
    st = _ok(client.post("/api/gesto", json={**corpo, "modo": "stima"}, headers=p1))
    assert st["bersagli"][0]["nome"] == NOTO and not any(NUDO.search(t) for t in _testi(st))
    out = _ok(client.post("/api/gesto", json={**corpo, "modo": "applica"}, headers=p1))
    assert out["bersagli"][0]["nome"] == NOTO
    assert not any(NUDO.search(t) for t in _testi({k_: v for k_, v in out.items() if k_ != "character"}))
    # il registro della plancia di Kelvin
    log = _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["combat"]["log"]
    assert any(NOTO in t for t in log) and not any(NUDO.search(t) for t in log)
    # il racconto della sessione (nel Diario): i bersagli e l'esito del gesto
    with SessionLocal() as db:
        n = sessioni.corrente(db)
    rc = _ok(client.get(f"/api/calendario/sessioni/{n}/racconto", headers=p1))
    g = next(x for x in rc["gesti"] if x["abilita"] == "Colpo secco")
    assert g["bersagli"] == [NOTO] and not NUDO.search(g["esito"])
    rm = _ok(client.get(f"/api/calendario/sessioni/{n}/racconto", headers=master))
    assert next(x for x in rm["gesti"] if x["abilita"] == "Colpo secco")["bersagli"] == ["Merren"]


# ---------------------------------------------------------------- la scheda e le novità

def test_la_scheda_e_le_novita_nominano_il_png_come_lo_conosce(client, master, p1):
    nid = _merren_noto_come_merrow(client, master)
    client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1)  # l'istantanea
    _ok(client.post(f"/api/reputazione/pg/{KELVIN}", json={"bersaglio": {"tipo": "npc", "id": nid}, "delta": 10},
                    headers=master))
    rep = next(r for r in _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["reputation"]
               if (r.get("bersaglio") or {}).get("id") == nid)
    assert rep["bersaglio"]["nome"] == NOTO and not NUDO.search(rep.get("target") or "")
    rep_r = next(r for r in _ok(client.get(f"/api/reputazione/pg/{KELVIN}", headers=p1))
                 if (r.get("bersaglio") or {}).get("id") == nid)
    assert rep_r["bersaglio"]["nome"] == NOTO
    testi = [x["testo"] for x in _ok(client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1))["novita"]]
    assert any(NOTO in t for t in testi) and not any(NUDO.search(t) for t in testi)
    # il Master: il nome di sempre
    rep_m = next(r for r in _ok(client.get(f"/api/characters/{KELVIN}", headers=master))["reputation"]
                 if (r.get("bersaglio") or {}).get("id") == nid)
    assert rep_m["bersaglio"]["nome"] == "Merren"


# ---------------------------------------------------------------- le pagine dei regni del giocatore

def test_i_regni_del_giocatore_nominano_il_png_come_lo_conosce(client, master, p1):
    nid = _merren_noto_come_merrow(client, master)
    va = regno(client, master, "valeria")
    _ok(client.post(f"{R}/seggi/{va['seggi'][0]['id']}/insedia", json={"occupante": {"tipo": "npc", "id": nid}},
                    headers=master))
    pub = _ok(client.get(f"{R}/pubblici/{va['id']}", params={"pg_id": KELVIN}, headers=p1))
    assert pub["seggi"][0]["occupante"]["nome"] == NOTO
    mas = _ok(client.get(f"{R}/pubblici/{va['id']}", headers=master))
    assert mas["seggi"][0]["occupante"]["nome"] == "Merren"
    # un possedimento di Kelvin amministrato da Merren
    pos = citta(client, master, "Rocca del Guado", titolare={"tipo": "pg", "id": KELVIN})
    _ok(client.patch(f"{R}/possedimenti/{pos['id']}", json={"amministratore": {"tipo": "npc", "id": nid}},
                     headers=master))
    mio = _ok(client.get(f"{R}/pg/{KELVIN}", headers=p1))
    assert next(p for p in mio["possedimenti"] if p["id"] == pos["id"])["amministratore"] == {"tipo": "npc",
                                                                                            "nome": NOTO}
    m = _ok(client.get(f"{R}/pg/{KELVIN}", headers=master))
    assert next(p for p in m["possedimenti"] if p["id"] == pos["id"])["amministratore"]["nome"] == "Merren"


# ---------------------------------------------------------------- «Status finito» dice che cosa torna

def test_status_finito_dice_che_cosa_torna():
    prima = NV.istantanea({"status": [{"id": 7, "nome": "Indebolito", "effetti": ["DEX −5"], "flags": ["salta_turno"],
                                       "valore": 0, "blocco": {"abilita": "Dardo"}}]}, {})
    assert prima["status"]["7"][:2] == ["Indebolito", None]
    testi = [d["testo"] for d in NV.differenza(prima, NV.istantanea({"status": []}, {}))]
    assert testi == ["Status finito: «Indebolito» — non più: DEX −5, Salta il turno, «Dardo» limitata"]
    # «valore» del comportamento è l'intensità dell'istanza
    assert NV.cosa_fa({"flags": ["marchio"], "valore": 20}) == ["Subisce +20% danni"]
    # uno status che non fa niente, o un'istantanea di prima (senza ciò che fa): come prima
    vuoto = NV.istantanea({"status": [{"id": 8, "nome": "In custodia"}]}, {})
    assert [d["testo"] for d in NV.differenza(vuoto, NV.istantanea({}, {}))] == ["Status finito: «In custodia»"]
    vecchia = {s: {} for s in NV.PER_CHIAVE} | {"status": {"9": ["Torpore", None]}}
    assert [d["testo"] for d in NV.differenza(vecchia, NV.istantanea({}, {}))] == ["Status finito: «Torpore»"]
    # ciò che fa non è un valore: cambiarlo non fa una novità
    a = NV.istantanea({"status": [{"id": 7, "nome": "Indebolito", "effetti": ["DEX −5"]}]}, {})
    b = NV.istantanea({"status": [{"id": 7, "nome": "Indebolito", "effetti": ["DEX −7"]}]}, {})
    assert NV.differenza(a, b) == []


def test_status_finito_dalla_rotta(client, master, p1):
    with SessionLocal() as db:
        from app import status as ST
        sid = ST.crea(db, "Fiacco D511").voce_id
        db.commit()
    client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1)
    out = _ok(client.post(f"/api/status/portatori/pg/{KELVIN}", json={"status": "Fiacco D511", "perenne": True},
                          headers=master), 201)
    iid = next(s["id"] for s in out["status"] if s["status_id"] == sid)
    with SessionLocal() as db:  # un effetto da leggere: il comportamento «Salta il turno»
        from app import catalogo
        from app.models import Voce
        catalogo.imposta_flags(db, db.get(Voce, sid), ["salta_turno"], ("salta_turno",))
        db.commit()
    client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1)
    _ok(client.delete(f"/api/status/istanze/{iid}", headers=master), 200)
    testi = [x["testo"] for x in _ok(client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1))["novita"]]
    assert "Status finito: «Fiacco D511» — non più: Salta il turno" in testi


# ---------------------------------------------------------------- le ore del registro

def test_le_righe_del_registro_hanno_l_ora_del_mondo(client, master):
    c = {"turn": 1, "log": ["T1 · vecchia"], "log_at": ["2026-12-01T10:00:00+00:00"]}
    rules.add_log(c, "nuova")
    assert c["log_gioco"] == [None, rules.ORA_GIOCO_DA_SCRIVERE] and len(c["log_at"]) == 2
    c = {"turn": 1, "log": [], "log_at": ["x"], "log_gioco": [5]}  # log svuotato: si riallinea dalla fine
    rules.add_log(c, "dopo")
    assert c["log_gioco"] == [rules.ORA_GIOCO_DA_SCRIVERE]
    # al salvataggio la riga nuova riceve il presente del PG
    with SessionLocal() as db:
        pres = db.scalar(select(TempoVissuto).where(TempoVissuto.pg_id == KELVIN))
        if pres is None:
            pres = TempoVissuto(pg_id=KELVIN, ora=0, in_conta=True)
            db.add(pres)
        pres.ora = 123456
        k = db.get(Character, KELVIN)
        combat = dict(k.combat or {})
        rules.add_log(combat, "Una riga di prova.")
        k.combat = combat
        db.commit()
    scheda = _ok(client.get(f"/api/characters/{KELVIN}", headers=master))
    log, gioco = scheda["combat"]["log"], scheda["combat"]["log_gioco"]
    assert log[-1].endswith("Una riga di prova.") and gioco[-1] == 123456
    assert rules.ORA_GIOCO_DA_SCRIVERE not in gioco
