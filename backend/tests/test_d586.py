"""D586: un PNG entra nei Legami di chi l'ha incontrato (app/incontrati.py): lo stesso scontro, qualcosa usato l'uno
sull'altro, la presentazione del Master. Un PNG nascosto non è incontrato finché il PG non lo scopre, e incontrarlo non
cambia ciò che il PG sa di lui."""
import pytest
from conftest import dai_abilita, login, tipo_legame
from sqlalchemy import select

from app import visione
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, Npc, PngIncontrato

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
KELVIN, ERIC, CORAX = 1, 2, 3
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=5)), tipo="skill", mp=0, tiro_colpire=False)


@pytest.fixture
def oste() -> int:
    from app import risorse
    with SessionLocal() as db:
        n = Npc(name="Oste", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=400)
        db.commit()
        return n.id


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _incontri(npc: int) -> dict[int, str]:
    with SessionLocal() as db:
        return dict(db.execute(select(PngIncontrato.pg_id, PngIncontrato.modo).where(
            PngIncontrato.npc_id == npc)).tuples().all())


def _mappa(client, h, pg: int) -> dict:
    return _ok(client.get(f"/api/legami?char_id={pg}", headers=h))


def _png(m: dict) -> list[str]:
    return [n["key"] for n in m["nodi"] if n["tipo"] == "png"]


def _vede(client, master, npc: int, grado: int) -> None:
    _ok(client.put("/api/visione", headers=master, json={
        "osservatore": {"tipo": "pg", "id": KELVIN}, "dato": {"tipo": "npc", "id": npc}, "campo": "", "grado": grado}))


def _scontro(client, master, npc: int, pg=(KELVIN, ERIC)) -> dict:
    return _ok(client.post("/api/scontri", headers=master, json={
        "pg_ids": list(pg), "png": [{"id": npc, "lato": "nemici"}]}))


def _gesto(client, master, chi, abilita, bersagli, modo="applica"):
    return _ok(client.post("/api/gesto", headers=master, json={
        "chi": chi, "abilita": abilita, "bersagli": bersagli, "modo": modo}))


def test_d586_lo_stesso_scontro_e_un_incontro_per_chi_c_e(client, master, oste):
    p1 = login(client, "giocatore1")
    assert _png(_mappa(client, p1, KELVIN)) == []
    _scontro(client, master, oste)
    assert _incontri(oste) == {KELVIN: "scontro", ERIC: "scontro"}  # Corax non c'era
    m = _mappa(client, p1, KELVIN)
    assert _png(m) == [f"png:{oste}"] and m["legami"] == []  # nella mappa, senza frecce
    assert next(n for n in m["nodi"] if n["key"] == f"png:{oste}")["sotto"] == ""


def test_d586_chi_entra_dopo_incontra_anche_lui(client, master, oste):
    s = _scontro(client, master, oste, (KELVIN,))
    _ok(client.post(f"/api/scontri/{s['id']}/aggiungi", headers=master, json={
        "version": s["version"], "pg_ids": [ERIC]}))
    assert _incontri(oste) == {KELVIN: "scontro", ERIC: "scontro"}


def test_d586_un_png_nascosto_si_incontra_quando_lo_si_scopre(client, master, oste):
    _vede(client, master, oste, visione.NULLA)
    s = _scontro(client, master, oste)
    assert _incontri(oste) == {ERIC: "scontro"}  # Kelvin non sa che c'è
    assert _png(_mappa(client, login(client, "giocatore1"), KELVIN)) == []
    _vede(client, master, oste, visione.ESISTE)
    _ok(client.post(f"/api/scontri/{s['id']}/chiudi", headers=master, json={"version": s["version"]}))
    assert _incontri(oste) == {KELVIN: "scontro", ERIC: "scontro"}


