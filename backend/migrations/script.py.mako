"""${message}

Revisione ${up_revision} (precedente: ${down_revision | comma,n}), ${create_date}.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
