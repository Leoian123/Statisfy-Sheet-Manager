"""Attrezzi e tecniche, il luogo in cui si lavora, e che cosa portano i materiali (D704, D705; REGOLE/crafting.md)."""
import pytest

from app import conti_lavoro as C, rules
from app.db import SessionLocal
from app.models import Character, Conoscenza
from test_lavoro import CAT, FORZA, LAV, banco, caso, fa, finito, gradino  # noqa: F401 (le fixture)
from test_oggetti_a import dai as dai_oggetto, nuovo
from test_passo7b import dai, nuova
from test_regni import citta, pezzo as voce_di_regno

G = gradino(FORZA)  # l'ambizione di una promessa sola (D708)


def der(chiave: str, valore: float, tipo: str = "somma") -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": chiave, "tipo": tipo, "valore": valore}


def tecnica(client, h, nome, *mods, usando=None) -> int:
    return nuova(client, h, "passiva", nome, modificatori=list(mods), **({"vale_usando_id": usando} if usando else {}))


def concede(client, h, tipo, fid, aid, **campi):
    fa(client, h, "put", f"/api/fonti/{tipo}/{fid}/concessioni",
       concessioni=[{"oggetto_id": aid, "vincolata": True, "vale_se": "si_trova", **campi}])


def porta(client, h, oid, *righe, atteso=200):
    return fa(client, h, "put", f"{CAT}/oggetti/{oid}/materiale", atteso,
              righe=[dict(zip(("cosa", "valore", "statistica_id"), r)) for r in righe])


def pezzi(client, h, lav) -> list[dict]:
    return fa(client, h, "get", f"{LAV}/{lav}")["pezzi"]


def sa(client, h, b, extra="") -> dict:
    return fa(client, h, "get", f"{LAV}/conoscenza?tipo=pg&id={b.pid}{extra}")


def definizione(client, h, oid) -> dict:
    return next(o for o in fa(client, h, "get", f"{CAT}/opere")["opere"] if o["id"] == oid)


def richiesti(o) -> dict:
    return {r["statistica_id"]: r["valore"] for r in o["requisiti"]}


def fatta(client, h, b, caso, pr, *pp) -> dict:
    return definizione(client, h, b.azione(finito(b, caso, pr, *pp)["id"], "concludi")["lavoro"]["opera_id"])


# ---------------------------------------------------------------- attrezzi e tecniche

def test_a_tool_helps_only_the_craft_it_is_for(client, master, banco):
    altra = nuova(client, master, "skill", "Cucire cuoio")
    dai(client, master, altra, pid=banco.pid, grado=6)
    a, b = banco.pezzo(), banco.pezzo("Presa stretta", abilita_id=altra)
    x = banco.apri(banco.progetto(a, b))["id"]
    prima = [p["prova"] for p in pezzi(client, master, x)]
    dai(client, master, tecnica(client, master, "Martello buono", der("velocita_lavoro", 105), usando=banco.abilita), pid=banco.pid)
    dopo = [p["prova"] for p in pezzi(client, master, x)]
    assert dopo[0]["secondi"] == pytest.approx(prima[0]["secondi"] / 2, abs=1)  # 105 (con la Forza) → 210
    assert dopo[0]["difficolta"] == prima[0]["difficolta"] and dopo[1] == prima[1]


def test_a_technique_lowers_only_what_is_beyond_the_wearer(client, master, banco):
    p = banco.pezzo()
    x = banco.apri(banco.progetto(p))["id"]
    peso = rules.regola("lavoro_difficolta_fascia")
    assert pezzi(client, master, x)[0]["prova"]["difficolta"] == pytest.approx(C.difficolta(G, 1), abs=0.05)
    t = tecnica(client, master, "Tempra a olio", der("sovrappiu_lavoro", -2), usando=banco.abilita)
    dai(client, master, t, pid=banco.pid)
    assert pezzi(client, master, x)[0]["prova"]["difficolta"] == pytest.approx(C.difficolta(G, 1, peso - 2), abs=0.05)
    alto = banco.apri(banco.progetto(p, nome="Per chi è alto", livello_richiesto=200))["id"]
    assert pezzi(client, master, alto)[0]["prova"]["difficolta"] == pytest.approx(C.difficolta(G, 5), abs=0.05)  # niente sovrappiù, niente sconto
    dai(client, master, tecnica(client, master, "Mani d'oro", der("sovrappiu_lavoro", -500)), pid=banco.pid)
    assert pezzi(client, master, x)[0]["prova"]["difficolta"] == pytest.approx(C.difficolta(G, G), abs=0.05)  # la base resta


