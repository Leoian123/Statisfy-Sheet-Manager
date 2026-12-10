"""**Le organizzazioni** (D329–D332; scelte tecniche 4200–4239). Regni, associazioni (le gilde), casati e party sono la
**stessa entità** con un **tipo**: la tabella `regno` (il nome di sempre: ogni pezzo la indica già con `regno_id`,
scelta 4200), una voce del catalogo con i suoi pezzi. Questo modulo è il solo che legge e scrive i tipi, i membri
(`appartenenza`), i ranghi (`rango`) e i requisiti d'ingresso (`requisito_ingresso`); le rotte stanno in
`routers/organizzazioni.py` (`/api/organizzazioni`). I pezzi del regno (seggi, possedimenti, relazioni, inneschi,
storia) restano di app/regni.py e valgono per ogni tipo; le missioni (titolare, destinatario, conoscenza) di
app/missioni.py.

- **Il tipo** (D329) è una voce `tipo_organizzazione` con i suoi flag (`catalogo.FLAG_PER_TIPO`): `esclusiva` (D331:
  si sta in una sola organizzazione di quel tipo), `viaggiano_insieme` (D125, D126: alleati e «insieme» fuori dagli
  scontri, il riposo del gruppo), `cittadinanza` (D298: se ne può essere cittadini, e i cittadini conoscono le sue
  missioni, D310), `incassa_chi_chiude` (D310, D320, D321: la sua missione la incassa chi la chiude e ciò che concede
  va a chi la fa). Ciò che un tipo non ha è un flag che manca: nessun «se è un regno» nel codice (D112, D119).
- **I membri** (D330, D332): PG, PNG ed esemplari di creature, ognuno con un **rango** (un pezzo dell'organizzazione;
  vuoto = membro senza rango). Si sta in più organizzazioni. Il **capo** (D251: il capogruppo) è il rango segnato
  `capo`, tenuto da uno solo.
- **Sede, regno e guida** (D508, revisione 0125): una sede facoltativa (un possedimento), al più un regno a cui
  l'organizzazione appartiene (un'altra organizzazione il cui tipo dà la cittadinanza; non sé stessa, né un giro),
  uno o più ranghi che la guidano (`guida`, diverso dal capo di D251, che resta uno). Tutto per id.
- **I limiti** (D331): l'esclusiva (del tipo o dell'organizzazione), i requisiti d'ingresso (cittadinanza, razza,
  livello minimo, titolo, classe; dell'organizzazione o del suo tipo), il numero di membri (dell'organizzazione e di
  ogni rango). Il Master può forzare i requisiti (`forza`); l'esclusiva e i numeri no (si sposta prima il membro).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo, memo
from .accesso import per_id
from . import status_istanze as SI
from .models import (Appartenenza, Character, CreaturaIstanza, Npc, PgClasse, PgTitolo, Possedimento, Rango, Regno,
                     RequisitoIngresso, Seggio, Voce, _GENERI_REQUISITO)

TIPO = "tipo_organizzazione"
FLAG_TIPO = catalogo.FLAG_PER_TIPO[TIPO]
ESCLUSIVA, INSIEME, CITTADINANZA, INCASSA_CHI_CHIUDE = FLAG_TIPO
GENERI = _GENERI_REQUISITO
# D524: come il Master legge i flag del tipo e i generi dei requisiti (prima nel frontend, lib/organizzazioniMaster.ts)
NOMI_FLAG = {ESCLUSIVA: ("esclusiva", "Si sta in una sola organizzazione di questo tipo"),
             INSIEME: ("viaggiano insieme", "Fuori dagli scontri i membri sono «alleati» e «insieme», come un party"),
             CITTADINANZA: ("cittadinanza", "Dà la cittadinanza: è un regno, si gestisce anche in Campagna → Regni"),
             INCASSA_CHI_CHIUDE: ("incassa chi chiude", "La missione di cui è titolare la incassa chi la chiude")}
NOMI_GENERE = {"cittadinanza": "Cittadinanza", "razza": "Razza", "livello": "Livello minimo", "titolo": "Titolo",
               "classe": "Classe"}
NOME_MAX = 120
RANGO_MAX = 80
MEMBRI_MAX = 500


class OrganizzazioneNonValida(ValueError):
    pass


class Conflitto(OrganizzazioneNonValida):
    """Un rifiuto per lo stato delle cose (409): l'esclusiva, un posto che non c'è."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _nome(valore, massimo: int = NOME_MAX, cosa: str = "Il nome") -> str:
    n = " ".join(str(valore or "").split())
    if not n or len(n) > massimo:
        raise OrganizzazioneNonValida(f"{cosa} va da 1 a {massimo} caratteri.")
    return n


def _membri(n: int) -> str:
    """«1 membro», «3 membri» (scelta 4282)."""
    return f"{n} membro" if n == 1 else f"{n} membri"


