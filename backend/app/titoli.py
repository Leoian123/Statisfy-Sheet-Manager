"""I titoli (passo 9 della migrazione a entità, docs/migrazione/SCHEMA.md §3.7 e §4.5; D6, D9, D18, D21, D59).

È **il solo modulo che legge e scrive `titolo`, `pg_titolo` e `roll_titolo`**.

- **Il titolo del catalogo** (`titolo`): voce (nome, descrizione, altri nomi), `rarita` (chiave del vocabolario chiuso
  di app/rules.py; vuota = non ancora definita) e `unico`. Ciò che fa sono le sue righe di `concessione`
  (app/concessioni.py): le abilità e gli status che concede, **vincolati** (finché lo si possiede) oppure no
  (consegnati una volta, e restano: D80). **Un titolo non ha modificatori suoi** (D82): un bonus è un'abilità
  passiva che porta il modificatore, concessa dal titolo; `bonus` in `crea` e `modifica` la fa nascere e la concede
  in un solo gesto.
- **Il titolo posseduto** (`pg_titolo`): `dai` e `togli`, le due sole scritture. Il portatore è un PG o un PNG (D282,
  come talenti e devozione). Un titolo `unico` ha un solo possessore, fra PG e PNG insieme: lo rifiuta il servizio con
  un messaggio leggibile, e comunque **il database** (`unico_blocco`).
- **La colonna «Titoli» delle statistiche (D21)** non si salva più: `rules.titoli_di` somma i bonus fissi delle passive
  che i titoli posseduti concedono (ogni modificatore dice da quale fonte viene la sua passiva).
- **I titoli scritti sulle schede prima del catalogo** (`characters.titles`) non si sono convertiti (D59) e non ci
  sono più (D107): i titoli si ricreano dal catalogo.
- **I titoli allegati a un tiro** (`roll_titolo`): il titolo posseduto da cui viene un bonus, per id.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, concessioni, possesso, rules
from . import statistiche_fonte as SF
from .models import Character, Npc, PgTitolo, Roll, RollTitolo, Titolo, Voce

Portatore = Character | Npc
COLONNA = {Character: "pg_id", Npc: "npc_id"}  # D282: anche un PNG ha titoli

_MANCA = object()  # in `modifica`: campo non indicato


class TitoloNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise TitoloNonValido(str(e)) from None


def _esiste(db: Session, titolo_id) -> Titolo:
    t = db.get(Titolo, titolo_id) if isinstance(titolo_id, int) and not isinstance(titolo_id, bool) else None
    if t is None:
        raise TitoloNonValido("Titolo non trovato.")
    return t


def _rarita(db: Session, v) -> int | None:
    """La rarità: l'**id** di una rarità del catalogo (D464); alla soglia anche la chiave o il nome
    (`riferimenti.rarita`). Vuota = non ancora definita (D6)."""
    from . import riferimenti  # import locale: il traduttore dei riferimenti dipende dal catalogo
    try:
        return riferimenti.rarita(db, v)
    except riferimenti.RiferimentoNonValido as e:
        raise TitoloNonValido(str(e)) from None


# ---------------------------------------------------------------- il catalogo

def _colonna(p: Any):
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        raise TitoloNonValido("Solo un personaggio o un PNG possiede titoli.")
    return getattr(PgTitolo, col)


def _possessori(db: Session, ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{titolo_id: [{tipo: "pg" | "png", id, nome}]}, dal primo che lo ha avuto (D282: anche i PNG)."""
    righe = []
    for modello, col, tipo in ((Character, PgTitolo.pg_id, "pg"), (Npc, PgTitolo.npc_id, "png")):
        q = select(PgTitolo.titolo_id, modello.id, modello.name, PgTitolo.acquisito_at, PgTitolo.id) \
            .join(modello, modello.id == col)
        if ids is not None:
            q = q.where(PgTitolo.titolo_id.in_(list(ids)))
        righe += [(quando, rid, tid, tipo, pid, nome) for tid, pid, nome, quando, rid in db.execute(q)]
    out: dict[int, list[dict]] = {}
    for _, _, tid, tipo, pid, nome in sorted(righe, key=lambda r: (r[0], r[1])):
        out.setdefault(tid, []).append({"tipo": tipo, "id": pid, "nome": nome})
    return out


