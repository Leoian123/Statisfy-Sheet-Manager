"""D595: i luoghi a gradi (app/luoghi.py) e quelli che un personaggio conosce (app/mappa.py)."""
import pytest
from conftest import id_regno
from sqlalchemy import select

from app import luoghi, organizzazioni, presenti, regole
from app.db import SessionLocal
from app.models import Character, Ricordo
from test_d591_passaparola import ERIC, KELVIN, _avanti, _notizia, _ok, _racconta, _ricordi, _vede
from test_regni import citta, npc, ora, orologio, pezzo

L, P = "/api/luoghi", "/api/regni/possedimenti"
DESCRIZIONE = "Il porto è sempre pieno."


@pytest.fixture
def porto(client, master) -> int:
    return citta(client, master, "Porto Grigio", {"tipo": "pg", "id": ERIC}, descrizione=DESCRIZIONE,
                 misure={pezzo(client, master, "misura", "Abitanti"): 4200},
                 posizione={"piano_id": pezzo(client, master, "piano", "Continente occidentale"), "x": 10, "y": 20})["id"]


def _mappa(client, h, chi: int = KELVIN, tipo="pg") -> dict[str, dict]:
    return {x["nome"]: x for x in _ok(client.get(L, headers=h, params={"tipo": tipo, "id": chi}))}


def _voci(luogo: dict, campo: str) -> list[tuple[str, bool]]:
    return [(v["testo"], v["adesso"]) for v in luogo["voci"] if v["campo"] == campo]


def _luogo(client, master, pid: int, grado: int, campo: str = "", chi=("pg", KELVIN)) -> dict:
    return _vede(client, master, {"tipo": "luogo", "id": pid}, grado=grado, campo=campo, chi=chi)


def _passa(client, master, pid: int, a: dict | None) -> None:
    _ok(client.post(f"{P}/{pid}/passaggio", headers=master, json={"titolare": a, "motivo": "conquista"}))


def _visto(client, h, pid: int, parti: dict, chi=(("pg", KELVIN),), atteso=204):
    return _ok(client.post(f"{L}/{pid}/visto", headers=h, json={
        "chi": [{"tipo": t, "id": i} for t, i in chi], "parti": parti}), atteso)


# ---------------------------------------------------------------- le quattro parti, ognuna con il suo grado

def test_d595_di_partenza_un_luogo_non_si_conosce(client, p1, porto):
    assert "Porto Grigio" not in _mappa(client, p1)


def test_d595_sapere_che_un_luogo_esiste_non_dice_altro(client, master, p1, porto):
    _luogo(client, master, porto, 1)
    x = _mappa(client, p1)["Porto Grigio"]
    assert x["id"] == porto and [(v["campo"], v["testo"], v["adesso"]) for v in x["voci"]] == [("", "", True)]


@pytest.mark.parametrize("campo, testi", [
    ("", {2: "Città", 3: f"Città. {DESCRIZIONE}"}),
    ("dove", {1: "Continente occidentale", 2: "Continente occidentale", 3: "Continente occidentale (10, 20)"}),
    ("governo", {1: "Qualcuno lo tiene.", 2: "Lo tiene una persona.", 3: "Lo tiene Eric."}),
    ("numeri", {1: "Abitanti", 2: "Abitanti: da 1.000 a 10.000", 3: "Abitanti: 4.200"}),
])
def test_d595_ogni_grado_dice_di_piu(client, master, p1, porto, campo, testi):
    _luogo(client, master, porto, 1)
    for g, t in testi.items():
        _luogo(client, master, porto, g, campo)
        assert _voci(_mappa(client, p1)["Porto Grigio"], campo)[0] == (t, True)


def test_d595_sapere_chi_governa_un_luogo_senza_saperne_il_nome(client, master, p1, porto):
    _luogo(client, master, porto, 3, "governo")
    m = _mappa(client, p1)
    assert "Porto Grigio" not in m and _voci(m["????"], "governo") == [("Lo tiene Eric.", True)]


