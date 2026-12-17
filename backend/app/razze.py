"""Le razze (passo 11 della migrazione a entità, docs/migrazione/SCHEMA.md §3.7 e §4.8; D6, D59).

È **il solo modulo che legge e scrive `razza`, `characters.razza_id` e `npcs.razza_id`**.

- **La razza del catalogo** (`razza`): la voce (nome, descrizione, altri nomi: «Umano», «Umana», «Umani» sono una
  razza sola, con un solo id) e `di_partenza` (D538): la razza con cui nasce ogni PG, al più una. Ciò che fa sono le sue righe di `concessione`: abilità e
  status, **vincolati** (natura del corpo: cambiando razza si perdono) oppure no (bagaglio: restano; D80, D81). Una
  razza non ha modificatori suoi (D82): un bonus è una passiva concessa.
- **La razza di un personaggio o di un PNG**: una sola, indicata per id (`razza_id`). `assegna` è la sola scrittura:
  con un id nuovo cambia razza, con `None` la toglie.
- **Il testo scritto prima** (`characters.profile.razza`, `npcs.race`) non si è convertito (D59) e non c'è più
  (D107): finché il Master non sceglie una razza del catalogo, la scheda resta senza.

Il nome di una razza diventa una razza in un punto solo, `per_nome` (ciò che arriva scritto: la Forgia, una
richiesta, la chiave di un preset dei PNG con `per_preset`); dentro il programma una razza si indica con il suo id.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .portatore import Portatore
from . import adesso, catalogo, concessioni, elenchi
from . import statistiche_fonte as SF
from .models import Character, Npc, Razza, RazzaEvento, Voce

_MANCA = object()  # in `modifica`: campo non indicato


class RazzaNonValida(ValueError):
    pass


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise RazzaNonValida(str(e)) from None


def per_id(db: Session, razza_id) -> Razza | None:
    return db.get(Razza, razza_id) if isinstance(razza_id, int) and not isinstance(razza_id, bool) else None


def _esiste(db: Session, razza_id) -> Razza:
    r = per_id(db, razza_id)
    if r is None:
        raise RazzaNonValida("Razza non trovata.")
    return r


def per_nome(db: Session, nome) -> Razza | None:
    """La razza con quel nome o con quell'altro nome: il punto in cui un nome scritto diventa una razza."""
    v = catalogo.trova(db, "razza", str(nome or "")) if str(nome or "").strip() else None
    return db.get(Razza, v.id) if v is not None else None


# ---------------------------------------------------------------- il catalogo

def _possessori(db: Session) -> dict[int, list[dict]]:
    out: dict[int, list[dict]] = {}
    for rid, pid, nome in db.execute(select(Character.razza_id, Character.id, Character.name)
                                     .where(Character.razza_id.is_not(None)).order_by(Character.id)):
        out.setdefault(rid, []).append({"id": pid, "nome": nome, "tipo": "pg"})
    for rid, nid, nome in db.execute(select(Npc.razza_id, Npc.id, Npc.name).where(Npc.razza_id.is_not(None))
                                     .order_by(Npc.id)):
        out.setdefault(rid, []).append({"id": nid, "nome": nome, "tipo": "png"})
    return out


def definizioni(db: Session) -> list[dict]:
    """Le razze del catalogo in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, alias, stato,
    abbozzo, archiviata, di_partenza (D538), statistiche (le statistiche che dà, D113 §3), concessioni, possessori [{id, nome, tipo:
    pg|png}]}]."""
    tutte = sorted(db.scalars(select(Razza)), key=lambda r: r.voce.nome_norm)
    ids = [r.voce_id for r in tutte]
    alias, conc, chi = catalogo.alias_di(db, ids), concessioni.di_fonti(db, ids), _possessori(db)
    stat = SF.di_fonti(db, ids)
    return [{"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
             "alias": alias.get(r.voce_id, []), "stato": r.voce.stato, "abbozzo": r.voce.stato == "abbozzo",
             "archiviata": r.voce.stato == "archiviata", "di_partenza": _e_di_partenza(r),
             "statistiche": stat.get(r.voce_id, []),
             "concessioni": conc.get(r.voce_id, []), "possessori": chi.get(r.voce_id, [])} for r in tutte]


def scelte(db: Session) -> list[dict]:
    """Le razze fra cui si sceglie (non archiviate): [{id, nome, alias}]."""
    return [{"id": d["id"], "nome": d["nome"], "alias": d["alias"]} for d in definizioni(db) if not d["archiviata"]]


