"""D587, D588, D593: un ricordo è ciò che un PG o un PNG ha visto, com'era (app/ricordi.py), e il passato resta come lo si
è visto: il registro di uno scontro e la cronaca non cambiano quando si impara qualcosa dopo (app/viste.py)."""
from datetime import timedelta

import pytest
from conftest import dai_abilita, login, tipo_legame
from sqlalchemy import select

from app import quando, visione
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Npc, PngAlias, Ricordo, Scontro, UsoAbilita

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
KELVIN, ERIC, CORAX = 1, 2, 3
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=5)), tipo="skill", mp=0, tiro_colpire=False)


@pytest.fixture
def oste() -> int:
    from app import risorse
    with SessionLocal() as db:
        n = Npc(name="Merrow", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=100)
        db.commit()
        return n.id


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _vede(client, master, dato: dict, grado: int, campo: str = "", chi=("pg", KELVIN)) -> dict:
    return _ok(client.put("/api/visione", headers=master, json={
        "osservatore": {"tipo": chi[0], "id": chi[1]}, "dato": dato, "campo": campo, "grado": grado}))


def _png(i: int) -> dict:
    return {"tipo": "npc", "id": i}


def _ricordi(client, h, chi: int, tipo="pg", **su) -> list[dict]:
    return _ok(client.get("/api/ricordi", headers=h, params={"tipo": tipo, "id": chi, **su}))


def _campo(righe: list[dict], campo: str) -> list[str]:
    return [r["testo"] for r in righe if r["campo"] == campo]


def _scontro(client, master, npc: int, pg=(KELVIN, ERIC)) -> dict:
    return _ok(client.post("/api/scontri", headers=master, json={
        "pg_ids": list(pg), "png": [{"id": npc, "lato": "nemici"}]}))


def _post(client, h, s: dict, cosa: str, **altro) -> dict:
    return _ok(client.post(f"/api/scontri/{s['id']}/{cosa}", headers=h, json={"version": s["version"], **altro}))


def _attivo(client, h) -> dict:
    return _ok(client.get("/api/scontri/attivo", headers=h))["scontro"]


def _righe(b: dict) -> list[str]:
    return [r["t"] for r in b["state"]["registro"]]


def _alias(npc: int, nome: str) -> int:
    with SessionLocal() as db:
        a = PngAlias(npc_id=npc, nome=nome)
        db.add(a)
        db.commit()
        return a.id


def _hp(npc: int, hp: int) -> None:
    from app import risorse, serialize
    with SessionLocal() as db:
        n = db.get(Npc, npc)
        risorse.scrivi(n, {"hp": hp}, serialize.bearer_input(n))
        db.commit()


def test_d587_lo_scontro_lascia_i_ricordi_alla_fine_al_grado_di_ognuno(client, master, oste):
    s = _scontro(client, master, oste)
    _vede(client, master, _png(oste), visione.ESATTO, "vita")  # il Master mostra la vita a Kelvin
    p1 = login(client, "giocatore1")
    prima = _ricordi(client, p1, KELVIN, su_tipo="npc", su_id=oste)
    assert {r["fonte"] for r in prima} == {"master"} and _campo(prima, "vita") == ["100 su 100 HP"]
    _hp(oste, 30)
    _post(client, master, s, "chiudi")
    k = _ricordi(client, p1, KELVIN, su_tipo="npc", su_id=oste)
    assert _campo(k, "vita") == ["30 su 100 HP", "100 su 100 HP"]  # la storia, non solo l'ultimo
    e = _ricordi(client, master, ERIC, su_tipo="npc", su_id=oste)
    assert len(_campo(e, "vita")) == 1 and "su" not in _campo(e, "vita")[0]  # a parole
    assert {r["fonte"] for r in e} == {"scontro"} and e[0]["scontro"] == "Scontro"
    # anche il PNG ricorda chi ha combattuto (D593): un promemoria per il Master
    assert {r["su"]["id"] for r in _ricordi(client, master, oste, "npc")} == {KELVIN, ERIC}


