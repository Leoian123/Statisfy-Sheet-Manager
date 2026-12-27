"""Creature: tabelle `creatura` (la voce del bestiario) e `creatura_istanza` (il singolo esemplare), passo 6b della
migrazione a entità (docs/migrazione/SCHEMA.md §4.6b; D6, D19; scelta tecnica 14).

È il solo modulo che legge e scrive le due tabelle.
- Una **specie** è una voce del catalogo di tipo `creatura`: bastano id e nome (D6). Nasce quando il Master la nomina
  per la prima volta, cioè quando una creatura con quel nome entra in uno scontro: `trova_o_crea` è **l'unico punto**
  in cui il nome libero scritto nella riga di un incontro diventa un id. Prima di creare cerca fra nomi e alias.
- Un **esemplare** è un portatore come un PG: i suoi PV stanno in `pg_risorsa` (app/risorse.py) e i suoi status in
  `status_istanza` (app/status_istanze.py), con `creatura_id`. Nasce quando entra in uno scontro o quando si avvia
  l'incontro della Forgia da cui viene (D234, app/incontri.py), sempre da `fabbrica`.
Le evocazioni non passano di qui: il loro nome viene dalla meccanica e diventano creature al passo 7.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Abilita, Creatura, CreaturaIstanza, EsemplareMossa, SpecieMossa

NOME_PREDEFINITO = "Creatura"


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def specie(db: Session, voce_id) -> Creatura | None:
    """La specie con quell'id; None se l'id manca o non è di una creatura."""
    return db.get(Creatura, voce_id) if isinstance(voce_id, int) and not isinstance(voce_id, bool) else None


def trova_o_crea(db: Session, nome: str, *, creata_da: int | None = None) -> Creatura:
    """La specie con quel nome (o alias); se non c'è nasce come abbozzo, con un solo gesto (D6). Livello di base e
    rarità restano vuoti, cioè «non ancora definiti»: quelli scritti nella riga dell'incontro sono dell'esemplare."""
    nome = re.sub(r"\s+", " ", str(nome or "")).strip()[:catalogo.NOME_MAX] or NOME_PREDEFINITO
    voce = catalogo.trova(db, "creatura", nome)
    if voce is None:
        voce = catalogo.crea(db, "creatura", nome, creata_da=creata_da)
    c = db.get(Creatura, voce.id)
    if c is None:
        c = Creatura(voce_id=voce.id, voce=voce)
        db.add(c)
        db.flush()
    return c


# ---------------------------------------------------------------- la riga di un incontro (D68)

def _vuoto(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def per_incontro(db: Session) -> list[dict]:
    """Le specie che si propongono quando il Master aggiunge una creatura a un incontro (D68), archiviate escluse:
    [{id, nome, alias, livello_base, rarita (chiave), rarita_nome, taglia (D407), concede}]. Livello, rarità e taglia
    vuoti = la specie non propone nulla per quel campo. `concede` (D546): le abilità e gli status che la specie dà ai
    suoi esemplari, [{oggetto_id, nome, tipo}], perché il Master veda nell'incontro che cosa sa fare un mostro."""
    from . import concessioni  # import locale, come in `nuovo_esemplare`
    defs = [d for d in definizioni(db) if not d["archiviata"]]
    conc = concessioni.di_fonti(db, [d["id"] for d in defs])
    return [{**{k: d[k] for k in ("id", "nome", "alias", "livello_base", "rarita", "rarita_nome", "taglia")},
             "concede": [{"oggetto_id": c["oggetto_id"], "nome": c["oggetto"], "tipo": c["oggetto_tipo"]}
                         for c in conc.get(d["id"], []) if c["oggetto_tipo"] in ("abilita", "status")]}
            for d in defs]


