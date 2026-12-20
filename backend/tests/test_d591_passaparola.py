"""D591, D592, D593: raccontare un ricordo, anche falso; il Master dà un permesso o una notizia; gli archivi delle
organizzazioni (app/passaparola.py, app/visione.py)."""
import pytest
from conftest import login
from sqlalchemy import select

from app import organizzazioni, presenti, visione
from app.db import SessionLocal
from app.models import Character, Npc, PngAlias, Ricordo, Visione

KELVIN, ERIC, CORAX = 1, 2, 3
R = "/api/ricordi"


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


def _vede(client, master, dato: dict, grado: int = 3, campo: str = "", chi=("pg", KELVIN), **altro) -> dict:
    return _ok(client.put("/api/visione", headers=master, json={
        "osservatore": {"tipo": chi[0], "id": chi[1]}, "dato": dato, "campo": campo, "grado": grado, **altro}))


def _ricordi(client, h, chi: int = KELVIN, tipo="pg", **su) -> list[dict]:
    return _ok(client.get(R, headers=h, params={"tipo": tipo, "id": chi, **su}))


def _racconta(client, h, ricordo: int, a: tuple, da=("pg", KELVIN), atteso=204, **cambia):
    return _ok(client.post(f"{R}/{ricordo}/racconta", headers=h, json={
        "da": {"tipo": da[0], "id": da[1]}, "a": {"tipo": a[0], "id": a[1]}, **cambia}), atteso)


def _notizia(client, master, a: tuple, dato: dict, atteso=204, **altro):
    return _ok(client.post(f"{R}/notizie", headers=master, json={"a": {"tipo": a[0], "id": a[1]}, "dato": dato, **altro}),
               atteso)


def _vita(client, master, oste: int) -> int:
    """Kelvin ha visto la vita di Merrow → il suo ricordo."""
    _vede(client, master, {"tipo": "npc", "id": oste}, campo="vita")
    return next(r["id"] for r in _ricordi(client, master) if r["campo"] == "vita")


def _permessi(db, oste: int) -> list[Visione]:
    return list(db.scalars(select(Visione).where(Visione.di_npc_id == oste)))


def _righe(client, master, oste: int) -> list[dict]:
    return _ok(client.get("/api/visione", headers=master, params={"dato_tipo": "npc", "dato_id": oste}))["visioni"]


def _party(chi: int = KELVIN) -> int:
    with SessionLocal() as db:
        return organizzazioni.di(db, db.get(Character, chi))[0].voce_id


def _avanti(pg: int, secondi: int) -> None:
    with SessionLocal() as db:
        presenti.avanza(db, [db.get(Character, pg)], secondi)
        db.commit()


def _di_nessun_gruppo(client, master, pg: int) -> None:
    with SessionLocal() as db:
        for r in organizzazioni.di(db, db.get(Character, pg)):
            organizzazioni.esce(db, r, db.get(Character, pg))
        db.commit()


# ---------------------------------------------------------------- raccontare (D591)

def test_d591_un_racconto_e_un_ricordo_di_chi_ascolta(client, master, p1, p2, oste):
    rid = _vita(client, master, oste)
    vero = next(r for r in _ricordi(client, p1) if r["id"] == rid)
    _avanti(ERIC, 100)
    _racconta(client, p1, rid, ("pg", ERIC))
    r, = [x for x in _ricordi(client, p2, ERIC) if x["saputo"] is not None]
    assert (r["nome"], r["testo"], r["ora"], r["da"], r["come"]) == (
        "Merrow", vero["testo"], vero["vista_fino"], "Kelvin", "saputo da un altro")
    assert r["saputo"] == vero["ora"] + 100  # quando l'ha saputo, al suo presente
    # non si aggiorna da solo, e non dà nessun permesso
    with SessionLocal() as db:
        assert visione.grado(db, db.get(Character, ERIC), db.get(Npc, oste), "vita") < visione.ESATTO


