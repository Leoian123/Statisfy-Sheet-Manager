"""D524: un vocabolario del motore, una fonte (tema T2 della mappa A001). Le copie che c'erano ora si ricavano da una
sola; dove due copie non erano d'accordo vale quella scelta in D524, e qui si prova."""
import json
from pathlib import Path

from conftest import dai_abilita

from app import abilita, calcolo, catalogo, engine, mech, models, rules, vocabolari
from app.mech_templates import E as EFF, M

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "tests" / "vocabolari.json"


def test_d524_the_frontend_test_copy_is_the_server_vocabulary():
    """La copia dei test del frontend (`frontend/tests/vocabolari.json`) è uguale ai vocabolari del server: se uno
    cambia, si rigenera (vedi il docstring di app/vocabolari.py)."""
    copia = json.loads(FIXTURE.read_text(encoding="utf-8"))
    statici = json.loads(json.dumps(vocabolari.statici()))
    assert {k: copia[k] for k in statici} == statici
    assert set(copia) == set(statici) | {"turno_secondi", "rarita_del_grado", "regole"}
    assert copia["regole"] == vocabolari.per_client()["regole"]  # D528: i valori del seme


def test_d524_rules_send_the_vocabularies_with_the_master_rules(client, master):
    v = client.get("/api/rules", headers=master).json()["vocabolari"]
    assert v["romani"] == rules.ROMAN and v["posizioni"] == rules.POSITIONS
    assert v["turno_secondi"] == 6  # la regola `turno_secondi` del seme (D461)
    assert len(v["rarita_del_grado"]) == 11 and v["rarita_del_grado"][0] == v["rarita_del_grado"][1]
    assert {u["chiave"]: u["secondi"] for u in v["unita_tempo"]}["anni"] == 360 * 86400  # D315


def test_d524_b1_a_push_keeps_a_position_that_is_not_a_distance(client, master):
    """B1: «Elevato» e «Coperto» non sono sull'asse della distanza. Prima una spinta li trattava come «Mischia» e li
    portava a «Media distanza»; ora restano. Una posizione sull'asse si sposta come prima."""
    spinta = M(EFF("sposta", modo="spingi"), tipo="skill", mp=0, tiro_colpire=False)
    k = dai_abilita(client, master, 1, "Spinta", spinta, grado=3)

    def spingi() -> str:
        r = client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": k["chiave"],
                                            "bersagli": [{"tipo": "pg", "id": 2, "lato": "nemico"}], "modo": "applica"},
                        headers=master)
        assert r.status_code == 200, r.text
        return client.get("/api/characters/2", headers=master).json()["combat"]["position"]

    r = client.patch("/api/characters/2", json={"combat": {"position": "Elevato"}}, headers=master)
    assert r.status_code == 200, r.text
    assert spingi() == "Elevato"
    client.patch("/api/characters/2", json={"combat": {"position": "Mischia"}}, headers=master)
    assert spingi() == "Media distanza"


def test_d524_one_source_per_vocabulary():
    assert rules.DISTANZE == rules.POSITIONS[:3]
    assert rules.STAT_SCONTRO[:-1] == mech.STAT_COMBATTIMENTO
    assert set(mech.STAT_DIFESE) <= set(mech.STAT_COMBATTIMENTO)
    assert set(calcolo.DERIVATE_DI_AZIONE) <= set(rules.STAT_SCONTRO)
    # i nomi delle regole dei valori di partenza (D461) sono quelli di prima
    assert engine._REGOLA_STAT["difesaMag"] == "motore_difesa_magica" and engine._REGOLA_STAT["iniziativa"] == "motore_iniziativa"
    assert engine.CAMPI_VISTA == tuple(c for c in models._CAMPI_VISIONE if c)
    assert calcolo.TIPI == models._TIPI_MODIFICATORE and calcolo.BERSAGLI == models._BERSAGLI_MODIFICATORE
    # i nomi dei tipi di voce coprono tutti i tipi, e il regno è un'organizzazione (D329)
    assert set(catalogo.NOMI_TIPI_VOCE) == set(models._TIPI_VOCE)
    assert catalogo.NOMI_TIPI_VOCE["regno"] == "Organizzazione"
    assert set(abilita.NOMI_TIPI) == set(abilita.NOMI_TIPI_PLURALE) == set(models._TIPI_ABILITA)


def test_d524_the_vision_checks_keep_their_text():
    """La scala della visione ha una fonte (models._GRADI_VISIONE); i CHECK del DB restano quelli di prima."""
    testi = {str(c.sqltext) for t in (models.Visione.__table__, models.AbilitaDato.__table__)
             for c in t.constraints if getattr(c, "sqltext", None) is not None}
    assert "grado >= 0 AND grado <= 4" in testi
    assert "grado_visione IS NULL OR grado_visione BETWEEN 0 AND 4" in testi
