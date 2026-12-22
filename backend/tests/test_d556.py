"""D556: un PNG ha risorse correnti anche fuori dallo scontro: un colpo lo ferisce, una cura lo rimette in piedi, e il
valore resta fino al prossimo gesto."""
from app.mech_templates import E as EFF, F, M
from test_gesto import _png_a_mano, chiave, gesto

COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=50)), tipo="skill", mp=0, tiro_colpire=False)
CURA = M(EFF("cura", F("fissa", min=30), bers={"lato": "alleato"}), tipo="skill", mp=0, tiro_colpire=False)


def _vita(client, master, nid) -> tuple[float, float]:
    v = next(e for e in client.get("/api/gesto/entita", headers=master).json()["bersagli"]
             if e["tipo"] == "npc" and e["id"] == nid)
    return v["hp"], v["hp_max"]


def test_d556_fuori_dallo_scontro_il_png_si_ferisce_e_si_cura(client, master):
    nid = _png_a_mano(client, master, 40)
    pieno, mx = _vita(client, master, nid)
    assert pieno == mx > 0
    gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=chiave(client, master, 1, "Colpo secco", COLPO),
          bersagli=[{"tipo": "npc", "id": nid}], modo="applica")
    ferito, _ = _vita(client, master, nid)
    assert ferito < pieno
    gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=chiave(client, master, 1, "Mano lieve", CURA),
          bersagli=[{"tipo": "npc", "id": nid, "lato": "alleato"}], modo="applica")
    curato, _ = _vita(client, master, nid)
    assert ferito < curato <= mx
