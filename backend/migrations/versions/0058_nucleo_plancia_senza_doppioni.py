"""Il nucleo del motore (D224–D228; scelte tecniche 3650–3749): via i doppioni dalla plancia di un PG.

Revisione 0058 (precedente: 0057).

- **Contrai**: dal JSON della plancia (`characters.combat`) si tolgono le chiavi `cooldowns` (promemoria delle
  ricariche scritti a mano prima del catalogo: le ricariche sono righe di `ricarica`, D86) ed `effects` («effetti»
  scritti a mano prima del passo 6c-2: ciò che un personaggio ha addosso sono le righe di `status_istanza`, D52). Non
  agivano più e nessun codice le legge: per D59 non si convertono, si tolgono. Il registro dice quante ne toglie e a
  chi. Restano `position`, `turn`, `log` e `log_at`.

Idempotente: una plancia senza quelle chiavi non si tocca.

Tornando indietro (`downgrade`): non si rimette nulla (erano dati di prima, inerti e non convertiti); la plancia resta
com'è, e il programma di prima la legge senza promemoria né effetti.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0058'
down_revision = '0057'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CHIAVI = ("cooldowns", "effects")

md = sa.MetaData()
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("combat", sa.JSON))


def upgrade() -> None:
    conn = op.get_bind()
    tolte = []
    for pid, nome, combat in conn.execute(sa.select(characters.c.id, characters.c.name, characters.c.combat)
                                          .order_by(characters.c.id)).all():
        if not isinstance(combat, dict) or not any(k in combat for k in CHIAVI):
            continue
        quante = {k: len(combat.get(k) or []) for k in CHIAVI if k in combat}
        nuovo = {k: v for k, v in combat.items() if k not in CHIAVI}
        conn.execute(sa.update(characters).where(characters.c.id == pid).values(combat=nuovo))
        tolte.append((nome, quante))
    piene = [(n, q) for n, q in tolte if any(q.values())]
    if piene:
        log.warning("Nucleo del motore: tolti dalla plancia i promemoria delle ricariche e gli «effetti» scritti a mano "
                    "prima del catalogo (non agivano più): %s.",
                    "; ".join(f"{n}: {q.get('cooldowns', 0)} promemoria, {q.get('effects', 0)} effetti" for n, q in piene))


def downgrade() -> None:
    log.info("Nucleo del motore: tornando indietro i promemoria e gli «effetti» tolti dalla plancia non tornano.")
