"""I riferimenti tipati e il tempo (D522, D523, D533; temi T3 e T7 della mappa A001; 2026-12-11).

Revisione 0133 (precedente: 0132). I dati si convertono.

**T3, i riferimenti.**
- `legami`: i due capi (`da`, `a`: «pg:3») diventano una colonna per genere con la sua chiave esterna (portatore,
  regno, possedimento, persona scritta a mano), una sola piena per capo. `mappa_disposizioni` indica il PG della mappa
  con `char_id` (vuoto = quella intera del Master) e le posizioni dei nodi stanno nella tabella nuova
  `mappa_posizione`, con i nodi tipati allo stesso modo.
- Le chiavi esterne che mancavano: `rolls`, `roll_requests`, `journal_entries`, `scontri.encounter_id`, `legami`,
  `segreti_legami`, `mappa_persone`, `mappa_disposizioni`.
- `abilita_dato.derivata` e `modificatore.derivata` (una chiave) diventano `derivata_id`.

**T7, il tempo.**
- Ogni momento vero (`…_at`, `at`) è una data (`DATETIME`, UTC), non più un testo: vuota se non si sa.
- La sessione di una riga è `sessione_id` verso `sessione_tavolo`, non più il numero.
- Ogni registro dice quando nello stesso modo: `sessione_id`, `ora_gioco`, `at`.

**Ciò che non ha più a che cosa puntare** si toglie, o si svuota, come il programma già lo trattava (un legame con un
capo sparito non si vedeva; un tiro di un PG eliminato se ne andava con lui): una riga nel registro lo dice.

Idempotente: una tabella già convertita non si tocca. Tornando indietro i testi, i numeri e le chiavi di prima si
riscrivono; si perdono i legami con un esemplare, che prima non si potevano scrivere.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

from alembic import op
import sqlalchemy as sa


revision = '0133'
down_revision = '0132'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")


def _revisione(nome: str):
    percorso = Path(__file__).resolve().parent / f"{nome}.py"
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{nome[:4]}_da_0133", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


_r0107 = _revisione("0107_blocco3_catalogo")
_segui = _revisione("0132_portatore")._segui  # le righe tolte si portano dietro chi le indica


class _Ricostruita(_r0107._Ricostruita):
    """Il batch che ricostruisce una tabella, con le colonne `tipi` ({nome: (tipo, vuota?, valore di partenza)}) già
    del tipo nuovo: cambiarlo dentro il batch aggiungerebbe un CAST, che di una data scritta tiene solo l'anno."""

    def __init__(self, conn, tabella: str, auto: bool, tipi: dict[str, tuple]):
        super().__init__(conn, tabella, auto)
        self.tipi = tipi

    def __enter__(self):
        self.ultimo = _r0107._ultimo_id(self.conn, self.tabella) if self.auto else None
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.auto else {}))
        for nome, (tipo, vuota, partenza) in self.tipi.items():
            c = prima.c[nome]
            c.type, c.nullable = tipo, vuota
            c.server_default = sa.DefaultClause(partenza) if partenza is not None else None
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()


# ---------------------------------------------------------------- che cosa cambia, tabella per tabella

# com'era un momento scritto come testo: "" di partenza; sempre scritto dal programma; facoltativo; obbligatorio
VUOTA, PY, NULLA, OBBLIGO = "vuota", "py", "nulla", "obbligo"


class Chiave(NamedTuple):
    """Una chiave esterna che mancava."""
    colonna: str
    verso: str
    ondelete: str | None = None
    indice: bool = False  # l'indice nasce qui


class Tabella(NamedTuple):
    date: dict = {}                      # {colonna: com'era}, con i nomi di prima
    auto: bool = True                    # AUTOINCREMENT
    sessione: str | None = None          # la colonna del numero di sessione ("" = non c'era); None = non c'entra
    prima_sessione: int | None = None    # il numero obbligatorio di prima, se vuoto
    sessione_con: str = "SET NULL"       # l'ON DELETE di `sessione_id`; "" = nessuno, e nessun indice
    aggiunte: tuple[str, ...] = ()       # colonne intere nuove
    rinomina: dict = {}                  # {prima: adesso}
    vuote: dict = {}                     # colonne che ora possono essere vuote → il valore tornando indietro
    di_partenza: dict = {}               # di queste, il valore di partenza di prima
    fk: tuple[Chiave, ...] = ()
    vincoli: dict = {}                   # {nome: (il CHECK di prima, il CHECK di adesso)}
    derivata: bool = False               # `derivata` → `derivata_id`
    estremi: bool = False                # i capi di un legame
    disposizioni: bool = False           # le disposizioni della mappa


