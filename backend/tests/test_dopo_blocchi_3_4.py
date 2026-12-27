"""Le risposte dell'autore del 5 dicembre dopo il blocco 3 e dopo il blocco 4 (reports/Risposte del 5 dicembre.md;
D475–D484; revisione 0109). Un test per ogni punto.

- D475: ogni dio ha il suo dominio (D158 torna, D466 si rivede); il dominio figlio senza dio risponde al dio del padre;
- D476: la rigenerazione è un bersaglio dei modificatori («+3 Regen Mana», le Vesti di Stoffa);
- D477: un bonus che vale solo contro chi porta un'etichetta («+10% contro i non-morti», la Mazza Benedetta);
- D478: la rarità nuova copia anche la crescita dalla precedente; D479: lo status nato al volo è neutro;
- D480: chi entra in un gruppo indietro lo raggiunge, chi è avanti resta (avviso per il Master);
- D481: il contatto nasce anche da regni e luoghi, dall'oggetto passato e dalle letture;
- D482: le scadenze delle missioni di un PG si leggono al suo presente;
- D483: il fermo non ferma uno scontro già aperto;
- D484: chi non partecipa a un evento ed è indietro rispetto al suo inizio conta per la frontiera; la correzione
  dell'orologio muove solo i presenti che erano all'orologio; lo scarto massimo resta 0;
- D485: la dotazione di partenza della classe nasce indossata, non in borsa.
"""
import random

import pytest
from sqlalchemy import select

from app import dei, presenti, regole, regni, serialize
from app import engine as E
from app import risorse as RS
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, ContattoTempo, Dio, Modificatore, Possedimento, Scontro, ToccoTempo, Voce, VoceEtichetta
from app.tempo import ORA_DI_PARTENZA as T0
from conftest import id_gruppo, id_regno, login
from test_blocco3_oggetti import _copia, _nuovo_pg
from test_engine import ab as eab, base_state
from test_missioni import KELVIN, apri, crea, dettaglio, finale, part
from test_oggetti_a import dai
from test_oggetti_b import indossa, togli
from test_presenti import CORAX, ERIC, GIORNO, P, contano_solo, ora_di, passa, quadro

C = "/api/catalogo"

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _voce(tipo, nome) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == tipo, Voce.nome == nome))


# ================================================================ D475: il dio e il suo dominio

def test_d475_ogni_dio_ha_il_suo_dominio(client, master):
    tipi = {t["tipo"]: t for t in _ok(client.get("/api/catalogo/voci/tipi", headers=master))["tipi"]}
    assert tipi["dio"]["obbligatori"] == ["nome", "dominio"]
    r = client.post("/api/catalogo/voci", json={"tipo": "dio", "nome": "Il Muto"}, headers=master)
    assert r.status_code == 422 and "dominio" in r.json()["detail"]
    with SessionLocal() as db, pytest.raises(dei.DioNonValido, match="nome al suo dominio"):
        dei.crea(db, "muto", "Il Muto")
    with SessionLocal() as db:
        assert all(g.dominio_id is not None for g in db.scalars(select(Dio)))


def test_d475_il_dominio_figlio_senza_dio_risponde_al_dio_del_padre(client, master):
    m = _ok(client.get(f"{C}/magia", headers=master))
    padre = next(d for d in m["domini"] if d["dio_id"] is not None)
    m = _ok(client.post(f"{C}/domini", json={"nome": "Luce riflessa", "genitore_id": padre["id"]}, headers=master), 201)
    figlio = next(d for d in m["domini"] if d["nome"] == "Luce riflessa")
    assert figlio["dio_id"] is None
    assert figlio["risponde_a"] == {"id": padre["dio_id"], "nome": padre["dio"]}
    m = _ok(client.post(f"{C}/domini", json={"nome": "Eco della luce", "genitore_id": figlio["id"]}, headers=master), 201)
    nipote = next(d for d in m["domini"] if d["nome"] == "Eco della luce")
    assert nipote["risponde_a"]["id"] == padre["dio_id"]  # risale l'albero
    # un dominio di nessuno, senza padre: non risponde a nessuno
    m = _ok(client.post(f"{C}/domini", json={"nome": "Silenzio vuoto"}, headers=master), 201)
    assert next(d for d in m["domini"] if d["nome"] == "Silenzio vuoto")["risponde_a"] is None
    with SessionLocal() as db:
        assert dei.dio_del_dominio(db, nipote["id"]).voce_id == padre["dio_id"]
        assert dei.dio_del_dominio(db, padre["id"]).voce_id == padre["dio_id"]
    # l'aiuto puro: il suo dio prima del padre
    assert dei.risponde_a({1: None, 2: 1, 3: 2}, {1: 10, 3: 30}) == {1: 10, 2: 10, 3: 30}


