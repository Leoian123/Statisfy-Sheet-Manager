"""Dal tavolo simulato del 07/12: il seggio del consiglio di un villaggio (un'associazione, non un regno) non si poteva
scegliere come amministratore di un possedimento, perché i menu leggevano solo i seggi dei regni. `GET
/api/regni/seggi` dà i seggi di ogni organizzazione."""
R = "/api/regni"
O = "/api/organizzazioni"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def test_i_seggi_di_ogni_organizzazione_e_il_consiglio_che_amministra_il_villaggio(client, master, p1):
    tipo = next(t for t in _ok(client.get(f"{O}/tipi", headers=master)) if t["nome"] == "Associazione")
    consiglio = _ok(client.post(O, json={"nome": "Consiglio di Alba Chiara", "tipo_id": tipo["id"]}, headers=master), 201)
    _ok(client.post(f"{R}/{consiglio['id']}/seggi", json={"nome": "Presidente del consiglio"}, headers=master), 201)

    seggi = _ok(client.get(f"{R}/seggi", headers=master))
    presidente = next(s for s in seggi if s["nome"] == "Presidente del consiglio")
    assert presidente["regno_id"] == consiglio["id"] and presidente["organizzazione"] == "Consiglio di Alba Chiara"
    # anche i seggi dei regni, come prima
    assert any(s["organizzazione"] == "Valeria" for s in seggi)

    # e il seggio del consiglio amministra un possedimento
    p = next(x for x in _ok(client.get(f"{R}/possedimenti", headers=master)) if x["nome"] == "Lumengarde")
    p = _ok(client.patch(f"{R}/possedimenti/{p['id']}", json={"amministratore": {"tipo": "seggio", "id": presidente["id"]}},
                         headers=master))
    assert p["amministratore"] == {"tipo": "seggio", "id": presidente["id"],
                                   "nome": "Presidente del consiglio (Consiglio di Alba Chiara)"}

    # solo il Master
    assert client.get(f"{R}/seggi", headers=p1).status_code == 403