def riga_incontro(db: Session, riga: dict, *, rigida: bool = True) -> dict:
    """La riga di un incontro (`creatura_id`, `name`, `level`, `rarity`, più ciò che porta) completata con ciò che
    propone il Bestiario (D68). **L'unico punto** in cui livello di base e rarità di una specie entrano in una riga.
    - La specie è quella di `creatura_id`; senza id, quella che ha già quel nome (o alias). Qui non nasce nessuna
      specie: un nome nuovo resta un nome, e diventa una voce quando la creatura entra in uno scontro (D6).
    - `level`, `rarity` e `size` **vuoti** prendono livello di base, rarità e taglia (D407) della specie; se la riga li porta, vince la riga:
      valgono per quell'esemplare e la specie non cambia. Se la specie non li ha restano vuoti, e chi chiama fa ciò
      che faceva prima.
    - `rarity` esce come chiave della scala (`rules.rarita_chiave`); un testo che non è una rarità resta com'è.
    - `name` vuoto con una specie = il nome della specie.
    `rigida`: un `creatura_id` che non è di una specie è un errore; altrimenti si ignora e si guarda il nome."""
    from . import rules  # import locale, come sotto
    r = dict(riga)
    sid = r.pop("creatura_id", None)
    c = None
    if sid is not None:
        c = specie(db, sid)
        if c is None and rigida:
            raise CreaturaNonValida("Creatura non trovata nel Bestiario.")
    if c is None and isinstance(r.get("name"), str) and r["name"].strip():
        voce = catalogo.trova(db, "creatura", r["name"])
        c = db.get(Creatura, voce.id) if voce is not None else None
    if c is not None:
        r["creatura_id"] = c.voce_id
        if _vuoto(r.get("name")):
            r["name"] = c.voce.nome
        if _vuoto(r.get("level")) and c.livello_base is not None:
            r["level"] = c.livello_base
        if _vuoto(r.get("rarity")):
            r["rarity"] = rarita_della_specie(c, r.get("level"))  # D466: senza rarità, la tipica del livello
        if _vuoto(r.get("size")) and c.taglia:  # D407: la taglia, come livello e rarità
            r["size"] = c.taglia
    if not _vuoto(r.get("rarity")):
        r["rarity"] = rules.rarita_chiave(r["rarity"]) or r["rarity"]
    return r


# ---------------------------------------------------------------- editor del catalogo (Mondo → Bestiario)

LIVELLO_MAX = 9999
PRIORITA_MAX = 100
_MANCA = object()  # in `modifica`: campo non indicato


class CreaturaNonValida(ValueError):
    pass


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise CreaturaNonValida(str(e)) from None


def _esiste(db: Session, creatura_id) -> Creatura:
    c = db.get(Creatura, creatura_id) if isinstance(creatura_id, int) and not isinstance(creatura_id, bool) else None
    if c is None:
        raise CreaturaNonValida("Creatura non trovata.")
    return c


def _livello(v) -> int | None:
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= LIVELLO_MAX):
        raise CreaturaNonValida(f"Il livello di base va da 0 a {LIVELLO_MAX}, oppure vuoto (non ancora definito).")
    return v


def _rarita(db: Session, v) -> int | None:
    """La rarità: l'**id** di una rarità del catalogo (D464); alla soglia anche la chiave o il nome
    (`riferimenti.rarita`). Vuota = non ancora definita (D6)."""
    from . import riferimenti  # import locale: il traduttore dei riferimenti dipende dal catalogo
    try:
        return riferimenti.rarita(db, v)
    except riferimenti.RiferimentoNonValido as e:
        raise CreaturaNonValida(str(e)) from None


def _taglia(v) -> str | None:
    """D407: una taglia della scala (rules.sizes()), oppure vuota."""
    from . import rules  # import locale, come sotto
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    t = next((x["v"] for x in rules.sizes() if isinstance(v, str) and x["v"].lower() == v.strip().lower()), None)
    if t is None:
        raise CreaturaNonValida(f"Taglia: una fra {', '.join(x['v'] for x in rules.sizes())}.")
    return t


def _fuga(v) -> int | None:
    """D706: sotto quale parte della vita, in %, un esemplare scappa; vuota = combatte fino alla fine."""
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 99):
        raise CreaturaNonValida("La vita sotto cui fugge va da 1 a 99 (%), oppure vuota (combatte fino alla fine).")
    return v


def mosse_di(db: Session, ids=None) -> dict[int, dict[int, int]]:
    """{specie: {abilità: priorità}} (D706). Un'abilità che non c'è vale 0."""
    q = select(SpecieMossa)
    if ids is not None:
        q = q.where(SpecieMossa.creatura_id.in_(list(ids)))
    out: dict[int, dict[int, int]] = {}
    for r in db.scalars(q):
        out.setdefault(r.creatura_id, {})[r.abilita_id] = r.priorita
    return out


