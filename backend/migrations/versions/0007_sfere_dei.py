"""Sfere e dei: tabelle `sfera`, `sfera_compatibilita`, `dio` (passo 5, docs/migrazione/SCHEMA.md §3.3; D3, D6, D16).

Revisione 0007 (precedente: 0006). «Espandi» e «trasforma»: crea le tre tabelle e vi scrive i valori di partenza del
catalogo, cioè gli elenchi che il programma teneva in rules.py (SPHERES, COMPAT_RAW, SPHERE_META, GODS), copiati
come erano. Nessun dato dei personaggi cambia: sfere e dei sono catalogo (SCHEMA §8b).
- Ogni sfera è una voce (nome = codice, es. «Ignis»; l'elemento «Fuoco» è anche un alias per la ricerca; il campo è
  la descrizione). Il tipo di danno di partenza è il codice: sono i tipi di danno che le meccaniche accettano oggi.
  Analoga, opposta e note sui gradi restano vuote: oggi non esistono.
- Spatium e Tempus ricevono il flag `sfera_pura` (+2 al backlash): da qui in poi conta solo il flag.
- La compatibilità: «forte/debole/pericolosa con X» diventa una riga di `sfera_compatibilita`; «forte con tutte»
  (Mens) e «pericolosa con tutte le altre» (Tempus) diventano il giudizio predefinito della sfera.
- Ogni dio è una voce (nome, e come descrizione ciò su cui regna) con chiave, dominio, epiteto, tono, voti e nature
  affini. «Umbris» è un alias di Umbranis, come già dice il suo epiteto.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None

SFERE = [
    {"key": "Ignis", "it": "Fuoco", "field": "Combustione, calore, passione, trasformazione rapida"},
    {"key": "Aqua", "it": "Acqua", "field": "Liquidi, guarigione, ghiaccio e vapore, sogni"},
    {"key": "Terra", "it": "Terra", "field": "Roccia, metallo, cristalli, crescita, stabilità"},
    {"key": "Ventus", "it": "Aria", "field": "Venti, volo, suoni, comunicazione a distanza"},
    {"key": "Mens", "it": "Mente", "field": "Pensiero, memoria, telepatia, illusioni"},
    {"key": "Anima", "it": "Spirito", "field": "Spiriti, energia vitale, morte, protezione dalle influenze"},
    {"key": "Vis", "it": "Forza", "field": "Energia pura, scudi, proiettili, gravità, dissolvere magie"},
    {"key": "Vita", "it": "Vita", "field": "Guarigione, crescita, mutazione, cicli vitali"},
    {"key": "Spatium", "it": "Spazio", "field": "Distanza, portali, teletrasporto · sfera pura", "pure": True},
    {"key": "Tempus", "it": "Tempo", "field": "Accelerare, rallentare, visioni · sfera pura", "pure": True},
]
COMPAT = {
    "Ignis": {"strong": ["Terra", "Ventus"], "weak": ["Aqua"]},
    "Aqua": {"strong": ["Terra", "Vita"], "weak": ["Ignis"]},
    "Terra": {"strong": ["Vita", "Ignis"], "weak": ["Ventus"]},
    "Ventus": {"strong": ["Ignis", "Spatium"], "weak": ["Terra"]},
    "Mens": {"strong_all": True, "note": "forte con tutte (compatibilità universale)"},
    "Anima": {"strong": ["Vita", "Tempus"], "dangerous": ["Vis"]},
    "Vis": {"note": "neutra con tutte, ma richiede un controllo preciso"},
    "Vita": {"strong": ["Aqua", "Terra"], "weak": ["Anima"], "note": "debole con Anima se manca un'etica"},
    "Spatium": {"strong": ["Tempus", "Ventus"], "note": "pericolosa se usata di fretta"},
    "Tempus": {"strong": ["Spatium"], "dangerous_all": True, "note": "forte solo con Spatium, pericolosa con tutte le altre"},
}
METAMAGIE = {
    "Ignis": {"name": "Ustionante", "text": "Le bruciature continuano a fare danno"},
    "Aqua": {"name": "Fluente", "text": "L'incantesimo può muoversi e cambiare forma"},
    "Terra": {"name": "Duratura", "text": "Durata lunghissima"},
    "Ventus": {"name": "Rapida", "text": "Tempo di lancio ridotto"},
    "Mens": {"name": "In rete", "text": "Colpisce più bersagli"},
    "Anima": {"name": "Vincolante", "text": "Crea un legame spirituale duraturo"},
    "Vis": {"name": "Sovraccarica", "text": "Potenza molto aumentata"},
    "Vita": {"name": "Adattiva", "text": "Si evolve secondo le circostanze"},
    "Spatium": {"name": "Ancorata", "text": "Non può essere spostata o dissolta"},
    "Tempus": {"name": "Sincronizzata", "text": "Si attiva in un momento preciso"},
}
DEI = [
    {"key": "luxor", "name": "Luxor", "domain": "Luce", "origin": True, "epithet": "Il Padre Luminoso", "sphere": "Ordine e giustizia; i suoi templi sono di cristallo puro",
     "tone": "Solenne, inflessibile, giudica secondo la legge", "affine": ["protezione", "castigo", "rivelazione", "benedizione"],
     "vows": ["Non mentire sotto giuramento", "Non negare giustizia a chi la chiede", "Rispettare l'ordine legittimo"]},
    {"key": "solaria", "name": "Solaria", "domain": "Luce", "epithet": "La Madre Solare", "sphere": "Protezione dei giusti e dei valorosi; a Qadesh è figlia di Luxor, meno pura del padre",
     "tone": "Calda e marziale, premia il coraggio", "affine": ["protezione", "guarigione", "benedizione"],
     "vows": ["Non abbandonare un compagno in battaglia", "Proteggere chi non può difendersi", "Non colpire chi si arrende"]},
    {"key": "verdania", "name": "Verdania", "domain": "Luce", "epithet": "La Nutrice Verde", "sphere": "Tutte le cose che crescono e fioriscono",
     "tone": "Materna e paziente", "affine": ["guarigione", "benedizione", "purificazione"],
     "vows": ["Non distruggere ciò che cresce senza necessità", "Restituire alla terra ciò che si prende"]},
    {"key": "ferrum", "name": "Ferrum", "domain": "Luce", "epithet": "Il Fabbro Divino", "sphere": "Forgiò le prime armi e insegnò l'arte agli umani",
     "tone": "Pratico e burbero, rispetta il lavoro ben fatto", "affine": ["benedizione", "protezione"],
     "vows": ["Non rompere l'opera di un altro per invidia", "Onorare ogni dono con il lavoro"]},
    {"key": "umbranis", "name": "Umbranis", "domain": "Ombra", "origin": True, "epithet": "L'Imperatrice del Vuoto (detta anche Umbris)", "sphere": "Tessitrice del destino e del caos",
     "tone": "Enigmatica e capricciosa", "affine": ["rivelazione", "castigo", "intercessione"],
     "vows": ["Non opporsi al destino rivelato", "Lasciare sempre una scelta al caso"]},
    {"key": "morteus", "name": "Morteus", "domain": "Ombra", "epithet": "Il Giudice Finale", "sphere": "Pesa le anime e decide il loro destino ultraterreno",
     "tone": "Impassibile e giudicante", "affine": ["castigo", "rivelazione", "intercessione"],
     "vows": ["Non profanare i morti", "Non sfuggire alla propria morte con l'inganno", "Rispettare il giudizio pronunciato"]},
    {"key": "tempestus", "name": "Tempestus", "domain": "Ombra", "epithet": "Il Distruttore", "sphere": "Signore delle tempeste e della furia della natura",
     "tone": "Furioso e impulsivo", "affine": ["castigo", "benedizione"],
     "vows": ["Non cercare riparo dalla tempesta", "Non trattenere la furia davanti a un affronto"]},
    {"key": "venenum", "name": "Venenum", "domain": "Ombra", "epithet": "Il Sussurratore", "sphere": "Maestro dell'inganno e dei veleni sottili",
     "tone": "Sussurrato e ambiguo", "affine": ["castigo", "rivelazione", "purificazione"],
     "vows": ["Non rivelare i segreti del culto", "Ripagare ogni debito, anche con l'inganno"]},
]
ALIAS_DEI = {"umbranis": ["Umbris"]}

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
sfera = sa.Table(
    "sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
    sa.Column("elemento", sa.String), sa.Column("tipo_danno", sa.String), sa.Column("compat_predefinita", sa.String),
    sa.Column("nota_compat", sa.Text), sa.Column("metamagia_nome", sa.String), sa.Column("metamagia_testo", sa.Text))
sfera_compatibilita = sa.Table(
    "sfera_compatibilita", md, sa.Column("sfera_id", sa.Integer, primary_key=True),
    sa.Column("altra_id", sa.Integer, primary_key=True), sa.Column("giudizio", sa.String))
dio = sa.Table(
    "dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
    sa.Column("dominio", sa.String), sa.Column("epiteto", sa.String), sa.Column("tono", sa.Text),
    sa.Column("voti", sa.JSON), sa.Column("originario", sa.Boolean), sa.Column("affini", sa.JSON))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _voce(conn, tipo: str, nome: str, ora: str, descrizione=None) -> int:
    """Id della voce di quel tipo con quel nome; se manca la crea, già «definita»."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == "", voce.c.nome_norm == n))
    if vid is None:
        vid = conn.execute(sa.insert(voce).values(
            tipo=tipo, sottotipo="", nome=nome, nome_norm=n, descrizione=descrizione, stato="definita",
            created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
    return vid


def _alias(conn, vid: int, testo: str) -> None:
    n = norm(testo)
    if not n or conn.scalar(sa.select(voce.c.nome_norm).where(voce.c.id == vid)) == n:
        return
    if conn.scalar(sa.select(voce_alias.c.id).where(voce_alias.c.voce_id == vid, voce_alias.c.testo_norm == n)) is None:
        conn.execute(sa.insert(voce_alias).values(voce_id=vid, testo=testo, testo_norm=n))


def _flag(conn, vid: int, flag: str) -> None:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == flag)) is None:
        conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=flag, valore=None))