def nomi(db: Session) -> list[str]:
    return [d["nome"] for d in scelte(db)]


def nomi_presi(db: Session) -> list[str]:
    """I nomi già usati nel catalogo delle razze (nomi e altri nomi, archiviate comprese): la Forgia li controlla
    prima di salvare."""
    return [n for d in definizioni(db) for n in (d["nome"], *d["alias"])]


def _tratti(db: Session, r: Razza, concessioni_, bonus, creata_da: int | None = None,
            statistiche: Any = _MANCA) -> list[str]:
    """Ciò che la fonte dà: **le statistiche che dà** (`statistiche`, tutte: D113 §3, app/statistiche_fonte.py), le
    righe di `concessione` (`concessioni_`, tutte) e i **bonus** scritti nell'editor (D82: per ognuno nasce la passiva
    che porta i modificatori e la concessione che la dà)."""
    note: list[str] = []
    try:
        if statistiche is not _MANCA:
            note += SF.imposta(db, r.voce, statistiche or [])
        if concessioni_ is not _MANCA:
            note += concessioni.imposta(db, r.voce, concessioni_ or [], applicata_da=creata_da)
        if bonus is not _MANCA and bonus:
            note += concessioni.aggiungi_bonus(db, r.voce, bonus, creata_da=creata_da)
    except (concessioni.ConcessioneNonValida, SF.StatisticheNonValide) as e:
        raise RazzaNonValida(str(e)) from None
    return note


def crea(db: Session, nome: str, *, descrizione: str | None = None, alias: Iterable[str] = (),
         concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA, di_partenza: Any = _MANCA,
         creata_da: int | None = None, stato: str = "definita") -> Razza:
    """Nuova razza del catalogo (voce + razza). Bastano id e nome (D6)."""
    voce = _voce(catalogo.crea, db, "razza", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato=stato)
    r = Razza(voce_id=voce.id, voce=voce)
    db.add(r)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    _tratti(db, r, concessioni, bonus, creata_da, statistiche)
    if di_partenza is not _MANCA:
        _imposta_di_partenza(db, r, bool(di_partenza))
    return r


def trova_o_crea(db: Session, nome: str, *, creata_da: int | None = None) -> tuple[Razza, bool]:
    """La razza con quel nome (o altro nome); se non c'è nasce come **abbozzo**, con un solo gesto (D6).
    Ritorna (razza, nata adesso)."""
    r = per_nome(db, nome)
    if r is not None:
        return r, False
    return crea(db, nome, creata_da=creata_da, stato="abbozzo"), True


def modifica(db: Session, razza_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA,
             concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA, di_partenza: Any = _MANCA,
             creata_da: int | None = None) -> tuple[Razza, list[str]]:
    """Cambia una razza: chi la ha la indica per id e la segue subito (D6). Cambiano solo i campi indicati."""
    r = _esiste(db, razza_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, r.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, r.voce, descrizione)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, r.voce, alias or ())
    if di_partenza is not _MANCA:
        _imposta_di_partenza(db, r, bool(di_partenza))
    note = _tratti(db, r, concessioni, bonus, creata_da, statistiche)
    catalogo.definisci(db, r.voce)
    db.flush()
    return r, note


def archivia(db: Session, razza_id: int, archiviata: bool = True) -> Razza:
    """Una razza archiviata non si propone più, né è la razza di partenza; chi la ha la conserva, con i suoi tratti."""
    r = _esiste(db, razza_id)
    if archiviata:
        _imposta_di_partenza(db, r, False)
    catalogo.imposta_stato(db, r.voce, archiviata)
    return r


def _e_di_partenza(r: Razza) -> bool:
    return bool(r.di_partenza) and r.voce.stato != "archiviata"


def _imposta_di_partenza(db: Session, r: Razza, vale: bool) -> None:
    """D538: `r` diventa la razza di partenza, e nessun'altra lo è più; con `vale` falso smette di esserlo."""
    if vale and r.voce.stato == "archiviata":
        raise RazzaNonValida(f"«{r.voce.nome}» è archiviata: non può essere la razza di partenza.")
    if vale:
        db.execute(update(Razza).where(Razza.di_partenza, Razza.voce_id != r.voce_id).values(di_partenza=False))
    r.di_partenza = vale
    db.flush()


def di_partenza(db: Session) -> int | None:
    """L'id della razza con cui nasce ogni PG (D538); None = si nasce senza razza."""
    r = db.scalar(select(Razza).where(Razza.di_partenza))
    return r.voce_id if r is not None and _e_di_partenza(r) else None