def test_d587_il_ricordo_non_si_aggiorna_e_rivisto_uguale_resta_una_riga(client, master, oste):
    s = _scontro(client, master, oste, (KELVIN,))
    _post(client, master, s, "chiudi")
    p1 = login(client, "giocatore1")
    uno = _ricordi(client, p1, KELVIN, su_tipo="npc", su_id=oste)
    _hp(oste, 1)
    assert _ricordi(client, p1, KELVIN, su_tipo="npc", su_id=oste) == uno  # il mondo cambia, il ricordo no
    _hp(oste, 100)
    from app import tempo
    with SessionLocal() as db:
        tempo.avanza_orologio(db, 3600)
        db.commit()
    s = _scontro(client, master, oste, (KELVIN,))
    _post(client, master, s, "chiudi")
    due = _ricordi(client, p1, KELVIN, su_tipo="npc", su_id=oste)
    assert [r["id"] for r in due] == [r["id"] for r in uno]
    assert all(b["vista_fino"] >= a["vista_fino"] and b["ora"] == a["ora"] for a, b in zip(uno, due))


def test_d588_il_nome_rivelato_dopo_non_cambia_le_righe_di_prima(client, master, oste):
    """«????» resta «????» nelle righe di allora; i combattenti, che sono il presente, hanno il nome di adesso."""
    _vede(client, master, _png(oste), visione.ESISTE)
    alias = _alias(oste, "Diapason")
    s = _scontro(client, master, oste, (KELVIN,))
    nemico = next(k for k, c in s["state"]["combattenti"].items() if c["lato"] == "nemici")
    p1 = login(client, "giocatore1")
    prima = _righe(_attivo(client, p1))
    _vede(client, master, {"tipo": "alias", "id": alias}, visione.ESATTO)
    b = _attivo(client, p1)
    assert b["state"]["combattenti"][nemico]["nome"].startswith("Diapason")
    assert _righe(b) == prima and not any("Diapason" in t for t in prima)
    s = _post(client, master, s, f"combattenti/{nemico}/esce")  # una riga nuova nomina il PNG
    dopo = _righe(_attivo(client, p1))
    assert dopo[:len(prima)] == prima and any("Diapason" in t for t in dopo[len(prima):])
    assert any("Merrow" in r for r in _righe(_attivo(client, master)))  # il Master com'è


def test_d588_annulla_porta_via_anche_la_vista_e_i_ricordi_di_chi_era_uscito(client, master, oste):
    s = _scontro(client, master, oste, (KELVIN, ERIC))
    nemico = next(k for k, c in s["state"]["combattenti"].items() if c["lato"] == "nemici")
    s = _post(client, master, s, f"combattenti/{nemico}/esce")
    with SessionLocal() as db:
        assert db.get(Scontro, s["id"]).state["ricordi"] and not db.scalars(select(Ricordo)).all()
    s = _post(client, master, s, "annulla")
    with SessionLocal() as db:
        st = db.get(Scontro, s["id"]).state
        assert "ricordi" not in st and all("vt" in r for r in st["registro"])
    _hp(oste, 30)
    _post(client, master, s, "chiudi")
    assert len(_campo(_ricordi(client, master, oste, "npc"), "")) == 2


def test_d587_chi_esce_si_ricorda_com_era_all_uscita(client, master, oste):
    _vede(client, master, _png(oste), visione.ESATTO, "vita")
    with SessionLocal() as db:
        db.query(Ricordo).delete()
        db.commit()
    s = _scontro(client, master, oste, (KELVIN,))
    nemico = next(k for k, c in s["state"]["combattenti"].items() if c["lato"] == "nemici")
    s = _post(client, master, s, f"combattenti/{nemico}/esce")
    _hp(oste, 7)
    _post(client, master, s, "chiudi")
    assert _campo(_ricordi(client, master, KELVIN, su_tipo="npc", su_id=oste), "vita") == ["100 su 100 HP"]