def test_the_flaw_too_is_read_while_using_the_craft(client, master, banco, caso):
    p = banco.pezzo(difficolta=C.fisso(6) + C.dado(6)[0] + 10)  # il tiro più basso lo manca di 10
    lav = banco.apri(banco.progetto(p))["id"]
    banco.comincia(lav, p)
    caso(0.0, 0.99)
    banco.passa(lav, p)
    assert pezzi(client, master, lav)[0]["sotto_zero"]
    dai(client, master, tecnica(client, master, "Occhio al fuoco", der("rischio_difetto", 0, "imposta"), usando=banco.abilita), pid=banco.pid)
    banco.azione(lav, "finisci")
    assert not fa(client, master, "get", f"{LAV}/{lav}")["proposta"]["pezzi"][0]["difetto"]


# ---------------------------------------------------------------- il luogo

def test_the_workshop_counts_while_you_work_there_and_gives_nothing(client, master, banco):
    fucina = citta(client, master, "Fucina di Bram")["id"]
    mantice = tecnica(client, master, "Mantice grande", der("velocita_lavoro", 105), usando=banco.abilita)
    concede(client, master, "possedimento", fucina, mantice)
    p = banco.pezzo()
    pr = banco.progetto(p)
    fuori, dentro = banco.apri(pr), banco.apri(pr, possedimento_id=fucina)
    assert fuori["luogo"] is None and dentro["luogo"] == {"id": fucina, "nome": "Fucina di Bram"}
    assert dentro["pezzi"][0]["prova"]["secondi"] == pytest.approx(fuori["pezzi"][0]["prova"]["secondi"] / 2, abs=1)
    with SessionLocal() as db:
        from app import pg_abilita as PA
        assert PA.conosce(db, db.get(Character, banco.pid), mantice) is None
    # il Master lo sposta, e chi ha già quella passiva non la conta due volte
    r = fa(client, master, "put", f"{LAV}/{fuori['id']}/luogo", possedimento_id=fucina)["lavoro"]
    assert r["pezzi"][0]["prova"] == dentro["pezzi"][0]["prova"]
    dai(client, master, mantice, pid=banco.pid)
    assert pezzi(client, master, dentro["id"])[0]["prova"] == dentro["pezzi"][0]["prova"]
    r = fa(client, master, "put", f"{LAV}/{dentro['id']}/luogo", possedimento_id=None)["lavoro"]
    assert r["luogo"] is None and r["pezzi"][0]["prova"] == dentro["pezzi"][0]["prova"]  # adesso ce l'ha di suo


def test_the_kind_of_place_counts_too_and_who_lives_there_does_not(client, master, banco):
    luogo, tipo = citta(client, master, "Borgo dei Fabbri"), voce_di_regno(client, master, "tipo_possedimento", "Città")
    p = banco.pezzo()
    pr = banco.progetto(p)
    prima = banco.apri(pr, possedimento_id=luogo["id"])["pezzi"][0]["prova"]["secondi"]
    t = tecnica(client, master, "Fuoco sempre acceso", der("velocita_lavoro", 105))
    concede(client, master, "tipo_possedimento", tipo, t, vale_se="vive")
    assert banco.apri(pr, possedimento_id=luogo["id"])["pezzi"][0]["prova"]["secondi"] == prima
    concede(client, master, "tipo_possedimento", tipo, t)
    assert banco.apri(pr, possedimento_id=luogo["id"])["pezzi"][0]["prova"]["secondi"] == pytest.approx(prima / 2, abs=1)


