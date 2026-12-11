"""Un concetto, un posto: rarità e slot nel catalogo, doppioni e doppi modelli (D523, D526, D534; mappa A001, temi T5 e
T6 e «Difetti di design per eccezioni»; 2026-12-11).

Revisione 0134 (precedente: 0133).
- **Le rarità sono voci** (`voce.tipo` = `rarita`): `rarita.id` e `rarita.nome` lasciano il posto a `rarita.voce_id`;
  ogni colonna `rarita_id` indica la voce. **Gli slot sono voci** (`slot`): `oggetto_slot.slot` (una parola di un
  elenco chiuso) diventa `oggetto_slot.slot_id`. Su un DB senza utenti le scrive il seed, con gli id del file.
- **D526**: potenza, sfera, categoria, livello di lancio e «vale usando» valgono per ogni sottotipo di abilità (via i
  CHECK per sottotipo); `statistica.di_sistema`, `risorsa.di_sistema` e `creatura.cavalcabile` diventano flag della
  voce; un avviso di combinazione lega una o due voci qualsiasi.
- **T5, un fatto in un posto solo**: via `dio.dominio` (il nome è della voce del dominio) e, dall'insight, il portatore
  e l'abilità (sono dell'istanza); il ruolo e il luogo di un PNG restano nelle colonne e non nella scheda; il
  riepilogo di una voce della Forgia che sta nel catalogo non si salva.
- **T6, un modello per concetto**: via la tabella di nomi `scala_del_favore` (è la reputazione verso gli dei).
- **D536**: la fiducia, «cosa sa» e i debiti di un PNG diventano righe delle sue note (`npcs.note`).

Idempotente: ogni passo solo se serve. I dati si convertono; tornando indietro ciò che lo schema di prima non sa
scrivere si toglie, con un avviso nel registro.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0134'
down_revision = '0133'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0134", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R70 = _revisione("0070_organizzazioni.py")
R107 = _revisione("0107_blocco3_catalogo.py")
_Ricostruita, _tabelle, _colonne, norm = R107._Ricostruita, R107._tabelle, R107._colonne, R107.norm

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _leggera(tabella: str, *colonne: str):
    return sa.table(tabella, *(sa.column(c) for c in dict.fromkeys(colonne)))


def _conta(conn, tabella: str) -> int:
    return conn.scalar(sa.select(sa.func.count()).select_from(sa.table(tabella))) or 0


def _usato(conn) -> bool:
    """Un DB che qualcuno usa già: su uno nuovo il catalogo lo scrive il seed, dal file (D529)."""
    return _conta(conn, "users") > 0


def _voce(conn, tipo: str, nome: str) -> int:
    """Una voce nuova e definita; se il nome è già di un'altra dello stesso tipo, con un numero in coda."""
    prova, n = nome, 2
    while conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.nome_norm == norm(prova))) is not None:
        prova, n = f"{nome} ({n})", n + 1
    ora = _ora()
    return conn.execute(sa.insert(voce).values(tipo=tipo, sottotipo="", nome=prova, nome_norm=norm(prova),
                                               stato="definita", created_at=ora, updated_at=ora, version=1)
                        ).inserted_primary_key[0]


def _ammetti(conn, *tipi: str) -> None:
    ora = R70._tipi_voce_ora(conn)
    if ora and any(t not in ora for t in tipi):
        R67._tipi_voce(conn, ora + [t for t in tipi if t not in ora])


def _vieta(conn, *tipi: str) -> None:
    ora = R70._tipi_voce_ora(conn)
    if any(t in ora for t in tipi):
        R67._tipi_voce(conn, [t for t in ora if t not in tipi])


# le tabelle in cui una riga senza la sua voce non ha senso, anche se la colonna può essere vuota
_SENZA_VOCE_VIA = ("concessione", "missione_allegato", "preset_pezzo", "visione")


