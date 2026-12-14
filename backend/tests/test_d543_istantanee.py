"""D543, D543-T (revisione 0138; studio del tempo asincrono §9): il seme delle istantanee.

- Con i presenti uguali non nasce nessuna copia: il programma fa ciò che faceva.
- Chi è avanti fa vivere un PNG oltre la frontiera: prima nasce la copia, e chi è indietro lo legge com'era.
- Leggere a un'ora non cambia nulla: né lo stato vero, né la marca, né le copie.
- Una lettura che non salva non lascia copie; due copie consecutive uguali sono una sola.
- Le copie seguono l'esemplare promosso a PNG.
Gli scenari con la misura della perdita sono `scripts/istantanee_scenari.py`.
"""
from sqlalchemy import func, select

from app import istantanee, presenti, risorse, tempo
from app.db import SessionLocal
from app.models import Character, Istantanea, Npc
from app.serialize import bearer_input, resources_of

H = 3600
KELVIN, ERIC = 1, 2


def _teodoro(db) -> Npc:
    return db.scalar(select(Npc).where(Npc.name == "Fra' Teodoro"))


def _ferito(hp: float = 1) -> int:
    with SessionLocal() as db:
        n = _teodoro(db)
        risorse.scrivi(n, {"hp": hp}, bearer_input(n))
        tempo.ha_vissuto(db, [n])
        t0 = tempo.ora_di_gioco(db)
        db.commit()
    return t0


def _vive(pg: int, secondi: int) -> None:
    with SessionLocal() as db:
        tempo.avanza_tempo(db, [db.get(Character, pg)], secondi, risorse.contesto_riposo(db)["id"])
        db.commit()


def _guarda(pg: int, salva: bool = True, ferisci: float = 0) -> float:
    """Il PG guarda Teodoro al suo presente (e lo ferisce); ritorna gli HP visti."""
    with SessionLocal() as db:
        tempo.leggi_al(db, presenti.presente_di_id(db, pg))
        n = _teodoro(db)
        ri = bearer_input(n)
        hp = resources_of(ri)["hp"]
        if ferisci:
            risorse.scrivi(n, {"hp": hp - ferisci}, ri)
        if salva:
            db.commit()
        return hp


def _riferimento(ora: int) -> dict:
    """Teodoro letto all'ora `ora` col tempo pigro, prima che nessuno lo porti oltre (senza salvare)."""
    with SessionLocal() as db:
        tempo.leggi_al(db, ora)
        n = _teodoro(db)
        bearer_input(n)
        return istantanee.fotografa(db, n)


def _copie() -> list[tuple[int, int]]:
    with SessionLocal() as db:
        return [(c.da, c.a) for c in istantanee.di(db, _teodoro(db).portatore_id)]


def _tutti_vivono(client, master, secondi: int) -> None:
    ctx = client.get("/api/tempo/contesti", headers=master).json()["contesti"][0]["id"]
    ids = [x["id"] for x in client.get("/api/presenti", headers=master).json()["presenti"]]
    r = client.post("/api/tempo/avanza", json={"char_ids": ids, "secondi": secondi, "contesto_id": ctx},
                    headers=master)
    assert r.status_code == 200, r.text


def test_con_i_presenti_uguali_non_nasce_nessuna_copia(client, master):
    _ferito()
    _tutti_vivono(client, master, H)
    _guarda(KELVIN)
    _guarda(ERIC, ferisci=1)
    with SessionLocal() as db:
        assert db.scalar(select(func.count(Istantanea.id))) == 0


def test_chi_e_indietro_legge_il_png_com_era(client):
    t0 = _ferito()
    rif = _riferimento(t0 + 20 * 60)
    _vive(KELVIN, 2 * H)
    hp_avanti = _guarda(KELVIN, ferisci=5)
    assert _copie() == [(t0, t0 + 2 * H)]  # il seme: com'era prima di vivere fino al presente di Kelvin
    with SessionLocal() as db:
        letto = tempo.leggi_a(db, _teodoro(db), t0 + 20 * 60)
    assert letto["fonte"] == "copia" and (letto["da"], letto["a"]) == (t0, t0 + 2 * H)
    assert letto["stato"] == rif
    hp_eric = resources_of_stato(letto["stato"])
    assert hp_eric < hp_avanti  # Eric non vede né il riposo di due ore né il colpo


def resources_of_stato(stato: dict) -> float:
    return max(r["attuale"] or 0 for r in stato["tabelle"]["pg_risorsa"])


def test_leggere_a_un_ora_non_cambia_nulla(client):
    t0 = _ferito()
    _vive(KELVIN, 2 * H)
    _guarda(KELVIN, ferisci=5)
    with SessionLocal() as db:
        n = _teodoro(db)
        prima = istantanee.fotografa(db, n)
        marca = tempo._riga(db, n).ora
    with SessionLocal() as db:
        n = _teodoro(db)
        for ora in (t0, t0 + 30 * 60, t0 + H, t0 + 3 * H, t0 + 30 * 60):  # avanti e indietro
            tempo.leggi_a(db, n, ora)
        db.commit()
    with SessionLocal() as db:
        n = _teodoro(db)
        assert istantanee.fotografa(db, n) == prima and tempo._riga(db, n).ora == marca
    assert _copie() == [(t0, t0 + 2 * H)]


def test_una_lettura_che_non_salva_non_lascia_copie(client):
    t0 = _ferito()
    _vive(KELVIN, 2 * H)
    _guarda(KELVIN, salva=False)
    assert _copie() == []
    with SessionLocal() as db:
        assert tempo._riga(db, _teodoro(db)).ora == t0


def test_due_copie_uguali_consecutive_sono_una(client):
    t0 = _ferito(hp=10 ** 6)  # oltre il massimo: il riposo non lo cambia
    _vive(KELVIN, H)
    _guarda(KELVIN)
    _vive(KELVIN, H)
    _guarda(KELVIN)
    copie = _copie()
    assert copie[0][0] == t0 and copie[-1][1] == t0 + 2 * H and len(copie) <= 2


def test_oltre_la_marca_si_legge_il_png_vero(client):
    t0 = _ferito()
    _vive(KELVIN, H)
    _guarda(KELVIN)
    with SessionLocal() as db:
        letto = tempo.leggi_a(db, _teodoro(db), t0 + 2 * H)
    assert letto["fonte"] == "vera" and letto["da"] is None