def _finestra(colonna: str, e: str = "") -> str:
    return ("(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL "
            f"AND a_ora >= da_ora AND {colonna} IS NULL AND sessione_ultima = 0) "
            "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL "
            f"AND prima_s >= 0 AND dopo_s >= 0 AND {colonna} IS NULL AND sessione_ultima = 0) "
            "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NULL AND dopo_s IS NULL "
            f"AND (({colonna} IS NOT NULL{e} AND sessione_ultima = 0) "
            f"OR ({colonna} IS NULL AND sessione_ultima = 1)))")


_UN_DATO = ("(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) "
            "+ (statistica_id IS NOT NULL) + (derivata IS NOT NULL) + (status_id IS NOT NULL) "
            "+ (abilita_indicata_id IS NOT NULL) + (campo_visione IS NOT NULL) = 1")
_BERSAGLIO = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata IS NULL AND parametro IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND derivata IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL "
    "AND parametro IN ('fattore', 'divisore') "
    "AND risorsa_id IS NULL AND derivata IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'tempo_lancio' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'rigenerazione' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")

TABELLE: dict[str, Tabella] = {
    "users": Tabella({"created_at": VUOTA, "last_login_at": VUOTA}, auto=False),
    "admin_log": Tabella({"at": PY}, auto=False),
    "invito": Tabella({"creato_at": VUOTA, "scade_at": OBBLIGO, "usato_at": NULLA, "ritirato_at": NULLA}),
    "rientro": Tabella({"creato_at": VUOTA, "scade_at": OBBLIGO, "usato_at": NULLA, "ritirato_at": NULLA}),
    "forge_entries": Tabella({"created_at": PY}, auto=False, sessione="session", prima_sessione=1),
    "scontri": Tabella(
        {"created_at": PY, "closed_at": NULLA}, auto=False, sessione="sessione",
        fk=(Chiave("encounter_id", "forge_entries", "SET NULL", indice=True),)),
    "rolls": Tabella(
        {"created_at": PY}, auto=False, sessione="", rinomina={"created_at": "at"}, vuote={"author_id": 0},
        fk=(Chiave("char_id", "characters", "CASCADE"), Chiave("author_id", "users"),
        Chiave("request_id", "roll_requests", "SET NULL"))),
    "roll_requests": Tabella(
        {"created_at": PY}, auto=False, fk=(Chiave("char_id", "characters", "CASCADE"),
        Chiave("roll_id", "rolls", "SET NULL"))),
    "journal_entries": Tabella(
        {"created_at": PY, "updated_at": PY}, auto=False, sessione="session", prima_sessione=1,
        rinomina={"created_at": "at"}, vuote={"author_id": 0},
        fk=(Chiave("author_id", "users"), Chiave("char_id", "characters", "SET NULL"))),
    "tickets": Tabella(
        {"created_at": PY, "updated_at": PY, "closed_at": NULLA, "archived_at": NULLA, "deciso_at": NULLA},
        auto=False),
    "legami": Tabella({"created_at": PY, "updated_at": PY}, auto=False, estremi=True, vuote={"autore_id": 0},
        fk=(Chiave("char_id", "characters", "CASCADE"), Chiave("autore_id", "users", "SET NULL"))),
    "segreti_legami": Tabella(
        {"created_at": PY, "updated_at": PY}, auto=False, fk=(Chiave("legame_id", "legami", "CASCADE"),)),
    "mappa_disposizioni": Tabella(
        {"updated_at": PY}, auto=False, disposizioni=True, fk=(Chiave("user_id", "users", "CASCADE"),
        Chiave("char_id", "characters", "CASCADE", indice=True))),
    "mappa_persone": Tabella(
        {"created_at": PY}, auto=False, fk=(Chiave("char_id", "characters", "CASCADE"),
        Chiave("npc_id", "npcs", "SET NULL", indice=True))),
    "voce": Tabella({"created_at": PY, "updated_at": PY}),
    "creatura_istanza": Tabella({"created_at": VUOTA}),
    "status_istanza": Tabella({"applicata_at": VUOTA}),
    "png_alias": Tabella({"created_at": VUOTA}),
    "oggetto_istanza": Tabella({"created_at": VUOTA}),
    "pg_abilita": Tabella({"acquisita_at": VUOTA}),
    "uso_abilita": Tabella({"at": VUOTA}, sessione="sessione"),
    "slot_grimorio": Tabella({"scritto_at": VUOTA}),
    "incantesimo_visto": Tabella({"at": VUOTA}),
    "consegna": Tabella({"ultima_at": VUOTA}),
    "insight": Tabella({"creato_at": VUOTA}),
    "regola_cambio": Tabella({"at": PY}, sessione="sessione", prima_sessione=0, vuote={"ora_gioco": 0}),
    "pg_titolo": Tabella({"acquisito_at": VUOTA}),
    "pg_talento": Tabella({"acquisito_at": VUOTA}),
    "devozione": Tabella({"acquisito_at": VUOTA}),
    "pg_classe": Tabella({"acquisita_at": VUOTA}),
    "dono_statistica": Tabella({"at": VUOTA}),
    "missione": Tabella({"creata_at": VUOTA}),
    "missione_partecipazione": Tabella({"aperta_at": VUOTA, "chiusa_at": NULLA}),
    "missione_obiettivo": Tabella({"rivelato_at": NULLA, "spuntato_at": NULLA, "creato_at": VUOTA}),
    "missione_finale": Tabella({"rivelato_at": NULLA, "scaduto_at": NULLA, "raggiunto_at": NULLA}),
    "missione_offerta": Tabella({"creata_at": VUOTA, "decisa_at": NULLA}),
    "missione_offerta_png": Tabella({"creata_at": VUOTA, "decisa_at": NULLA}),
    "missione_report": Tabella(
        {"creato_at": VUOTA}, sessione="", rinomina={"creato_at": "at", "ora": "ora_gioco"}, vuote={"ora": 0},
        di_partenza={"ora": "0"}),
    "possedimento": Tabella({"creato_at": VUOTA}),
    "appartenenza": Tabella({"entrato_at": VUOTA}),
    "reputazione_evento": Tabella(
        {"creato_at": VUOTA}, sessione="", rinomina={"creato_at": "at", "ora": "ora_gioco"}, vuote={"ora": 0},
        di_partenza={"ora": "0"}),
    "regno_evento": Tabella(
        {"creato_at": VUOTA}, sessione="", rinomina={"creato_at": "at", "ora": "ora_gioco"}, vuote={"ora": 0}),
    "visione": Tabella({"at": VUOTA}),
    "porzione": Tabella(
        {"creato_at": VUOTA}, sessione="sessione_numero", sessione_con="",
        vincoli={"finestra": (_finestra("sessione_numero", " AND sessione_numero >= 1"), _finestra("sessione_id"))}),
    "contatto_tempo": Tabella({"at": VUOTA, "decisa_at": NULLA}, sessione="sessione", aggiunte=("ora_gioco",)),
    "ricompensa": Tabella({"at": VUOTA}, sessione="sessione"),
    "routine": Tabella({"creato_at": VUOTA}),
    "novita_vista": Tabella({"at": VUOTA}, auto=False),
    "novita": Tabella({"at": VUOTA}, sessione=""),
    "roll_rettifica": Tabella({"at": VUOTA}, sessione="", aggiunte=("ora_gioco",)),
    "offerta": Tabella({"creata_at": VUOTA, "decisa_at": NULLA}),
    "abilita_dato": Tabella(
        {}, derivata=True, vincoli={"un_dato": (_UN_DATO, _UN_DATO.replace("derivata", "derivata_id"))}),
    "modificatore": Tabella(
        {}, derivata=True, vincoli={"bersaglio": (_BERSAGLIO, _BERSAGLIO.replace("derivata IS", "derivata_id IS"))}),
}