def alla_nascita(db: Session, p: Portatore, *, applicata_da: int | None = None) -> list[str]:
    """Il PG nasce con la razza di partenza, se ce n'è una (D538). Ritorna le note."""
    rid = di_partenza(db)
    return assegna(db, p, rid, applicata_da=applicata_da) if rid is not None else []


def per_editor(db: Session) -> dict:
    return {"concedibili": concessioni.per_editor(db), "statistiche_catalogo": SF.per_editor(db)}


def da_forgia(db: Session, voce_libreria: Mapping, *, creata_da: int | None = None) -> tuple[Razza, list[str]]:
    """La razza del catalogo che nasce da una razza della Forgia (D6). Dalla bozza vengono il nome, la descrizione
    (con origine, talenti razziali, lingue e durata della vita, che restano testo) e i modificatori `{codice:
    valore}`, che diventano **righe della lista di statistiche della razza** (D113 §3), per id. Sono **vincolate**: i
    modificatori di una razza sono natura del corpo (D81). Il codice di una statistica diventa un id qui
    (`statistiche_fonte.da_codici`): uno che non è nel catalogo non diventa nulla, e lo dice la nota.
    D357: solo il nome è obbligatorio. I **talenti razziali** (`traitIds`) e le **lingue** (`langIds`) sono abilità
    del catalogo che la razza concede, per id (con la proposta di «vincolata» delle razze, D80). Talenti e
    lingue scritti come testo (bozze di prima), come la ottiene un Immortale e i rapporti con le altre razze restano
    nella descrizione."""
    d = voce_libreria
    parti = [str(d.get("desc") or "").strip()]
    if str(d.get("origin") or "").strip():
        parti.append(f"Origine: {str(d['origin']).strip()}" + (f" ({str(d['originNote']).strip()})" if str(d.get("originNote") or "").strip() else ""))
    if str(d.get("acquire") or "").strip():
        parti.append(f"Come la ottiene un Immortale: {str(d['acquire']).strip()}")
    for t in d.get("traits") or []:
        if isinstance(t, Mapping) and str(t.get("name") or "").strip():
            parti.append(f"Talento razziale «{str(t['name']).strip()}»: {str(t.get('effect') or '').strip()}")
    if d.get("langs"):
        parti.append(f"Lingue: {', '.join(map(str, d['langs']))}")
    if d.get("lifespan"):
        parti.append(f"Durata della vita: {d['lifespan']} anni")
    rapporti = [r for r in d.get("relations") or [] if isinstance(r, Mapping) and str(r.get("race") or "").strip()]
    if rapporti:
        nomi = elenchi.nomi(db)  # D535: il rapporto è una voce del catalogo; nella descrizione va il suo nome
        parti.append("Rapporti: " + ", ".join(
            str(r["race"]).strip() + (f" ({rel})" if (rel := nomi.get(r.get("rapporto_id")) or r.get("rel")) else "")
            for r in rapporti))
    righe, note = SF.da_codici(db, d.get("mods"), vincolata=True, cosa="Modificatore")
    conc = [{"oggetto_id": i}
            for i in dict.fromkeys([*(d.get("traitIds") or []), *(d.get("langIds") or [])]) if isinstance(i, int)]
    r = crea(db, str(d.get("name") or ""), descrizione="\n".join(p for p in parti if p) or None,
             statistiche=righe if righe else _MANCA, concessioni=conc if conc else _MANCA, creata_da=creata_da)
    return r, note


def per_preset(db: Session, chiave) -> Razza | None:
    """La razza del catalogo che corrisponde alla chiave con cui una scheda di PNG di prima indica la sua razza
    (D515: i PNG nuovi la ricevono per id): la chiave è un nome arrivato da fuori, e diventa una razza qui
    (stessa ricerca di `per_nome`, con «_» letto come spazio). Se non c'è nasce come abbozzo (D6)."""
    nome = str(chiave or "").replace("_", " ").strip()
    if not nome:
        return None
    return trova_o_crea(db, nome[:1].upper() + nome[1:])[0]


# ---------------------------------------------------------------- la razza di un portatore

def di(db: Session, p: Portatore) -> dict | None:
    """La razza del portatore come la mostra la scheda: {id, nome, descrizione, archiviata, statistiche (D113 §3),
    concessioni}; None se non ne ha una del catalogo."""
    r = per_id(db, p.razza_id)
    if r is None:
        return None
    return {"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
            "archiviata": r.voce.stato == "archiviata", "statistiche": SF.di_fonte(db, r.voce_id),
            "concessioni": concessioni.di_fonti(db, [r.voce_id]).get(r.voce_id, [])}


