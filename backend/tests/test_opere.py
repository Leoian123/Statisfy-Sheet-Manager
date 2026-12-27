"""Le opere: gli oggetti creati da qualcuno (D682, D647, D648, D649, D665, D673; docs/migrazione/REGOLE/oggetti.md).

- un'opera è un oggetto nuovo copiato dalla base, con i suoi numeri; la base non cambia;
- due opere possono avere lo stesso nome; non stanno nell'elenco del catalogo, nell'export, fra ciò che si concede;
- il difetto toglie un gradino in lettura e concede la sua passiva; tolto, torna la qualità di prima;
- rielaborare cambia una copia sola, e ciò che era già stato consegnato non si consegna di nuovo (D173);
- i requisiti vietano (D649), anche dopo una rielaborazione;
- la revisione 0158 avanti e indietro."""
from sqlalchemy import func, select

from app import catalogo, catalogo_json, oggetti, qualita as QU, registro
from app import status_copia as SC
from app.db import SessionLocal
from app.models import DonoStatistica, Movimento, Oggetto, OggettoIstanza, Opera, Voce
from test_oggetti_a import CAT, dai, istanze, nuovo, sezione
from test_oggetti_b import comportamenti, copia, indossa, passiva, possiede, una
from test_passo7b import scheda
from test_passo8 import pg_id, stat_id

OP = "/api/catalogo/opere"


def scala(client, h) -> dict[str, int]:
    return {q["nome"]: q["id"] for q in client.get("/api/catalogo/qualita", headers=h).json()["qualita"]}


