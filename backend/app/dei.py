"""Gli dei (passo 5 della migrazione a entità, docs/migrazione/SCHEMA.md §3.3; D6, D16).

È il solo modulo che legge e scrive `dio` e `dominio`. Al resto del programma dà le **definizioni** degli dei come
semplici dict (`definizioni`), con le chiavi di sempre (`key`, `name`, `domain`, `epithet`, `sphere`, `tone`, `affine`,
`vows`) più l'id, e l'elenco nella forma che la Forgia mostra da sempre (`pubblici`).

Il **dominio divino** (D41) è una voce del catalogo: il contraltare divino della sfera (Luce, Ombra). Un dio vi è
collegato per id (`dominio_id`); `domain` nelle definizioni è il nome della voce, solo per mostrarlo. Un dominio è
anche un tipo di danno, quello dei miracoli concessi dai suoi dei: l'elenco dei tipi lo compone app/tipi_danno.py da
`domini`. Un dominio nasce quando serve: indicandone il nome alla creazione di un dio, o con `trova_o_crea_dominio`.

Regole:
- nel programma un dio si indica con il suo id, ed è l'id ciò che si salva. La **chiave** («luxor») è ciò che le
  bozze della Forgia mandano: non cambia mai, e diventa una definizione in `rules.god_of`. Il **nome** non indica
  mai un dio: le voci scritte prima che la libreria della Forgia salvasse l'id passano da `per_nome`, e solo da lì;
- il favore di un personaggio verso un dio resta nella reputazione della scheda (fuori da questa migrazione) e non
  entra in nessuna formula nuova (D16); la potenza dei miracoli si rifà al passo 7.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Dio, Dominio

CHIAVE_MAX = 40

# Valori di partenza del catalogo, per i DB di sviluppo e di test ricreati da zero: gli stessi che la revisione 0007
# scrive nei DB esistenti. È l'elenco che fino al passo 4 stava in rules.py (GODS), copiato com'era.
SEED_DEI = [
    {"key": "luxor", "name": "Luxor", "domain": "Luce", "origin": True, "epithet": "Il Padre Luminoso", "sphere": "Ordine e giustizia; i suoi templi sono di cristallo puro",
     "tone": "Solenne, inflessibile, giudica secondo la legge", "affine": ["protezione", "castigo", "rivelazione", "benedizione"],
     "vows": ["Non mentire sotto giuramento", "Non negare giustizia a chi la chiede", "Rispettare l'ordine legittimo"]},
    {"key": "solaria", "name": "Solaria", "domain": "Luce", "epithet": "La Madre Solare", "sphere": "Protezione dei giusti e dei valorosi; a Qadesh è figlia di Luxor, meno pura del padre",
     "tone": "Calda e marziale, premia il coraggio", "affine": ["protezione", "guarigione", "benedizione"],
     "vows": ["Non abbandonare un compagno in battaglia", "Proteggere chi non può difendersi", "Non colpire chi si arrende"]},
    {"key": "verdania", "name": "Verdania", "domain": "Luce", "epithet": "La Nutrice Verde", "sphere": "Tutte le cose che crescono e fioriscono",
     "tone": "Materna e paziente", "affine": ["guarigione", "benedizione", "purificazione"],
     "vows": ["Non distruggere ciò che cresce senza necessità", "Restituire alla terra ciò che si prende"]},
    {"key": "ferrum", "name": "Ferrum", "domain": "Luce", "epithet": "Il Fabbro Divino", "sphere": "Forgiò le prime armi e insegnò l'arte agli umani",
     "tone": "Pratico e burbero, rispetta il lavoro ben fatto", "affine": ["benedizione", "protezione"],
     "vows": ["Non rompere l'opera di un altro per invidia", "Onorare ogni dono con il lavoro"]},
    {"key": "umbranis", "name": "Umbranis", "domain": "Ombra", "origin": True, "epithet": "L'Imperatrice del Vuoto (detta anche Umbris)", "sphere": "Tessitrice del destino e del caos",
     "tone": "Enigmatica e capricciosa", "affine": ["rivelazione", "castigo", "intercessione"],
     "vows": ["Non opporsi al destino rivelato", "Lasciare sempre una scelta al caso"]},
    {"key": "morteus", "name": "Morteus", "domain": "Ombra", "epithet": "Il Giudice Finale", "sphere": "Pesa le anime e decide il loro destino ultraterreno",
     "tone": "Impassibile e giudicante", "affine": ["castigo", "rivelazione", "intercessione"],
     "vows": ["Non profanare i morti", "Non sfuggire alla propria morte con l'inganno", "Rispettare il giudizio pronunciato"]},
    {"key": "tempestus", "name": "Tempestus", "domain": "Ombra", "epithet": "Il Distruttore", "sphere": "Signore delle tempeste e della furia della natura",
     "tone": "Furioso e impulsivo", "affine": ["castigo", "benedizione"],
     "vows": ["Non cercare riparo dalla tempesta", "Non trattenere la furia davanti a un affronto"]},
    {"key": "venenum", "name": "Venenum", "domain": "Ombra", "epithet": "Il Sussurratore", "sphere": "Maestro dell'inganno e dei veleni sottili",
     "tone": "Sussurrato e ambiguo", "affine": ["castigo", "rivelazione", "purificazione"],
     "vows": ["Non rivelare i segreti del culto", "Ripagare ogni debito, anche con l'inganno"]},
]

# Altri nomi con cui un dio si trova nella ricerca (D6): oggi solo quello che l'epiteto di Umbranis già dichiara.
SEED_ALIAS = {"umbranis": ["Umbris"]}


# D141: il dominio che prende un dio creato senza dominio. È il nome della voce di seed (SEED_DEI): un dominio non ha
# una chiave, e la voce si ritrova dal nome o dai suoi altri nomi (rinominandola, il nome di prima resta fra gli
# alias: `_rinomina`). Se non c'è più nasce di nuovo, come ogni dominio indicato per nome (scelta 2950).
DOMINIO_DI_PARTENZA = "Luce"


class DioNonValido(ValueError):
    pass


def _tutti(db: Session) -> list[Dio]:
    return list(db.scalars(select(Dio).order_by(Dio.voce_id)))


def domini(db: Session) -> list[dict]:
    """I domini divini del catalogo, nell'ordine del catalogo, archiviati compresi: [{id, nome, alias, archiviata}].
    Gli altri nomi servono a ritrovare il dominio da un nome di prima (un tipo di danno scritto in una meccanica)."""
    tutti = list(db.scalars(select(Dominio).order_by(Dominio.voce_id)))
    alias = catalogo.alias_di(db, [d.voce_id for d in tutti])
    return [{"id": d.voce_id, "nome": d.voce.nome, "alias": alias.get(d.voce_id, []),
             "archiviata": d.voce.stato == "archiviata"} for d in tutti]


def trova_o_crea_dominio(db: Session, nome: str, *, creata_da: int | None = None) -> Dominio:
    """Il dominio divino con quel nome (o alias); se non c'è nasce nel catalogo, voce e dominio con un solo gesto."""
    nome = str(nome or "").strip()
    voce = catalogo.trova(db, "dominio", nome) if nome else None
    if voce is None:
        try:
            voce = catalogo.crea(db, "dominio", nome, creata_da=creata_da, stato="definita")
        except catalogo.VoceNonValida as e:
            raise DioNonValido(f"Dominio: {e}") from None
    d = db.get(Dominio, voce.id)
    if d is None:
        d = Dominio(voce_id=voce.id, voce=voce)
        db.add(d)
        db.flush()
    return d