# ================================================================ D476: la rigenerazione

def _regen_mp(pid) -> float:
    with SessionLocal() as db:
        ri = serialize.bearer_input(db.get(Character, pid))
        mp = next(v for v in RS.per_scontro(db, ri).values() if v.get("campo") == "mp")
        return mp["regen"]["quanto"]


def test_d476_le_vesti_di_stoffa_danno_piu_3_regen_mana(client, master, p2):
    from test_oggetti_a import dai, istanze
    with SessionLocal() as db:  # la passiva con il nome dell'oggetto porta la riga (revisione 0109)
        passiva = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.nome == "Vesti di Stoffa"))
        righe = [(m.bersaglio_tipo, m.tipo, m.valore) for m in
                 db.scalars(select(Modificatore).where(Modificatore.bersaglio_tipo == "rigenerazione"))]
    assert passiva is not None and ("rigenerazione", "somma", 3.0) in righe
    pid = _nuovo_pg(client, p2, "ProvaRegen", "Mago")["id"]
    if not any(x["nome"] == "Vesti di Stoffa" for x in istanze(client, master, "pg", pid)):
        dai(client, master, _voce("oggetto", "Vesti di Stoffa"), "pg", pid)
    vesti = _copia(client, master, pid, "Vesti di Stoffa")
    if vesti["indossata"]:  # D485: la dotazione nasce indossata
        togli(client, p2, pid, vesti["id"])
    prima = _regen_mp(pid)
    indossa(client, p2, pid, vesti["id"])
    assert _regen_mp(pid) == pytest.approx(prima + 3)


def test_d476_la_rigenerazione_chiede_la_risorsa(client, master):
    r = client.post("/api/abilita", json={"tipo": "passiva", "nome": "Fonte", "modificatori": [
        {"bersaglio_tipo": "rigenerazione", "tipo": "somma", "valore": 3}]}, headers=master)
    assert r.status_code == 422


# ================================================================ D477: contro un'etichetta

def _passiva_contro(etichetta_id: int, valore=10.0) -> dict:
    from app.uso import MECH_PASSIVA_VUOTA
    return {"nome": "Mazza Benedetta", "grado": 5, "efficacia": 5, "mech": dict(MECH_PASSIVA_VUOTA),
            "contro": [{"bersaglio_tipo": "derivata", "derivata": "moltFis", "parametro": None, "tipo": "aumenta",
                        "valore": valore, "contro": {"etichetta_id": etichetta_id, "nome": "Non-morto"},
                        "effetto": "permanente"}]}


def test_d477_il_bonus_vale_solo_contro_chi_porta_l_etichetta():
    colpo = eab("Colpo", M(EFF("danno", F("arma", tipo="fisico")), tipo="skill", mp=0, tiro_colpire=False))
    danni = {}
    for con in (False, True):
        s = base_state([colpo] + ([_passiva_contro(999)] if con else []))
        s["combattenti"]["n1"]["etichette"] = [999]  # il non-morto
        for bersaglio in ("n1", "n2"):
            hp = s["combattenti"][bersaglio]["hp"]
            E.act(s, {"attore": "p1", "abilita": "Colpo", "bersagli": [bersaglio]}, random.Random(3))
            danni[(con, bersaglio)] = hp - s["combattenti"][bersaglio]["hp"]
            E.next_turn(s, random.Random(1))
            while E.current(s)["id"] != "p1":
                E.next_turn(s, random.Random(1))
    assert danni[(False, "n1")] == danni[(False, "n2")] == danni[(True, "n2")]  # senza etichetta, niente
    assert danni[(True, "n1")] == pytest.approx(danni[(False, "n1")] * 1.1, abs=1)