def nome_di(db: Session, p: Portatore) -> str:
    r = per_id(db, p.razza_id)
    return r.voce.nome if r is not None else ""


def assegna(db: Session, p: Portatore, razza_id: int | None, *, applicata_da: int | None = None) -> list[str]:
    """**Dà** al portatore una razza del catalogo (una sola: prende il posto di quella che aveva) o, con `None`, la
    toglie. Le concessioni vincolate della razza di prima smettono di valere, quelle della nuova valgono; le non
    vincolate della nuova gli vengono consegnate adesso, e ciò che aveva ricevuto dalla vecchia resta (D80, D81). Ritorna le note."""
    if razza_id is None:
        if p.razza_id is None:
            return []
        _storia(db, p, None, applicata_da)
        p.razza_id = None
        db.flush()
        return concessioni.persa(db, p)
    r = _esiste(db, razza_id)
    if p.razza_id == r.voce_id:
        raise RazzaNonValida(f"{p.name} è già di razza «{r.voce.nome}».")
    if r.voce.stato == "archiviata":
        raise RazzaNonValida(f"«{r.voce.nome}» è archiviata: riportala nel catalogo prima di darla a qualcuno.")
    _storia(db, p, r.voce_id, applicata_da)
    p.razza_id = r.voce_id
    db.flush()
    return concessioni.acquisita(db, p, r.voce_id, applicata_da=applicata_da)


def _nome_razza(db: Session, razza_id: int | None) -> str:
    return (db.scalar(select(Voce.nome).where(Voce.id == razza_id)) or "") if razza_id is not None else ""


def _storia(db: Session, p: Portatore, dopo_id: int | None, utente_id: int | None) -> None:
    """D554: ogni cambio di razza lascia una riga di storia (prima e dopo, con i nomi di allora). La prima razza di
    chi non ne ha mai avuta (la nascita di un PG, D538, o di un PNG) non è un cambio: non la scrive."""
    if p.portatore_id is None:
        return
    if p.razza_id is None and db.scalar(select(RazzaEvento.id).where(RazzaEvento.portatore_id == p.portatore_id)
                                        .limit(1)) is None:
        return
    db.add(RazzaEvento(portatore_id=p.portatore_id, prima_id=p.razza_id, dopo_id=dopo_id,
                       prima_nome=_nome_razza(db, p.razza_id)[:120], dopo_nome=_nome_razza(db, dopo_id)[:120],
                       utente_id=utente_id,
                       **adesso.quando_di(db, p.id if isinstance(p, Character) else None)))  # D540: al presente del PG


def storia(db: Session, p: Portatore) -> list[dict]:
    """D554: i cambi di razza del portatore, dal più recente: [{prima_id, prima, dopo_id, dopo, at, sessione,
    ora_gioco}], con i nomi di allora."""
    if p.portatore_id is None:
        return []
    righe = db.scalars(select(RazzaEvento).where(RazzaEvento.portatore_id == p.portatore_id)
                       .order_by(RazzaEvento.id.desc()))
    return [{"prima_id": e.prima_id, "prima": e.prima_nome, "dopo_id": e.dopo_id, "dopo": e.dopo_nome,
             "at": e.at, "sessione": e.sessione, "ora_gioco": e.ora_gioco} for e in righe]


def _possedute(db: Session, p: Any) -> list[dict]:
    """La razza di un portatore, come fonte di tratti: [{voce_id, tipo, nome, acquisito_at}]. La razza non ha una
    data: vale da sempre, quindi viene prima di ogni altra fonte."""
    if not isinstance(p, (Character, Npc)) or p.razza_id is None:
        return []
    nome = db.scalar(select(Voce.nome).where(Voce.id == p.razza_id))
    return [{"voce_id": p.razza_id, "tipo": "razza", "nome": nome or "", "acquisito_at": ""}]


def _chi_possiede(db: Session, razza_id: int) -> list:
    return [*db.scalars(select(Character).where(Character.razza_id == razza_id).order_by(Character.id)).unique(),
            *db.scalars(select(Npc).where(Npc.razza_id == razza_id).order_by(Npc.id))]


# La razza è una fonte di concessioni, come i titoli e le classi (app/concessioni.py): è tutto ciò che dà (D82).
concessioni.registra_fonte("razza", _possedute, _chi_possiede)