def _togli_voci(conn, tipo: str) -> None:
    """Tornando indietro: le voci di quel tipo se ne vanno con ciò che le indica."""
    ids = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == tipo)))
    if not ids:
        return
    insp = sa.inspect(conn)
    for nome in insp.get_table_names():
        vuote = {c["name"]: c["nullable"] for c in insp.get_columns(nome)}
        for f in insp.get_foreign_keys(nome):
            if f["referred_table"] != "voce" or len(f["constrained_columns"]) != 1:
                continue
            col = f["constrained_columns"][0]
            t = _leggera(nome, col)
            if vuote[col] and nome not in _SENZA_VOCE_VIA:
                conn.execute(sa.update(t).where(t.c[col].in_(ids)).values({col: None}))
            else:
                conn.execute(sa.delete(t).where(t.c[col].in_(ids)))
    conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))


# ================================================================ le rarità e gli slot come voci

CON_RARITA = R107.CON_RARITA  # {tabella: (obbligatoria, AUTOINCREMENT)}
_NUMERI = ("arma_base_min", "arma_base_max", "molt_creatura", "fino_al_livello", "valore_oggetto")


def _colonne_rarita() -> list:
    return [sa.Column("chiave", sa.String(length=20), nullable=False),
            sa.Column("ordine", sa.Integer(), nullable=False),
            sa.Column("arma_base_min", sa.Float(), server_default="0", nullable=False),
            sa.Column("arma_base_max", sa.Float(), nullable=True),
            sa.Column("molt_creatura", sa.Float(), server_default="1", nullable=False),
            sa.Column("fino_al_livello", sa.Integer(), nullable=True),
            sa.Column("valore_oggetto", sa.Float(), nullable=True),
            sa.CheckConstraint("ordine >= 1", name=op.f("ck_rarita_ordine")),
            sa.CheckConstraint("arma_base_min >= 0", name=op.f("ck_rarita_arma_base_min")),
            sa.CheckConstraint("arma_base_max IS NULL OR arma_base_max >= arma_base_min",
                               name=op.f("ck_rarita_arma_base_max")),
            sa.CheckConstraint("molt_creatura >= 0", name=op.f("ck_rarita_molt_creatura")),
            sa.CheckConstraint("fino_al_livello IS NULL OR fino_al_livello >= 0",
                               name=op.f("ck_rarita_fino_al_livello")),
            sa.CheckConstraint("valore_oggetto IS NULL OR valore_oggetto >= 0", name=op.f("ck_rarita_valore_oggetto")),
            sa.UniqueConstraint("chiave", name=op.f("uq_rarita_chiave"))]


def _rarita_righe(conn, *colonne: str):
    return _leggera("rarita", "chiave", "ordine", *_NUMERI, *colonne)


def _rimanda(conn, ids: dict[int, int], verso: str, tabelle: set[str]) -> None:
    """Ogni `rarita_id` passa dal vecchio id al nuovo, e la sua chiave esterna punta a `rarita.<verso>`."""
    for tab, (_, auto) in CON_RARITA.items():
        if tab not in tabelle:
            continue
        t = _leggera(tab, "rarita_id")
        if ids:
            conn.execute(sa.update(t).where(t.c.rarita_id.in_(list(ids)))
                         .values(rarita_id=sa.case(ids, value=t.c.rarita_id)))
        with _Ricostruita(conn, tab, autoincrement=auto) as b:
            b.drop_constraint(b.f(f"fk_{tab}_rarita_id_rarita"), type_="foreignkey")
            b.create_foreign_key(b.f(f"fk_{tab}_rarita_id_rarita"), "rarita", ["rarita_id"], [verso])


def _rarita_avanti(conn) -> None:
    t = _tabelle(conn)
    if "rarita" not in t or "voce_id" in _colonne(conn, "rarita"):
        return
    _ammetti(conn, "rarita", "slot")
    vecchia = _rarita_righe(conn, "id", "nome")
    righe = [dict(r) for r in conn.execute(sa.select(vecchia).order_by(vecchia.c.ordine, vecchia.c.id)).mappings()]
    if not _usato(conn):  # un DB nuovo: le scrive il seed, con gli id del file, e riempie chi le indica
        for tab, (obbligatoria, _) in CON_RARITA.items():
            if tab in t and not obbligatoria:
                conn.execute(sa.update(_leggera(tab, "rarita_id")).values(rarita_id=None))
        righe = []
    ids = {r["id"]: _voce(conn, "rarita", r["nome"]) for r in righe}
    op.add_column("rarita", sa.Column("voce_id", sa.Integer(), nullable=True))
    _rimanda(conn, ids, "voce_id", t)
    op.drop_table("rarita")
    op.create_table("rarita", sa.Column("voce_id", sa.Integer(), nullable=False), *_colonne_rarita(),
                    sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_rarita_voce_id_voce")),
                    sa.PrimaryKeyConstraint("voce_id", name=op.f("pk_rarita")))
    if righe:
        conn.execute(sa.insert(_rarita_righe(conn, "voce_id")),
                     [{"voce_id": ids[r["id"]], **{k: r[k] for k in ("chiave", "ordine", *_NUMERI)}} for r in righe])
        log.info("Revisione 0134: %d rarità nel catalogo.", len(righe))