def test_a_place_can_ask_a_grade(client, master, banco):
    """D703: ciò che un luogo dà può valere solo per chi ha un certo grado in un'abilità (Kelvin è fabbro al VI)."""
    fucina = citta(client, master, "Fucina di Bram")["id"]
    t = tecnica(client, master, "Forno a carbone", der("velocita_lavoro", 105))
    pr = banco.progetto(banco.pezzo())
    prima = banco.apri(pr)["pezzi"][0]["prova"]["secondi"]
    for da, atteso in ((7, prima), (6, prima / 2)):
        concede(client, master, "possedimento", fucina, t, se_abilita_id=banco.abilita, se_grado_da=da)
        assert banco.apri(pr, possedimento_id=fucina)["pezzi"][0]["prova"]["secondi"] == pytest.approx(atteso, abs=1)


def test_the_player_picks_only_a_place_they_know(client, master, p1, banco):
    from app import visione
    from app.models import Possedimento
    fucina = citta(client, master, "Fucina di Bram")["id"]
    p = banco.pezzo()
    pr = banco.progetto(p)
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=pr, come="ricetta")
    assert fucina not in {x["id"] for x in sa(client, p1, banco)["luoghi"]}
    banco.apri(pr, 404, h=p1, possedimento_id=fucina)
    fa(client, p1, "get", f"{LAV}/conoscenza?tipo=pg&id={banco.pid}&luogo={fucina}", 404)
    lav = banco.apri(pr, h=p1)["id"]
    fa(client, p1, "put", f"{LAV}/{lav}/luogo", 403, possedimento_id=None)
    fa(client, master, "put", f"{LAV}/{lav}/luogo", possedimento_id=fucina)
    assert fa(client, p1, "get", f"{LAV}/{lav}")["luogo"] == {"id": fucina, "nome": "????"}
    with SessionLocal() as db:
        visione.rivela(db, db.get(Character, banco.pid), db.get(Possedimento, fucina), "", 1)
        db.commit()
    assert {"id": fucina, "nome": "Fucina di Bram", "produce": []} in sa(client, p1, banco)["luoghi"]
    assert banco.apri(pr, h=p1, possedimento_id=fucina)["luogo"]["nome"] == "Fucina di Bram"


def test_a_recipe_is_faster_in_a_workshop(client, master, banco):
    fucina = citta(client, master, "Fucina di Bram")["id"]
    concede(client, master, "possedimento", fucina, tecnica(client, master, "Mantice grande", der("velocita_lavoro", 105)))
    pr = banco.progetto(banco.pezzo())
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=pr, come="ricetta")
    fuori, dentro = sa(client, master, banco), sa(client, master, banco, f"&luogo={fucina}")
    assert dentro["progetti"][0]["secondi"] < fuori["progetti"][0]["secondi"]
    r = banco.apri(pr, bottone=True, possedimento_id=fucina)
    assert r["stato"] == "concluso" and r["fine_ora"] - r["inizio_ora"] == dentro["progetti"][0]["secondi"]


# ---------------------------------------------------------------- che cosa portano i materiali

def test_what_a_material_can_bring_is_checked(client, master, p1, banco):
    r = porta(client, master, banco.ferro, ("danno", 5), ("requisito", 10, banco.forza), ("valore_percento", 400))
    assert [x["testo"] for x in r["righe"]] == ["Danno +5", "Forza richiesta +10", "Valore +400%"]
    for righe in ([("danno", 0)], [("requisito", 5)], [("danno", 1), ("danno", 2)], [("statistica", 5, banco.ferro)]):
        porta(client, master, banco.ferro, *righe, atteso=422)
    assert len(fa(client, master, "get", f"{CAT}/oggetti/{banco.ferro}/materiale")["righe"]) == 3
    fa(client, p1, "get", f"{CAT}/oggetti/{banco.ferro}/materiale", 403)
    assert porta(client, master, banco.ferro)["righe"] == []


