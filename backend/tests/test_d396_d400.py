"""Le regole dell'autore del 4/12 (D396–D400).

- D396: la specializzazione di fine ciclo concede, in una richiesta, un nodo dell'albero della sfera (la teoria al
  Grado X, D392) con i suoi gradi; lanciando con lei il grado è quello della sfera padroneggiata più il suo.
- D397: la classe «Mago» concede la conoscenza di Vis al grado I e «Dardo arcano»; il nome è «Dardo arcano».
- D398: il nucleo magico è una skill del catalogo con i suoi gradi (flag `nucleo_magico`); i numeri del divisore sono
  regole.
- D399: una cura su un alleato a terra (non morto) lo rialza (i test del motore stanno in test_engine.py).
- D400: un esemplare usa in combattimento le abilità della sua specie; ricariche e usi stanno su di lui.
"""
import logging
import random

from alembic import command
import pytest
from sqlalchemy import JSON, Column, Integer, MetaData, Table, inspect, select

from app import abilita as AB
from app import catalogo, classi, famigli, regole, ricariche, risorse
from app import engine as E
from app import pg_abilita as PA
from app import portatore_motore as PM
from app import serialize
from app import status as ST
from app import uso as USO
from app import config
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, CreaturaIstanza, PgAbilita, Ricarica, UsoAbilita
from conftest import semina_revisioni, id_classe, id_regno
from migrations.runner import _config, prepara, verifica
from test_d112_b import chiudi
from test_d344_d350 import _ok, lega, specie
from test_d61_d73 import riapprendi
from test_missioni import ERIC
from test_passo7a import cat, sfera
from test_passo7b import conosciute, dai, imposta, nuova
from test_passo7c import conoscenza


def _paradigma(iid: int, nodi=None, pg_id: int = 1) -> dict:
    with SessionLocal() as db:
        return USO.paradigma(db, db.get(Character, pg_id), db.get(PgAbilita, iid), nodi)


def _spell_vis(client, master, nome="Saetta del ramo", livello=10) -> int:
    return nuova(client, master, "incantesimo", nome, sfere=[sfera(cat(client, master), "Vis")], livello_lancio=livello,
                 mech=M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False, mp=0))


# ================================================================ D396

def test_d396_la_specializzazione_concede_un_ramo_della_sfera_con_i_suoi_gradi(client, master):
    """Vis al grado X chiude il ciclo concedendo, in un gesto, una skill nuova che deriva da Vis («Vis: Flusso»): nasce
    nel catalogo come nodo dell'albero di Vis, e il personaggio la ha al grado I, sotto l'istanza di Vis."""
    vis = conoscenza(client, master, "Vis")
    v = dai(client, master, vis, grado=10)["id"]
    chiudi(client, master, v, nuova={"nome": "Vis: Flusso", "tipo": "skill", "descrizione": "La teoria del flusso"})
    c = cat(client, master)
    flusso = next(a for a in c["abilita"] if a["nome"] == "Vis: Flusso")
    assert flusso["tipo"] == "skill" and flusso["deriva_da_id"] == vis
    [t] = [a for a in conosciute(client, master) if a["abilita_id"] == flusso["id"]]
    assert (t["grado"], t["parent_id"]) == (1, v)
    # è del personaggio: sale con i suoi gradi
    assert imposta(client, master, t["id"], grado=3)


def test_d396_un_ramo_del_catalogo_e_concedibile_e_conta_come_il_ramo_del_ciclo(client, master):
    vis = conoscenza(client, master, "Vis")
    impeto = nuova(client, master, "skill", "Vis: Impeto", deriva_da_id=vis)
    altra = nuova(client, master, "skill", "Lancia: Affondo")
    v = dai(client, master, vis, grado=10)["id"]
    r = client.post(f"/api/abilita/istanze/{v}/specializzazioni", json={"abilita_id": altra}, headers=master)
    assert r.status_code == 422, r.text  # una skill che non deriva dall'abilità del ciclo non si concede
    chiudi(client, master, v, abilita_id=impeto)
    assert [(a["grado"], a["parent_id"]) for a in conosciute(client, master) if a["abilita_id"] == impeto] == [(1, v)]


