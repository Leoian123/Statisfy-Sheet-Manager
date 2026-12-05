"""Gli dei (passo 5 della migrazione a entità, docs/migrazione/SCHEMA.md §3.3; D6, D16).

È il solo modulo che legge e scrive `dio` e `dominio`. Al resto del programma dà le **definizioni** degli dei come
semplici dict (`definizioni`), con le chiavi di sempre (`key`, `name`, `domain`, `epithet`, `sphere`, `tone`, `affine`,
`vows`) più l'id, e l'elenco nella forma che la Forgia mostra da sempre (`pubblici`).

Il **dominio divino** (D41) è una voce del catalogo: il contraltare divino della sfera (Luce, Ombra). Un dio vi è
collegato per id (`dominio_id`); `domain` nelle definizioni è il nome della voce, solo per mostrarlo. Un dominio è
anche un tipo di danno, quello dei miracoli concessi dal suo dio: l'elenco dei tipi lo compone app/tipi_danno.py da
`domini`. **D152**: i domini sono un albero, come le sfere: ognuno può derivare da un altro (`genitore_id`), e il
danno di un dominio derivato è anche danno del genitore. Ogni dio ha il suo dominio e ogni dominio è di un dio solo
(il database lo garantisce): un dominio nasce con il suo dio, e non si toglie. **D475**: un dominio figlio senza un
dio suo risponde, per miracoli e devozione, al dio del dominio padre, risalendo l'albero (`risponde_a`). **D340**: avere un dio è un pezzo che
a un dominio può mancare. Il Master crea un dominio senza dio dal catalogo (`crea_dominio`), come il Maleficium,
l'origine dei malefici: è un tipo di danno come gli altri domini, e non si propone come dominio di partenza di un dio
nuovo (`dominio_di_partenza`).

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
# scrive nei DB esistenti, con i domini di D152 (revisione 0047). È l'elenco che fino al passo 4 stava in rules.py
# (GODS), copiato com'era.
SEED_DEI = [
    {"key": "luxor", "name": "Luxor", "domain": "Luce", "epithet": "Il Padre Luminoso", "sphere": "Ordine e giustizia; i suoi templi sono di cristallo puro",
     "tone": "Solenne, inflessibile, giudica secondo la legge", "affine": ["protezione", "castigo", "rivelazione", "benedizione"],
     "vows": ["Non mentire sotto giuramento", "Non negare giustizia a chi la chiede", "Rispettare l'ordine legittimo"]},
    {"key": "solaria", "name": "Solaria", "domain": "Sole", "epithet": "La Madre Solare", "sphere": "Protezione dei giusti e dei valorosi; a Qadesh è figlia di Luxor, meno pura del padre",
     "tone": "Calda e marziale, premia il coraggio", "affine": ["protezione", "guarigione", "benedizione"],
     "vows": ["Non abbandonare un compagno in battaglia", "Proteggere chi non può difendersi", "Non colpire chi si arrende"]},
    {"key": "verdania", "name": "Verdania", "domain": "Natura", "epithet": "La Nutrice Verde", "sphere": "Tutte le cose che crescono e fioriscono",
     "tone": "Materna e paziente", "affine": ["guarigione", "benedizione", "purificazione"],
     "vows": ["Non distruggere ciò che cresce senza necessità", "Restituire alla terra ciò che si prende"]},
    {"key": "ferrum", "name": "Ferrum", "domain": "Forgia", "epithet": "Il Fabbro Divino", "sphere": "Forgiò le prime armi e insegnò l'arte agli umani",
     "tone": "Pratico e burbero, rispetta il lavoro ben fatto", "affine": ["benedizione", "protezione"],
     "vows": ["Non rompere l'opera di un altro per invidia", "Onorare ogni dono con il lavoro"]},
    {"key": "umbranis", "name": "Umbranis", "domain": "Ombra", "epithet": "L'Imperatrice del Vuoto (detta anche Umbris)", "sphere": "Tessitrice del destino e del caos",
     "tone": "Enigmatica e capricciosa", "affine": ["rivelazione", "castigo", "intercessione"],
     "vows": ["Non opporsi al destino rivelato", "Lasciare sempre una scelta al caso"]},
    {"key": "morteus", "name": "Morteus", "domain": "Morte", "epithet": "Il Giudice Finale", "sphere": "Pesa le anime e decide il loro destino ultraterreno",
     "tone": "Impassibile e giudicante", "affine": ["castigo", "rivelazione", "intercessione"],
     "vows": ["Non profanare i morti", "Non sfuggire alla propria morte con l'inganno", "Rispettare il giudizio pronunciato"]},
    {"key": "tempestus", "name": "Tempestus", "domain": "Tempesta", "epithet": "Il Distruttore", "sphere": "Signore delle tempeste e della furia della natura",
     "tone": "Furioso e impulsivo", "affine": ["castigo", "benedizione"],
     "vows": ["Non cercare riparo dalla tempesta", "Non trattenere la furia davanti a un affronto"]},
    {"key": "venenum", "name": "Venenum", "domain": "Sussurro", "epithet": "Il Sussurratore", "sphere": "Maestro dell'inganno e dei veleni sottili",
     "tone": "Sussurrato e ambiguo", "affine": ["castigo", "rivelazione", "purificazione"],
     "vows": ["Non rivelare i segreti del culto", "Ripagare ogni debito, anche con l'inganno"]},
]

# Altri nomi con cui un dio si trova nella ricerca (D6): oggi solo quello che l'epiteto di Umbranis già dichiara.
SEED_ALIAS = {"umbranis": ["Umbris"]}

# D152: da quale dominio deriva quello di ogni dio di partenza, per chiave del dio (il dominio di Solaria, «Sole»,
# deriva da quello di Luxor, «Luce»). Gli altri dei di partenza hanno un dominio che non deriva da nessuno. È lo stesso
# albero che la revisione 0047 scrive nei DB esistenti.
SEED_GENITORI = {"solaria": "luxor", "verdania": "luxor", "ferrum": "luxor",
                 "morteus": "umbranis", "tempestus": "umbranis", "venenum": "umbranis"}

# D152, D157: un dio nuovo nasce con un dominio suo, derivato dal dominio di questo dio («Luce», il dominio di Luxor)
# se c'è e non è archiviato; altrimenti da un altro dominio radice non archiviato (`dominio_di_partenza`). Il dio si
# trova per chiave, che non cambia mai: il Master può rinominare Luxor e «Luce» (scelta 3031).
DIO_DI_PARTENZA = "luxor"

_MANCA = object()  # campo non indicato


class DioNonValido(ValueError):
    pass


def _tutti(db: Session) -> list[Dio]:
    return list(db.scalars(select(Dio).order_by(Dio.voce_id)))


def catene(genitori: dict[int, int | None]) -> dict[int, list[int]]:
    """Per ogni dominio, lui e i domini da cui deriva, dal più vicino (D152): [Sole, Luce]. Un giro (che l'editor non
    lascia scrivere) si ferma alla prima voce già vista."""
    out: dict[int, list[int]] = {}
    for i in genitori:
        catena, x = [], i
        while x is not None and x in genitori and x not in catena:
            catena.append(x)
            x = genitori[x]
        out[i] = catena
    return out


def domini(db: Session) -> list[dict]:
    """I domini divini del catalogo, nell'ordine del catalogo, archiviati compresi: [{id, nome, alias, archiviata,
    genitore_id, catena[id…]}]. Gli altri nomi servono a ritrovare il dominio da un nome di prima (un tipo di danno
    scritto in una meccanica). `catena` = il dominio e quelli da cui deriva (D152): il danno del Sole è anche Luce."""
    tutti = list(db.scalars(select(Dominio).order_by(Dominio.voce_id)))
    alias = catalogo.alias_di(db, [d.voce_id for d in tutti])
    genitori = {d.voce_id: d.genitore_id for d in tutti}
    cat = catene(genitori)
    padroni = {did: gid for gid, did in db.execute(select(Dio.voce_id, Dio.dominio_id))}
    risponde = risponde_a(genitori, padroni)  # D475: il dio del dominio, o del padre se non ne ha uno suo
    return [{"id": d.voce_id, "nome": d.voce.nome, "alias": alias.get(d.voce_id, []),
             "archiviata": d.voce.stato == "archiviata", "genitore_id": d.genitore_id, "catena": cat[d.voce_id],
             "dio_id": padroni.get(d.voce_id), "risponde_a": risponde.get(d.voce_id)}
            for d in tutti]


def _radici(db: Session) -> dict[int, str]:
    """Per ogni dominio, il nome di quello da cui deriva per primo (la radice del suo albero)."""
    tutti = list(db.scalars(select(Dominio)))
    nomi = {d.voce_id: d.voce.nome for d in tutti}
    return {i: nomi[c[-1]] for i, c in catene({d.voce_id: d.genitore_id for d in tutti}).items() if c}


def _padrone(db: Session, dominio_id: int) -> Dio | None:
    return db.scalar(select(Dio).where(Dio.dominio_id == dominio_id))


def risponde_a(genitori: dict[int, int | None], padroni: dict[int, int]) -> dict[int, int | None]:
    """**D475: a quale dio risponde ogni dominio**, per miracoli e devozione: al suo dio; un dominio figlio senza un
    dio suo risponde al dio del dominio padre, risalendo l'albero (un figlio della Luce senza dio risponde a Luxor).
    Nessun dio in tutta la catena (il Maleficium, D340): None. `genitori` = {dominio: genitore}, `padroni` =
    {dominio: dio}. È il solo punto che risale dal dominio al dio."""
    cat = catene(genitori)
    return {i: next((padroni[x] for x in c if x in padroni), None) for i, c in cat.items()}


def dio_del_dominio(db: Session, dominio_id) -> Dio | None:
    """Il dio a cui il dominio risponde (D475, `risponde_a`); None se nessuno nella sua catena, o se non è un dominio."""
    if isinstance(dominio_id, bool) or not isinstance(dominio_id, int):
        return None
    genitori = {d.voce_id: d.genitore_id for d in db.scalars(select(Dominio))}
    padroni = {did: gid for gid, did in db.execute(select(Dio.voce_id, Dio.dominio_id))}
    gid = risponde_a(genitori, padroni).get(dominio_id)
    return db.get(Dio, gid) if gid is not None else None


def _genitore_valido(db: Session, dominio_id: int | None, genitore_id) -> int | None:
    """Il genitore di un dominio, controllato: un dominio del catalogo, non lui stesso né uno che deriva da lui."""
    if genitore_id is None:
        return None
    if isinstance(genitore_id, bool) or not isinstance(genitore_id, int) or db.get(Dominio, genitore_id) is None:
        raise DioNonValido("Il dominio da cui deriva non è nel catalogo.")
    if dominio_id is not None:
        tutti = {d.voce_id: d.genitore_id for d in db.scalars(select(Dominio))}
        if dominio_id in catene(tutti).get(genitore_id, []):
            raise DioNonValido("Un dominio non può derivare da se stesso né da un dominio che deriva da lui.")
    return genitore_id


def dominio_di_partenza(db: Session) -> int | None:
    """Da quale dominio deriva un dio nuovo se il Master non lo indica (D157, che precisa D152): «Luce», il dominio di
    Luxor (trovato per chiave del dio, scelta 3031), se c'è e non è archiviato; altrimenti il primo dominio radice
    (senza genitore) non archiviato che è di un dio (D340: non il Maleficium), per id; se non ce n'è nessuno, None (non deriva da nessuno). Il Master cambia il
    genitore."""
    luxor = per_chiave(db, DIO_DI_PARTENZA)
    luce = db.get(Dominio, luxor.dominio_id) if luxor is not None else None
    if luce is not None and luce.voce.stato != "archiviata":
        return luce.voce_id
    con_dio = set(db.scalars(select(Dio.dominio_id)))
    for d in db.scalars(select(Dominio).where(Dominio.genitore_id.is_(None)).order_by(Dominio.voce_id)):
        if d.voce.stato != "archiviata" and d.voce_id in con_dio:  # D340: un dominio senza dio non è dell'albero
            return d.voce_id
    return None


def _nuovo_dominio(db: Session, nome: str, genitore_id: int | None, *, creata_da: int | None = None) -> Dominio:
    """Un dominio nuovo nel catalogo: con il suo dio (`crea`, D152) o senza (`crea_dominio`, D340). È subito un tipo
    di danno (D41)."""
    try:
        voce = catalogo.crea(db, "dominio", nome, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise DioNonValido(f"Dominio: {e}") from None
    d = Dominio(voce_id=voce.id, voce=voce, genitore_id=genitore_id)
    db.add(d)
    db.flush()
    return d


def crea_dominio(db: Session, nome: str, *, descrizione: str | None = None, alias=(), genitore_id=None,
                 creata_da: int | None = None) -> Dominio:
    """**Un dominio senza dio** (D340): avere un dio è un pezzo che a un dominio può mancare. Nasce nel catalogo come
    ogni dominio, ed è subito un tipo di danno (D41), magico come gli altri; `genitore_id` vuoto = è una radice (il
    Maleficium). Un dio nuovo che indica lo stesso nome lo prende come suo (`crea`)."""
    genitore = _genitore_valido(db, None, genitore_id)
    d = _nuovo_dominio(db, nome, genitore, creata_da=creata_da)
    if descrizione is not None:
        catalogo.descrivi(db, d.voce, descrizione)
    if alias:
        _voce(catalogo.imposta_alias, db, d.voce, alias)
    db.flush()
    return d


def definizioni(db: Session) -> list[dict]:
    """Tutti gli dei del catalogo come dict, nell'ordine del catalogo, archiviati compresi (chi ha un miracolo di un
    dio archiviato lo conserva). La forma è descritta in rules.py («Gli dei»). `domain` è il nome del dominio divino,
    `domain_id` il suo id, `domain_root` il nome del dominio da cui il suo deriva per primo (D152: «Luce» per Solaria;
    il suo stesso se non deriva da nessuno); `alias` = gli altri nomi (anche quelli che aveva prima di essere
    rinominato: `per_nome` lo ritrova anche da quelli). Nessun flag «originario» (D155): è originario il dio il cui
    dominio non ha genitore, quello con `domain_root` uguale a `domain`."""
    tutti = _tutti(db)
    alias = catalogo.alias_di(db, [g.voce_id for g in tutti])
    radici = _radici(db)
    return [{"id": g.voce_id, "key": g.chiave, "name": g.voce.nome, "alias": alias.get(g.voce_id, []),
             "domain": g.dominio_rif.voce.nome if g.dominio_rif else "", "domain_id": g.dominio_id,
             "domain_root": radici.get(g.dominio_id, ""),
             "epithet": g.epiteto, "sphere": g.voce.descrizione or "", "tone": g.tono, "affine": list(g.affini or []),
             "vows": list(g.voti or []), "archiviata": g.voce.stato == "archiviata"} for g in tutti]


def pubblici(defs: list[dict]) -> list[dict]:
    """Gli dei che si possono scegliere, come la Forgia li riceve da sempre: senza id. `domain_root` = il dominio da cui
    il suo deriva per primo (D152): la Forgia raggruppa gli dei per albero. Niente `origin` (D155): lo dice l'albero."""
    return [{"key": d["key"], "name": d["name"], "domain": d["domain"],
             "domain_root": d.get("domain_root") or d["domain"],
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


def crea(db: Session, chiave: str, nome: str, *, dominio: str = "", dominio_genitore_id=_MANCA, epiteto: str = "",
         tono: str = "", ambito: str | None = None, voti: list[str] | None = None, affini: list[str] | None = None,
         creata_da: int | None = None) -> Dio:
    """Nuovo dio del catalogo (voce + dio). `ambito` è ciò su cui regna (la descrizione della voce); `affini` = le
    nature di miracolo del suo dominio. **Il dio nasce con il suo dominio (D152)**: `dominio` ne è il nome, obbligatorio
    (D158, che D475 riporta dopo D466: senza, il dio non si salva; nessun nome di partenza), `dominio_genitore_id` il
    dominio da cui deriva (non
    indicato = `dominio_di_partenza`, D157; `None` = da nessuno). Un dominio con quel nome che non è di nessun dio diventa il suo; uno che è già di un
    altro dio no: ogni dominio è di un dio solo."""
    chiave = str(chiave or "").strip()
    if not chiave or len(chiave) > CHIAVE_MAX:
        raise DioNonValido(f"La chiave di un dio ha da 1 a {CHIAVE_MAX} caratteri.")
    if per_chiave(db, chiave) is not None:
        raise DioNonValido(f"Esiste già un dio con la chiave {chiave}.")
    voti, affini = _testi(voti or [], "Voti"), _testi(affini or [], "Nature affini")
    nome_dominio = str(dominio or "").strip()
    if not nome_dominio:
        raise DioNonValido("Dai un nome al suo dominio: senza dominio il dio non si salva (D158, D475).")
    try:
        voce = catalogo.crea(db, "dio", nome, descrizione=ambito, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise DioNonValido(f"{chiave}: {e}") from None
    d = _suo_dominio(db, nome_dominio, dominio_genitore_id, creata_da)
    g = Dio(voce_id=voce.id, chiave=chiave, dominio_id=d.voce_id,
            epiteto=str(epiteto or "").strip(), tono=str(tono or "").strip(), voti=voti, affini=affini, voce=voce)
    db.add(g)
    db.flush()
    db.refresh(g)
    return g


def _suo_dominio(db: Session, nome_dominio: str, dominio_genitore_id, creata_da: int | None) -> Dominio:
    """Il dominio che un dio prende con quel nome: uno che non è di nessun dio diventa il suo, altrimenti ne nasce uno
    nuovo (`dominio_genitore_id`: non indicato = `dominio_di_partenza`, D157). Uno che è già di un altro dio no."""
    if dominio_genitore_id is _MANCA:
        dominio_genitore_id = dominio_di_partenza(db)
    genitore = _genitore_valido(db, None, dominio_genitore_id)
    esistente = catalogo.trova(db, "dominio", nome_dominio)
    d = db.get(Dominio, esistente.id) if esistente is not None else None
    if d is None:
        return _nuovo_dominio(db, nome_dominio, genitore, creata_da=creata_da)
    altro = _padrone(db, d.voce_id)
    if altro is not None:
        raise DioNonValido(f"«{d.voce.nome}» è già il dominio di {altro.voce.nome}: ogni dio ha il suo (D152).")
    d.genitore_id = genitore
    return d


# ---------------------------------------------------------------- editor del catalogo (Mondo → Magia)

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
    voti, affini, alias, archiviata}]. Niente «originario» (D155): lo dice l'albero dei domini."""
    return [{"id": d["id"], "chiave": d["key"], "nome": d["name"], "dominio_id": d["domain_id"], "dominio": d["domain"],
             "epiteto": d["epithet"], "tono": d["tone"], "ambito": d["sphere"], "voti": d["vows"], "affini": d["affine"],
             "alias": d["alias"], "archiviata": d["archiviata"]} for d in definizioni(db)]


def modifica(db: Session, dio_id: int, *, nome=_MANCA, dominio_id=_MANCA, epiteto=_MANCA, tono=_MANCA, ambito=_MANCA,
             voti=_MANCA, affini=_MANCA, alias=_MANCA, dominio=_MANCA, dominio_genitore_id=_MANCA,
             creata_da: int | None = None) -> Dio:
    """Cambia un dio del catalogo. La chiave non cambia mai (è ciò che le bozze della Forgia salvano). Cambiando il
    nome, quello di prima resta fra gli altri nomi. Il dominio è suo e resta suo (D152, D141): non si toglie né si
    scambia con quello di un altro dio; si rinomina e si sposta nell'albero con `modifica_dominio`. `dominio_id`
    uguale a quello che ha già non cambia nulla. D475: ogni dio ha già il suo dominio (D158), quindi `dominio` (un
    nome) è rifiutato: si rinomina con i domini."""
    g = _esiste(db, dio_id)
    if dominio not in (_MANCA, None) and str(dominio).strip():
        raise DioNonValido("Il dio ha già il suo dominio: si rinomina nell'elenco dei domini (D152).")
    elif dominio_id is not _MANCA and dominio_id != g.dominio_id:
        raise DioNonValido("Il dominio di un dio è suo (D152): non si toglie né si scambia. Si rinomina e si sceglie "
                           "da quale dominio deriva, nell'elenco dei domini.")
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, g.voce, alias or ())
    if nome is not _MANCA:
        _rinomina(db, g.voce, nome)
    if ambito is not _MANCA:
        catalogo.descrivi(db, g.voce, ambito)
    if epiteto is not _MANCA:
        g.epiteto = _voce(catalogo.testo, epiteto, 120, "Epiteto")
    if tono is not _MANCA:
        g.tono = str(tono or "").strip()
    if voti is not _MANCA:
        g.voti = _testi(voti or [], "Voti")
    if affini is not _MANCA:
        g.affini = nature(affini)
    db.flush()
    db.refresh(g)
    return g