def _priorita(db: Session, righe) -> dict[int, int]:
    volute: dict[int, int] = {}
    for r in righe or ():
        aid, p = r.get("abilita_id"), r.get("priorita")
        if isinstance(aid, bool) or not isinstance(aid, int) or db.get(Abilita, aid) is None:
            raise CreaturaNonValida("Mosse: ogni riga indica un'abilità del catalogo, per id.")
        if aid in volute:
            raise CreaturaNonValida("Mosse: un'abilità compare due volte.")
        if isinstance(p, bool) or not isinstance(p, int) or not 0 <= p <= PRIORITA_MAX:
            raise CreaturaNonValida(f"La priorità di una mossa va da 0 a {PRIORITA_MAX}.")
        volute[aid] = p
    return volute


def mosse_esemplare(db: Session, e: CreaturaIstanza) -> dict[int, int]:
    """{abilità: priorità} di un esemplare: ciò che ha scritto il suo padrone (D711) sopra ciò che dice la specie (D706)."""
    sue = {r.abilita_id: r.priorita for r in db.scalars(select(EsemplareMossa).where(EsemplareMossa.esemplare_id == e.id))}
    return {**mosse_di(db, [e.creatura_id]).get(e.creatura_id, {}), **sue}


def imposta_mosse_esemplare(db: Session, e: CreaturaIstanza, righe) -> None:
    """D711: le priorità scritte per l'esemplare diventano `righe`: [{abilita_id, priorita}]. Una uguale a quella della
    specie non si salva: segue la specie."""
    specie = mosse_di(db, [e.creatura_id]).get(e.creatura_id, {})
    volute = {a: p for a, p in _priorita(db, righe).items() if p != specie.get(a, 0)}
    db.execute(delete(EsemplareMossa).where(EsemplareMossa.esemplare_id == e.id))
    db.add_all(EsemplareMossa(esemplare_id=e.id, abilita_id=a, priorita=p) for a, p in volute.items())
    db.flush()


def imposta_mosse(db: Session, creatura_id: int, righe) -> None:
    """Le priorità delle mosse della specie diventano `righe`: [{abilita_id, priorita}]. Priorità 0 = nessuna preferenza."""
    c = _esiste(db, creatura_id)
    volute = _priorita(db, righe)
    attuali = {r.abilita_id: r for r in db.scalars(select(SpecieMossa).where(SpecieMossa.creatura_id == c.voce_id))}
    for aid, r in attuali.items():
        if not volute.get(aid):
            db.delete(r)
        else:
            r.priorita = volute[aid]
    db.add_all(SpecieMossa(creatura_id=c.voce_id, abilita_id=a, priorita=p) for a, p in volute.items()
               if p and a not in attuali)
    db.flush()


def _nome_rarita(k: str | None) -> str:
    from . import rules
    return rules.rarita_nome(k)


def definizioni(db: Session) -> list[dict]:
    """Le specie del bestiario in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, livello_base,
    rarita (chiave), rarita_nome, taglia, alias, stato, abbozzo, archiviata, esemplari: quanti esemplari ne esistono}]. `abbozzo` = nata da un nome
    scritto in un incontro e non ancora curata dal Master (D6)."""
    tutte = sorted(db.scalars(select(Creatura)), key=lambda c: c.voce.nome_norm)
    alias = catalogo.alias_di(db, [c.voce_id for c in tutte])
    mosse = mosse_di(db)
    quanti: dict[int, int] = {}
    for cid in db.scalars(select(CreaturaIstanza.creatura_id)):
        quanti[cid] = quanti.get(cid, 0) + 1
    return [{"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione or "",
             "livello_base": c.livello_base, "rarita": c.rarita, "rarita_id": c.rarita_id, "rarita_nome": _nome_rarita(c.rarita),
             "cavalcabile": bool(c.cavalcabile), "taglia": c.taglia, "alias": alias.get(c.voce_id, []),
             "stato": c.voce.stato, "abbozzo": c.voce.stato == "abbozzo", "archiviata": c.voce.stato == "archiviata",
             "fugge_sotto_pct": c.fugge_sotto_pct,
             "mosse": [{"abilita_id": a, "priorita": p} for a, p in sorted(mosse.get(c.voce_id, {}).items())],
             "esemplari": quanti.get(c.voce_id, 0), "scala": scala(c)} for c in tutte]