def _catalogo(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as ex:
        raise OrganizzazioneNonValida(str(ex)) from None


# ---------------------------------------------------------------- i tipi (D329)

def tipi(db: Session) -> list[Voce]:
    return list(db.scalars(select(Voce).where(Voce.tipo == TIPO).order_by(Voce.id)))


def flag_del_tipo(db: Session, tipo_id: int | None) -> frozenset[str]:
    """I flag del tipo, letti una volta per sessione finché nessuno scrive (app/memo.py)."""
    if tipo_id is None:
        return frozenset()
    return memo.di_catalogo(db, ("organizzazioni.flag", tipo_id),
                            lambda: frozenset(catalogo.flag_di(db, [tipo_id]).get(tipo_id, [])), copia=False)


def ha(db: Session, org: Regno | None, flag: str) -> bool:
    """L'organizzazione ha questo pezzo (il flag del suo tipo)?"""
    return org is not None and flag in flag_del_tipo(db, org.tipo_id)


def tipi_con(db: Session, flag: str) -> list[int]:
    """Gli id dei tipi con quel flag, dal più vecchio."""
    return memo.di_catalogo(db, ("organizzazioni.tipi_con", flag), lambda: catalogo.con_flag(db, TIPO, flag))


def primo_tipo_con(db: Session, flag: str) -> int | None:
    """Il tipo più vecchio con quel flag: quello che le rotte di sempre (`/api/regni`, `/api/gruppi`) usano per
    creare (scelta 4203)."""
    ids = tipi_con(db, flag)
    return ids[0] if ids else None


def _tipo(db: Session, tid) -> Voce:
    v = per_id(db, Voce, tid)
    if v is None or v.tipo != TIPO:
        raise OrganizzazioneNonValida("Tipo di organizzazione non trovato.")
    return v


def tipo_api(db: Session, v: Voce) -> dict:
    return {"id": v.id, "nome": v.nome, "descrizione": v.descrizione, "archiviato": v.stato == "archiviata",
            "flag": sorted(flag_del_tipo(db, v.id)), "requisiti": requisiti_api(db, tipo_id=v.id),
            "organizzazioni": db.scalar(select(func.count()).select_from(Regno).where(Regno.tipo_id == v.id)) or 0}


def crea_tipo(db: Session, nome: str, *, descrizione: str | None = None, flag: list[str] | None = None) -> Voce:
    v = _catalogo(catalogo.crea, db, TIPO, _nome(nome), descrizione=descrizione, stato="definita")
    _catalogo(catalogo.imposta_flags, db, v, flag or [], FLAG_TIPO)
    db.flush()
    return v


def modifica_tipo(db: Session, tid, *, nome=None, descrizione=None, flag=None, archiviato=None) -> Voce:
    """Cambia il tipo: vale per tutte le sue organizzazioni (D135). Rendere esclusivo un tipo in cui qualcuno sta già
    in due organizzazioni è un 409: prima si sposta il membro."""
    v = _tipo(db, tid)
    if nome is not None:
        _catalogo(catalogo.rinomina, db, v, _nome(nome))
    if descrizione is not None:
        v.descrizione = descrizione
    if archiviato is not None:
        v.stato = "archiviata" if archiviato else "definita"
    if flag is not None:
        _catalogo(catalogo.imposta_flags, db, v, flag, FLAG_TIPO)
        db.flush()
        memo.dimentica(db)
        riallinea_esclusive(db, v.id)
    db.flush()
    return v


def riallinea_esclusive(db: Session, tipo_id: int) -> None:
    """**L'esclusiva per tipo nel database** (D331): `appartenenza.esclusiva_tipo_id` è il tipo dell'organizzazione se
    il tipo è esclusivo, vuoto altrimenti. Si riscrive quando il tipo cambia i flag o un'organizzazione cambia tipo;
    se qualcuno sta già in due organizzazioni del tipo diventato esclusivo, 409 con i nomi."""
    esclusivo = ESCLUSIVA in flag_del_tipo(db, tipo_id)
    righe = list(db.scalars(select(Appartenenza).join(Regno, Regno.voce_id == Appartenenza.regno_id)
                            .where(Regno.tipo_id == tipo_id)))
    # D359: i membri di un'organizzazione archiviata (un party sciolto) restano come storia e non la contano più
    archiviate = set(db.scalars(select(Regno.voce_id).join(Voce, Voce.id == Regno.voce_id)
                                .where(Regno.tipo_id == tipo_id, Voce.stato == "archiviata")))
    if esclusivo:
        visti: dict[tuple, Appartenenza] = {}
        for r in righe:
            if r.regno_id in archiviate:
                continue
            k = _chiave_riga(r)
            if k in visti:
                raise Conflitto(f"{SI.nome_di(portatore_di(db, r))} sta in «{nome_org(db, visti[k].regno_id)}» e in "
                                f"«{nome_org(db, r.regno_id)}»: il tipo non può diventare esclusivo finché non ne esce.")
            visti[k] = r
    for r in righe:
        r.esclusiva_tipo_id = tipo_id if esclusivo and r.regno_id not in archiviate else None
    db.flush()


# ---------------------------------------------------------------- le organizzazioni

def org(db: Session, oid) -> Regno:
    r = per_id(db, Regno, oid)
    if r is None:
        raise OrganizzazioneNonValida("Organizzazione non trovata.")
    return r


def nome_org(db: Session, oid) -> str:
    return catalogo.nome(db, oid) or ""


def archiviata(r: Regno) -> bool:
    return r.voce.stato == "archiviata"


def tutte(db: Session, *, flag: str | None = None, tipo_id: int | None = None, archiviate: bool = True) -> list[Regno]:
    """Le organizzazioni per nome: tutte, quelle di un tipo con quel flag (`flag`) o di quel tipo."""
    q = select(Regno).join(Voce, Voce.id == Regno.voce_id).order_by(Voce.nome_norm)
    if flag is not None:
        q = q.where(Regno.tipo_id.in_(tipi_con(db, flag) or [-1]))
    if tipo_id is not None:
        q = q.where(Regno.tipo_id == tipo_id)
    if not archiviate:
        q = q.where(Voce.stato != "archiviata")
    return list(db.scalars(q))


def etichetta(db: Session, r: Regno) -> str:
    """Come le rotte di sempre chiamano un'organizzazione titolare, destinataria o che conosce (scelta 4204):
    «regno» se il suo tipo dà la cittadinanza, altrimenti «gruppo». Solo una parola delle risposte."""
    return "regno" if ha(db, r, CITTADINANZA) else "gruppo"


def crea(db: Session, nome: str, tipo_id: int, *, descrizione: str | None = None, max_membri: int | None = None,
         esclusiva: bool = False, **colonne) -> Regno:
    """Un'organizzazione nuova del tipo indicato: una voce del catalogo (nome unico fra le organizzazioni) e la sua
    riga. `colonne`: i pezzi propri del regno (app/regni.py: chiave, opportunità, forma di governo, moneta…)."""
    t = _tipo(db, tipo_id)
    if t.stato == "archiviata":
        raise OrganizzazioneNonValida(f"Il tipo «{t.nome}» è archiviato: non se ne creano altre.")
    v = _catalogo(catalogo.crea, db, "regno", _nome(nome), descrizione=descrizione, stato="definita")
    r = Regno(voce_id=v.id, tipo_id=t.id, max_membri=_max(max_membri), esclusiva=bool(esclusiva), **colonne)
    db.add(r)
    db.flush()
    return r


def _regno_di_appartenenza(db: Session, r: Regno, rid) -> int | None:
    """D508: il regno a cui l'organizzazione appartiene: un'organizzazione il cui tipo dà la cittadinanza, non sé
    stessa e senza giri (il regno non appartiene, risalendo, all'organizzazione)."""
    if rid is None:
        return None
    x = per_id(db, Regno, rid)
    if x is None:
        raise OrganizzazioneNonValida("Regno non trovato.")
    if not ha(db, x, CITTADINANZA):
        raise OrganizzazioneNonValida(f"«{x.voce.nome}» non è un regno (il suo tipo non dà la cittadinanza).")
    visti, y = {r.voce_id}, x
    while y is not None:
        if y.voce_id in visti:
            raise OrganizzazioneNonValida(f"«{r.voce.nome}» non può appartenere a «{x.voce.nome}»: sarebbe un giro.")
        visti.add(y.voce_id)
        y = db.get(Regno, y.nel_regno_id) if y.nel_regno_id else None
    return x.voce_id


def _max(n) -> int | None:
    if n is None:
        return None
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise OrganizzazioneNonValida("Il numero massimo di membri è un intero da 1 in su (vuoto = nessun limite).")
    return n


def modifica(db: Session, oid, **campi) -> Regno:
    """Nome, descrizione, tipo, limiti (D331). Cambiare tipo riscrive l'esclusiva dei membri."""
    r = org(db, oid)
    if "nome" in campi and campi["nome"] is not None:
        _catalogo(catalogo.rinomina, db, r.voce, _nome(campi["nome"]))
    if "descrizione" in campi:
        r.voce.descrizione = campi["descrizione"]
    if "archiviata" in campi and campi["archiviata"] is not None and bool(campi["archiviata"]) != archiviata(r):
        # D304, D359: archiviata esce dagli elenchi, la storia e i membri di allora restano; i membri non la contano
        # più per l'esclusiva né per «insieme» (un party sciolto). Tornando, l'esclusiva si riscrive (409 se qualcuno
        # nel frattempo è entrato in un'altra dello stesso tipo esclusivo).
        r.voce.stato = "archiviata" if campi["archiviata"] else "definita"
        db.flush()
        riallinea_esclusive(db, r.tipo_id)
        SI.controlla_mantenuti(db)
    if "max_membri" in campi:
        m = _max(campi["max_membri"])
        if m is not None and len(righe(db, r)) > m:
            raise Conflitto(f"«{r.voce.nome}» ha già {_membri(len(righe(db, r)))}: più di {m}.")
        r.max_membri = m
    if "esclusiva" in campi and campi["esclusiva"] is not None:
        r.esclusiva = bool(campi["esclusiva"])
        if r.esclusiva:
            for a in righe(db, r):
                _controlla_esclusiva(db, r, portatore_di(db, a))
    if "sede_id" in campi:  # D508
        sid = campi["sede_id"]
        if sid is not None and per_id(db, Possedimento, sid) is None:
            raise OrganizzazioneNonValida("Possedimento non trovato.")
        r.sede_id = sid
    if "nel_regno_id" in campi:  # D508
        r.nel_regno_id = _regno_di_appartenenza(db, r, campi["nel_regno_id"])
    if "tipo_id" in campi and campi["tipo_id"] is not None and campi["tipo_id"] != r.tipo_id:
        vecchio = r.tipo_id
        r.tipo_id = _tipo(db, campi["tipo_id"]).id
        db.flush()
        memo.dimentica(db)
        riallinea_esclusive(db, r.tipo_id)
        riallinea_esclusive(db, vecchio)
    db.flush()
    return r


# ---------------------------------------------------------------- i membri (D330, D332)

def righe(db: Session, r: Regno) -> list[Appartenenza]:
    return list(db.scalars(select(Appartenenza).where(Appartenenza.regno_id == r.voce_id).order_by(Appartenenza.id)))


def portatore_di(db: Session, a: Appartenenza):
    return SI.portatore(db, {c: getattr(a, c) for c in SI.MODELLO if getattr(a, c) is not None})


def _chiave_riga(a: Appartenenza) -> tuple:
    return next((c, getattr(a, c)) for c in SI.MODELLO if getattr(a, c) is not None)


def membri(db: Session, r: Regno) -> list:
    """I membri, nell'ordine in cui sono entrati: PG, PNG ed esemplari di creature."""
    return [p for p in (portatore_di(db, a) for a in righe(db, r)) if p is not None]


def riga_di(db: Session, r: Regno, p) -> Appartenenza | None:
    if p is None or p.id is None:
        return None
    col = getattr(Appartenenza, SI.COLONNA[type(p)])
    return db.scalar(select(Appartenenza).where(Appartenenza.regno_id == r.voce_id, col == p.id))


def di(db: Session, p, *, flag: str | None = None, archiviate: bool = True) -> list[Regno]:
    """Le organizzazioni di un portatore (in ordine d'ingresso), solo quelle di un tipo con `flag` se si indica; senza
    le archiviate se `archiviate` è falso (D359: di un party sciolto il portatore è un membro di allora)."""
    if p is None or p.id is None or type(p) not in SI.COLONNA:
        return []
    col = getattr(Appartenenza, SI.COLONNA[type(p)])
    q = select(Regno).join(Appartenenza, Appartenenza.regno_id == Regno.voce_id).where(col == p.id)
    if flag is not None:
        q = q.where(Regno.tipo_id.in_(tipi_con(db, flag) or [-1]))
    if not archiviate:
        q = q.join(Voce, Voce.id == Regno.voce_id).where(Voce.stato != "archiviata")
    return list(db.scalars(q.order_by(Appartenenza.id)))


def ids_di(db: Session, pg_ids: list[int], *, flag: str | None = None) -> dict[int, set[int]]:
    """{pg_id: {id delle sue organizzazioni}} per più PG in una lettura."""
    out: dict[int, set[int]] = {i: set() for i in pg_ids}
    if not pg_ids:
        return out
    q = select(Appartenenza.pg_id, Appartenenza.regno_id).where(Appartenenza.pg_id.in_(pg_ids))
    if flag is not None:
        q = q.join(Regno, Regno.voce_id == Appartenenza.regno_id).where(Regno.tipo_id.in_(tipi_con(db, flag) or [-1]))
    for pid, rid in db.execute(q):
        out.setdefault(pid, set()).add(rid)
    return out


def cittadini(db: Session, r: Regno) -> list[Character]:
    """I PG cittadini dell'organizzazione (D298): vuoto se il suo tipo non dà la cittadinanza."""
    if not ha(db, r, CITTADINANZA):
        return []
    return list(db.scalars(select(Character).where(Character.cittadinanza_id == r.voce_id).order_by(Character.id)))


def partecipanti(db: Session, r: Regno) -> list:
    """**Chi fa parte dell'organizzazione**: i membri e, se il tipo dà la cittadinanza, i PG cittadini (D298), una
    volta sola. È chi conosce le sue missioni (D310) e chi elegge per lei (D300): lo stesso pezzo per ogni tipo, un
    party senza cittadini e un regno senza membri sono due composizioni (D329)."""
    out = membri(db, r)
    visti = {(type(x), x.id) for x in out}
    return out + [c for c in cittadini(db, r) if (Character, c.id) not in visti]


def capo(db: Session, r: Regno):
    """Il capo (D251, il capogruppo): chi tiene il rango segnato `capo`, o None."""
    a = db.scalar(select(Appartenenza).join(Rango, Rango.id == Appartenenza.rango_id)
                  .where(Appartenenza.regno_id == r.voce_id, Rango.capo.is_(True)))
    return portatore_di(db, a) if a is not None else None


def rango_capo(db: Session, r: Regno) -> Rango | None:
    return db.scalar(select(Rango).where(Rango.regno_id == r.voce_id, Rango.capo.is_(True)))


def _esclusive_di(db: Session, r: Regno) -> bool:
    return r.esclusiva or ha(db, r, ESCLUSIVA)


def _controlla_esclusiva(db: Session, r: Regno, p) -> None:
    """D331: un portatore non sta in due organizzazioni dello stesso tipo se il tipo, o una delle due, è esclusiva."""
    for altra in di(db, p, archiviate=False):
        if altra.voce_id == r.voce_id or altra.tipo_id != r.tipo_id:
            continue
        if _esclusive_di(db, r) or altra.esclusiva:
            raise Conflitto(f"{SI.nome_di(p)} sta già in «{altra.voce.nome}», dello stesso tipo: si sta in una sola "
                            "(D331). Prima esce da lì.")


def requisiti_mancanti(db: Session, r: Regno, p) -> list[str]:
    """D331: i requisiti d'ingresso dell'organizzazione e del suo tipo che il portatore non ha (testi)."""
    out = []
    for q in _requisiti(db, regno_id=r.voce_id) + _requisiti(db, tipo_id=r.tipo_id):
        if not _soddisfa(db, q, p):
            out.append(_testo_requisito(db, q))
    return out


def _soddisfa(db: Session, q: RequisitoIngresso, p) -> bool:
    if isinstance(p, CreaturaIstanza):  # un esemplare non ha cittadinanza, livello del PG, titoli né classi
        return False
    if q.genere == "livello":
        return (p.level or 0) >= q.livello
    if q.genere == "razza":
        return p.razza_id == q.voce_id
    if q.genere == "cittadinanza":
        return isinstance(p, Character) and p.cittadinanza_id == q.voce_id
    modello, col = (PgTitolo, PgTitolo.titolo_id) if q.genere == "titolo" else (PgClasse, PgClasse.classe_id)
    chi = modello.pg_id if isinstance(p, Character) else modello.npc_id
    return db.scalar(select(modello.id).where(chi == p.id, col == q.voce_id).limit(1)) is not None


def _testo_requisito(db: Session, q: RequisitoIngresso) -> str:
    if q.genere == "livello":
        return f"livello {q.livello} o più"
    return {"cittadinanza": "cittadinanza", "razza": "razza", "titolo": "titolo", "classe": "classe"}[q.genere] \
        + f" «{catalogo.nome(db, q.voce_id) or q.voce_id}»"


def _conta_rango(db: Session, rango_id: int, tranne: int | None = None) -> int:
    q = select(func.count()).select_from(Appartenenza).where(Appartenenza.rango_id == rango_id)
    if tranne is not None:
        q = q.where(Appartenenza.id != tranne)
    return db.scalar(q) or 0


def _rango(db: Session, r: Regno, rid) -> Rango | None:
    if rid is None:
        return None
    x = per_id(db, Rango, rid)
    if x is None or x.regno_id != r.voce_id:
        raise OrganizzazioneNonValida(f"Il rango non è di «{r.voce.nome}».")
    return x


def _posto_nel_rango(db: Session, x: Rango | None, a: Appartenenza | None) -> None:
    if x is not None and x.max_membri is not None and _conta_rango(db, x.id, a.id if a else None) >= x.max_membri:
        raise Conflitto(f"Il rango «{x.nome}» ha già {_membri(x.max_membri)}: il massimo (D331).")


def entra(db: Session, r: Regno, p, *, rango_id: int | None = None, forza: bool = False) -> Appartenenza:
    """**Il portatore entra nell'organizzazione** (D330), con un rango o senza. Controlla l'esclusiva e i numeri
    (sempre) e i requisiti (D331, salvo `forza`: il Master forza l'ingresso). Chi c'è già cambia solo rango.
    D515: ciò che l'organizzazione e il rango concedono arriva (app/fonti_mondo.py)."""
    from . import fonti_mondo  # import locale: le fonti del mondo leggono le organizzazioni
    with fonti_mondo.cambio(db, p):
        return _entra(db, r, p, rango_id=rango_id, forza=forza)


def _entra(db: Session, r: Regno, p, *, rango_id: int | None, forza: bool) -> Appartenenza:
    a = riga_di(db, r, p)
    if a is not None:
        imposta_rango(db, r, p, rango_id)
        return a
    if archiviata(r):
        raise Conflitto(f"«{r.voce.nome}» è archiviata: non ci entra nessuno. Riportala prima fra le attive.")
    if not forza:
        mancano = requisiti_mancanti(db, r, p)
        if mancano:
            raise Conflitto(f"{SI.nome_di(p)} non ha i requisiti di «{r.voce.nome}»: " + "; ".join(mancano)
                            + ". Il Master può forzare l'ingresso.")
    _controlla_esclusiva(db, r, p)
    if r.max_membri is not None and len(righe(db, r)) >= r.max_membri:
        raise Conflitto(f"«{r.voce.nome}» ha già {_membri(r.max_membri)}: il massimo (D331).")
    x = _rango(db, r, rango_id)
    _posto_nel_rango(db, x, None)
    a = Appartenenza(regno_id=r.voce_id, entrato_at=_ora(), rango_id=x.id if x else None,
                     esclusiva_tipo_id=r.tipo_id if ha(db, r, ESCLUSIVA) else None,
                     **{SI.COLONNA[type(p)]: p.id})
    db.add(a)
    db.flush()
    _al_seggio(db, x, p)
    return a


def imposta_rango(db: Session, r: Regno, p, rango_id: int | None) -> Appartenenza:
    """Il rango del membro diventa `rango_id` (None = nessuno), entro i numeri del rango (D331). D515: ciò che il
    rango di prima concedeva in modo vincolato smette di valere, quello del nuovo arriva."""
    from . import fonti_mondo
    with fonti_mondo.cambio(db, p):
        return _imposta_rango(db, r, p, rango_id)


def _imposta_rango(db: Session, r: Regno, p, rango_id: int | None) -> Appartenenza:
    a = riga_di(db, r, p)
    if a is None:
        raise OrganizzazioneNonValida(f"{SI.nome_di(p)} non è in «{r.voce.nome}».")
    x = _rango(db, r, rango_id)
    if (x.id if x else None) == a.rango_id:
        return a
    _posto_nel_rango(db, x, a)
    a.rango_id = x.id if x else None
    db.flush()
    _al_seggio(db, x, p)
    return a


def _al_seggio(db: Session, x: Rango | None, p) -> None:
    """D330: un rango che è un seggio insedia chi lo riceve (`regni.insedia`, con il titolo del seggio). Lasciare il
    rango non toglie dal seggio: la successione la decide il Master (D301)."""
    if x is None or x.seggio_id is None or not isinstance(p, (Character, Npc)):
        return
    from . import regni  # import locale: i regni usano le organizzazioni
    s = db.get(Seggio, x.seggio_id)
    if s is not None and (s.pg_id, s.npc_id) != ((p.id, None) if isinstance(p, Character) else (None, p.id)):
        regni.insedia(db, s.id, {"tipo": "pg" if isinstance(p, Character) else "npc", "id": p.id},
                      motivo=f"Rango «{x.nome}» in «{nome_org(db, x.regno_id)}»")


def esce(db: Session, r: Regno, p) -> bool:
    """Il portatore esce dall'organizzazione. Vero se c'era. D515: le vincolate dell'organizzazione e del rango
    smettono di valere; ciò che gli era stato consegnato resta."""
    from . import fonti_mondo
    a = riga_di(db, r, p)
    if a is None:
        return False
    with fonti_mondo.cambio(db, p):
        db.delete(a)
        db.flush()
    return True


# ---------------------------------------------------------------- i ranghi (D330)

def ranghi(db: Session, r: Regno) -> list[Rango]:
    return list(db.scalars(select(Rango).where(Rango.regno_id == r.voce_id).order_by(Rango.ordine.desc(), Rango.id)))


def _seggio_di(db: Session, r: Regno, sid) -> int | None:
    if sid is None:
        return None
    s = per_id(db, Seggio, sid)
    if s is None or s.regno_id != r.voce_id:
        raise OrganizzazioneNonValida(f"Il seggio non è di «{r.voce.nome}».")
    return s.id


def crea_rango(db: Session, oid, nome: str, *, ordine: int = 0, max_membri: int | None = None, capo: bool = False,
               seggio_id: int | None = None, guida: bool = False) -> Rango:
    r = org(db, oid)
    n = _nome(nome, RANGO_MAX, "Il nome del rango")
    if db.scalar(select(Rango.id).where(Rango.regno_id == r.voce_id, Rango.nome == n)) is not None:
        raise Conflitto(f"«{r.voce.nome}» ha già il rango «{n}».")
    if capo and rango_capo(db, r) is not None:
        raise Conflitto(f"«{r.voce.nome}» ha già un rango di capo: «{rango_capo(db, r).nome}».")
    x = Rango(regno_id=r.voce_id, nome=n, ordine=int(ordine or 0), capo=True if capo else None,
              max_membri=1 if capo else _max(max_membri), seggio_id=_seggio_di(db, r, seggio_id), guida=bool(guida))
    db.add(x)
    db.flush()
    return x


def modifica_rango(db: Session, rid, **campi) -> Rango:
    x = per_id(db, Rango, rid)
    if x is None:
        raise OrganizzazioneNonValida("Rango non trovato.")
    r = db.get(Regno, x.regno_id)
    if campi.get("nome") is not None:
        n = _nome(campi["nome"], RANGO_MAX, "Il nome del rango")
        if db.scalar(select(Rango.id).where(Rango.regno_id == x.regno_id, Rango.nome == n, Rango.id != x.id)):
            raise Conflitto(f"«{r.voce.nome}» ha già il rango «{n}».")
        x.nome = n
    if campi.get("ordine") is not None:
        x.ordine = int(campi["ordine"])
    if "capo" in campi and campi["capo"] is not None:
        if campi["capo"] and not x.capo:
            altro = rango_capo(db, r)
            if altro is not None:
                raise Conflitto(f"«{r.voce.nome}» ha già un rango di capo: «{altro.nome}».")
            if _conta_rango(db, x.id) > 1:
                raise Conflitto(f"Il capo è uno solo: il rango «{x.nome}» ne ha {_conta_rango(db, x.id)}.")
            x.capo, x.max_membri = True, 1
        elif not campi["capo"]:
            x.capo = None
    if "max_membri" in campi and not x.capo:
        m = _max(campi["max_membri"])
        if m is not None and _conta_rango(db, x.id) > m:
            raise Conflitto(f"Il rango «{x.nome}» ha già {_membri(_conta_rango(db, x.id))}: più di {m}.")
        x.max_membri = m
    if "seggio_id" in campi:
        x.seggio_id = _seggio_di(db, r, campi["seggio_id"])
    if campi.get("guida") is not None:  # D508
        x.guida = bool(campi["guida"])
    db.flush()
    return x


def elimina_rango(db: Session, rid) -> None:
    """Il rango non c'è più: chi lo teneva resta membro senza rango."""
    x = per_id(db, Rango, rid)
    if x is None:
        raise OrganizzazioneNonValida("Rango non trovato.")
    db.delete(x)
    db.flush()


def rango_api(db: Session, x: Rango) -> dict:
    return {"id": x.id, "nome": x.nome, "ordine": x.ordine, "max_membri": x.max_membri, "capo": bool(x.capo),
            "guida": bool(x.guida),
            "seggio": {"id": x.seggio_id, "nome": db.get(Seggio, x.seggio_id).nome} if x.seggio_id else None,
            "membri": _conta_rango(db, x.id)}


# ---------------------------------------------------------------- i requisiti (D331)

def _requisiti(db: Session, *, regno_id: int | None = None, tipo_id: int | None = None) -> list[RequisitoIngresso]:
    col = RequisitoIngresso.regno_id if regno_id is not None else RequisitoIngresso.tipo_id
    return list(db.scalars(select(RequisitoIngresso).where(col == (regno_id if regno_id is not None else tipo_id))
                           .order_by(RequisitoIngresso.id)))


TIPO_VOCE_REQUISITO = {"cittadinanza": "regno", "razza": "razza", "titolo": "titolo", "classe": "classe"}


def imposta_requisiti(db: Session, righe_in: list[dict], *, regno_id: int | None = None,
                      tipo_id: int | None = None) -> None:
    """I requisiti d'ingresso (D331) dell'organizzazione o del tipo diventano questi: [{genere, voce_id | livello}]."""
    if (regno_id is None) == (tipo_id is None):
        raise OrganizzazioneNonValida("I requisiti sono di un'organizzazione oppure di un tipo.")
    if regno_id is not None:
        org(db, regno_id)
    else:
        _tipo(db, tipo_id)
    nuove = []
    for x in righe_in or []:
        g = x.get("genere")
        if g not in GENERI:
            raise OrganizzazioneNonValida(f"Un requisito è uno fra {', '.join(GENERI)}.")
        if g == "livello":
            liv = x.get("livello")
            if isinstance(liv, bool) or not isinstance(liv, int) or liv < 1:
                raise OrganizzazioneNonValida("Il livello minimo è un intero da 1 in su.")
            nuove.append(RequisitoIngresso(regno_id=regno_id, tipo_id=tipo_id, genere=g, livello=liv))
            continue
        v = per_id(db, Voce, x.get("voce_id"))
        if v is None or v.tipo != TIPO_VOCE_REQUISITO[g]:
            raise OrganizzazioneNonValida(f"Requisito «{g}»: la voce non è un{'a' if g in ('razza', 'classe') else 'o'}"
                                          f" {g if g != 'cittadinanza' else 'regno'} del catalogo.")
        if g == "cittadinanza" and not ha(db, db.get(Regno, v.id), CITTADINANZA):
            raise OrganizzazioneNonValida(f"«{v.nome}» non dà la cittadinanza.")
        nuove.append(RequisitoIngresso(regno_id=regno_id, tipo_id=tipo_id, genere=g, voce_id=v.id))
    for q in _requisiti(db, regno_id=regno_id, tipo_id=tipo_id):
        db.delete(q)
    db.flush()
    for q in nuove:
        db.add(q)
    db.flush()


def requisiti_api(db: Session, *, regno_id: int | None = None, tipo_id: int | None = None) -> list[dict]:
    return [{"id": q.id, "genere": q.genere, "livello": q.livello,
             "voce": {"id": q.voce_id, "nome": catalogo.nome(db, q.voce_id)} if q.voce_id else None,
             "testo": _testo_requisito(db, q)}
            for q in _requisiti(db, regno_id=regno_id, tipo_id=tipo_id)]


# ---------------------------------------------------------------- per le API

def tipo_breve(db: Session, tipo_id: int) -> dict:
    return {"id": tipo_id, "nome": catalogo.nome(db, tipo_id), "flag": sorted(flag_del_tipo(db, tipo_id))}


def chiave_api(p) -> dict:
    """{tipo (pg, npc, creatura), id, nome}: come le rotte indicano un portatore."""
    return {"tipo": next(t for t, m in SI.TIPI.items() if isinstance(p, m)), "id": p.id, "nome": SI.nome_di(p)}


def membro_api(db: Session, a: Appartenenza) -> dict | None:
    p = portatore_di(db, a)
    if p is None:
        return None
    x = db.get(Rango, a.rango_id) if a.rango_id else None
    return {**chiave_api(p), "rango": {"id": x.id, "nome": x.nome} if x else None, "entrato_at": a.entrato_at}


def per_api(db: Session, r: Regno) -> dict:
    """{id, nome, descrizione, archiviata, tipo {id, nome, flag}, esclusiva, max_membri, membri, ranghi, requisiti,
    capo}."""
    c = capo(db, r)
    return {"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione, "archiviata": archiviata(r),
            "tipo": tipo_breve(db, r.tipo_id), "esclusiva": bool(r.esclusiva), "max_membri": r.max_membri,
            "membri": [m for m in (membro_api(db, a) for a in righe(db, r)) if m is not None],
            "ranghi": [rango_api(db, x) for x in ranghi(db, r)],
            "requisiti": requisiti_api(db, regno_id=r.voce_id),
            "capo": chiave_api(c) if c is not None else None, **pezzi_api(db, r)}


def pezzi_api(db: Session, r: Regno) -> dict:
    """D508: la sede, il regno a cui appartiene, i ranghi che guidano con chi li tiene."""
    sede = db.get(Possedimento, r.sede_id) if r.sede_id else None
    regno = db.get(Regno, r.nel_regno_id) if r.nel_regno_id else None
    guida = []
    for x in ranghi(db, r):
        if x.guida:
            chi = [m for m in (membro_api(db, a) for a in db.scalars(
                select(Appartenenza).where(Appartenenza.rango_id == x.id).order_by(Appartenenza.id))) if m is not None]
            guida.append({"id": x.id, "nome": x.nome, "membri": [{k: m[k] for k in ("tipo", "id", "nome")} for m in chi]})
    return {"sede": {"id": sede.id, "nome": sede.nome} if sede else None,
            "regno": {"id": regno.voce_id, "nome": regno.voce.nome} if regno else None, "guida": guida}


def breve(db: Session, r: Regno) -> dict:
    return {"id": r.voce_id, "nome": r.voce.nome, "tipo": tipo_breve(db, r.tipo_id), "archiviata": archiviata(r)}


def _membri_per_rango(db: Session, r: Regno, tranne: Appartenenza | None) -> list[dict]:
    """I membri (tranne una riga) dal rango più alto (`ordine`), i senza rango in fondo, poi in ordine d'ingresso."""
    ordine = {x.id: i for i, x in enumerate(ranghi(db, r))}
    xs = [a for a in righe(db, r) if tranne is None or a.id != tranne.id]
    xs.sort(key=lambda a: (ordine.get(a.rango_id, len(ordine)), a.id))
    return [m for m in (membro_api(db, a) for a in xs) if m is not None]


def del_pg(db: Session, c: Character) -> list[dict]:
    """**Le organizzazioni di un PG, per il suo giocatore** (D330; scelta 4280): di ognuna il nome, il tipo, il suo
    rango, la descrizione, il capo (chi tiene il rango `capo`, con il rango; `null` se nessuno) e gli altri membri con
    il rango (`membri`, dal rango più alto). Per i tipi con la cittadinanza `membri` è `null`: possono essere tanti e
    il regno ha la sua pagina. Requisiti, limiti, seggi e il resto restano del Master."""
    out = []
    for r in di(db, c):
        a = riga_di(db, r, c)
        x = db.get(Rango, a.rango_id) if a is not None and a.rango_id else None
        ac = db.scalar(select(Appartenenza).join(Rango, Rango.id == Appartenenza.rango_id)
                       .where(Appartenenza.regno_id == r.voce_id, Rango.capo.is_(True)))
        out.append({**breve(db, r), "rango": {"id": x.id, "nome": x.nome} if x else None,
                    "descrizione": r.voce.descrizione or "",
                    "capo": membro_api(db, ac) if ac is not None else None, **pezzi_api(db, r),
                    "membri": None if ha(db, r, CITTADINANZA) else _membri_per_rango(db, r, a)})
    return out


def risolvi_portatore(db: Session, chiave: dict | Any):
    tipo, pid = (chiave.get("tipo"), chiave.get("id")) if isinstance(chiave, dict) else (
        getattr(chiave, "tipo", None), getattr(chiave, "id", None))
    modello = SI.TIPI.get(tipo)
    p = per_id(db, modello, pid) if modello is not None else None
    if p is None:
        raise OrganizzazioneNonValida(f"Portatore non trovato: {tipo} {pid}.")
    return p