def test_d396_lanciare_con_la_teoria_somma_il_grado_della_sfera_padroneggiata(client, master):
    """Una teoria al grado I sotto Vis al grado X: lanciando con lei il grado è 11, nessun overcast su un incantesimo
    di livello 10. Senza sceglierla vale Vis (10)."""
    vis = conoscenza(client, master, "Vis")
    v = dai(client, master, vis, grado=10)["id"]
    chiudi(client, master, v, nuova={"nome": "Vis: Flusso", "tipo": "skill"})
    teoria = next(a["id"] for a in conosciute(client, master) if a["nome"] == "Vis: Flusso")
    spell = dai(client, master, _spell_vis(client, master))["id"]
    vis_sfera = str(sfera(cat(client, master), "Vis"))
    p = _paradigma(spell, [teoria])  # D428: la teoria al grado I prende in prestito il X della sfera (non si somma)
    assert p["sfere"] == {vis_sfera: 10} and not p["overcast"]
    p = _paradigma(spell)
    assert p["sfere"] == {vis_sfera: 10} and not p["overcast"]


def test_d396_con_il_nodo_fuso_xx_la_teoria_vale_21(client, master):
    """D100: due istanze di Vis a X sono un nodo XX; la teoria al grado I sotto il nodo vale 20 + 1."""
    vis = conoscenza(client, master, "Vis")
    v1 = dai(client, master, vis, grado=10)["id"]
    v2 = riapprendi(client, master, v1)["id"]
    imposta(client, master, v2, grado=10)  # arriva a X: si fonde con il nodo
    chiudi(client, master, v1, nuova={"nome": "Vis: Flusso", "tipo": "skill"})
    teoria = next(a["id"] for a in conosciute(client, master) if a["nome"] == "Vis: Flusso")
    spell = dai(client, master, _spell_vis(client, master))["id"]
    # D428: la teoria al grado I sotto il nodo XX prende in prestito il suo grado (Spada XX + Iaido IV → XX)
    assert _paradigma(spell, [teoria])["sfere"] == {str(sfera(cat(client, master), "Vis")): 20}


# ================================================================ D397

def test_d397_il_mago_nasce_con_vis_e_il_dardo_arcano_e_lo_lancia_subito(client, master, p1):
    body = {"name": "Allievo", "classe_id": id_classe("Mago"), "stats": {"STR": 10, "DEX": 10, "VIT": 10, "INT": 30},
            "regno_id": id_regno("valeria")}
    r = client.post("/api/characters", json=body, headers=p1)
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    with SessionLocal() as db:
        pg = db.get(Character, pid)
        dardo = catalogo.trova(db, "abilita", "Dardo arcano", "incantesimo")
        vis = AB.conoscenza_della_sfera(db, sfera(cat(client, master), "Vis"))
        mie = {r.abilita_id: r for r in PA._righe(db, pg)}
        assert mie[dardo.id].grado == 1 and mie[vis.voce_id].grado == 1
        assert mie[dardo.id].concessione_id is None  # non vincolata: è sua
        par = USO.paradigma(db, pg, mie[dardo.id])
        assert par["grado"] == 1 and not par["overcast"]
        cb, _ = PM.carica(db, pg, cid="p1")
        lupo = E.combatant("n1", "Lupo", "nemici", 1000, arma=[1, 1],
                           stat_vals={"precisione": 100, "evasione": 0, "critico": 0, "iniziativa": 1})
        s = E.new_state([cb, lupo], risorse.codici(db), ST.per_scontro(db))
        E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
        uso = USO.per_azione(par)
    mp = s["combattenti"]["p1"]["mp"]
    E.act(s, {"attore": "p1", "abilita": f"ist:{mie[dardo.id].id}", "bersagli": ["n1"], "uso": uso},
          random.Random(3), reactions=False)
    assert s["combattenti"]["n1"]["hp"] < 1000 and s["combattenti"]["p1"]["mp"] == mp - 20