def test_d587_lo_stato_non_esce_verso_il_client(client, master, oste):
    s = _scontro(client, master, oste)
    for h in (master, login(client, "giocatore1")):
        b = _attivo(client, h)
        assert not {"viste", "ricordi"} & set(b["state"]) and not any("vt" in r for r in b["state"]["registro"])
    assert s["id"]


def test_d588_la_cronaca_tiene_il_nome_di_allora(client, master, oste):
    suo = dai_abilita(client, master, KELVIN, "Colpo", COLPO, grado=3, portatore="pg")["chiave"]
    gesto = {"chi": {"tipo": "pg", "id": KELVIN}, "abilita": suo, "bersagli": [_png(oste)]}
    _ok(client.post("/api/gesto", headers=master, json={**gesto, "modo": "applica"}))
    with SessionLocal() as db:  # un'ora fa: le ore vere si contano al secondo
        for r in [*db.scalars(select(Ricordo)), *db.scalars(select(UsoAbilita))]:
            col = "created_at" if isinstance(r, Ricordo) else "at"
            setattr(r, col, quando.testo(quando.data(getattr(r, col)) - timedelta(hours=1)))
        db.commit()
    alias = _alias(oste, "Diapason")
    _vede(client, master, {"tipo": "alias", "id": alias}, visione.ESATTO)
    n = _ricordi(client, login(client, "giocatore1"), KELVIN, su_tipo="npc", su_id=oste)
    assert [r["nome"] for r in n if r["campo"] == ""][0].startswith("Diapason")  # un ricordo in più
    assert "Merrow" in [r["nome"] for r in n if r["campo"] == ""]
    from app import racconto, sessioni
    from app.models import User
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.role == "master"))
        r = racconto.leggi(db, sessioni.corrente(db), u, come=KELVIN)
        assert r["gesti"][-1]["bersagli"] == ["Merrow"]
        assert "Diapason" not in r["gesti"][-1]["esito"]


def test_d593_nel_gesto_ricordano_chi_agisce_i_bersagli_e_chi_e_al_tavolo(client, master, oste):
    suo = dai_abilita(client, master, KELVIN, "Colpo", COLPO, grado=3, portatore="pg")["chiave"]
    gesto = {"chi": {"tipo": "pg", "id": KELVIN}, "abilita": suo, "bersagli": [_png(oste)]}
    _ok(client.post("/api/gesto", headers=master, json={**gesto, "modo": "stima"}))
    assert _ricordi(client, master, KELVIN) == []  # una stima non è ancora successa
    from app import sessioni
    with SessionLocal() as db:
        sessioni._scrivi_presenti(db, sessioni._riga(db, sessioni.corrente(db)), [KELVIN, ERIC])
        db.commit()
    _ok(client.post("/api/gesto", headers=master, json={**gesto, "modo": "applica"}))
    assert {r["su"]["id"] for r in _ricordi(client, master, KELVIN)} == {oste}
    assert {r["su"]["id"] for r in _ricordi(client, master, oste, "npc")} == {KELVIN}
    assert {(r["su"]["tipo"], r["su"]["id"]) for r in _ricordi(client, master, ERIC)} == {("pg", KELVIN), ("npc", oste)}
    assert _ricordi(client, master, CORAX) == []  # non era al tavolo


def test_d587_un_ricordo_resta_quando_la_cosa_sparisce_e_lo_toglie_il_master(client, master, oste):
    _vede(client, master, _png(oste), visione.ESATTO, "vita")
    with SessionLocal() as db:
        db.delete(db.get(Npc, oste))
        db.commit()
    r = _ricordi(client, master, KELVIN)
    assert r and all(x["su"] is None and x["nome"] == "Merrow" for x in r) and "100 su 100 HP" in _campo(r, "vita")
    p1 = login(client, "giocatore1")
    assert client.delete(f"/api/ricordi/{r[0]['id']}", headers=p1).status_code == 403
    assert client.delete(f"/api/ricordi/{r[0]['id']}", headers=master).status_code == 204
    assert len(_ricordi(client, master, KELVIN)) == len(r) - 1