def _rarita_indietro(conn) -> None:
    t = _tabelle(conn)
    if "rarita" not in t or "voce_id" not in _colonne(conn, "rarita"):
        return
    nuova = _rarita_righe(conn, "voce_id")
    righe = [dict(r) for r in conn.execute(sa.select(nuova, voce.c.nome).join(voce, voce.c.id == nuova.c.voce_id)
                                           .order_by(nuova.c.ordine, nuova.c.voce_id)).mappings()]
    ids = {r["voce_id"]: i for i, r in enumerate(righe, 1)}
    op.add_column("rarita", sa.Column("id", sa.Integer(), nullable=True))
    _rimanda(conn, ids, "id", t)
    op.drop_table("rarita")
    op.create_table("rarita", sa.Column("id", sa.Integer(), nullable=False),
                    sa.Column("nome", sa.String(length=60), nullable=False), *_colonne_rarita(),
                    sa.PrimaryKeyConstraint("id", name=op.f("pk_rarita")), sqlite_autoincrement=True)
    if righe:
        conn.execute(sa.insert(_rarita_righe(conn, "id", "nome")),
                     [{"id": ids[r["voce_id"]], "nome": r["nome"][:60],
                       **{k: r[k] for k in ("chiave", "ordine", *_NUMERI)}} for r in righe])
    _togli_voci(conn, "rarita")


# gli slot di partenza: (chiave, nome, lato del manichino). Erano `rules.SLOTS`; due avevano lo stesso nome («Anello»,
# «Ninnolo»), ora distinto: nel catalogo il nome è unico per tipo
SLOT = (("testa", "Testa", "left"), ("collo", "Collo", "left"), ("spalle", "Spalle", "left"),
        ("mantello", "Mantello", "left"), ("torso", "Torso", "left"), ("polsi", "Polsi", "left"),
        ("mani", "Mani", "right"), ("cintura", "Cintura", "right"), ("gambe", "Gambe", "right"),
        ("piedi", "Piedi", "right"), ("anello1", "Anello 1", "right"), ("anello2", "Anello 2", "right"),
        ("ninnolo1", "Ninnolo 1", "bottom"), ("ninnolo2", "Ninnolo 2", "bottom"),
        ("manoPrincipale", "Mano principale", "bottom"), ("manoSecondaria", "Mano secondaria", "bottom"))
slot = sa.table("slot", sa.column("voce_id"), sa.column("chiave"), sa.column("lato"), sa.column("ordine"))


def _crea_oggetto_slot(nome_tabella: str, colonna: sa.Column, *vincoli) -> None:
    op.create_table(nome_tabella, sa.Column("oggetto_id", sa.Integer(), nullable=False),
                    sa.Column("alternativa", sa.Integer(), nullable=False), colonna,
                    sa.CheckConstraint("alternativa >= 1", name=op.f("ck_oggetto_slot_alternativa")), *vincoli,
                    sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"],
                                            name=op.f("fk_oggetto_slot_oggetto_id_oggetto"), ondelete="CASCADE"),
                    sa.PrimaryKeyConstraint("oggetto_id", "alternativa", colonna.name, name=op.f("pk_oggetto_slot")))