def definizioni(db: Session) -> list[dict]:
    """Tutti gli dei del catalogo come dict, nell'ordine del catalogo, archiviati compresi (chi ha un miracolo di un
    dio archiviato lo conserva). La forma è descritta in rules.py («Gli dei»). `domain` è il nome del dominio divino
    (vuoto se non ne ha), `domain_id` il suo id; `alias` = gli altri nomi (anche quelli che aveva prima di essere
    rinominato: `per_nome` lo ritrova anche da quelli)."""
    tutti = _tutti(db)
    alias = catalogo.alias_di(db, [g.voce_id for g in tutti])
    return [{"id": g.voce_id, "key": g.chiave, "name": g.voce.nome, "alias": alias.get(g.voce_id, []),
             "domain": g.dominio_rif.voce.nome if g.dominio_rif else "", "domain_id": g.dominio_id,
             "origin": bool(g.originario),
             "epithet": g.epiteto, "sphere": g.voce.descrizione or "", "tone": g.tono, "affine": list(g.affini or []),
             "vows": list(g.voti or []), "archiviata": g.voce.stato == "archiviata"} for g in tutti]


def pubblici(defs: list[dict]) -> list[dict]:
    """Gli dei che si possono scegliere, come la Forgia li riceve da sempre: senza id, e `origin` solo se lo è."""
    return [{"key": d["key"], "name": d["name"], "domain": d["domain"], **({"origin": True} if d["origin"] else {}),
             "epithet": d["epithet"], "sphere": d["sphere"], "tone": d["tone"], "affine": list(d["affine"]),
             "vows": list(d["vows"])} for d in defs if not d["archiviata"]]