def opera(client, h, atteso=201, **corpo) -> dict:
    r = client.post(OP, json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    out = r.json()
    return next(o for o in out["opere"] if o["id"] == out["id"]) if atteso == 201 else out


def rielabora(client, h, iid, atteso=200, **corpo) -> dict:
    r = client.post(f"/api/oggetti/istanze/{iid}/rielabora", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def base(client, h, nome="Spada da opera", **campi) -> int:
    return nuovo(client, h, nome=nome, **{"slot": [["manoPrincipale"]], "danno_base": 20, "durabilita_max": 40,
                                         **campi})["id"]


def test_the_scale_starts_with_six_steps_and_the_master_changes_it(client, master, p1):
    voci = client.get("/api/catalogo/qualita", headers=master).json()["qualita"]
    assert [q["nome"] for q in voci] == ["Scadente", "Povero", "Base", "Buono", "Eccelso", "Capolavoro"]
    assert voci[0]["punti_minimi"] == -2 and voci[1]["punti_minimi"] == 0
    assert [q["punti_minimi"] for q in voci] == sorted(q["punti_minimi"] for q in voci)
    assert [q["moltiplicatore"] for q in voci] == sorted(q["moltiplicatore"] for q in voci)
    r = client.post("/api/catalogo/qualita", json={"nome": "Leggendaria", "punti_minimi": 20, "moltiplicatore": 2},
                    headers=master).json()
    assert r["qualita"][-1]["nome"] == "Leggendaria"
    r = client.patch(f"/api/catalogo/qualita/{r['id']}", json={"sposta": -1}, headers=master).json()
    assert [q["nome"] for q in r["qualita"]][-2:] == ["Leggendaria", "Capolavoro"]
    assert client.get("/api/catalogo/qualita", headers=p1).status_code == 403
    assert client.get(OP, headers=p1).status_code == 403


def test_a_work_copies_its_base_and_changes_only_itself(client, master):
    pid = pg_id(client, master, "Kelvin")
    str_id = stat_id(client, master, "STR")
    vista = passiva(client, master, "Filo di prova", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                      "tipo": "somma", "valore": 5})
    b = base(client, master)
    comportamenti(client, master, b, concessioni=[{"oggetto_id": vista, "vincolata": True}],
                  statistiche=[{"statistica_id": str_id, "valore": 2, "vincolata": True}])
    q = scala(client, master)
    prima = next(o for o in sezione(client, master)["oggetti"] if o["id"] == b)
    o = opera(client, master, base_id=b, nome="Alba di Kelvin", danno_base=89,
              promesse=[{"promessa": "Lama più leggera, bilanciata meglio", "qualita_id": q["Buono"], "potenza": 12},
                        {"promessa": "Affilata", "qualita_id": q["Eccelso"]}],
              fatta_da={"tipo": "pg", "id": pid}, portatore={"tipo": "pg", "id": pid})
    assert (o["danno_base"], o["durabilita_max"], o["slot"]) == (89, 40, [["manoPrincipale"]])
    assert [c["oggetto_id"] for c in o["concessioni"]] == [vista] and o["statistiche"][0]["valore"] == 2
    assert o["opera"]["base_id"] == b and o["opera"]["fatta_da"]["nome"] == "Kelvin"
    assert o["opera"]["qualita"]["nome"] == "Buono"  # la più bassa fra le promesse (D665)
    assert next(x for x in sezione(client, master)["oggetti"] if x["id"] == b) == prima
    [x] = [x for x in istanze(client, master, "pg", pid) if x["oggetto_id"] == o["id"]]
    assert x["nome"] == "Alba di Kelvin" and "fatta_da" not in {k for k, v in x["opera"].items() if v is not None}


def test_two_works_can_share_a_name_and_stay_out_of_the_catalogue(client, master):
    b = base(client, master, "Spada da catalogo")
    uno, due = opera(client, master, base_id=b), opera(client, master, base_id=b)  # lo stesso nome della base
    assert uno["id"] != due["id"] and uno["nome"] == due["nome"] == "Spada da catalogo"
    sez = sezione(client, master)
    fuori = {uno["id"], due["id"]}
    assert not fuori & {o["id"] for o in sez["oggetti"]}
    assert not fuori & {o["id"] for o in sez["concedibili"]["oggetti"]}
    r = client.patch(f"{CAT}/{due['id']}", json={"nome": "Spada da catalogo bis"}, headers=master)
    assert r.status_code == 200
    with SessionLocal() as db:
        assert not fuori & {v["id"] for v in catalogo_json.esporta(db)["voci"]}
        assert catalogo.trova(db, "oggetto", "Spada da catalogo").id == b  # un nome indica l'oggetto del catalogo
        assert catalogo.trova(db, "oggetto", "Spada da catalogo bis") is None
        assert not fuori & {v.id for v in catalogo.cerca(db, "Spada da catalogo")}
        assert db.get(Voce, due["id"]).nome == "Spada da catalogo bis"
    # una voce del catalogo non concede un'opera: è del tavolo
    comportamenti(client, master, b, atteso=422, concessioni=[{"oggetto_id": uno["id"], "vincolata": False}])


def test_a_flaw_lowers_one_step_and_grants_its_passive_until_removed(client, master):
    pid = pg_id(client, master, "Kelvin")
    q = scala(client, master)
    crepa = passiva(client, master, "Crepa nella lama", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                         "tipo": "somma", "valore": -5})
    o = opera(client, master, base_id=base(client, master, "Spada con crepa"), portatore={"tipo": "pg", "id": pid},
              promesse=[{"promessa": "Robusta", "qualita_id": q["Buono"], "difetto_id": crepa}])
    p = o["opera"]["promesse"][0]
    assert (p["qualita"]["nome"], p["qualita_senza_difetto"]["nome"]) == ("Base", "Buono")
    [iid] = [x["id"] for x in istanze(client, master, "pg", pid) if x["oggetto_id"] == o["id"]]
    assert possiede(pid, crepa) == []
    indossa(client, master, pid, iid)
    assert len(possiede(pid, crepa)) == 1
    comportamenti(client, master, o["id"], concessioni=[])  # riscrivere ciò che dà non toglie il difetto
    assert len(possiede(pid, crepa)) == 1
    r = client.patch(f"{OP}/{o['id']}", json={"promesse": [{"promessa": "Robusta", "qualita_id": q["Buono"]}]},
                     headers=master).json()
    assert next(x for x in r["opere"] if x["id"] == o["id"])["opera"]["qualita"]["nome"] == "Buono"
    assert possiede(pid, crepa) == []
    # sotto il gradino più basso si rompe: una promessa così non si scrive (D687)
    r = client.patch(f"{OP}/{o['id']}", json={"promesse": [{"promessa": "Robusta", "qualita_id": q["Scadente"],
                                                           "difetto_id": crepa}]}, headers=master)
    assert r.status_code == 422 and "si rompe" in r.text