def test_d591_mentire_non_lascia_segni_a_chi_ascolta(client, master, p1, p2, oste):
    rid = _vita(client, master, oste)
    _racconta(client, p1, rid, ("pg", ERIC))
    _racconta(client, p1, rid, ("pg", ERIC), nome="Orsino", testo="Sta morendo", ora=5)
    falso, vero = [x for x in _ricordi(client, p2, ERIC) if x["saputo"] is not None]
    assert (falso["nome"], falso["testo"], falso["ora"]) == ("Orsino", "Sta morendo", 5)
    assert set(falso) == set(vero) and "catena" not in falso
    uguali = ("su", "campo", "campo_nome", "fonte", "come", "da", "scontro", "archivio", "si_racconta")
    assert {k: falso[k] for k in uguali} == {k: vero[k] for k in uguali} and vero["su"] is None
    # il ricordo di chi parla resta com'era
    assert next(x for x in _ricordi(client, p1) if x["id"] == rid)["nome"] == "Merrow"


def test_d591_il_master_vede_tutta_la_catena(client, master, p1, p2, oste):
    rid = _vita(client, master, oste)
    _racconta(client, p1, rid, ("pg", ERIC), testo="Illeso")
    suo = next(x["id"] for x in _ricordi(client, p2, ERIC) if x["saputo"] is not None)
    _racconta(client, p2, suo, ("pg", CORAX), da=("pg", ERIC), testo="Morto")
    r = next(x for x in _ricordi(client, master, CORAX) if x["saputo"] is not None)
    assert r["testo"] == "Morto" and r["da"] == "Eric"
    assert [(x["chi"], x["testo"]) for x in r["catena"]] == [("Eric", "Illeso"), ("Kelvin", "100 su 100 HP")]


def test_d591_si_racconta_solo_un_ricordo_proprio_a_chi_si_conosce(client, master, p1, p2, oste):
    rid = _vita(client, master, oste)
    _racconta(client, p2, rid, ("pg", KELVIN), da=("pg", ERIC), atteso=422)   # il ricordo è di Kelvin
    _racconta(client, p2, rid, ("pg", ERIC), atteso=404)                      # il PG non è suo
    _racconta(client, p1, rid, ("pg", KELVIN), atteso=404)
    _racconta(client, p1, rid, ("npc", oste), atteso=404)                     # mai incontrato
    _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": oste, "pg": [KELVIN]}), 201)
    assert ("npc", oste) in {(x["tipo"], x["id"]) for x in _ok(client.get(f"{R}/ascoltatori?id={KELVIN}", headers=p1))}
    _racconta(client, p1, rid, ("npc", oste))
    assert _ricordi(client, master, oste, "npc")[0]["da"] == "Kelvin"         # D593: un PNG ricorda ciò che gli si dice


def test_d591_un_racconto_a_vuoto_o_una_missione_non_passano(client, master, p1, oste):
    rid = _vita(client, master, oste)
    _racconta(client, p1, rid, ("pg", ERIC), testo="  ", atteso=422)
    _racconta(client, p1, rid, ("pg", ERIC), nome=" ", atteso=422)
    with SessionLocal() as db:
        from app.models import Missione, Rarita
        m = Missione(titolo="Il granaio", creata_at=visione._ora(), rarita_id=db.scalars(select(Rarita)).first().id)
        db.add(m)
        db.flush()
        k = db.get(Character, KELVIN)
        r = Ricordo(portatore_id=k.portatore_id, di_missione_id=m.id, grado=3, nome=m.titolo, valore={}, ora=0, vista_fino=0,
                    fonte="master")
        db.add(r)
        db.commit()
        mid = r.id
    assert next(x for x in _ricordi(client, p1) if x["id"] == mid)["si_racconta"] is False
    assert "D267" in _racconta(client, p1, mid, ("pg", ERIC), atteso=422)["detail"]


def test_d591_un_racconto_non_si_confonde_con_cio_che_si_vede(client, master, p1, p2, oste):
    """Rivedere una cosa che si era sentita dire è un ricordo proprio; e chi l'ha vista non la rilegge come un racconto."""
    rid = _vita(client, master, oste)
    _racconta(client, p1, rid, ("pg", ERIC))
    _avanti(ERIC, 50)
    _vede(client, master, {"tipo": "npc", "id": oste}, campo="vita", chi=("pg", ERIC))
    sue = [x for x in _ricordi(client, p2, ERIC) if x["campo"] == "vita"]
    assert [x["saputo"] is None for x in sue] == [True, False]
    # sulla persona: i suoi, e ciò che si dice di chi ha un nome che lui gli conosce
    _racconta(client, p1, rid, ("pg", ERIC), nome="Orsino")
    di_lei = _ricordi(client, p2, ERIC, su_tipo="npc", su_id=oste)
    assert {x["nome"] for x in di_lei} == {"Merrow"} and len(di_lei) == 3