def _slot_avanti(conn) -> None:
    t = _tabelle(conn)
    if "oggetto_slot" not in t or "slot_id" in _colonne(conn, "oggetto_slot"):
        return
    _ammetti(conn, "rarita", "slot")
    righe = [tuple(r) for r in conn.execute(sa.select(_leggera("oggetto_slot", "oggetto_id", "alternativa", "slot")))]
    op.create_table("slot", sa.Column("voce_id", sa.Integer(), nullable=False),
                    sa.Column("chiave", sa.String(length=20), nullable=False),
                    sa.Column("lato", sa.String(length=10), server_default="bottom", nullable=False),
                    sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
                    sa.CheckConstraint("lato IN ('left', 'right', 'bottom')", name=op.f("ck_slot_lato")),
                    sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_slot_voce_id_voce")),
                    sa.PrimaryKeyConstraint("voce_id", name=op.f("pk_slot")),
                    sa.UniqueConstraint("chiave", name=op.f("uq_slot_chiave")))
    ids = {}
    if not _usato(conn):  # un DB nuovo: le scrive il seed, con gli slot degli oggetti
        righe = []
    else:
        for i, (chiave, nome, lato) in enumerate(SLOT, 1):
            ids[chiave] = _voce(conn, "slot", nome)
            conn.execute(sa.insert(slot).values(voce_id=ids[chiave], chiave=chiave, lato=lato, ordine=i))
    op.drop_table("oggetto_slot")
    _crea_oggetto_slot("oggetto_slot", sa.Column("slot_id", sa.Integer(), nullable=False),
                       sa.ForeignKeyConstraint(["slot_id"], ["slot.voce_id"],
                                               name=op.f("fk_oggetto_slot_slot_id_slot")))
    if righe:
        conn.execute(sa.insert(_leggera("oggetto_slot", "oggetto_id", "alternativa", "slot_id")),
                     [{"oggetto_id": o, "alternativa": a, "slot_id": ids[s]} for o, a, s in righe])


def _slot_indietro(conn) -> None:
    t = _tabelle(conn)
    if "slot" not in t:
        return
    os_ = _leggera("oggetto_slot", "oggetto_id", "alternativa", "slot_id")
    righe = [tuple(r) for r in conn.execute(sa.select(os_.c.oggetto_id, os_.c.alternativa, slot.c.chiave)
                                            .join(slot, slot.c.voce_id == os_.c.slot_id))]
    di_prima = [k for k, _, _ in SLOT]
    tolte = [r for r in righe if r[2] not in di_prima]
    if tolte:
        log.warning("Revisione 0134, all'indietro: %d righe di «oggetto_slot» con uno slot aggiunto dal Master si "
                    "tolgono.", len(tolte))
    op.drop_table("oggetto_slot")
    op.drop_table("slot")
    _crea_oggetto_slot("oggetto_slot", sa.Column("slot", sa.String(length=20), nullable=False),
                       sa.CheckConstraint("slot IN (" + ", ".join(f"'{k}'" for k in di_prima) + ")",
                                          name=op.f("ck_oggetto_slot_slot")))
    buone = [r for r in righe if r[2] in di_prima]
    if buone:
        conn.execute(sa.insert(_leggera("oggetto_slot", "oggetto_id", "alternativa", "slot")),
                     [{"oggetto_id": o, "alternativa": a, "slot": s} for o, a, s in buone])
    _togli_voci(conn, "slot")


# ================================================================ D526: i campi dell'abilità, i flag, gli avvisi

# i campi dell'abilità valgono per ogni sottotipo: {vincolo: (prima, ora; None = non c'è più)}
CK_ABILITA = {
    "potenza": ("sottotipo = 'miracolo' OR (potenza_a IS NULL AND potenza_b IS NULL AND potenza_c IS NULL)", None),
    "solo_skill": ("sottotipo = 'skill' OR (sfera_id IS NULL AND categoria_id IS NULL AND deriva_da_id IS NULL)",
                   "sottotipo = 'skill' OR deriva_da_id IS NULL"),
    "livello_lancio": ("livello_lancio IS NULL OR (sottotipo = 'incantesimo' AND livello_lancio >= 1)",
                       "livello_lancio IS NULL OR livello_lancio >= 1"),
    "vale_usando": ("vale_usando_id IS NULL OR (sottotipo = 'passiva' AND vale_usando_id <> voce_id)",
                    "vale_usando_id IS NULL OR vale_usando_id <> voce_id"),
}
# il solo sottotipo che aveva quei campi: tornando indietro gli altri li perdono
SOLO_DI = {"miracolo": ("potenza_a", "potenza_b", "potenza_c"), "skill": ("sfera_id", "categoria_id"),
           "incantesimo": ("livello_lancio",), "passiva": ("vale_usando_id",)}