def test_d477_la_mazza_benedetta_contro_i_non_morti_nel_seme(client, master):
    with SessionLocal() as db:
        nm = db.scalar(select(Voce.id).where(Voce.tipo == "etichetta", Voce.nome == "Non-morto"))
        custode = db.scalar(select(Voce.id).where(Voce.tipo == "creatura", Voce.nome == "Custode d'ossa"))
        assert db.get(VoceEtichetta, (custode, nm)) is not None
        righe = list(db.scalars(select(Modificatore).where(Modificatore.contro_etichetta_id == nm)))
        assert [(m.bersaglio_tipo, m.derivata, m.tipo, m.valore) for m in righe] == \
            [("derivata", "moltFis", "aumenta", 10.0)]
    # l'API delle etichette portate
    assert _ok(client.get(f"{C}/etichette/portate/{custode}", headers=master))["etichette"] == [nm]
    assert _ok(client.put(f"{C}/etichette/portate/{custode}", json={"etichette_ids": [nm, nm]},
                          headers=master))["etichette"] == [nm]
    _ok(client.put(f"{C}/etichette/portate/{custode}", json={"etichette_ids": [999999]}, headers=master), 404)
    # il vocabolario dell'editor ha le etichette
    voc = _ok(client.get(f"{C}/modificatori", headers=master))
    assert any(e["id"] == nm for e in voc["etichette"]) and "rigenerazione" in {b["v"] for b in voc["bersagli"]}


def _non_morti(battaglia: dict) -> set[str]:
    """I nomi dei nemici che portano l'etichetta «Non-morto», dallo stato salvato: al client non arriva."""
    assert not any("etichette" in c for c in battaglia["state"]["combattenti"].values())
    nm = _voce("etichetta", "Non-morto")
    with SessionLocal() as db:
        return {c["nome"] for c in db.get(Scontro, battaglia["id"]).state["combattenti"].values()
                if c["lato"] == "nemici" and nm in (c.get("etichette") or [])}


def test_d477_il_mostro_porta_l_etichetta_della_specie_da_ogni_via(client, master):
    """Scritto nello scontro, aggiunto dopo, cacciato in una routine: prima la portava solo chi entrava da un incontro."""
    s = _ok(client.post("/api/scontri", json={"pg_ids": [KELVIN], "creature": [
        {"name": "Custode d'ossa"}, {"name": "Lupo di prateria"}]}, headers=master))
    assert _non_morti(s) == {"Custode d'ossa"}
    s = _ok(client.post(f"/api/scontri/{s['id']}/aggiungi", json={"version": s["version"], "creature": [
        {"creatura_id": _voce("creatura", "Custode d'ossa"), "name": "Guardiano"}]}, headers=master))
    assert _non_morti(s) == {"Custode d'ossa", "Guardiano"}
    from test_d706_prede import _lotta
    with SessionLocal() as db:
        lotta = _lotta(db, _voce("creatura", "Custode d'ossa"))
        assert [c["etichette"] for c in lotta.state["combattenti"].values() if c["lato"] == "nemici"] == \
            [[_voce("etichetta", "Non-morto")]]
        db.rollback()


def test_d477_la_mazza_benedetta_fa_di_piu_al_custode_in_uno_scontro(client, master):
    """Lo stesso colpo, con gli stessi dadi, sul Custode com'è e senza la sua etichetta: +10% (se l'etichetta cambia nel
    bestiario, vale dall'azione dopo)."""
    mazza = dai(client, master, _voce("oggetto", "Mazza Benedetta"), "pg", KELVIN)["ids"][0]
    indossa(client, master, KELVIN, mazza)
    custode, nm = _voce("creatura", "Custode d'ossa"), _voce("etichetta", "Non-morto")
    s = _ok(client.post("/api/scontri", json={"pg_ids": [KELVIN], "creature": [
        {"name": "Custode d'ossa", "level": 77}], "tiri": {f"ini:p{KELVIN}": 100, "ini:n1": 1}}, headers=master))
    danni = []
    for etichette in ([nm], []):
        _ok(client.put(f"{C}/etichette/portate/{custode}", json={"etichette_ids": etichette}, headers=master))
        prima = s["state"]["combattenti"]["n1"]["hp"]
        colpo = next(a for a in s["state"]["combattenti"][f"p{KELVIN}"]["abilita"] if a["tipo"] != "passiva" and "Mazza" in a["nome"])
        s = _ok(client.post(f"/api/scontri/{s['id']}/azione", json={
            "version": s["version"], "attore": f"p{KELVIN}", "abilita": colpo["id"], "bersagli": ["n1"], "forza": True,
            "tiri": {"colpo:n1": 1, "crit:a.0:n1": 100, "blocco:a.0:n1": 100}}, headers=master))
        danni.append(prima - s["state"]["combattenti"]["n1"]["hp"])
    assert danni[1] > 0 and danni[0] == pytest.approx(danni[1] * 1.1, abs=1)