def test_d591_il_racconto_non_svela_di_chi_si_parla(client, master, p1, p2, oste):
    """Kelvin sa che Merrow è «Corvo» e lo chiama così; Eric conosce Merrow: il racconto non gli dice che è lui."""
    with SessionLocal() as db:
        a = PngAlias(npc_id=oste, nome="Corvo")
        db.add(a)
        db.commit()
        aid = a.id
    _vede(client, master, {"tipo": "alias", "id": aid})
    rid = _vita(client, master, oste)
    assert next(x for x in _ricordi(client, p1) if x["id"] == rid)["nome"] == "Corvo (Merrow)"
    _racconta(client, p1, rid, ("pg", ERIC), nome="Corvo")
    r = next(x for x in _ricordi(client, p2, ERIC) if x["saputo"] is not None)
    assert r["nome"] == "Corvo" and r["su"] is None
    assert r["id"] not in {x["id"] for x in _ricordi(client, p2, ERIC, su_tipo="npc", su_id=oste)}


def test_d591_raccontare_a_chi_vive_piu_avanti_avvisa_il_master(client, master, p1, oste):
    rid = _vita(client, master, oste)
    _avanti(ERIC, 1000)
    _racconta(client, p1, rid, ("pg", ERIC))
    with SessionLocal() as db:
        c, = [c for c in presenti.contatti(db) if c.su_pg_id == ERIC]
        assert (c.pg_id, c.altro_pg_id) == (KELVIN, ERIC)


def test_d591_chi_ascolta_lo_trova_fra_le_novita(client, master, p1, p2, oste):
    _ok(client.get(f"/api/novita?pg_id={ERIC}", headers=p2))
    rid = _vita(client, master, oste)
    _racconta(client, p1, rid, ("pg", ERIC))
    nuove = [x["testo"] for x in _ok(client.get(f"/api/novita?pg_id={ERIC}", headers=p2))["novita"]]
    assert nuove == ["Hai saputo: «Kelvin: Merrow, vita»"]
    # il Master toglie il racconto: nessuna novità dice che è sparito
    _ok(client.delete(f"{R}/{next(x['id'] for x in _ricordi(client, p2, ERIC) if x['saputo'] is not None)}", headers=master), 204)
    assert len(_ok(client.get(f"/api/novita?pg_id={ERIC}", headers=p2))["novita"]) == 1


# ---------------------------------------------------------------- un permesso o una notizia (D592)

def test_d592_una_notizia_lascia_solo_un_ricordo(client, master, p1, oste):
    npc = {"tipo": "npc", "id": oste}
    _notizia(client, master, ("pg", KELVIN), npc, campo="vita")
    r, = _ricordi(client, p1)
    assert (r["campo"], r["testo"], r["come"], r["da"]) == ("vita", "100 su 100 HP", "detto dal Master", None)
    with SessionLocal() as db:
        assert _permessi(db, oste) == []
        assert visione.grado(db, db.get(Character, KELVIN), db.get(Npc, oste), "vita") < visione.ESATTO
    # la dice un PNG, e può essere falsa
    _notizia(client, master, ("pg", KELVIN), npc, campo="vita", da=npc, testo="Non è mai stato meglio", ora=3)
    r = _ricordi(client, p1)[0]
    assert (r["testo"], r["da"], r["ora"], r["come"]) == ("Non è mai stato meglio", "Merrow", 3, "saputo da un altro")
    _notizia(client, master, ("pg", KELVIN), npc, atteso=422, campo="boh")
    _ok(client.post(f"{R}/notizie", headers=p1, json={"a": {"tipo": "pg", "id": KELVIN}, "dato": npc}), 403)