def test_the_rows_add_up_once_per_unit(client, master, banco, caso):
    """La tabella dell'autore (D677): ferro, stagno e argento insieme fanno −5, +3, +32, × 5 e −2."""
    from test_passo8 import stat_id
    des = stat_id(client, master, "DEX")
    stagno, argento = (nuovo(client, master, nome=n, impilabile=True, valore=1)["id"] for n in ("Stagno da bottega", "Argento da bottega"))
    for m in (stagno, argento):
        dai_oggetto(client, master, m, "pg", banco.pid, 5)
    base = nuovo(client, master, nome="Spada cara", slot=[["manoPrincipale"]], danno_base=10, durabilita_max=30, valore=100,
                 requisiti=[{"statistica_id": banco.forza, "valore": 20}])["id"]
    p = banco.pezzo(materiali=[{"oggetto_id": m, "quantita": 1} for m in (banco.ferro, stagno, argento)])
    prima = fatta(client, master, banco, caso, banco.progetto(p, oggetto_id=base), p)
    porta(client, master, banco.ferro, ("danno", 5), ("requisito", 10, banco.forza))
    porta(client, master, stagno, ("danno", -10), ("requisito", -7, banco.forza), ("requisito", 2, des))
    porta(client, master, argento, ("requisito", 30, des), ("valore_percento", 400), ("durabilita", -2))
    dai_oggetto(client, master, banco.ferro, "pg", banco.pid, 5)
    dopo = fatta(client, master, banco, caso, banco.progetto(p, nome="Di lega", oggetto_id=base), p)
    assert dopo["danno_base"] == pytest.approx(prima["danno_base"] - 5) and dopo["durabilita_max"] == 28
    assert richiesti(dopo) == {banco.forza: 23, des: 32} and dopo["valore"] == 500
    assert dopo["rarita"] == prima["rarita"]  # fuori dal limite e dalla rarità


def test_what_is_not_there_does_not_appear(client, master, banco, caso):
    from test_passo8 import stat_id
    des = stat_id(client, master, "DEX")
    borsa = nuovo(client, master, nome="Borsa")["id"]
    porta(client, master, banco.ferro, ("danno", 5), ("durabilita", 5), ("requisito", -9, des), ("statistica", 1.5, banco.forza))
    p = banco.pezzo("Fibbia", effetti=[{"cosa": "statistica", "statistica_id": banco.forza, "valore": 2}])
    o = fatta(client, master, banco, caso, banco.progetto(p, oggetto_id=borsa), p)
    assert o["danno_base"] is None and o["durabilita_max"] is None and o["requisiti"] == []
    assert [(s["statistica_id"], s["valore"]) for s in o["statistiche"]] == [(banco.forza, 5)]  # 2 + 1,5 × 2


def test_many_copies_share_the_material(client, master, banco, caso):
    porta(client, master, banco.ferro, ("danno", 10))
    p = banco.pezzo(effetti=[{"cosa": "danno", "valore": 50}])
    uno = fatta(client, master, banco, caso, banco.progetto(p), p)
    quattro = fatta(client, master, banco, caso, banco.progetto(p, nome="Quattro lame", quanti=4), p)
    assert uno["danno_base"] == 70 and quattro["danno_base"] == 55