def _vincoli_abilita(conn, ora: bool) -> None:
    with _Ricostruita(conn, "abilita", autoincrement=False) as b:
        for nome, (prima, dopo) in CK_ABILITA.items():
            c_e, voluto = (prima, dopo) if ora else (dopo, prima)
            if c_e:
                b.drop_constraint(b.f(f"ck_abilita_{nome}"), type_="check")
            if voluto:
                b.create_check_constraint(b.f(f"ck_abilita_{nome}"), voluto)


def _abilita_avanti(conn) -> None:
    if "abilita" in _tabelle(conn) and _ha_vincolo(conn, "abilita", "ck_abilita_potenza"):
        _vincoli_abilita(conn, True)


def _abilita_indietro(conn) -> None:
    if "abilita" not in _tabelle(conn) or _ha_vincolo(conn, "abilita", "ck_abilita_potenza"):
        return
    for sottotipo, campi in SOLO_DI.items():
        t = _leggera("abilita", "sottotipo", *campi)
        n = conn.execute(sa.update(t).where(t.c.sottotipo != sottotipo, sa.or_(*(t.c[k].is_not(None) for k in campi)))
                         .values({k: None for k in campi})).rowcount
        if n:
            log.warning("Revisione 0134, all'indietro: %d abilità perdono %s, che prima aveva solo un'abilità di tipo "
                        "%s.", n, ", ".join(campi), sottotipo)
    _vincoli_abilita(conn, False)


def _ha_vincolo(conn, tabella: str, nome: str) -> bool:
    return any(c["name"] == nome for c in sa.inspect(conn).get_check_constraints(tabella))


voce_flag = sa.table("voce_flag", sa.column("voce_id"), sa.column("flag"))
COL_FLAG = (("statistica", "di_sistema"), ("risorsa", "di_sistema"), ("creatura", "cavalcabile"))


def _flag_avanti(conn) -> None:
    """Le colonne «sì o no» diventano flag della voce."""
    for tab, col in COL_FLAG:
        if tab not in _tabelle(conn) or col not in _colonne(conn, tab):
            continue
        t = _leggera(tab, "voce_id", col)
        gia = set(conn.scalars(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == col)))
        nuovi = [i for i in conn.scalars(sa.select(t.c.voce_id).where(t.c[col].is_(sa.true()))) if i not in gia]
        if nuovi:
            conn.execute(sa.insert(voce_flag), [{"voce_id": i, "flag": col} for i in nuovi])
        op.drop_column(tab, col)


def _flag_indietro(conn) -> None:
    for tab, col in COL_FLAG:
        if tab not in _tabelle(conn) or col in _colonne(conn, tab):
            continue
        op.add_column(tab, sa.Column(col, sa.Boolean(), server_default="0", nullable=False))
        t = _leggera(tab, "voce_id", col)
        conn.execute(sa.update(t).where(t.c.voce_id.in_(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == col)))
                     .values({col: True}))
        conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag == col,
                                                voce_flag.c.voce_id.in_(sa.select(t.c.voce_id))))


def _crea_avvisi(*colonne) -> None:
    op.create_table("avviso_combinazione", sa.Column("id", sa.Integer(), nullable=False),
                    sa.Column("testo", sa.Text(), nullable=False), *colonne,
                    sa.PrimaryKeyConstraint("id", name=op.f("pk_avviso_combinazione")), sqlite_autoincrement=True)


def _avvisi_avanti(conn) -> None:
    """Un avviso lega due voci qualsiasi, non solo una classe e un regno."""
    tab = "avviso_combinazione"
    if tab not in _tabelle(conn) or "voce_id" in _colonne(conn, tab):
        return
    righe = list(conn.execute(sa.select(_leggera(tab, "id", "testo", "classe_id", "regno_id"))).mappings())
    ultimo = R107._ultimo_id(conn, tab)
    op.drop_table(tab)
    _crea_avvisi(sa.Column("voce_id", sa.Integer(), nullable=False), sa.Column("altra_id", sa.Integer(), nullable=True),
                 sa.CheckConstraint("altra_id IS NULL OR altra_id <> voce_id", name=op.f("ck_avviso_combinazione_combinazione")),
                 *(sa.ForeignKeyConstraint([c], ["voce.id"], name=op.f(f"fk_{tab}_{c}_voce"), ondelete="CASCADE")
                   for c in ("voce_id", "altra_id")))
    for c in ("voce_id", "altra_id"):
        op.create_index(op.f(f"ix_{tab}_{c}"), tab, [c])
    if righe:
        conn.execute(sa.insert(_leggera(tab, "id", "testo", "voce_id", "altra_id")),
                     [{"id": r["id"], "testo": r["testo"], "voce_id": r["classe_id"] or r["regno_id"],
                       "altra_id": r["regno_id"] if r["classe_id"] else None} for r in righe])
    _contatore(conn, tab, ultimo)


