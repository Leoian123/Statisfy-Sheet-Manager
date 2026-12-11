"""D489: l'accesso ai regni alla creazione (aperto, consigliato, chiuso con il motivo, nascosto come «????») e la carta
del regno. D490: gli avvisi per le combinazioni poco adatte, scritti dal Master e letti creando un PG (revisione
0113)."""
import pytest

from conftest import id_classe, id_regno

R = "/api/regni"
A = "/api/avvisi-combinazione"


def pg(nome: str, regno: str, classe: str = "Chierico") -> dict:
    return {"name": nome, "classe_id": id_classe(classe), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
            "regno_id": id_regno(regno)}


def accesso(client, master, chiave, valore, **altro):
    r = client.patch(f"{R}/{id_regno(chiave)}", json={"accesso": valore, **altro}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


# ---------------------------------------------------------------- D489: l'accesso e la carta

def test_i_regni_partono_aperti_e_senza_carta(client, master, p1):
    partenza = client.get(f"{R}/partenza", headers=p1).json()
    assert partenza and all(x["accesso"] == "aperto" and x["id"] for x in partenza)
    v = next(x for x in partenza if x["nome"] == "Valeria")
    assert (v["stile"], v["atmosfera"], v["adatto_a"], v["colore"], v["icona"], v["motivo"]) == ("",) * 6
    d = client.get(f"{R}/{id_regno('valeria')}", headers=master).json()
    assert d["accesso"] == "aperto" and d["stile"] == ""


def test_il_master_scrive_la_carta_e_l_accesso(client, master):
    d = accesso(client, master, "frostland", "chiuso", motivo="  solo   ghiaccio ", stile="Sopravvivenza",
                atmosfera="Il freddo non perdona.", adatto_a="chi ama le sfide dure", colore="#7FB2D9", icona="stella")
    assert (d["accesso"], d["motivo"], d["stile"], d["colore"], d["icona"]) == (
        "chiuso", "solo ghiaccio", "Sopravvivenza", "#7fb2d9", "stella")
    for corpo in ({"accesso": "sbarrato"}, {"accesso": None}, {"colore": "azzurro"}, {"icona": "drago"},
                  {"stile": "x" * 41}, {"motivo": "x" * 201}):
        r = client.patch(f"{R}/{id_regno('frostland')}", json=corpo, headers=master)
        assert r.status_code == 422, corpo
    # null o vuoto = non ancora scritto
    d = client.patch(f"{R}/{id_regno('frostland')}", json={"stile": None, "icona": ""}, headers=master).json()
    assert (d["stile"], d["icona"], d["colore"]) == ("", "", "#7fb2d9")


def test_un_regno_nuovo_nasce_con_la_sua_carta(client, master):
    r = client.post(R, json={"nome": "Isole Brune", "accesso": "consigliato", "stile": "Esplorazione",
                             "icona": "foglia"}, headers=master)
    assert r.status_code == 201, r.text
    assert (r.json()["accesso"], r.json()["stile"], r.json()["icona"]) == ("consigliato", "Esplorazione", "foglia")
    assert client.post(R, json={"nome": "Isole Grigie"}, headers=master).json()["accesso"] == "aperto"
    assert client.post(R, json={"nome": "Isole Rosse", "icona": "drago"}, headers=master).status_code == 422


def test_un_giocatore_non_scrive_l_accesso(client, p1):
    r = client.patch(f"{R}/{id_regno('valeria')}", json={"accesso": "chiuso"}, headers=p1)
    assert r.status_code == 403


def test_chiuso_si_vede_con_il_motivo_e_non_si_sceglie(client, master, p2):
    accesso(client, master, "frostland", "chiuso", motivo="solo ghiaccio")
    f = next(x for x in client.get(f"{R}/partenza", headers=p2).json() if x["nome"] == "Frostland")
    assert (f["accesso"], f["motivo"]) == ("chiuso", "solo ghiaccio")
    r = client.post("/api/characters", json=pg("Gelo", "frostland"), headers=p2)
    assert r.status_code == 422
    assert r.json()["detail"] == "Non si può partire da Frostland, chiuso dal Master: solo ghiaccio."
    # il Master riapre: si sceglie
    accesso(client, master, "frostland", "consigliato")
    assert client.post("/api/characters", json=pg("Gelo", "frostland"), headers=p2).status_code == 201


def test_nascosto_e_un_posto_senza_nome_e_non_si_sceglie(client, master, p2):
    accesso(client, master, "abyssos", "nascosto", stile="Abissi", atmosfera="Laggiù.")
    elenco = client.get(f"{R}/partenza", headers=p2).json()
    assert "Abyssos" not in str(elenco) and "Abissi" not in str(elenco) and "Laggiù" not in str(elenco)
    nascosti = [x for x in elenco if x["accesso"] == "nascosto"]
    assert nascosti == [{"id": None, "nome": None, "descrizione": "", "opportunita": "", "accesso": "nascosto",
                         "motivo": "", "stile": "", "atmosfera": "", "adatto_a": "", "colore": "", "icona": ""}]
    assert elenco[-1]["accesso"] == "nascosto"  # in fondo: l'ordine alfabetico non dice il nome
    # alla creazione risponde come un regno che non c'è (il nome non si rivela)
    r = client.post("/api/characters", json=pg("Abisso", "abyssos"), headers=p2)
    assert r.status_code == 422 and r.json()["detail"] == "Regno inesistente."
    # il Master vede tutto
    m = next(x for x in client.get(f"{R}/partenza", headers=master).json() if x["accesso"] == "nascosto")
    assert (m["id"], m["nome"], m["stile"]) == (id_regno("abyssos"), "Abyssos", "Abissi")


def test_il_master_crea_un_pg_solo_in_un_regno_sceglibile(client, master):
    """La regola della creazione vale per tutti: il Master che vuole un PG in un regno chiuso lo apre, o cambia il
    regno del PG dopo (`PATCH /api/characters/{id}`)."""
    accesso(client, master, "frostland", "chiuso")
    r = client.post("/api/characters", json=pg("Brina", "frostland"), headers=master)
    assert r.status_code == 422 and r.json()["detail"] == "Non si può partire da Frostland, chiuso dal Master."


# ---------------------------------------------------------------- D490: gli avvisi

def test_gli_avvisi_dal_crea_al_togli(client, master):
    chierico, valheim = id_classe("Chierico"), id_regno("valheim")
    r = client.post(A, json={"classe_id": chierico, "regno_id": valheim,
                             "testo": "A Valheim un Chierico ha poco da spartire: le chiese sono altrove."},
                    headers=master)
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["classe"] == {"id": chierico, "nome": "Chierico", "tipo": "classe", "archiviato": False}
    assert a["regno"]["nome"] == "Valheim"
    tutti = client.get(A, headers=master).json()
    assert [x["id"] for x in tutti["avvisi"]] == [a["id"]]
    assert any(k["nome"] == "Chierico" for k in tutti["classi"]) and any(x["nome"] == "Valheim" for x in tutti["regni"])
    assert client.get(A, params={"regno_id": id_regno("valeria")}, headers=master).json()["avvisi"] == []
    # modifica: il regno diventa «qualunque»
    r = client.patch(f"{A}/{a['id']}", json={"regno_id": None, "testo": "  Altro testo "}, headers=master)
    assert r.status_code == 200 and r.json()["regno"] is None and r.json()["testo"] == "Altro testo"
    # ma non entrambi
    assert client.patch(f"{A}/{a['id']}", json={"classe_id": None}, headers=master).status_code == 422
    assert client.delete(f"{A}/{a['id']}", headers=master).status_code == 204
    assert client.delete(f"{A}/{a['id']}", headers=master).status_code == 404
    assert client.get(A, headers=master).json()["avvisi"] == []


def test_avvisi_non_validi(client, master):
    for corpo, atteso in (({"testo": "Niente"}, 422), ({"classe_id": 999999, "testo": "x"}, 404),
                          ({"regno_id": 999999, "testo": "x"}, 404),
                          ({"classe_id": id_classe("Mago"), "testo": "   "}, 422),
                          ({"classe_id": id_classe("Mago"), "testo": "x" * 1001}, 422),
                          ({"classe_id": id_classe("Mago"), "testo": "x", "razza_id": 1}, 422)):
        assert client.post(A, json=corpo, headers=master).status_code == atteso, corpo
    assert client.patch(f"{A}/999999", json={"testo": "x"}, headers=master).status_code == 404


def test_un_giocatore_non_gestisce_gli_avvisi(client, master, p1):
    a = client.post(A, json={"classe_id": id_classe("Mago"), "testo": "x"}, headers=master).json()
    assert client.get(A, headers=p1).status_code == 403
    assert client.post(A, json={"classe_id": id_classe("Mago"), "testo": "y"}, headers=p1).status_code == 403
    assert client.patch(f"{A}/{a['id']}", json={"testo": "y"}, headers=p1).status_code == 403
    assert client.delete(f"{A}/{a['id']}", headers=p1).status_code == 403


def test_valgono_gli_avvisi_della_combinazione_scelta(client, master, p1):
    chierico, mago = id_classe("Chierico"), id_classe("Mago")
    valheim, valeria = id_regno("valheim"), id_regno("valeria")

    def scrivi(testo, **ids):
        return client.post(A, json={"testo": testo, **ids}, headers=master).json()["id"]

    entrambi = scrivi("Chierico a Valheim", classe_id=chierico, regno_id=valheim)
    solo_classe = scrivi("Ogni Chierico", classe_id=chierico)
    solo_regno = scrivi("Chiunque a Valheim", regno_id=valheim)
    scrivi("Mago a Valeria", classe_id=mago, regno_id=valeria)

    def leggi(**q):
        r = client.get(f"{A}/creazione", params=q, headers=p1)
        assert r.status_code == 200, r.text
        return [x["id"] for x in r.json()]

    assert leggi(classe_id=chierico, regno_id=valheim) == [entrambi, solo_classe, solo_regno]
    assert leggi(classe_id=chierico, regno_id=valeria) == [solo_classe]
    assert leggi(classe_id=mago, regno_id=valheim) == [solo_regno]
    assert leggi(classe_id=chierico) == [solo_classe]  # il regno non ancora scelto
    assert leggi() == []
    assert leggi(classe_id=999999, regno_id=999999) == []  # un id che non c'è non coincide con nulla


def test_gli_avvisi_di_un_regno_nascosto_non_arrivano_al_giocatore(client, master, p1):
    abyssos = id_regno("abyssos")
    client.post(A, json={"regno_id": abyssos, "testo": "Laggiù si muore."}, headers=master)
    accesso(client, master, "abyssos", "nascosto")
    assert client.get(f"{A}/creazione", params={"regno_id": abyssos}, headers=p1).json() == []
    assert len(client.get(f"{A}/creazione", params={"regno_id": abyssos}, headers=master).json()) == 1


def test_eliminato_il_regno_spariscono_i_suoi_avvisi(client, master):
    """La chiave è CASCADE: un avviso non diventa «qualunque» perché la sua voce non c'è più."""
    from sqlalchemy import delete, func, select

    from app.db import SessionLocal
    from app.models import AvvisoCombinazione, Regno, Voce
    nuovo = client.post(R, json={"nome": "Terra Effimera"}, headers=master).json()["id"]
    client.post(A, json={"regno_id": nuovo, "testo": "x"}, headers=master)
    with SessionLocal() as db:
        db.execute(delete(Regno).where(Regno.voce_id == nuovo))
        db.execute(delete(Voce).where(Voce.id == nuovo))
        db.commit()
        assert db.scalar(select(func.count()).select_from(AvvisoCombinazione)) == 0


def test_un_avviso_lega_due_voci_qualsiasi(client, master, p1):
    """D526: non solo una classe e un regno. Una razza e una classe, per esempio."""
    voci = client.get(A, headers=master).json()["voci"]
    razza = next(v for v in voci if v["tipo"] == "razza")
    mago = id_classe("Mago")
    r = client.post(A, json={"voci": [razza["id"], mago], "testo": "Poco adatta."}, headers=master)
    assert r.status_code == 201, r.text
    assert [(v["id"], v["tipo"]) for v in r.json()["voci"]] == [(razza["id"], "razza"), (mago, "classe")]
    assert r.json()["classe"]["id"] == mago and r.json()["regno"] is None
    def leggi(*voci):
        return len(client.get(f"{A}/creazione", params={"voci": list(voci)}, headers=p1).json())
    assert (leggi(razza["id"]), leggi(mago), leggi(razza["id"], mago)) == (0, 0, 1)
    for voci in ([], [mago, 999999], [1, 2, 3]):
        assert client.post(A, json={"voci": voci, "testo": "x"}, headers=master).status_code in (404, 422)


def test_gli_avvisi_non_sono_catalogo():
    from app import catalogo_json
    assert "avviso_combinazione" in catalogo_json.FUORI


# ---------------------------------------------------------------- la revisione

@pytest.mark.revisione
def test_revisione_0113_avanti_e_indietro(client, master):
    """Indietro le colonne dell'accesso e della carta e la tabella degli avvisi si tolgono; avanti tornano vuote (tutti
    i regni aperti) e lo schema coincide con i modelli."""
    from alembic import command
    from sqlalchemy import inspect

    from app import config
    from app.db import engine
    from migrations.runner import _config, prepara, verifica
    accesso(client, master, "frostland", "chiuso", motivo="solo ghiaccio", stile="Gelo")
    client.post(A, json={"classe_id": id_classe("Mago"), "testo": "x"}, headers=master)
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0112")
    with engine.begin() as conn:
        i = inspect(conn)
        assert "avviso_combinazione" not in set(i.get_table_names())
        colonne = {c["name"] for c in i.get_columns("regno")}
        assert not colonne & {"accesso", "motivo", "stile", "atmosfera", "adatto_a", "colore", "icona"}
        assert "opportunita" in colonne
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0112"
    assert verifica(engine) == []
    with engine.begin() as conn:
        assert any(c["name"] == "ck_regno_accesso" for c in inspect(conn).get_check_constraints("regno"))
    d = client.get(f"{R}/{id_regno('frostland')}", headers=master).json()
    assert (d["accesso"], d["motivo"], d["stile"]) == ("aperto", "", "")
    assert client.get(A, headers=master).json()["avvisi"] == []