def test_d595_i_campi_di_un_luogo_non_valgono_per_una_persona_e_viceversa(client, master, porto):
    for dato, campo in (({"tipo": "luogo", "id": porto}, "vita"), ({"tipo": "pg", "id": ERIC}, "governo")):
        r = client.put("/api/visione", headers=master, json={
            "osservatore": {"tipo": "pg", "id": KELVIN}, "dato": dato, "campo": campo, "grado": 3})
        assert r.status_code == 422 and "Campo sconosciuto" in r.text


def test_d595_il_contenitore_e_chi_lo_tiene_con_i_nomi_che_conosce(client, master, p1, porto):
    q = citta(client, master, "Quartiere dei Fabbri", {"tipo": "npc", "id": npc()}, contenitore_id=porto)["id"]
    _luogo(client, master, q, 1)
    _luogo(client, master, q, 2, "dove")
    assert _voci(_mappa(client, p1)["Quartiere dei Fabbri"], "dove") == [("Dentro un luogo che non conosce", True)]
    _luogo(client, master, porto, 1)
    assert _voci(_mappa(client, p1)["Quartiere dei Fabbri"], "dove")[0] == ("Dentro Porto Grigio", True)


def test_d595_chi_lo_tiene_lo_vede_tutto_e_il_grado_di_partenza_e_una_regola(client, master, p1, p2, porto):
    x = _mappa(client, p2, ERIC)["Porto Grigio"]
    assert {v["campo"] for v in x["voci"]} == set(luoghi.CAMPI) and all(v["adesso"] for v in x["voci"])
    with SessionLocal() as db:
        regole.imposta(db, regole.PREFISSO_VISIONE + "luogo", 1)
        db.commit()
    assert _voci(_mappa(client, p1)["Porto Grigio"], "") == [("", True)]


def test_d595_la_sede_di_una_organizzazione_la_conoscono_i_membri(client, master, p1, porto):
    with SessionLocal() as db:
        org = organizzazioni.di(db, db.get(Character, KELVIN))[0]
        organizzazioni.modifica(db, org.voce_id, sede_id=porto)
        db.commit()
    assert {v["campo"] for v in _mappa(client, p1)["Porto Grigio"]["voci"]} == {"", "dove", "governo"}
    with SessionLocal() as db:  # uscendo, la ricorda
        organizzazioni.esce(db, organizzazioni.di(db, db.get(Character, KELVIN))[0], db.get(Character, KELVIN))
        db.commit()
    assert {(v["campo"], v["adesso"]) for v in _mappa(client, p1)["Porto Grigio"]["voci"]} == {
        ("", False), ("dove", False), ("governo", False)}


# ---------------------------------------------------------------- chi non l'ha saputo ricorda il padrone vecchio

def test_d595_chi_ci_e_passato_ricorda_il_padrone_vecchio(client, master, p1, porto):
    _visto(client, master, porto, {"": 3, "governo": 3, "numeri": 2})
    _passa(client, master, porto, {"tipo": "regno", "id": id_regno("valeria")})
    x = _mappa(client, p1)["Porto Grigio"]
    assert _voci(x, "governo") == [("Lo tiene Eric.", False)]
    assert _voci(x, "numeri") == [("Abitanti: da 1.000 a 10.000", False)]
    assert {v["come"] for v in x["voci"]} == {"visto"}
    _visto(client, master, porto, {"governo": 3})  # ci torna
    assert _voci(_mappa(client, p1)["Porto Grigio"], "governo") == [("Lo tiene Valeria.", False)]


def test_d595_chi_lo_vede_viene_a_sapere_che_cambia(client, master, p1, p2, porto):
    riga = _luogo(client, master, porto, 3, "governo")["id"]
    _passa(client, master, porto, {"tipo": "regno", "id": id_regno("valeria")})
    _ok(client.delete(f"/api/visione/{riga}", headers=master), 204)
    assert _voci(_mappa(client, p1)["????"], "governo") == [("Lo tiene Valeria.", False)]
    # chi lo ha perso sa a chi è andato, e ciò che sapeva della sua città non si aggiorna più
    assert _voci(_mappa(client, p2, ERIC)["Porto Grigio"], "governo") == [("Lo tiene Valeria.", False)]
    _passa(client, master, porto, None)
    assert _voci(_mappa(client, p2, ERIC)["Porto Grigio"], "governo") == [("Lo tiene Valeria.", False)]