def archivia(db: Session, dio_id: int, archiviata: bool = True) -> Dio:
    """Un dio archiviato non si propone più (Forgia, miracoli nuovi); i miracoli che concede lo conservano. Il suo
    dominio non cambia (D156): dio e dominio si archiviano separati, e l'editor propone al Master di fare lo stesso
    con l'altro."""
    g = _esiste(db, dio_id)
    catalogo.imposta_stato(db, g.voce, archiviata)
    return g


def domini_editor(db: Session) -> list[dict]:
    """I domini divini per l'editor, archiviati compresi: [{id, nome, descrizione, alias, archiviata, genitore_id,
    genitore (nome), dio_id, dio (nome del suo dio; vuoti per un dominio di nessuno, scritto prima di D152),
    risponde_a {id, nome} (D475: il dio a cui risponde per miracoli e devozione, il suo o quello del dominio padre;
    None se nessuno nella catena)}]."""
    tutti = list(db.scalars(select(Dominio).order_by(Dominio.voce_id)))
    alias = catalogo.alias_di(db, [d.voce_id for d in tutti])
    nomi = {d.voce_id: d.voce.nome for d in tutti}
    dei_ = _tutti(db)
    suoi = {g.dominio_id: g for g in dei_}
    per_id_ = {g.voce_id: g for g in dei_}
    risponde = risponde_a({d.voce_id: d.genitore_id for d in tutti}, {g.dominio_id: g.voce_id for g in dei_})
    return [{"id": d.voce_id, "nome": d.voce.nome, "descrizione": d.voce.descrizione or "",
             "alias": alias.get(d.voce_id, []), "archiviata": d.voce.stato == "archiviata",
             "genitore_id": d.genitore_id, "genitore": nomi.get(d.genitore_id, ""),
             "dio_id": suoi[d.voce_id].voce_id if d.voce_id in suoi else None,
             "dio": suoi[d.voce_id].voce.nome if d.voce_id in suoi else "",
             "risponde_a": ({"id": risponde[d.voce_id], "nome": per_id_[risponde[d.voce_id]].voce.nome}
                            if risponde.get(d.voce_id) is not None else None)} for d in tutti]