def _avvisi_indietro(conn) -> None:
    tab = "avviso_combinazione"
    if tab not in _tabelle(conn) or "voce_id" not in _colonne(conn, tab):
        return
    tipi = {i: t for i, t in conn.execute(sa.select(voce.c.id, voce.c.tipo).where(voce.c.tipo.in_(("classe", "regno"))))}
    buone, tolte = [], 0
    for r in conn.execute(sa.select(_leggera(tab, "id", "testo", "voce_id", "altra_id"))).mappings():
        di_tipo = {tipi.get(i): i for i in (r["voce_id"], r["altra_id"]) if i is not None}
        if None in di_tipo or len(di_tipo) != (1 if r["altra_id"] is None else 2):
            tolte += 1
            continue
        buone.append({"id": r["id"], "testo": r["testo"], "classe_id": di_tipo.get("classe"),
                      "regno_id": di_tipo.get("regno")})
    if tolte:
        log.warning("Revisione 0134, all'indietro: %d avvisi fra voci che non sono una classe e un regno si tolgono.", tolte)
    ultimo = R107._ultimo_id(conn, tab)
    op.drop_table(tab)
    _crea_avvisi(sa.Column("classe_id", sa.Integer(), nullable=True), sa.Column("regno_id", sa.Integer(), nullable=True),
                 sa.CheckConstraint("classe_id IS NOT NULL OR regno_id IS NOT NULL",
                                    name=op.f("ck_avviso_combinazione_combinazione")),
                 *(sa.ForeignKeyConstraint([f"{t}_id"], [f"{t}.voce_id"], name=op.f(f"fk_{tab}_{t}_id_{t}"),
                                           ondelete="CASCADE") for t in ("classe", "regno")))
    for c in ("classe_id", "regno_id"):
        op.create_index(op.f(f"ix_{tab}_{c}"), tab, [c])
    if buone:
        conn.execute(sa.insert(_leggera(tab, "id", "testo", "classe_id", "regno_id")), buone)
    _contatore(conn, tab, ultimo)


def _contatore(conn, tab: str, ultimo: int | None) -> None:
    """Dopo aver rifatto una tabella con AUTOINCREMENT: gli id già usati non tornano."""
    if not ultimo:
        return
    s = R107.sqlite_sequence
    if conn.scalar(sa.select(s.c.seq).where(s.c.name == tab)) is None:
        conn.execute(sa.insert(s).values(name=tab, seq=ultimo))
    else:
        conn.execute(sa.update(s).where(s.c.name == tab).values(seq=ultimo))


# ================================================================ T5: un fatto scritto in un posto solo

def _dio_avanti(conn) -> None:
    """Il nome del dominio di un dio è quello della voce del dominio: la vecchia colonna di testo non serve più."""
    if "dio" in _tabelle(conn) and "dominio" in _colonne(conn, "dio"):
        op.drop_column("dio", "dominio")


def _dio_indietro(conn) -> None:
    if "dio" not in _tabelle(conn) or "dominio" in _colonne(conn, "dio"):
        return
    op.add_column("dio", sa.Column("dominio", sa.String(length=40), server_default="", nullable=False))
    t = _leggera("dio", "voce_id", "dominio", "dominio_id")
    nomi = dict(conn.execute(sa.select(t.c.voce_id, voce.c.nome).join(voce, voce.c.id == t.c.dominio_id)).all())
    for i, nome in nomi.items():
        conn.execute(sa.update(t).where(t.c.voce_id == i).values(dominio=nome[:40]))