def per_chiave(db: Session, chiave: str) -> Dio | None:
    return db.scalar(select(Dio).where(Dio.chiave == chiave))


def per_id(db: Session, dio_id) -> Dio | None:
    """Il dio con quell'id (archiviato compreso); None se l'id manca o non è di un dio."""
    return db.get(Dio, dio_id) if isinstance(dio_id, int) and not isinstance(dio_id, bool) else None


def per_nome(db: Session, nome) -> Dio | None:
    """Il dio con quel nome o con uno dei suoi altri nomi (anche quello che aveva prima di essere rinominato), nella
    forma di confronto del catalogo. **È il solo punto in cui il nome di un dio diventa un id**, e serve solo a ciò che
    è stato scritto prima che la libreria della Forgia indicasse il dio per id (`libreria_forgia.riferimenti`) e alle
    etichette scritte a mano in una meccanica (`abilita.mech_da_nomi`). Nel programma un dio si indica con il suo id."""
    voce = catalogo.trova(db, "dio", nome) if str(nome or "").strip() else None
    return db.get(Dio, voce.id) if voce else None


def _testi(valori, cosa: str) -> list[str]:
    if not isinstance(valori, (list, tuple)) or not all(isinstance(v, str) and v.strip() for v in valori):
        raise DioNonValido(f"{cosa}: un elenco di testi.")
    return [v.strip() for v in valori]