def trasforma(conn) -> dict:
    """Scrive le sfere, i loro giudizi di compatibilità e gli dei di partenza. Idempotente: una sfera o un dio che
    c'è già (per codice o per chiave) non si tocca, e rieseguirla non aggiunge né cambia nulla.
    Ritorna {sfere, giudizi, dei}: quante righe ha creato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"sfere": 0, "giudizi": 0, "dei": 0}
    nuove: list[str] = []
    for s in SFERE:
        k = s["key"]
        if conn.scalar(sa.select(sfera.c.voce_id).where(sfera.c.codice == k)) is not None:
            continue
        c, m = COMPAT.get(k, {}), METAMAGIE.get(k)
        vid = _voce(conn, "sfera", k, ora, s["field"])
        conn.execute(sa.insert(sfera).values(
            voce_id=vid, codice=k, elemento=s["it"], tipo_danno=k,
            compat_predefinita="D" if c.get("dangerous_all") else "S" if c.get("strong_all") else "N",
            nota_compat=c.get("note"), metamagia_nome=m["name"] if m else None, metamagia_testo=m["text"] if m else None))
        _alias(conn, vid, s["it"])
        if s.get("pure"):
            _flag(conn, vid, "sfera_pura")
        nuove.append(k)
        fatte["sfere"] += 1
    ids = dict(conn.execute(sa.select(sfera.c.codice, sfera.c.voce_id)).all())
    for k in nuove:  # i giudizi solo delle sfere nate adesso; a pari sfera vale il più severo
        giudizi: dict[str, str] = {}
        for campo, g in (("strong", "S"), ("weak", "W"), ("dangerous", "D")):
            for altra in COMPAT.get(k, {}).get(campo, ()):
                giudizi[altra] = g
        for altra, g in giudizi.items():
            if altra in ids and conn.scalar(sa.select(sfera_compatibilita.c.giudizio).where(
                    sfera_compatibilita.c.sfera_id == ids[k], sfera_compatibilita.c.altra_id == ids[altra])) is None:
                conn.execute(sa.insert(sfera_compatibilita).values(sfera_id=ids[k], altra_id=ids[altra], giudizio=g))
                fatte["giudizi"] += 1
    for g in DEI:
        if conn.scalar(sa.select(dio.c.voce_id).where(dio.c.chiave == g["key"])) is not None:
            continue
        vid = _voce(conn, "dio", g["name"], ora, g["sphere"])
        conn.execute(sa.insert(dio).values(
            voce_id=vid, chiave=g["key"], dominio=g["domain"], epiteto=g["epithet"], tono=g["tone"], voti=list(g["vows"]),
            originario=bool(g.get("origin")), affini=list(g["affine"])))
        for alias in ALIAS_DEI.get(g["key"], ()):
            _alias(conn, vid, alias)
        fatte["dei"] += 1
    return fatte


def upgrade() -> None:
    op.create_table('dio',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('chiave', sa.String(length=40), nullable=False),
    sa.Column('dominio', sa.String(length=40), server_default='', nullable=False),
    sa.Column('epiteto', sa.String(length=120), server_default='', nullable=False),
    sa.Column('tono', sa.Text(), server_default='', nullable=False),
    sa.Column('voti', sa.JSON(), nullable=False),
    sa.Column('originario', sa.Boolean(), server_default='0', nullable=False),
    sa.Column('affini', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_dio_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_dio')),
    sa.UniqueConstraint('chiave', name=op.f('uq_dio_chiave'))
    )
    op.create_table('sfera',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('codice', sa.String(length=40), nullable=False),
    sa.Column('elemento', sa.String(length=40), server_default='', nullable=False),
    sa.Column('tipo_danno', sa.String(length=40), nullable=True),
    sa.Column('analoga_id', sa.Integer(), nullable=True),
    sa.Column('opposta_id', sa.Integer(), nullable=True),
    sa.Column('note_gradi', sa.Text(), nullable=True),
    sa.Column('compat_predefinita', sa.String(length=1), server_default='N', nullable=False),
    sa.Column('nota_compat', sa.Text(), nullable=True),
    sa.Column('metamagia_nome', sa.String(length=80), nullable=True),
    sa.Column('metamagia_testo', sa.Text(), nullable=True),
    sa.CheckConstraint("compat_predefinita IN ('S', 'N', 'W', 'D')", name=op.f('ck_sfera_compat_predefinita')),
    sa.CheckConstraint('analoga_id IS NULL OR analoga_id <> voce_id', name=op.f('ck_sfera_analoga')),
    sa.CheckConstraint('opposta_id IS NULL OR opposta_id <> voce_id', name=op.f('ck_sfera_opposta')),
    sa.ForeignKeyConstraint(['analoga_id'], ['sfera.voce_id'], name=op.f('fk_sfera_analoga_id_sfera')),
    sa.ForeignKeyConstraint(['opposta_id'], ['sfera.voce_id'], name=op.f('fk_sfera_opposta_id_sfera')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_sfera_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_sfera')),
    sa.UniqueConstraint('codice', name=op.f('uq_sfera_codice'))
    )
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

    trasforma(op.get_bind())


def downgrade() -> None:
    with op.batch_alter_table('sfera_compatibilita', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_sfera_compatibilita_altra_id'))

    op.drop_table('sfera_compatibilita')
    op.drop_table('sfera')
    op.drop_table('dio')
    # Nessun dato da riportare indietro: il programma di prima ha i suoi elenchi di sfere e dei.
    # Le voci del catalogo create da questa revisione (sfere, con alias e flag, e dei) restano: non si cancellano
    # mai (scelta tecnica 2). Rieseguendo la revisione vengono riusate.