def possessori(db: Session, titolo_id: int) -> list[dict]:
    """Chi possiede quel titolo, dal primo: [{tipo, id, nome}]."""
    return _possessori(db, [titolo_id]).get(titolo_id, [])


def definizioni(db: Session) -> list[dict]:
    """I titoli del catalogo in ordine alfabetico, archiviati compresi: [{id, nome, descrizione, rarita (chiave),
    rarita_nome, unico, alias, stato, archiviata, statistiche [le statistiche che dà: {id, statistica_id, nome, codice,
    valore, vincolata, testo}, D113 §3], concessioni [righe con i nomi, e i modificatori della passiva concessa],
    possessori [{id, nome}]}]."""
    tutti = sorted(db.scalars(select(Titolo)), key=lambda t: t.voce.nome_norm)
    ids = [t.voce_id for t in tutti]
    alias = catalogo.alias_di(db, ids)
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    chi = _possessori(db)
    return [{"id": t.voce_id, "nome": t.voce.nome, "descrizione": t.voce.descrizione or "", "rarita": t.rarita, "rarita_id": t.rarita_id,
             "rarita_nome": rules.rarita_nome(t.rarita), "unico": bool(t.unico), "alias": alias.get(t.voce_id, []),
             "stato": t.voce.stato, "archiviata": t.voce.stato == "archiviata",
             "statistiche": stat.get(t.voce_id, []),
             "concessioni": conc.get(t.voce_id, []),
             "possessori": chi.get(t.voce_id, [])} for t in tutti]


def per_nome(db: Session, nome) -> Titolo | None:
    """Il titolo con quel nome o con quell'altro nome: il punto in cui un nome scritto diventa un titolo."""
    v = catalogo.trova(db, "titolo", str(nome or "")) if str(nome or "").strip() else None
    return db.get(Titolo, v.id) if v is not None else None


def _tratti(db: Session, t: Titolo, concessioni_, bonus, creata_da: int | None = None,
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
        raise TitoloNonValido(str(e)) from None
    return note


def crea(db: Session, nome: str, *, descrizione: str | None = None, rarita: str | None = None, unico: bool = False,
         alias: Iterable[str] = (), concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA,
         creata_da: int | None = None, abbozzo: bool = False) -> Titolo:
    """Nuovo titolo del catalogo (voce + titolo): nasce definito, oppure abbozzo se nasce al volo (`abbozzo`, D6). Bastano id e nome (D6): rarità e concessioni
    possono arrivare dopo. `statistiche` = le statistiche che dà [{statistica_id, valore, vincolata}] (D113 §3);
    `concessioni` = le righe come le manda il loro editor; `bonus` = [{nome?, vincolata, modificatori}]: ognuno
    diventa una passiva concessa (D82). Un titolo non ha modificatori suoi."""
    rarita = _rarita(db, rarita)
    voce = _voce(catalogo.crea, db, "titolo", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="abbozzo" if abbozzo else "definita")
    t = Titolo(voce_id=voce.id, rarita_id=rarita, unico=bool(unico), voce=voce)
    db.add(t)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    _tratti(db, t, concessioni, bonus, creata_da, statistiche)
    return t


def modifica(db: Session, titolo_id: int, *, nome=_MANCA, descrizione=_MANCA, rarita=_MANCA, unico=_MANCA,
             alias=_MANCA, concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA,
             creata_da: int | None = None) -> tuple[Titolo, list[str]]:
    """Cambia un titolo: chi lo possiede lo indica per id e lo segue subito (D6). Cambiano solo i campi indicati.
    Renderlo `unico` quando lo possiedono in più di uno è rifiutato: prima va tolto a chi non deve averlo.
    `bonus` si **aggiunge** a ciò che il titolo concede (D82). Ritorna il titolo e le note per il Master (ciò che è
    stato consegnato, un'abilità che a qualcuno non si è potuta dare)."""
    t = _esiste(db, titolo_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, t.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, t.voce, descrizione)
    if rarita is not _MANCA:
        t.rarita_id = _rarita(db, rarita)
    if unico is not _MANCA and bool(unico) != bool(t.unico):
        righe = list(db.scalars(select(PgTitolo).where(PgTitolo.titolo_id == t.voce_id)))
        if unico and len(righe) > 1:
            nomi = ", ".join(x["nome"] for x in _possessori(db, [t.voce_id]).get(t.voce_id, []))
            raise TitoloNonValido(f"«{t.voce.nome}» lo possiedono in {len(righe)} ({nomi}): un titolo unico ha un solo "
                                  "possessore. Toglilo prima a chi non deve averlo.")
        t.unico = bool(unico)
        for r in righe:
            r.unico_blocco = t.voce_id if t.unico else None
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, t.voce, alias or ())
    note = _tratti(db, t, concessioni, bonus, creata_da, statistiche)
    catalogo.definisci(db, t.voce)
    db.flush()
    return t, note