def test_d595_togliere_o_abbassare_un_permesso_lascia_cio_che_vedeva(client, master, p1, porto):
    _luogo(client, master, porto, 1)
    _luogo(client, master, porto, 3, "numeri")
    _luogo(client, master, porto, 1, "numeri")
    assert _voci(_mappa(client, p1)["Porto Grigio"], "numeri") == [("Abitanti", True), ("Abitanti: 4.200", False)]


def test_d595_cio_che_ha_visto_meglio_una_volta_resta(client, master, p1, porto):
    _visto(client, master, porto, {"": 1, "numeri": 3})
    _visto(client, master, porto, {"numeri": 2})
    assert _voci(_mappa(client, p1)["Porto Grigio"], "numeri") == [
        ("Abitanti: da 1.000 a 10.000", False), ("Abitanti: 4.200", False)]


def test_d595_ogni_membro_ricorda_cio_che_la_sua_organizzazione_vedeva(client, master, p1, porto):
    with SessionLocal() as db:
        org = organizzazioni.di(db, db.get(Character, KELVIN))[0].voce_id
    riga = _luogo(client, master, porto, 1, chi=("organizzazione", org))["id"]
    with SessionLocal() as db:
        assert db.scalar(select(Ricordo).where(Ricordo.di_possedimento_id == porto, Ricordo.portatore_id == db.get(
            Character, KELVIN).portatore_id)) is None  # un permesso al gruppo non scrive nella memoria di ognuno
    _ok(client.delete(f"/api/visione/{riga}", headers=master), 204)
    assert _voci(_mappa(client, p1)["Porto Grigio"], "") == [("", False)]


def test_d595_un_luogo_rinominato_resta_con_il_nome_che_sapeva(client, master, p1, porto):
    _visto(client, master, porto, {"": 1})
    _ok(client.patch(f"{P}/{porto}", headers=master, json={"nome": "Porto Nuovo"}))
    assert "Porto Grigio" in _mappa(client, p1) and "Porto Nuovo" not in _mappa(client, p1)


def test_d595_un_luogo_eliminato_resta_nei_ricordi_di_chi_lo_vedeva(client, master, p1, porto):
    _luogo(client, master, porto, 1)
    _ok(client.delete(f"{P}/{porto}", headers=master), 204)
    assert "Porto Grigio" not in _mappa(client, p1)
    assert "Porto Grigio" in {r["nome"] for r in _ricordi(client, p1)}


def test_d595_chi_e_indietro_nel_tempo_vede_il_padrone_di_allora(client, master, p1, porto):
    orologio(client, master, ora(client, master) + 1000)
    with SessionLocal() as db:  # Kelvin vive ancora mille secondi prima del mondo
        presenti.indietro(db, [KELVIN], 1000)
        db.commit()
    _luogo(client, master, porto, 3, "governo")
    _passa(client, master, porto, {"tipo": "regno", "id": id_regno("valeria")})
    assert _voci(_mappa(client, p1)["????"], "governo") == [("Lo tiene Eric.", True)]
    _avanti(KELVIN, 1000)
    assert _voci(_mappa(client, p1)["????"], "governo")[0] == ("Lo tiene Valeria.", True)


# ---------------------------------------------------------------- sentito dire

def test_d595_un_racconto_sta_con_il_luogo_che_conosce_per_nome(client, master, p1, p2, porto):
    _visto(client, master, porto, {"": 1, "governo": 3})
    _notizia(client, master, ("pg", KELVIN), {"tipo": "luogo", "id": porto}, campo="governo", testo="Lo tiene un drago.")
    x = _mappa(client, p1)["Porto Grigio"]
    assert x["id"] == porto and _voci(x, "governo") == [("Lo tiene Eric.", False), ("Lo tiene un drago.", False)]
    assert [v["saputo"] is None for v in x["voci"] if v["campo"] == "governo"] == [True, False]


