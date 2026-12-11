"""Il portatore: un'entità sola per PG, PNG ed esemplari (D522, D523; tema T1 della mappa A001; 2026-12-11).

Revisione 0132 (precedente: 0131).
- **`portatore`** (id, tipo): una riga per ogni PG, PNG ed esemplare. `characters`, `npcs` e `creatura_istanza` la
  indicano con `portatore_id` (obbligatorio, unico); i loro id restano quelli.
- **Le tabelle di stato** indicano il portatore con una colonna sola, `portatore_id` (o `<prefisso>_portatore_id`),
  al posto di `pg_id` / `npc_id` / `creatura_id` e del vincolo «uno solo»: stesso ON DELETE, vincoli di unicità e
  indici tradotti. Le tabelle che escludevano l'esemplare ora lo ammettono. I dati si convertono.
- Una colonna che per regola indica solo un PG o un PNG resta com'è.

Idempotente: una tabella già convertita non si tocca. Tornando indietro le colonne di prima si riempiono dal
portatore; ciò che lo schema di prima non sa scrivere (la classe di un esemplare, la reputazione di un PNG…) si
toglie, con un avviso nel registro.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from pathlib import Path
from typing import NamedTuple

from alembic import op
import sqlalchemy as sa


revision = '0132'
down_revision = '0131'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PG, PNG, ESEMPLARE = "pg", "npc", "creatura"
ENTITA = {PG: "characters", PNG: "npcs", ESEMPLARE: "creatura_istanza"}
AUTO_ENTITA = {"creatura_istanza"}  # le entità con AUTOINCREMENT
TIPI = "tipo IN ('pg', 'npc', 'creatura')"


def _r0107():
    percorso = Path(__file__).resolve().parent / "0107_blocco3_catalogo.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0107_da_0132", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


_Ricostruita = _r0107()._Ricostruita  # il batch che ricostruisce una tabella e ne tiene il contatore degli id


class Gruppo(NamedTuple):
    """Una famiglia di colonne che diventa una colonna verso `portatore`."""
    prefisso: str
    tipi: tuple[str, ...]  # le colonne di prima: <prefisso>pg_id, <prefisso>npc_id, <prefisso>creatura_id
    ondelete: str
    obbligatoria: bool = False
    indice: bool = False
    unici: tuple[tuple[str, ...], ...] = ()  # i vincoli di unicità: "@" è la colonna del portatore

    @property
    def colonna(self) -> str:
        return f"{self.prefisso}portatore_id"

    def vecchia(self, tipo: str) -> str:
        return f"{self.prefisso}{tipo}_id"

    @property
    def vecchie(self) -> dict[str, str]:
        return {t: self.vecchia(t) for t in self.tipi}


class Tabella(NamedTuple):
    gruppi: tuple[Gruppo, ...]
    vincoli: dict = {}  # {nome: (il CHECK di prima, il CHECK di adesso)}; None = non c'è
    auto: bool = True  # AUTOINCREMENT
    composte: tuple[str, ...] = ()  # le colonne che indicano un'altra riga dello stesso portatore (pg_abilita)


TRE, DUE = (PG, PNG, ESEMPLARE), (PG, PNG)


def _uno(*colonne: str) -> str:
    return " + ".join(f"({c} IS NOT NULL)" for c in colonne) + " = 1"


_TRE_UNO = {"portatore": (_uno("pg_id", "npc_id", "creatura_id"), None)}
_DUE_UNO = {"portatore": ("(pg_id IS NULL) <> (npc_id IS NULL)", None)}


def _tre(*unici, **altro) -> Tabella:
    return Tabella((Gruppo("", TRE, "CASCADE", True, True, unici),), **{"vincoli": _TRE_UNO, **altro})


def _due(*unici, **altro) -> Tabella:
    return Tabella((Gruppo("", DUE, "CASCADE", True, True, unici),), **{"vincoli": _DUE_UNO, **altro})


_DI = ("di_status_id", "di_legame_id", "di_segreto_id", "di_missione_id", "di_obiettivo_id", "di_finale_id",
       "di_relazione_id", "di_innesco_id", "di_seggio_id", "di_vassallaggio_id", "di_evento_id",
       "di_reputazione_evento_id", "di_posizione_id", "di_regno_id", "di_parte_id", "di_alias_id")
_SU = ("su_oggetto_id", "su_regno_id", "su_possedimento_id")
_SU_ENTITA = {"entita": (_uno("su_pg_id", "su_npc_id", "su_creatura_id", *_SU), _uno("su_portatore_id", *_SU))}


def _al_piu_uno(*colonne: str) -> str:
    return _uno(*colonne).replace(" = 1", " <= 1")


TABELLE: dict[str, Tabella] = {
    "pg_statistica": _due(("@", "statistica_id"), auto=False),
    "pg_risorsa": _tre(("@", "risorsa_id"), auto=False, vincoli={
        **_TRE_UNO, "massimo": ("massimo IS NULL OR ((creatura_id IS NOT NULL OR npc_id IS NOT NULL) AND massimo >= 0)",
                                "massimo IS NULL OR massimo >= 0")}),
    "pg_classe": _due(("@", "classe_id")),
    "pg_titolo": _due(("@", "titolo_id")),
    "pg_talento": _due(("@", "talento_id")),
    "devozione": _due(("@", "dio_id")),
    "dono_statistica": _due(),
    "tratto_scatto": _due(("@", "status_id")),
    "pg_abilita": _tre(("id", "@"), composte=("parent_id", "fuso_in_id")),
    "status_istanza": Tabella((Gruppo("", TRE, "CASCADE", True, True), Gruppo("usata_da_", TRE, "SET NULL")),
                              _TRE_UNO),
    "oggetto_istanza": _tre(),
    "ricarica": _tre(("@", "abilita_id")),
    "passiva_spesa": _tre(("@", "abilita_id")),
    "consegna": _tre(("concessione_id", "@")),
    "insight": _tre(),
    "appartenenza": _tre(("regno_id", "@"), ("@", "esclusiva_tipo_id")),
    "uso_abilita": Tabella((Gruppo("", TRE, "CASCADE", False, True),), {"portatore": (
        "istanza_id IS NOT NULL OR " + _uno("pg_id", "npc_id", "creatura_id"),
        "istanza_id IS NOT NULL OR portatore_id IS NOT NULL")}),
    "tempo_vissuto": Tabella((Gruppo("", TRE, "CASCADE", True, False, (("@",),)),),
                             {"portatore": (_uno("npc_id", "creatura_id", "pg_id"), None)}),
    "reputazione": Tabella((Gruppo("", (PG,), "CASCADE", True, True,
                                   (("@", "npc_id"), ("@", "dio_id"), ("@", "regno_id"))),)),
    "reputazione_evento": Tabella((Gruppo("", (PG,), "CASCADE", True, True),)),
    "visione": Tabella(
        (Gruppo("", TRE, "CASCADE", False, True), Gruppo("di_", TRE, "CASCADE", False, True),
         Gruppo("da_", DUE, "SET NULL", False, True)),
        {"osservatore": (_uno("pg_id", "npc_id", "creatura_id", "regno_id"), _uno("portatore_id", "regno_id")),
         "dato": (_uno("di_pg_id", "di_npc_id", "di_creatura_id", *_DI), _uno("di_portatore_id", *_DI))}),
    "tocco_tempo": Tabella((Gruppo("su_", TRE, "CASCADE", False, True),), _SU_ENTITA),
    "contatto_tempo": Tabella((Gruppo("su_", TRE, "CASCADE"),), _SU_ENTITA),
    "vassallaggio": Tabella(
        (Gruppo("vassallo_", DUE, "CASCADE", False, True), Gruppo("signore_", DUE, "CASCADE", False, True)),
        {x: (_uno(f"{x}_pg_id", f"{x}_npc_id", f"{x}_regno_id"), _uno(f"{x}_portatore_id", f"{x}_regno_id"))
         for x in ("vassallo", "signore")}),
    "seggio": Tabella((Gruppo("", DUE, "SET NULL", False, True),),
                      {"occupante": (_al_piu_uno("pg_id", "npc_id"), None)}),
    "possedimento": Tabella(
        (Gruppo("", DUE, "SET NULL", False, True), Gruppo("amm_", DUE, "SET NULL")),
        {"titolare": (_al_piu_uno("pg_id", "npc_id", "regno_id"), _al_piu_uno("portatore_id", "regno_id")),
         "amministratore": (_al_piu_uno("amm_pg_id", "amm_npc_id", "amm_seggio_id"),
                            _al_piu_uno("amm_portatore_id", "amm_seggio_id"))}),
    "missione": Tabella((Gruppo("origine_", DUE, "SET NULL", False, True),),
                        {"origine": ("origine_pg_id IS NULL OR origine_npc_id IS NULL", None)}),
    "missione_allegato": Tabella(
        (Gruppo("", TRE, "CASCADE", False, False, (("missione_id", "@"),)),),
        {"entita": (_uno("pg_id", "npc_id", "creatura_id", "voce_id"), _uno("portatore_id", "voce_id"))}),
    "missione_membro": Tabella((Gruppo("", TRE, "SET NULL"),),
                               {"portatore": (_al_piu_uno("pg_id", "npc_id", "creatura_id"), None)}),
    "missione_finale": Tabella(
        (Gruppo("committente_", DUE, "SET NULL", False, True),),
        {"committente": ("(committente_pg_id IS NOT NULL) + (committente_npc_id IS NOT NULL) + committente_mondo <= 1",
                         "(committente_portatore_id IS NOT NULL) + committente_mondo <= 1")}),
    "offerta": Tabella(
        (Gruppo("da_", DUE, "CASCADE", True, True), Gruppo("a_", DUE, "CASCADE", True, True)),
        {"da": (_uno("da_pg_id", "da_npc_id"), None), "a": (_uno("a_pg_id", "a_npc_id"), None),
         "altro_pg": ("da_pg_id IS NULL OR a_pg_id IS NULL OR da_pg_id <> a_pg_id", None),
         "altro_npc": ("da_npc_id IS NULL OR a_npc_id IS NULL OR da_npc_id <> a_npc_id", None),
         "altro": (None, "da_portatore_id <> a_portatore_id")}),
}

md = sa.MetaData()
portatore = sa.Table("portatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
entita = {t: sa.Table(nome, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("portatore_id", sa.Integer))
          for t, nome in ENTITA.items()}


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _leggera(tabella: str, *colonne: str):
    return sa.table(tabella, *(sa.column(c) for c in dict.fromkeys(colonne)))


def _con(unico: tuple[str, ...], colonna: str) -> list[str]:
    return [colonna if c == "@" else c for c in unico]


# ---------------------------------------------------------------- avanti

def _crea_portatori(conn) -> None:
    if "portatore" not in _tabelle(conn):
        op.create_table("portatore", sa.Column("id", sa.Integer(), nullable=False),
                        sa.Column("tipo", sa.String(length=10), nullable=False),
                        sa.CheckConstraint(TIPI, name=op.f("ck_portatore_tipo")),
                        sa.PrimaryKeyConstraint("id", name=op.f("pk_portatore")), sqlite_autoincrement=True)
    for tipo, nome in ENTITA.items():
        if nome not in _tabelle(conn) or "portatore_id" in _colonne(conn, nome):
            continue
        op.add_column(nome, sa.Column("portatore_id", sa.Integer(), nullable=True))
        e = entita[tipo]
        for i in list(conn.scalars(sa.select(e.c.id).order_by(e.c.id))):
            pid = conn.execute(sa.insert(portatore).values(tipo=tipo)).inserted_primary_key[0]
            conn.execute(sa.update(e).where(e.c.id == i).values(portatore_id=pid))
        with _Ricostruita(conn, nome, autoincrement=nome in AUTO_ENTITA) as b:
            b.alter_column("portatore_id", existing_type=sa.Integer(), nullable=False)
            b.create_foreign_key(b.f(f"fk_{nome}_portatore_id_portatore"), "portatore", ["portatore_id"], ["id"])
            b.create_unique_constraint(b.f(f"uq_{nome}_portatore_id"), ["portatore_id"])


def _fondi(conn, nome: str, t: Tabella) -> None:
    """Le colonne `pg_id` / `npc_id` / `creatura_id` di una tabella diventano `portatore_id`."""
    insp = sa.inspect(conn)
    chiavi = {f["name"] for f in insp.get_foreign_keys(nome)}
    indici = {i["name"] for i in insp.get_indexes(nome)}
    for g in t.gruppi:
        op.add_column(nome, sa.Column(g.colonna, sa.Integer(), nullable=True))
        tab = _leggera(nome, g.colonna, *g.vecchie.values())
        di = [sa.select(entita[tipo].c.portatore_id).where(entita[tipo].c.id == tab.c[c]).scalar_subquery()
              for tipo, c in g.vecchie.items()]
        conn.execute(sa.update(tab).values({g.colonna: sa.func.coalesce(*di) if len(di) > 1 else di[0]}))
    with _Ricostruita(conn, nome, autoincrement=t.auto) as b:
        for chi, (prima, ora) in t.vincoli.items():
            if prima is not None:
                b.drop_constraint(b.f(f"ck_{nome}_{chi}"), type_="check")
            if ora is not None:
                b.create_check_constraint(b.f(f"ck_{nome}_{chi}"), ora)
        for g in t.gruppi:
            for tipo, c in g.vecchie.items():
                if f"ix_{nome}_{c}" in indici:
                    b.drop_index(b.f(f"ix_{nome}_{c}"))
                for u in g.unici:
                    b.drop_constraint(b.f(f"uq_{nome}_{'_'.join(_con(u, c))}"), type_="unique")
                for m in t.composte:
                    b.drop_constraint(b.f(f"fk_{nome}_{m}_{c}_{nome}"), type_="foreignkey")
                if f"fk_{nome}_{c}_{ENTITA[tipo]}" in chiavi:
                    b.drop_constraint(b.f(f"fk_{nome}_{c}_{ENTITA[tipo]}"), type_="foreignkey")
                b.drop_column(c)
            if g.obbligatoria:
                b.alter_column(g.colonna, existing_type=sa.Integer(), nullable=False)
            b.create_foreign_key(b.f(f"fk_{nome}_{g.colonna}_portatore"), "portatore", [g.colonna], ["id"],
                                 ondelete=g.ondelete)
            for u in g.unici:
                b.create_unique_constraint(b.f(f"uq_{nome}_{'_'.join(_con(u, g.colonna))}"), _con(u, g.colonna))
            for m in t.composte:
                b.create_foreign_key(b.f(f"fk_{nome}_{m}_{g.colonna}_{nome}"), nome, [m, g.colonna], ["id", g.colonna],
                                     ondelete="CASCADE")
            if g.indice:
                b.create_index(b.f(f"ix_{nome}_{g.colonna}"), [g.colonna], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    if "characters" not in _tabelle(conn):
        return
    _crea_portatori(conn)
    t = _tabelle(conn)
    for nome, spec in TABELLE.items():
        if nome in t and spec.gruppi[0].colonna not in _colonne(conn, nome):
            _fondi(conn, nome, spec)


# ---------------------------------------------------------------- indietro

# i riferimenti a una riga che se ne va tornando indietro (le foreign key sono spente durante le revisioni)
def _segui(conn, tolte: dict[str, set[int]]) -> None:
    """Le righe tolte portano via, o svuotano, ciò che le indica: come farebbero le foreign key, a catena."""
    insp = sa.inspect(conn)
    figli: dict[str, list[tuple[str, dict]]] = {}
    for nome in insp.get_table_names():
        for f in insp.get_foreign_keys(nome):
            figli.setdefault(f["referred_table"], []).append((nome, f))
    coda = list(tolte.items())
    while coda:
        madre, ids = coda.pop()
        for nome, f in figli.get(madre, ()):
            if f["referred_columns"] != ["id"]:
                continue
            col = f["constrained_columns"][0]
            con_id = "id" in _colonne(conn, nome)
            tab = _leggera(nome, col, *(["id"] if con_id else []))
            dove = tab.c[col].in_(ids)
            azione = (f.get("options") or {}).get("ondelete", "")
            if azione == "SET NULL":
                conn.execute(sa.update(tab).where(dove).values({col: None}))
            elif azione == "CASCADE":
                via = set(conn.scalars(sa.select(tab.c.id).where(dove))) if con_id else set()
                conn.execute(sa.delete(tab).where(dove))
                if via:
                    coda.append((nome, via))


def _togli_i_nuovi(conn, nome: str, t: Tabella) -> None:
    """Tornando indietro: le righe che lo schema di prima non sa scrivere si tolgono (o la loro colonna si svuota)."""
    for g in t.gruppi:
        if g.tipi == TRE:
            continue
        tab = _leggera(nome, "id", g.colonna)
        dove = tab.c[g.colonna].in_(sa.select(portatore.c.id).where(portatore.c.tipo.not_in(g.tipi)))
        if g.ondelete == "SET NULL":
            n = conn.execute(sa.update(tab).where(dove).values({g.colonna: None})).rowcount
        else:
            ids = set(conn.scalars(sa.select(tab.c.id).where(dove)))
            n = len(ids)
            if ids:
                conn.execute(sa.delete(tab).where(tab.c.id.in_(ids)))
                _segui(conn, {nome: ids})
        if n:
            log.warning("Revisione 0132, all'indietro: %d righe di «%s» (%s) non hanno posto nello schema di prima e "
                        "si tolgono.", n, nome, g.colonna)
    if nome == "pg_risorsa":  # prima il massimo scritto era solo di PNG ed esemplari
        tab = _leggera(nome, "massimo", "portatore_id")
        conn.execute(sa.update(tab).where(tab.c.massimo.is_not(None), tab.c.portatore_id.in_(
            sa.select(portatore.c.id).where(portatore.c.tipo == PG))).values(massimo=None))


def _dividi(conn, nome: str, t: Tabella) -> None:
    """`portatore_id` torna a essere le colonne di prima."""
    _togli_i_nuovi(conn, nome, t)
    for g in t.gruppi:
        for tipo, c in g.vecchie.items():
            op.add_column(nome, sa.Column(c, sa.Integer(), nullable=True))
        tab = _leggera(nome, g.colonna, *g.vecchie.values())
        conn.execute(sa.update(tab).values({
            c: sa.select(entita[tipo].c.id).where(entita[tipo].c.portatore_id == tab.c[g.colonna]).scalar_subquery()
            for tipo, c in g.vecchie.items()}))
    with _Ricostruita(conn, nome, autoincrement=t.auto) as b:
        for chi, (prima, ora) in t.vincoli.items():
            if ora is not None:
                b.drop_constraint(b.f(f"ck_{nome}_{chi}"), type_="check")
            if prima is not None:
                b.create_check_constraint(b.f(f"ck_{nome}_{chi}"), prima)
        for g in t.gruppi:
            if g.indice:
                b.drop_index(b.f(f"ix_{nome}_{g.colonna}"))
            for m in t.composte:
                b.drop_constraint(b.f(f"fk_{nome}_{m}_{g.colonna}_{nome}"), type_="foreignkey")
            for u in g.unici:
                b.drop_constraint(b.f(f"uq_{nome}_{'_'.join(_con(u, g.colonna))}"), type_="unique")
            b.drop_constraint(b.f(f"fk_{nome}_{g.colonna}_portatore"), type_="foreignkey")
            b.drop_column(g.colonna)
            for tipo, c in g.vecchie.items():
                if g.obbligatoria and len(g.tipi) == 1:
                    b.alter_column(c, existing_type=sa.Integer(), nullable=False)
                b.create_foreign_key(b.f(f"fk_{nome}_{c}_{ENTITA[tipo]}"), ENTITA[tipo], [c], ["id"],
                                     ondelete=g.ondelete)
                for u in g.unici:
                    b.create_unique_constraint(b.f(f"uq_{nome}_{'_'.join(_con(u, c))}"), _con(u, c))
                for m in t.composte:
                    b.create_foreign_key(b.f(f"fk_{nome}_{m}_{c}_{nome}"), nome, [m, c], ["id", c],
                                         ondelete="CASCADE")
                if g.indice:
                    b.create_index(b.f(f"ix_{nome}_{c}"), [c], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "portatore" not in t:
        return
    for nome, spec in TABELLE.items():
        if nome in t and spec.gruppi[0].colonna in _colonne(conn, nome):
            _dividi(conn, nome, spec)
    for nome in ENTITA.values():
        if nome in t and "portatore_id" in _colonne(conn, nome):
            with _Ricostruita(conn, nome, autoincrement=nome in AUTO_ENTITA) as b:
                b.drop_constraint(b.f(f"fk_{nome}_portatore_id_portatore"), type_="foreignkey")
                b.drop_constraint(b.f(f"uq_{nome}_portatore_id"), type_="unique")
                b.drop_column("portatore_id")
    op.drop_table("portatore")