def archivia(db: Session, titolo_id: int, archiviata: bool = True) -> Titolo:
    """Un titolo archiviato non si propone più; chi lo possiede lo conserva, con i suoi tratti."""
    t = _esiste(db, titolo_id)
    catalogo.imposta_stato(db, t.voce, archiviata)
    return t


def per_editor(db: Session) -> dict:
    """Ciò che serve all'editor dei titoli oltre all'elenco: la scala delle rarità e ciò che si può concedere."""
    return {"rarita": rules.rarita_vocabolario(), "concedibili": concessioni.per_editor(db),
            "statistiche_catalogo": SF.per_editor(db)}


def da_forgia(db: Session, voce_libreria: Mapping, *, creata_da: int | None = None) -> tuple[Titolo, list[str]]:
    """Il titolo del catalogo che nasce da un titolo della Forgia (D18: il titolo è un'entità del catalogo). Dalla
    bozza vengono il nome, la rarità (riconosciuta con `rules.rarita_chiave`, l'unico punto che legge un nome di
    rarità), la descrizione (come si ottiene, l'effetto, ciò che sblocca) e i bonus `{codice: valore}`, che
    diventano **righe della lista di statistiche del titolo** (D113 §3), per id. Sono **vincolate**: l'evoluzione di
    un titolo della Forgia toglie il precedente, e con lui i suoi bonus (scelta 718; D21: il contributo dei titoli si
    calcola dai titoli posseduti). Il codice di una statistica diventa un id qui (`statistiche_fonte.da_codici`): uno
    che non è nel catalogo non diventa nulla, e lo dice la nota.
    D357: solo il nome è obbligatorio. L'abilità che il titolo concede (`abilita_id`) è una concessione, per id.
    Come si ottiene, un effetto scritto come testo (bozze di prima), ciò che sblocca, l'azione scatenante, il
    contesto, i testimoni e quando si rivela un titolo segreto vanno nella descrizione.
    Ritorna il titolo e le note."""
    d = voce_libreria
    parti = [str(d.get("how") or "").strip()]
    eff = d.get("effect") if isinstance(d.get("effect"), Mapping) else None
    if eff and str(eff.get("text") or "").strip():
        parti.append(f"Effetto {eff.get('type') or ''}: {str(eff['text']).strip()}".replace("  ", " "))
    for chiave, etichetta in (("unlocks", "Sblocca"), ("trigger", "Azione scatenante"), ("context", "Contesto"),
                              ("witnesses", "Testimoni"), ("reveal", "Segreto: si rivela")):
        if str(d.get(chiave) or "").strip():
            parti.append(f"{etichetta}: {str(d[chiave]).strip()}")
    righe, note = SF.da_codici(db, d.get("bonus"), vincolata=True, cosa="Bonus")
    conc = [{"oggetto_id": d["abilita_id"]}] if isinstance(d.get("abilita_id"), int) else _MANCA
    t = crea(db, str(d.get("name") or ""), descrizione="\n".join(p for p in parti if p) or None,
             rarita=rules.rarita_chiave(d.get("rarity")), statistiche=righe if righe else _MANCA, concessioni=conc,
             creata_da=creata_da)
    return t, note