def test_d587_ognuno_legge_i_ricordi_dei_suoi(client, master, oste):
    _vede(client, master, _png(oste), visione.ESATTO, "vita")
    p2 = login(client, "giocatore2")
    assert client.get("/api/ricordi", headers=p2, params={"id": KELVIN}).status_code == 404
    assert client.get("/api/ricordi", headers=p2, params={"tipo": "npc", "id": oste}).status_code == 404


def test_d588_uno_scontro_di_prima_si_legge_al_grado_di_partenza(client, master, oste):
    """Uno scontro chiuso senza la vista di allora non dice che cosa vedeva ogni PG."""
    s = _scontro(client, master, oste, (KELVIN,))
    _vede(client, master, _png(oste), visione.INTERO)
    from app.models import User
    from app.routers import scontri
    with SessionLocal() as db:
        r = db.get(Scontro, s["id"])
        r.state = {k: v for k, v in r.state.items() if k != "viste"}
        r.active = False
        db.flush()
        m = db.scalar(select(User).where(User.role == "master"))
        b = scontri.out(r, m, db, guarda_pg=KELVIN)
        c = next(c for c in b["state"]["combattenti"].values() if c["lato"] == "nemici")
        assert c["hp"] is None and c["stato_vita"] == "Illeso"
        db.rollback()


def test_d588_un_segreto_rivelato_lascia_un_ricordo_solo_a_chi_lo_riceve(client, master, oste):
    """D588-T, 10: il legame mostrato a due PG lascia un ricordo a tutti e due, il suo segreto solo a chi lo riceve; e il
    segreto, nascosto di nuovo, resta ricordato."""
    leg = _ok(client.post("/api/legami", headers=master, json={
        "da": f"png:{oste}", "a": f"pg:{CORAX}", "tipo_id": tipo_legame("amicizia"), "nota": "sembra un amico",
        "visibilita": "alcuni", "visibile_a": [KELVIN, ERIC]}), 201)
    seg = _ok(client.post("/api/legami/segreti", headers=master, json={
        "legame_id": leg["id"], "tipo_id": tipo_legame("ostilita"), "nota": "lo vende alla gilda"}), 201)
    _ok(client.post(f"/api/legami/segreti/{seg['id']}/rivela", headers=master, json={"char_ids": [KELVIN]}))
    _ok(client.post(f"/api/legami/segreti/{seg['id']}/nascondi", headers=master, json={"char_ids": [KELVIN]}))
    k, e = _ricordi(client, master, KELVIN), _ricordi(client, master, ERIC)
    assert any("sembra un amico" in r["testo"] for r in k) and any("sembra un amico" in r["testo"] for r in e)
    assert [r["come"] for r in k if "lo vende alla gilda" in r["testo"]] == ["mostrato dal Master"]
    assert not any("lo vende alla gilda" in r["testo"] for r in e)


def test_d588_una_missione_fatta_conoscere_lascia_un_ricordo(client, master):
    """D588-T, 10: «conosce» del Master è una rivelazione; toglierla non toglie il ricordo."""
    m = _ok(client.post("/api/missioni", headers=master, json={"titolo": "La cripta murata", "rarita": "comune"}), 201)
    for sa in (True, False):
        _ok(client.put("/api/missioni/conoscenza", headers=master, json={
            "pg_id": KELVIN, "missione_id": m["id"], "conosce": sa}))
    r = [x for x in _ricordi(client, master, KELVIN) if x["su"] == {"tipo": "missione", "id": m["id"]}]
    assert [(x["nome"], x["fonte"]) for x in r] == [("La cripta murata", "master")]
    assert _ricordi(client, master, ERIC) == []