def modifica_dominio(db: Session, dominio_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA,
                     genitore_id=_MANCA) -> Dominio:
    """Cambia un dominio: nome (quello di prima resta fra gli altri nomi), descrizione, altri nomi, e da quale dominio
    deriva (`genitore_id`, D152; `None` = da nessuno). Non può derivare da se stesso né da un suo discendente."""
    d = _dominio(db, dominio_id)
    if genitore_id is not _MANCA:
        d.genitore_id = _genitore_valido(db, d.voce_id, genitore_id)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, d.voce, alias or ())
    if nome is not _MANCA:
        _rinomina(db, d.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, d.voce, descrizione)
    db.flush()
    return d


def archivia_dominio(db: Session, dominio_id: int, archiviata: bool = True) -> Dominio:
    """Un dominio archiviato non si propone più fra i tipi di danno fra cui scegliere; il suo dio e le meccaniche che
    ne infliggono il danno lo conservano. Il suo dio non cambia (D156: si archiviano separati)."""
    d = _dominio(db, dominio_id)
    catalogo.imposta_stato(db, d.voce, archiviata)
    return d


def assicura_seed(db: Session) -> None:
    """Gli dei di partenza, creati se il catalogo non ne ha (DB di sviluppo o di test appena svuotato), ognuno con il
    suo dominio (D152). I domini nascono prima degli dei, prima quelli che non derivano da nessuno: è l'ordine che la
    revisione 0047 dà ai DB esistenti (Luce e Ombra c'erano già, i derivati nascono dopo)."""
    if _tutti(db):
        return
    nati: dict[str, int] = {}
    for g in sorted(SEED_DEI, key=lambda g: g["key"] in SEED_GENITORI):  # stabile: per il resto, l'ordine di SEED_DEI
        padre = SEED_GENITORI.get(g["key"])
        nati[g["key"]] = _nuovo_dominio(db, g["domain"], nati[padre] if padre else None).voce_id
    for g in SEED_DEI:
        padre = SEED_GENITORI.get(g["key"])
        d = crea(db, g["key"], g["name"], dominio=g["domain"], dominio_genitore_id=nati[padre] if padre else None,
                 epiteto=g["epithet"], tono=g["tone"], ambito=g["sphere"],
                 voti=g["vows"], affini=g["affine"])
        for alias in SEED_ALIAS.get(g["key"], ()):
            catalogo.aggiungi_alias(db, d.voce, alias)