def test_d592_una_notizia_ha_il_grado_che_sceglie_il_master(client, master, p1, oste):
    npc = {"tipo": "npc", "id": oste}
    _notizia(client, master, ("pg", KELVIN), npc, campo="vita", grado=2)
    assert "su" not in _ricordi(client, p1)[0]["testo"]  # a parole, non «100 su 100»
    _notizia(client, master, ("pg", KELVIN), npc, grado=1)
    assert _ricordi(client, p1)[0]["campo"] == ""
    n = len(_ricordi(client, p1))
    _notizia(client, master, ("pg", KELVIN), npc, grado=4)
    assert {"vita", "livello"} <= {x["campo"] for x in _ricordi(client, p1)[:len(_ricordi(client, p1)) - n]}


def test_d592_chi_e_indietro_non_vede_cio_che_sara_rivelato_dopo(client, master, oste):
    """Un permesso dato a un'organizzazione: lo vede chi è arrivato a quel giorno."""
    npc = {"tipo": "npc", "id": oste}
    _avanti(ERIC, 1000)
    with SessionLocal() as db:
        ora = presenti.presente(db, db.get(Character, ERIC))
    v = _vede(client, master, npc, campo="abilita", chi=("organizzazione", _party()), dal=ora)
    assert (v["dal"], v["al"], v["vale"]) == (ora, None, False)

    def gradi():
        with SessionLocal() as db:
            return [visione.grado(db, db.get(Character, i), db.get(Npc, oste), "abilita") for i in (KELVIN, ERIC)]
    assert gradi() == [0, 3]
    _avanti(KELVIN, 1000)
    assert gradi() == [3, 3]


def test_d592_togliere_un_permesso_lo_chiude_e_i_ricordi_restano(client, master, p1, oste):
    npc = {"tipo": "npc", "id": oste}
    v = _vede(client, master, npc, campo="vita")
    _avanti(KELVIN, 100)
    _ok(client.delete(f"/api/visione/{v['id']}", headers=master), 204)
    riga, = _righe(client, master, oste)
    assert (riga["al"], riga["vale"]) == (v["dal"] + 100, False)
    with SessionLocal() as db:
        assert visione.grado(db, db.get(Character, KELVIN), db.get(Npc, oste), "vita") < visione.ESATTO
    assert [x["campo"] for x in _ricordi(client, p1)].count("vita") == 1  # D588
    # già finita: togliendola ancora sparisce
    _ok(client.delete(f"/api/visione/{v['id']}", headers=master), 204)
    assert _righe(client, master, oste) == []


def test_d592_un_permesso_nuovo_tiene_la_storia_di_quello_di_prima(client, master, oste):
    npc = {"tipo": "npc", "id": oste}
    a = _vede(client, master, npc, 3, "vita")
    _avanti(KELVIN, 100)
    b = _vede(client, master, npc, 1, "vita")
    righe = {x["id"]: (x["dal"] - a["dal"], x["al"], x["vale"]) for x in _righe(client, master, oste)}
    assert righe == {a["id"]: (0, b["dal"], False), b["id"]: (100, None, True)}
    with SessionLocal() as db:  # lo stesso grado non apre una riga nuova
        visione.rivela(db, db.get(Character, KELVIN), db.get(Npc, oste), "vita", 1, nota="di nuovo")
        assert len(_permessi(db, oste)) == 2


def test_d592_annulla_non_toglie_cio_che_il_master_ha_rivelato(client, master, oste):
    """Il presente torna indietro di un round: ciò che il Master ha rivelato nel frattempo vale da lì."""
    with SessionLocal() as db:
        k, n = db.get(Character, KELVIN), db.get(Npc, oste)
        presenti.avanza(db, [k], 60)
        v = visione.rivela(db, k, n, "vita", visione.ESATTO)
        presenti.indietro(db, [KELVIN], 6)
        assert v.dal == presenti.presente(db, k) and visione.grado(db, k, n, "vita") == visione.ESATTO
        presenti.avanza(db, [k], 6)
        visione.togli(db, v.id)
        presenti.indietro(db, [KELVIN], 6)
        assert visione.grado(db, k, n, "vita") < visione.ESATTO and _permessi(db, oste) == []


# ---------------------------------------------------------------- l'archivio di un'organizzazione (D593)