def scala(c: Creatura) -> dict:
    """D427: i numeri che un esemplare della specie riceve dalle regole della scala quando entra in uno scontro senza
    numeri scritti nella riga (app/portatore_motore.py, `creature_da_righe`): {livello, rarita, taglia, vita, danno,
    arma: [min, max], dalla_regola: i campi che la specie non scrive e che valgono come oggi li legge lo scontro
    (livello 0, la prima rarità della scala, taglia normale)}. Solo lettura: nulla si salva."""
    from . import derivabili, rules  # import locale, come sopra
    d = derivabili.completa({"livello": c.livello_base, "rarita": c.rarita, "taglia": c.taglia},
                            {"livello": lambda: 0,
                             "rarita": lambda: rarita_della_specie(c) or rules.rarity_scale()[0]["key"],
                             "taglia": lambda: "Normale"})
    v = d["valori"]
    k = rules.creature(v["livello"], v["rarita"], v["taglia"])
    return {**v, "vita": k["hp"], "danno": k["dmg"], "arma": rules.arma_della_scala(k["dmg"]),
            "dalla_regola": d["dalla_regola"]}


def rarita_della_specie(c: Creatura, livello=None) -> str | None:
    """**La rarità di un esemplare della specie** (D466): quella che la specie scrive; se non la scrive ma ha un
    livello (o la riga ne porta uno), la rarità tipica di quel livello (`rules.rarity_for_level`, la scala delle armi
    di D413), che il Master corregge scrivendola. Senza livello né rarità: None (chi chiama fa ciò che faceva)."""
    from . import rules  # import locale, come sopra
    if c.rarita:
        return c.rarita
    lv = livello if not _vuoto(livello) else c.livello_base
    if _vuoto(lv) or rules.num(lv) < 0:
        return None
    return rules.rarity_for_level(rules.num(lv))


def crea(db: Session, nome: str, *, descrizione: str | None = None, livello_base: int | None = None,
         rarita: str | None = None, taglia: str | None = None, alias=(), creata_da: int | None = None,
         abbozzo: bool = False, fugge_sotto_pct: int | None = None) -> Creatura:
    """Nuova specie del bestiario, creata dall'editor: nasce definita, oppure abbozzo se nasce al volo (`abbozzo`, D6:
    dall'editor delle meccaniche, la specie di un'evocazione, D368). Livello di base e rarità possono restare vuoti."""
    livello_base, rarita = _livello(livello_base), _rarita(db, rarita)
    voce = _voce(catalogo.crea, db, "creatura", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="abbozzo" if abbozzo else "definita")
    c = Creatura(voce_id=voce.id, livello_base=livello_base, rarita_id=rarita, taglia=_taglia(taglia),
                 fugge_sotto_pct=_fuga(fugge_sotto_pct), voce=voce)
    db.add(c)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return c


def modifica(db: Session, creatura_id: int, *, nome=_MANCA, descrizione=_MANCA, livello_base=_MANCA, rarita=_MANCA,
             taglia=_MANCA, fugge_sotto_pct=_MANCA, alias=_MANCA) -> Creatura:
    """Cambia una specie: gli esemplari la indicano per id e la seguono. Un abbozzo curato dal Master diventa una voce
    definita. Livello e rarità degli esemplari già nati restano i loro."""
    c = _esiste(db, creatura_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, c.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, c.voce, descrizione)
    if livello_base is not _MANCA:
        c.livello_base = _livello(livello_base)
    if rarita is not _MANCA:
        c.rarita_id = _rarita(db, rarita)
    if taglia is not _MANCA:
        c.taglia = _taglia(taglia)
    if fugge_sotto_pct is not _MANCA:
        c.fugge_sotto_pct = _fuga(fugge_sotto_pct)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, c.voce, alias or ())
    catalogo.definisci(db, c.voce)
    db.flush()
    return c


def archivia(db: Session, creatura_id: int, archiviata: bool = True) -> Creatura:
    """Una specie archiviata non si propone più nel bestiario; i suoi esemplari restano, con PV e status."""
    c = _esiste(db, creatura_id)
    catalogo.imposta_stato(db, c.voce, archiviata)
    return c


