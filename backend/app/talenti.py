"""I talenti (passo 10 della migrazione a entità, docs/migrazione/SCHEMA.md §3.7 e §4.5b; D6, D18, D59).

È **il solo modulo che legge e scrive `talento`, `pg_talento` e `roll_talento`**.

- **Il talento del catalogo** (`talento`): voce (nome, descrizione, altri nomi) e `rarita` (chiave del vocabolario
  chiuso di app/rules.py; vuota = non ancora definita). **Gli effetti sono la descrizione** (D18): nessun punto del
  programma riconosce un talento dal nome o ne deduce qualcosa («Finesse I» non implica un grado). Ciò che un talento
  fa in automatico passa dallo stesso meccanismo di un titolo, e solo se il Master lo compila: le righe di
  `concessione` (app/concessioni.py), cioè le abilità e gli status che concede, vincolati oppure no (D80). **Un
  talento non ha modificatori suoi** (D82): un bonus è una passiva concessa (`bonus` in `crea` e `modifica`). È
  l'unica fonte la cui passiva può cambiare il tetto di critico e blocco (D69).
  Un talento senza righe è una descrizione, com'era prima.
- **Il talento posseduto** (`pg_talento`): `dai`, `cambia_rarita` e `togli`, le sole scritture. Il portatore è un PG
  o un PNG. `rarita` è quella a cui il personaggio lo possiede (D18). **Quella della definizione è la minima
  (D76)**: si riceve lì, il Master può darlo più in alto e cambiarla dopo, mai sotto e mai vuota; se la definizione
  non ne ha una va indicata. Oggi non decide nulla (l'evoluzione dei talenti è nel contratto, non fatta).
- **I talenti scritti sulle schede prima del catalogo** (`characters.talents`) non si sono convertiti (D18, D59) e
  non ci sono più (D107): i talenti si ricreano dal catalogo.
- **I talenti allegati a un tiro** (`roll_talento`): il talento posseduto da cui viene un bonus, per id.

Il catalogo nasce vuoto: i talenti li crea il Master, uno per uno (D18). Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, concessioni, possesso, rules
from . import statistiche_fonte as SF
from .models import Character, Npc, PgTalento, Rarita, Roll, RollTalento, Talento, Voce

Portatore = Character | Npc
COLONNA = {Character: "pg_id", Npc: "npc_id"}
_MANCA = object()  # campo non indicato


class TalentoNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise TalentoNonValido(str(e)) from None


def _esiste(db: Session, talento_id) -> Talento:
    t = db.get(Talento, talento_id) if isinstance(talento_id, int) and not isinstance(talento_id, bool) else None
    if t is None:
        raise TalentoNonValido("Talento non trovato.")
    return t


def _rarita(db: Session, v) -> int | None:
    """Una rarità: l'**id** di una rarità del catalogo (D464); alla soglia anche la chiave o il nome
    (`riferimenti.rarita`). Vuota = non ancora definita (D6)."""
    from . import riferimenti  # import locale: il traduttore dei riferimenti dipende dal catalogo
    try:
        return riferimenti.rarita(db, v)
    except riferimenti.RiferimentoNonValido as e:
        raise TalentoNonValido(str(e)) from None


def _chiave(db: Session, rid: int | None) -> str | None:
    """La chiave della rarità `rid` (per la scala delle funzioni pure, `rules.rarita_grado`)."""
    r = db.get(Rarita, rid) if rid is not None else None
    return r.chiave if r is not None else None


def _rarita_posseduta(db: Session, t: Talento, rarita: Any) -> int:
    """**La rarità a cui un portatore possiede il talento (D76).** Quella della definizione è la **minima**: si riceve
    lì, il Master può darlo più in alto e cambiarla dopo, mai sotto. Non indicata (o vuota) = quella della
    definizione; se la definizione non ne ha una (una voce abbozzata) va indicata."""
    r = None if rarita is _MANCA else _rarita(db, rarita)
    if r is None:
        if t.rarita_id is None:
            raise TalentoNonValido(f"«{t.voce.nome}» non ha ancora una rarità: indica a quale rarità lo possiede.")
        return t.rarita_id
    k = _chiave(db, r)
    if t.rarita is not None and rules.rarita_grado(k) < rules.rarita_grado(t.rarita):
        raise TalentoNonValido(f"«{t.voce.nome}» esiste dalla rarità {rules.rarita_nome(t.rarita)} in su: non si "
                               f"possiede a {rules.rarita_nome(k)}.")
    return r


def _colonna(p: Any):
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        raise TalentoNonValido("Solo un personaggio o un PNG possiede talenti.")
    return getattr(PgTalento, col)


# ---------------------------------------------------------------- il catalogo

def _possessori(db: Session, ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{talento_id: [{tipo: "pg" | "png", id, nome, rarita, rarita_nome}]}, dal primo che lo ha avuto."""
    out: dict[int, list[dict]] = {}
    righe = []
    for modello, col, tipo in ((Character, PgTalento.pg_id, "pg"), (Npc, PgTalento.npc_id, "png")):
        q = select(PgTalento.talento_id, modello.id, modello.name, PgTalento.rarita_id, PgTalento.acquisito_at, PgTalento.id) \
            .join(modello, modello.id == col)
        if ids is not None:
            q = q.where(PgTalento.talento_id.in_(list(ids)))
        righe += [(quando, rid, tid, tipo, pid, nome, rar) for tid, pid, nome, rar, quando, rid in db.execute(q)]
    for _, _, tid, tipo, pid, nome, rar in sorted(righe, key=lambda r: (r[0], r[1])):
        k = _chiave(db, rar)
        out.setdefault(tid, []).append({"tipo": tipo, "id": pid, "nome": nome, "rarita": k, "rarita_id": rar,
                                        "rarita_nome": rules.rarita_nome(k)})
    return out


