"""I bersagli che un'abilità può scegliere li dice il nucleo (D224), e il client li riceve invece di ricalcolarli.

Rilievo 1 del tavolo di gruppo del 16/12 (docs/sessioni/Gruppo/Sessione_01): il frontend ricopiava la regola dei
bersagli tenendo solo chi è in piedi, e una cura non poteva scegliere l'alleato a terra che il motore rialza (D399).
`engine.bersagli_possibili` è la regola unica: `pick_targets` la usa, lo stato dello scontro la manda con ogni abilità
(`CombatAbility.bersagli`), e un incantesimo improvvisato la chiede a `POST /scontri/{id}/bersagli`.
"""
import copy

from app import engine as E
from app.mech_templates import E as EFF, F, M
from test_d401_d405 import _def
from test_engine import TPL, ab, base_state, ctx, use
from test_passo7a import cat
from test_passo7b import dai
from test_passo7c import conoscenza, start


def _possibili(s, nome, attore="p1"):
    c = s["combattenti"][attore]
    a = next(x for x in c["abilita"] if x["nome"] == nome)
    return sorted(x["id"] for x in E.bersagli_possibili(s, c, E.mech_of(a).effetti[0]))


def _pubblici(s, nome, attore="p1"):
    c = E.public(s, master=True)["combattenti"][attore]
    return sorted(next(x for x in c["abilita"] if x["nome"] == nome)["bersagli"])


def test_una_cura_offre_l_alleato_a_terra_e_non_il_morto():
    """D399: l'alleato a terra e non morto è un bersaglio della cura; un nemico no; il morto no."""
    s = base_state([ab("Cura", TPL[5], 1)])
    s["combattenti"]["p2"].update(hp=0, vivo=False)
    assert _possibili(s, "Cura") == ["p1", "p2"]
    assert _pubblici(s, "Cura") == ["p1", "p2"]
    use(s, "Cura", ["p2"], tiri={"cura:a.0:p2": 20})  # e il motore lo accetta davvero
    assert s["combattenti"]["p2"]["vivo"]
    s = base_state([ab("Cura", TPL[5], 1)])
    s["combattenti"]["p2"].update(hp=0, vivo=False, morto=True)
    assert _possibili(s, "Cura") == ["p1"]


def test_un_danno_non_offre_chi_e_a_terra_ne_chi_non_e_bersagliabile():
    s = base_state([ab("Dardo", TPL[1])])
    assert _possibili(s, "Dardo") == ["n1", "n2"]
    s["combattenti"]["n2"].update(hp=0, vivo=False)
    assert _possibili(s, "Dardo") == ["n1"]
    s = base_state([ab("Dardo", TPL[1])])
    E.add_status(ctx(s), s["combattenti"]["n1"], s["combattenti"]["n1"], "Invisibile", turni=3)
    assert E.has(s["combattenti"]["n1"], "non_bersagliabile")
    assert _possibili(s, "Dardo") == ["n2"] == _pubblici(s, "Dardo")


def test_sotto_charme_alleati_e_nemici_si_scambiano():
    s = base_state([ab("Dardo", TPL[1]), ab("Cura", TPL[5], 1)])
    E.add_status(ctx(s), s["combattenti"]["n1"], s["combattenti"]["p1"], "Charme", turni=3)
    assert E.has(s["combattenti"]["p1"], "charme")
    assert _possibili(s, "Dardo") == ["p1", "p2"]  # il danno va sul suo lato, lui compreso (come `allies_of`)
    assert _possibili(s, "Cura") == ["n1", "n2"]


def test_la_resurrezione_sceglie_solo_fra_gli_alleati_a_terra():
    s = base_state([ab("Resurrezione", TPL[40])])
    assert _possibili(s, "Resurrezione") == []
    s["combattenti"]["p2"].update(hp=0, vivo=False)
    assert _possibili(s, "Resurrezione") == ["p2"] == _pubblici(s, "Resurrezione")


def test_ogni_abilita_dello_stato_porta_i_suoi_bersagli():
    s = base_state([ab("Dardo", TPL[1]), ab("Cura", TPL[5], 1)])
    pub = E.public(copy.deepcopy(s), master=False)
    for c in pub["combattenti"].values():
        for a in c["abilita"]:
            assert isinstance(a["bersagli"], list)


def test_l_improvvisato_chiede_i_suoi_bersagli_al_server(client, master, p1):
    """D401: un improvvisato nasce nel client; i suoi bersagli li dice il motore, come per le altre abilità."""
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=3)
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/bersagli", json={"attore": "p1", "improvvisato": _def(c)}, headers=p1)
    assert r.status_code == 200, r.text
    nemici = sorted(k for k, x in sc["state"]["combattenti"].items() if x["lato"] == "nemici")
    assert sorted(r.json()["bersagli"]) == nemici
    cura = _def(c, nome="Tocco improvviso", mech=M(EFF("cura", F("fissa", min=10), lato="alleato"), mp=0))
    r = client.post(f"/api/scontri/{sc['id']}/bersagli", json={"attore": "p1", "improvvisato": cura}, headers=p1)
    assert r.status_code == 200, r.text
    alleati = sorted(k for k, x in sc["state"]["combattenti"].items() if x["lato"] == "alleati")
    assert sorted(r.json()["bersagli"]) == alleati
    # un giocatore non chiede i bersagli di chi non è suo
    altro = next(k for k in alleati if k != "p1")
    r = client.post(f"/api/scontri/{sc['id']}/bersagli", json={"attore": altro, "improvvisato": _def(c)}, headers=p1)
    assert r.status_code == 403, r.text


def test_la_correzione_del_master_non_dice_ai_giocatori_la_vita_che_non_vedono(client, master, p1):
    """Rilievo 9 del 16/12 (D354): «Master: Lupo — HP 1234» arrivava a tutti. Chi non vede esatta la vita del nemico
    legge la correzione senza il numero; il Master e chi vede la vita (il proprio PG) la leggono intera."""
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n1", json={"version": sc["version"], "hp": 37}, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/p1", json={"version": sc["version"], "hp": 5}, headers=master)
    assert r.status_code == 200, r.text

    def righe(h):
        st = client.get("/api/scontri/attivo", headers=h).json()["scontro"]["state"]
        return [x["t"] for x in st["registro"] if x["t"].startswith("Master:")]

    nome = sc["state"]["combattenti"]["n1"]["nome"]
    assert any(f"{nome} — HP 37" in t for t in righe(master))
    del_giocatore = righe(p1)
    assert not any("HP 37" in t for t in del_giocatore)
    assert any(f"{nome} — HP corretti" in t for t in del_giocatore)
    assert any("— HP 5" in t for t in del_giocatore)  # la vita del proprio PG la vede