def test_a_flaw_lowers_the_rarity_too_and_gives_it_back(client, master):
    q = scala(client, master)
    crepa = passiva(client, master, "Crepa che si nota", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                          "tipo": "somma", "valore": -5})
    righe = [{"promessa": "Robusta", "qualita_id": q["Buono"]}]
    guasta = [{**righe[0], "difetto_id": crepa}]

    def rarita(oid, promesse):
        r = client.patch(f"{OP}/{oid}", json={"promesse": promesse}, headers=master).json()
        return next(x for x in r["opere"] if x["id"] == oid)["rarita"]
    o = opera(client, master, base_id=base(client, master, "Spada rara", rarita="raro"), promesse=guasta)
    assert o["rarita"] == "non_comune" and rarita(o["id"], righe) == "raro" and rarita(o["id"], guasta) == "non_comune"
    # dalla più bassa non si scende, e tolto il difetto non si guadagna un gradino
    o = opera(client, master, base_id=base(client, master, "Spada comune", rarita="comune"), promesse=guasta)
    assert o["rarita"] == "comune" and rarita(o["id"], righe) == "comune"


def test_a_work_is_worth_its_lowest_promise(client, master):
    q = scala(client, master)
    o = opera(client, master, base_id=base(client, master, "Spada a due promesse"),
              promesse=[{"promessa": "Robusta", "qualita_id": q["Capolavoro"]}, {"promessa": "Leggera", "qualita_id": q["Base"]}])
    assert o["opera"]["qualita"]["nome"] == "Base"  # D665


def test_what_is_not_a_promise_or_a_flaw_is_refused(client, master):
    b, q = base(client, master, "Spada rifiutata"), scala(client, master)
    attiva = next(u["id"] for u in sezione(client, master)["usi"])
    opera(client, master, 422, base_id=b, promesse=[{"promessa": "Affilata", "qualita_id": b}])
    opera(client, master, 422, base_id=b, promesse=[{"promessa": " ", "qualita_id": q["Base"]}])
    opera(client, master, 422, base_id=b, promesse=[{"promessa": "Affilata", "qualita_id": q["Base"],
                                                     "difetto_id": attiva}])
    crepa = passiva(client, master, "Crepa doppia")
    opera(client, master, 422, base_id=b, promesse=[{"promessa": t, "qualita_id": q["Base"], "difetto_id": crepa}
                                                    for t in ("Affilata", "Robusta")])
    assert client.get(OP, headers=master).json()["opere"] == [] or \
        all(o["nome"] != "Spada rifiutata" for o in client.get(OP, headers=master).json()["opere"])
    assert client.patch(f"{OP}/{b}", json={"promesse": []}, headers=master).status_code == 404


def test_reworking_changes_one_copy_only(client, master):
    pid = pg_id(client, master, "Kelvin")
    b = base(client, master, "Dardo da rielaborare", impilabile=True, slot=[])
    pila = dai(client, master, b, "pg", pid, 5)["ids"][0]
    r = rielabora(client, master, pila, nome="Dardo di Kelvin", danno_base=33)
    mie = {x["oggetto_id"]: x for x in istanze(client, master, "pg", pid) if x["oggetto_id"] in (b, r["oggetto_id"])}
    assert mie[b]["quantita"] == 4 and mie[r["oggetto_id"]]["quantita"] == 1
    # di nuovo sulla copia rielaborata: un'opera nuova, la base resta quella del catalogo (D683)
    r2 = rielabora(client, master, r["id"], danno_base=40)
    with SessionLocal() as db:
        assert db.get(Opera, r2["oggetto_id"]).base_id == b
        assert db.get(Oggetto, r["oggetto_id"]).danno_base == 33 and db.get(Oggetto, r2["oggetto_id"]).danno_base == 40
        assert not registro.squilibri(db)
        cause = set(db.scalars(select(Movimento.causa).where(Movimento.oggetto_id == r2["oggetto_id"])))
        assert cause == {"rettifica"}