# ---------------------------------------------------------------- i titoli di un personaggio

def _righe(db: Session, p: Portatore) -> list[PgTitolo]:
    return list(db.scalars(select(PgTitolo).where(_colonna(p) == p.id).order_by(PgTitolo.acquisito_at, PgTitolo.id)))


def possiede(db: Session, c: Portatore, titolo_id: int) -> PgTitolo | None:
    return db.scalar(select(PgTitolo).where(_colonna(c) == c.id, PgTitolo.titolo_id == titolo_id))


def di(db: Session, c: Portatore) -> list[dict]:
    """I titoli che il personaggio possiede, dal più vecchio, come li mostra la scheda: [{id (del possesso),
    titolo_id, nome, descrizione, rarita, rarita_nome, unico, archiviato, acquisito_at, statistiche (D113 §3),
    concessioni [righe con i nomi, e i modificatori della passiva concessa]}]. Nome, bonus e concessioni si leggono
    adesso dal catalogo."""
    righe = _righe(db, c) if c.id is not None else []
    if not righe:
        return []
    ids = [r.titolo_id for r in righe]
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    out = []
    for r in righe:
        t = db.get(Titolo, r.titolo_id)
        out.append({"id": r.id, "titolo_id": t.voce_id, "nome": t.voce.nome, "descrizione": t.voce.descrizione or "",
                    "rarita": t.rarita, "rarita_id": t.rarita_id, "rarita_nome": rules.rarita_nome(t.rarita),
                    "unico": bool(t.unico), "archiviato": t.voce.stato == "archiviata", "acquisito_at": r.acquisito_at,
                    "statistiche": stat.get(t.voce_id, []), "concessioni": conc.get(t.voce_id, [])})
    return out


def dai(db: Session, c: Portatore, titolo_id: int, *, applicata_da: int | None = None) -> tuple[PgTitolo, list[str]]:
    """**Dà** al personaggio un titolo del catalogo. Le sue concessioni non vincolate gli vengono consegnate adesso,
    e restano; le vincolate valgono finché lo possiede (D80). Un titolo `unico` che ha già un possessore è
    rifiutato; se due richieste arrivano insieme, la seconda la ferma il database. Ritorna il possesso e le note."""
    t = _esiste(db, titolo_id)
    nome = t.voce.nome
    col = _colonna(c)

    def riga() -> PgTitolo:
        if t.unico:
            altri = _possessori(db, [t.voce_id]).get(t.voce_id, [])
            if altri:
                raise TitoloNonValido(f"«{nome}» è un titolo unico e lo possiede già {altri[0]['nome']}.")
        return PgTitolo(titolo_id=t.voce_id, acquisito_at=_ora(), unico_blocco=t.voce_id if t.unico else None,
                        **{col.key: c.id})
    # due richieste insieme: la seconda la ferma `UNIQUE(unico_blocco)` (app/possesso.py)
    return possesso.dai(db, c, t.voce, gia_posseduta=lambda: possiede(db, c, t.voce_id), nuova_riga=riga,
                        errore=TitoloNonValido, applicata_da=applicata_da,
                        archiviata=f"«{nome}» è archiviato: riportalo nel catalogo prima di darlo a qualcuno.",
                        gia=f"{c.name} ha già il titolo «{nome}».",
                        conflitto=f"«{nome}» è un titolo unico e ha già un possessore.")