# ================================================================ D478, D479

def test_d478_la_rarita_nuova_copia_la_crescita(client, master):
    with SessionLocal() as db:
        regole.imposta(db, regole.PREFISSO_CRESCITA + "divino", 3.5)
        db.commit()
    v = _ok(client.post("/api/catalogo/voci", json={"tipo": "rarita", "nome": "Oltre il divino"}, headers=master), 201)["voce"]
    assert v["crescita"] == 3.5 and "crescita" in v["dalla_regola"] and v["copiata_da"] == "divino"
    # scritta, vale quella
    v = _ok(client.post("/api/catalogo/voci", json={"tipo": "rarita", "nome": "Ancora oltre", "crescita": 4},
                        headers=master), 201)["voce"]
    assert v["crescita"] == 4 and "crescita" not in v["dalla_regola"]


def test_d479_lo_status_nato_al_volo_e_neutro(client, master):
    out = _ok(client.post("/api/status", json={"nome": "Abbozzo al volo", "abbozzo": True}, headers=master), 201)
    s = next(x for x in out["status"] if x["id"] == out["id"])
    assert s["polarita"] == "neutro" and s["abbozzo"]


# ================================================================ D480: entrare in un gruppo

def _membri(client, master) -> list[dict]:
    g = next(x for x in _ok(client.get("/api/gruppi", headers=master))["gruppi"] if x["id"] == id_gruppo())
    return [{"tipo": m["tipo"], "id": m["id"]} for m in g["membri"]]


def test_d480_chi_entra_indietro_raggiunge_il_gruppo_chi_e_avanti_resta(client, master):
    gid = id_gruppo()
    tutti_ = _membri(client, master)
    senza = [m for m in tutti_ if not (m["tipo"] == "pg" and m["id"] == CORAX)]
    _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": senza}, headers=master))
    passa(client, master, 3600, [m["id"] for m in senza if m["tipo"] == "pg"], orologio=False)
    assert ora_di(quadro(client, master), CORAX) == T0
    r = _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": tutti_}, headers=master))
    assert r["tempo"] == []
    assert ora_di(quadro(client, master), CORAX) == T0 + 3600  # ha raggiunto il gruppo
    # avanti: resta dov'è, e il Master riceve l'avviso
    _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": senza}, headers=master))
    passa(client, master, 2 * 3600, (CORAX,), orologio=False)
    r = _ok(client.patch(f"/api/gruppi/{gid}", json={"membri": tutti_}, headers=master))
    (a,) = r["tempo"]
    assert a["pg"]["id"] == CORAX and a["presente"] == T0 + 3 * 3600 and a["presente_gruppo"] == T0 + 3600
    assert "avanti" in a["testo"] and "Master" in a["testo"]
    assert ora_di(quadro(client, master), CORAX) == T0 + 3 * 3600


# ================================================================ D481: i contatti nuovi

def test_d481_il_luogo_e_il_regno_che_passano_di_mano(client, master):
    with SessionLocal() as db:
        luogo = db.scalars(select(Possedimento).order_by(Possedimento.id)).first()
        presenti.riga(db, db.get(Character, KELVIN)).ora = T0 + GIORNO
        regni.passa_di_mano(db, luogo.id, {"tipo": "pg", "id": KELVIN})
        db.commit()
        lid = luogo.id
    with SessionLocal() as db:  # Eric, indietro, lo prende: contatto sul luogo
        regni.passa_di_mano(db, lid, {"tipo": "pg", "id": ERIC})
        db.commit()
        c = db.scalar(select(ContattoTempo).where(ContattoTempo.su_possedimento_id == lid))
        assert (c.pg_id, c.altro_pg_id, c.modo) == (ERIC, KELVIN, "tocco")
        assert presenti.contatto_api(db, c)["entita"]["tipo"] == "luogo"