def test_the_system_uses_the_rows_and_the_player_reads_them_only_after_succeeding(client, master, p1, banco, caso):
    porta(client, master, banco.ferro, ("danno", 5), ("requisito", 300, banco.forza))
    p = banco.pezzo()
    pr = banco.progetto(p)
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=pr, come="preset")
    lav = banco.apri(pr, h=p1)
    assert lav["pezzi"][0]["prova"]["difficolta"] == pytest.approx(C.difficolta(G, 1), abs=0.05)  # non svela che chiederà 600 di Forza
    lav = finito(banco, caso, pr, p)
    assert sa(client, p1, banco)["materiali"] == [] and "richiesta +300" not in client.get(f"{LAV}/{lav['id']}", headers=p1).text
    prop = fa(client, master, "get", f"{LAV}/{lav['id']}")["proposta"]["materiali"]
    assert prop == [{"oggetto_id": banco.ferro, "nome": "Ferro da bottega", "quantita": 2, "righe": ["Danno +5", "Forza richiesta +300"]}]
    r = banco.azione(lav["id"], "concludi")
    assert any("ora sa che cosa porta «Ferro da bottega»" in n for n in r["note"])
    assert richiesti(definizione(client, master, r["lavoro"]["opera_id"])) == {banco.forza: 600}
    assert sa(client, p1, banco)["materiali"][0]["righe"] == ["Danno +5", "Forza richiesta +300"]
    porta(client, master, banco.ferro, ("danno", 7))  # legge ciò che c'è scritto adesso; l'opera resta com'è nata
    assert sa(client, p1, banco)["materiali"][0]["righe"] == ["Danno +7"]
    assert richiesti(definizione(client, master, r["lavoro"]["opera_id"])) == {banco.forza: 600}


def test_who_fails_learns_nothing(client, master, banco, caso):
    porta(client, master, banco.ferro, ("danno", 5))
    p = banco.pezzo()
    lav = finito(banco, caso, banco.progetto(p), p)
    banco.azione(lav["id"], "concludi", pezzi=[{"pezzo_id": p, "riuscito": False}])
    assert sa(client, master, banco)["materiali"] == []


def test_the_master_can_tell_and_take_back(client, master, p1, banco):
    porta(client, master, banco.ferro, ("danno", 5))
    r = fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, materiale_id=banco.ferro)
    assert [m["nome"] for m in r["materiali"]] == ["Ferro da bottega"] == [m["nome"] for m in sa(client, p1, banco)["materiali"]]
    assert client.delete(f"{LAV}/conoscenza/{r['materiali'][0]['conoscenza_id']}", headers=master).status_code == 204
    assert sa(client, p1, banco)["materiali"] == []
    fa(client, master, "post", f"{LAV}/conoscenza", 422, portatore={"tipo": "pg", "id": banco.pid}, materiale_id=banco.ferro,
       pezzo_id=banco.pezzo())


def test_a_recipe_carries_the_rows_even_with_plain_pieces(client, master, banco):
    porta(client, master, banco.ferro, ("danno", 5))
    p = banco.pezzo("Lucidata", effetti=[])
    pr = banco.progetto(p)
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=pr, come="ricetta")
    r = banco.apri(pr, bottone=True)
    assert r["opera_id"] != banco.base and definizione(client, master, r["opera_id"])["danno_base"] == 20
    assert sa(client, master, banco)["materiali"]
    with SessionLocal() as db:
        assert db.query(Conoscenza).filter_by(materiale_id=banco.ferro).one().lavoro_id == r["id"]


def test_revision_0171_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)
    with eng.begin() as c:
        c.execute(text("INSERT INTO derivata (chiave, nome, formato, fonte, ordine, prima_delle_rigenerazioni, coda_formula, "
                       "coda_spiegazione, nota, parametri, formula) SELECT 'altra', 'Altra', 'int', '', 1, 0, '', '', '', '{}', '{}' "
                       "WHERE NOT EXISTS (SELECT 1 FROM derivata)"))
    for verso, rev, c_e in (("downgrade", "0170", False), ("upgrade", "0171", True), ("downgrade", "0170", False)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
            assert c.scalar(text("SELECT count(*) FROM derivata WHERE chiave = 'sovrappiu_lavoro'")) == int(c_e)
        i = inspect(eng)
        assert ("materiale_riga" in i.get_table_names()) is c_e
        assert ("possedimento_id" in {x["name"] for x in i.get_columns("lavoro")}) is c_e
        assert ("materiale_id" in {x["name"] for x in i.get_columns("conoscenza")}) is c_e
    eng.dispose()