def test_a_reworked_item_does_not_deliver_twice(client, master):
    """D173, D651: ciò che la copia ha già consegnato per sempre non si consegna di nuovo, e ciò che era donato resta."""
    pid, str_id = pg_id(client, master, "Kelvin"), stat_id(client, master, "STR")
    q = scala(client, master)
    s0 = scheda(client, master, pid)["totals"]["STR"]
    dono = nuovo(client, master, nome="Moneta del dono")["id"]
    oid, iid = una(client, master, "Anello del dono", pid, slot=[["anello1"]])
    comportamenti(client, master, oid, statistiche=[{"statistica_id": str_id, "valore": 5, "vincolata": False}],
                  concessioni=[{"oggetto_id": dono, "vincolata": False}])
    indossa(client, master, pid, iid)
    assert scheda(client, master, pid)["totals"]["STR"] == s0 + 5
    r = rielabora(client, master, iid, promesse=[{"promessa": "Più leggero", "qualita_id": q["Buono"]}])
    x = copia(client, master, pid, r["id"])
    assert x["indossata"] == ["anello1"] and x["opera"]["qualita"]["nome"] == "Buono"
    assert scheda(client, master, pid)["totals"]["STR"] == s0 + 5
    assert sum(x["quantita"] for x in istanze(client, master, "pg", pid) if x["oggetto_id"] == dono) == 1
    r = rielabora(client, master, r["id"], nome="Anello del dono, di nuovo")  # e nemmeno la volta dopo
    assert scheda(client, master, pid)["totals"]["STR"] == s0 + 5
    with SessionLocal() as db:
        assert db.scalar(select(func.sum(DonoStatistica.valore)).where(
            DonoStatistica.statistica_id == str_id, DonoStatistica.fonte_id.in_([oid, r["oggetto_id"]]))) == 5


def test_a_higher_requirement_sends_the_reworked_item_to_the_bag(client, master):
    pid, str_id = pg_id(client, master, "Kelvin"), stat_id(client, master, "STR")
    s0 = scheda(client, master, pid)["totals"]["STR"]
    _, iid = una(client, master, "Mazza pesante", pid, slot=[["manoPrincipale"]])
    indossa(client, master, pid, iid)
    r = rielabora(client, master, iid, danno_base=60, requisiti=[{"statistica_id": str_id, "valore": s0 + 20}])
    assert copia(client, master, pid, r["id"])["indossata"] == [] and any("borsa" in n for n in r["note"])
    r = rielabora(client, master, r["id"], requisiti=[{"statistica_id": str_id, "valore": s0}])
    indossa(client, master, pid, r["id"])


def test_the_durability_follows_the_new_maximum(client, master):
    pid = pg_id(client, master, "Kelvin")
    _, iid = una(client, master, "Scudo logoro", pid, durabilita_max=40)
    assert copia(client, master, pid, rielabora(client, master, iid, durabilita_max=60)["id"])["durabilita"] == 60
    iid = next(x["id"] for x in istanze(client, master, "pg", pid) if x["durabilita_max"] == 60)
    with SessionLocal() as db:
        oggetti.metti_status(db, iid, min(SC.con_flag(db, "soglia_durabilita")), stack=30)
        db.commit()
    r = rielabora(client, master, iid, durabilita_max=20)
    assert copia(client, master, pid, r["id"])["durabilita"] == 20


def test_starting_gear_without_its_requirements_stays_in_the_bag(client, master):
    """D649, D485: la dotazione di partenza che non si può ancora equipaggiare resta in borsa, e lo si dice."""
    from app import oggetti as OG
    pid, str_id = pg_id(client, master, "Kelvin"), stat_id(client, master, "STR")
    _, iid = una(client, master, "Elmo troppo pesante", pid, slot=[["testa"]],
                 requisiti=[{"statistica_id": str_id, "valore": 9999}])
    with SessionLocal() as db:
        note: list[str] = []
        assert OG.indossa_se_libero(db, db.get(OggettoIstanza, iid), note=note) is False
        assert "Elmo troppo pesante" in note[0]


def test_a_flaw_step_skips_archived_steps():
    s = [{"id": 1, "archiviata": False}, {"id": 2, "archiviata": True}, {"id": 3, "archiviata": False}]
    assert (QU.sotto(s, 3), QU.sotto(s, 1)) == (1, 1)


def test_the_revision_goes_forward_and_back(tmp_path):
    """Un DB che ha già un catalogo riceve le cinque qualità; all'indietro spariscono, e avanti tornano."""
    from alembic import command
    from sqlalchemy import create_engine, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()

    def tipi():
        with eng.connect() as c:
            return c.execute(text("SELECT count(*) FROM voce WHERE tipo = 'qualita'")).scalar()
    assert tipi() == 0  # vuoto: le qualità le porta il seme
    sposta("downgrade", "0157")
    with eng.begin() as c:
        c.execute(text("INSERT INTO voce (tipo, nome, nome_norm) VALUES ('oggetto', 'Spada', 'spada')"))
    for _ in range(2):
        sposta("upgrade", "0158")
        assert tipi() == 5
        sposta("downgrade", "0157")
        assert tipi() == 0
    eng.dispose()