def test_d595_di_un_luogo_sentito_dire_non_si_sa_quale_sia(client, master, p1, porto):
    _notizia(client, master, ("pg", KELVIN), {"tipo": "luogo", "id": porto}, grado=1)
    _notizia(client, master, ("pg", KELVIN), {"tipo": "luogo", "id": porto}, campo="governo", grado=1)
    x = _mappa(client, p1)["Porto Grigio"]
    assert x["id"] is None and [v["testo"] for v in x["voci"]] == ["", "Qualcuno lo tiene."]


def test_d595_si_racconta_un_luogo_anche_cambiandone_il_nome(client, master, p1, p2, porto):
    _visto(client, master, porto, {"governo": 3, "": 1})
    r = next(x for x in _ricordi(client, p1) if x["campo"] == "governo")
    assert r["su"] == {"tipo": "luogo", "id": porto} and r["campo_nome"] == "Chi lo tiene"
    _racconta(client, p1, r["id"], ("pg", ERIC), nome="Porto Falso")
    assert _mappa(client, p2, ERIC)["Porto Falso"]["id"] is None


# ---------------------------------------------------------------- chi può

def test_d595_la_mappa_di_un_altro_non_si_legge(client, master, p1, p2, porto):
    assert client.get(L, headers=p1, params={"tipo": "pg", "id": ERIC}).status_code == 404
    assert client.get(L, headers=p1, params={"tipo": "npc", "id": npc()}).status_code == 404
    assert client.post(f"{L}/{porto}/visto", headers=p1, json={
        "chi": [{"tipo": "pg", "id": KELVIN}], "parti": {"": 3}}).status_code == 403
    _visto(client, master, porto, {"": 0}, atteso=422)
    _visto(client, master, 99999, {"": 3}, atteso=404)
    assert client.post(f"{L}/{porto}/visto", headers=master, json={
        "chi": [{"tipo": "pg", "id": KELVIN}], "parti": {"vita": 3}}).status_code == 422


def test_d595_anche_un_png_ha_la_sua_mappa(client, master, porto):
    n = npc()
    _visto(client, master, porto, {"": 2}, chi=(("npc", n), ("pg", KELVIN)))
    assert _voci(_mappa(client, master, n, "npc")["Porto Grigio"], "") == [("Città", False)]


def test_d595_un_luogo_di_cui_sa_il_nome_si_usa_nella_mappa_dei_legami(client, master, p1, porto):
    scelte = lambda: {x["key"]: x for x in _ok(client.get("/api/legami", headers=p1, params={"char_id": KELVIN}))["scelte"]}
    assert f"pos:{porto}" not in scelte()
    _visto(client, master, porto, {"": 1})
    assert (scelte()[f"pos:{porto}"]["nome"], scelte()[f"pos:{porto}"]["sotto"]) == ("Porto Grigio", "")


def test_d595_una_parte_di_cui_non_c_e_niente_da_dire_non_compare(client, master, p1):
    q = citta(client, master, "Nessundove")["id"]
    _visto(client, master, q, {"": 1, "dove": 3, "governo": 1, "numeri": 3})
    assert [(v["campo"], v["testo"]) for v in _mappa(client, p1)["Nessundove"]["voci"]] == [
        ("", ""), ("governo", "Non lo tiene nessuno.")]


def test_d595_i_numeri_all_incirca():
    assert [luoghi._circa(x) for x in (0, 0.4, 1, 9.9, 10, 999, 1000, -250)] == [
        "nessuno", "meno di 1", "da 1 a 10", "da 1 a 10", "da 10 a 100", "da 100 a 1.000", "da 1.000 a 10.000",
        "meno da 100 a 1.000"]
    assert [luoghi._numero(x) for x in (4200, 1.5, 1234567.25)] == ["4.200", "1,5", "1.234.567,25"]