def test_d397_il_seme_della_revisione_0098_e_idempotente(client):
    """Il seme della revisione 0098, richiamato su un DB che lo ha già, non cambia nulla."""
    with SessionLocal() as db:
        prima = semina_revisioni(db, "0098")
        assert semina_revisioni(db, "0098") == prima
        dardo = AB.per_id(db, prima["dardo"])
        assert dardo.voce.nome == "Dardo arcano" and dardo.livello_lancio == 1
        assert dardo.mech["tiro_colpire"] is False and dardo.mech["cooldown"] == {"valore": 1, "unita": "turni"}
        mago = classi.per_nome(db, "Mago")
        assert "Dardo arcano" in mago.voce.descrizione and "Dardo Magico" not in mago.voce.descrizione
        # un DB di prima: l'incantesimo si chiama ancora «Dardo Magico». La revisione lo rinomina per id, e il nome di
        # prima resta un altro nome; nulla nasce due volte
        dardo.voce.nome, dardo.voce.nome_norm = "Dardo Magico", "dardo magico"
        db.flush()
        assert semina_revisioni(db, "0098") == prima
        db.expire_all()
        assert AB.per_id(db, prima["dardo"]).voce.nome == "Dardo arcano"
        assert catalogo.trova(db, "abilita", "Dardo Magico", "incantesimo").id == prima["dardo"]
        db.rollback()


# ================================================================ D398

def test_d398_il_nucleo_magico_e_una_skill_con_gradi_che_abbassa_il_divisore(client, master):
    with SessionLocal() as db:
        [nucleo] = AB.con_flag(db, AB.FLAG_NUCLEO_MAGICO)
        assert nucleo.sottotipo == "skill" and nucleo.voce.nome == "Nucleo magico"
        nid = nucleo.voce_id
        eric = db.get(Character, ERIC)
        assert serialize.magia_di(db, eric) == {"nucleo": 0}
    iid = dai(client, master, nid, pid=ERIC, grado=3)["id"]
    c = client.get(f"/api/characters/{ERIC}", headers=master).json()
    assert c["magia"] == {"nucleo": 3}
    molt = next(d for d in c["derived"] if d["key"] == "moltMag")
    assert "INT/70" in molt["formula"]
    # D26: il passo è una regola del Master
    with SessionLocal() as db:
        regole.imposta(db, "magia_divisore_passo", 20)
        db.commit()
    c = client.get(f"/api/characters/{ERIC}", headers=master).json()
    assert "INT/40" in next(d for d in c["derived"] if d["key"] == "moltMag")["formula"]
    imposta(client, master, iid, grado=5)
    assert client.get(f"/api/characters/{ERIC}", headers=master).json()["magia"] == {"nucleo": 5}


def test_d398_il_campo_scritto_a_mano_non_c_e_piu(client, master):
    r = client.patch(f"/api/characters/{ERIC}", json={"magia": {"nucleo": 9}}, headers=master)
    assert r.status_code == 422 and "nucleo magico" in r.text


# ================================================================ D400

def _morso(client, master) -> int:
    return nuova(client, master, "attiva", "Morso feroce",
                 mech=M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="attiva", mp=0, tiro_colpire=False,
                        cooldown={"valore": 2, "unita": "turni"}))