def definizioni(db: Session) -> list[dict]:
    """I talenti del catalogo in ordine alfabetico, archiviati compresi: [{id, nome, descrizione, rarita (chiave),
    rarita_nome, alias, stato, archiviata, statistiche [le statistiche che dà, D113 §3], concessioni [righe con i
    nomi, e i modificatori della passiva concessa], possessori [{tipo, id, nome, rarita, rarita_nome}]}]."""
    tutti = sorted(db.scalars(select(Talento)), key=lambda t: t.voce.nome_norm)
    ids = [t.voce_id for t in tutti]
    alias = catalogo.alias_di(db, ids)
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    chi = _possessori(db)
    return [{"id": t.voce_id, "nome": t.voce.nome, "descrizione": t.voce.descrizione or "", "rarita": t.rarita, "rarita_id": t.rarita_id,
             "rarita_nome": rules.rarita_nome(t.rarita), "alias": alias.get(t.voce_id, []),
             "stato": t.voce.stato, "archiviata": t.voce.stato == "archiviata",
             "statistiche": stat.get(t.voce_id, []),
             "concessioni": conc.get(t.voce_id, []),
             "possessori": chi.get(t.voce_id, [])} for t in tutti]


def per_nome(db: Session, nome) -> Talento | None:
    """Il talento con quel nome o con quell'altro nome: il punto in cui un nome scritto diventa un talento."""
    v = catalogo.trova(db, "talento", str(nome or "")) if str(nome or "").strip() else None
    return db.get(Talento, v.id) if v is not None else None


def _tratti(db: Session, t: Talento, concessioni_, bonus, creata_da: int | None = None,
            statistiche: Any = _MANCA) -> list[str]:
    """Ciò che la fonte dà: **le statistiche che dà** (`statistiche`, tutte: D113 §3, app/statistiche_fonte.py), le
    righe di `concessione` (`concessioni_`, tutte) e i **bonus** scritti nell'editor (D82: per ognuno nasce la passiva
    che porta i modificatori e la concessione che la dà)."""
    note: list[str] = []
    try:
        if statistiche is not _MANCA:
            note += SF.imposta(db, t.voce, statistiche or [])
        if concessioni_ is not _MANCA:
            note += concessioni.imposta(db, t.voce, concessioni_ or [], applicata_da=creata_da)
        if bonus is not _MANCA and bonus:
            note += concessioni.aggiungi_bonus(db, t.voce, bonus, creata_da=creata_da)
    except (concessioni.ConcessioneNonValida, SF.StatisticheNonValide) as e:
        raise TalentoNonValido(str(e)) from None
    return note


def crea(db: Session, nome: str, *, descrizione: str | None = None, rarita: str | None = None,
         alias: Iterable[str] = (), concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA,
         creata_da: int | None = None, abbozzo: bool = False) -> Talento:
    """Nuovo talento del catalogo (voce + talento): nasce definito, oppure abbozzo se nasce al volo (`abbozzo`, D6). Bastano id e nome (D6): descrizione, rarità,
    bonus e concessioni possono arrivare dopo."""
    rarita = _rarita(db, rarita)
    voce = _voce(catalogo.crea, db, "talento", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="abbozzo" if abbozzo else "definita")
    t = Talento(voce_id=voce.id, rarita_id=rarita, voce=voce)
    db.add(t)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    _tratti(db, t, concessioni, bonus, creata_da, statistiche)
    return t


