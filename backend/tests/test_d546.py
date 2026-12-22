"""D546: un mostro ha le abilità e gli status che il suo modello (la specie) concede, come ogni fonte (D113, D346,
D400): valgono per ogni suo esemplare, anche per un nemico in uno scontro, senza che il Master li metta a mano."""
from app import creature
from app import portatore_motore as PM
from app import status as ST
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Creatura
from test_d344_d350 import specie
from test_d81 import nuovo_status
from test_passo7b import nuova


def test_d546_il_nemico_entra_in_scontro_con_abilita_e_status_della_specie(client, master):
    soffio = nuova(client, master, "attiva", "Soffio di cenere",
                   mech=M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="attiva", mp=0, tiro_colpire=False))
    pelle = nuovo_status(client, master, "Pelle di brace")["id"]
    sid = specie(client, master, "Fiamma minore", concessioni=[
        {"oggetto_id": soffio, "vincolata": True},
        {"oggetto_id": pelle, "vincolata": True},
    ])
    with SessionLocal() as db:
        e = creature.nuovo_esemplare(db, db.get(Creatura, sid), nome="Fiamma A", livello=3)
        cb, _car = PM.carica(db, e, cid="n1", lato="nemici", tab=ST.per_scontro(db))
        assert soffio in [a.get("abilita_id") for a in cb["abilita"]]
        assert pelle in [s.get("status_id") for s in cb["status"]]
        db.rollback()


def test_d546_la_forgia_mostra_che_cosa_concede_la_specie(client, master):
    soffio = nuova(client, master, "attiva", "Soffio di brace",
                   mech=M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="attiva", mp=0, tiro_colpire=False))
    sid = specie(client, master, "Fiamma maggiore", concessioni=[{"oggetto_id": soffio, "vincolata": True}])
    r = client.get("/api/forge/meta", headers=master)
    assert r.status_code == 200, r.text
    [s] = [x for x in r.json()["bestiario"] if x["id"] == sid]
    assert s["concede"] == [{"oggetto_id": soffio, "nome": "Soffio di brace", "tipo": "abilita"}]
