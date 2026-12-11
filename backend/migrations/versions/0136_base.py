"""La base: lo schema intero, in una revisione sola (D523, D539; 2026-12-11).

Revisione 0136 (nessuna precedente). Riassume le revisioni 0001–0136 di prima: un DB nuovo nasce da qui, un DB già alla
0136 non cambia. Solo lo schema: il catalogo di un DB nuovo viene dal file del seme (D414, D529).

Un DB più vecchio della 0136 si porta alla 0136 con il programma del commit 1d40634, che ha ancora la catena intera.

Generata da `alembic revision --autogenerate` su un DB vuoto.
"""
from alembic import op
import sqlalchemy as sa


revision = '0136'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('admin_log',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('actor', sa.String(length=100), nullable=False),
    sa.Column('action', sa.String(length=40), nullable=False),
    sa.Column('target', sa.String(length=100), nullable=False),
    sa.Column('detail', sa.String(length=300), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_admin_log'))
    )
    op.create_table('derivata',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('formato', sa.String(length=10), nullable=False),
    sa.Column('fonte', sa.String(length=200), server_default='Regole', nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('prima_delle_rigenerazioni', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('solo_flag', sa.String(length=40), nullable=True),
    sa.Column('parametri', sa.JSON(), nullable=False),
    sa.Column('tetto', sa.Float(), nullable=True),
    sa.Column('formula', sa.JSON(), nullable=False),
    sa.Column('testo', sa.Text(), nullable=True),
    sa.Column('coda_formula', sa.String(length=60), server_default='', nullable=False),
    sa.Column('coda_spiegazione', sa.String(length=60), server_default='', nullable=False),
    sa.Column('nota', sa.Text(), nullable=True),
    sa.CheckConstraint("formato IN ('kg', 'pct', 'mult', 'int', 'int1', 'dec', 'permin')", name=op.f('ck_derivata_formato')),
    sa.CheckConstraint('tetto IS NULL OR tetto >= 0', name=op.f('ck_derivata_tetto')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_derivata')),
    sa.UniqueConstraint('chiave', name=op.f('uq_derivata_chiave')),
    sqlite_autoincrement=True
    )
    op.create_table('fascia_vita',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=60), nullable=False),
    sa.Column('soglia', sa.Float(), nullable=False),
    sa.CheckConstraint('soglia >= 0 AND soglia <= 100', name=op.f('ck_fascia_vita_soglia')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_fascia_vita')),
    sa.UniqueConstraint('soglia', name=op.f('uq_fascia_vita_soglia')),
    sqlite_autoincrement=True
    )
    op.create_table('formula',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('base', sa.Float(), server_default='0', nullable=False),
    sa.Column('fonte', sa.String(length=80), server_default='Regole', nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_formula'))
    )
    op.create_table('issues',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('sev', sa.String(length=10), nullable=False),
    sa.Column('resolved', sa.Boolean(), nullable=False),
    sa.Column('decision', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_issues'))
    )
    op.create_table('mezzo_viaggio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=60), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_mezzo_viaggio')),
    sa.UniqueConstraint('nome', name=op.f('uq_mezzo_viaggio_nome')),
    sqlite_autoincrement=True
    )
    op.create_table('portatore',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=10), nullable=False),
    sa.CheckConstraint("tipo IN ('pg', 'npc', 'creatura')", name=op.f('ck_portatore_tipo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_portatore')),
    sqlite_autoincrement=True
    )
    op.create_table('regola',
    sa.Column('chiave', sa.String(length=40), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.CheckConstraint('valore >= 0', name=op.f('ck_regola_valore')),
    sa.PrimaryKeyConstraint('chiave', name=op.f('pk_regola'))
    )
    op.create_table('revoked_tokens',
    sa.Column('jti', sa.String(length=64), nullable=False),
    sa.Column('exp', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('jti', name=op.f('pk_revoked_tokens'))
    )
    with op.batch_alter_table('revoked_tokens', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_revoked_tokens_exp'), ['exp'], unique=False)

    op.create_table('sessione_tavolo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('numero', sa.Integer(), nullable=False),
    sa.Column('ora_inizio', sa.Integer(), nullable=True),
    sa.Column('presenza_dichiarata', sa.Boolean(), server_default='0', nullable=False),
    sa.CheckConstraint('numero >= 1', name=op.f('ck_sessione_tavolo_numero')),
    sa.CheckConstraint('ora_inizio IS NULL OR ora_inizio >= 0', name=op.f('ck_sessione_tavolo_ora_inizio')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sessione_tavolo')),
    sa.UniqueConstraint('numero', name=op.f('uq_sessione_tavolo_numero')),
    sqlite_autoincrement=True
    )
    op.create_table('tabella_nomi',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('righe', sa.JSON(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tabella_nomi')),
    sa.UniqueConstraint('chiave', name=op.f('uq_tabella_nomi_chiave')),
    sqlite_autoincrement=True
    )
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('username', sa.String(length=50), nullable=False),
    sa.Column('password_hash', sa.String(length=100), nullable=False),
    sa.Column('display_name', sa.String(length=100), nullable=False),
    sa.Column('role', sa.String(length=10), nullable=False),
    sa.Column('token_version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('active', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('must_change_password', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('last_login_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users'))
    )
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_users_username'), ['username'], unique=True)

    op.create_table('invito',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('segreto_hash', sa.String(length=64), nullable=False),
    sa.Column('nome_suggerito', sa.String(length=100), server_default='', nullable=False),
    sa.Column('creato_da', sa.Integer(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.Column('scade_at', sa.DateTime(), nullable=False),
    sa.Column('usato_at', sa.DateTime(), nullable=True),
    sa.Column('account_id', sa.Integer(), nullable=True),
    sa.Column('ritirato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('usato_at IS NULL OR ritirato_at IS NULL', name=op.f('ck_invito_stato')),
    sa.ForeignKeyConstraint(['account_id'], ['users.id'], name=op.f('fk_invito_account_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['creato_da'], ['users.id'], name=op.f('fk_invito_creato_da_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_invito')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('invito', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_invito_account_id'), ['account_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_invito_segreto_hash'), ['segreto_hash'], unique=True)

    op.create_table('regola_cambio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=False),
    sa.Column('prima', sa.Float(), nullable=True),
    sa.Column('dopo', sa.Float(), nullable=False),
    sa.Column('utente_id', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_regola_cambio_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['utente_id'], ['users.id'], name=op.f('fk_regola_cambio_utente_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regola_cambio')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regola_cambio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regola_cambio_chiave'), ['chiave'], unique=False)
        batch_op.create_index(batch_op.f('ix_regola_cambio_sessione_id'), ['sessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regola_cambio_utente_id'), ['utente_id'], unique=False)

    op.create_table('rientro',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('segreto_hash', sa.String(length=64), nullable=False),
    sa.Column('account_id', sa.Integer(), nullable=False),
    sa.Column('creato_da', sa.Integer(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.Column('scade_at', sa.DateTime(), nullable=False),
    sa.Column('usato_at', sa.DateTime(), nullable=True),
    sa.Column('ritirato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('usato_at IS NULL OR ritirato_at IS NULL', name=op.f('ck_rientro_stato')),
    sa.ForeignKeyConstraint(['account_id'], ['users.id'], name=op.f('fk_rientro_account_id_users'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['creato_da'], ['users.id'], name=op.f('fk_rientro_creato_da_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rientro')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('rientro', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_rientro_account_id'), ['account_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_rientro_segreto_hash'), ['segreto_hash'], unique=True)

    op.create_table('tempo_vissuto',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('ora', sa.Integer(), nullable=False),
    sa.Column('in_conta', sa.Boolean(), server_default='1', nullable=False),
    sa.CheckConstraint('ora >= 0', name=op.f('ck_tempo_vissuto_ora')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_tempo_vissuto_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tempo_vissuto')),
    sa.UniqueConstraint('portatore_id', name=op.f('uq_tempo_vissuto_portatore_id')),
    sqlite_autoincrement=True
    )
    op.create_table('voce',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=20), nullable=False),
    sa.Column('sottotipo', sa.String(length=20), server_default='', nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('nome_norm', sa.String(length=120), nullable=False),
    sa.Column('descrizione', sa.Text(), nullable=True),
    sa.Column('stato', sa.String(length=12), server_default='abbozzo', nullable=False),
    sa.Column('creata_da', sa.Integer(), nullable=True),
    sa.Column('x_ciclo', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.CheckConstraint("stato IN ('abbozzo', 'definita', 'archiviata')", name=op.f('ck_voce_stato')),
    sa.CheckConstraint("tipo IN ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza', 'titolo', 'creatura', 'dominio', 'categoria_skill', 'categoria_oggetto', 'oggetto', 'regno', 'forma_governo', 'tipo_possedimento', 'tipo_relazione', 'legge_successione', 'misura', 'piano', 'tipo_organizzazione', 'scala_reputazione', 'etichetta', 'calendario', 'preset', 'spunto', 'tipo_legame', 'dotazione', 'rarita', 'slot', 'ambiente', 'categoria_bottino', 'modo_acquisizione', 'rapporto_razze')", name=op.f('ck_voce_tipo')),
    sa.ForeignKeyConstraint(['creata_da'], ['users.id'], name=op.f('fk_voce_creata_da_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_voce')),
    sa.UniqueConstraint('id', 'sottotipo', name=op.f('uq_voce_id_sottotipo')),
    sa.UniqueConstraint('tipo', 'sottotipo', 'nome_norm', name=op.f('uq_voce_tipo_sottotipo_nome_norm')),
    sqlite_autoincrement=True
    )
    op.create_table('ambiente',
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_ambiente_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_ambiente'))
    )
    op.create_table('avviso_combinazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('altra_id', sa.Integer(), nullable=True),
    sa.Column('testo', sa.Text(), nullable=False),
    sa.CheckConstraint('altra_id IS NULL OR altra_id <> voce_id', name=op.f('ck_avviso_combinazione_combinazione')),
    sa.ForeignKeyConstraint(['altra_id'], ['voce.id'], name=op.f('fk_avviso_combinazione_altra_id_voce'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_avviso_combinazione_voce_id_voce'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_avviso_combinazione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('avviso_combinazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_avviso_combinazione_altra_id'), ['altra_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_avviso_combinazione_voce_id'), ['voce_id'], unique=False)

    op.create_table('calendario',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('principale', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('rapporto_num', sa.Integer(), server_default='1', nullable=False),
    sa.Column('rapporto_den', sa.Integer(), server_default='1', nullable=False),
    sa.Column('inizio_anno', sa.Integer(), server_default='0', nullable=False),
    sa.Column('inizio_giorno', sa.Integer(), server_default='0', nullable=False),
    sa.Column('inizio_secondi', sa.Integer(), server_default='0', nullable=False),
    sa.Column('settimana_scarto', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint('inizio_anno >= 0 AND inizio_giorno >= 0 AND inizio_secondi >= 0 AND inizio_secondi < 86400', name=op.f('ck_calendario_inizio')),
    sa.CheckConstraint('rapporto_num >= 1 AND rapporto_den >= 1', name=op.f('ck_calendario_rapporto')),
    sa.CheckConstraint('settimana_scarto >= 0', name=op.f('ck_calendario_settimana_scarto')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_calendario_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_calendario'))
    )
    op.create_table('categoria_bottino',
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_categoria_bottino_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_categoria_bottino'))
    )
    op.create_table('categoria_oggetto',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_categoria_oggetto_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_categoria_oggetto'))
    )
    op.create_table('categoria_skill',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('primo_grado', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_categoria_skill_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_categoria_skill'))
    )
    op.create_table('contesto',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_contesto_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_contesto'))
    )
    op.create_table('dominio',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('genitore_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['genitore_id'], ['dominio.voce_id'], name=op.f('fk_dominio_genitore_id_dominio')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_dominio_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_dominio'))
    )
    with op.batch_alter_table('dominio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_dominio_genitore_id'), ['genitore_id'], unique=False)

    op.create_table('misura_modificatore',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('fonte_id', sa.Integer(), nullable=False),
    sa.Column('misura_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=10), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.CheckConstraint("tipo IN ('somma', 'aumenta')", name=op.f('ck_misura_modificatore_tipo')),
    sa.ForeignKeyConstraint(['fonte_id'], ['voce.id'], name=op.f('fk_misura_modificatore_fonte_id_voce')),
    sa.ForeignKeyConstraint(['misura_id'], ['voce.id'], name=op.f('fk_misura_modificatore_misura_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_misura_modificatore')),
    sa.UniqueConstraint('fonte_id', 'misura_id', 'tipo', name=op.f('uq_misura_modificatore_fonte_id_misura_id_tipo')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('misura_modificatore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_misura_modificatore_fonte_id'), ['fonte_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_misura_modificatore_misura_id'), ['misura_id'], unique=False)

    op.create_table('modo_acquisizione',
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_modo_acquisizione_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_modo_acquisizione'))
    )
    op.create_table('preset',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('eredita_id', sa.Integer(), nullable=True),
    sa.Column('aspetto_id', sa.Integer(), nullable=True),
    sa.Column('dati', sa.JSON(), nullable=False),
    sa.Column('fonti', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['aspetto_id'], ['voce.id'], name=op.f('fk_preset_aspetto_id_voce')),
    sa.ForeignKeyConstraint(['eredita_id'], ['preset.voce_id'], name=op.f('fk_preset_eredita_id_preset'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_preset_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_preset'))
    )
    with op.batch_alter_table('preset', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_preset_aspetto_id'), ['aspetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_preset_eredita_id'), ['eredita_id'], unique=False)

    op.create_table('rapporto_razze',
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_rapporto_razze_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_rapporto_razze'))
    )
    op.create_table('rarita',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=20), nullable=False),
    sa.Column('ordine', sa.Integer(), nullable=False),
    sa.Column('arma_base_min', sa.Float(), server_default='0', nullable=False),
    sa.Column('arma_base_max', sa.Float(), nullable=True),
    sa.Column('molt_creatura', sa.Float(), server_default='1', nullable=False),
    sa.Column('fino_al_livello', sa.Integer(), nullable=True),
    sa.Column('valore_oggetto', sa.Float(), nullable=True),
    sa.CheckConstraint('arma_base_max IS NULL OR arma_base_max >= arma_base_min', name=op.f('ck_rarita_arma_base_max')),
    sa.CheckConstraint('arma_base_min >= 0', name=op.f('ck_rarita_arma_base_min')),
    sa.CheckConstraint('fino_al_livello IS NULL OR fino_al_livello >= 0', name=op.f('ck_rarita_fino_al_livello')),
    sa.CheckConstraint('molt_creatura >= 0', name=op.f('ck_rarita_molt_creatura')),
    sa.CheckConstraint('ordine >= 1', name=op.f('ck_rarita_ordine')),
    sa.CheckConstraint('valore_oggetto IS NULL OR valore_oggetto >= 0', name=op.f('ck_rarita_valore_oggetto')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_rarita_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_rarita')),
    sa.UniqueConstraint('chiave', name=op.f('uq_rarita_chiave'))
    )
    op.create_table('razza',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('di_partenza', sa.Boolean(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_razza_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_razza'))
    )
    with op.batch_alter_table('razza', schema=None) as batch_op:
        batch_op.create_index('uq_razza_di_partenza', ['di_partenza'], unique=True, sqlite_where=sa.column('di_partenza', sa.Boolean).is_(True))

    op.create_table('risorsa',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('codice', sa.String(length=10), nullable=False),
    sa.Column('colore', sa.String(length=20), server_default='', nullable=False),
    sa.Column('formula_max_id', sa.Integer(), nullable=False),
    sa.Column('aspetto', sa.String(length=8), server_default='barra', nullable=False),
    sa.CheckConstraint("aspetto IN ('barra', 'tacche')", name=op.f('ck_risorsa_aspetto')),
    sa.ForeignKeyConstraint(['formula_max_id'], ['formula.id'], name=op.f('fk_risorsa_formula_max_id_formula')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_risorsa_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_risorsa')),
    sa.UniqueConstraint('codice', name=op.f('uq_risorsa_codice'))
    )
    op.create_table('scala_reputazione',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('bersaglio', sa.String(length=20), nullable=False),
    sa.Column('tipo_organizzazione_id', sa.Integer(), nullable=True),
    sa.Column('portata', sa.Integer(), nullable=False),
    sa.CheckConstraint("bersaglio IN ('png', 'dio', 'organizzazione', 'affinita')", name=op.f('ck_scala_reputazione_bersaglio')),
    sa.CheckConstraint("tipo_organizzazione_id IS NULL OR bersaglio = 'organizzazione'", name=op.f('ck_scala_reputazione_tipo')),
    sa.CheckConstraint('portata >= 1', name=op.f('ck_scala_reputazione_portata')),
    sa.ForeignKeyConstraint(['tipo_organizzazione_id'], ['voce.id'], name=op.f('fk_scala_reputazione_tipo_organizzazione_id_voce'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_scala_reputazione_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_scala_reputazione')),
    sa.UniqueConstraint('bersaglio', 'tipo_organizzazione_id', name=op.f('uq_scala_reputazione_bersaglio_tipo_organizzazione_id'))
    )
    with op.batch_alter_table('scala_reputazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_scala_reputazione_tipo_organizzazione_id'), ['tipo_organizzazione_id'], unique=False)

    op.create_table('sfera',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('codice', sa.String(length=40), nullable=False),
    sa.Column('elemento', sa.String(length=40), server_default='', nullable=False),
    sa.Column('note_gradi', sa.Text(), nullable=True),
    sa.Column('compat_predefinita', sa.String(length=1), server_default='N', nullable=False),
    sa.Column('nota_compat', sa.Text(), nullable=True),
    sa.Column('metamagia_nome', sa.String(length=80), nullable=True),
    sa.Column('metamagia_testo', sa.Text(), nullable=True),
    sa.CheckConstraint("compat_predefinita IN ('S', 'N', 'W', 'D')", name=op.f('ck_sfera_compat_predefinita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_sfera_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_sfera')),
    sa.UniqueConstraint('codice', name=op.f('uq_sfera_codice'))
    )
    op.create_table('slot',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=20), nullable=False),
    sa.Column('lato', sa.String(length=10), server_default='bottom', nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint("lato IN ('left', 'right', 'bottom')", name=op.f('ck_slot_lato')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_slot_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_slot')),
    sa.UniqueConstraint('chiave', name=op.f('uq_slot_chiave'))
    )
    op.create_table('statistica',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('codice', sa.String(length=10), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_statistica_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_statistica')),
    sa.UniqueConstraint('codice', name=op.f('uq_statistica_codice'))
    )
    op.create_table('status',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('parent_id', sa.Integer(), nullable=True),
    sa.Column('unibile', sa.Boolean(), nullable=True),
    sa.Column('priorita', sa.Integer(), nullable=True),
    sa.Column('eccezione_priorita', sa.Integer(), nullable=True),
    sa.Column('polarita', sa.String(length=8), server_default='neutro', nullable=False),
    sa.Column('durata_suggerita_s', sa.Integer(), nullable=True),
    sa.Column('durata_suggerita_origine', sa.Boolean(), nullable=True),
    sa.Column('stack_max', sa.Integer(), nullable=True),
    sa.Column('soglia', sa.Integer(), nullable=True),
    sa.Column('diventa_id', sa.Integer(), nullable=True),
    sa.Column('dispellabile', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('tipo_danno_sistema', sa.String(length=8), nullable=True),
    sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("polarita IN ('buono', 'cattivo', 'neutro')", name=op.f('ck_status_polarita')),
    sa.CheckConstraint("tipo_danno_sistema IS NULL OR tipo_danno_sistema IN ('fisico', 'magico', 'puro')", name=op.f('ck_status_tipo_danno_sistema')),
    sa.CheckConstraint('diventa_id IS NULL OR diventa_id <> voce_id', name=op.f('ck_status_diventa')),
    sa.CheckConstraint('diventa_id IS NULL OR soglia IS NOT NULL', name=op.f('ck_status_diventa_soglia')),
    sa.CheckConstraint('durata_suggerita_s IS NULL OR durata_suggerita_s >= 1', name=op.f('ck_status_durata')),
    sa.CheckConstraint('parent_id IS NULL OR parent_id <> voce_id', name=op.f('ck_status_genitore')),
    sa.CheckConstraint('soglia IS NULL OR soglia >= 1', name=op.f('ck_status_soglia')),
    sa.CheckConstraint('stack_max IS NULL OR stack_max >= 1', name=op.f('ck_status_stack_max')),
    sa.CheckConstraint('tipo_danno_sistema IS NULL OR tipo_danno_voce_id IS NULL', name=op.f('ck_status_tipo_danno')),
    sa.ForeignKeyConstraint(['diventa_id'], ['status.voce_id'], name=op.f('fk_status_diventa_id_status')),
    sa.ForeignKeyConstraint(['parent_id'], ['status.voce_id'], name=op.f('fk_status_parent_id_status')),
    sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name=op.f('fk_status_tipo_danno_voce_id_voce')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_status_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_status'))
    )
    with op.batch_alter_table('status', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_parent_id'), ['parent_id'], unique=False)

    op.create_table('tipo_legame',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('tono', sa.String(length=10), server_default='neutro', nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint("tono IN ('positivo', 'neutro', 'teso', 'negativo')", name=op.f('ck_tipo_legame_tono')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_tipo_legame_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_tipo_legame'))
    )
    op.create_table('tipo_possedimento',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('emerge_da_id', sa.Integer(), nullable=True),
    sa.Column('emerge_soglia', sa.Integer(), nullable=True),
    sa.Column('portata', sa.Float(), nullable=True),
    sa.CheckConstraint('(emerge_da_id IS NULL) = (emerge_soglia IS NULL)', name=op.f('ck_tipo_possedimento_emerge')),
    sa.CheckConstraint('emerge_soglia IS NULL OR emerge_soglia >= 1', name=op.f('ck_tipo_possedimento_emerge_soglia')),
    sa.CheckConstraint('portata IS NULL OR portata >= 0', name=op.f('ck_tipo_possedimento_portata')),
    sa.ForeignKeyConstraint(['emerge_da_id'], ['tipo_possedimento.voce_id'], name=op.f('fk_tipo_possedimento_emerge_da_id_tipo_possedimento')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_tipo_possedimento_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_tipo_possedimento'))
    )
    op.create_table('voce_alias',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('testo', sa.String(length=120), nullable=False),
    sa.Column('testo_norm', sa.String(length=120), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_voce_alias_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_voce_alias')),
    sa.UniqueConstraint('testo_norm', 'voce_id', name=op.f('uq_voce_alias_testo_norm_voce_id'))
    )
    with op.batch_alter_table('voce_alias', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_voce_alias_testo_norm'), ['testo_norm'], unique=False)
        batch_op.create_index(batch_op.f('ix_voce_alias_voce_id'), ['voce_id'], unique=False)

    op.create_table('voce_etichetta',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('etichetta_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['etichetta_id'], ['voce.id'], name=op.f('fk_voce_etichetta_etichetta_id_voce'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_voce_etichetta_voce_id_voce'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('voce_id', 'etichetta_id', name=op.f('pk_voce_etichetta'))
    )
    with op.batch_alter_table('voce_etichetta', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_voce_etichetta_etichetta_id'), ['etichetta_id'], unique=False)

    op.create_table('voce_flag',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('flag', sa.String(length=40), nullable=False),
    sa.Column('valore', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_voce_flag_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', 'flag', name=op.f('pk_voce_flag'))
    )
    op.create_table('calendario_era',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('calendario_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=80), nullable=False),
    sa.Column('dall_anno', sa.Integer(), nullable=False),
    sa.Column('all_anno', sa.Integer(), nullable=True),
    sa.CheckConstraint('dall_anno >= 0 AND (all_anno IS NULL OR all_anno > dall_anno)', name=op.f('ck_calendario_era_anni')),
    sa.ForeignKeyConstraint(['calendario_id'], ['calendario.voce_id'], name=op.f('fk_calendario_era_calendario_id_calendario'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calendario_era')),
    sa.UniqueConstraint('calendario_id', 'dall_anno', name=op.f('uq_calendario_era_calendario_id_dall_anno')),
    sa.UniqueConstraint('calendario_id', 'nome', name=op.f('uq_calendario_era_calendario_id_nome')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('calendario_era', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_calendario_era_calendario_id'), ['calendario_id'], unique=False)

    op.create_table('calendario_giorno',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('calendario_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=40), nullable=False),
    sa.CheckConstraint('ordine >= 0', name=op.f('ck_calendario_giorno_ordine')),
    sa.ForeignKeyConstraint(['calendario_id'], ['calendario.voce_id'], name=op.f('fk_calendario_giorno_calendario_id_calendario'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calendario_giorno')),
    sa.UniqueConstraint('calendario_id', 'nome', name=op.f('uq_calendario_giorno_calendario_id_nome')),
    sa.UniqueConstraint('calendario_id', 'ordine', name=op.f('uq_calendario_giorno_calendario_id_ordine')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('calendario_giorno', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_calendario_giorno_calendario_id'), ['calendario_id'], unique=False)

    op.create_table('calendario_luna',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('calendario_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=40), nullable=False),
    sa.Column('ciclo_giorni', sa.Float(), nullable=False),
    sa.Column('fase_zero', sa.Float(), server_default='0', nullable=False),
    sa.Column('fasi', sa.JSON(), nullable=True),
    sa.CheckConstraint('ciclo_giorni > 0', name=op.f('ck_calendario_luna_ciclo')),
    sa.CheckConstraint('fase_zero >= 0 AND fase_zero < 1', name=op.f('ck_calendario_luna_fase_zero')),
    sa.ForeignKeyConstraint(['calendario_id'], ['calendario.voce_id'], name=op.f('fk_calendario_luna_calendario_id_calendario'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calendario_luna')),
    sa.UniqueConstraint('calendario_id', 'nome', name=op.f('uq_calendario_luna_calendario_id_nome')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('calendario_luna', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_calendario_luna_calendario_id'), ['calendario_id'], unique=False)

    op.create_table('calendario_mese',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('calendario_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=40), nullable=False),
    sa.Column('giorni', sa.Integer(), nullable=False),
    sa.CheckConstraint('giorni >= 1 AND giorni <= 1000', name=op.f('ck_calendario_mese_giorni')),
    sa.CheckConstraint('ordine >= 0', name=op.f('ck_calendario_mese_ordine')),
    sa.ForeignKeyConstraint(['calendario_id'], ['calendario.voce_id'], name=op.f('fk_calendario_mese_calendario_id_calendario'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calendario_mese')),
    sa.UniqueConstraint('calendario_id', 'nome', name=op.f('uq_calendario_mese_calendario_id_nome')),
    sa.UniqueConstraint('calendario_id', 'ordine', name=op.f('uq_calendario_mese_calendario_id_ordine')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('calendario_mese', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_calendario_mese_calendario_id'), ['calendario_id'], unique=False)

    op.create_table('categoria_oggetto_genitore',
    sa.Column('categoria_id', sa.Integer(), nullable=False),
    sa.Column('genitore_id', sa.Integer(), nullable=False),
    sa.CheckConstraint('categoria_id <> genitore_id', name=op.f('ck_categoria_oggetto_genitore_distinti')),
    sa.ForeignKeyConstraint(['categoria_id'], ['categoria_oggetto.voce_id'], name=op.f('fk_categoria_oggetto_genitore_categoria_id_categoria_oggetto'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['genitore_id'], ['categoria_oggetto.voce_id'], name=op.f('fk_categoria_oggetto_genitore_genitore_id_categoria_oggetto'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('categoria_id', 'genitore_id', name=op.f('pk_categoria_oggetto_genitore'))
    )
    with op.batch_alter_table('categoria_oggetto_genitore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_categoria_oggetto_genitore_genitore_id'), ['genitore_id'], unique=False)

    op.create_table('classe',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('parent_id', sa.Integer(), nullable=True),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('scelta_creazione', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('ruolo', sa.String(length=40), server_default='', nullable=False),
    sa.Column('atmosfera', sa.String(length=200), server_default='', nullable=False),
    sa.Column('adatto_a', sa.String(length=200), server_default='', nullable=False),
    sa.Column('colore', sa.String(length=7), server_default='', nullable=False),
    sa.Column('icona', sa.String(length=20), server_default='', nullable=False),
    sa.CheckConstraint('parent_id IS NULL OR parent_id <> voce_id', name=op.f('ck_classe_non_se_stessa')),
    sa.ForeignKeyConstraint(['parent_id'], ['classe.voce_id'], name=op.f('fk_classe_parent_id_classe')),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_classe_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_classe_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_classe'))
    )
    with op.batch_alter_table('classe', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_classe_parent_id'), ['parent_id'], unique=False)

    op.create_table('creatura',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('livello_base', sa.Integer(), nullable=True),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('taglia', sa.String(length=20), nullable=True),
    sa.CheckConstraint("taglia IS NULL OR taglia IN ('Fragile', 'Normale', 'Robusta')", name=op.f('ck_creatura_taglia')),
    sa.CheckConstraint('livello_base IS NULL OR livello_base >= 0', name=op.f('ck_creatura_livello_base')),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_creatura_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_creatura_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_creatura'))
    )
    op.create_table('dio',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=False),
    sa.Column('dominio_id', sa.Integer(), nullable=False),
    sa.Column('epiteto', sa.String(length=120), server_default='', nullable=False),
    sa.Column('tono', sa.Text(), server_default='', nullable=False),
    sa.Column('voti', sa.JSON(), nullable=False),
    sa.Column('affini', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['dominio_id'], ['dominio.voce_id'], name=op.f('fk_dio_dominio_id_dominio')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_dio_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_dio')),
    sa.UniqueConstraint('chiave', name=op.f('uq_dio_chiave'))
    )
    with op.batch_alter_table('dio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_dio_dominio_id'), ['dominio_id'], unique=True)

    op.create_table('fascia_reputazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('scala_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=40), nullable=False),
    sa.Column('da', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['scala_id'], ['scala_reputazione.voce_id'], name=op.f('fk_fascia_reputazione_scala_id_scala_reputazione'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_fascia_reputazione')),
    sa.UniqueConstraint('scala_id', 'da', name=op.f('uq_fascia_reputazione_scala_id_da')),
    sa.UniqueConstraint('scala_id', 'nome', name=op.f('uq_fascia_reputazione_scala_id_nome')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('fascia_reputazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_fascia_reputazione_scala_id'), ['scala_id'], unique=False)

    op.create_table('fonte_statistica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('fonte_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.Column('vincolata', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('vale_se', sa.String(length=20), nullable=True),
    sa.CheckConstraint("vale_se IS NULL OR vale_se IN ('indossato', 'posseduto')", name=op.f('ck_fonte_statistica_vale_se')),
    sa.CheckConstraint('valore <> 0', name=op.f('ck_fonte_statistica_valore')),
    sa.ForeignKeyConstraint(['fonte_id'], ['voce.id'], name=op.f('fk_fonte_statistica_fonte_id_voce')),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_fonte_statistica_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_fonte_statistica')),
    sa.UniqueConstraint('fonte_id', 'statistica_id', name=op.f('uq_fonte_statistica_fonte_id_statistica_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('fonte_statistica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_fonte_statistica_fonte_id'), ['fonte_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_fonte_statistica_statistica_id'), ['statistica_id'], unique=False)

    op.create_table('formula_termine',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('formula_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=True),
    sa.Column('risorsa_max_id', sa.Integer(), nullable=True),
    sa.Column('moltiplicatore', sa.Float(), server_default='1', nullable=False),
    sa.Column('divisore', sa.Float(), server_default='1', nullable=False),
    sa.CheckConstraint('(statistica_id IS NULL) <> (risorsa_max_id IS NULL)', name=op.f('ck_formula_termine_riferimento')),
    sa.CheckConstraint('divisore <> 0', name=op.f('ck_formula_termine_divisore')),
    sa.ForeignKeyConstraint(['formula_id'], ['formula.id'], name=op.f('fk_formula_termine_formula_id_formula'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['risorsa_max_id'], ['risorsa.voce_id'], name=op.f('fk_formula_termine_risorsa_max_id_risorsa')),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_formula_termine_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_formula_termine'))
    )
    with op.batch_alter_table('formula_termine', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_formula_termine_formula_id'), ['formula_id'], unique=False)

    op.create_table('missione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('titolo', sa.String(length=120), nullable=False),
    sa.Column('rarita_id', sa.Integer(), nullable=False),
    sa.Column('livello_consigliato', sa.Integer(), nullable=True),
    sa.Column('descrizione', sa.Text(), nullable=True),
    sa.Column('origine_portatore_id', sa.Integer(), nullable=True),
    sa.Column('origine_nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('max_chiusure', sa.Integer(), nullable=True),
    sa.Column('max_per_titolare', sa.Integer(), nullable=True),
    sa.Column('pubblica', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('creata_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('livello_consigliato IS NULL OR livello_consigliato >= 1', name=op.f('ck_missione_livello_consigliato')),
    sa.CheckConstraint('max_chiusure IS NULL OR max_chiusure >= 1', name=op.f('ck_missione_max_chiusure')),
    sa.CheckConstraint('max_per_titolare IS NULL OR max_per_titolare >= 1', name=op.f('ck_missione_max_per_titolare')),
    sa.ForeignKeyConstraint(['origine_portatore_id'], ['portatore.id'], name=op.f('fk_missione_origine_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_missione_rarita_id_rarita')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_origine_portatore_id'), ['origine_portatore_id'], unique=False)

    op.create_table('pg_risorsa',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('risorsa_id', sa.Integer(), nullable=False),
    sa.Column('attuale', sa.Float(), nullable=True),
    sa.Column('massimo', sa.Float(), nullable=True),
    sa.CheckConstraint('massimo IS NULL OR massimo >= 0', name=op.f('ck_pg_risorsa_massimo')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_pg_risorsa_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name=op.f('fk_pg_risorsa_risorsa_id_risorsa')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_risorsa')),
    sa.UniqueConstraint('portatore_id', 'risorsa_id', name=op.f('uq_pg_risorsa_portatore_id_risorsa_id'))
    )
    with op.batch_alter_table('pg_risorsa', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_risorsa_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_risorsa_risorsa_id'), ['risorsa_id'], unique=False)

    op.create_table('pg_statistica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('iniziale', sa.Float(), server_default='0', nullable=False),
    sa.Column('creazione', sa.Float(), server_default='0', nullable=False),
    sa.Column('investiti', sa.Float(), server_default='0', nullable=False),
    sa.Column('levelup', sa.Float(), server_default='0', nullable=False),
    sa.Column('altro', sa.Float(), server_default='0', nullable=False),
    sa.Column('note', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_pg_statistica_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_pg_statistica_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_statistica')),
    sa.UniqueConstraint('portatore_id', 'statistica_id', name=op.f('uq_pg_statistica_portatore_id_statistica_id'))
    )
    with op.batch_alter_table('pg_statistica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_statistica_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_statistica_statistica_id'), ['statistica_id'], unique=False)

    op.create_table('preset_pezzo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('preset_id', sa.Integer(), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('elenco', sa.String(length=20), nullable=True),
    sa.Column('modo', sa.String(length=10), server_default='aggiungi', nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('gruppo', sa.String(length=40), nullable=True),
    sa.Column('peso', sa.Float(), nullable=True),
    sa.Column('probabilita', sa.Integer(), nullable=True),
    sa.Column('grado_min', sa.Integer(), nullable=True),
    sa.Column('grado_max', sa.Integer(), nullable=True),
    sa.Column('quantita_min', sa.Integer(), nullable=True),
    sa.Column('quantita_max', sa.Integer(), nullable=True),
    sa.CheckConstraint("modo IN ('aggiungi', 'solo', 'togli')", name=op.f('ck_preset_pezzo_modo')),
    sa.CheckConstraint('(grado_min IS NULL OR (grado_min >= 1 AND grado_min <= 10)) AND (grado_max IS NULL OR (grado_max >= 1 AND grado_max <= 10))', name=op.f('ck_preset_pezzo_grado')),
    sa.CheckConstraint('(quantita_min IS NULL OR quantita_min >= 0) AND (quantita_max IS NULL OR quantita_max >= 0)', name=op.f('ck_preset_pezzo_quantita')),
    sa.CheckConstraint('peso IS NULL OR peso >= 0', name=op.f('ck_preset_pezzo_peso')),
    sa.CheckConstraint('probabilita IS NULL OR (probabilita >= 0 AND probabilita <= 100)', name=op.f('ck_preset_pezzo_probabilita')),
    sa.ForeignKeyConstraint(['preset_id'], ['preset.voce_id'], name=op.f('fk_preset_pezzo_preset_id_preset'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_preset_pezzo_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_preset_pezzo')),
    sa.UniqueConstraint('preset_id', 'elenco', 'gruppo', 'modo', 'voce_id', name=op.f('uq_preset_pezzo_preset_id_elenco_gruppo_modo_voce_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('preset_pezzo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_preset_pezzo_preset_id'), ['preset_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_preset_pezzo_voce_id'), ['voce_id'], unique=False)

    op.create_table('risorsa_rigenerazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('risorsa_id', sa.Integer(), nullable=False),
    sa.Column('contesto_id', sa.Integer(), nullable=False),
    sa.Column('formula_id', sa.Integer(), nullable=False),
    sa.Column('ogni_secondi', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=True),
    sa.Column('etichetta', sa.String(length=120), nullable=True),
    sa.Column('unita', sa.String(length=40), server_default='', nullable=False),
    sa.CheckConstraint('ogni_secondi > 0', name=op.f('ck_risorsa_rigenerazione_ogni_secondi')),
    sa.ForeignKeyConstraint(['contesto_id'], ['contesto.voce_id'], name=op.f('fk_risorsa_rigenerazione_contesto_id_contesto')),
    sa.ForeignKeyConstraint(['formula_id'], ['formula.id'], name=op.f('fk_risorsa_rigenerazione_formula_id_formula')),
    sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name=op.f('fk_risorsa_rigenerazione_risorsa_id_risorsa')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_risorsa_rigenerazione')),
    sa.UniqueConstraint('chiave', name=op.f('uq_risorsa_rigenerazione_chiave')),
    sa.UniqueConstraint('risorsa_id', 'contesto_id', name=op.f('uq_risorsa_rigenerazione_risorsa_id_contesto_id'))
    )
    with op.batch_alter_table('risorsa_rigenerazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_risorsa_rigenerazione_contesto_id'), ['contesto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_risorsa_rigenerazione_risorsa_id'), ['risorsa_id'], unique=False)

    op.create_table('sfera_compatibilita',
    sa.Column('sfera_id', sa.Integer(), nullable=False),
    sa.Column('altra_id', sa.Integer(), nullable=False),
    sa.Column('giudizio', sa.String(length=1), nullable=False),
    sa.CheckConstraint("giudizio IN ('S', 'N', 'W', 'D')", name=op.f('ck_sfera_compatibilita_giudizio')),
    sa.CheckConstraint('sfera_id <> altra_id', name=op.f('ck_sfera_compatibilita_due_sfere')),
    sa.ForeignKeyConstraint(['altra_id'], ['sfera.voce_id'], name=op.f('fk_sfera_compatibilita_altra_id_sfera')),
    sa.ForeignKeyConstraint(['sfera_id'], ['sfera.voce_id'], name=op.f('fk_sfera_compatibilita_sfera_id_sfera')),
    sa.PrimaryKeyConstraint('sfera_id', 'altra_id', name=op.f('pk_sfera_compatibilita'))
    )
    with op.batch_alter_table('sfera_compatibilita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sfera_compatibilita_altra_id'), ['altra_id'], unique=False)

    op.create_table('status_alla_scadenza',
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('applica_status_id', sa.Integer(), nullable=False),
    sa.Column('durata_s', sa.Integer(), nullable=True),
    sa.Column('perenne', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('finche_origine', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('stack', sa.Integer(), server_default='1', nullable=False),
    sa.Column('valore', sa.Float(), server_default='0', nullable=False),
    sa.Column('probabilita', sa.Float(), server_default='100', nullable=False),
    sa.CheckConstraint('(durata_s IS NOT NULL) + perenne + finche_origine <= 1', name=op.f('ck_status_alla_scadenza_una_durata')),
    sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_status_alla_scadenza_durata')),
    sa.CheckConstraint('probabilita > 0 AND probabilita <= 100', name=op.f('ck_status_alla_scadenza_probabilita')),
    sa.CheckConstraint('stack >= 1', name=op.f('ck_status_alla_scadenza_stack')),
    sa.ForeignKeyConstraint(['applica_status_id'], ['status.voce_id'], name=op.f('fk_status_alla_scadenza_applica_status_id_status')),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_status_alla_scadenza_status_id_status'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('status_id', name=op.f('pk_status_alla_scadenza'))
    )
    with op.batch_alter_table('status_alla_scadenza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_alla_scadenza_applica_status_id'), ['applica_status_id'], unique=False)

    op.create_table('status_combinazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('status_a_id', sa.Integer(), nullable=False),
    sa.Column('status_b_id', sa.Integer(), nullable=False),
    sa.Column('risultato_id', sa.Integer(), nullable=True),
    sa.Column('creata_da', sa.Integer(), nullable=True),
    sa.CheckConstraint('status_a_id < status_b_id', name=op.f('ck_status_combinazione_ordine')),
    sa.ForeignKeyConstraint(['creata_da'], ['users.id'], name=op.f('fk_status_combinazione_creata_da_users')),
    sa.ForeignKeyConstraint(['risultato_id'], ['status.voce_id'], name=op.f('fk_status_combinazione_risultato_id_status')),
    sa.ForeignKeyConstraint(['status_a_id'], ['status.voce_id'], name=op.f('fk_status_combinazione_status_a_id_status')),
    sa.ForeignKeyConstraint(['status_b_id'], ['status.voce_id'], name=op.f('fk_status_combinazione_status_b_id_status')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_status_combinazione')),
    sa.UniqueConstraint('status_a_id', 'status_b_id', 'risultato_id', name=op.f('uq_status_combinazione_status_a_id_status_b_id_risultato_id'))
    )
    with op.batch_alter_table('status_combinazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_combinazione_status_a_id'), ['status_a_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_combinazione_status_b_id'), ['status_b_id'], unique=False)

    op.create_table('status_genitore',
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('genitore_id', sa.Integer(), nullable=False),
    sa.CheckConstraint('status_id <> genitore_id', name=op.f('ck_status_genitore_distinti')),
    sa.ForeignKeyConstraint(['genitore_id'], ['status.voce_id'], name=op.f('fk_status_genitore_genitore_id_status'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_status_genitore_status_id_status'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('status_id', 'genitore_id', name=op.f('pk_status_genitore'))
    )
    with op.batch_alter_table('status_genitore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_genitore_genitore_id'), ['genitore_id'], unique=False)

    op.create_table('talento',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_talento_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_talento_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_talento'))
    )
    op.create_table('titolo',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('unico', sa.Boolean(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_titolo_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_titolo_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_titolo'))
    )
    op.create_table('tratto_scatto',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('scatto_s', sa.Integer(), nullable=False),
    sa.CheckConstraint('scatto_s > 0', name=op.f('ck_tratto_scatto_scatto_s')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_tratto_scatto_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_tratto_scatto_status_id_status'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tratto_scatto')),
    sa.UniqueConstraint('portatore_id', 'status_id', name=op.f('uq_tratto_scatto_portatore_id_status_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('tratto_scatto', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_tratto_scatto_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tratto_scatto_status_id'), ['status_id'], unique=False)

    op.create_table('abilita',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('sottotipo', sa.String(length=20), nullable=False),
    sa.Column('dio_id', sa.Integer(), nullable=True),
    sa.Column('potenza_a', sa.Float(), nullable=True),
    sa.Column('potenza_b', sa.Float(), nullable=True),
    sa.Column('potenza_c', sa.Float(), nullable=True),
    sa.Column('mech', sa.JSON(), nullable=True),
    sa.Column('mech_versione', sa.Integer(), server_default='1', nullable=False),
    sa.Column('sfera_id', sa.Integer(), nullable=True),
    sa.Column('deriva_da_id', sa.Integer(), nullable=True),
    sa.Column('categoria_id', sa.Integer(), nullable=True),
    sa.Column('livello_lancio', sa.Integer(), nullable=True),
    sa.Column('efficacia', sa.Integer(), nullable=True),
    sa.Column('vale_usando_id', sa.Integer(), nullable=True),
    sa.Column('variante_di_id', sa.Integer(), nullable=True),
    sa.Column('costo_dalla_regola', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('ricarica_dalla_regola', sa.Boolean(), server_default='0', nullable=False),
    sa.CheckConstraint("(sottotipo = 'miracolo') = (dio_id IS NOT NULL)", name=op.f('ck_abilita_dio')),
    sa.CheckConstraint("sottotipo = 'skill' OR deriva_da_id IS NULL", name=op.f('ck_abilita_solo_skill')),
    sa.CheckConstraint("sottotipo IN ('incantesimo', 'miracolo', 'skill', 'passiva', 'attiva')", name=op.f('ck_abilita_sottotipo')),
    sa.CheckConstraint("variante_di_id IS NULL OR (sottotipo = 'incantesimo' AND variante_di_id <> voce_id)", name=op.f('ck_abilita_variante_di')),
    sa.CheckConstraint('deriva_da_id IS NULL OR deriva_da_id <> voce_id', name=op.f('ck_abilita_deriva')),
    sa.CheckConstraint('efficacia IS NULL OR efficacia >= 1', name=op.f('ck_abilita_efficacia')),
    sa.CheckConstraint('livello_lancio IS NULL OR livello_lancio >= 1', name=op.f('ck_abilita_livello_lancio')),
    sa.CheckConstraint('mech_versione >= 1', name=op.f('ck_abilita_mech_versione')),
    sa.CheckConstraint('potenza_c IS NULL OR potenza_c >= 0', name=op.f('ck_abilita_potenza_c')),
    sa.CheckConstraint('vale_usando_id IS NULL OR vale_usando_id <> voce_id', name=op.f('ck_abilita_vale_usando')),
    sa.ForeignKeyConstraint(['categoria_id'], ['categoria_skill.voce_id'], name=op.f('fk_abilita_categoria_id_categoria_skill')),
    sa.ForeignKeyConstraint(['deriva_da_id'], ['abilita.voce_id'], name=op.f('fk_abilita_deriva_da_id_abilita')),
    sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_abilita_dio_id_dio')),
    sa.ForeignKeyConstraint(['sfera_id'], ['sfera.voce_id'], name=op.f('fk_abilita_sfera_id_sfera')),
    sa.ForeignKeyConstraint(['vale_usando_id'], ['abilita.voce_id'], name=op.f('fk_abilita_vale_usando_id_abilita')),
    sa.ForeignKeyConstraint(['variante_di_id'], ['abilita.voce_id'], name=op.f('fk_abilita_variante_di_id_abilita')),
    sa.ForeignKeyConstraint(['voce_id', 'sottotipo'], ['voce.id', 'voce.sottotipo'], name=op.f('fk_abilita_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_abilita')),
    sa.UniqueConstraint('sfera_id', name=op.f('uq_abilita_sfera_id'))
    )
    with op.batch_alter_table('abilita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_abilita_categoria_id'), ['categoria_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_abilita_deriva_da_id'), ['deriva_da_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_abilita_dio_id'), ['dio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_abilita_vale_usando_id'), ['vale_usando_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_abilita_variante_di_id'), ['variante_di_id'], unique=False)

    op.create_table('devozione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('dio_id', sa.Integer(), nullable=False),
    sa.Column('acquisito_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_devozione_dio_id_dio')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_devozione_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_devozione')),
    sa.UniqueConstraint('portatore_id', 'dio_id', name=op.f('uq_devozione_portatore_id_dio_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('devozione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_devozione_dio_id'), ['dio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_devozione_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('dono_statistica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.Column('fonte_statistica_id', sa.Integer(), nullable=True),
    sa.Column('fonte_id', sa.Integer(), nullable=False),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['fonte_id'], ['voce.id'], name=op.f('fk_dono_statistica_fonte_id_voce')),
    sa.ForeignKeyConstraint(['fonte_statistica_id'], ['fonte_statistica.id'], name=op.f('fk_dono_statistica_fonte_statistica_id_fonte_statistica'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_dono_statistica_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_dono_statistica_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_dono_statistica')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('dono_statistica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_dono_statistica_fonte_id'), ['fonte_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_dono_statistica_fonte_statistica_id'), ['fonte_statistica_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_dono_statistica_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_dono_statistica_statistica_id'), ['statistica_id'], unique=False)

    op.create_table('missione_allegato',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('voce_id', sa.Integer(), nullable=True),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('nota', sa.String(length=200), server_default='', nullable=False),
    sa.CheckConstraint('(portatore_id IS NOT NULL) + (voce_id IS NOT NULL) = 1', name=op.f('ck_missione_allegato_entita')),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_missione_allegato_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_missione_allegato_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_missione_allegato_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_allegato')),
    sa.UniqueConstraint('missione_id', 'portatore_id', name=op.f('uq_missione_allegato_missione_id_portatore_id')),
    sa.UniqueConstraint('missione_id', 'voce_id', name=op.f('uq_missione_allegato_missione_id_voce_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_allegato', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_allegato_missione_id'), ['missione_id'], unique=False)

    op.create_table('npcs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('level', sa.Integer(), nullable=False),
    sa.Column('razza_id', sa.Integer(), nullable=True),
    sa.Column('place', sa.String(length=200), nullable=False),
    sa.Column('possedimento_id', sa.Integer(), nullable=True),
    sa.Column('si_trova_id', sa.Integer(), nullable=True),
    sa.Column('specie_id', sa.Integer(), nullable=True),
    sa.Column('role', sa.String(length=200), nullable=False),
    sa.Column('note', sa.Text(), server_default='', nullable=False),
    sa.Column('last', sa.Text(), nullable=False),
    sa.Column('secret', sa.Text(), nullable=False),
    sa.Column('history', sa.JSON(), nullable=False),
    sa.Column('dettaglio', sa.String(length=20), server_default='completa', nullable=False),
    sa.Column('scheda', sa.JSON(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_npcs_portatore_id_portatore')),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_npcs_possedimento_id_possedimento'), ondelete='SET NULL', use_alter=True),
    sa.ForeignKeyConstraint(['razza_id'], ['razza.voce_id'], name=op.f('fk_npcs_razza_id_razza')),
    sa.ForeignKeyConstraint(['si_trova_id'], ['possedimento.id'], name=op.f('fk_npcs_si_trova_id_possedimento'), ondelete='SET NULL', use_alter=True),
    sa.ForeignKeyConstraint(['specie_id'], ['creatura.voce_id'], name=op.f('fk_npcs_specie_id_creatura')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_npcs')),
    sa.UniqueConstraint('portatore_id', name=op.f('uq_npcs_portatore_id'))
    )
    with op.batch_alter_table('npcs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_npcs_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_npcs_razza_id'), ['razza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_npcs_si_trova_id'), ['si_trova_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_npcs_specie_id'), ['specie_id'], unique=False)

    op.create_table('pg_classe',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('classe_id', sa.Integer(), nullable=False),
    sa.Column('livello_ottenuta', sa.Integer(), server_default='1', nullable=False),
    sa.Column('acquisita_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('livello_ottenuta >= 1', name=op.f('ck_pg_classe_livello_ottenuta')),
    sa.ForeignKeyConstraint(['classe_id'], ['classe.voce_id'], name=op.f('fk_pg_classe_classe_id_classe')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_pg_classe_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_classe')),
    sa.UniqueConstraint('portatore_id', 'classe_id', name=op.f('uq_pg_classe_portatore_id_classe_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('pg_classe', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_classe_classe_id'), ['classe_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_classe_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('pg_talento',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('talento_id', sa.Integer(), nullable=False),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('acquisito_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_pg_talento_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_pg_talento_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['talento_id'], ['talento.voce_id'], name=op.f('fk_pg_talento_talento_id_talento')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_talento')),
    sa.UniqueConstraint('portatore_id', 'talento_id', name=op.f('uq_pg_talento_portatore_id_talento_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('pg_talento', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_talento_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_talento_talento_id'), ['talento_id'], unique=False)

    op.create_table('pg_titolo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('titolo_id', sa.Integer(), nullable=False),
    sa.Column('acquisito_at', sa.DateTime(), nullable=True),
    sa.Column('unico_blocco', sa.Integer(), nullable=True),
    sa.CheckConstraint('unico_blocco IS NULL OR unico_blocco = titolo_id', name=op.f('ck_pg_titolo_unico_blocco')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_pg_titolo_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['titolo_id'], ['titolo.voce_id'], name=op.f('fk_pg_titolo_titolo_id_titolo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_titolo')),
    sa.UniqueConstraint('portatore_id', 'titolo_id', name=op.f('uq_pg_titolo_portatore_id_titolo_id')),
    sa.UniqueConstraint('unico_blocco', name=op.f('uq_pg_titolo_unico_blocco')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('pg_titolo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_titolo_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_titolo_titolo_id'), ['titolo_id'], unique=False)

    op.create_table('specie_statistica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('creatura_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=False),
    sa.Column('base', sa.Float(), server_default='0', nullable=False),
    sa.Column('crescita', sa.Float(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['creatura_id'], ['creatura.voce_id'], name=op.f('fk_specie_statistica_creatura_id_creatura'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_specie_statistica_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_specie_statistica')),
    sa.UniqueConstraint('creatura_id', 'statistica_id', name=op.f('uq_specie_statistica_creatura_id_statistica_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('specie_statistica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_specie_statistica_creatura_id'), ['creatura_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_specie_statistica_statistica_id'), ['statistica_id'], unique=False)

    op.create_table('abilita_dato',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('comportamento', sa.String(length=40), nullable=False),
    sa.Column('ogni_tipo', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('tipo_danno_sistema', sa.String(length=8), nullable=True),
    sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
    sa.Column('statistica_id', sa.Integer(), nullable=True),
    sa.Column('status_id', sa.Integer(), nullable=True),
    sa.Column('abilita_indicata_id', sa.Integer(), nullable=True),
    sa.Column('campo_visione', sa.String(length=20), nullable=True),
    sa.Column('grado_visione', sa.Integer(), nullable=True),
    sa.Column('derivata_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("campo_visione IS NULL OR campo_visione IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame')", name=op.f('ck_abilita_dato_campo_visione')),
    sa.CheckConstraint("ogni_tipo = 0 OR comportamento = 'resistenza'", name=op.f('ck_abilita_dato_ogni_tipo')),
    sa.CheckConstraint("tipo_danno_sistema IS NULL OR tipo_danno_sistema IN ('fisico', 'magico', 'puro')", name=op.f('ck_abilita_dato_tipo_danno_sistema')),
    sa.CheckConstraint('(campo_visione IS NULL) = (grado_visione IS NULL)', name=op.f('ck_abilita_dato_visione_con_grado')),
    sa.CheckConstraint('(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) + (statistica_id IS NOT NULL) + (derivata_id IS NOT NULL) + (status_id IS NOT NULL) + (abilita_indicata_id IS NOT NULL) + (campo_visione IS NOT NULL) = 1', name=op.f('ck_abilita_dato_un_dato')),
    sa.CheckConstraint('grado_visione IS NULL OR grado_visione BETWEEN 0 AND 4', name=op.f('ck_abilita_dato_grado_visione')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_abilita_dato_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['abilita_indicata_id'], ['abilita.voce_id'], name=op.f('fk_abilita_dato_abilita_indicata_id_abilita')),
    sa.ForeignKeyConstraint(['derivata_id'], ['derivata.id'], name=op.f('fk_abilita_dato_derivata_id_derivata')),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_abilita_dato_statistica_id_statistica')),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_abilita_dato_status_id_status')),
    sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name=op.f('fk_abilita_dato_tipo_danno_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_abilita_dato')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('abilita_dato', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_abilita_dato_abilita_id'), ['abilita_id'], unique=False)

    op.create_table('abilita_genitore',
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('genitore_id', sa.Integer(), nullable=False),
    sa.CheckConstraint('abilita_id <> genitore_id', name=op.f('ck_abilita_genitore_distinti')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_abilita_genitore_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['genitore_id'], ['abilita.voce_id'], name=op.f('fk_abilita_genitore_genitore_id_abilita'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('abilita_id', 'genitore_id', name=op.f('pk_abilita_genitore'))
    )
    with op.batch_alter_table('abilita_genitore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_abilita_genitore_genitore_id'), ['genitore_id'], unique=False)

    op.create_table('aggiunta_status',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('aggiunge_status_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), nullable=True),
    sa.CheckConstraint('status_id <> aggiunge_status_id', name=op.f('ck_aggiunta_status_distinti')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_aggiunta_status_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['aggiunge_status_id'], ['status.voce_id'], name=op.f('fk_aggiunta_status_aggiunge_status_id_status'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_aggiunta_status_status_id_status'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_aggiunta_status')),
    sa.UniqueConstraint('abilita_id', 'status_id', 'aggiunge_status_id', name=op.f('uq_aggiunta_status_abilita_id_status_id_aggiunge_status_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('aggiunta_status', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_aggiunta_status_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_aggiunta_status_aggiunge_status_id'), ['aggiunge_status_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_aggiunta_status_status_id'), ['status_id'], unique=False)

    op.create_table('eccezione_status',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('priorita', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_eccezione_status_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_eccezione_status_status_id_status'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_eccezione_status')),
    sa.UniqueConstraint('abilita_id', 'status_id', name=op.f('uq_eccezione_status_abilita_id_status_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('eccezione_status', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_eccezione_status_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_eccezione_status_status_id'), ['status_id'], unique=False)

    op.create_table('incantesimo_sfera',
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('sfera_id', sa.Integer(), nullable=False),
    sa.Column('grado_richiesto', sa.Integer(), nullable=True),
    sa.CheckConstraint('grado_richiesto IS NULL OR grado_richiesto >= 1', name=op.f('ck_incantesimo_sfera_grado')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_incantesimo_sfera_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['sfera_id'], ['sfera.voce_id'], name=op.f('fk_incantesimo_sfera_sfera_id_sfera')),
    sa.PrimaryKeyConstraint('abilita_id', 'sfera_id', name=op.f('pk_incantesimo_sfera'))
    )
    with op.batch_alter_table('incantesimo_sfera', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_incantesimo_sfera_sfera_id'), ['sfera_id'], unique=False)

    op.create_table('modificatore',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('bersaglio_tipo', sa.String(length=20), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=True),
    sa.Column('statistica_id', sa.Integer(), nullable=True),
    sa.Column('risorsa_id', sa.Integer(), nullable=True),
    sa.Column('status_id', sa.Integer(), nullable=True),
    sa.Column('parametro', sa.String(length=40), nullable=True),
    sa.Column('tipo', sa.String(length=10), nullable=False),
    sa.Column('valore', sa.Float(), nullable=True),
    sa.Column('fattore_intensita', sa.Float(), nullable=True),
    sa.Column('contro_etichetta_id', sa.Integer(), nullable=True),
    sa.Column('derivata_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'derivata' AND derivata_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL) OR (bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL) OR (bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL AND parametro IN ('fattore', 'divisore') AND risorsa_id IS NULL AND derivata_id IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'tempo_lancio' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'rigenerazione' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL)", name=op.f('ck_modificatore_bersaglio')),
    sa.CheckConstraint("bersaglio_tipo IN ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica', 'costo', 'intensita_status', 'contributo', 'rischio_backlash', 'tempo_lancio', 'rigenerazione')", name=op.f('ck_modificatore_bersaglio_tipo')),
    sa.CheckConstraint("status_id IS NULL OR bersaglio_tipo = 'intensita_status'", name=op.f('ck_modificatore_status_id')),
    sa.CheckConstraint("tipo IN ('imposta', 'somma', 'aumenta', 'tetto')", name=op.f('ck_modificatore_tipo')),
    sa.CheckConstraint('fattore_intensita IS NULL OR valore IS NULL', name=op.f('ck_modificatore_fattore_intensita')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_modificatore_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['contro_etichetta_id'], ['voce.id'], name=op.f('fk_modificatore_contro_etichetta_id_voce')),
    sa.ForeignKeyConstraint(['derivata_id'], ['derivata.id'], name=op.f('fk_modificatore_derivata_id_derivata')),
    sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name=op.f('fk_modificatore_risorsa_id_risorsa')),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_modificatore_statistica_id_statistica')),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_modificatore_status_id_status')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_modificatore_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_modificatore')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('modificatore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_modificatore_voce_id'), ['voce_id'], unique=False)

    op.create_table('npc_preset',
    sa.Column('npc_id', sa.Integer(), nullable=False),
    sa.Column('preset_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_npc_preset_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['preset_id'], ['preset.voce_id'], name=op.f('fk_npc_preset_preset_id_preset'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('npc_id', 'preset_id', name=op.f('pk_npc_preset'))
    )
    with op.batch_alter_table('npc_preset', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_npc_preset_preset_id'), ['preset_id'], unique=False)

    op.create_table('npc_spunto',
    sa.Column('npc_id', sa.Integer(), nullable=False),
    sa.Column('elenco', sa.String(length=20), nullable=False),
    sa.Column('spunto_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_npc_spunto_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['spunto_id'], ['voce.id'], name=op.f('fk_npc_spunto_spunto_id_voce')),
    sa.PrimaryKeyConstraint('npc_id', 'elenco', 'spunto_id', name=op.f('pk_npc_spunto'))
    )
    with op.batch_alter_table('npc_spunto', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_npc_spunto_spunto_id'), ['spunto_id'], unique=False)

    op.create_table('oggetto',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), nullable=True),
    sa.Column('peso', sa.Float(), nullable=True),
    sa.Column('durabilita_max', sa.Integer(), nullable=True),
    sa.Column('impilabile', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('livello_richiesto', sa.Integer(), nullable=True),
    sa.Column('uso_id', sa.Integer(), nullable=True),
    sa.Column('uso_consuma', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('uso_vale_se', sa.String(length=20), nullable=True),
    sa.Column('uso_grado', sa.Integer(), nullable=True),
    sa.Column('uso_cariche', sa.Integer(), nullable=True),
    sa.Column('uso_ricarica_s', sa.Float(), nullable=True),
    sa.Column('slot_incantesimi', sa.Integer(), nullable=True),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('danno_base', sa.Float(), nullable=True),
    sa.Column('uso_valore', sa.Float(), nullable=True),
    sa.Column('uso_costo', sa.Boolean(), server_default='0', nullable=False),
    sa.CheckConstraint("uso_vale_se IS NULL OR uso_vale_se IN ('indossato', 'posseduto')", name=op.f('ck_oggetto_uso_vale_se_valori')),
    sa.CheckConstraint('(uso_id IS NULL) = (uso_vale_se IS NULL)', name=op.f('ck_oggetto_uso_vale_se')),
    sa.CheckConstraint('danno_base IS NULL OR danno_base >= 0', name=op.f('ck_oggetto_danno_base')),
    sa.CheckConstraint('durabilita_max IS NULL OR durabilita_max >= 1', name=op.f('ck_oggetto_durabilita_max')),
    sa.CheckConstraint('impilabile = 0 OR uso_cariche IS NULL', name=op.f('ck_oggetto_impilabile_cariche')),
    sa.CheckConstraint('livello_richiesto IS NULL OR livello_richiesto >= 1', name=op.f('ck_oggetto_livello_richiesto')),
    sa.CheckConstraint('peso IS NULL OR peso >= 0', name=op.f('ck_oggetto_peso')),
    sa.CheckConstraint('slot_incantesimi IS NULL OR slot_incantesimi >= 1', name=op.f('ck_oggetto_slot_incantesimi')),
    sa.CheckConstraint('uso_cariche IS NULL OR (uso_id IS NOT NULL AND uso_cariche >= 1)', name=op.f('ck_oggetto_uso_cariche')),
    sa.CheckConstraint('uso_grado IS NULL OR (uso_id IS NOT NULL AND uso_grado >= 1)', name=op.f('ck_oggetto_uso_grado')),
    sa.CheckConstraint('uso_ricarica_s IS NULL OR (uso_cariche IS NOT NULL AND uso_ricarica_s >= 1)', name=op.f('ck_oggetto_uso_ricarica_s')),
    sa.CheckConstraint('uso_valore IS NULL OR (uso_id IS NOT NULL AND uso_valore >= 0)', name=op.f('ck_oggetto_uso_valore')),
    sa.CheckConstraint('valore IS NULL OR valore >= 0', name=op.f('ck_oggetto_valore')),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_oggetto_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['uso_id'], ['abilita.voce_id'], name=op.f('fk_oggetto_uso_id_abilita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_oggetto_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_oggetto'))
    )
    with op.batch_alter_table('oggetto', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_oggetto_uso_id'), ['uso_id'], unique=False)

    op.create_table('passiva_spesa',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('scudo', sa.Float(), nullable=False),
    sa.CheckConstraint('scudo > 0', name=op.f('ck_passiva_spesa_scudo')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_passiva_spesa_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_passiva_spesa_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_passiva_spesa')),
    sa.UniqueConstraint('portatore_id', 'abilita_id', name=op.f('uq_passiva_spesa_portatore_id_abilita_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('passiva_spesa', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_passiva_spesa_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_passiva_spesa_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('png_alias',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('npc_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=100), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_png_alias_npc_id_npcs'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_png_alias')),
    sa.UniqueConstraint('npc_id', 'nome', name=op.f('uq_png_alias_npc_id_nome')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('png_alias', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_png_alias_npc_id'), ['npc_id'], unique=False)

    op.create_table('ricarica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('secondi', sa.Float(), server_default='0', nullable=False),
    sa.Column('lunga', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('usi', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint('secondi > 0 OR usi > 0', name=op.f('ck_ricarica_in_corso')),
    sa.CheckConstraint('secondi >= 0', name=op.f('ck_ricarica_secondi')),
    sa.CheckConstraint('usi >= 0', name=op.f('ck_ricarica_usi')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_ricarica_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_ricarica_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ricarica')),
    sa.UniqueConstraint('portatore_id', 'abilita_id', name=op.f('uq_ricarica_portatore_id_abilita_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('ricarica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ricarica_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricarica_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('campaigns',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('mondo', sa.String(length=120), nullable=True),
    sa.Column('session', sa.Integer(), nullable=False),
    sa.Column('master_name', sa.String(length=100), nullable=False),
    sa.Column('ora_gioco', sa.Integer(), server_default='0', nullable=False),
    sa.Column('moneta_conto_id', sa.Integer(), nullable=True),
    sa.Column('categoria_monete_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['categoria_monete_id'], ['categoria_oggetto.voce_id'], name=op.f('fk_campaigns_categoria_monete_id_categoria_oggetto'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['moneta_conto_id'], ['oggetto.voce_id'], name=op.f('fk_campaigns_moneta_conto_id_oggetto'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_campaigns'))
    )
    op.create_table('oggetto_categoria',
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('categoria_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['categoria_id'], ['categoria_oggetto.voce_id'], name=op.f('fk_oggetto_categoria_categoria_id_categoria_oggetto'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_oggetto_categoria_oggetto_id_oggetto'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('oggetto_id', 'categoria_id', name=op.f('pk_oggetto_categoria'))
    )
    with op.batch_alter_table('oggetto_categoria', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_oggetto_categoria_categoria_id'), ['categoria_id'], unique=False)

    op.create_table('oggetto_istanza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('quantita', sa.Integer(), server_default='1', nullable=False),
    sa.Column('durabilita', sa.Integer(), nullable=True),
    sa.Column('alternativa', sa.Integer(), nullable=True),
    sa.Column('cariche_spese', sa.Integer(), server_default='0', nullable=False),
    sa.Column('ricarica_s', sa.Float(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('alternativa IS NULL OR alternativa >= 1', name=op.f('ck_oggetto_istanza_alternativa')),
    sa.CheckConstraint('cariche_spese >= 0', name=op.f('ck_oggetto_istanza_cariche_spese')),
    sa.CheckConstraint('durabilita IS NULL OR durabilita >= 0', name=op.f('ck_oggetto_istanza_durabilita')),
    sa.CheckConstraint('quantita >= 1', name=op.f('ck_oggetto_istanza_quantita')),
    sa.CheckConstraint('ricarica_s IS NULL OR ricarica_s > 0', name=op.f('ck_oggetto_istanza_ricarica_s')),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_oggetto_istanza_oggetto_id_oggetto')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_oggetto_istanza_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_oggetto_istanza')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('oggetto_istanza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_oggetto_istanza_oggetto_id'), ['oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_oggetto_istanza_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('oggetto_parte',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='1', nullable=False),
    sa.Column('testo', sa.Text(), server_default='', nullable=False),
    sa.Column('modo', sa.String(length=12), server_default='aggiunge', nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=True),
    sa.Column('grado_min', sa.Integer(), nullable=True),
    sa.CheckConstraint("modo IN ('aggiunge', 'sostituisce')", name=op.f('ck_oggetto_parte_modo')),
    sa.CheckConstraint('grado_min IS NULL OR (abilita_id IS NOT NULL AND grado_min >= 1)', name=op.f('ck_oggetto_parte_grado_min')),
    sa.CheckConstraint('ordine >= 1', name=op.f('ck_oggetto_parte_ordine')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_oggetto_parte_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_oggetto_parte_oggetto_id_oggetto'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_oggetto_parte')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('oggetto_parte', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_oggetto_parte_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_oggetto_parte_oggetto_id'), ['oggetto_id'], unique=False)

    op.create_table('oggetto_requisito',
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.CheckConstraint('valore > 0', name=op.f('ck_oggetto_requisito_valore')),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_oggetto_requisito_oggetto_id_oggetto'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_oggetto_requisito_statistica_id_statistica')),
    sa.PrimaryKeyConstraint('oggetto_id', 'statistica_id', name=op.f('pk_oggetto_requisito'))
    )
    with op.batch_alter_table('oggetto_requisito', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_oggetto_requisito_statistica_id'), ['statistica_id'], unique=False)

    op.create_table('oggetto_slot',
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('alternativa', sa.Integer(), nullable=False),
    sa.Column('slot_id', sa.Integer(), nullable=False),
    sa.CheckConstraint('alternativa >= 1', name=op.f('ck_oggetto_slot_alternativa')),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_oggetto_slot_oggetto_id_oggetto'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['slot_id'], ['slot.voce_id'], name=op.f('fk_oggetto_slot_slot_id_slot')),
    sa.PrimaryKeyConstraint('oggetto_id', 'alternativa', 'slot_id', name=op.f('pk_oggetto_slot'))
    )
    op.create_table('regno',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('tipo_id', sa.Integer(), nullable=False),
    sa.Column('max_membri', sa.Integer(), nullable=True),
    sa.Column('esclusiva', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=True),
    sa.Column('opportunita', sa.Text(), server_default='', nullable=False),
    sa.Column('forma_governo_id', sa.Integer(), nullable=True),
    sa.Column('moneta_id', sa.Integer(), nullable=True),
    sa.Column('baratto', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('accesso', sa.String(length=12), server_default='aperto', nullable=False),
    sa.Column('motivo', sa.String(length=200), server_default='', nullable=False),
    sa.Column('stile', sa.String(length=40), server_default='', nullable=False),
    sa.Column('atmosfera', sa.String(length=200), server_default='', nullable=False),
    sa.Column('adatto_a', sa.String(length=200), server_default='', nullable=False),
    sa.Column('colore', sa.String(length=7), server_default='', nullable=False),
    sa.Column('icona', sa.String(length=20), server_default='', nullable=False),
    sa.Column('sede_id', sa.Integer(), nullable=True),
    sa.Column('nel_regno_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("accesso IN ('aperto', 'consigliato', 'chiuso', 'nascosto')", name=op.f('ck_regno_accesso')),
    sa.ForeignKeyConstraint(['forma_governo_id'], ['voce.id'], name=op.f('fk_regno_forma_governo_id_voce')),
    sa.ForeignKeyConstraint(['moneta_id'], ['oggetto.voce_id'], name=op.f('fk_regno_moneta_id_oggetto')),
    sa.ForeignKeyConstraint(['nel_regno_id'], ['regno.voce_id'], name=op.f('fk_regno_nel_regno_id_regno'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sede_id'], ['possedimento.id'], name=op.f('fk_regno_sede_id_possedimento'), ondelete='SET NULL', use_alter=True),
    sa.ForeignKeyConstraint(['tipo_id'], ['voce.id'], name=op.f('fk_regno_tipo_id_voce')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_regno_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_regno')),
    sa.UniqueConstraint('chiave', name=op.f('uq_regno_chiave'))
    )
    with op.batch_alter_table('regno', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_forma_governo_id'), ['forma_governo_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_moneta_id'), ['moneta_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_nel_regno_id'), ['nel_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_sede_id'), ['sede_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_tipo_id'), ['tipo_id'], unique=False)

    op.create_table('characters',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.Column('name_key', sa.String(length=50), nullable=False),
    sa.Column('level', sa.Integer(), nullable=False),
    sa.Column('exp_pct', sa.Float(), nullable=False),
    sa.Column('regno_di_partenza_id', sa.Integer(), nullable=True),
    sa.Column('cittadinanza_id', sa.Integer(), nullable=True),
    sa.Column('luogo_di_partenza_id', sa.Integer(), nullable=True),
    sa.Column('pvp', sa.String(length=10), nullable=False),
    sa.Column('profile', sa.JSON(), nullable=True),
    sa.Column('razza_id', sa.Integer(), nullable=True),
    sa.Column('combat', sa.JSON(), nullable=False),
    sa.Column('death', sa.JSON(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.ForeignKeyConstraint(['cittadinanza_id'], ['regno.voce_id'], name=op.f('fk_characters_cittadinanza_id_regno'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['luogo_di_partenza_id'], ['possedimento.id'], name=op.f('fk_characters_luogo_di_partenza_id_possedimento'), ondelete='SET NULL', use_alter=True),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_characters_owner_id_users')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_characters_portatore_id_portatore')),
    sa.ForeignKeyConstraint(['razza_id'], ['razza.voce_id'], name=op.f('fk_characters_razza_id_razza')),
    sa.ForeignKeyConstraint(['regno_di_partenza_id'], ['regno.voce_id'], name=op.f('fk_characters_regno_di_partenza_id_regno'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_characters')),
    sa.UniqueConstraint('portatore_id', name=op.f('uq_characters_portatore_id'))
    )
    with op.batch_alter_table('characters', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_characters_cittadinanza_id'), ['cittadinanza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_characters_luogo_di_partenza_id'), ['luogo_di_partenza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_characters_name_key'), ['name_key'], unique=True)
        batch_op.create_index(batch_op.f('ix_characters_razza_id'), ['razza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_characters_regno_di_partenza_id'), ['regno_di_partenza_id'], unique=False)

    op.create_table('regno_cambio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('moneta_id', sa.Integer(), nullable=False),
    sa.Column('in_moneta_id', sa.Integer(), nullable=False),
    sa.Column('tasso', sa.Float(), nullable=False),
    sa.CheckConstraint('moneta_id <> in_moneta_id', name=op.f('ck_regno_cambio_monete')),
    sa.CheckConstraint('tasso > 0', name=op.f('ck_regno_cambio_tasso')),
    sa.ForeignKeyConstraint(['in_moneta_id'], ['oggetto.voce_id'], name=op.f('fk_regno_cambio_in_moneta_id_oggetto')),
    sa.ForeignKeyConstraint(['moneta_id'], ['oggetto.voce_id'], name=op.f('fk_regno_cambio_moneta_id_oggetto')),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_regno_cambio_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regno_cambio')),
    sa.UniqueConstraint('regno_id', 'moneta_id', 'in_moneta_id', name=op.f('uq_regno_cambio_regno_id_moneta_id_in_moneta_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regno_cambio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_cambio_regno_id'), ['regno_id'], unique=False)

    op.create_table('regno_culto',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('dio_id', sa.Integer(), nullable=False),
    sa.Column('quota', sa.Integer(), nullable=False),
    sa.CheckConstraint('quota >= 1 AND quota <= 100', name=op.f('ck_regno_culto_quota')),
    sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_regno_culto_dio_id_dio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_regno_culto_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regno_culto')),
    sa.UniqueConstraint('regno_id', 'dio_id', name=op.f('uq_regno_culto_regno_id_dio_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regno_culto', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_culto_dio_id'), ['dio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_culto_regno_id'), ['regno_id'], unique=False)

    op.create_table('regno_mercato',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('verso', sa.String(length=10), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=True),
    sa.Column('categoria_id', sa.Integer(), nullable=True),
    sa.Column('nota', sa.String(length=300), server_default='', nullable=False),
    sa.CheckConstraint("verso IN ('produce', 'cerca')", name=op.f('ck_regno_mercato_verso')),
    sa.CheckConstraint('(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1', name=op.f('ck_regno_mercato_voce')),
    sa.ForeignKeyConstraint(['categoria_id'], ['categoria_oggetto.voce_id'], name=op.f('fk_regno_mercato_categoria_id_categoria_oggetto')),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_regno_mercato_oggetto_id_oggetto')),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_regno_mercato_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regno_mercato')),
    sa.UniqueConstraint('regno_id', 'verso', 'categoria_id', name=op.f('uq_regno_mercato_regno_id_verso_categoria_id')),
    sa.UniqueConstraint('regno_id', 'verso', 'oggetto_id', name=op.f('uq_regno_mercato_regno_id_verso_oggetto_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regno_mercato', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_mercato_regno_id'), ['regno_id'], unique=False)

    op.create_table('regno_popolo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('razza_id', sa.Integer(), nullable=False),
    sa.Column('quota', sa.Integer(), nullable=False),
    sa.CheckConstraint('quota >= 1 AND quota <= 100', name=op.f('ck_regno_popolo_quota')),
    sa.ForeignKeyConstraint(['razza_id'], ['razza.voce_id'], name=op.f('fk_regno_popolo_razza_id_razza')),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_regno_popolo_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regno_popolo')),
    sa.UniqueConstraint('regno_id', 'razza_id', name=op.f('uq_regno_popolo_regno_id_razza_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regno_popolo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_popolo_razza_id'), ['razza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_popolo_regno_id'), ['regno_id'], unique=False)

    op.create_table('regno_relazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('altro_id', sa.Integer(), nullable=False),
    sa.Column('tipo_id', sa.Integer(), nullable=False),
    sa.Column('dall_ora', sa.Integer(), nullable=False),
    sa.Column('all_ora', sa.Integer(), nullable=True),
    sa.Column('pubblica', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('vista', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('nota', sa.String(length=500), server_default='', nullable=False),
    sa.CheckConstraint('all_ora IS NULL OR all_ora >= dall_ora', name=op.f('ck_regno_relazione_fine')),
    sa.CheckConstraint('regno_id <> altro_id', name=op.f('ck_regno_relazione_due_regni')),
    sa.ForeignKeyConstraint(['altro_id'], ['regno.voce_id'], name=op.f('fk_regno_relazione_altro_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_regno_relazione_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tipo_id'], ['voce.id'], name=op.f('fk_regno_relazione_tipo_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regno_relazione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regno_relazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_relazione_altro_id'), ['altro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_relazione_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_relazione_tipo_id'), ['tipo_id'], unique=False)

    op.create_table('reputazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('dio_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('valore', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint('(npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1', name=op.f('ck_reputazione_bersaglio')),
    sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_reputazione_dio_id_dio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_reputazione_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_reputazione_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_reputazione_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reputazione')),
    sa.UniqueConstraint('portatore_id', 'dio_id', name=op.f('uq_reputazione_portatore_id_dio_id')),
    sa.UniqueConstraint('portatore_id', 'npc_id', name=op.f('uq_reputazione_portatore_id_npc_id')),
    sa.UniqueConstraint('portatore_id', 'regno_id', name=op.f('uq_reputazione_portatore_id_regno_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('reputazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_reputazione_dio_id'), ['dio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_regno_id'), ['regno_id'], unique=False)

    op.create_table('requisito_ingresso',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('tipo_id', sa.Integer(), nullable=True),
    sa.Column('genere', sa.String(length=20), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=True),
    sa.Column('livello', sa.Integer(), nullable=True),
    sa.CheckConstraint("(genere = 'livello') = (livello IS NOT NULL)", name=op.f('ck_requisito_ingresso_livello')),
    sa.CheckConstraint("(genere = 'livello') = (voce_id IS NULL)", name=op.f('ck_requisito_ingresso_voce')),
    sa.CheckConstraint("genere IN ('cittadinanza', 'razza', 'livello', 'titolo', 'classe')", name=op.f('ck_requisito_ingresso_genere')),
    sa.CheckConstraint('(regno_id IS NOT NULL) + (tipo_id IS NOT NULL) = 1', name=op.f('ck_requisito_ingresso_proprietario')),
    sa.CheckConstraint('livello IS NULL OR livello >= 1', name=op.f('ck_requisito_ingresso_livello_min')),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_requisito_ingresso_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tipo_id'], ['voce.id'], name=op.f('fk_requisito_ingresso_tipo_id_voce'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_requisito_ingresso_voce_id_voce'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_requisito_ingresso')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('requisito_ingresso', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_requisito_ingresso_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_requisito_ingresso_tipo_id'), ['tipo_id'], unique=False)

    op.create_table('seggio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('descrizione', sa.Text(), server_default='', nullable=False),
    sa.Column('titolo_id', sa.Integer(), nullable=True),
    sa.Column('legge_id', sa.Integer(), nullable=True),
    sa.Column('mandato_s', sa.Integer(), nullable=True),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('insediato_ora', sa.Integer(), nullable=True),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('facolta', sa.JSON(), server_default='[]', nullable=False),
    sa.CheckConstraint('mandato_s IS NULL OR mandato_s > 0', name=op.f('ck_seggio_mandato_s')),
    sa.ForeignKeyConstraint(['legge_id'], ['voce.id'], name=op.f('fk_seggio_legge_id_voce')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_seggio_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_seggio_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['titolo_id'], ['titolo.voce_id'], name=op.f('fk_seggio_titolo_id_titolo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_seggio')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('seggio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_seggio_legge_id'), ['legge_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_seggio_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_seggio_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_seggio_titolo_id'), ['titolo_id'], unique=False)

    op.create_table('vassallaggio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('vassallo_portatore_id', sa.Integer(), nullable=True),
    sa.Column('vassallo_regno_id', sa.Integer(), nullable=True),
    sa.Column('signore_portatore_id', sa.Integer(), nullable=True),
    sa.Column('signore_regno_id', sa.Integer(), nullable=True),
    sa.Column('dall_ora', sa.Integer(), nullable=False),
    sa.Column('all_ora', sa.Integer(), nullable=True),
    sa.Column('nota', sa.String(length=500), server_default='', nullable=False),
    sa.CheckConstraint('(signore_portatore_id IS NOT NULL) + (signore_regno_id IS NOT NULL) = 1', name=op.f('ck_vassallaggio_signore')),
    sa.CheckConstraint('(vassallo_portatore_id IS NOT NULL) + (vassallo_regno_id IS NOT NULL) = 1', name=op.f('ck_vassallaggio_vassallo')),
    sa.CheckConstraint('all_ora IS NULL OR all_ora >= dall_ora', name=op.f('ck_vassallaggio_fine')),
    sa.ForeignKeyConstraint(['signore_portatore_id'], ['portatore.id'], name=op.f('fk_vassallaggio_signore_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['signore_regno_id'], ['regno.voce_id'], name=op.f('fk_vassallaggio_signore_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vassallo_portatore_id'], ['portatore.id'], name=op.f('fk_vassallaggio_vassallo_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vassallo_regno_id'], ['regno.voce_id'], name=op.f('fk_vassallaggio_vassallo_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vassallaggio')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('vassallaggio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_vassallaggio_signore_portatore_id'), ['signore_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_vassallaggio_signore_regno_id'), ['signore_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_vassallaggio_vassallo_portatore_id'), ['vassallo_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_vassallaggio_vassallo_regno_id'), ['vassallo_regno_id'], unique=False)

    op.create_table('forge_entries',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('summary', sa.Text(), nullable=False),
    sa.Column('data', sa.JSON(), nullable=False),
    sa.Column('assigned_to', sa.Integer(), nullable=True),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('abilita_id', sa.Integer(), nullable=True),
    sa.Column('titolo_id', sa.Integer(), nullable=True),
    sa.Column('classe_id', sa.Integer(), nullable=True),
    sa.Column('razza_id', sa.Integer(), nullable=True),
    sa.Column('closed', sa.JSON(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_forge_entries_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['assigned_to'], ['characters.id'], name=op.f('fk_forge_entries_assigned_to_characters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['classe_id'], ['classe.voce_id'], name=op.f('fk_forge_entries_classe_id_classe')),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_forge_entries_npc_id_npcs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['razza_id'], ['razza.voce_id'], name=op.f('fk_forge_entries_razza_id_razza')),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_forge_entries_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['titolo_id'], ['titolo.voce_id'], name=op.f('fk_forge_entries_titolo_id_titolo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_forge_entries'))
    )
    with op.batch_alter_table('forge_entries', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_forge_entries_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_assigned_to'), ['assigned_to'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_classe_id'), ['classe_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_kind'), ['kind'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_razza_id'), ['razza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_sessione_id'), ['sessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_forge_entries_titolo_id'), ['titolo_id'], unique=False)

    op.create_table('innesco',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('azione', sa.String(length=30), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('vassallaggio_id', sa.Integer(), nullable=True),
    sa.Column('pg_id', sa.Integer(), nullable=True),
    sa.Column('testo', sa.String(length=500), server_default='', nullable=False),
    sa.Column('prossima_ora', sa.Integer(), nullable=False),
    sa.Column('ogni_s', sa.Integer(), nullable=True),
    sa.Column('attivo', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('bersaglio_npc_id', sa.Integer(), nullable=True),
    sa.Column('bersaglio_dio_id', sa.Integer(), nullable=True),
    sa.Column('bersaglio_regno_id', sa.Integer(), nullable=True),
    sa.Column('delta', sa.Integer(), nullable=True),
    sa.Column('misura_id', sa.Integer(), nullable=True),
    sa.Column('percentuale', sa.Float(), nullable=True),
    sa.Column('quantita', sa.Float(), nullable=True),
    sa.Column('durata_s', sa.Integer(), nullable=True),
    sa.Column('pubblico', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('avvisa', sa.Boolean(), server_default='1', nullable=False),
    sa.CheckConstraint('(bersaglio_npc_id IS NOT NULL) + (bersaglio_dio_id IS NOT NULL) + (bersaglio_regno_id IS NOT NULL) <= 1', name=op.f('ck_innesco_bersaglio')),
    sa.CheckConstraint('(percentuale IS NULL) OR (quantita IS NULL)', name=op.f('ck_innesco_dovuto')),
    sa.CheckConstraint('(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL) <= 1', name=op.f('ck_innesco_proprietario')),
    sa.CheckConstraint('delta IS NULL OR delta <> 0', name=op.f('ck_innesco_delta')),
    sa.CheckConstraint('durata_s IS NULL OR durata_s > 0', name=op.f('ck_innesco_durata_s')),
    sa.CheckConstraint('ogni_s IS NULL OR ogni_s > 0', name=op.f('ck_innesco_ogni_s')),
    sa.ForeignKeyConstraint(['bersaglio_dio_id'], ['dio.voce_id'], name=op.f('fk_innesco_bersaglio_dio_id_dio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['bersaglio_npc_id'], ['npcs.id'], name=op.f('fk_innesco_bersaglio_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['bersaglio_regno_id'], ['regno.voce_id'], name=op.f('fk_innesco_bersaglio_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_innesco_missione_id_missione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['misura_id'], ['voce.id'], name=op.f('fk_innesco_misura_id_voce')),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_innesco_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_innesco_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['vassallaggio_id'], ['vassallaggio.id'], name=op.f('fk_innesco_vassallaggio_id_vassallaggio'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_innesco')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('innesco', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_innesco_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_innesco_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_innesco_vassallaggio_id'), ['vassallaggio_id'], unique=False)

    op.create_table('journal_entries',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=True),
    sa.Column('char_id', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('tags', sa.JSON(), nullable=False),
    sa.Column('attachments', sa.JSON(), nullable=False),
    sa.Column('visibility', sa.String(length=10), nullable=False),
    sa.Column('pinned', sa.Boolean(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name=op.f('fk_journal_entries_author_id_users')),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_journal_entries_char_id_characters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_journal_entries_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_journal_entries'))
    )
    with op.batch_alter_table('journal_entries', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_journal_entries_author_id'), ['author_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_journal_entries_char_id'), ['char_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_journal_entries_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('mappa_disposizioni',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('char_id', sa.Integer(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_mappa_disposizioni_char_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_mappa_disposizioni_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_mappa_disposizioni'))
    )
    with op.batch_alter_table('mappa_disposizioni', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_mappa_disposizioni_char_id'), ['char_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_mappa_disposizioni_user_id'), ['user_id'], unique=False)

    op.create_table('mappa_persone',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('char_id', sa.Integer(), nullable=True),
    sa.Column('nome', sa.String(length=80), nullable=False),
    sa.Column('nota', sa.Text(), nullable=False),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_mappa_persone_char_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_mappa_persone_npc_id_npcs'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_mappa_persone'))
    )
    with op.batch_alter_table('mappa_persone', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_mappa_persone_char_id'), ['char_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_mappa_persone_npc_id'), ['npc_id'], unique=False)

    op.create_table('missione_partecipazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('pg_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('stato', sa.String(length=10), server_default='aperta', nullable=False),
    sa.Column('incassano', sa.String(length=10), nullable=True),
    sa.Column('aperta_at', sa.DateTime(), nullable=True),
    sa.Column('chiusa_at', sa.DateTime(), nullable=True),
    sa.Column('aperta_ora', sa.Integer(), server_default='0', nullable=False),
    sa.Column('chiusa_ora', sa.Integer(), nullable=True),
    sa.Column('missione_titolo', sa.String(length=120), server_default='', nullable=False),
    sa.Column('titolare_nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('successiva', sa.String(length=10), nullable=True),
    sa.Column('resoconto', sa.JSON(), nullable=True),
    sa.CheckConstraint("(pg_id IS NOT NULL) + (regno_id IS NOT NULL) = 1 OR (stato = 'chiusa' AND pg_id IS NULL AND regno_id IS NULL)", name=op.f('ck_missione_partecipazione_titolare')),
    sa.CheckConstraint("incassano IS NULL OR incassano IN ('apertura', 'chiusura')", name=op.f('ck_missione_partecipazione_incassano')),
    sa.CheckConstraint("missione_id IS NOT NULL OR stato = 'chiusa'", name=op.f('ck_missione_partecipazione_missione')),
    sa.CheckConstraint("stato IN ('aperta', 'chiusa')", name=op.f('ck_missione_partecipazione_stato')),
    sa.CheckConstraint("successiva IS NULL OR successiva IN ('aperta', 'scartata')", name=op.f('ck_missione_partecipazione_successiva')),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_missione_partecipazione_missione_id_missione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_missione_partecipazione_pg_id_characters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_missione_partecipazione_regno_id_regno'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_partecipazione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_partecipazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_partecipazione_missione_id'), ['missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_partecipazione_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_partecipazione_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_partecipazione_stato'), ['stato'], unique=False)

    op.create_table('novita',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('sezione', sa.String(length=20), nullable=False),
    sa.Column('ref', sa.String(length=40), server_default='', nullable=False),
    sa.Column('testo', sa.String(length=300), nullable=False),
    sa.Column('letta', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_novita_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_novita_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_novita_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_novita')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('novita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_novita_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_novita_sessione_id'), ['sessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_novita_user_id'), ['user_id'], unique=False)

    op.create_table('novita_vista',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('istantanea', sa.JSON(), nullable=False),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_novita_vista_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_novita_vista_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_novita_vista')),
    sa.UniqueConstraint('user_id', 'pg_id', name=op.f('uq_novita_vista_user_id_pg_id'))
    )
    with op.batch_alter_table('novita_vista', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_novita_vista_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_novita_vista_user_id'), ['user_id'], unique=False)

    op.create_table('porzione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=80), nullable=False),
    sa.Column('da_ora', sa.Integer(), nullable=True),
    sa.Column('a_ora', sa.Integer(), nullable=True),
    sa.Column('prima_s', sa.Integer(), nullable=True),
    sa.Column('dopo_s', sa.Integer(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.Column('sessione_ultima', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('generi', sa.JSON(), nullable=False),
    sa.Column('entita', sa.JSON(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL AND a_ora >= da_ora AND sessione_id IS NULL AND sessione_ultima = 0) OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL AND prima_s >= 0 AND dopo_s >= 0 AND sessione_id IS NULL AND sessione_ultima = 0) OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NULL AND dopo_s IS NULL AND ((sessione_id IS NOT NULL AND sessione_ultima = 0) OR (sessione_id IS NULL AND sessione_ultima = 1)))', name=op.f('ck_porzione_finestra')),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_porzione_pg_id_characters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_porzione_sessione_id_sessione_tavolo')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_porzione')),
    sa.UniqueConstraint('nome', name=op.f('uq_porzione_nome')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('porzione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_porzione_pg_id'), ['pg_id'], unique=False)

    op.create_table('possedimento',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('descrizione', sa.Text(), server_default='', nullable=False),
    sa.Column('tipo_id', sa.Integer(), nullable=False),
    sa.Column('contenitore_id', sa.Integer(), nullable=True),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('amm_portatore_id', sa.Integer(), nullable=True),
    sa.Column('amm_seggio_id', sa.Integer(), nullable=True),
    sa.Column('capitale', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('partenza', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('portata', sa.Float(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('(amm_portatore_id IS NOT NULL) + (amm_seggio_id IS NOT NULL) <= 1', name=op.f('ck_possedimento_amministratore')),
    sa.CheckConstraint('(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) <= 1', name=op.f('ck_possedimento_titolare')),
    sa.CheckConstraint('contenitore_id IS NULL OR contenitore_id <> id', name=op.f('ck_possedimento_contenitore')),
    sa.CheckConstraint('portata IS NULL OR portata >= 0', name=op.f('ck_possedimento_portata')),
    sa.ForeignKeyConstraint(['amm_portatore_id'], ['portatore.id'], name=op.f('fk_possedimento_amm_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['amm_seggio_id'], ['seggio.id'], name=op.f('fk_possedimento_amm_seggio_id_seggio'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['contenitore_id'], ['possedimento.id'], name=op.f('fk_possedimento_contenitore_id_possedimento'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_possedimento_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_possedimento_regno_id_regno'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['tipo_id'], ['tipo_possedimento.voce_id'], name=op.f('fk_possedimento_tipo_id_tipo_possedimento')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_possedimento')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('possedimento', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_possedimento_contenitore_id'), ['contenitore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_possedimento_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_possedimento_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_possedimento_tipo_id'), ['tipo_id'], unique=False)

    op.create_table('rango',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=80), nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('max_membri', sa.Integer(), nullable=True),
    sa.Column('capo', sa.Boolean(), nullable=True),
    sa.Column('seggio_id', sa.Integer(), nullable=True),
    sa.Column('guida', sa.Boolean(), server_default='0', nullable=False),
    sa.CheckConstraint('capo IS NULL OR capo = 1', name=op.f('ck_rango_capo')),
    sa.CheckConstraint('capo IS NULL OR max_membri = 1', name=op.f('ck_rango_capo_uno')),
    sa.CheckConstraint('max_membri IS NULL OR max_membri >= 1', name=op.f('ck_rango_max_membri')),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_rango_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['seggio_id'], ['seggio.id'], name=op.f('fk_rango_seggio_id_seggio'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rango')),
    sa.UniqueConstraint('regno_id', 'capo', name=op.f('uq_rango_regno_id_capo')),
    sa.UniqueConstraint('regno_id', 'nome', name=op.f('uq_rango_regno_id_nome')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('rango', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_rango_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_rango_seggio_id'), ['seggio_id'], unique=False)

    op.create_table('roll_requests',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('char_id', sa.Integer(), nullable=False),
    sa.Column('what', sa.String(length=80), nullable=False),
    sa.Column('note', sa.String(length=200), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('roll_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('soglia', sa.Integer(), nullable=True),
    sa.Column('call', sa.String(length=10), nullable=True),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_roll_requests_char_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_requests_roll_id_rolls'), ondelete='SET NULL', use_alter=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roll_requests'))
    )
    with op.batch_alter_table('roll_requests', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roll_requests_char_id'), ['char_id'], unique=False)

    op.create_table('seggio_elettore',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('seggio_id', sa.Integer(), nullable=False),
    sa.Column('elettore_seggio_id', sa.Integer(), nullable=True),
    sa.Column('elettore_regno_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('(elettore_seggio_id IS NOT NULL) + (elettore_regno_id IS NOT NULL) = 1', name=op.f('ck_seggio_elettore_elettore')),
    sa.CheckConstraint('elettore_seggio_id IS NULL OR elettore_seggio_id <> seggio_id', name=op.f('ck_seggio_elettore_non_se_stesso')),
    sa.ForeignKeyConstraint(['elettore_regno_id'], ['regno.voce_id'], name=op.f('fk_seggio_elettore_elettore_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['elettore_seggio_id'], ['seggio.id'], name=op.f('fk_seggio_elettore_elettore_seggio_id_seggio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['seggio_id'], ['seggio.id'], name=op.f('fk_seggio_elettore_seggio_id_seggio'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_seggio_elettore')),
    sa.UniqueConstraint('seggio_id', 'elettore_regno_id', name=op.f('uq_seggio_elettore_seggio_id_elettore_regno_id')),
    sa.UniqueConstraint('seggio_id', 'elettore_seggio_id', name=op.f('uq_seggio_elettore_seggio_id_elettore_seggio_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('seggio_elettore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_seggio_elettore_elettore_regno_id'), ['elettore_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_seggio_elettore_elettore_seggio_id'), ['elettore_seggio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_seggio_elettore_seggio_id'), ['seggio_id'], unique=False)

    op.create_table('sessione_presenza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('sessione_id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_sessione_presenza_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_sessione_presenza_sessione_id_sessione_tavolo'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sessione_presenza')),
    sa.UniqueConstraint('sessione_id', 'pg_id', name=op.f('uq_sessione_presenza_sessione_id_pg_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('sessione_presenza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_sessione_presenza_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_sessione_presenza_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('tickets',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=False),
    sa.Column('char_id', sa.Integer(), nullable=True),
    sa.Column('kind', sa.String(length=12), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('answer', sa.Text(), nullable=False),
    sa.Column('messages', sa.JSON(), nullable=False),
    sa.Column('issue_id', sa.Integer(), nullable=True),
    sa.Column('recipient_id', sa.Integer(), nullable=True),
    sa.Column('seen_by_recipient', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('meta', sa.JSON(), nullable=True),
    sa.Column('seen_by_author', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.Column('archived_at', sa.DateTime(), nullable=True),
    sa.Column('decisione_tipo', sa.String(length=30), nullable=True),
    sa.Column('autore_tipo', sa.String(length=12), nullable=True),
    sa.Column('contenuto', sa.JSON(), nullable=True),
    sa.Column('contenuto_versione', sa.Integer(), nullable=True),
    sa.Column('esito', sa.JSON(), nullable=True),
    sa.Column('deciso_da', sa.Integer(), nullable=True),
    sa.Column('deciso_da_tipo', sa.String(length=12), nullable=True),
    sa.Column('deciso_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.CheckConstraint("(decisione_tipo IS NULL) = (kind <> 'decisione')", name=op.f('ck_tickets_decisione_kind')),
    sa.CheckConstraint("autore_tipo IS NULL OR autore_tipo IN ('giocatore', 'master', 'sistema', 'modello')", name=op.f('ck_tickets_autore_tipo')),
    sa.CheckConstraint("decisione_tipo IS NULL OR decisione_tipo IN ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo', 'class_up', 'incantesimo', 'missione', 'evento', 'routine', 'ramo')", name=op.f('ck_tickets_decisione_tipo')),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name=op.f('fk_tickets_author_id_users')),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_tickets_char_id_characters')),
    sa.ForeignKeyConstraint(['deciso_da'], ['users.id'], name=op.f('fk_tickets_deciso_da_users')),
    sa.ForeignKeyConstraint(['issue_id'], ['issues.id'], name=op.f('fk_tickets_issue_id_issues')),
    sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], name=op.f('fk_tickets_recipient_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tickets'))
    )
    with op.batch_alter_table('tickets', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_tickets_archived_at'), ['archived_at'], unique=False)
        batch_op.create_index(batch_op.f('ix_tickets_author_id'), ['author_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tickets_decisione_tipo'), ['decisione_tipo'], unique=False)
        batch_op.create_index(batch_op.f('ix_tickets_recipient_id'), ['recipient_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tickets_status'), ['status'], unique=False)

    op.create_table('appartenenza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('rango_id', sa.Integer(), nullable=True),
    sa.Column('esclusiva_tipo_id', sa.Integer(), nullable=True),
    sa.Column('entrato_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['esclusiva_tipo_id'], ['voce.id'], name=op.f('fk_appartenenza_esclusiva_tipo_id_voce')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_appartenenza_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['rango_id'], ['rango.id'], name=op.f('fk_appartenenza_rango_id_rango'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_appartenenza_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_appartenenza')),
    sa.UniqueConstraint('portatore_id', 'esclusiva_tipo_id', name=op.f('uq_appartenenza_portatore_id_esclusiva_tipo_id')),
    sa.UniqueConstraint('regno_id', 'portatore_id', name=op.f('uq_appartenenza_regno_id_portatore_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('appartenenza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_appartenenza_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_appartenenza_rango_id'), ['rango_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_appartenenza_regno_id'), ['regno_id'], unique=False)

    op.create_table('concessione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('fonte_id', sa.Integer(), nullable=True),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('innesco_id', sa.Integer(), nullable=True),
    sa.Column('possedimento_id', sa.Integer(), nullable=True),
    sa.Column('rango_id', sa.Integer(), nullable=True),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('vincolata', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('parametri', sa.JSON(), nullable=True),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('limite_consegne', sa.Integer(), nullable=True),
    sa.Column('vale_se', sa.String(length=20), nullable=True),
    sa.CheckConstraint("vale_se IS NULL OR vale_se IN ('indossato', 'posseduto', 'vive', 'si_trova')", name=op.f('ck_concessione_vale_se')),
    sa.CheckConstraint('(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) + (innesco_id IS NOT NULL) + (possedimento_id IS NOT NULL) + (rango_id IS NOT NULL) = 1', name=op.f('ck_concessione_fonte')),
    sa.CheckConstraint('fonte_id <> oggetto_id', name=op.f('ck_concessione_non_se_stessa')),
    sa.CheckConstraint('limite_consegne IS NULL OR limite_consegne >= 1', name=op.f('ck_concessione_limite_consegne')),
    sa.ForeignKeyConstraint(['fonte_id'], ['voce.id'], name=op.f('fk_concessione_fonte_id_voce')),
    sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_concessione_innesco_id_innesco'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_concessione_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['voce.id'], name=op.f('fk_concessione_oggetto_id_voce')),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_concessione_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_concessione_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['rango_id'], ['rango.id'], name=op.f('fk_concessione_rango_id_rango'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_concessione_rarita_id_rarita')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_concessione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('concessione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_concessione_fonte_id'), ['fonte_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_concessione_innesco_id'), ['innesco_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_concessione_missione_id'), ['missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_concessione_oggetto_id'), ['oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_concessione_partecipazione_id'), ['partecipazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_concessione_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_concessione_rango_id'), ['rango_id'], unique=False)

    op.create_table('distanza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('da_id', sa.Integer(), nullable=False),
    sa.Column('a_id', sa.Integer(), nullable=False),
    sa.Column('mezzo_id', sa.Integer(), nullable=False),
    sa.Column('ore', sa.Float(), nullable=False),
    sa.Column('nota', sa.String(length=200), server_default='', nullable=False),
    sa.CheckConstraint('da_id <> a_id', name=op.f('ck_distanza_luoghi')),
    sa.CheckConstraint('ore > 0', name=op.f('ck_distanza_ore')),
    sa.ForeignKeyConstraint(['a_id'], ['possedimento.id'], name=op.f('fk_distanza_a_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_id'], ['possedimento.id'], name=op.f('fk_distanza_da_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['mezzo_id'], ['mezzo_viaggio.id'], name=op.f('fk_distanza_mezzo_id_mezzo_viaggio'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_distanza')),
    sa.UniqueConstraint('da_id', 'a_id', 'mezzo_id', name=op.f('uq_distanza_da_id_a_id_mezzo_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('distanza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_distanza_a_id'), ['a_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_distanza_da_id'), ['da_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_distanza_mezzo_id'), ['mezzo_id'], unique=False)

    op.create_table('evento_partecipante',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('innesco_id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_evento_partecipante_innesco_id_innesco'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_evento_partecipante_pg_id_characters'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_evento_partecipante')),
    sa.UniqueConstraint('innesco_id', 'pg_id', name=op.f('uq_evento_partecipante_innesco_id_pg_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('evento_partecipante', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_evento_partecipante_innesco_id'), ['innesco_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_evento_partecipante_pg_id'), ['pg_id'], unique=False)

    op.create_table('legami',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('char_id', sa.Integer(), nullable=True),
    sa.Column('autore_id', sa.Integer(), nullable=True),
    sa.Column('da_portatore_id', sa.Integer(), nullable=True),
    sa.Column('da_regno_id', sa.Integer(), nullable=True),
    sa.Column('da_possedimento_id', sa.Integer(), nullable=True),
    sa.Column('da_persona_id', sa.Integer(), nullable=True),
    sa.Column('a_portatore_id', sa.Integer(), nullable=True),
    sa.Column('a_regno_id', sa.Integer(), nullable=True),
    sa.Column('a_possedimento_id', sa.Integer(), nullable=True),
    sa.Column('a_persona_id', sa.Integer(), nullable=True),
    sa.Column('tipo_id', sa.Integer(), nullable=False),
    sa.Column('nota', sa.Text(), nullable=False),
    sa.Column('reciproco', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.CheckConstraint('(a_portatore_id IS NOT NULL) + (a_regno_id IS NOT NULL) + (a_possedimento_id IS NOT NULL) + (a_persona_id IS NOT NULL) = 1', name=op.f('ck_legami_a')),
    sa.CheckConstraint('(da_portatore_id IS NOT NULL) + (da_regno_id IS NOT NULL) + (da_possedimento_id IS NOT NULL) + (da_persona_id IS NOT NULL) = 1', name=op.f('ck_legami_da')),
    sa.ForeignKeyConstraint(['a_persona_id'], ['mappa_persone.id'], name=op.f('fk_legami_a_persona_id_mappa_persone'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['a_portatore_id'], ['portatore.id'], name=op.f('fk_legami_a_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['a_possedimento_id'], ['possedimento.id'], name=op.f('fk_legami_a_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['a_regno_id'], ['regno.voce_id'], name=op.f('fk_legami_a_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['autore_id'], ['users.id'], name=op.f('fk_legami_autore_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_legami_char_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_persona_id'], ['mappa_persone.id'], name=op.f('fk_legami_da_persona_id_mappa_persone'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_portatore_id'], ['portatore.id'], name=op.f('fk_legami_da_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_possedimento_id'], ['possedimento.id'], name=op.f('fk_legami_da_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_regno_id'], ['regno.voce_id'], name=op.f('fk_legami_da_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tipo_id'], ['tipo_legame.voce_id'], name=op.f('fk_legami_tipo_id_tipo_legame')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_legami'))
    )
    with op.batch_alter_table('legami', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_legami_a_persona_id'), ['a_persona_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_a_portatore_id'), ['a_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_a_possedimento_id'), ['a_possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_a_regno_id'), ['a_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_char_id'), ['char_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_da_persona_id'), ['da_persona_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_da_portatore_id'), ['da_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_da_possedimento_id'), ['da_possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_da_regno_id'), ['da_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_legami_tipo_id'), ['tipo_id'], unique=False)

    op.create_table('mappa_posizione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('disposizione_id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('possedimento_id', sa.Integer(), nullable=True),
    sa.Column('persona_id', sa.Integer(), nullable=True),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.CheckConstraint('(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) + (possedimento_id IS NOT NULL) + (persona_id IS NOT NULL) = 1', name=op.f('ck_mappa_posizione_nodo')),
    sa.ForeignKeyConstraint(['disposizione_id'], ['mappa_disposizioni.id'], name=op.f('fk_mappa_posizione_disposizione_id_mappa_disposizioni'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['persona_id'], ['mappa_persone.id'], name=op.f('fk_mappa_posizione_persona_id_mappa_persone'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_mappa_posizione_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_mappa_posizione_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_mappa_posizione_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_mappa_posizione'))
    )
    with op.batch_alter_table('mappa_posizione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_mappa_posizione_disposizione_id'), ['disposizione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_mappa_posizione_persona_id'), ['persona_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_mappa_posizione_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_mappa_posizione_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_mappa_posizione_regno_id'), ['regno_id'], unique=False)

    op.create_table('missione_finale',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('titolo', sa.String(length=120), nullable=False),
    sa.Column('descrizione', sa.Text(), nullable=True),
    sa.Column('fallimento', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('committente_portatore_id', sa.Integer(), nullable=True),
    sa.Column('committente_mondo', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('committente_nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('segreto', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('rivelato_at', sa.DateTime(), nullable=True),
    sa.Column('scadenza_s', sa.Integer(), nullable=True),
    sa.Column('scade_a', sa.Integer(), nullable=True),
    sa.Column('scaduto_at', sa.DateTime(), nullable=True),
    sa.Column('scadenza_vista', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('raggiunto_at', sa.DateTime(), nullable=True),
    sa.Column('apre_missione_id', sa.Integer(), nullable=True),
    sa.Column('exp_pct', sa.Float(), nullable=True),
    sa.CheckConstraint('(committente_portatore_id IS NOT NULL) + committente_mondo <= 1', name=op.f('ck_missione_finale_committente')),
    sa.CheckConstraint('(missione_id IS NULL) <> (partecipazione_id IS NULL)', name=op.f('ck_missione_finale_proprietario')),
    sa.CheckConstraint('exp_pct IS NULL OR exp_pct >= 0', name=op.f('ck_missione_finale_exp_pct')),
    sa.CheckConstraint('scadenza_s IS NULL OR scadenza_s >= 1', name=op.f('ck_missione_finale_scadenza_s')),
    sa.ForeignKeyConstraint(['apre_missione_id'], ['missione.id'], name=op.f('fk_missione_finale_apre_missione_id_missione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['committente_portatore_id'], ['portatore.id'], name=op.f('fk_missione_finale_committente_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_missione_finale_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_finale_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_finale')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_finale', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_finale_apre_missione_id'), ['apre_missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_finale_committente_portatore_id'), ['committente_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_finale_missione_id'), ['missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_finale_partecipazione_id'), ['partecipazione_id'], unique=False)

    op.create_table('missione_membro',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('partecipazione_id', sa.Integer(), nullable=False),
    sa.Column('momento', sa.String(length=10), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('nome', sa.String(length=120), server_default='', nullable=False),
    sa.CheckConstraint("momento IN ('apertura', 'chiusura')", name=op.f('ck_missione_membro_momento')),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_membro_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_missione_membro_portatore_id_portatore'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_membro')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_membro', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_membro_partecipazione_id'), ['partecipazione_id'], unique=False)

    op.create_table('missione_obiettivo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('testo', sa.String(length=300), nullable=False),
    sa.Column('conteggio_totale', sa.Integer(), nullable=True),
    sa.Column('conteggio', sa.Integer(), server_default='0', nullable=False),
    sa.Column('segreto', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('rivelato_at', sa.DateTime(), nullable=True),
    sa.Column('spuntato_at', sa.DateTime(), nullable=True),
    sa.Column('spuntato_ora', sa.Integer(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('(missione_id IS NULL) <> (partecipazione_id IS NULL)', name=op.f('ck_missione_obiettivo_proprietario')),
    sa.CheckConstraint('conteggio >= 0', name=op.f('ck_missione_obiettivo_conteggio')),
    sa.CheckConstraint('conteggio_totale IS NULL OR conteggio_totale >= 1', name=op.f('ck_missione_obiettivo_conteggio_totale')),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_missione_obiettivo_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_obiettivo_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_obiettivo')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_obiettivo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_obiettivo_missione_id'), ['missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_obiettivo_partecipazione_id'), ['partecipazione_id'], unique=False)

    op.create_table('missione_offerta',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('partecipazione_id', sa.Integer(), nullable=False),
    sa.Column('da_pg_id', sa.Integer(), nullable=False),
    sa.Column('a_pg_id', sa.Integer(), nullable=True),
    sa.Column('a_regno_id', sa.Integer(), nullable=True),
    sa.Column('con_progresso', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('stato', sa.String(length=10), server_default='aperta', nullable=False),
    sa.Column('creata_at', sa.DateTime(), nullable=True),
    sa.Column('decisa_at', sa.DateTime(), nullable=True),
    sa.Column('nata_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("stato IN ('aperta', 'accettata', 'rifiutata', 'ritirata')", name=op.f('ck_missione_offerta_stato')),
    sa.CheckConstraint('(a_pg_id IS NOT NULL) + (a_regno_id IS NOT NULL) = 1', name=op.f('ck_missione_offerta_destinatario')),
    sa.CheckConstraint('a_pg_id IS NULL OR da_pg_id <> a_pg_id', name=op.f('ck_missione_offerta_altro_pg')),
    sa.ForeignKeyConstraint(['a_pg_id'], ['characters.id'], name=op.f('fk_missione_offerta_a_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['a_regno_id'], ['regno.voce_id'], name=op.f('fk_missione_offerta_a_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_pg_id'], ['characters.id'], name=op.f('fk_missione_offerta_da_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['nata_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_offerta_nata_id_missione_partecipazione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_offerta_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_offerta')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_offerta', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_offerta_a_pg_id'), ['a_pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_offerta_a_regno_id'), ['a_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_offerta_da_pg_id'), ['da_pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_offerta_nata_id'), ['nata_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_offerta_partecipazione_id'), ['partecipazione_id'], unique=False)

    op.create_table('missione_offerta_png',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=False),
    sa.Column('a_pg_id', sa.Integer(), nullable=False),
    sa.Column('da_npc_id', sa.Integer(), nullable=True),
    sa.Column('da_nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('nota', sa.String(length=300), server_default='', nullable=False),
    sa.Column('stato', sa.String(length=10), server_default='aperta', nullable=False),
    sa.Column('creata_at', sa.DateTime(), nullable=True),
    sa.Column('ora', sa.Integer(), nullable=True),
    sa.Column('decisa_at', sa.DateTime(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('istantanea', sa.JSON(), nullable=True),
    sa.CheckConstraint("stato IN ('aperta', 'accettata', 'rifiutata', 'ritirata')", name=op.f('ck_missione_offerta_png_stato')),
    sa.ForeignKeyConstraint(['a_pg_id'], ['characters.id'], name=op.f('fk_missione_offerta_png_a_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_npc_id'], ['npcs.id'], name=op.f('fk_missione_offerta_png_da_npc_id_npcs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_missione_offerta_png_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_offerta_png_partecipazione_id_missione_partecipazione'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_offerta_png')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_offerta_png', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_offerta_png_a_pg_id'), ['a_pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_offerta_png_da_npc_id'), ['da_npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_offerta_png_missione_id'), ['missione_id'], unique=False)

    op.create_table('missione_report',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('partecipazione_id', sa.Integer(), nullable=False),
    sa.Column('da_pg_id', sa.Integer(), nullable=True),
    sa.Column('da_nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('a_pg_id', sa.Integer(), nullable=False),
    sa.Column('obiettivi', sa.JSON(), nullable=False),
    sa.Column('nota', sa.String(length=2000), server_default='', nullable=False),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['a_pg_id'], ['characters.id'], name=op.f('fk_missione_report_a_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['da_pg_id'], ['characters.id'], name=op.f('fk_missione_report_da_pg_id_characters'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_report_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_missione_report_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_report')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_report', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_report_a_pg_id'), ['a_pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_report_da_pg_id'), ['da_pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_report_partecipazione_id'), ['partecipazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_report_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('offerta',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('da_portatore_id', sa.Integer(), nullable=False),
    sa.Column('a_portatore_id', sa.Integer(), nullable=False),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('nota', sa.String(length=300), server_default='', nullable=False),
    sa.Column('stato', sa.String(length=10), server_default='aperta', nullable=False),
    sa.Column('autore_id', sa.Integer(), nullable=True),
    sa.Column('creata_at', sa.DateTime(), nullable=True),
    sa.Column('decisa_at', sa.DateTime(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("stato IN ('aperta', 'accettata', 'rifiutata', 'ritirata')", name=op.f('ck_offerta_stato')),
    sa.CheckConstraint('da_portatore_id <> a_portatore_id', name=op.f('ck_offerta_altro')),
    sa.ForeignKeyConstraint(['a_portatore_id'], ['portatore.id'], name=op.f('fk_offerta_a_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['autore_id'], ['users.id'], name=op.f('fk_offerta_autore_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['da_portatore_id'], ['portatore.id'], name=op.f('fk_offerta_da_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_offerta_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_offerta_partecipazione_id_missione_partecipazione'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_offerta')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('offerta', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_offerta_a_portatore_id'), ['a_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_offerta_da_portatore_id'), ['da_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_offerta_missione_id'), ['missione_id'], unique=False)

    op.create_table('possedimento_misura',
    sa.Column('possedimento_id', sa.Integer(), nullable=False),
    sa.Column('misura_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.ForeignKeyConstraint(['misura_id'], ['voce.id'], name=op.f('fk_possedimento_misura_misura_id_voce')),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_possedimento_misura_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('possedimento_id', 'misura_id', name=op.f('pk_possedimento_misura'))
    )
    op.create_table('possedimento_posizione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('possedimento_id', sa.Integer(), nullable=False),
    sa.Column('piano_id', sa.Integer(), nullable=False),
    sa.Column('x', sa.Float(), nullable=False),
    sa.Column('y', sa.Float(), nullable=False),
    sa.Column('da_ora', sa.Integer(), nullable=False),
    sa.Column('a_ora', sa.Integer(), nullable=True),
    sa.CheckConstraint('a_ora IS NULL OR a_ora >= da_ora', name=op.f('ck_possedimento_posizione_fine')),
    sa.ForeignKeyConstraint(['piano_id'], ['voce.id'], name=op.f('fk_possedimento_posizione_piano_id_voce')),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_possedimento_posizione_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_possedimento_posizione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('possedimento_posizione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_possedimento_posizione_piano_id'), ['piano_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_possedimento_posizione_possedimento_id'), ['possedimento_id'], unique=False)

    op.create_table('preset_ambito',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('preset_id', sa.Integer(), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('possedimento_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('(voce_id IS NOT NULL) + (regno_id IS NOT NULL) + (possedimento_id IS NOT NULL) = 1', name=op.f('ck_preset_ambito_ambito')),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_preset_ambito_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['preset_id'], ['preset.voce_id'], name=op.f('fk_preset_ambito_preset_id_preset'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_preset_ambito_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_preset_ambito_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_preset_ambito')),
    sa.UniqueConstraint('preset_id', 'possedimento_id', name=op.f('uq_preset_ambito_preset_id_possedimento_id')),
    sa.UniqueConstraint('preset_id', 'regno_id', name=op.f('uq_preset_ambito_preset_id_regno_id')),
    sa.UniqueConstraint('preset_id', 'voce_id', name=op.f('uq_preset_ambito_preset_id_voce_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('preset_ambito', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_preset_ambito_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_preset_ambito_preset_id'), ['preset_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_preset_ambito_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_preset_ambito_voce_id'), ['voce_id'], unique=False)

    op.create_table('regno_evento',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('genere', sa.String(length=20), nullable=False),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('possedimento_id', sa.Integer(), nullable=True),
    sa.Column('seggio_id', sa.Integer(), nullable=True),
    sa.Column('innesco_id', sa.Integer(), nullable=True),
    sa.Column('da_nome', sa.String(length=160), server_default='', nullable=False),
    sa.Column('a_nome', sa.String(length=160), server_default='', nullable=False),
    sa.Column('dati', sa.JSON(), nullable=True),
    sa.Column('nota', sa.String(length=500), server_default='', nullable=False),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("genere IN ('passaggio', 'insediamento', 'registrazione')", name=op.f('ck_regno_evento_genere')),
    sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_regno_evento_innesco_id_innesco'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_regno_evento_possedimento_id_possedimento'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_regno_evento_regno_id_regno'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['seggio_id'], ['seggio.id'], name=op.f('fk_regno_evento_seggio_id_seggio'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_regno_evento_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_regno_evento')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('regno_evento', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_regno_evento_innesco_id'), ['innesco_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_evento_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_evento_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_evento_seggio_id'), ['seggio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_regno_evento_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('reputazione_evento',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('dio_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('bersaglio_nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('delta', sa.Integer(), nullable=False),
    sa.Column('valore_dopo', sa.Integer(), nullable=False),
    sa.Column('motivo', sa.String(length=500), server_default='', nullable=False),
    sa.Column('origine', sa.String(length=20), nullable=False),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("origine IN ('master', 'missione', 'innesco', 'conversione')", name=op.f('ck_reputazione_evento_origine')),
    sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_reputazione_evento_dio_id_dio'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_reputazione_evento_npc_id_npcs'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_reputazione_evento_partecipazione_id_missione_partecipazione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_reputazione_evento_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_reputazione_evento_regno_id_regno'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_reputazione_evento_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_reputazione_evento')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('reputazione_evento', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_reputazione_evento_dio_id'), ['dio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_evento_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_evento_partecipazione_id'), ['partecipazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_evento_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_evento_regno_id'), ['regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_reputazione_evento_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('rolls',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('char_id', sa.Integer(), nullable=True),
    sa.Column('author_id', sa.Integer(), nullable=True),
    sa.Column('reason', sa.String(length=120), nullable=False),
    sa.Column('tens', sa.Integer(), nullable=False),
    sa.Column('units', sa.Integer(), nullable=False),
    sa.Column('natural', sa.Integer(), nullable=False),
    sa.Column('mods', sa.JSON(), nullable=False),
    sa.Column('total', sa.Integer(), nullable=False),
    sa.Column('call', sa.String(length=10), nullable=True),
    sa.Column('crit', sa.String(length=15), nullable=True),
    sa.Column('secret', sa.Boolean(), nullable=False),
    sa.Column('request_id', sa.Integer(), nullable=True),
    sa.Column('soglia', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name=op.f('fk_rolls_author_id_users')),
    sa.ForeignKeyConstraint(['char_id'], ['characters.id'], name=op.f('fk_rolls_char_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['request_id'], ['roll_requests.id'], name=op.f('fk_rolls_request_id_roll_requests'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_rolls_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rolls'))
    )
    with op.batch_alter_table('rolls', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_rolls_char_id'), ['char_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_rolls_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('routine',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('contesto_id', sa.Integer(), nullable=False),
    sa.Column('stato', sa.String(length=12), server_default='proposta', nullable=False),
    sa.Column('priorita', sa.Integer(), server_default='0', nullable=False),
    sa.Column('stop', sa.JSON(), nullable=True),
    sa.Column('innesco_id', sa.Integer(), nullable=True),
    sa.Column('ticket_id', sa.Integer(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("stato IN ('proposta', 'approvata', 'rifiutata')", name=op.f('ck_routine_stato')),
    sa.ForeignKeyConstraint(['contesto_id'], ['contesto.voce_id'], name=op.f('fk_routine_contesto_id_contesto')),
    sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_routine_innesco_id_innesco'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_routine_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_routine_ticket_id_tickets'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_routine')),
    sa.UniqueConstraint('innesco_id', name=op.f('uq_routine_innesco_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('routine', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_routine_contesto_id'), ['contesto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_ticket_id'), ['ticket_id'], unique=False)

    op.create_table('scontri',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('encounter_id', sa.Integer(), nullable=True),
    sa.Column('state', sa.JSON(), nullable=False),
    sa.Column('history', sa.JSON(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('ora_inizio', sa.Integer(), nullable=True),
    sa.Column('ora_fine', sa.Integer(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['encounter_id'], ['forge_entries.id'], name=op.f('fk_scontri_encounter_id_forge_entries'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_scontri_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_scontri'))
    )
    with op.batch_alter_table('scontri', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_scontri_active'), ['active'], unique=False)
        batch_op.create_index(batch_op.f('ix_scontri_encounter_id'), ['encounter_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_scontri_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('tocco_tempo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('su_portatore_id', sa.Integer(), nullable=True),
    sa.Column('su_oggetto_id', sa.Integer(), nullable=True),
    sa.Column('su_regno_id', sa.Integer(), nullable=True),
    sa.Column('su_possedimento_id', sa.Integer(), nullable=True),
    sa.Column('ora', sa.Integer(), nullable=False),
    sa.Column('modo', sa.String(length=10), server_default='tocco', nullable=False),
    sa.CheckConstraint("modo IN ('tocco', 'lettura')", name=op.f('ck_tocco_tempo_modo')),
    sa.CheckConstraint('(su_portatore_id IS NOT NULL) + (su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) + (su_possedimento_id IS NOT NULL) = 1', name=op.f('ck_tocco_tempo_entita')),
    sa.CheckConstraint('ora >= 0', name=op.f('ck_tocco_tempo_ora')),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_tocco_tempo_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_oggetto_id'], ['oggetto_istanza.id'], name=op.f('fk_tocco_tempo_su_oggetto_id_oggetto_istanza'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_portatore_id'], ['portatore.id'], name=op.f('fk_tocco_tempo_su_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_possedimento_id'], ['possedimento.id'], name=op.f('fk_tocco_tempo_su_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_regno_id'], ['regno.voce_id'], name=op.f('fk_tocco_tempo_su_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_tocco_tempo')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('tocco_tempo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_tocco_tempo_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tocco_tempo_su_oggetto_id'), ['su_oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tocco_tempo_su_portatore_id'), ['su_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tocco_tempo_su_possedimento_id'), ['su_possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_tocco_tempo_su_regno_id'), ['su_regno_id'], unique=False)

    op.create_table('consegna',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('concessione_id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('quante', sa.Integer(), server_default='1', nullable=False),
    sa.Column('ultima_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint('quante >= 1', name=op.f('ck_consegna_quante')),
    sa.ForeignKeyConstraint(['concessione_id'], ['concessione.id'], name=op.f('fk_consegna_concessione_id_concessione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_consegna_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_consegna')),
    sa.UniqueConstraint('concessione_id', 'portatore_id', name=op.f('uq_consegna_concessione_id_portatore_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('consegna', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_consegna_concessione_id'), ['concessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_consegna_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('creatura_istanza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('creatura_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=80), nullable=True),
    sa.Column('livello', sa.Integer(), server_default='0', nullable=False),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('incontro_id', sa.Integer(), nullable=True),
    sa.Column('viva', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('exp_pct', sa.Float(), server_default='0', nullable=False),
    sa.Column('descrizione', sa.Text(), nullable=True),
    sa.Column('stalla_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('exp_pct >= 0 AND exp_pct < 100', name=op.f('ck_creatura_istanza_exp_pct')),
    sa.CheckConstraint('livello >= 0', name=op.f('ck_creatura_istanza_livello')),
    sa.ForeignKeyConstraint(['creatura_id'], ['creatura.voce_id'], name=op.f('fk_creatura_istanza_creatura_id_creatura')),
    sa.ForeignKeyConstraint(['incontro_id'], ['forge_entries.id'], name=op.f('fk_creatura_istanza_incontro_id_forge_entries'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_creatura_istanza_portatore_id_portatore')),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_creatura_istanza_scontro_id_scontri')),
    sa.ForeignKeyConstraint(['stalla_id'], ['possedimento.id'], name=op.f('fk_creatura_istanza_stalla_id_possedimento'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_creatura_istanza')),
    sa.UniqueConstraint('portatore_id', name=op.f('uq_creatura_istanza_portatore_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('creatura_istanza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_creatura_istanza_creatura_id'), ['creatura_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_creatura_istanza_incontro_id'), ['incontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_creatura_istanza_scontro_id'), ['scontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_creatura_istanza_stalla_id'), ['stalla_id'], unique=False)

    op.create_table('missione_condizione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('finale_id', sa.Integer(), nullable=False),
    sa.Column('obiettivo_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['finale_id'], ['missione_finale.id'], name=op.f('fk_missione_condizione_finale_id_missione_finale'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['obiettivo_id'], ['missione_obiettivo.id'], name=op.f('fk_missione_condizione_obiettivo_id_missione_obiettivo'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_condizione')),
    sa.UniqueConstraint('finale_id', 'obiettivo_id', name=op.f('uq_missione_condizione_finale_id_obiettivo_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_condizione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_condizione_finale_id'), ['finale_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_condizione_obiettivo_id'), ['obiettivo_id'], unique=False)

    op.create_table('missione_reputazione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('finale_id', sa.Integer(), nullable=True),
    sa.Column('obiettivo_id', sa.Integer(), nullable=True),
    sa.Column('verso_committente', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('dio_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('valore', sa.Integer(), nullable=False),
    sa.CheckConstraint('(finale_id IS NOT NULL) + (obiettivo_id IS NOT NULL) = 1', name=op.f('ck_missione_reputazione_elemento')),
    sa.CheckConstraint('valore <> 0', name=op.f('ck_missione_reputazione_valore')),
    sa.CheckConstraint('verso_committente + (npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1', name=op.f('ck_missione_reputazione_verso')),
    sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_missione_reputazione_dio_id_dio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['finale_id'], ['missione_finale.id'], name=op.f('fk_missione_reputazione_finale_id_missione_finale'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_missione_reputazione_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['obiettivo_id'], ['missione_obiettivo.id'], name=op.f('fk_missione_reputazione_obiettivo_id_missione_obiettivo'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_missione_reputazione_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_reputazione')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_reputazione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_reputazione_finale_id'), ['finale_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_reputazione_obiettivo_id'), ['obiettivo_id'], unique=False)

    op.create_table('missione_ricompensa',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('finale_id', sa.Integer(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=True),
    sa.Column('rarita_id', sa.Integer(), nullable=True),
    sa.Column('quantita', sa.Integer(), nullable=True),
    sa.Column('per_ciascuno', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('durata_s', sa.Integer(), nullable=True),
    sa.Column('toglie', sa.Boolean(), server_default='0', nullable=False),
    sa.CheckConstraint("testo <> '' OR voce_id IS NOT NULL", name=op.f('ck_missione_ricompensa_che_cosa')),
    sa.CheckConstraint('(finale_id IS NULL) <> (partecipazione_id IS NULL)', name=op.f('ck_missione_ricompensa_proprietario')),
    sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_missione_ricompensa_durata_s')),
    sa.CheckConstraint('quantita IS NULL OR quantita >= 1', name=op.f('ck_missione_ricompensa_quantita')),
    sa.ForeignKeyConstraint(['finale_id'], ['missione_finale.id'], name=op.f('fk_missione_ricompensa_finale_id_missione_finale'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_missione_ricompensa_partecipazione_id_missione_partecipazione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_missione_ricompensa_rarita_id_rarita')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_missione_ricompensa_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_missione_ricompensa')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('missione_ricompensa', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_missione_ricompensa_finale_id'), ['finale_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_ricompensa_partecipazione_id'), ['partecipazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_missione_ricompensa_voce_id'), ['voce_id'], unique=False)

    op.create_table('offerta_voce',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('offerta_id', sa.Integer(), nullable=False),
    sa.Column('lato', sa.String(length=6), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('quantita', sa.Integer(), server_default='1', nullable=False),
    sa.Column('dal_catalogo', sa.Boolean(), server_default='0', nullable=False),
    sa.CheckConstraint("lato IN ('dai', 'chiedi')", name=op.f('ck_offerta_voce_lato')),
    sa.CheckConstraint('quantita >= 1', name=op.f('ck_offerta_voce_quantita')),
    sa.ForeignKeyConstraint(['offerta_id'], ['offerta.id'], name=op.f('fk_offerta_voce_offerta_id_offerta'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_offerta_voce_oggetto_id_oggetto')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_offerta_voce')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('offerta_voce', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_offerta_voce_offerta_id'), ['offerta_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_offerta_voce_oggetto_id'), ['oggetto_id'], unique=False)

    op.create_table('pg_abilita',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('parent_id', sa.Integer(), nullable=True),
    sa.Column('grado', sa.Integer(), server_default='1', nullable=False),
    sa.Column('pct', sa.Float(), server_default='0', nullable=False),
    sa.Column('cicli_chiusi', sa.Integer(), server_default='0', nullable=False),
    sa.Column('usi', sa.Integer(), server_default='0', nullable=False),
    sa.Column('acquisita_at', sa.DateTime(), nullable=True),
    sa.Column('concessione_id', sa.Integer(), nullable=True),
    sa.Column('provvisoria', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('fuso_in_id', sa.Integer(), nullable=True),
    sa.Column('particolarita_id', sa.Integer(), nullable=True),
    sa.Column('scatto_s', sa.Integer(), server_default='0', nullable=False),
    sa.CheckConstraint('cicli_chiusi >= 0', name=op.f('ck_pg_abilita_cicli_chiusi')),
    sa.CheckConstraint('concessione_id IS NULL OR particolarita_id IS NULL', name=op.f('ck_pg_abilita_una_fonte')),
    sa.CheckConstraint('fuso_in_id IS NULL OR (fuso_in_id <> id AND concessione_id IS NULL)', name=op.f('ck_pg_abilita_fuso_in')),
    sa.CheckConstraint('grado >= 1', name=op.f('ck_pg_abilita_grado')),
    sa.CheckConstraint('parent_id IS NULL OR parent_id <> id', name=op.f('ck_pg_abilita_parent')),
    sa.CheckConstraint('pct >= 0 AND pct <= 100', name=op.f('ck_pg_abilita_pct')),
    sa.CheckConstraint('usi >= 0', name=op.f('ck_pg_abilita_usi')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_pg_abilita_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['concessione_id'], ['concessione.id'], name=op.f('fk_pg_abilita_concessione_id_concessione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['fuso_in_id', 'portatore_id'], ['pg_abilita.id', 'pg_abilita.portatore_id'], name='fk_pg_abilita_fuso_in_id_portatore_id_pg_abilita', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['parent_id', 'portatore_id'], ['pg_abilita.id', 'pg_abilita.portatore_id'], name='fk_pg_abilita_parent_id_portatore_id_pg_abilita', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['particolarita_id'], ['particolarita.id'], name=op.f('fk_pg_abilita_particolarita_id_particolarita'), ondelete='CASCADE', use_alter=True),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_pg_abilita_portatore_id_portatore'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_abilita')),
    sa.UniqueConstraint('id', 'portatore_id', name=op.f('uq_pg_abilita_id_portatore_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('pg_abilita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_abilita_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_concessione_id'), ['concessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_fuso_in_id'), ['fuso_in_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_parent_id'), ['parent_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_particolarita_id'), ['particolarita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_portatore_id'), ['portatore_id'], unique=False)

    op.create_table('roll_oggetto',
    sa.Column('roll_id', sa.Integer(), nullable=False),
    sa.Column('istanza_id', sa.Integer(), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
    sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_roll_oggetto_oggetto_id_oggetto')),
    sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_oggetto_roll_id_rolls'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('roll_id', 'istanza_id', name=op.f('pk_roll_oggetto'))
    )
    with op.batch_alter_table('roll_oggetto', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roll_oggetto_oggetto_id'), ['oggetto_id'], unique=False)

    op.create_table('roll_rettifica',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('roll_id', sa.Integer(), nullable=False),
    sa.Column('autore_id', sa.Integer(), nullable=True),
    sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
    sa.Column('soglia', sa.Integer(), nullable=True),
    sa.Column('motivo', sa.String(length=200), server_default='', nullable=False),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['autore_id'], ['users.id'], name=op.f('fk_roll_rettifica_autore_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_rettifica_roll_id_rolls'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_roll_rettifica_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roll_rettifica')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('roll_rettifica', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roll_rettifica_roll_id'), ['roll_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_roll_rettifica_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('roll_talento',
    sa.Column('roll_id', sa.Integer(), nullable=False),
    sa.Column('talento_id', sa.Integer(), nullable=False),
    sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
    sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
    sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_talento_roll_id_rolls'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['talento_id'], ['talento.voce_id'], name=op.f('fk_roll_talento_talento_id_talento')),
    sa.PrimaryKeyConstraint('roll_id', 'talento_id', name=op.f('pk_roll_talento'))
    )
    with op.batch_alter_table('roll_talento', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roll_talento_talento_id'), ['talento_id'], unique=False)

    op.create_table('roll_titolo',
    sa.Column('roll_id', sa.Integer(), nullable=False),
    sa.Column('titolo_id', sa.Integer(), nullable=False),
    sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
    sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
    sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_titolo_roll_id_rolls'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['titolo_id'], ['titolo.voce_id'], name=op.f('fk_roll_titolo_titolo_id_titolo')),
    sa.PrimaryKeyConstraint('roll_id', 'titolo_id', name=op.f('pk_roll_titolo'))
    )
    with op.batch_alter_table('roll_titolo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roll_titolo_titolo_id'), ['titolo_id'], unique=False)

    op.create_table('routine_passo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('routine_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=True),
    sa.Column('specie_id', sa.Integer(), nullable=True),
    sa.Column('livello', sa.Integer(), nullable=True),
    sa.Column('oggetto_id', sa.Integer(), nullable=True),
    sa.Column('durata_s', sa.Integer(), nullable=True),
    sa.CheckConstraint('(specie_id IS NULL) = (livello IS NULL)', name=op.f('ck_routine_passo_preda')),
    sa.CheckConstraint('durata_s IS NOT NULL OR specie_id IS NOT NULL', name=op.f('ck_routine_passo_quanto_dura')),
    sa.CheckConstraint('durata_s IS NULL OR durata_s > 0', name=op.f('ck_routine_passo_durata_s')),
    sa.CheckConstraint('livello IS NULL OR livello >= 1', name=op.f('ck_routine_passo_livello')),
    sa.CheckConstraint('ordine >= 0', name=op.f('ck_routine_passo_ordine')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_routine_passo_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_routine_passo_oggetto_id_oggetto')),
    sa.ForeignKeyConstraint(['routine_id'], ['routine.id'], name=op.f('fk_routine_passo_routine_id_routine'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['specie_id'], ['creatura.voce_id'], name=op.f('fk_routine_passo_specie_id_creatura')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_routine_passo')),
    sa.UniqueConstraint('routine_id', 'ordine', name=op.f('uq_routine_passo_routine_id_ordine')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('routine_passo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_routine_passo_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_passo_oggetto_id'), ['oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_passo_routine_id'), ['routine_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_passo_specie_id'), ['specie_id'], unique=False)

    op.create_table('segreti_legami',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('legame_id', sa.Integer(), nullable=False),
    sa.Column('tipo_id', sa.Integer(), nullable=True),
    sa.Column('nota', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.ForeignKeyConstraint(['legame_id'], ['legami.id'], name=op.f('fk_segreti_legami_legame_id_legami'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tipo_id'], ['tipo_legame.voce_id'], name=op.f('fk_segreti_legami_tipo_id_tipo_legame')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_segreti_legami'))
    )
    with op.batch_alter_table('segreti_legami', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_segreti_legami_legame_id'), ['legame_id'], unique=True)
        batch_op.create_index(batch_op.f('ix_segreti_legami_tipo_id'), ['tipo_id'], unique=False)

    op.create_table('insight',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('istanza_id', sa.Integer(), nullable=False),
    sa.Column('concessione_id', sa.Integer(), nullable=True),
    sa.Column('grado_concesso', sa.Integer(), nullable=False),
    sa.Column('punti', sa.Float(), server_default='100', nullable=False),
    sa.Column('grado_prima', sa.Integer(), nullable=False),
    sa.Column('pct_prima', sa.Float(), nullable=False),
    sa.Column('grado_dopo', sa.Integer(), nullable=False),
    sa.Column('pct_dopo', sa.Float(), nullable=False),
    sa.Column('stato', sa.String(length=10), server_default='applicato', nullable=False),
    sa.Column('nuova_istanza_id', sa.Integer(), nullable=True),
    sa.Column('verso', sa.String(length=10), server_default='ricevuto', nullable=False),
    sa.Column('istanza_nata', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('ticket_id', sa.Integer(), nullable=True),
    sa.Column('creato_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("stato IN ('applicato', 'annullato', 'riappreso')", name=op.f('ck_insight_stato')),
    sa.CheckConstraint("verso IN ('ricevuto', 'percorso')", name=op.f('ck_insight_verso')),
    sa.CheckConstraint('grado_concesso >= 1', name=op.f('ck_insight_grado_concesso')),
    sa.ForeignKeyConstraint(['concessione_id'], ['concessione.id'], name=op.f('fk_insight_concessione_id_concessione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_insight_istanza_id_pg_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['nuova_istanza_id'], ['pg_abilita.id'], name=op.f('fk_insight_nuova_istanza_id_pg_abilita'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_insight_ticket_id_tickets'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_insight')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('insight', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_insight_concessione_id'), ['concessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_insight_istanza_id'), ['istanza_id'], unique=False)

    op.create_table('particolarita',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('istanza_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=20), nullable=False),
    sa.Column('mech', sa.JSON(), nullable=False),
    sa.Column('mech_versione', sa.Integer(), server_default='1', nullable=False),
    sa.Column('concessa_da', sa.Integer(), nullable=False),
    sa.Column('grado_nascita', sa.Integer(), nullable=False),
    sa.Column('ciclo', sa.Integer(), nullable=False),
    sa.Column('contesto_dio', sa.Text(), nullable=True),
    sa.Column('ticket_id', sa.Integer(), nullable=True),
    sa.Column('abilita_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("tipo <> 'specializzazione' OR abilita_id IS NOT NULL", name=op.f('ck_particolarita_abilita')),
    sa.CheckConstraint("tipo IN ('variante', 'specializzazione')", name=op.f('ck_particolarita_tipo')),
    sa.CheckConstraint('ciclo >= 1', name=op.f('ck_particolarita_ciclo')),
    sa.CheckConstraint('grado_nascita >= 1', name=op.f('ck_particolarita_grado_nascita')),
    sa.CheckConstraint('mech_versione >= 1', name=op.f('ck_particolarita_mech_versione')),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_particolarita_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['concessa_da'], ['users.id'], name=op.f('fk_particolarita_concessa_da_users')),
    sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_particolarita_istanza_id_pg_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_particolarita_ticket_id_tickets'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_particolarita')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('particolarita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_particolarita_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_particolarita_concessa_da'), ['concessa_da'], unique=False)
        batch_op.create_index(batch_op.f('ix_particolarita_istanza_id'), ['istanza_id'], unique=False)

    op.create_table('ricompensa',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('incontro_id', sa.Integer(), nullable=True),
    sa.Column('partecipazione_id', sa.Integer(), nullable=True),
    sa.Column('exp_pct', sa.Float(), nullable=True),
    sa.Column('oggetto_id', sa.Integer(), nullable=True),
    sa.Column('quantita', sa.Integer(), nullable=True),
    sa.Column('da_creatura_id', sa.Integer(), nullable=True),
    sa.Column('assegnata_da', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('(exp_pct IS NULL) <> (oggetto_id IS NULL)', name=op.f('ck_ricompensa_cosa')),
    sa.CheckConstraint('(oggetto_id IS NULL) = (quantita IS NULL)', name=op.f('ck_ricompensa_quantita')),
    sa.CheckConstraint('exp_pct IS NULL OR exp_pct >= 0', name=op.f('ck_ricompensa_exp_pct')),
    sa.CheckConstraint('quantita IS NULL OR quantita >= 1', name=op.f('ck_ricompensa_quantita_positiva')),
    sa.ForeignKeyConstraint(['assegnata_da'], ['users.id'], name=op.f('fk_ricompensa_assegnata_da_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['da_creatura_id'], ['creatura_istanza.id'], name=op.f('fk_ricompensa_da_creatura_id_creatura_istanza'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['incontro_id'], ['forge_entries.id'], name=op.f('fk_ricompensa_incontro_id_forge_entries'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_ricompensa_oggetto_id_oggetto')),
    sa.ForeignKeyConstraint(['partecipazione_id'], ['missione_partecipazione.id'], name=op.f('fk_ricompensa_partecipazione_id_missione_partecipazione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_ricompensa_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_ricompensa_scontro_id_scontri'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_ricompensa_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ricompensa')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('ricompensa', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ricompensa_incontro_id'), ['incontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricompensa_oggetto_id'), ['oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricompensa_partecipazione_id'), ['partecipazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricompensa_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricompensa_scontro_id'), ['scontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricompensa_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('roll_nodo',
    sa.Column('roll_id', sa.Integer(), nullable=False),
    sa.Column('istanza_id', sa.Integer(), nullable=False),
    sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
    sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
    sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_roll_nodo_istanza_id_pg_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_nodo_roll_id_rolls'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('roll_id', 'istanza_id', name=op.f('pk_roll_nodo'))
    )
    with op.batch_alter_table('roll_nodo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_roll_nodo_istanza_id'), ['istanza_id'], unique=False)

    op.create_table('status_istanza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('durata_s', sa.Integer(), nullable=True),
    sa.Column('stack', sa.Integer(), server_default='1', nullable=False),
    sa.Column('valore', sa.Float(), server_default='0', nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=True),
    sa.Column('origine_voce_id', sa.Integer(), nullable=True),
    sa.Column('applicata_da', sa.Integer(), nullable=True),
    sa.Column('applicata_at', sa.DateTime(), nullable=True),
    sa.Column('etichetta', sa.String(length=120), nullable=True),
    sa.Column('chiave', sa.String(length=40), nullable=True),
    sa.Column('polarita', sa.String(length=8), nullable=True),
    sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
    sa.Column('visibile_al_giocatore', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('scatto_s', sa.Integer(), server_default='0', nullable=False),
    sa.Column('veicolo', sa.String(length=8), nullable=True),
    sa.Column('usata_da_portatore_id', sa.Integer(), nullable=True),
    sa.Column('origine_pg_abilita_id', sa.Integer(), nullable=True),
    sa.Column('finche_origine', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('blocco_abilita_id', sa.Integer(), nullable=True),
    sa.Column('blocco_grado', sa.Integer(), nullable=True),
    sa.Column('blocco_rami', sa.Float(), nullable=True),
    sa.Column('eccezione_priorita', sa.Integer(), nullable=True),
    sa.CheckConstraint("polarita IS NULL OR polarita IN ('buono', 'cattivo', 'neutro')", name=op.f('ck_status_istanza_polarita')),
    sa.CheckConstraint("veicolo IS NULL OR veicolo IN ('mano', 'abilita', 'sistema')", name=op.f('ck_status_istanza_veicolo')),
    sa.CheckConstraint('(blocco_abilita_id IS NULL) = (blocco_grado IS NULL)', name=op.f('ck_status_istanza_blocco')),
    sa.CheckConstraint('blocco_grado IS NULL OR blocco_grado >= 1', name=op.f('ck_status_istanza_blocco_grado')),
    sa.CheckConstraint('blocco_rami IS NULL OR (blocco_abilita_id IS NOT NULL AND blocco_rami >= 0 AND blocco_rami <= 1)', name=op.f('ck_status_istanza_blocco_rami')),
    sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_status_istanza_durata')),
    sa.CheckConstraint('finche_origine = 0 OR durata_s IS NULL', name=op.f('ck_status_istanza_finche_origine')),
    sa.CheckConstraint('stack >= 1', name=op.f('ck_status_istanza_stack')),
    sa.ForeignKeyConstraint(['applicata_da'], ['users.id'], name=op.f('fk_status_istanza_applicata_da_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['blocco_abilita_id'], ['abilita.voce_id'], name=op.f('fk_status_istanza_blocco_abilita_id_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['origine_pg_abilita_id'], ['pg_abilita.id'], name=op.f('fk_status_istanza_origine_pg_abilita_id_pg_abilita'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['origine_voce_id'], ['voce.id'], name=op.f('fk_status_istanza_origine_voce_id_voce')),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_status_istanza_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_status_istanza_statistica_id_statistica')),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_status_istanza_status_id_status')),
    sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name=op.f('fk_status_istanza_tipo_danno_voce_id_voce')),
    sa.ForeignKeyConstraint(['usata_da_portatore_id'], ['portatore.id'], name=op.f('fk_status_istanza_usata_da_portatore_id_portatore'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_status_istanza')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('status_istanza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_istanza_blocco_abilita_id'), ['blocco_abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_origine_pg_abilita_id'), ['origine_pg_abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_status_id'), ['status_id'], unique=False)

    op.create_table('uso_abilita',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('istanza_id', sa.Integer(), nullable=True),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('definizione', sa.JSON(), nullable=True),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('turno', sa.Integer(), nullable=True),
    sa.Column('bersagli', sa.JSON(), nullable=False),
    sa.Column('insieme_a', sa.JSON(), nullable=False),
    sa.Column('esito', sa.Text(), nullable=True),
    sa.Column('grado', sa.Integer(), server_default='1', nullable=False),
    sa.Column('livello_lancio', sa.Integer(), nullable=True),
    sa.Column('overcast', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('overcast_calcolato', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('usata_da', sa.Integer(), nullable=True),
    sa.Column('backlash', sa.JSON(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint('(istanza_id IS NULL) = (definizione IS NOT NULL)', name=op.f('ck_uso_abilita_improvvisato')),
    sa.CheckConstraint('grado >= 0', name=op.f('ck_uso_abilita_grado')),
    sa.CheckConstraint('istanza_id IS NOT NULL OR portatore_id IS NOT NULL', name=op.f('ck_uso_abilita_portatore')),
    sa.CheckConstraint('turno IS NULL OR turno >= 0', name=op.f('ck_uso_abilita_turno')),
    sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_uso_abilita_istanza_id_pg_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_uso_abilita_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_uso_abilita_scontro_id_scontri'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_uso_abilita_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['usata_da'], ['users.id'], name=op.f('fk_uso_abilita_usata_da_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_uso_abilita')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('uso_abilita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_uso_abilita_istanza_id'), ['istanza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_uso_abilita_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_uso_abilita_scontro_id'), ['scontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_uso_abilita_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('contatto_tempo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('presente', sa.Integer(), nullable=False),
    sa.Column('altro_pg_id', sa.Integer(), nullable=False),
    sa.Column('presente_altro', sa.Integer(), nullable=False),
    sa.Column('su_portatore_id', sa.Integer(), nullable=True),
    sa.Column('su_oggetto_id', sa.Integer(), nullable=True),
    sa.Column('su_regno_id', sa.Integer(), nullable=True),
    sa.Column('su_possedimento_id', sa.Integer(), nullable=True),
    sa.Column('modo', sa.String(length=10), server_default='tocco', nullable=False),
    sa.Column('scelta', sa.String(length=10), nullable=True),
    sa.Column('fascia', sa.String(length=20), nullable=True),
    sa.Column('status_istanza_id', sa.Integer(), nullable=True),
    sa.Column('nota', sa.String(length=500), server_default='', nullable=False),
    sa.Column('decisa_at', sa.DateTime(), nullable=True),
    sa.Column('decisa_da', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("(scelta = 'backlash') = (fascia IS NOT NULL)", name=op.f('ck_contatto_tempo_fascia')),
    sa.CheckConstraint("modo IN ('tocco', 'lettura')", name=op.f('ck_contatto_tempo_modo')),
    sa.CheckConstraint("scelta IS NULL OR scelta IN ('canone', 'paradosso', 'backlash')", name=op.f('ck_contatto_tempo_scelta')),
    sa.CheckConstraint('(su_portatore_id IS NOT NULL) + (su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) + (su_possedimento_id IS NOT NULL) = 1', name=op.f('ck_contatto_tempo_entita')),
    sa.CheckConstraint('presente >= 0 AND presente_altro >= 0', name=op.f('ck_contatto_tempo_presenti')),
    sa.ForeignKeyConstraint(['altro_pg_id'], ['characters.id'], name=op.f('fk_contatto_tempo_altro_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['decisa_da'], ['users.id'], name=op.f('fk_contatto_tempo_decisa_da_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_contatto_tempo_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_contatto_tempo_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['status_istanza_id'], ['status_istanza.id'], name=op.f('fk_contatto_tempo_status_istanza_id_status_istanza'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['su_oggetto_id'], ['oggetto_istanza.id'], name=op.f('fk_contatto_tempo_su_oggetto_id_oggetto_istanza'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_portatore_id'], ['portatore.id'], name=op.f('fk_contatto_tempo_su_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_possedimento_id'], ['possedimento.id'], name=op.f('fk_contatto_tempo_su_possedimento_id_possedimento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['su_regno_id'], ['regno.voce_id'], name=op.f('fk_contatto_tempo_su_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_contatto_tempo')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('contatto_tempo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_contatto_tempo_altro_pg_id'), ['altro_pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_contatto_tempo_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_contatto_tempo_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('incantesimo_visto',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('uso_id', sa.Integer(), nullable=True),
    sa.Column('abilita_id', sa.Integer(), nullable=True),
    sa.Column('chi', sa.JSON(), nullable=False),
    sa.Column('nome', sa.String(length=120), server_default='', nullable=False),
    sa.Column('descrizione', sa.Text(), nullable=True),
    sa.Column('mech', sa.JSON(), nullable=True),
    sa.Column('sfere', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_incantesimo_visto_abilita_id_abilita'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_incantesimo_visto_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_incantesimo_visto_scontro_id_scontri'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['uso_id'], ['uso_abilita.id'], name=op.f('fk_incantesimo_visto_uso_id_uso_abilita'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_incantesimo_visto')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('incantesimo_visto', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_incantesimo_visto_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_incantesimo_visto_pg_id'), ['pg_id'], unique=False)

    op.create_table('slot_grimorio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('oggetto_istanza_id', sa.Integer(), nullable=False),
    sa.Column('abilita_id', sa.Integer(), nullable=False),
    sa.Column('uso_id', sa.Integer(), nullable=True),
    sa.Column('scritto_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_slot_grimorio_abilita_id_abilita')),
    sa.ForeignKeyConstraint(['oggetto_istanza_id'], ['oggetto_istanza.id'], name=op.f('fk_slot_grimorio_oggetto_istanza_id_oggetto_istanza'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['uso_id'], ['uso_abilita.id'], name=op.f('fk_slot_grimorio_uso_id_uso_abilita'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_slot_grimorio')),
    sa.UniqueConstraint('oggetto_istanza_id', 'abilita_id', name=op.f('uq_slot_grimorio_oggetto_istanza_id_abilita_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('slot_grimorio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_slot_grimorio_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_slot_grimorio_oggetto_istanza_id'), ['oggetto_istanza_id'], unique=False)

    op.create_table('status_istanza_aggiunta',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('status_istanza_id', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('valore', sa.Float(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_status_istanza_aggiunta_status_id_status')),
    sa.ForeignKeyConstraint(['status_istanza_id'], ['status_istanza.id'], name=op.f('fk_status_istanza_aggiunta_status_istanza_id_status_istanza'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_status_istanza_aggiunta')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('status_istanza_aggiunta', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_istanza_aggiunta_status_id'), ['status_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_aggiunta_status_istanza_id'), ['status_istanza_id'], unique=False)

    op.create_table('uso_nodo',
    sa.Column('uso_id', sa.Integer(), nullable=False),
    sa.Column('istanza_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_uso_nodo_istanza_id_pg_abilita'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['uso_id'], ['uso_abilita.id'], name=op.f('fk_uso_nodo_uso_id_uso_abilita'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('uso_id', 'istanza_id', name=op.f('pk_uso_nodo'))
    )
    with op.batch_alter_table('uso_nodo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_uso_nodo_istanza_id'), ['istanza_id'], unique=False)

    op.create_table('visione',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=120), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=True),
    sa.Column('regno_id', sa.Integer(), nullable=True),
    sa.Column('di_portatore_id', sa.Integer(), nullable=True),
    sa.Column('di_status_id', sa.Integer(), nullable=True),
    sa.Column('di_legame_id', sa.Integer(), nullable=True),
    sa.Column('di_segreto_id', sa.Integer(), nullable=True),
    sa.Column('di_missione_id', sa.Integer(), nullable=True),
    sa.Column('di_obiettivo_id', sa.Integer(), nullable=True),
    sa.Column('di_finale_id', sa.Integer(), nullable=True),
    sa.Column('di_relazione_id', sa.Integer(), nullable=True),
    sa.Column('di_innesco_id', sa.Integer(), nullable=True),
    sa.Column('di_seggio_id', sa.Integer(), nullable=True),
    sa.Column('di_vassallaggio_id', sa.Integer(), nullable=True),
    sa.Column('di_evento_id', sa.Integer(), nullable=True),
    sa.Column('di_reputazione_evento_id', sa.Integer(), nullable=True),
    sa.Column('di_posizione_id', sa.Integer(), nullable=True),
    sa.Column('di_regno_id', sa.Integer(), nullable=True),
    sa.Column('di_parte_id', sa.Integer(), nullable=True),
    sa.Column('di_alias_id', sa.Integer(), nullable=True),
    sa.Column('campo', sa.String(length=20), server_default='', nullable=False),
    sa.Column('grado', sa.Integer(), nullable=False),
    sa.Column('fonte', sa.String(length=10), nullable=False),
    sa.Column('da_portatore_id', sa.Integer(), nullable=True),
    sa.Column('nota', sa.String(length=500), server_default='', nullable=False),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("campo IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame')", name=op.f('ck_visione_campo')),
    sa.CheckConstraint("fonte IN ('master', 'altri')", name=op.f('ck_visione_fonte')),
    sa.CheckConstraint('(di_portatore_id IS NOT NULL) + (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) + (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) + (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) + (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) + (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) + (di_regno_id IS NOT NULL) + (di_parte_id IS NOT NULL) + (di_alias_id IS NOT NULL) = 1', name=op.f('ck_visione_dato')),
    sa.CheckConstraint('(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) = 1', name=op.f('ck_visione_osservatore')),
    sa.CheckConstraint('grado >= 0 AND grado <= 4', name=op.f('ck_visione_grado')),
    sa.ForeignKeyConstraint(['da_portatore_id'], ['portatore.id'], name=op.f('fk_visione_da_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_alias_id'], ['png_alias.id'], name=op.f('fk_visione_di_alias_id_png_alias'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_evento_id'], ['regno_evento.id'], name=op.f('fk_visione_di_evento_id_regno_evento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_finale_id'], ['missione_finale.id'], name=op.f('fk_visione_di_finale_id_missione_finale'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_innesco_id'], ['innesco.id'], name=op.f('fk_visione_di_innesco_id_innesco'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_legame_id'], ['legami.id'], name=op.f('fk_visione_di_legame_id_legami'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_missione_id'], ['missione.id'], name=op.f('fk_visione_di_missione_id_missione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_obiettivo_id'], ['missione_obiettivo.id'], name=op.f('fk_visione_di_obiettivo_id_missione_obiettivo'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_parte_id'], ['oggetto_parte.id'], name=op.f('fk_visione_di_parte_id_oggetto_parte'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_portatore_id'], ['portatore.id'], name=op.f('fk_visione_di_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_posizione_id'], ['possedimento_posizione.id'], name=op.f('fk_visione_di_posizione_id_possedimento_posizione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_regno_id'], ['regno.voce_id'], name=op.f('fk_visione_di_regno_id_regno'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_relazione_id'], ['regno_relazione.id'], name=op.f('fk_visione_di_relazione_id_regno_relazione'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_reputazione_evento_id'], ['reputazione_evento.id'], name=op.f('fk_visione_di_reputazione_evento_id_reputazione_evento'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_seggio_id'], ['seggio.id'], name=op.f('fk_visione_di_seggio_id_seggio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_segreto_id'], ['segreti_legami.id'], name=op.f('fk_visione_di_segreto_id_segreti_legami'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_status_id'], ['status_istanza.id'], name=op.f('fk_visione_di_status_id_status_istanza'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['di_vassallaggio_id'], ['vassallaggio.id'], name=op.f('fk_visione_di_vassallaggio_id_vassallaggio'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_visione_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['regno_id'], ['regno.voce_id'], name=op.f('fk_visione_regno_id_regno'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_visione')),
    sa.UniqueConstraint('chiave', name=op.f('uq_visione_chiave')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('visione', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_visione_da_portatore_id'), ['da_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_alias_id'), ['di_alias_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_evento_id'), ['di_evento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_finale_id'), ['di_finale_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_innesco_id'), ['di_innesco_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_legame_id'), ['di_legame_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_missione_id'), ['di_missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_obiettivo_id'), ['di_obiettivo_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_parte_id'), ['di_parte_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_portatore_id'), ['di_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_posizione_id'), ['di_posizione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_regno_id'), ['di_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_relazione_id'), ['di_relazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_reputazione_evento_id'), ['di_reputazione_evento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_seggio_id'), ['di_seggio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_segreto_id'), ['di_segreto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_status_id'), ['di_status_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_di_vassallaggio_id'), ['di_vassallaggio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_visione_regno_id'), ['regno_id'], unique=False)



def downgrade() -> None:
    raise NotImplementedError("La 0136 è la prima revisione: non si torna più indietro.")