def _archivio(client, h, org: int, chi: int | None, atteso=200):
    r = _ok(client.get(f"{R}/archivi/{org}", headers=h, params={"chi": chi} if chi else {}), atteso)
    return r["voci"] if atteso == 200 else r


def test_d593_si_scorre_l_indice_e_leggere_lascia_un_ricordo(client, master, p1, p2, oste):
    org = _party()
    rid = _vita(client, master, oste)
    _racconta(client, p1, rid, ("organizzazione", org), testo="Quasi morto")
    assert [(x["letta"], x["testo"]) for x in _archivio(client, p1, org, KELVIN)] == [(True, "Quasi morto")]
    v, = _archivio(client, p2, org, ERIC)
    assert (v["nome"], v["campo_nome"], v["da"], v["letta"], v["testo"]) == ("Merrow", "Vita", "Kelvin", False, None)
    assert _ricordi(client, p2, ERIC) == []  # scorrere l'indice non è leggere
    for _ in range(2):
        letto = _ok(client.post(f"{R}/archivi/{org}/leggi", headers=p2, json={"chi": {"tipo": "pg", "id": ERIC}, "voci": [v["id"]]}))
        assert letto["voci"][0]["testo"] == "Quasi morto"
    r, = _ricordi(client, p2, ERIC)
    assert (r["testo"], r["da"], r["come"], r["archivio"]) == ("Quasi morto", "Kelvin", "letto in un archivio", letto["organizzazione"]["nome"])
    m, = _archivio(client, master, org, None)
    assert m["testo"] == "Quasi morto" and m["catena"][0]["chi"] == "Kelvin" and m["catena"][0]["testo"] != "Quasi morto"


def test_d593_chi_esce_tiene_cio_che_ha_letto(client, master, p1, p2, oste):
    org = _party()
    rid = _vita(client, master, oste)
    for t in ("Primo", "Secondo"):
        _racconta(client, p1, rid, ("organizzazione", org), testo=t)
    primo = next(x["id"] for x in _archivio(client, master, org, None) if x["testo"] == "Primo")
    _ok(client.post(f"{R}/archivi/{org}/leggi", headers=p2, json={"chi": {"tipo": "pg", "id": ERIC}, "voci": [primo]}))
    _di_nessun_gruppo(client, master, ERIC)
    _archivio(client, p2, org, ERIC, 404)
    _ok(client.post(f"{R}/archivi/{org}/leggi", headers=p2, json={"chi": {"tipo": "pg", "id": ERIC}, "voci": [primo]}), 404)
    assert [x["testo"] for x in _ricordi(client, p2, ERIC)] == ["Primo"]
    _ok(client.delete(f"{R}/{primo}", headers=master), 204)  # il Master toglie la voce, non ciò che si è letto
    assert [x["testo"] for x in _ricordi(client, p2, ERIC)] == ["Primo"]


def test_d593_deposita_e_legge_solo_chi_ne_fa_parte(client, master, p1, p2, oste):
    org = _party()
    rid = _vita(client, master, oste)
    _di_nessun_gruppo(client, master, KELVIN)
    _racconta(client, p1, rid, ("organizzazione", org), atteso=404)
    _archivio(client, p1, org, KELVIN, 404)
    _archivio(client, p1, org, ERIC, 404)   # non è il suo PG
    _archivio(client, p1, org, None, 404)   # tutto intero, solo il Master


def test_d593_chi_e_indietro_non_trova_cio_che_vi_sara_depositato_dopo(client, master, p1, p2, oste):
    org = _party()
    rid = _vita(client, master, oste)
    _avanti(KELVIN, 500)
    _racconta(client, p1, rid, ("organizzazione", org))
    assert _archivio(client, p2, org, ERIC) == []
    _avanti(ERIC, 500)
    assert len(_archivio(client, p2, org, ERIC)) == 1


def test_d593_una_notizia_a_un_organizzazione_va_nel_suo_archivio(client, master, p2, oste):
    org = _party()
    _notizia(client, master, ("organizzazione", org), {"tipo": "npc", "id": oste}, campo="livello")
    assert [x["campo_nome"] for x in _archivio(client, p2, org, ERIC)] == ["Livello"]