def modifica(db: Session, talento_id: int, *, nome=_MANCA, descrizione=_MANCA, rarita=_MANCA, alias=_MANCA,
             concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA,
             creata_da: int | None = None) -> tuple[Talento, list[str]]:
    """Cambia un talento: chi lo possiede lo indica per id e lo segue subito (D6). Cambiano solo i campi indicati.
    La rarità della definizione non tocca quella a cui ciascuno lo possiede. Ritorna il talento e le note per il
    Master (ciò che è stato consegnato, un'abilità che a qualcuno non si è potuta dare, chi è salito di rarità)."""
    t = _esiste(db, talento_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, t.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, t.voce, descrizione)
    note: list[str] = []
    if rarita is not _MANCA:
        t.rarita_id = _rarita(db, rarita)
        note += _alza_possessori(db, t)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, t.voce, alias or ())
    note += _tratti(db, t, concessioni, bonus, creata_da, statistiche)
    catalogo.definisci(db, t.voce)
    db.flush()
    return t, note


def _alza_possessori(db: Session, t: Talento) -> list[str]:
    """La rarità della definizione è la minima a cui il talento esiste (D76): se sale, chi lo possedeva più in basso
    (o senza rarità) sale con lei. Chi lo ha più in alto resta dov'è. Se scende non cambia nulla a nessuno."""
    if t.rarita is None:
        return []
    alzati = 0
    for r in db.scalars(select(PgTalento).where(PgTalento.talento_id == t.voce_id)):
        if r.rarita is None or rules.rarita_grado(r.rarita) < rules.rarita_grado(t.rarita):
            r.rarita_id = t.rarita_id
            alzati += 1
    db.flush()
    if not alzati:
        return []
    return [f"«{t.voce.nome}» ora esiste dalla rarità {rules.rarita_nome(t.rarita)}: "
            f"{alzati} possessor{'e sale' if alzati == 1 else 'i salgono'} a quella rarità."]


def archivia(db: Session, talento_id: int, archiviata: bool = True) -> Talento:
    """Un talento archiviato non si propone più; chi lo possiede lo conserva, con i suoi tratti."""
    t = _esiste(db, talento_id)
    catalogo.imposta_stato(db, t.voce, archiviata)
    return t


def per_editor(db: Session) -> dict:
    """Ciò che serve all'editor dei talenti oltre all'elenco: la scala delle rarità e ciò che si può concedere."""
    return {"rarita": rules.rarita_vocabolario(), "concedibili": concessioni.per_editor(db),
            "statistiche_catalogo": SF.per_editor(db)}


# ---------------------------------------------------------------- i talenti di un portatore

def _righe(db: Session, p: Portatore) -> list[PgTalento]:
    return list(db.scalars(select(PgTalento).where(_colonna(p) == p.id).order_by(PgTalento.acquisito_at, PgTalento.id)))


def possiede(db: Session, p: Portatore, talento_id: int) -> PgTalento | None:
    return db.scalar(select(PgTalento).where(_colonna(p) == p.id, PgTalento.talento_id == talento_id))


def di(db: Session, p: Portatore) -> list[dict]:
    """I talenti che il portatore possiede, dal più vecchio, come li mostra la scheda: [{id (del possesso),
    talento_id, nome, descrizione, rarita (quella a cui lo possiede), rarita_nome, archiviato, acquisito_at,
    statistiche (D113 §3), concessioni [righe con i nomi, e i modificatori della passiva concessa]}]. Nome,
    descrizione, bonus e concessioni si leggono adesso dal catalogo."""
    righe = _righe(db, p)
    if not righe:
        return []
    ids = [r.talento_id for r in righe]
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    out = []
    for r in righe:
        t = db.get(Talento, r.talento_id)
        out.append({"id": r.id, "talento_id": t.voce_id, "nome": t.voce.nome, "descrizione": t.voce.descrizione or "",
                    "rarita": r.rarita, "rarita_id": r.rarita_id, "rarita_nome": rules.rarita_nome(r.rarita),
                    "archiviato": t.voce.stato == "archiviata", "acquisito_at": r.acquisito_at,
                    "statistiche": stat.get(t.voce_id, []), "concessioni": conc.get(t.voce_id, [])})
    return out


def dai(db: Session, p: Portatore, talento_id: int, *, rarita: Any = _MANCA,
        applicata_da: int | None = None) -> tuple[PgTalento, list[str]]:
    """**Dà** al portatore un talento del catalogo. `rarita` = quella a cui lo possiede: non indicata è quella della
    definizione, che è la minima (D76); più alta la sceglie il Master; più bassa è rifiutata; se la definizione non ne
    ha una va indicata. Le concessioni non vincolate del talento gli vengono consegnate adesso, le vincolate valgono
    finché lo possiede (D80). Ritorna il possesso e le note."""
    t = _esiste(db, talento_id)
    col = _colonna(p)
    nome = t.voce.nome
    return possesso.dai(db, p, t.voce, gia_posseduta=lambda: possiede(db, p, t.voce_id),
                        nuova_riga=lambda: PgTalento(talento_id=t.voce_id, rarita_id=_rarita_posseduta(db, t, rarita),
                                                     acquisito_at=_ora(), **{col.key: p.id}),
                        errore=TalentoNonValido, applicata_da=applicata_da,
                        archiviata=f"«{nome}» è archiviato: riportalo nel catalogo prima di darlo a qualcuno.",
                        gia=f"{p.name} ha già il talento «{nome}».")