def nuovo_esemplare(db: Session, creatura: Creatura, *, nome: str | None = None, livello: int = 0,
                    scontro_id: int | None = None, incontro_id: int | None = None) -> CreaturaIstanza:
    """Un esemplare della specie. `nome` = come si mostra («Lupo A»); vuoto = il nome della specie. `incontro_id` =
    l'incontro della Forgia da cui nasce (D234)."""
    e = CreaturaIstanza(creatura_id=creatura.voce_id, nome=(str(nome).strip()[:80] or None) if nome else None,
                        livello=max(0, int(livello or 0)), scontro_id=scontro_id, incontro_id=incontro_id, viva=True,
                        created_at=_ora(), creatura=creatura)
    db.add(e)
    db.flush()
    from . import concessioni, eventi  # import locale: D386, ciò che gli eventi del mondo concedono vale anche per lui
    # D400: l'esemplare detiene la sua specie: riceve le abilità che la specie concede (le vincolate come istanze
    # che valgono finché è di quella specie, le altre consegnate), e il motore le carica come per un personaggio
    concessioni.acquisita(db, e, creatura.voce_id)
    eventi.esemplare_cambiato(db, e)
    return e


def esemplare(db: Session, esemplare_id) -> CreaturaIstanza | None:
    return db.get(CreaturaIstanza, esemplare_id) if isinstance(esemplare_id, int) and not isinstance(esemplare_id, bool) else None


def nome_di(e: CreaturaIstanza) -> str:
    return e.nome or e.creatura.voce.nome


def dello_scontro(db: Session, scontro_id: int) -> list[CreaturaIstanza]:
    return list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.scontro_id == scontro_id)
                           .order_by(CreaturaIstanza.id)))


def dell_incontro(db: Session, incontro_id: int) -> list[CreaturaIstanza]:
    """Gli esemplari nati dall'incontro (D234), nell'ordine in cui sono nati, vivi e no."""
    return list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.incontro_id == incontro_id)
                           .order_by(CreaturaIstanza.id)))


def entra_in_scontro(db: Session, esemplare_ids: list[int], scontro_id: int) -> None:
    """Lega allo scontro gli esemplari che vi entrano: quelli nati prima che lo scontro avesse un id e quelli di un
    incontro che c'erano già (D236). `scontro_id` = l'ultimo scontro in cui l'esemplare è entrato."""
    for i in esemplare_ids:
        e = esemplare(db, i)
        if e is not None:
            e.scontro_id = scontro_id
    db.flush()


def fabbrica(db: Session, creata_da: int | None, *, scontro_id: int | None = None,
             incontro_id: int | None = None):
    """Chi fa nascere gli esemplari per `portatore_motore.creature_da_righe` (`esemplare`): uno per ogni creatura di
    una riga, salvato. La riga indica la specie per id (`creatura_id`, D68); se porta solo un nome libero, quello
    diventa una voce del bestiario in un punto solo (`trova_o_crea`), che la trova per nome o alias oppure la crea come
    abbozzo (D6). Ritorna (la funzione, l'elenco degli id nati). È l'unico modo in cui nasce un esemplare: dallo
    scontro e dall'«Avvia» di un incontro (D234)."""
    nati: list[int] = []

    def nasce(nome_specie: str, nome: str, livello: int, specie_id: int | None = None) -> int:
        c = specie(db, specie_id) or trova_o_crea(db, nome_specie, creata_da=creata_da)
        e = nuovo_esemplare(db, c, nome=nome if catalogo.norm(nome) != c.voce.nome_norm else None, livello=livello,
                            scontro_id=scontro_id, incontro_id=incontro_id)
        nati.append(e.id)
        return e.id
    return nasce, nati


def segna(e: CreaturaIstanza, viva: bool) -> None:
    if bool(e.viva) != bool(viva):
        e.viva = bool(viva)


def togli_estranei(db: Session, scontro_id: int, presenti: set[int]) -> int:
    """Toglie gli esemplari dello scontro che non sono più fra i suoi combattenti (un «Annulla» dopo aver aggiunto
    creature). Con loro spariscono PV e status (ON DELETE CASCADE). Un esemplare di un incontro (D234) esisteva prima
    dello scontro: esce dallo scontro e resta dell'incontro, con ciò che ha. Ritorna quanti."""
    via = [e for e in dello_scontro(db, scontro_id) if e.id not in presenti]
    for e in via:
        if e.incontro_id is not None:
            e.scontro_id = None
        else:
            db.delete(e)
    if via:
        db.flush()
    return len(via)