# i capi di un legame e i nodi di una mappa: colonna → tabella e colonna che indica
ESTREMI = {"portatore_id": ("portatore", "id"), "regno_id": ("regno", "voce_id"),
           "possedimento_id": ("possedimento", "id"), "persona_id": ("mappa_persone", "id")}
PORTATORI = {"pg": "characters", "png": "npcs"}  # genere della chiave → tabella
GENERI = {"org": "regno_id", "pos": "possedimento_id", "per": "persona_id"}  # genere → colonna
CAPI = ("da_", "a_")

md = sa.MetaData()
sessione_tavolo = sa.Table("sessione_tavolo", md, sa.Column("id", sa.Integer, primary_key=True),
                           sa.Column("numero", sa.Integer), sa.Column("presenza_dichiarata", sa.Boolean))
derivata = sa.Table("derivata", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> dict[str, dict]:
    return {c["name"]: c for c in sa.inspect(conn).get_columns(tabella)}


def _leggera(tabella: str, *colonne):
    return sa.table(tabella, *(c if isinstance(c, sa.ColumnClause) else sa.column(c) for c in colonne))


def _dice(testo: str, *args) -> None:
    log.warning("Revisione 0133: " + testo, *args)


def _uno(prefisso: str) -> str:
    return " + ".join(f"({prefisso}{c} IS NOT NULL)" for c in ESTREMI) + " = 1"


# ---------------------------------------------------------------- le date

def _data(v) -> datetime | None:
    """Il momento di un testo (UTC, senza fuso); None se è vuoto o non si legge."""
    try:
        d = datetime.fromisoformat(str(v).rstrip("~"))  # «~»: il segno di «cambiato nello stesso secondo» (D497)
    except ValueError:
        return None
    return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo is not None else d


def _in_date(conn, nome: str, date: dict[str, str]) -> None:
    """I testi ISO diventano date, scritte come le scrive SQLAlchemy."""
    for colonna, com_era in date.items():
        testi = _leggera(nome, sa.column(colonna, sa.String))
        c = testi.c[colonna]
        for v in list(conn.scalars(sa.select(c).where(c.is_not(None)).distinct())):
            d = _data(v)
            if d is None and v:
                n = conn.scalar(sa.select(sa.func.count()).select_from(testi).where(c == v))
                _dice("%s.%s: «%s» non è un momento (%d righe): resta vuoto.", nome, colonna, v, n)
            if d is None and com_era == OBBLIGO:
                d = datetime(1970, 1, 1)
            conn.execute(sa.update(testi).where(c == v).values(
                {colonna: d.isoformat(sep=" ", timespec="microseconds") if d is not None else None}))


def _in_testi(conn, nome: str, date: dict[str, str]) -> None:
    """Le date tornano testi ISO; una data vuota torna il testo vuoto, dove la colonna lo voleva."""
    for colonna, com_era in date.items():
        testi = _leggera(nome, sa.column(colonna, sa.String))
        c = testi.c[colonna]
        for v in list(conn.scalars(sa.select(c).where(c.is_not(None)).distinct())):
            d = datetime.fromisoformat(v).replace(tzinfo=timezone.utc)
            conn.execute(sa.update(testi).where(c == v).values(
                {colonna: d.isoformat(timespec="microseconds" if d.microsecond else "seconds")}))
        if com_era != NULLA:
            conn.execute(sa.update(testi).where(c.is_(None)).values({colonna: ""}))


# ---------------------------------------------------------------- i capi di un legame

def _lettore(conn):
    """Da «pg:3» a ({colonna: id}); None se non si legge o ciò che indica non c'è più."""
    chi: dict[str, dict[int, int]] = {}
    for genere, tabella in PORTATORI.items():
        t = _leggera(tabella, "id", "portatore_id")
        chi[genere] = dict(conn.execute(sa.select(t.c.id, t.c.portatore_id)).all())
    for genere, colonna in GENERI.items():
        tabella, pk = ESTREMI[colonna]
        t = _leggera(tabella, pk)
        chi[genere] = {i: i for i in conn.scalars(sa.select(t.c[pk]))}

    def leggi(chiave: str) -> dict[str, int] | None:
        genere, _, numero = str(chiave or "").partition(":")
        ident = chi.get(genere, {}).get(int(numero)) if numero.isascii() and numero.isdigit() else None
        return {GENERI.get(genere, "portatore_id"): ident} if ident is not None else None
    return leggi


def _scrittore(conn):
    """Il contrario; None per un esemplare, che prima non si poteva scrivere."""
    portatori: dict[int, str] = {}
    for genere, tabella in PORTATORI.items():
        t = _leggera(tabella, "id", "portatore_id")
        portatori.update({p: f"{genere}:{i}" for i, p in conn.execute(sa.select(t.c.id, t.c.portatore_id))})

    def scrivi(prefisso: str, riga) -> str | None:
        if riga[f"{prefisso}portatore_id"] is not None:
            return portatori.get(riga[f"{prefisso}portatore_id"])
        return next((f"{g}:{riga[prefisso + c]}" for g, c in GENERI.items() if riga[prefisso + c] is not None), None)
    return scrivi


def _togli(conn, nome: str, ids: set[int], perche: str) -> None:
    if not ids:
        return
    tab = _leggera(nome, "id")
    conn.execute(sa.delete(tab).where(tab.c.id.in_(ids)))
    _segui(conn, {nome: ids})
    _dice("%d righe di «%s» tolte: %s.", len(ids), nome, perche)


def _capi_avanti(conn) -> None:
    for p in CAPI:
        for c in ESTREMI:
            op.add_column("legami", sa.Column(p + c, sa.Integer(), nullable=True))
    leggi, via = _lettore(conn), set()
    tab = _leggera("legami", "id", "da", "a", *(p + c for p in CAPI for c in ESTREMI))
    for i, da, a in conn.execute(sa.select(tab.c.id, tab.c.da, tab.c.a)).all():
        capi = [leggi(da), leggi(a)]
        if None in capi:
            via.add(i)
            continue
        conn.execute(sa.update(tab).where(tab.c.id == i).values(
            {p + c: v for p, capo in zip(CAPI, capi) for c, v in capo.items()}))
    _togli(conn, "legami", via, "un capo non c'è più")


def _capi_indietro(conn) -> None:
    for p in CAPI:
        op.add_column("legami", sa.Column(p[:-1], sa.String(length=30), nullable=True))
    scrivi, via = _scrittore(conn), set()
    tab = _leggera("legami", "id", "da", "a", *(p + c for p in CAPI for c in ESTREMI))
    for r in conn.execute(sa.select(tab)).mappings().all():
        capi = {p[:-1]: scrivi(p, r) for p in CAPI}
        if None in capi.values():
            via.add(r["id"])
        else:
            conn.execute(sa.update(tab).where(tab.c.id == r["id"]).values(capi))
    _togli(conn, "legami", via, "un capo è un esemplare, che lo schema di prima non sa scrivere")


def _crea_posizioni() -> None:
    op.create_table(
        "mappa_posizione", sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("disposizione_id", sa.Integer(), nullable=False),
        *(sa.Column(c, sa.Integer(), nullable=True) for c in ESTREMI),
        sa.Column("x", sa.Float(), nullable=False), sa.Column("y", sa.Float(), nullable=False),
        sa.CheckConstraint(_uno(""), name=op.f("ck_mappa_posizione_nodo")),
        sa.ForeignKeyConstraint(["disposizione_id"], ["mappa_disposizioni.id"], ondelete="CASCADE",
                                name=op.f("fk_mappa_posizione_disposizione_id_mappa_disposizioni")),
        *(sa.ForeignKeyConstraint([c], [f"{t}.{pk}"], ondelete="CASCADE", name=op.f(f"fk_mappa_posizione_{c}_{t}"))
          for c, (t, pk) in ESTREMI.items()),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mappa_posizione")))
    for c in ("disposizione_id", *ESTREMI):
        op.create_index(op.f(f"ix_mappa_posizione_{c}"), "mappa_posizione", [c], unique=False)


def _disposizioni_avanti(conn) -> None:
    op.add_column("mappa_disposizioni", sa.Column("char_id", sa.Integer(), nullable=True))
    if "mappa_posizione" not in _tabelle(conn):
        _crea_posizioni()
    posizione = _leggera("mappa_posizione", "disposizione_id", "x", "y", *ESTREMI)
    tab = _leggera("mappa_disposizioni", "id", "user_id", "char_id", "chiave", "updated_at", sa.column("pos", sa.JSON))
    leggi, viste, via, persi = _lettore(conn), set(), set(), 0
    for r in conn.execute(sa.select(tab).order_by(tab.c.updated_at.desc(), tab.c.id.desc())).mappings().all():
        genere, _, numero = str(r["chiave"]).partition(":")
        pg = int(numero) if genere in ("come", "pg") and numero.isdigit() else None
        if (pg is None and genere != "master") or (r["user_id"], pg) in viste:
            via.add(r["id"])  # una vista che non si legge, o la stessa mappa ridisposta prima
            continue
        viste.add((r["user_id"], pg))
        conn.execute(sa.update(tab).where(tab.c.id == r["id"]).values(char_id=pg))
        for chiave, p in (r["pos"] or {}).items():
            nodo = leggi(chiave)
            if nodo is None or not isinstance(p, dict) or p.get("x") is None or p.get("y") is None:
                persi += 1
                continue
            conn.execute(sa.insert(posizione).values(disposizione_id=r["id"], x=float(p["x"]), y=float(p["y"]), **nodo))
    _togli(conn, "mappa_disposizioni", via, "la stessa mappa ridisposta due volte, o una vista sconosciuta")
    if persi:
        _dice("%d posizioni della mappa tolte: il nodo non c'è più.", persi)


def _disposizioni_indietro(conn) -> None:
    op.add_column("mappa_disposizioni", sa.Column("chiave", sa.String(length=40), nullable=True))
    op.add_column("mappa_disposizioni", sa.Column("pos", sa.JSON(), nullable=True))
    utenti = _leggera("users", "id", "role")
    master = set(conn.scalars(sa.select(utenti.c.id).where(utenti.c.role == "master")))
    scrivi = _scrittore(conn)
    pos: dict[int, dict] = {}
    posizione = _leggera("mappa_posizione", "disposizione_id", "x", "y", *ESTREMI)
    for r in conn.execute(sa.select(posizione)).mappings():
        chiave = scrivi("", r)
        if chiave is not None:
            pos.setdefault(r["disposizione_id"], {})[chiave] = {"x": r["x"], "y": r["y"]}
    tab = _leggera("mappa_disposizioni", "id", "user_id", "char_id", "chiave", sa.column("pos", sa.JSON))
    for r in conn.execute(sa.select(tab.c.id, tab.c.user_id, tab.c.char_id)).all():
        chiave = "master" if r.char_id is None else f"{'come' if r.user_id in master else 'pg'}:{r.char_id}"
        conn.execute(sa.update(tab).where(tab.c.id == r.id).values(chiave=chiave, pos=pos.get(r.id, {})))


# ---------------------------------------------------------------- avanti

def _sessioni(conn) -> None:
    """Ogni numero di sessione scritto da qualche parte ha la sua riga in `sessione_tavolo`."""
    usati: set[int] = set()
    for nome, t in TABELLE.items():
        if t.sessione and t.sessione in _colonne(conn, nome):
            c = _leggera(nome, t.sessione).c[t.sessione]
            usati.update(n for n in conn.scalars(sa.select(c).where(c > 0).distinct()))
    nuovi = sorted(usati - set(conn.scalars(sa.select(sessione_tavolo.c.numero))))
    for n in nuovi:
        conn.execute(sa.insert(sessione_tavolo).values(numero=n, presenza_dichiarata=False))
    if nuovi:
        _dice("sessioni che mancavano in «sessione_tavolo», create senza ora d'inizio: %s.", nuovi)


def _fatta(conn, nome: str, t: Tabella) -> bool:
    colonne = _colonne(conn, nome)
    if not t.date:
        return "derivata_id" in colonne
    prima = next(iter(t.date))
    c = colonne.get(t.rinomina.get(prima, prima))
    return c is not None and isinstance(c["type"], sa.DateTime)


def _avanti(conn, nome: str, t: Tabella) -> None:
    if t.sessione is not None:
        op.add_column(nome, sa.Column("sessione_id", sa.Integer(), nullable=True))
        if t.sessione:
            tab = _leggera(nome, "sessione_id", t.sessione)
            conn.execute(sa.update(tab).values(sessione_id=sa.select(sessione_tavolo.c.id).where(
                sessione_tavolo.c.numero == tab.c[t.sessione]).scalar_subquery()))
    for c in t.aggiunte:
        op.add_column(nome, sa.Column(c, sa.Integer(), nullable=True))
    if t.derivata:
        op.add_column(nome, sa.Column("derivata_id", sa.Integer(), nullable=True))
        tab = _leggera(nome, "id", "derivata", "derivata_id")
        conn.execute(sa.update(tab).values(derivata_id=sa.select(derivata.c.id).where(
            derivata.c.chiave == tab.c.derivata).scalar_subquery()))
        _togli(conn, nome, set(conn.scalars(sa.select(tab.c.id).where(tab.c.derivata.is_not(None),
                                                                     tab.c.derivata_id.is_(None)))),
               "la derivata che indicano non c'è")
    if t.estremi:
        _capi_avanti(conn)
    if t.disposizioni:
        _disposizioni_avanti(conn)
    indici = {i["name"] for i in sa.inspect(conn).get_indexes(nome)}
    with _Ricostruita(conn, nome, t.auto, {c: (sa.DateTime(), k != OBBLIGO, None) for c, k in t.date.items()}) as b:
        for c in t.vuote:
            if c not in t.rinomina:
                b.alter_column(c, existing_type=sa.Integer(), nullable=True, server_default=None)
        for prima, adesso in t.rinomina.items():
            if prima in t.vuote:
                b.alter_column(prima, existing_type=sa.Integer(), new_column_name=adesso, nullable=True,
                               server_default=None)
            else:
                b.alter_column(prima, new_column_name=adesso)
        for chi, (vecchio, nuovo) in t.vincoli.items():
            b.drop_constraint(b.f(f"ck_{nome}_{chi}"), type_="check")
            b.create_check_constraint(b.f(f"ck_{nome}_{chi}"), nuovo)
        if t.sessione is not None:
            if f"ix_{nome}_{t.sessione}" in indici:
                b.drop_index(b.f(f"ix_{nome}_{t.sessione}"))
            if t.sessione:
                b.drop_column(t.sessione)
            b.create_foreign_key(b.f(f"fk_{nome}_sessione_id_sessione_tavolo"), "sessione_tavolo", ["sessione_id"],
                                 ["id"], ondelete=t.sessione_con or None)
            if t.sessione_con:
                b.create_index(b.f(f"ix_{nome}_sessione_id"), ["sessione_id"], unique=False)
        if t.derivata:
            b.drop_column("derivata")
            b.create_foreign_key(b.f(f"fk_{nome}_derivata_id_derivata"), "derivata", ["derivata_id"], ["id"])
        if t.estremi:
            for p in CAPI:
                b.drop_column(p[:-1])
                b.create_check_constraint(b.f(f"ck_{nome}_{p[:-1]}"), _uno(p))
                for c, (verso, pk) in ESTREMI.items():
                    b.create_foreign_key(b.f(f"fk_{nome}_{p}{c}_{verso}"), verso, [p + c], [pk], ondelete="CASCADE")
                    b.create_index(b.f(f"ix_{nome}_{p}{c}"), [p + c], unique=False)
        if t.disposizioni:
            b.drop_column("chiave")
            b.drop_column("pos")
        for k in t.fk:
            b.create_foreign_key(b.f(f"fk_{nome}_{k.colonna}_{k.verso}"), k.verso, [k.colonna], ["id"],
                                 ondelete=k.ondelete)
            if k.indice:
                b.create_index(b.f(f"ix_{nome}_{k.colonna}"), [k.colonna], unique=False)
    _in_date(conn, nome, {t.rinomina.get(c, c): k for c, k in t.date.items()})


def _orfane(conn, nome: str, k: Chiave) -> None:
    """Le righe che indicano ciò che non c'è più: si tolgono (CASCADE) o perdono il riferimento."""
    verso = _leggera(k.verso, "id")
    tab = _leggera(nome, "id", k.colonna)
    ids = set(conn.scalars(sa.select(tab.c.id).where(
        tab.c[k.colonna].is_not(None), tab.c[k.colonna].not_in(sa.select(verso.c.id)))))
    if k.ondelete == "CASCADE":
        _togli(conn, nome, ids, f"ciò che indicano in «{k.colonna}» non c'è più")
    elif ids:
        conn.execute(sa.update(tab).where(tab.c.id.in_(ids)).values({k.colonna: None}))
        _dice("%d righe di «%s»: «%s» svuotato, ciò che indicava non c'è più.", len(ids), nome, k.colonna)


def upgrade() -> None:
    conn = op.get_bind()
    esistono = _tabelle(conn)
    if "characters" not in esistono:
        return
    _sessioni(conn)
    fatte = []
    for nome, t in TABELLE.items():
        if nome in esistono and not _fatta(conn, nome, t):
            _avanti(conn, nome, t)
            fatte.append((nome, t))
    for nome, t in fatte:
        for k in t.fk:
            _orfane(conn, nome, k)


# ---------------------------------------------------------------- indietro

def _indietro(conn, nome: str, t: Tabella) -> None:
    _in_testi(conn, nome, {t.rinomina.get(c, c): k for c, k in t.date.items()})
    obbligati: dict[str, sa.types.TypeEngine] = {}
    if t.sessione:
        op.add_column(nome, sa.Column(t.sessione, sa.Integer(), nullable=True))
        tab = _leggera(nome, "sessione_id", t.sessione)
        numero = sa.select(sessione_tavolo.c.numero).where(sessione_tavolo.c.id == tab.c.sessione_id).scalar_subquery()
        conn.execute(sa.update(tab).values({t.sessione: sa.func.coalesce(numero, t.prima_sessione)
                                            if t.prima_sessione is not None else numero}))
        if t.prima_sessione is not None:
            obbligati[t.sessione] = sa.Integer()
    if t.derivata:
        op.add_column(nome, sa.Column("derivata", sa.String(length=40), nullable=True))
        tab = _leggera(nome, "derivata", "derivata_id")
        conn.execute(sa.update(tab).values(derivata=sa.select(derivata.c.chiave).where(
            derivata.c.id == tab.c.derivata_id).scalar_subquery()))
    if t.estremi:
        _capi_indietro(conn)
        obbligati.update({p[:-1]: sa.String(length=30) for p in CAPI})
    if t.disposizioni:
        _disposizioni_indietro(conn)
        obbligati.update({"chiave": sa.String(length=40), "pos": sa.JSON()})
    for c, valore in t.vuote.items():
        adesso = t.rinomina.get(c, c)
        tab = _leggera(nome, adesso)
        conn.execute(sa.update(tab).where(tab.c[adesso].is_(None)).values({adesso: valore}))
    testi = {t.rinomina.get(c, c): (sa.String(length=40), k == NULLA, "" if k == VUOTA else None)
             for c, k in t.date.items()}
    with _Ricostruita(conn, nome, t.auto, testi) as b:
        for k in t.fk:
            if k.indice:
                b.drop_index(b.f(f"ix_{nome}_{k.colonna}"))
            b.drop_constraint(b.f(f"fk_{nome}_{k.colonna}_{k.verso}"), type_="foreignkey")
        for chi, (vecchio, nuovo) in t.vincoli.items():
            b.drop_constraint(b.f(f"ck_{nome}_{chi}"), type_="check")
            b.create_check_constraint(b.f(f"ck_{nome}_{chi}"), vecchio)
        if t.sessione is not None:
            if t.sessione_con:
                b.drop_index(b.f(f"ix_{nome}_sessione_id"))
            b.drop_constraint(b.f(f"fk_{nome}_sessione_id_sessione_tavolo"), type_="foreignkey")
            b.drop_column("sessione_id")
            if nome == "ricompensa":
                b.create_index(b.f("ix_ricompensa_sessione"), ["sessione"], unique=False)
        if t.derivata:
            b.drop_constraint(b.f(f"fk_{nome}_derivata_id_derivata"), type_="foreignkey")
            b.drop_column("derivata_id")
        if t.estremi:
            for p in CAPI:
                b.drop_constraint(b.f(f"ck_{nome}_{p[:-1]}"), type_="check")
                for c, (verso, _pk) in ESTREMI.items():
                    b.drop_index(b.f(f"ix_{nome}_{p}{c}"))
                    b.drop_constraint(b.f(f"fk_{nome}_{p}{c}_{verso}"), type_="foreignkey")
                    b.drop_column(p + c)
        if t.disposizioni:
            b.drop_column("char_id")
        for c in t.aggiunte:
            b.drop_column(c)
        for c, tipo in obbligati.items():
            b.alter_column(c, existing_type=tipo, nullable=False)
        for c in t.vuote:
            altro = {"new_column_name": c} if c in t.rinomina else {}
            b.alter_column(t.rinomina.get(c, c), existing_type=sa.Integer(), nullable=False,
                           server_default=t.di_partenza.get(c), **altro)
        for prima, adesso in t.rinomina.items():
            if prima not in t.vuote:
                b.alter_column(adesso, new_column_name=prima)


def downgrade() -> None:
    conn = op.get_bind()
    esistono = _tabelle(conn)
    for nome, t in TABELLE.items():
        if nome in esistono and _fatta(conn, nome, t):
            _indietro(conn, nome, t)
    if "mappa_posizione" in esistono:
        op.drop_table("mappa_posizione")
