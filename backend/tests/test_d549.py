"""D549: una razza o un oggetto dà una resistenza come ogni altro effetto. Dall'editor della fonte si scrive «Subisce
−20% da fisico»: nasce la passiva con il comportamento «resistenza» e il suo tipo (D121), la percentuale è l'intensità
della concessione (D112), e vale per chi detiene la fonte (D82, D548)."""
import random

from app import engine as E
from app import portatore_motore as PM
from app import status as ST
from app.db import SessionLocal
from app.models import Character


def _danno_fisico(pg_id: int) -> float:
    with SessionLocal() as db:
        tab = ST.per_scontro(db)
        b, _ = PM.carica(db, db.get(Character, pg_id), cid="b", lato="alleati", tab=tab)
        db.rollback()
    a = E.combatant("a", "A", "nemici", 1000)
    b["hp"] = b["hp_max"] = 100000
    s = E.new_state([a, b], status=tab)
    return E.deal(E.Ctx(s, None, random.Random(0)), s["combattenti"]["a"], s["combattenti"]["b"], 100, "fisico",
                  can_crit=False, dot=True)


def test_d549_una_razza_da_una_resistenza_e_vale_per_chi_e_di_quella_razza(client, master):
    r = client.post("/api/razze", json={"nome": "Figli della roccia"}, headers=master)
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert client.put("/api/razze/pg/1", json={"razza_id": rid}, headers=master).status_code == 200
    prima = _danno_fisico(1)
    r = client.patch(f"/api/razze/{rid}", json={"bonus": [{"vincolata": True,
                                                            "resistenza": {"tipi_danno": ["fisico"], "valore": 20}}]},
                     headers=master)
    assert r.status_code == 200, r.text
    [c] = [x for x in next(z for z in r.json()["razze"] if z["id"] == rid)["concessioni"]]
    assert c["vincolata"] and c["parametri"] == {"valore": 20.0}
    assert c["oggetto"] == "Figli della roccia: resistenza 20% a fisico"  # il nome dice che cosa fa
    assert abs(_danno_fisico(1) - prima * 0.8) < 0.01
    # una resistenza senza tipo o fuori misura non si salva, e non lascia una passiva a metà
    for res in ({"tipi_danno": [], "valore": 20}, {"tipi_danno": ["fisico"], "valore": 0},
                {"tipi_danno": ["fisico"], "valore": 150}):
        assert client.patch(f"/api/razze/{rid}", json={"bonus": [{"resistenza": res}]}, headers=master).status_code == 422
    assert client.patch(f"/api/razze/{rid}", json={"bonus": [{}]}, headers=master).status_code == 422


def test_d549_un_oggetto_indossato_da_una_resistenza(client, master):
    r = client.post("/api/catalogo/oggetti", json={"nome": "Amuleto di brace"}, headers=master)
    assert r.status_code == 201, r.text
    oid = r.json()["id"]
    r = client.patch(f"/api/catalogo/oggetti/{oid}/comportamenti",
                     json={"bonus": [{"resistenza": {"tipi_danno": ["fisico"], "valore": 30}}]}, headers=master)
    assert r.status_code == 200, r.text
    o = next(x for x in r.json()["oggetti"] if x["id"] == oid)
    [c] = o["concessioni"]
    assert c["parametri"] == {"valore": 30.0}


def test_d549_una_skill_della_forgia_puo_costare_pf(client, master):
    """Il costo di una skill attiva è in una risorsa qualsiasi del catalogo, PF compresi: la Forgia la propone dal
    vocabolario del server (`mech.resources`), non da un elenco fisso."""
    from app.mech_templates import E as EFF, F, M
    from test_forge import SKILL, save
    risorse = client.get("/api/forge/meta", headers=master).json()["mech"]["resources"]
    assert "HP" in risorse and "MP" in risorse and "SP" in risorse
    mech = M(EFF("cura", F("fissa", min=30)), tipo="skill", tiro_colpire=False)
    mech.pop("costi", None)
    r = save(client, master, "skills", {**SKILL, "name": "Cura di sangue", "res": "HP", "cost": 10, "mech": mech})
    assert r.status_code == 201, r.text
    a = next(x for x in client.get("/api/abilita", headers=master).json()["abilita"] if x["nome"] == "Cura di sangue")
    from sqlalchemy import select
    from app.models import Risorsa
    with SessionLocal() as db:  # la meccanica indica la risorsa per id (D368): è quella con il codice HP
        hp = db.scalar(select(Risorsa.voce_id).where(Risorsa.codice == "HP"))
    assert {"risorsa": f"voce:{hp}", "valore": 10, "per": "lancio"} in \
        [{k: c[k] for k in ("risorsa", "valore", "per")} for c in a["mech"]["costi"]]
