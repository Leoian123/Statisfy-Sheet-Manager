"""Le costanti rimaste nel codice diventano dati: la durata del turno, i valori del motore, le tabelle di nomi
(D461–D463; scelta 5304 rivista; 2026-12-05).

Revisione 0106 (precedente: 0104 su questo ramo; si riaggancia alla 0105 quando i lavori del blocco 3 si uniscono).
- **Le regole nuove** (D461, D26): `turno_secondi` (6), i valori di un combattente che non li scrive
  (`motore_precisione` 75, `motore_evasione` 10, `motore_critico` 5, `motore_blocco` 0, `motore_difesa` 0,
  `motore_difesa_magica` 0, `motore_molt_fisico` 1, `motore_molt_magico` 1, `motore_iniziativa` 10, `motore_arma_min` e
  `motore_arma_max` 10), il grado X di partenza (`abilita_x_predefinito` 10, D11) e gli usi per ricarica
  (`abilita_usi_per_ricarica` 1, D86). Si scrivono se mancano, con il valore di prima: nulla cambia al tavolo.
- **Nuova** `tabella_nomi` (D462): le tabelle di nomi del gioco come catalogo (gradi di potere, profili del bottino,
  zone magiche, linee di potere, metamagie, scala del favore). Il seme è quello di app/seme/catalogo.json (sezione
  `tabelle`), la stessa fonte del seed di un DB nuovo (D414): gli elenchi di prima, uguali.

Idempotente. Tornando indietro (`downgrade`): si toglie `tabella_nomi` (un elenco cambiato dal Master si perde, il
programma di prima ha i suoi nel codice) e si tolgono le regole nuove.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import json
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0106'
down_revision = '0104'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

SEME = Path(__file__).resolve().parents[2] / "app" / "seme" / "catalogo.json"
# le regole nuove con il valore di partenza (app/regole.py `COSTANTI_COME_DATI`; app/seme/catalogo.json, `regole`)
REGOLE = {"turno_secondi": 6.0, "motore_precisione": 75.0, "motore_evasione": 10.0, "motore_critico": 5.0,
          "motore_blocco": 0.0, "motore_difesa": 0.0, "motore_difesa_magica": 0.0, "motore_molt_fisico": 1.0,
          "motore_molt_magico": 1.0, "motore_iniziativa": 10.0, "motore_arma_min": 10.0, "motore_arma_max": 10.0,
          "abilita_x_predefinito": 10.0, "abilita_usi_per_ricarica": 1.0}
TABELLE = ("gradi_di_potere", "profili_bottino", "zone_magiche", "linee_di_potere", "metamagie", "scala_del_favore")

md = sa.MetaData()
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
tabella_nomi = sa.Table("tabella_nomi", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("chiave", sa.String), sa.Column("nome", sa.String), sa.Column("righe", sa.JSON))


def seme() -> dict:
    """Il file del seme dell'app (D414)."""
    return json.loads(SEME.read_text(encoding="utf-8"))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def semina(conn, dati: dict | None = None) -> dict:
    """Le tabelle di nomi e le regole nuove che mancano (per chiave). Ritorna quante ne ha scritte."""
    t = _tabelle(conn)
    n = {"tabelle": 0, "regole": 0}
    if "tabella_nomi" in t:
        dati = dati or seme()
        presenti = set(conn.scalars(sa.select(tabella_nomi.c.chiave)))
        nuove = [{"chiave": x["chiave"], "nome": x["nome"], "righe": x["righe"]} for x in dati.get("tabelle") or []
                 if x["chiave"] in TABELLE and x["chiave"] not in presenti]
        if nuove:
            conn.execute(sa.insert(tabella_nomi), nuove)
        n["tabelle"] = len(nuove)
    if "regola" in t:
        presenti = set(conn.scalars(sa.select(regola.c.chiave)))
        nuove = [{"chiave": k, "valore": v} for k, v in REGOLE.items() if k not in presenti]
        if nuove:
            conn.execute(sa.insert(regola), nuove)
        n["regole"] = len(nuove)
    return n


def upgrade() -> None:
    conn = op.get_bind()
    if "tabella_nomi" not in _tabelle(conn):
        op.create_table('tabella_nomi',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('chiave', sa.String(length=40), nullable=False),
            sa.Column('nome', sa.String(length=120), nullable=False),
            sa.Column('righe', sa.JSON(), nullable=False),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_tabella_nomi')),
            sa.UniqueConstraint('chiave', name=op.f('uq_tabella_nomi_chiave')),
            sqlite_autoincrement=True)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "tabella_nomi" in t:
        op.drop_table("tabella_nomi")
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave.in_(list(REGOLE))))