def test_d586_un_gesto_fuori_dallo_scontro_nei_due_versi(client, master, oste):
    suo = dai_abilita(client, master, KELVIN, "Colpo", COLPO, grado=3, portatore="pg")["chiave"]
    del_png = dai_abilita(client, master, oste, "Colpo", COLPO, grado=3, portatore="npc")["chiave"]
    kelvin, l_oste = {"tipo": "pg", "id": KELVIN}, {"tipo": "npc", "id": oste}
    _gesto(client, master, kelvin, suo, [l_oste], "stima")
    assert _incontri(oste) == {}  # una stima non è ancora successa
    _gesto(client, master, kelvin, suo, [l_oste])
    assert _incontri(oste) == {KELVIN: "gesto"}
    _gesto(client, master, l_oste, del_png, [{"tipo": "pg", "id": ERIC}])
    assert _incontri(oste) == {KELVIN: "gesto", ERIC: "gesto"}
    _scontro(client, master, oste)
    assert _incontri(oste) == {KELVIN: "gesto", ERIC: "gesto"}  # resta il primo incontro


def test_d586_il_master_presenta_e_toglie(client, master, oste):
    p1 = login(client, "giocatore1")
    righe = _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": oste, "pg": [KELVIN, CORAX]}), 201)
    assert [(r["pg_id"], r["modo"]) for r in righe] == [(KELVIN, "presentato"), (CORAX, "presentato")]
    assert _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": oste, "pg": [KELVIN]}), 201) == righe
    assert _png(_mappa(client, p1, KELVIN)) == [f"png:{oste}"]
    assert _png(_ok(client.get(f"/api/legami?come={KELVIN}", headers=master))) == [f"png:{oste}"]
    restano = _ok(client.delete(f"/api/legami/incontri/{righe[0]['id']}", headers=master))
    assert [r["pg_id"] for r in restano] == [CORAX] and _png(_mappa(client, p1, KELVIN)) == []
    assert client.delete(f"/api/legami/incontri/{righe[0]['id']}", headers=master).status_code == 404
    for dati in ({"npc_id": 9999, "pg": [KELVIN]}, {"npc_id": oste, "pg": [KELVIN, 9999]}):
        assert client.post("/api/legami/incontri", headers=master, json=dati).status_code == 404
    assert [r["pg_id"] for r in _ok(client.get(f"/api/legami/incontri?npc_id={oste}", headers=master))] == [CORAX]


def test_d586_gli_incontri_sono_solo_del_master(client, master, oste):
    p1 = login(client, "giocatore1")
    riga = _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": oste, "pg": [KELVIN]}), 201)[0]
    assert client.get(f"/api/legami/incontri?npc_id={oste}", headers=p1).status_code == 403
    assert client.post("/api/legami/incontri", headers=p1, json={"npc_id": oste, "pg": [KELVIN]}).status_code == 403
    assert client.delete(f"/api/legami/incontri/{riga['id']}", headers=p1).status_code == 403


def test_d586_chi_l_ha_incontrato_puo_scrivere_il_legame(client, master, oste):
    p1 = login(client, "giocatore1")
    corpo = {"char_id": KELVIN, "da": f"pg:{KELVIN}", "a": f"png:{oste}", "tipo_id": tipo_legame("amicizia")}
    assert client.post("/api/legami", headers=p1, json=corpo).status_code == 422  # non lo conosce
    _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": oste, "pg": [KELVIN]}), 201)
    assert f"png:{oste}" in [s["key"] for s in _mappa(client, p1, KELVIN)["scelte"]]
    _ok(client.post("/api/legami", headers=p1, json=corpo), 201)


def test_d586_incontrare_non_rivela_nulla(client, master, oste):
    def gradi():
        with SessionLocal() as db:
            l = visione.Lettore(db, db.get(Character, KELVIN))
            n = db.get(Npc, oste)
            return {c: l.grado(n, c) for c in ("", "vita", "livello", "statistiche")}
    prima = gradi()
    _vede(client, master, oste, visione.NULLA)
    _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": oste, "pg": [KELVIN]}), 201)
    m = _mappa(client, login(client, "giocatore1"), KELVIN)
    assert next(n for n in m["nodi"] if n["key"] == f"png:{oste}")["nome"] == "????"  # presentato, ma senza nome
    _vede(client, master, oste, visione.ESISTE)
    with SessionLocal() as db:
        for r in db.scalars(select(visione.Visione).where(visione.Visione.di_npc_id == oste)):
            db.delete(r)
        db.commit()
    assert gradi() == prima