# ciò che un insight ripeteva della sua istanza: {colonna: (tabella, colonna indicata, ON DELETE)}
DI_ISTANZA = {"portatore_id": ("portatore", "id", "CASCADE"), "abilita_id": ("abilita", "voce_id", None)}


def _insight_avanti(conn) -> None:
    if "insight" not in _tabelle(conn) or "portatore_id" not in _colonne(conn, "insight"):
        return
    for col in DI_ISTANZA:
        op.drop_index(op.f(f"ix_insight_{col}"), table_name="insight")
    with _Ricostruita(conn, "insight") as b:
        for col, (tab, _, _via) in DI_ISTANZA.items():
            b.drop_constraint(b.f(f"fk_insight_{col}_{tab}"), type_="foreignkey")
            b.drop_column(col)


def _insight_indietro(conn) -> None:
    if "insight" not in _tabelle(conn) or "portatore_id" in _colonne(conn, "insight"):
        return
    for col in DI_ISTANZA:
        op.add_column("insight", sa.Column(col, sa.Integer(), nullable=True))
    i, p = _leggera("insight", "istanza_id", *DI_ISTANZA), _leggera("pg_abilita", "id", *DI_ISTANZA)
    conn.execute(sa.update(i).values({c: sa.select(p.c[c]).where(p.c.id == i.c.istanza_id).scalar_subquery()
                                      for c in DI_ISTANZA}))
    with _Ricostruita(conn, "insight") as b:
        for col, (tab, sua, via) in DI_ISTANZA.items():
            b.alter_column(col, existing_type=sa.Integer(), nullable=False)
            b.create_foreign_key(b.f(f"fk_insight_{col}_{tab}"), tab, [col], [sua], ondelete=via)
    for col in DI_ISTANZA:
        op.create_index(op.f(f"ix_insight_{col}"), "insight", [col])


npcs = sa.table("npcs", sa.column("id"), sa.column("role"), sa.column("place"), sa.column("scheda", sa.JSON))
DI_SCHEDA = {"ruolo": ("role", 200), "luogo": ("place", 200)}  # {chiave della scheda: (colonna, quanto tiene)}


def _schede(conn) -> list:
    if "npcs" not in _tabelle(conn) or "scheda" not in _colonne(conn, "npcs"):
        return []
    righe = conn.execute(sa.select(npcs).where(npcs.c.scheda.is_not(None))).mappings()
    return [dict(r) for r in righe if isinstance(r["scheda"], dict) and r["scheda"]]


def _png_avanti(conn) -> None:
    """Il ruolo e il luogo di un PNG stanno nelle sue colonne, non anche nella scheda. Una colonna vuota prende ciò
    che la scheda diceva; se i due dicono cose diverse vale la colonna, che è ciò che gli elenchi mostrano."""
    for r in _schede(conn):
        s = r["scheda"]
        if not any(k in s for k in DI_SCHEDA):
            continue
        valori = {}
        for k, (col, lungo) in DI_SCHEDA.items():
            detto = str(s.get(k) or "")
            if detto and not r[col]:
                valori[col] = detto[:lungo]
            elif detto and detto != r[col]:
                log.info("Revisione 0134: il PNG %d teneva nella scheda il %s «%s»; resta «%s».", r["id"], k, detto, r[col])
        conn.execute(sa.update(npcs).where(npcs.c.id == r["id"])
                     .values(scheda={k: x for k, x in s.items() if k not in DI_SCHEDA}, **valori))


def _png_indietro(conn) -> None:
    for r in _schede(conn):
        if not any(k in r["scheda"] for k in DI_SCHEDA):
            conn.execute(sa.update(npcs).where(npcs.c.id == r["id"])
                         .values(scheda={**r["scheda"], **{k: r[col] for k, (col, _) in DI_SCHEDA.items()}}))


def _forgia_avanti(conn) -> None:
    """Il riepilogo di una voce della Forgia che indica un'abilità o un oggetto del catalogo si compone leggendolo.
    Tornando indietro resta vuoto: lo era già per le voci nate dopo il passo 7b."""
    t = sa.table("forge_entries", sa.column("id"), sa.column("kind"), sa.column("summary"), sa.column("abilita_id"),
                 sa.column("data", sa.JSON))
    if "forge_entries" not in _tabelle(conn) or "abilita_id" not in _colonne(conn, "forge_entries"):
        return
    for r in conn.execute(sa.select(t).where(t.c.summary != "")).mappings().all():
        d = r["data"] if isinstance(r["data"], dict) else {}
        if r["abilita_id"] is not None or (r["kind"] == "items" and d.get("oggetto_id") is not None):
            conn.execute(sa.update(t).where(t.c.id == r["id"]).values(summary=""))