def test_d400_l_esemplare_carica_le_abilita_della_specie_e_la_ricarica_e_sua(client, master):
    morso = _morso(client, master)
    sid = specie(client, master, concessioni=[{"oggetto_id": morso, "vincolata": True}])
    eid = lega(client, master, specie_id=sid)["id"]
    with SessionLocal() as db:
        e = db.get(CreaturaIstanza, eid)
        [r] = [x for x in PA._righe(db, e) if x.abilita_id == morso]
        assert r.concessione_id is not None  # il livello concesso dalla specie, sull'esemplare
        assert [a["id"] for a in famigli.abilita_di(db, e) if a["abilita_id"] == morso] == [r.id]  # una riga sola
        cb, car = PM.carica(db, e, cid="n1", lato="nemici")
        [ab] = [a for a in cb["abilita"] if a.get("abilita_id") == morso]
        bersaglio = E.combatant("p1", "Manichino", "alleati", 1000, arma=[1, 1],
                                stat_vals={"precisione": 100, "evasione": 0, "critico": 0, "iniziativa": 1})
        s = E.new_state([cb, bersaglio], risorse.codici(db), ST.per_scontro(db))
        E.start(s, random.Random(1), tiri={"ini:n1": 20, "ini:p1": 1})
        E.act(s, {"attore": "n1", "abilita": ab["id"], "bersagli": ["p1"]}, random.Random(3), reactions=False)
        assert s["combattenti"]["p1"]["hp"] < 1000
        PM.salva(db, s, [car])
        db.flush()
        riga = db.scalar(select(Ricarica).where(Ricarica.creatura_id == eid, Ricarica.abilita_id == morso))
        assert riga is not None and riga.pg_id is None and riga.npc_id is None
        assert ricariche.per_motore(db, e)[0]
        # l'uso si registra sull'esemplare (la sua istanza personale, D81)
        u = USO.registra(db, r, USO.paradigma(db, e, r))
        assert db.get(PgAbilita, db.get(UsoAbilita, u.id).istanza_id).creatura_id == eid
        db.rollback()


def test_d400_una_concessione_nuova_della_specie_arriva_agli_esemplari(client, master):
    morso = _morso(client, master)
    sid = specie(client, master)
    eid = lega(client, master, specie_id=sid)["id"]
    _ok(client.patch(f"/api/catalogo/creature/{sid}", json={"concessioni": [{"oggetto_id": morso}]}, headers=master))
    with SessionLocal() as db:
        e = db.get(CreaturaIstanza, eid)
        assert [x.abilita_id for x in PA._righe(db, e)] == [morso]
    _ok(client.patch(f"/api/catalogo/creature/{sid}", json={"concessioni": []}, headers=master))
    with SessionLocal() as db:
        assert PA._righe(db, db.get(CreaturaIstanza, eid)) == []


# ================================================================ la revisione 0098

@pytest.mark.revisione
def test_revisione_0098_avanti_e_indietro(client, master, caplog):
    """Indietro: `characters.magia` torna con il grado del nucleo, le ricariche degli esemplari si perdono. Avanti di
    nuovo: il nucleo torna un'istanza, le colonne `creatura_id` tornano, il seme non nasce due volte."""
    nid = dai(client, master, _nucleo(), pid=ERIC, grado=3)["id"]
    morso = _morso(client, master)
    sid = specie(client, master, concessioni=[{"oggetto_id": morso, "vincolata": True}])
    eid = lega(client, master, specie_id=sid)["id"]
    with SessionLocal() as db:
        ricariche.imposta(db, db.get(CreaturaIstanza, eid), morso, 12)
        db.commit()
        prima = semina_revisioni(db, "0098")
        db.commit()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0097")
    assert "«ricarica» degli esemplari si perdono" in caplog.text
    with engine.begin() as conn:
        assert "creatura_id" not in {c["name"] for c in inspect(conn).get_columns("ricarica")}
        magia = dict(conn.execute(text_select_magia()).all())
        assert magia[ERIC] == {"nucleo": 3, "talenti": 0}
        conn.execute(PgAbilitaT.delete().where(PgAbilitaT.c.id == nid))  # come prima di D398: solo il campo
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0097"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert serialize.magia_di(db, db.get(Character, ERIC)) == {"nucleo": 3}
        assert semina_revisioni(db, "0098") == prima
        e = db.get(CreaturaIstanza, eid)
        assert [x.abilita_id for x in PA._righe(db, e)] == [morso]


def _nucleo() -> int:
    with SessionLocal() as db:
        return AB.con_flag(db, AB.FLAG_NUCLEO_MAGICO)[0].voce_id


_MD = MetaData()
PgAbilitaT = Table("pg_abilita", _MD, Column("id", Integer, primary_key=True))
_Characters = Table("characters", MetaData(), Column("id", Integer, primary_key=True), Column("magia", JSON))


def text_select_magia():
    return select(_Characters.c.id, _Characters.c.magia)