def cambia_rarita(db: Session, p: Portatore, talento_id: int, rarita) -> PgTalento:
    """Cambia la rarità a cui il portatore possiede il talento (D18), mai sotto quella della definizione (D76) e mai
    vuota. Non tocca la definizione."""
    r = possiede(db, p, talento_id)
    if r is None:
        raise TalentoNonValido(f"{p.name} non ha questo talento.")
    if _rarita(db, rarita) is None:
        raise TalentoNonValido("Indica la rarità a cui possiede il talento.")
    r.rarita_id = _rarita_posseduta(db, _esiste(db, talento_id), rarita)
    db.flush()
    return r


def togli(db: Session, p: Portatore, talento_id: int) -> list[str]:
    """**Toglie** il talento al portatore: smettono di valere le sue concessioni vincolate (le abilità e gli status
    che aveva solo finché lo possedeva). Ciò che gli era stato consegnato resta (D80)."""
    return possesso.togli(db, p, possiede(db, p, talento_id), errore=TalentoNonValido,
                          non_posseduta=f"{p.name} non ha questo talento.")


def _posseduti(db: Session, p: Any) -> list[dict]:
    """I talenti che un portatore possiede, come fonti di tratti: [{voce_id, tipo, nome, acquisito_at}]."""
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return []
    return [{"voce_id": vid, "tipo": "talento", "nome": nome, "acquisito_at": quando}
            for vid, nome, quando in db.execute(
                select(PgTalento.talento_id, Voce.nome, PgTalento.acquisito_at).join(Voce, Voce.id == PgTalento.talento_id)
                .where(getattr(PgTalento, col) == p.id).order_by(PgTalento.acquisito_at, PgTalento.id))]


def _chi_possiede(db: Session, talento_id: int) -> list[Portatore]:
    pg = list(db.scalars(select(Character).join(PgTalento, PgTalento.pg_id == Character.id)
                         .where(PgTalento.talento_id == talento_id).order_by(Character.id)).unique())
    png = list(db.scalars(select(Npc).join(PgTalento, PgTalento.npc_id == Npc.id)
                          .where(PgTalento.talento_id == talento_id).order_by(Npc.id)).unique())
    return pg + png


# I talenti posseduti sono fonti di concessioni, come i titoli (app/concessioni.py): è tutto ciò che un talento dà (D82).
concessioni.registra_fonte("talento", _posseduti, _chi_possiede)


# ---------------------------------------------------------------- talenti allegati a un tiro

def allega(db: Session, tiro: Roll, c: Character, voci: Iterable[Mapping[str, Any]]) -> list[RollTalento]:
    """Allega a un tiro i bonus che vengono da talenti del personaggio: `voci` = [{talento_id, mod, testo}]. Il
    talento deve essere uno di quelli che possiede adesso."""
    out, visti = [], set()
    for v in voci:
        tid = v.get("talento_id")
        if isinstance(tid, bool) or not isinstance(tid, int) or possiede(db, c, tid) is None:
            raise TalentoNonValido(f"{c.name} non ha il talento allegato al tiro.")
        if tid in visti:
            raise TalentoNonValido("Lo stesso talento è allegato due volte al tiro.")
        visti.add(tid)
        n = RollTalento(roll_id=tiro.id, talento_id=tid, mod=int(v.get("mod") or 0), testo=str(v.get("testo") or "").strip()[:200])
        db.add(n)
        out.append(n)
    db.flush()
    return out


def allegati(db: Session, roll_ids: Iterable[int]) -> dict[int, list[dict]]:
    """I talenti allegati a quei tiri: {roll_id: [{talento_id, nome, mod, testo}]}. Il nome si legge adesso dal catalogo."""
    ids = list(roll_ids)
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for rid, tid, mod, testo, nome in db.execute(
            select(RollTalento.roll_id, RollTalento.talento_id, RollTalento.mod, RollTalento.testo, Voce.nome)
            .join(Voce, Voce.id == RollTalento.talento_id).where(RollTalento.roll_id.in_(ids))
            .order_by(RollTalento.roll_id, RollTalento.talento_id)):
        out.setdefault(rid, []).append({"talento_id": tid, "nome": nome, "mod": mod, "testo": testo})
    return out
