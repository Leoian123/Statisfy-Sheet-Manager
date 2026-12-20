"""D596: sapere che qualcosa c'è, non che cosa, per tutti i dati che prima si sapevano o no."""
import pytest
from conftest import tipo_legame
from sqlalchemy import select

from app import organizzazioni, png_nomi, ricordi, visione
from app.db import SessionLocal
from app.models import Character, Missione, Npc, PngAlias
from test_d591_passaparola import ERIC, KELVIN, _notizia, _ok, _ricordi, _vede


@pytest.fixture
def segreto(client, master) -> tuple[int, int]:
    """Un legame fra Eric e Kelvin che Kelvin vede, e il segreto che ci sta dietro."""
    l = _ok(client.post("/api/legami", headers=master, json={
        "da": f"pg:{ERIC}", "a": f"pg:{KELVIN}", "tipo_id": tipo_legame("amicizia"), "visibilita": "alcuni",
        "visibile_a": [KELVIN]}), 201)["id"]
    s = _ok(client.post("/api/legami/segreti", headers=master, json={
        "legame_id": l, "tipo_id": tipo_legame("ostilita"), "nota": "Lo ha venduto alla gilda"}), 201)["id"]
    return l, s


def _esistenze(client, h, chi: int = KELVIN, tipo="pg") -> list[str]:
    return [x["testo"] for x in _ok(client.get("/api/ricordi/esistenze", headers=h, params={"tipo": tipo, "id": chi}))]


def test_d596_so_che_eric_ha_un_segreto_non_quale(client, master, p1, segreto):
    l, s = segreto
    prima = next(x for x in _ok(client.get("/api/legami", headers=p1, params={"char_id": KELVIN}))["legami"] if x["id"] == l)
    assert prima["segreto_ignoto"] is False
    _vede(client, master, {"tipo": "segreto", "id": s}, grado=1)
    assert _esistenze(client, p1) == ["Un segreto fra Eric e Kelvin"]
    r = client.get("/api/legami", headers=p1, params={"char_id": KELVIN})
    x = next(x for x in r.json()["legami"] if x["id"] == l)
    assert x["segreto"] is None and x["segreto_ignoto"] is True and not x["scoperto"]
    assert "gilda" not in r.text and "gilda" not in client.get("/api/ricordi", headers=p1, params={"id": KELVIN}).text
    ric = next(x for x in _ricordi(client, p1) if x["su"] == {"tipo": "segreto", "id": s})
    assert ric["nome"] == "Un segreto fra Eric e Kelvin"
    # scoperto, non è più una cosa di cui sa solo che c'è
    _vede(client, master, {"tipo": "segreto", "id": s}, grado=3)
    assert _esistenze(client, p1) == []


def test_d596_vale_per_un_legame_e_rivelarlo_ad_altri_non_lo_toglie(client, master, p1):
    l = _ok(client.post("/api/legami", headers=master, json={
        "da": f"pg:{ERIC}", "a": f"pg:{KELVIN}", "tipo_id": tipo_legame("amicizia"), "nota": "patto di sangue"}), 201)["id"]
    _vede(client, master, {"tipo": "legame", "id": l}, grado=1)
    assert _esistenze(client, p1) == ["Un legame fra Eric e Kelvin"]
    assert l not in {x["id"] for x in _ok(client.get("/api/legami", headers=p1, params={"char_id": KELVIN}))["legami"]}
    _ok(client.patch(f"/api/legami/{l}", headers=master, json={"visibilita": "alcuni", "visibile_a": [ERIC]}))
    assert _esistenze(client, p1) == ["Un legame fra Eric e Kelvin"]


def test_d596_attraverso_un_organizzazione(client, master, p1, segreto):
    with SessionLocal() as db:
        org = organizzazioni.di(db, db.get(Character, KELVIN))[0].voce_id
    _vede(client, master, {"tipo": "segreto", "id": segreto[1]}, grado=1, chi=("organizzazione", org))
    assert _esistenze(client, p1) == ["Un segreto fra Eric e Kelvin"]


def test_d596_un_altro_nome_e_una_missione(client, master, p1):
    with SessionLocal() as db:
        n = db.scalar(select(Npc).order_by(Npc.id))
        a = PngAlias(npc_id=n.id, nome="Il Corvo")
        db.add(a)
        db.commit()
        nome, alias, m = n.name, a.id, db.scalar(select(Missione).order_by(Missione.id))
        missione, titolo = m.id, m.titolo
    _vede(client, master, {"tipo": "alias", "id": alias}, grado=1)
    _vede(client, master, {"tipo": "missione", "id": missione}, grado=1)
    assert sorted(_esistenze(client, p1)) == [f"Un altro nome di {nome}", "Una missione"]
    r = client.get("/api/missioni", headers=p1)
    assert titolo not in r.text and titolo not in client.get("/api/ricordi", headers=p1, params={"id": KELVIN}).text


def test_d596_solo_tre_gradi_per_cio_che_si_sa_o_no(client, master, segreto):
    for g in (2, 4):
        r = client.put("/api/visione", headers=master, json={
            "osservatore": {"tipo": "pg", "id": KELVIN}, "dato": {"tipo": "segreto", "id": segreto[1]}, "grado": g})
        assert r.status_code == 422 and "sa che c'è" in r.text


def test_d596_glielo_dici(client, master, p1, segreto):
    _notizia(client, master, ("pg", KELVIN), {"tipo": "segreto", "id": segreto[1]}, grado=1)
    r, = [x for x in _ricordi(client, p1) if x["saputo"] is not None]
    assert r["nome"] == "Un segreto fra Eric e Kelvin" and "gilda" not in r["testo"]
    assert _esistenze(client, p1) == []  # una notizia non è un permesso


def test_d596_e_una_novita(client, master, p1, segreto):
    leggi = lambda: _ok(client.get("/api/novita", headers=p1, params={"pg_id": KELVIN}))["novita"]
    leggi()
    _vede(client, master, {"tipo": "segreto", "id": segreto[1]}, grado=1)
    assert "Sai che c'è: «Un segreto fra Eric e Kelvin»" in {x["testo"] for x in leggi()}


def test_d596_la_lista_di_un_altro_non_si_legge(client, p1):
    assert client.get("/api/ricordi/esistenze", headers=p1, params={"tipo": "pg", "id": ERIC}).status_code == 404


def test_d596_ogni_tipo_del_narrativo_ha_le_sue_parole(client, master, segreto):
    """Nessun tipo resta fuori: di ogni dato del narrativo che il mondo di prova contiene si sa dire che esiste, e le
    parole non sono mai il suo nome per il Master."""
    visti = set()
    with SessionLocal() as db:
        nomi = png_nomi.Nomi(db, db.get(Character, KELVIN))
        for t, (modello, _) in visione.DATI.items():
            if modello not in visione.NARRATIVO or modello is visione.Identita:
                continue
            x = db.scalars(select(modello)).first()
            if x is not None:
                col, ident, frase = ricordi.esistenza(db, nomi, x)
                assert frase and ident and col.startswith("di_")
                visti.add(t)
    assert {"legame", "segreto", "missione", "obiettivo", "finale", "relazione", "seggio", "regno"} <= visti