# ================================================================ T6: un modello per concetto

tabella_nomi = sa.table("tabella_nomi", sa.column("chiave"), sa.column("nome"), sa.column("righe", sa.JSON))
FAVORE = ("Maledizione divina", "Rinnegato", "In disgrazia", "Neutrale", "Notato", "Favorito", "Prescelto",
          "Benedizione divina")


def _favore_avanti(conn) -> None:
    """La scala del favore divino è la reputazione verso gli dei (D334): nessuno leggeva più la tabella di nomi."""
    if "tabella_nomi" in _tabelle(conn):
        conn.execute(sa.delete(tabella_nomi).where(tabella_nomi.c.chiave == "scala_del_favore"))


def _favore_indietro(conn) -> None:
    if "tabella_nomi" not in _tabelle(conn) or conn.scalar(
            sa.select(tabella_nomi.c.chiave).where(tabella_nomi.c.chiave == "scala_del_favore")):
        return
    conn.execute(sa.insert(tabella_nomi).values(chiave="scala_del_favore", nome="Scala del favore", 
        righe=[{"v": v, "name": n} for v, n in enumerate(FAVORE, -3)]))


TESTI_PNG = {"trust": sa.String(length=20), "knows": sa.Text(), "debts": sa.Text()}
FIDUCIA = "Neutrale"  # il valore di partenza: scritto da solo, non dice nulla


def _note_avanti(conn) -> None:
    """D536: la fiducia, «cosa sa» e i debiti di un PNG diventano righe delle sue note, che vede solo il Master."""
    if "npcs" not in _tabelle(conn) or "trust" not in _colonne(conn, "npcs"):
        return
    if "note" not in _colonne(conn, "npcs"):  # dopo un passo indietro c'è già, con i testi di allora
        op.add_column("npcs", sa.Column("note", sa.Text(), server_default="", nullable=False))
    t = _leggera("npcs", "id", "note", *TESTI_PNG)
    for r in conn.execute(sa.select(t)).mappings().all():
        sa_, debiti = ((r[k] or "").strip() for k in ("knows", "debts"))
        nuove = [f"Fiducia: {r['trust']}"] if r["trust"] and r["trust"] != FIDUCIA else []
        nuove += [f"Sa: {sa_}"] if sa_ not in ("", "—") else []
        nuove += [f"Debiti: {debiti}"] if debiti not in ("", "—") else []
        if nuove:
            conn.execute(sa.update(t).where(t.c.id == r["id"]).values(note="\n".join(x for x in (r["note"], *nuove) if x)))
    for c in TESTI_PNG:
        op.drop_column("npcs", c)


def _note_indietro(conn) -> None:
    """Le colonne di prima tornano vuote: il testo resta nelle note, che lo schema di prima non legge ma tiene."""
    if "npcs" not in _tabelle(conn) or "trust" in _colonne(conn, "npcs"):
        return
    for c, tipo in TESTI_PNG.items():
        op.add_column("npcs", sa.Column(c, tipo, server_default=FIDUCIA if c == "trust" else "", nullable=False))


# ================================================================ avanti e indietro

PASSI = [(_rarita_avanti, _rarita_indietro), (_slot_avanti, _slot_indietro), (_abilita_avanti, _abilita_indietro),
         (_flag_avanti, _flag_indietro), (_avvisi_avanti, _avvisi_indietro), (_dio_avanti, _dio_indietro),
         (_insight_avanti, _insight_indietro), (_png_avanti, _png_indietro), (_forgia_avanti, lambda conn: None),
         (_favore_avanti, _favore_indietro), (_note_avanti, _note_indietro)]


def upgrade() -> None:
    conn = op.get_bind()
    if "voce" not in _tabelle(conn):
        return
    for avanti, _ in PASSI:
        avanti(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "voce" not in _tabelle(conn):
        return
    for _, indietro in reversed(PASSI):
        indietro(conn)
    _vieta(conn, "rarita", "slot")
