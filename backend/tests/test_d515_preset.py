"""D515 (blocco 1 dello studio dei preset, P-1…P-4): i preset dei PNG come voci del catalogo, l'adattatore del motore,
le prove di oggi uguali sul database, l'export e l'import, il PNG nato che riceve per id."""
import itertools

from alembic import command
from sqlalchemy import func, select

from app import catalogo_json, config, preset, regni, regole
from app.db import SessionLocal, engine
from app.models import Npc, NpcPreset, NpcSpunto, PgAbilita, Preset, PresetAmbito, PresetPezzo, Voce
from app.png import controlla as K
from app.png import dati as D
from app.png import genera as G
from app.png.componi import ErroreStrato, componi
from migrations.runner import _config, prepara, verifica


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _vista(c):
    return {"campi": {k: v["valore"] for k, v in c.campi.items() if k != "mestiere.abilita_id"},
            "elenchi": {k: [x["voce"] for x in v] for k, v in c.elenchi.items() if v},
            "freq": c.atteggiamento["frequenze"], "err": c.errori, "avv": c.avvisi, "canone": c.canone}


def _scheda(s):
    return {k: v for k, v in s.items() if k not in ("origine", "per_id")}


def test_il_seme_porta_i_preset_le_regole_e_la_forgia(client):
    with SessionLocal() as db:
        cat = preset.per_motore(db)
        assert cat.dal_database and len(cat.preset) == 57 and not cat.errori_lettura
        assert {"cittadino", "contadino", "fabbro", "guardia", "mercante_ambulante", "viaggiatore"} <= set(cat.ruoli)
        assert set(cat.eta) == {"adulto", "anziano", "bambino", "ragazzo"} and "nano" in cat.razze
        assert cat.tipi_luogo == ["villaggio", "citta", "metropoli"]
        base = [p for p in cat.preset if p.base]
        assert [p.nome for p in base] == ["Taratura"] and base[0].dati["rose"]["difetto"][0] == "avaro"
        veterano = next(p for p in cat.preset if p.nome == "Veterano")
        assert veterano.dati["gruppi"] == {"Abilità": None} and veterano.aspetto == "Addestramento"
        forgia = cat.ruoli["fabbro"].dati["mestiere"]
        v = db.get(Voce, forgia["abilita_id"])
        assert (v.tipo, v.sottotipo, v.nome) == ("abilita", "skill", "Forgia")
        # le regole `png_…` hanno i valori di oggi, nella forma che il motore conosceva
        y = D.catalogo().regole.dati
        assert {k: cat.regole.dati[k] for k in ("primo_contatto", "affinita", "conta", "profilo", "addestramento")} == \
            {k: y[k] for k in ("primo_contatto", "affinita", "conta", "profilo", "addestramento")}
        assert regole.valore(db, "png_tetto_atteggiamento") == 50
        # il mondo: Mysteria e la zona di Alba Chiara hanno l'ambito per id
        righe = db.execute(select(PresetAmbito.regno_id, PresetAmbito.possedimento_id)
                           .where(PresetAmbito.voce_id.is_(None))).all()
        assert sum(1 for r, _ in righe if r) == 11 and sum(1 for _, p in righe if p) == 1


def test_le_prove_di_oggi_passano_sul_database(client):
    with SessionLocal() as db:
        r = K.controlla(cat=preset.per_motore(db))
    assert r["errori"] == []
    assert r["prove"] and r["prove_ok"], [p for p in r["prove"] if not p["ok"]]


def test_il_database_compone_come_i_file(client):
    """P-3: la composizione dal database è quella dei file YAML (finché ci sono), su una griglia di casi."""
    with SessionLocal() as db:
        cy, cd = D.catalogo(regni.per_generatore(db)), preset.per_motore(db)
    luoghi = [{"zona": "alba-chiara"}] + [{"regno": r, "insediamento": i} for r in ("valeria", "mysteria", "valheim")
                                          for i in ("villaggio", "citta", "metropoli")]
    n = 0
    for ru, et, ra in itertools.product(cy.ruoli, cy.eta, ("umano", "nano", "elfo", "goblin")):
        for lu in luoghi:
            for rit in (None, ["livello 61"]):
                try:
                    a = _vista(componi(ru, et, ra, lu, rit, cy))
                except ErroreStrato as e:
                    a = str(e)
                try:
                    b = _vista(componi(ru, et, ra, lu, rit, cd))
                except ErroreStrato as e:
                    b = str(e)
                assert a == b, (ru, et, ra, lu, rit)
                n += 1
        for seme in (3, 42):
            a = G.nuovo(ru, et, ra, {"zona": "alba-chiara"}, None, seme, None, None, cy)["scheda"]
            b = G.nuovo(ru, et, ra, {"zona": "alba-chiara"}, None, seme, None, None, cd)["scheda"]
            assert (a and _scheda(a)) == (b and _scheda(b)), (ru, et, ra, seme)
    assert n > 1000