def togli(db: Session, c: Portatore, titolo_id: int) -> list[str]:
    """**Toglie** il titolo al personaggio: smettono di valere le sue concessioni vincolate (le abilità e gli status
    che aveva solo finché lo possedeva). Ciò che gli era stato consegnato resta, bonus compresi (D80, D82)."""
    return possesso.togli(db, c, possiede(db, c, titolo_id), errore=TitoloNonValido,
                          non_posseduta=f"{c.name} non ha questo titolo.")


def _posseduti(db: Session, p: Any) -> list[dict]:
    """I titoli che un portatore possiede, come fonti di tratti: [{voce_id, tipo, nome, acquisito_at}]. Un PG o un PNG
    (D282); un esemplare di creatura non ha titoli."""
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return []
    return [{"voce_id": vid, "tipo": "titolo", "nome": nome, "acquisito_at": quando}
            for vid, nome, quando in db.execute(
                select(PgTitolo.titolo_id, Voce.nome, PgTitolo.acquisito_at).join(Voce, Voce.id == PgTitolo.titolo_id)
                .where(getattr(PgTitolo, col) == p.id).order_by(PgTitolo.acquisito_at, PgTitolo.id))]


def _chi_possiede(db: Session, titolo_id: int) -> list[Portatore]:
    pg = list(db.scalars(select(Character).join(PgTitolo, PgTitolo.pg_id == Character.id)
                         .where(PgTitolo.titolo_id == titolo_id).order_by(Character.id)).unique())
    png = list(db.scalars(select(Npc).join(PgTitolo, PgTitolo.npc_id == Npc.id)
                          .where(PgTitolo.titolo_id == titolo_id).order_by(Npc.id)).unique())
    return pg + png


# I titoli posseduti sono fonti di concessioni (app/concessioni.py): è tutto ciò che un titolo dà (D82).
concessioni.registra_fonte("titolo", _posseduti, _chi_possiede)


# ---------------------------------------------------------------- titoli allegati a un tiro

def allega(db: Session, tiro: Roll, c: Character, voci: Iterable[Mapping[str, Any]]) -> list[RollTitolo]:
    """Allega a un tiro i bonus che vengono da titoli del personaggio: `voci` = [{titolo_id, mod, testo}]. Il titolo
    deve essere uno di quelli che possiede adesso."""
    out, visti = [], set()
    for v in voci:
        tid = v.get("titolo_id")
        if isinstance(tid, bool) or not isinstance(tid, int) or possiede(db, c, tid) is None:
            raise TitoloNonValido(f"{c.name} non ha il titolo allegato al tiro.")
        if tid in visti:
            raise TitoloNonValido("Lo stesso titolo è allegato due volte al tiro.")
        visti.add(tid)
        n = RollTitolo(roll_id=tiro.id, titolo_id=tid, mod=int(v.get("mod") or 0), testo=str(v.get("testo") or "").strip()[:200])
        db.add(n)
        out.append(n)
    db.flush()
    return out


def allegati(db: Session, roll_ids: Iterable[int]) -> dict[int, list[dict]]:
    """I titoli allegati a quei tiri: {roll_id: [{titolo_id, nome, mod, testo}]}. Il nome si legge adesso dal catalogo."""
    ids = list(roll_ids)
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for rid, tid, mod, testo, nome in db.execute(
            select(RollTitolo.roll_id, RollTitolo.titolo_id, RollTitolo.mod, RollTitolo.testo, Voce.nome)
            .join(Voce, Voce.id == RollTitolo.titolo_id).where(RollTitolo.roll_id.in_(ids))
            .order_by(RollTitolo.roll_id, RollTitolo.titolo_id)):
        out.setdefault(rid, []).append({"titolo_id": tid, "nome": nome, "mod": mod, "testo": testo})
    return out