def crea(db: Session, chiave: str, nome: str, *, dominio: str = "", dominio_id: int | None = None, epiteto: str = "",
         tono: str = "", ambito: str | None = None, voti: list[str] | None = None, affini: list[str] | None = None,
         originario: bool = False, creata_da: int | None = None) -> Dio:
    """Nuovo dio del catalogo (voce + dio). `ambito` è ciò su cui regna (la descrizione della voce); `affini` = le
    nature di miracolo del suo dominio. Il dominio divino si indica con il suo id (`dominio_id`) oppure con il nome
    (`dominio`): un nome nuovo fa nascere il dominio nel catalogo. Senza nessuno dei due il dio prende il dominio di
    partenza, «Luce» (D141: ogni dio ha un dominio; il Master lo cambia)."""
    chiave = str(chiave or "").strip()
    if not chiave or len(chiave) > CHIAVE_MAX:
        raise DioNonValido(f"La chiave di un dio ha da 1 a {CHIAVE_MAX} caratteri.")
    if per_chiave(db, chiave) is not None:
        raise DioNonValido(f"Esiste già un dio con la chiave {chiave}.")
    voti, affini = _testi(voti or [], "Voti"), _testi(affini or [], "Nature affini")
    if dominio_id is not None:
        if db.get(Dominio, dominio_id) is None:
            raise DioNonValido(f"Dominio sconosciuto (id {dominio_id}).")
    else:  # D141: senza dominio indicato, quello di partenza
        dominio_id = trova_o_crea_dominio(db, str(dominio or "").strip() or DOMINIO_DI_PARTENZA,
                                          creata_da=creata_da).voce_id
    try:
        voce = catalogo.crea(db, "dio", nome, descrizione=ambito, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise DioNonValido(f"{chiave}: {e}") from None
    g = Dio(voce_id=voce.id, chiave=chiave, dominio_id=dominio_id, epiteto=str(epiteto or "").strip(),
            tono=str(tono or "").strip(), voti=voti, affini=affini,
            originario=bool(originario), voce=voce)
    db.add(g)
    db.flush()
    db.refresh(g)
    return g


# ---------------------------------------------------------------- editor del catalogo (Mondo → Magia)

_MANCA = object()  # in `modifica`: campo non indicato


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise DioNonValido(str(e)) from None


def _esiste(db: Session, dio_id) -> Dio:
    g = db.get(Dio, dio_id) if isinstance(dio_id, int) and not isinstance(dio_id, bool) else None
    if g is None:
        raise DioNonValido("Dio non trovato.")
    return g


def _dominio(db: Session, dominio_id) -> Dominio:
    d = db.get(Dominio, dominio_id) if isinstance(dominio_id, int) and not isinstance(dominio_id, bool) else None
    if d is None:
        raise DioNonValido("Dominio non trovato.")
    return d


def _rinomina(db: Session, voce, nome) -> None:
    """Rinomina la voce e tiene il nome di prima fra gli altri nomi: ciò che è stato salvato con il vecchio nome (un
    miracolo sulla scheda, una voce della libreria, un tipo di danno in una meccanica) continua a trovarla."""
    prima = voce.nome
    _voce(catalogo.rinomina, db, voce, nome)
    if catalogo.norm(prima) != voce.nome_norm:
        _voce(catalogo.aggiungi_alias, db, voce, prima)


def nature(affini) -> list[str]:
    """Le nature di miracolo affini a un dio: chiavi di `rules.MIRACLE_NATURES`, senza doppioni."""
    from . import rules  # import locale: rules non dipende da questo modulo
    note = [n["key"] for n in rules.MIRACLE_NATURES]
    scelte = list(dict.fromkeys(_testi(affini or [], "Nature affini")))
    for a in scelte:
        if a not in note:
            raise DioNonValido(f"«{a}» non è una natura di miracolo. Valgono: {', '.join(note)}.")
    return scelte


def chiave_nuova(db: Session, nome: str) -> str:
    """La chiave di un dio creato dall'editor: il nome in minuscolo, senza accenti né spazi, resa unica. Il Master non
    la scrive: serve solo alle bozze della Forgia."""
    base = "".join(ch for ch in catalogo.norm(nome) if ch.isalnum())[:CHIAVE_MAX - 4] or "dio"
    chiave, n = base, 1
    while per_chiave(db, chiave) is not None:
        n += 1
        chiave = f"{base}{n}"
    return chiave


def per_editor(db: Session) -> list[dict]:
    """Gli dei per l'editor, archiviati compresi: [{id, chiave, nome, dominio_id, dominio, epiteto, tono, ambito,
    voti, affini, originario, alias, archiviata}]."""
    return [{"id": d["id"], "chiave": d["key"], "nome": d["name"], "dominio_id": d["domain_id"], "dominio": d["domain"],
             "epiteto": d["epithet"], "tono": d["tone"], "ambito": d["sphere"], "voti": d["vows"], "affini": d["affine"],
             "originario": d["origin"], "alias": d["alias"], "archiviata": d["archiviata"]} for d in definizioni(db)]


def modifica(db: Session, dio_id: int, *, nome=_MANCA, dominio_id=_MANCA, epiteto=_MANCA, tono=_MANCA, ambito=_MANCA,
             voti=_MANCA, affini=_MANCA, originario=_MANCA, alias=_MANCA) -> Dio:
    """Cambia un dio del catalogo. La chiave non cambia mai (è ciò che le bozze della Forgia salvano). Cambiando il
    nome, quello di prima resta fra gli altri nomi. Il dominio si indica per id e non si svuota: si cambia con un
    altro (D141)."""
    g = _esiste(db, dio_id)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, g.voce, alias or ())
    if nome is not _MANCA:
        _rinomina(db, g.voce, nome)
    if ambito is not _MANCA:
        catalogo.descrivi(db, g.voce, ambito)
    if dominio_id is not _MANCA:
        if dominio_id is None:
            raise DioNonValido("Ogni dio ha un dominio (D141): non si toglie, si cambia con un altro.")
        if isinstance(dominio_id, bool) or not isinstance(dominio_id, int) or db.get(Dominio, dominio_id) is None:
            raise DioNonValido("Il dominio indicato non è nel catalogo.")
        g.dominio_id = dominio_id
    if epiteto is not _MANCA:
        g.epiteto = _voce(catalogo.testo, epiteto, 120, "Epiteto")
    if tono is not _MANCA:
        g.tono = str(tono or "").strip()
    if voti is not _MANCA:
        g.voti = _testi(voti or [], "Voti")
    if affini is not _MANCA:
        g.affini = nature(affini)
    if originario is not _MANCA:
        g.originario = bool(originario)
    db.flush()
    db.refresh(g)
    return g