def test_export_e_import_del_catalogo(client):
    with SessionLocal() as db:
        f = catalogo_json.esporta(db)
        fabbro = next(v for v in f["voci"] if v["tipo"] == "preset" and v["nome"] == "Fabbro")
        assert fabbro["dati"]["eredita_id"]["nome"] == "Cittadino"
        assert any(r["voce_id"]["nome"] == "Forgia" and r["grado_min"] == 6 for r in fabbro["righe"]["preset_pezzo"])
        mysteria = next(v for v in f["voci"] if v["tipo"] == "preset" and v["nome"] == "Mysteria")
        assert "preset_ambito" not in (mysteria.get("righe") or {})  # il regno è un dato del mondo: non viaggia
        prova = catalogo_json.importa(db, f, applica=False)
        assert not prova.get("errori"), prova.get("errori")
        # un preset nuovo dal file: nasce con i suoi pezzi e il suo ambito, per id
        nuovo = {**fabbro, "nome": "Fabbro di prova", "id": None}
        del nuovo["id"]
        out = catalogo_json.importa(db, {**f, "voci": [nuovo]}, applica=True)
        assert out.get("applicato"), out
        db.commit()
        pid = db.scalar(select(Voce.id).where(Voce.tipo == "preset", Voce.nome == "Fabbro di prova"))
        assert db.get(Preset, pid).eredita_id == db.scalar(select(Voce.id).where(Voce.tipo == "preset",
                                                                                 Voce.nome == "Cittadino"))
        assert db.scalar(select(func.count()).select_from(PresetPezzo).where(PresetPezzo.preset_id == pid)) == \
            len(fabbro["righe"]["preset_pezzo"])
        assert "fabbro_di_prova" in preset.per_motore(db).ruoli


def test_il_png_nato_riceve_per_id(client, master):
    out = _ok(client.post("/api/png/nuovo", json={"ruolo": "fabbro", "razza": "nano", "zona": "alba-chiara",
                                                   "seme": 5, "salva": True}, headers=master))
    nid = out["npc"]["id"]
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        assert "per_id" not in n.scheda
        nomi = [db.get(Voce, p).nome for p in
                db.scalars(select(NpcPreset.preset_id).where(NpcPreset.npc_id == nid).order_by(NpcPreset.ordine))]
        assert nomi[0] == "Taratura" and {"Cittadino", "Fabbro", "Nano", "Fabbro · variante nano", "Alba Chiara",
                                          "Adulto"} <= set(nomi)
        assert db.get(Voce, n.razza_id).nome == "Nano"
        spunti = {e: db.get(Voce, s).nome for e, s in db.execute(
            select(NpcSpunto.elenco, NpcSpunto.spunto_id).where(NpcSpunto.npc_id == nid))}
        assert spunti["difetto"] == n.scheda["difetto"] and spunti["vuole"] == n.scheda["vuole"]
        forgia = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.nome == "Forgia"))
        ab = db.scalar(select(PgAbilita).where(PgAbilita.npc_id == nid, PgAbilita.abilita_id == forgia))
        assert ab is not None and ab.grado == ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"].index(
            n.scheda["mestiere"]["grado"]) + 1
        assert preset.del_png(db, nid)["preset"][0]["nome"] == "Taratura"


def test_in_blocco_per_id(client, master):
    voc = _ok(client.get("/api/png/in-blocco/vocabolario", headers=master))
    ruolo = next(x["ruolo_id"] for x in voc["strati_id"]["ruoli"] if x["chiave"] == "guardia")
    eta = next(x["eta_id"] for x in voc["strati_id"]["eta"] if x["chiave"] == "anziano")
    razza = next(x["razza_id"] for x in voc["strati_id"]["razze"] if x["chiave"] == "elfo")
    pos = next(p for p in voc["possedimenti"] if p["nome"] == "Alba Chiara")
    out = _ok(client.post("/api/png/in-blocco", json={"png": [
        {"rif": "vecchia", "ruolo_id": ruolo, "eta_id": eta, "razza_id": razza, "possedimento_id": pos["possedimento_id"],
         "seme": 9}]}, headers=master))
    nid = out["png"][0]["id"]
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        assert (n.scheda["ruolo"], n.scheda["eta"]["fase"], n.razza_id) == ("guardia", "anziano", razza)
        assert n.scheda["luogo"] == "valeria/alba-chiara" and n.possedimento_id == pos["possedimento_id"]
        assert db.scalar(select(func.count()).select_from(NpcPreset).where(NpcPreset.npc_id == nid)) >= 4
    r = client.post("/api/png/in-blocco", json={"png": [{"rif": "x", "ruolo_id": 999999}]}, headers=master)
    assert r.status_code == 422 and "ruolo_id" in r.text


def test_revisione_0126_avanti_e_indietro(client, master):
    with SessionLocal() as db:
        n_preset = db.scalar(select(func.count()).select_from(Preset))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0125")
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0125"
    assert verifica(engine) == []
    with SessionLocal() as db:  # un DB con utenti: la revisione semina i preset, gli spunti e le regole
        assert db.scalar(select(func.count()).select_from(Preset)) == n_preset
        assert db.scalar(select(func.count()).select_from(PresetAmbito).where(PresetAmbito.regno_id.is_not(None))) == 11
        r = K.controlla(cat=preset.per_motore(db))
    assert r["errori"] == [] and r["prove_ok"]