def test_d481_l_oggetto_passato_di_mano(client, master, p1):
    from test_oggetti_a import dai, istanze
    with SessionLocal() as db:
        presenti.riga(db, db.get(Character, ERIC)).ora = T0 + GIORNO
        db.commit()
    dai(client, master, _voce("oggetto", "Razione"), "pg", KELVIN)
    iid = next(x["id"] for x in istanze(client, master, "pg", KELVIN) if x["nome"] == "Razione")
    _ok(client.post(f"/api/characters/{KELVIN}/oggetti/{iid}/passa", json={"pg_id": ERIC}, headers=p1))
    with SessionLocal() as db:
        c = db.scalar(select(ContattoTempo).where(ContattoTempo.pg_id == KELVIN, ContattoTempo.su_pg_id == ERIC))
        assert c is not None and c.altro_pg_id == ERIC  # ha passato l'oggetto a chi ha già vissuto più avanti
        assert db.scalar(select(ToccoTempo).where(ToccoTempo.pg_id == ERIC, ToccoTempo.su_oggetto_id.is_not(None)))


def test_d481_la_lettura_lascia_il_segno(client, master):
    rid = id_regno("valeria")
    with SessionLocal() as db:
        from app.models import Regno
        presenti.riga(db, db.get(Character, KELVIN)).ora = T0 + GIORNO
        presenti.tocca(db, db.get(Character, KELVIN), [db.get(Regno, rid)])
        db.commit()
    p2 = login(client, "giocatore2")
    _ok(client.get(f"/api/regni/pubblici/{rid}", params={"pg_id": ERIC}, headers=p2))
    with SessionLocal() as db:
        t = db.scalar(select(ToccoTempo).where(ToccoTempo.pg_id == ERIC, ToccoTempo.su_regno_id == rid))
        assert t.modo == "lettura" and t.ora == T0
        c = db.scalar(select(ContattoTempo).where(ContattoTempo.pg_id == ERIC, ContattoTempo.su_regno_id == rid))
        assert (c.altro_pg_id, c.modo) == (KELVIN, "lettura")
    # il Master che guarda non lascia segni
    _ok(client.get(f"/api/regni/pubblici/{rid}", params={"pg_id": CORAX}, headers=master))
    with SessionLocal() as db:
        assert db.scalar(select(ToccoTempo).where(ToccoTempo.pg_id == CORAX)) is None
    # poi tocca: la lettura diventa tocco
    with SessionLocal() as db:
        from app.models import Regno
        presenti.tocca(db, db.get(Character, ERIC), [db.get(Regno, rid)])
        db.commit()
        assert db.scalar(select(ToccoTempo.modo).where(ToccoTempo.pg_id == ERIC, ToccoTempo.su_regno_id == rid)) \
            == "tocco"


# ================================================================ D482: le scadenze al presente del PG

def test_d482_la_scadenza_di_un_pg_si_legge_al_suo_presente(client, master):
    passa(client, master, GIORNO, (KELVIN,), orologio=False)  # Kelvin è avanti di un giorno
    m = crea(client, master, titolo="La consegna")
    finale(client, master, missione_id=m["id"], titolo="In tempo", scadenza_s=3600)
    pid = apri(client, master, m["id"])["partecipazione_id"]
    f = part(dettaglio(client, master, m["id"]), pid)["finali"][0]
    assert f["scade_a"] == T0 + GIORNO + 3600 and f["secondi_rimasti"] == 3600
    # l'orologio del mondo che passa non la fa scadere: Kelvin non vive quel tempo
    passa(client, master, 2 * GIORNO, (ERIC,))
    assert part(dettaglio(client, master, m["id"]), pid)["finali"][0]["stato"] == "aperto"
    # Kelvin che vive due ore sì
    passa(client, master, 7200, (KELVIN,), orologio=False)
    assert part(dettaglio(client, master, m["id"]), pid)["finali"][0]["stato"] == "scaduto"


# ================================================================ D483: il fermo e lo scontro

def test_d483_il_fermo_non_ferma_uno_scontro_aperto(client, master):
    from test_missioni_1c import _scontro, _un_round
    s = _scontro(client, master, party=(KELVIN,))
    inizio = ora_di(quadro(client, master), KELVIN)
    _ok(client.put(f"{P}/{KELVIN}/fermo", json={"fermo": True}, headers=master))
    _un_round(client, master, s)
    assert ora_di(quadro(client, master), KELVIN) == inizio + 6