def archivia(db: Session, dio_id: int, archiviata: bool = True) -> Dio:
    """Un dio archiviato non si propone più (Forgia, miracoli nuovi); i miracoli che concede lo conservano."""
    g = _esiste(db, dio_id)
    catalogo.imposta_stato(db, g.voce, archiviata)
    return g


def domini_editor(db: Session) -> list[dict]:
    """I domini divini per l'editor, archiviati compresi: [{id, nome, descrizione, alias, archiviata, dei: quanti dei
    vi appartengono}]."""
    tutti = list(db.scalars(select(Dominio).order_by(Dominio.voce_id)))
    alias = catalogo.alias_di(db, [d.voce_id for d in tutti])
    quanti: dict[int, int] = {}
    for g in _tutti(db):
        if g.dominio_id is not None:
            quanti[g.dominio_id] = quanti.get(g.dominio_id, 0) + 1
    return [{"id": d.voce_id, "nome": d.voce.nome, "descrizione": d.voce.descrizione or "",
             "alias": alias.get(d.voce_id, []), "archiviata": d.voce.stato == "archiviata",
             "dei": quanti.get(d.voce_id, 0)} for d in tutti]


def crea_dominio(db: Session, nome: str, *, descrizione: str | None = None, alias=(), creata_da: int | None = None) -> Dominio:
    """Nuovo dominio divino, creato dall'editor. Diventa anche un tipo di danno (D41)."""
    voce = _voce(catalogo.crea, db, "dominio", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="definita")
    d = Dominio(voce_id=voce.id, voce=voce)
    db.add(d)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return d


def modifica_dominio(db: Session, dominio_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA) -> Dominio:
    d = _dominio(db, dominio_id)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, d.voce, alias or ())
    if nome is not _MANCA:
        _rinomina(db, d.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, d.voce, descrizione)
    db.flush()
    return d


def archivia_dominio(db: Session, dominio_id: int, archiviata: bool = True) -> Dominio:
    """Un dominio archiviato non si propone più (dei nuovi, tipi di danno fra cui scegliere); gli dei che vi
    appartengono e le meccaniche che ne infliggono il danno lo conservano."""
    d = _dominio(db, dominio_id)
    catalogo.imposta_stato(db, d.voce, archiviata)
    return d


def assicura_seed(db: Session) -> None:
    """Gli dei di partenza, creati se il catalogo non ne ha (DB di sviluppo o di test appena svuotato)."""
    if _tutti(db):
        return
    for g in SEED_DEI:
        d = crea(db, g["key"], g["name"], dominio=g["domain"], epiteto=g["epithet"], tono=g["tone"], ambito=g["sphere"],
                 voti=g["vows"], affini=g["affine"], originario=bool(g.get("origin")))
        for alias in SEED_ALIAS.get(g["key"], ()):
            catalogo.aggiungi_alias(db, d.voce, alias)