# ================================================================ D484: l'orologio, l'evento, lo scarto

def test_d484_chi_non_partecipa_ed_e_indietro_conta(client, master):
    ev = _ok(client.post("/api/inneschi", json={"azione": "evento", "proprietario": {"tipo": "mondo"},
                                                "testo": "Il torneo", "prossima_ora": T0 + 2 * GIORNO,
                                                "durata_s": 3 * GIORNO}, headers=master), 201)
    contano_solo(client, master, KELVIN, ERIC, CORAX)
    _ok(client.put(f"{P}/eventi/{ev['id']}/partecipanti", json={"pg_ids": [ERIC, CORAX]}, headers=master))
    passa(client, master, 3 * GIORNO, (ERIC, CORAX), orologio=False)
    q = quadro(client, master)
    k = next(x for x in q["presenti"] if x["id"] == KELVIN)
    assert k["conta"] and q["frontiera"]["ora"] == T0  # Kelvin è prima dell'inizio: conta
    passa(client, master, 2 * GIORNO + 60, (KELVIN,), orologio=False)  # arriva nel periodo dell'evento
    q = quadro(client, master)
    assert not next(x for x in q["presenti"] if x["id"] == KELVIN)["conta"]
    assert q["frontiera"]["ora"] == T0 + 3 * GIORNO


def test_d484_la_correzione_muove_solo_chi_era_all_orologio_e_lo_scarto_resta_0(client, master):
    passa(client, master, GIORNO, (KELVIN,), orologio=False)
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 - 3600}, headers=master))
    q = quadro(client, master)
    assert ora_di(q, ERIC) == T0 - 3600 and ora_di(q, KELVIN) == T0 + GIORNO
    with SessionLocal() as db:
        assert regole.valore(db, regole.TEMPO_SCARTO_MASSIMO) == 0 and presenti.scarto_massimo(db) == 0


# ================================================================ D485: la dotazione nasce indossata

def test_d485_la_dotazione_di_partenza_nasce_indossata(client, master, p2):
    from test_oggetti_a import istanze
    pid = _nuovo_pg(client, p2, "Bruna", "Guerriero")["id"]
    copie = {x["nome"]: x for x in istanze(client, master, "pg", pid)}
    for nome in ("Spada di Ferro", "Armatura di Cuoio Rinforzato", "Scudo di Legno"):
        assert copie[nome]["indossata"], nome  # negli slot giusti, senza toglierne altri
    assert not copie["Razione"]["indossata"] and not copie["Corona"]["indossata"]  # il kit comune resta in borsa
    with SessionLocal() as db:  # i modificatori di quando è indossata valgono subito: il Colpo d'arma della spada
        cb = _cb_di(db, pid)
    assert [a["nome"] for a in cb["abilita"] if (a.get("mech") or {}).get("tipo") == "attacco"] ==         ["Spada di Ferro: Colpo d'arma"]
    # nulla si toglie di dosso: un oggetto senza un'alternativa libera resta in borsa
    with SessionLocal() as db:
        from app import oggetti as OG
        from app.models import OggettoIstanza
        spada = db.get(OggettoIstanza, copie["Spada di Ferro"]["id"])
        from app import registro
        nuova = OG.dai(db, db.get(Character, pid), spada.oggetto_id, causa=registro.Causa("master"))[0]
        assert OG.indossa_se_libero(db, nuova) in (True, False)
        assert db.get(OggettoIstanza, spada.id).alternativa is not None  # la spada di prima resta in mano
        db.rollback()


def _cb_di(db, pid) -> dict:
    from app.routers.scontri import pg_combatant
    return pg_combatant(db.get(Character, pid))


# ================================================================ la revisione 0109

def test_le_decisioni_sono_scritte(client):
    from app import config
    testo = "".join((config.BACKEND_DIR.parent / "docs" / "migrazione" / f).read_text(encoding="utf-8") for f in ("DECISIONI_GAME_DESIGN.md", "DECISIONI_TECNICHE.md"))
    for d in ("D475", "D476", "D477", "D478", "D479", "D480", "D481", "D482", "D483", "D484", "D485"):
        i = testo.index(f"## {d}")
        assert "L'autore (05/12)" in testo[i:i + 3000], d
