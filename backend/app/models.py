from typing import Any

from sqlalchemy import JSON, Boolean, CheckConstraint, Float, ForeignKey, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint, exists, select
from sqlalchemy.orm import Mapped, column_property, declared_attr, mapped_column, object_session, relationship, synonym

from . import estremi
from .attori import attore, registra, registra_copie
from .db import Base
from .quando import ConSessione, Istante, Quando, istante, istante_o_nulla

# Vocabolari chiusi del motore, accanto ai vincoli del DB che li impongono (SCHEMA.md §11). Aggiungere un valore
# è un cambio di schema: nuova revisione. Usati da app/catalogo.py e app/decisioni.py.
_TIPI_VOCE = ("statistica", "risorsa", "contesto", "sfera", "dio", "abilita", "status", "talento", "classe", "razza",
              "titolo", "creatura", "dominio", "categoria_skill", "categoria_oggetto", "oggetto",
              # D289–D308 (revisione 0067): il regno e i pezzi del catalogo che lo compongono; il piano della mappa
              "regno", "forma_governo", "tipo_possedimento", "tipo_relazione", "legge_successione", "misura", "piano",
              # D329–D332 (revisione 0070): il tipo di un'organizzazione (regno, party, associazione, casato…)
              "tipo_organizzazione",
              # D334 (revisione 0071): la scala della reputazione verso un tipo di bersaglio
              "scala_reputazione",
              # D368 (revisione 0078): l'etichetta di una meccanica («Proiettile», «Arma»), per id
              "etichetta",
              # D380 (revisione 0086): un calendario, una lettura dell'orologio della campagna
              "calendario",
              # D515 (revisione 0126): un preset dei PNG e uno spunto narrativo che i preset pescano per id
              "preset", "spunto",
              # D519 (revisione 0129): il tipo di un legame della mappa (famiglia, rivalità…), per id
              "tipo_legame",
              # D527 (revisione 0131): una dotazione, la fonte che ogni PG ha dalla nascita
              "dotazione",
              # D523, D534 (revisione 0134): un gradino della scala delle rarità e uno slot dove si indossa un oggetto
              "rarita", "slot",
              # D535 (revisione 0135): gli elenchi del mondo che il Master cura (app/elenchi.py)
              "ambiente", "categoria_bottino", "modo_acquisizione", "rapporto_razze",
              # D610, D632 (revisione 0154): una voce del guadagno, la lettura del registro con la formula come dato
              "voce_guadagno",
              # D647, D682 (revisione 0158): un gradino della scala delle qualità di ciò che si crea
              "qualita",
              # D669, D645 (revisione 0159): che cosa si sa fare, e quali pezzi compongono ciò che si crea
              "pezzo", "progetto")
# I tipi di abilità (voce.sottotipo delle abilità, SCHEMA.md §3.4): regole diverse per tipo (D1, D16).
_TIPI_ABILITA = ("incantesimo", "miracolo", "skill", "passiva", "attiva")
_STATI_VOCE = ("abbozzo", "definita", "archiviata")
# D519 (revisione 0129): il tono di un tipo di legame, cioè il colore della sua freccia nella mappa
_TONI_LEGAME = ("positivo", "neutro", "teso", "negativo")
_TIPI_DECISIONE = ("combinazione_status", "evoluzione", "variante", "specializzazione", "voce_catalogo", "miracolo",
                   "class_up", "incantesimo", "missione", "evento", "routine", "ramo", "recupero",
                   "progresso_routine", "improvvisato", "passo_missione", "pagamento", "lavoro",
                   "ricetta")  # D6, D13 (revisione 0053): anche
# la proposta di un incantesimo; D254 (revisione 0060): la missione che un giocatore propone; D383 (revisione 0088):
# l'evento del mondo che un giocatore propone; D381, D390 (revisione 0094): il modello di una routine da approvare;
# D515 (P-7, revisione 0127): il ramo d'abilità che il Master (o un assistente) propone per una fonte
# D624 (revisione 0152): il pagamento di una scadenza che non è avvenuto; la richiesta aperta è l'arretrato
# D541 (revisione 0137): il salto a forfait che un giocatore chiede per un PG indietro, e il progresso che le routine
# vissute nel salto propongono al Master
# D543 (revisione 0138): l'incantesimo improvvisato che un giocatore chiede di lanciare in uno scontro
# D645, D644 (revisione 0163): il progetto che un artigiano propone, e la ricetta che chiede per una sua creazione
# D558 (revisione 0141): il passo di una missione che il giocatore dice fatto, da spuntare se il Master accetta
_AUTORI_DECISIONE = ("giocatore", "master", "sistema", "modello")
# Giudizio di compatibilità fra due sfere: Forte, Neutra, Debole, Pericolosa. Il backlash legge D e W (rules.COMPAT_LEVELS).
_GIUDIZI_SFERA = ("S", "N", "W", "D")
# Polarità di uno status: il motore la legge per dissolvi, ruba buff, doma e per decidere se un effetto è ostile.
_POLARITA_STATUS = ("buono", "cattivo", "neutro")  # D466: «neutro» = né buono né cattivo (il predefinito)
# I tre tipi di danno di sistema (D41): ogni altro tipo di danno è l'id della voce da cui nasce (sfera, dominio
# divino, status). Il motore li tratta in modo diverso: «puro» ignora resistenze, difese e scudi, «fisico» si blocca.
_TIPI_DANNO_SISTEMA = ("fisico", "magico", "puro")
# Come si mostra una risorsa (D43): una barra oppure un contatore a tacche. Solo presentazione.
_ASPETTI_RISORSA = ("barra", "tacche")
# Come uno status è arrivato addosso a qualcuno (D55): dato dal Master a mano, da un'abilità usata, oppure dal
# programma per una sua regola (morte, combinazione accettata, soglia, tempo).
_VEICOLI_STATUS = ("mano", "abilita", "sistema")
# La rarità (D18, SCHEMA.md §10) non è più un vocabolario chiuso del codice: dalla revisione 0101 è il catalogo
# `rarita` (D413), dalla revisione 0134 fra le voci (D534); ogni colonna `rarita_id` ne indica una per id (D464,
# `ConRarita`). Anche gli slot dove un oggetto si indossa (D163) sono voci, dalla 0134: chiuso è solo il lato del
# manichino su cui lo schermo li mette.
_LATI_SLOT = ("left", "right", "bottom")
# Quando vale ciò che un oggetto dà (D164, oggetti pacchetto B): mentre una sua copia è indossata, oppure mentre il
# portatore ne possiede una (anche nella borsa). È lo stato in cui una fonte si «detiene»: oggi lo dichiarano solo gli
# oggetti (app/oggetti.py lo registra in app/concessioni.py); per ogni altra fonte la colonna resta vuota.
_VALE_SE = ("indossato", "posseduto")
# D515 (P-5, revisione 0127): un luogo come fonte si detiene vivendoci (`npcs.possedimento_id`) o trovandocisi
# (`npcs.si_trova_id`, D508); lo dice la concessione, come per un oggetto. Solo `concessione` li ammette.
# D703 (revisione 0170): «studiato», mentre il portatore studia l'oggetto, anche se non ne ha una copia
_VALE_SE_CONCESSIONE = _VALE_SE + ("vive", "si_trova", "studiato")


# D407 (revisione 0100): le taglie di una creatura (rules.sizes())
_TAGLIE = ("Fragile", "Normale", "Robusta")


def _in(col: str, valori: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


# D354: i campi di un portatore che la visione gradua ("" = il portatore in sé); li usano `visione` e `abilita_dato`
# D377 (revisione 0085): `legame`, il legame di un pet con il padrone (lo coprono solo percepire, il Master, gli altri)
_CAMPI_VISIONE = ("", "vita", "risorse", "statistiche", "livello", "difese", "status", "abilita", "legame",
                  "routine")  # D717: le sue abitudini
# D595 (revisione 0148): le parti di un luogo ("" = il luogo in sé); ognuna ha il suo grado
_CAMPI_LUOGO = ("", "dove", "governo", "numeri")
# D354: la scala della visione, dal grado 0; i CHECK `grado` e `grado_visione` ne prendono il massimo (D524: una fonte
# sola per app/visione.py, app/engine.py, app/dati_comportamento.py, app/regole.py e il client)
_GRADI_VISIONE = ("nulla", "esiste", "minimo", "esatto", "intero")
_GRADO_VISIONE_MAX = len(_GRADI_VISIONE) - 1


# I tipi di portatore (D522): chi può avere abilità, status, oggetti, classi… Un PG, un PNG e un esemplare lo sono allo
# stesso modo. Vocabolario del motore: ogni tipo ha la sua tabella. Le mappe fra tipi e classi: app/portatore.py
_TIPI_PORTATORE = ("pg", "npc", "creatura")
_COPIA = "copia"  # D661, D715: la copia di un oggetto porta degli status come loro, e nient'altro


class Portatore(Base):
    """**Un portatore** (D522, D523, revisione 0132): come `voce` per il catalogo, la riga comune di un PG, un PNG o
    un esemplare. Le tabelle di stato puntano qui (`portatore_id`): tolta la riga, se ne vanno con lei. La scrive
    solo app/attori.py, quando nasce o si elimina l'entità. Gli id non si riusano.
    `copia` (D661, D715, revisione 0177) = la copia di un oggetto, dal primo status che le si mette addosso."""
    __tablename__ = "portatore"
    __table_args__ = (CheckConstraint(_in("tipo", (*_TIPI_PORTATORE, _COPIA)), name="tipo"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10))


class _Derivata:
    """Una riga che può indicare una **statistica derivata** del catalogo, per id (D412, revisione 0133). Il motore e le
    risposte la chiamano con la sua chiave: `derivata`."""
    derivata_id: Mapped[int | None] = mapped_column(ForeignKey("derivata.id"), nullable=True, default=None)

    @declared_attr
    def riga_derivata(cls):
        return relationship("Derivata", lazy="joined", viewonly=True)

    @property
    def derivata(self) -> str | None:
        r, s = self.riga_derivata, object_session(self)
        if s is not None and (r.id if r is not None else None) != self.derivata_id:  # appena scritta
            r = s.get(Derivata, self.derivata_id) if self.derivata_id is not None else None
        return r.chiave if r is not None else None


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    display_name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10))
    # Cresce a ogni «Esci da tutti i dispositivi» e cambio password: i token con un valore diverso non valgono più
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # Amministrazione: account disattivati (niente login), password provvisoria da cambiare, date (ISO, "" se ignote)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    created_at: Mapped[str] = istante()
    last_login_at: Mapped[str] = istante()


class AdminLog(Base):
    """Registro delle operazioni di amministrazione (chi ha fatto cosa a quale account). Tenute le ultime 1.000."""
    __tablename__ = "admin_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    at: Mapped[str] = istante()
    actor: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(40))
    target: Mapped[str] = mapped_column(String(100))
    detail: Mapped[str] = mapped_column(String(300), default="")


class RevokedToken(Base):
    """Token usciti con «Esci» prima della scadenza (jti). Le righe scadute si cancellano a ogni nuova uscita."""
    __tablename__ = "revoked_tokens"
    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    exp: Mapped[int] = mapped_column(Integer, index=True)  # secondi epoch


class Invito(Base):
    """**Un link d'invito** (D487, revisione 0111): il Master lo genera, il giocatore che lo apre sceglie nome utente
    e password e l'account nasce giocatore. Si usa una volta sola e scade. Del segreto si conserva solo l'impronta
    (SHA-256): il link intero si mostra una volta sola, a chi lo crea (app/inviti.py). Date ISO in UTC."""
    __tablename__ = "invito"
    __table_args__ = (
        CheckConstraint("usato_at IS NULL OR ritirato_at IS NULL", name="stato"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    segreto_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    nome_suggerito: Mapped[str] = mapped_column(String(100), nullable=False, default="", server_default="")
    creato_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    creato_at: Mapped[str] = istante()
    scade_at: Mapped[str] = mapped_column(Istante(""), nullable=False)
    usato_at: Mapped[str | None] = istante_o_nulla()
    # L'account nato dall'invito (resta NULL se poi viene eliminato: l'invito resta usato)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    ritirato_at: Mapped[str | None] = istante_o_nulla()


class Rientro(Base):
    """**Un link di rientro** (D505, revisione 0119): per chi non riesce più a entrare il Master genera un link per
    un account esistente; chi lo apre sceglie una password nuova ed entra, e le altre sessioni dell'account si
    chiudono. Nessuna password si detta. Si usa una volta sola e scade (24 ore); un link nuovo per lo stesso account
    ritira quello ancora aperto. Del segreto si conserva solo l'impronta SHA-256 (app/rientri.py). Date ISO in UTC."""
    __tablename__ = "rientro"
    __table_args__ = (
        CheckConstraint("usato_at IS NULL OR ritirato_at IS NULL", name="stato"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    segreto_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    creato_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    creato_at: Mapped[str] = istante()
    scade_at: Mapped[str] = mapped_column(Istante(""), nullable=False)
    usato_at: Mapped[str | None] = istante_o_nulla()
    ritirato_at: Mapped[str | None] = istante_o_nulla()


class Campaign(Base):
    __tablename__ = "campaigns"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    # D516 (revisione 0128): il nome del mondo in cui la campagna si gioca («Aethermoor»), un dato del Master; vuoto =
    # non definito. Lo scrive solo routers/table.py (`PATCH /api/table/campagna`)
    mondo: Mapped[str | None] = mapped_column(String(120), nullable=True, default=None)
    session: Mapped[int] = mapped_column(Integer, default=1)
    master_name: Mapped[str] = mapped_column(String(100))
    # D244, D59 (revisione 0060): niente `open_quests`. Le missioni sono entità (`missione`, app/missioni.py)
    # D261 (revisione 0061): l'orologio della campagna, in secondi di gioco; lo muove solo app/tempo.py
    ora_gioco: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # D323 (revisione 0069): la **moneta di conto**, un oggetto della categoria delle monete (oggi la Corona). I valori
    # degli oggetti e i cambi dei regni sono espressi in essa; una moneta non definita (D311) vale lei. La categoria
    # delle monete (Valori → Monete, D161) è anch'essa un dato della campagna, per id: la sceglie il Master. Solo
    # app/oggetti.py le scrive (`imposta_moneta_di_conto`, che riscala valori e cambi)
    moneta_conto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="SET NULL"),
                                                        nullable=True, default=None)
    categoria_monete_id: Mapped[int | None] = mapped_column(
        ForeignKey("categoria_oggetto.voce_id", ondelete="SET NULL"), nullable=True, default=None)


class Character(Base):
    __tablename__ = "characters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id"), unique=True)  # D522: chi è, come portatore
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    owner: Mapped[User] = relationship(lazy="joined")
    name: Mapped[str] = mapped_column(String(50))
    name_key: Mapped[str] = mapped_column(String(50), unique=True, index=True)  # nome minuscolo, per l'unicità
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp_pct: Mapped[float] = mapped_column(default=0)
    # D291, D298 (revisione 0067): niente più `regno` scritto come nome. Il regno di partenza (un'indicazione scelta
    # alla creazione) e la cittadinanza (che può cambiare) sono regni per id; tolto un regno, restano vuoti
    regno_di_partenza_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"),
                                                             nullable=True, default=None, index=True)
    cittadinanza_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"),
                                                        nullable=True, default=None, index=True)
    # D527 (revisione 0131): il luogo da cui è partito chi non è partito da un regno; tolto il luogo, resta vuoto
    luogo_di_partenza_id: Mapped[int | None] = mapped_column(
        ForeignKey("possedimento.id", ondelete="SET NULL", use_alter=True), nullable=True, default=None, index=True)
    pvp: Mapped[str] = mapped_column(String(10), default="Bianco")
    # D161 (revisione 0049): niente colonne `corone` e `scellini`. Il denaro è un oggetto del catalogo con una quantità
    # D330, D333 (revisione 0071): niente `gilda` né `reputation`. La gilda è un'appartenenza a un'organizzazione
    # (`appartenenza`, app/organizzazioni.py), la reputazione una riga per bersaglio (`reputazione`, app/reputazione.py)
    profile: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)  # età, aspetto, alleanze…
    # D398 (revisione 0098): niente `magia` (nucleo e talenti scritti a mano): il nucleo è la skill con il flag
    # `nucleo_magico`, con i suoi gradi (app/serialize.py `magia_di`)
    # Passo 11: la razza è una voce del catalogo (solo app/razze.py la scrive); le classi stanno in `pg_classe`
    # (app/classi.py). I testi scritti prima del catalogo (`classe`, `profile.razza`) non ci sono più (D107).
    razza_id: Mapped[int | None] = mapped_column(ForeignKey("razza.voce_id"), nullable=True, default=None, index=True)
    # Passo 3: le statistiche stanno in `pg_statistica` (solo app/statistiche.py le legge e le scrive).
    righe_stat: Mapped[list["PgStatistica"]] = relationship(
        primaryjoin="Character.portatore_id == foreign(PgStatistica.portatore_id)",
        order_by="PgStatistica.ordine", cascade="all, delete-orphan", lazy="selectin")
    # D161, D59 (revisione 0049): niente `item_bonus` né `equip` (i valori scritti a mano dal Master): ciò che un
    # oggetto dà arriva con il pacchetto B degli oggetti, come ogni altra fonte
    # Passo 4: le risorse attuali stanno in `pg_risorsa` (solo app/risorse.py le legge e le scrive).
    righe_risorsa: Mapped[list["PgRisorsa"]] = relationship(
        primaryjoin="Character.portatore_id == foreign(PgRisorsa.portatore_id)",
        order_by="PgRisorsa.risorsa_id", cascade="all, delete-orphan", lazy="selectin")
    # D107: titoli, talenti, skill e skill attive scritti sulla scheda prima del catalogo non ci sono più. Titoli,
    # talenti e abilità sono righe del catalogo (`pg_titolo`, `pg_talento`, `pg_abilita`).
    # D161, D163 (revisione 0049): l'inventario non è più una colonna. Gli oggetti sono istanze di una definizione
    # del catalogo (`oggetto_istanza`, app/oggetti.py)
    # D344, D349 (revisione 0074): niente `pets`. Un famiglio è un esemplare di una specie del bestiario legato al PG
    # dallo status «Legame permanente» (`creatura_istanza`, `status_istanza`, app/famigli.py)
    # D341, D343 (revisione 0073): niente `curses`. Una maledizione è uno status del ramo «Maledizione» addosso al PG
    # (`status_istanza`, app/maledizioni.py)
    # D244, D59 (revisione 0060): niente `quests`. Le missioni sono entità (`missione`, app/missioni.py)
    combat: Mapped[dict] = mapped_column(JSON, default=dict)
    death: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    # Blocco ottimistico: ogni UPDATE richiede la versione letta, così due sessioni contemporanee non si
    # sovrascrivono in silenzio (la seconda riceve 409 e ricarica). Vedi main.py.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class Npc(Base):
    __tablename__ = "npcs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id"), unique=True)  # D522: chi è, come portatore
    name: Mapped[str] = mapped_column(String(100))
    level: Mapped[int] = mapped_column(Integer, default=1)
    razza_id: Mapped[int | None] = mapped_column(ForeignKey("razza.voce_id"), nullable=True, default=None, index=True)
    place: Mapped[str] = mapped_column(String(200), default="")  # la zona del generatore (testo)
    # D496 (revisione 0115): dove sta, per id; facoltativo (un viandante non ne ha)
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL", use_alter=True),
                                                        nullable=True, default=None, index=True)
    # D508 (revisione 0125): dove si trova adesso (in custodia, in arresto…), per id e facoltativo; separato da dove
    # vive (`possedimento_id`, D496)
    si_trova_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL", use_alter=True),
                                                    nullable=True, default=None, index=True)
    # D508 (revisione 0125): la specie da cui viene un PNG promosso da un esemplare (resta scritta anche quando
    # nessuna razza ha il suo nome)
    specie_id: Mapped[int | None] = mapped_column(ForeignKey("creatura.voce_id"), nullable=True, default=None,
                                                  index=True)
    # D589, D590 (revisione 0146): una personalità è un PNG senza corpo suo: `corpo_id` è il PNG che il corpo ce l'ha (e
    # che a sua volta non ne indica un altro). Sul corpo, `in_scena_id` = quale personalità si incontra adesso (vuoto:
    # lui stesso). Li scrive solo app/personalita.py
    corpo_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True, default=None,
                                                 index=True)
    in_scena_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    role: Mapped[str] = mapped_column(String(200), default="")
    note: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")  # D536: solo del Master
    last: Mapped[str] = mapped_column(Text, default="")
    secret: Mapped[str] = mapped_column(Text, default="")
    history: Mapped[list] = mapped_column(JSON, default=list)
    # Sezione PNG (app/png): comparsa → scheda semplificata → scheda completa. Nome e livello stanno solo nelle
    # colonne qui sopra, come ruolo e luogo (D534); `scheda` tiene il resto (provenienza con seme, sette campi, ingressi dei numeri, stato per
    # partita, immagini). NULL = PNG scritto a mano prima della sezione PNG.
    dettaglio: Mapped[str] = mapped_column(String(20), default="completa", server_default="completa")
    scheda: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class Issue(Base):
    __tablename__ = "issues"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    sev: Mapped[str] = mapped_column(String(10))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    decision: Mapped[str | None] = mapped_column(Text, nullable=True)


class ForgeEntry(ConSessione, Base):
    """Voce della libreria della campagna creata con la Forgia del Master (skill, classe, razza, titolo, PNG,
    incontro, incantesimo, miracolo). `data` = ciò che il wizard ha raccolto e che non è di nessun'altra tabella;
    `closed` = chiusura di un incontro. La scrive solo app/libreria_forgia.py.
    `abilita_id` = la definizione del catalogo di una skill, di un incantesimo o di un miracolo: dio, sfere, categoria,
    potenza e meccanica si leggono da lì e nella voce non se ne tiene copia. Le abilità non si cancellano (si
    archiviano): la foreign key non ha `ondelete`. `titolo_id` (passo 9) = allo stesso modo, il titolo del catalogo. `assigned_to` e `npc_id`: se il PG o il PNG viene eliminato la voce
    resta e perde il collegamento (SET NULL)."""
    __tablename__ = "forge_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    name: Mapped[str] = mapped_column(String(100))
    summary: Mapped[str] = mapped_column(Text, default="")
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    assigned_to: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True, default=None,
                                               index=True)
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    # passo 9: il titolo del catalogo che la voce indica (un titolo della Forgia nasce nel catalogo, D18)
    titolo_id: Mapped[int | None] = mapped_column(ForeignKey("titolo.voce_id"), nullable=True, default=None, index=True)
    # passo 11: allo stesso modo, la classe o la razza del catalogo che una classe o una razza della Forgia è diventata
    classe_id: Mapped[int | None] = mapped_column(ForeignKey("classe.voce_id"), nullable=True, default=None, index=True)
    razza_id: Mapped[int | None] = mapped_column(ForeignKey("razza.voce_id"), nullable=True, default=None, index=True)
    closed: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    created_at: Mapped[str] = istante()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class IncontroBottino(Base):
    """**Il bottino di un incontro della Forgia** (D553, revisione 0139): un oggetto del catalogo con la sua quantità.
    Alla vittoria arriva nella chiusura dello scontro, e il Master lo dà ai PG. Il testo libero del bottino
    (`data.lootNote` della voce) resta accanto, come contratto per chi lo scriverà in seguito. Solo
    app/libreria_forgia.py la scrive."""
    __tablename__ = "incontro_bottino"
    __table_args__ = (
        CheckConstraint("quantita >= 1", name="quantita"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incontro_id: Mapped[int] = mapped_column(ForeignKey("forge_entries.id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    quantita: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")


class Scontro(ConSessione, Base):
    """Scontro in corso sulla plancia: stato completo del motore (`engine.py`) — ordine dei turni, combattenti,
    status, effetti in attesa, registro. Uno solo attivo alla volta. `history` = ultimi stati per «Annulla»
    (non inviati al client). Le risorse dei PG restano sincronizzate con le loro righe (`pg_risorsa`)."""
    __tablename__ = "scontri"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    encounter_id: Mapped[int | None] = mapped_column(ForeignKey("forge_entries.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)  # l'incontro della Forgia
    state: Mapped[dict] = mapped_column(JSON, default=dict)
    history: Mapped[list] = mapped_column(JSON, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[str] = istante()
    closed_at: Mapped[str | None] = istante_o_nulla()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    # D409 (revisione 0100): le ore di gioco in cui lo scontro è cominciato e finito (la sessione: `ConSessione`);
    # vuote per gli scontri di prima. La lettura della sessione le racconta (app/racconto.py)
    ora_inizio: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    ora_fine: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    __mapper_args__ = {"version_id_col": version}


class Roll(Quando, Base):
    """Tiro d100 al tavolo (plancia). Il risultato lo genera il server: tens/units dai d10, natural 1–100
    (00 + 0 = 100), total = natural + somma dei `mods` allegati.
    `call` = dichiarazione prima del tiro, `crit` = critico calcolato dal server sul naturale (vedi `table.crit_of`). `char_id` None = tiro del Master (anche segreto)."""
    __tablename__ = "rolls"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    char_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=True, index=True,
                                                default=None)
    # l'utente che ha tirato; vuoto solo in un tiro di prima della 0133 il cui utente non c'è più
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reason: Mapped[str] = mapped_column(String(120), default="")
    tens: Mapped[int] = mapped_column(Integer)
    units: Mapped[int] = mapped_column(Integer)
    natural: Mapped[int] = mapped_column(Integer)
    mods: Mapped[list] = mapped_column(JSON, default=list)  # [{kind, name, mod, text}]
    total: Mapped[int] = mapped_column(Integer)
    call: Mapped[str | None] = mapped_column(String(10), nullable=True, default=None)  # "sopra" | "sotto" dichiarato prima
    crit: Mapped[str | None] = mapped_column(String(15), nullable=True, default=None)  # None | "critico" | "supercritico"
    secret: Mapped[bool] = mapped_column(Boolean, default=False)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("roll_requests.id", ondelete="SET NULL"), nullable=True,
                                                   default=None)
    # D499 (revisione 0117): la soglia del tiro, copiata dalla richiesta a cui risponde; vuota = tiro libero (decide il
    # Master). L'esito si calcola (app/esito_tiro.py), con le rettifiche del Master (`roll_rettifica`)
    soglia: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D504 (revisione 0120): `ora_gioco` è il presente del PG, o l'orologio per il Master; vuota per i tiri di prima: il
    # registro mostra allora l'ora vera


class RollRequest(Base):
    """Richiesta di tiro del Master a un PG: `aperta` finché il giocatore non risponde con un tiro (`risolta`, `roll_id`)."""
    __tablename__ = "roll_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    char_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    what: Mapped[str] = mapped_column(String(80))
    note: Mapped[str] = mapped_column(String(200), default="")
    status: Mapped[str] = mapped_column(String(10), default="aperta")
    # `use_alter`: il tiro indica già la richiesta (`rolls.request_id`); così l'ordine delle tabelle resta definito
    roll_id: Mapped[int | None] = mapped_column(ForeignKey("rolls.id", ondelete="SET NULL", use_alter=True),
                                                nullable=True, default=None)
    created_at: Mapped[str] = istante()
    # D499 (revisione 0117): la soglia che il Master chiede e la dichiarazione attesa (sopra/sotto); vuote = non dette
    soglia: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    call: Mapped[str | None] = mapped_column(String(10), nullable=True, default=None)


class JournalEntry(Quando, Base):
    """Pagina del diario dell'avventuriero: appunti di un utente, legati facoltativamente a un suo PG.
    `visibility` = "privato" (solo l'autore) o "gruppo" (tutti i giocatori e il Master).
    `attachments` = istantanee di tiri, oggetti, titoli, skill, talenti e missioni (per id, D255) al momento dell'allegato:
    [{kind, ref, label, detail, rarity}] (restano leggibili anche se l'elemento poi cambia o sparisce)."""
    __tablename__ = "journal_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # vuoto solo in una pagina di prima della 0133 il cui autore non c'è più
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    char_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="SET NULL"), nullable=True,
                                                index=True, default=None)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text, default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    attachments: Mapped[list] = mapped_column(JSON, default=list)
    visibility: Mapped[str] = mapped_column(String(10), default="privato")
    pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    # D389 (revisione 0093): `ora_gioco` è quella a cui la pagina è scritta; l'autore la corregge
    updated_at: Mapped[str] = istante()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class Ticket(Base):
    """Richiesta di un giocatore al Master: proposta di funzione, di contenuto o domanda sul regolamento.
    Stati: aperta → in_esame → risolta | respinta (oppure ritirata dall'autore). Chiusa (`closed_at`), dopo
    `config.TICKET_ARCHIVE_DAYS` giorni va in archivio (`archived_at`) e da lì è solo leggibile.
    Le richieste di decisione (kind «decisione», D13) usano le colonne `decisione_tipo`…`deciso_at`: vedi app/decisioni.py."""
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("decisione_tipo IS NULL OR " + _in("decisione_tipo", _TIPI_DECISIONE), name="decisione_tipo"),
        CheckConstraint("autore_tipo IS NULL OR " + _in("autore_tipo", _AUTORI_DECISIONE), name="autore_tipo"),
        CheckConstraint("(decisione_tipo IS NULL) = (kind <> 'decisione')", name="decisione_kind"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    char_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id"), nullable=True, default=None)
    kind: Mapped[str] = mapped_column(String(12))
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="aperta", index=True)
    answer: Mapped[str] = mapped_column(Text, default="")
    messages: Mapped[list] = mapped_column(JSON, default=list)  # [{by, by_name, role, text, at}]
    issue_id: Mapped[int | None] = mapped_column(ForeignKey("issues.id"), nullable=True, default=None)  # questione delle regole creata
    # Comunicazioni del Master al giocatore (kind "comunicazione"): destinatario, lettura; `meta` = dati di sistema
    # (evoluzione di una skill: {field, skill, ciclo, role, pair})
    recipient_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, default=None, index=True)
    seen_by_recipient: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    meta: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    seen_by_author: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[str] = istante()
    updated_at: Mapped[str] = istante()
    closed_at: Mapped[str | None] = istante_o_nulla()
    archived_at: Mapped[str | None] = istante_o_nulla(index=True)
    # Richieste di decisione (passo 2, D13): tipo, chi propone, contenuto validato per tipo con soli id, esito
    decisione_tipo: Mapped[str | None] = mapped_column(String(30), nullable=True, default=None, index=True)
    autore_tipo: Mapped[str | None] = mapped_column(String(12), nullable=True, default=None)
    contenuto: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    contenuto_versione: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    esito: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    deciso_da: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)
    deciso_da_tipo: Mapped[str | None] = mapped_column(String(12), nullable=True, default=None)
    deciso_at: Mapped[str | None] = istante_o_nulla()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class Legame(Base):
    """Freccia della mappa dei legami (alla «relationship map» di Vampire): da un nodo a un altro, con un tipo e una
    nota. Ogni **estremo** è tipato (D523, revisione 0133): una colonna per genere, con la sua chiave esterna
    (portatore, voce di un regno o di un'organizzazione, possedimento, persona scritta a mano), e ne ha una sola. Nei
    JSON è la chiave di un nodo, `da` e `a` ("pg:3": app/estremi.py). Tolto un nodo, i suoi legami se ne vanno.
    `char_id` = PG nella cui mappa sta il legame (scritto dal giocatore); NULL = legame del Master.
    Chi lo vede (D370, D373): l'autore e il Master; gli altri PG solo con una visione che il Master scrive (tabella
    `visione`, app/visione.py, revisione 0083). «Tutti» non c'è più (revisione 0080): un legame è di chi lo prova.
    I segreti stanno a parte (SegretoLegame, rotte /api/legami/segreti)."""
    __tablename__ = "legami"
    __table_args__ = (CheckConstraint(estremi.uno_solo("da_"), name="da"), CheckConstraint(estremi.uno_solo("a_"), name="a"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    char_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=True,
                                                index=True, default=None)
    autore_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    da_portatore_id, da_regno_id, da_possedimento_id, da_persona_id = estremi.colonne()
    a_portatore_id, a_regno_id, a_possedimento_id, a_persona_id = estremi.colonne()
    da_pg_id, da_npc_id, da_creatura_id = estremi.attori_di("da_")
    a_pg_id, a_npc_id, a_creatura_id = estremi.attori_di("a_")
    da = estremi.chiave("da_")
    a = estremi.chiave("a_")
    tipo_id: Mapped[int] = mapped_column(ForeignKey("tipo_legame.voce_id"), index=True)  # D519: un tipo del catalogo
    nota: Mapped[str] = mapped_column(Text, default="")
    reciproco: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[str] = istante()
    updated_at: Mapped[str] = istante()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class SegretoLegame(Base):
    """Verità nascosta dietro un legame (uno per legame): il tipo vero e una nota. La vedono solo il Master e i PG a cui
    il Master l'ha rivelata (una visione, D373). Ha rotte sue (/api/legami/segreti), pensate anche per strumenti e agenti del Master."""
    __tablename__ = "segreti_legami"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    legame_id: Mapped[int] = mapped_column(ForeignKey("legami.id", ondelete="CASCADE"), unique=True, index=True)
    # D519: il tipo vero, un tipo del catalogo; None = lo stesso tipo del legame
    tipo_id: Mapped[int | None] = mapped_column(ForeignKey("tipo_legame.voce_id"), nullable=True, index=True,
                                                default=None)
    nota: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[str] = istante()
    updated_at: Mapped[str] = istante()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class MappaDisposizione(Base):
    """La mappa dei legami come un utente l'ha ridisposta trascinando i nodi (`MappaPosizione`): quella di un PG
    (`char_id`), o quella intera del Master (vuoto). Solo per chi guarda: non cambia la mappa degli altri."""
    __tablename__ = "mappa_disposizioni"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    char_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=True,
                                                default=None, index=True)
    updated_at: Mapped[str] = istante()


class MappaPosizione(Base):
    """Dove sta un nodo in una mappa ridisposta (`MappaDisposizione`): il nodo è tipato come l'estremo di un legame
    (revisione 0133). Tolto il nodo, la posizione se ne va."""
    __tablename__ = "mappa_posizione"
    __table_args__ = (CheckConstraint(estremi.uno_solo(""), name="nodo"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    disposizione_id: Mapped[int] = mapped_column(ForeignKey("mappa_disposizioni.id", ondelete="CASCADE"), index=True)
    portatore_id, regno_id, possedimento_id, persona_id = estremi.colonne()
    pg_id, npc_id, creatura_id = estremi.attori_di("")
    nodo = estremi.chiave("")
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)


class MappaPersona(Base):
    """Persona (o gruppo) scritta a mano su una mappa dei legami: il giocatore annota chi ha incontrato anche se il
    Master non gliel'ha presentato. `char_id` = PG che l'ha scritta (NULL = del Master). Il Master può collegarla a
    un PNG dell'archivio (`npc_id`): per lui diventa quel PNG, il giocatore continua a vederla con il suo nome."""
    __tablename__ = "mappa_persone"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    char_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=True,
                                                index=True, default=None)
    nome: Mapped[str] = mapped_column(String(80))
    nota: Mapped[str] = mapped_column(Text, default="")
    npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True, default=None,
                                               index=True)
    created_at: Mapped[str] = istante()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class TipoLegame(Base):
    """**Un tipo di legame della mappa** (D519, revisione 0129): una voce del catalogo (famiglia, rivalità, «Mentore
    di»…), come il tipo di relazione fra regni. Il nome è l'etichetta della freccia; `tono` ne dà il colore (vocabolario
    chiuso del motore, `_TONI_LEGAME`); `ordine` è il posto nell'elenco. Un tipo nascosto dal Master è una voce
    archiviata: non si sceglie per i legami nuovi, quelli che ci sono lo tengono."""
    __tablename__ = "tipo_legame"
    __table_args__ = (CheckConstraint(_in("tono", _TONI_LEGAME), name="tono"),)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    tono: Mapped[str] = mapped_column(String(10), nullable=False, default="neutro", server_default="neutro")
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    voce: Mapped["Voce"] = relationship(lazy="joined")


# ---------- Catalogo (passo 1 della migrazione a entità, docs/migrazione/SCHEMA.md §2) ----------

class Voce(Base):
    """Scheda comune di ogni contenuto del mondo: id e nome bastano (D6). Il tipo aggiunge una tabella propria
    nei passi successivi, con chiave primaria uguale a `voce.id`. Non si cancella: si archivia."""
    __tablename__ = "voce"
    __table_args__ = (
        UniqueConstraint("tipo", "sottotipo", "nome_norm"),
        # Serve solo a `abilita`: la sua foreign key (voce_id, sottotipo) garantisce che il tipo scritto accanto
        # all'abilità sia quello della voce (passo 7a).
        UniqueConstraint("id", "sottotipo"),
        CheckConstraint(_in("tipo", _TIPI_VOCE), name="tipo"),
        CheckConstraint(_in("stato", _STATI_VOCE), name="stato"),
        # D113 (revisione 0036): l'id di una voce cancellata non si dà mai a un'altra (regola 2316)
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(20))
    sottotipo: Mapped[str] = mapped_column(String(20), default="", server_default="")
    nome: Mapped[str] = mapped_column(String(120))
    nome_norm: Mapped[str] = mapped_column(String(120))
    descrizione: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)  # NULL = non ancora definita
    stato: Mapped[str] = mapped_column(String(12), default="abbozzo", server_default="abbozzo")
    creata_da: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)
    x_ciclo: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)  # NULL = 10 (D8, D11)
    created_at: Mapped[str] = istante()
    updated_at: Mapped[str] = istante()
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    __mapper_args__ = {"version_id_col": version}


class VoceAlias(Base):
    """Altri nomi di una voce («Umana», «Umani» per Umano): servono solo alla ricerca, mai al motore (D6)."""
    __tablename__ = "voce_alias"
    __table_args__ = (UniqueConstraint("testo_norm", "voce_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    testo: Mapped[str] = mapped_column(String(120))
    testo_norm: Mapped[str] = mapped_column(String(120), index=True)


class VoceFlag(Base):
    """Comportamento di una voce letto dal motore (es. `fede` su una statistica). Nomi chiusi: app/catalogo.FLAGS."""
    __tablename__ = "voce_flag"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    flag: Mapped[str] = mapped_column(String(40), primary_key=True)
    valore: Mapped[Any] = mapped_column(JSON, nullable=True, default=None)


def _con_flag(flag: str, voce_id) -> Any:
    """Un flag del catalogo letto come una colonna (vero o falso) della tabella propria della voce."""
    return column_property(exists().where(VoceFlag.voce_id == voce_id, VoceFlag.flag == flag)
                           .correlate_except(VoceFlag))


# ---------- Statistiche (passo 3, SCHEMA.md §3.1 e §4.1) ----------

class Statistica(Base):
    """Statistica del catalogo. Le quattro `di_sistema` (STR, DEX, VIT, INT) esistono su ogni PG e il loro codice
    non cambia; tutte le altre sono emergenti. Fede e Fortuna si riconoscono dal flag della voce, mai dal codice."""
    __tablename__ = "statistica"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    codice: Mapped[str] = mapped_column(String(10), unique=True)
    di_sistema: Mapped[bool] = _con_flag("di_sistema", voce_id)  # D526: il flag «usata dal motore», solo lettura
    voce: Mapped[Voce] = relationship(lazy="joined")


class PgStatistica(Base):
    """Riga di statistica sulla scheda di un portatore (PG o PNG; le creature di oggi non hanno statistiche). Le colonne sono
    quelle della scheda di oggi. `ordine` = posizione sulla scheda.
    **La colonna «Titoli» non si salva** (passo 9, D21): si calcola in lettura dai titoli posseduti. La colonna
    `titoli` del database, con il numero scritto a mano prima del passo 9, è stata tolta dalla revisione 0035 (D107).
    Eliminato il portatore, le sue righe spariscono con lui (ON DELETE CASCADE)."""
    __tablename__ = "pg_statistica"
    __table_args__ = (
        UniqueConstraint("portatore_id", "statistica_id"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    iniziale: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    creazione: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    investiti: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    levelup: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    altro: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    note: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    statistica: Mapped[Statistica] = relationship(lazy="joined")


# ---------- Risorse, formule, contesti (passo 4, SCHEMA.md §3.2 e §4.2) ----------

class Contesto(Base):
    """Ciò che un portatore fa mentre il tempo passa (combattimento, fuori, meditazione…): voce aperta, il Master ne
    crea di nuove (D15, D26). Il motore riconosce quello del turno di scontro dal flag `turno_scontro`, mai dal nome."""
    __tablename__ = "contesto"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    voce: Mapped[Voce] = relationship(lazy="joined")


# ---------- Calendari (D261, D379, D380; revisione 0086) ----------

class Calendario(Base):
    """**Un calendario** (D380): una voce del catalogo che dice come si legge l'orologio della campagna (secondi di
    gioco dall'apertura dell'MMO, D269). `rapporto_num / rapporto_den` = secondi del calendario per secondo di gioco
    (Aethermoor 1/1; il mondo reale della finzione 1/3: un'ora reale vale tre ore di gioco). La data all'apertura
    dell'MMO: `inizio_anno`, `inizio_giorno` dell'anno (da 0), `inizio_secondi` del giorno. `settimana_scarto` = il
    giorno della settimana (indice) del giorno 0 del calendario. `principale` = quello con cui lo schermo scrive le
    date: uno solo, lo tiene app/calendari.py. La lettura è `app/calendari.py`, `data`."""
    __tablename__ = "calendario"
    __table_args__ = (
        CheckConstraint("rapporto_num >= 1 AND rapporto_den >= 1", name="rapporto"),
        CheckConstraint("inizio_anno >= 0 AND inizio_giorno >= 0 AND inizio_secondi >= 0 AND inizio_secondi < 86400",
                        name="inizio"),
        CheckConstraint("settimana_scarto >= 0", name="settimana_scarto"),
    )
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    voce: Mapped[Voce] = relationship(lazy="joined")
    principale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    rapporto_num: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    rapporto_den: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    inizio_anno: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    inizio_giorno: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    inizio_secondi: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    settimana_scarto: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class CalendarioMese(Base):
    """Un mese di un calendario (D380), nel suo `ordine` (da 0), con quanti `giorni` ha."""
    __tablename__ = "calendario_mese"
    __table_args__ = (UniqueConstraint("calendario_id", "ordine"), UniqueConstraint("calendario_id", "nome"),
                      CheckConstraint("ordine >= 0", name="ordine"),
                      CheckConstraint("giorni >= 1 AND giorni <= 1000", name="giorni"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calendario_id: Mapped[int] = mapped_column(ForeignKey("calendario.voce_id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False)
    nome: Mapped[str] = mapped_column(String(40), nullable=False)
    giorni: Mapped[int] = mapped_column(Integer, nullable=False)


class CalendarioGiorno(Base):
    """Un giorno della settimana di un calendario (D380), nel suo `ordine` (da 0). Un calendario può non averne."""
    __tablename__ = "calendario_giorno"
    __table_args__ = (UniqueConstraint("calendario_id", "ordine"), UniqueConstraint("calendario_id", "nome"),
                      CheckConstraint("ordine >= 0", name="ordine"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calendario_id: Mapped[int] = mapped_column(ForeignKey("calendario.voce_id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False)
    nome: Mapped[str] = mapped_column(String(40), nullable=False)


class CalendarioEra(Base):
    """Un'era di un calendario (D380): dall'anno `dall_anno` all'anno `all_anno` escluso, in cui comincia
    l'era dopo («0–500, 500–800», come scrive l'ambientazione; vuoto: ancora aperta)."""
    __tablename__ = "calendario_era"
    __table_args__ = (UniqueConstraint("calendario_id", "nome"), UniqueConstraint("calendario_id", "dall_anno"),
                      CheckConstraint("dall_anno >= 0 AND (all_anno IS NULL OR all_anno > dall_anno)", name="anni"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calendario_id: Mapped[int] = mapped_column(ForeignKey("calendario.voce_id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(80), nullable=False)
    dall_anno: Mapped[int] = mapped_column(Integer, nullable=False)
    all_anno: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class CalendarioLuna(Base):
    """**Una luna di un calendario** (D510; revisione 0124), facoltativa: il Master scrive quanto dura il ciclo, in
    giorni del calendario (`ciclo_giorni`, anche con i decimali), e la fase all'apertura dell'MMO, cioè all'ora zero
    dell'orologio (`fase_zero`, la frazione del ciclo da 0 a 1: 0 la luna nuova, 0,5 la piena). `fasi` = i nomi delle
    fasi in ordine dalla luna nuova (vuoto: quelli di partenza, app/calendari.py `FASI_LUNA`). È un dato da leggere:
    nessun altro pezzo ne dipende (la mappa futura potrà incapsularlo, D510)."""
    __tablename__ = "calendario_luna"
    __table_args__ = (UniqueConstraint("calendario_id", "nome"),
                      CheckConstraint("ciclo_giorni > 0", name="ciclo"),
                      CheckConstraint("fase_zero >= 0 AND fase_zero < 1", name="fase_zero"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calendario_id: Mapped[int] = mapped_column(ForeignKey("calendario.voce_id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(40), nullable=False)
    ciclo_giorni: Mapped[float] = mapped_column(Float, nullable=False)
    fase_zero: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    fasi: Mapped[list | None] = mapped_column(JSON, nullable=True, default=None)


class Formula(Base):
    """Formula come dato (D9, D28): `base + Σ riferimento × moltiplicatore / divisore`. Mai una stringa da interpretare.
    `fonte` = da dove viene la regola, mostrato sulla scheda accanto al valore."""
    __tablename__ = "formula"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    base: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    fonte: Mapped[str] = mapped_column(String(80), nullable=False, default="Regole", server_default="Regole")
    termini: Mapped[list["FormulaTermine"]] = relationship(
        order_by="FormulaTermine.id", cascade="all, delete-orphan", lazy="selectin")


class FormulaTermine(Base):
    """Un termine di una formula: una statistica oppure il massimo di una risorsa (D28), mai entrambi.
    Una statistica o una risorsa che il portatore non ha vale zero."""
    __tablename__ = "formula_termine"
    __table_args__ = (
        CheckConstraint("(statistica_id IS NULL) <> (risorsa_max_id IS NULL)", name="riferimento"),
        CheckConstraint("divisore <> 0", name="divisore"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    formula_id: Mapped[int] = mapped_column(ForeignKey("formula.id", ondelete="CASCADE"), index=True)
    statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None)
    risorsa_max_id: Mapped[int | None] = mapped_column(ForeignKey("risorsa.voce_id"), nullable=True, default=None)
    moltiplicatore: Mapped[float] = mapped_column(Float, nullable=False, default=1, server_default="1")
    divisore: Mapped[float] = mapped_column(Float, nullable=False, default=1, server_default="1")


class Risorsa(Base):
    """Risorsa del catalogo. Le tre `di_sistema` (HP, MP, SP) esistono su ogni PG; le altre (KI e le future) le crea il
    Master. Il massimo non si salva: è `formula_max` più i bonus degli oggetti. Il codice è solo la chiave con cui le
    API e le meccaniche salvate indicano la risorsa; nel programma vale l'id. `aspetto` dice solo come si mostra: una
    barra, oppure un contatore a tacche per le risorse che si accumulano e si spendono (le «cariche» di D43)."""
    __tablename__ = "risorsa"
    __table_args__ = (CheckConstraint(_in("aspetto", _ASPETTI_RISORSA), name="aspetto"),)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    codice: Mapped[str] = mapped_column(String(10), unique=True)
    di_sistema: Mapped[bool] = _con_flag("di_sistema", voce_id)  # D526: il flag «usata dal motore», solo lettura
    colore: Mapped[str] = mapped_column(String(20), nullable=False, default="", server_default="")
    formula_max_id: Mapped[int] = mapped_column(ForeignKey("formula.id"))
    aspetto: Mapped[str] = mapped_column(String(8), nullable=False, default="barra", server_default="barra")
    voce: Mapped[Voce] = relationship(lazy="joined")
    formula_max: Mapped[Formula] = relationship(lazy="joined", foreign_keys=[formula_max_id])
    rigenerazioni: Mapped[list["RisorsaRigenerazione"]] = relationship(
        order_by="RisorsaRigenerazione.id", cascade="all, delete-orphan", lazy="selectin")


class RisorsaRigenerazione(Base):
    """Regola di rigenerazione di una risorsa in un contesto: `formula` ogni `ogni_secondi` (D15). Senza una riga per
    il contesto in corso la risorsa non si rigenera. `chiave`, `etichetta` e `unita` dicono come la regola compare fra
    i valori derivati della scheda (chiave anche dei bonus degli oggetti); senza chiave non compare."""
    __tablename__ = "risorsa_rigenerazione"
    __table_args__ = (
        UniqueConstraint("risorsa_id", "contesto_id"),
        CheckConstraint("ogni_secondi > 0", name="ogni_secondi"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    risorsa_id: Mapped[int] = mapped_column(ForeignKey("risorsa.voce_id"), index=True)
    contesto_id: Mapped[int] = mapped_column(ForeignKey("contesto.voce_id"), index=True)
    formula_id: Mapped[int] = mapped_column(ForeignKey("formula.id"))
    ogni_secondi: Mapped[int] = mapped_column(Integer)
    chiave: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None, unique=True)
    etichetta: Mapped[str | None] = mapped_column(String(120), nullable=True, default=None)
    unita: Mapped[str] = mapped_column(String(40), nullable=False, default="", server_default="")
    formula: Mapped[Formula] = relationship(lazy="joined")


class PgRisorsa(Base):
    """Valore attuale di una risorsa su un portatore: PG, PNG o esemplare di creatura (passo 6b: i PV di una creatura
    in uno scontro). Avere la riga di una risorsa del catalogo significa possederla. `attuale` vuoto = mai toccata:
    vale il massimo. Eliminato il portatore, le sue righe spariscono con lui (ON DELETE CASCADE)."""
    __tablename__ = "pg_risorsa"
    __table_args__ = (
        UniqueConstraint("portatore_id", "risorsa_id"),
        CheckConstraint("massimo IS NULL OR massimo >= 0", name="massimo"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    risorsa_id: Mapped[int] = mapped_column(ForeignKey("risorsa.voce_id"), index=True)
    attuale: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D15, D29, D125 (revisione 0053): il massimo di un **esemplare di creatura**, scritto dallo scontro da cui viene
    # (la riga dell'incontro): vale al posto della formula, che un esemplare senza statistiche non sa calcolare. Vuoto
    # = non scritto (un PG o un PNG, o un esemplare di prima: vale il valore attuale, `risorse.creatura_input`)
    massimo: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


# ---------- Sfere e dei (passo 5, SCHEMA.md §3.3) ----------

class Sfera(Base):
    """Sfera della magia: voce del catalogo. È anche un tipo di danno: il danno di una sfera è la sfera stessa, per
    id (D41; app/tipi_danno.py). Il grado di un PG in una sfera resta una skill (passo 7). `codice` è solo la chiave
    con cui le bozze della Forgia e le abilità salvate indicano la sfera («Vis»); nel programma vale l'id.
    `note_gradi` è facoltativo: vuoto = non ancora definito. Il resto è ciò che la Forgia mostra oggi: l'elemento («Fuoco»), il
    giudizio di compatibilità con le sfere per cui non c'è una riga in `sfera_compatibilita`, la nota sulle
    combinazioni e la metamagia propria della sfera."""
    __tablename__ = "sfera"
    __table_args__ = (
        CheckConstraint(_in("compat_predefinita", _GIUDIZI_SFERA), name="compat_predefinita"),
    )
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    codice: Mapped[str] = mapped_column(String(40), unique=True)
    elemento: Mapped[str] = mapped_column(String(40), nullable=False, default="", server_default="")
    note_gradi: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    compat_predefinita: Mapped[str] = mapped_column(String(1), nullable=False, default="N", server_default="N")
    nota_compat: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    metamagia_nome: Mapped[str | None] = mapped_column(String(80), nullable=True, default=None)
    metamagia_testo: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    voce: Mapped[Voce] = relationship(lazy="joined")
    giudizi: Mapped[list["SferaCompatibilita"]] = relationship(
        foreign_keys="SferaCompatibilita.sfera_id", order_by="SferaCompatibilita.altra_id",
        cascade="all, delete-orphan", lazy="selectin")


class SferaCompatibilita(Base):
    """Come la sfera `sfera_id` giudica la combinazione con `altra_id`. È il punto di vista di una sola delle due:
    se i due punti di vista differiscono vale il più severo (rules.pair_compat). Senza riga vale
    `sfera.compat_predefinita`."""
    __tablename__ = "sfera_compatibilita"
    __table_args__ = (
        CheckConstraint(_in("giudizio", _GIUDIZI_SFERA), name="giudizio"),
        CheckConstraint("sfera_id <> altra_id", name="due_sfere"),
    )
    sfera_id: Mapped[int] = mapped_column(ForeignKey("sfera.voce_id"), primary_key=True)
    altra_id: Mapped[int] = mapped_column(ForeignKey("sfera.voce_id"), primary_key=True, index=True)
    giudizio: Mapped[str] = mapped_column(String(1))


class Dominio(Base):
    """Dominio divino (D41): l'aspetto della realtà che appartiene a una divinità invece che alla magia, il
    contraltare divino della sfera (Luce, Ombra). È una voce del catalogo ed è un tipo di danno, per id: quello dei
    miracoli concessi dal suo dio (app/tipi_danno.py). **È un albero (D152)**: `genitore_id` è il dominio da cui
    deriva (vuoto = non deriva da nessuno), e il danno di un dominio derivato è anche danno del genitore (D41: una
    resistenza alla Luce riduce il danno del Sole). Ogni dominio è di un dio solo e ogni dio ha il suo
    (`Dio.dominio_id`, unico e obbligatorio). Solo app/dei.py lo legge e lo scrive."""
    __tablename__ = "dominio"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    genitore_id: Mapped[int | None] = mapped_column(ForeignKey("dominio.voce_id"), nullable=True, default=None,
                                                    index=True)
    voce: Mapped[Voce] = relationship(lazy="joined")


class Dio(Base):
    """Divinità: voce del catalogo (nome, e come descrizione ciò su cui regna). I miracoli e il favore la raggiungono
    per id (D16). `chiave` è solo ciò che le bozze della Forgia salvano per indicarla («luxor»). `affini` = le nature
    di miracolo del suo dominio (chiavi di rules.MIRACLE_NATURES); `voti` = elenco di testi.
    `dominio_id` è il suo dominio divino (D41), obbligatorio e solo suo (D152: indice unico; D475 riporta D158: ogni
    dio ha il suo dominio, revisione 0109). Il nome del dominio è quello della sua voce.
    Nessun flag «originario» (D155, revisione 0048): è originario il dio il cui dominio non ha genitore."""
    __tablename__ = "dio"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    chiave: Mapped[str] = mapped_column(String(40), unique=True)
    dominio_id: Mapped[int] = mapped_column(ForeignKey("dominio.voce_id"), nullable=False, index=True, unique=True)
    epiteto: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    tono: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    voti: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    affini: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    voce: Mapped[Voce] = relationship(lazy="joined")
    dominio_rif: Mapped["Dominio"] = relationship(lazy="joined")


class Status(Base):
    """Definizione di uno status: voce del catalogo (nome, descrizione) più ciò che il motore ne legge (passo 6, D4).
    **Lo status agisce in proprio (D113)**: ciò che fa a chi lo porta («salta il turno», «assorbe danni», «−10% a ogni
    statistica») sta sulla sua voce, comportamenti fra i flag (`voce_flag`) e numeri fra le righe di `modificatore`.
    Può anche concedere abilità (`concessione`). «Alla scadenza applica» (D113 §6, D131): un'applicazione di status
    completa nella tabella `status_alla_scadenza` (anche lo status stesso: D119). `parent_id` è la
    derivazione: «Veleno forte» deriva da «Veleno», ne eredita i flag, ciò che concede e i campi lasciati vuoti, e per il motore è
    anche un Veleno (app/status.py, `catena_di`); gli altri genitori, oltre al primo, stanno in `status_genitore`
    (D122). **La regola di ramo (D122)**: `unibile` dice se gli status che discendono da questo possono stare insieme
    sullo stesso portatore (vuoto = non dichiarato: si eredita, e un capostipite che non dichiara vale «no»);
    `priorita` decide chi resta quando non possono (numero più basso, precedenza più alta; vuoto = ereditata, 1 alla
    radice); `eccezione_priorita` è l'eccezione «si unisce comunque» con la sua priorità (vuoto = nessuna eccezione).
    Niente categoria: la famiglia è l'albero di derivazione. `soglia` + `diventa_id`: raggiunti quegli stack lo status
    sparisce e diventa l'altro, da solo (D12). `durata_suggerita_s` è solo un suggerimento per chi lo applica, in
    secondi (D15); vuoto = perenne. Il tipo di danno predefinito del danno a turno o della resistenza è un riferimento
    (D41): uno dei tre tipi di sistema (`tipo_danno_sistema`) oppure la voce da cui nasce (`tipo_danno_voce_id`: una
    sfera, un dominio divino, uno status). Uno status che punta a se stesso è un tipo di danno: «Veleno» infligge
    danno da Veleno."""
    __tablename__ = "status"
    __table_args__ = (
        CheckConstraint(_in("polarita", _POLARITA_STATUS), name="polarita"),
        CheckConstraint("parent_id IS NULL OR parent_id <> voce_id", name="genitore"),
        CheckConstraint("diventa_id IS NULL OR diventa_id <> voce_id", name="diventa"),
        CheckConstraint("diventa_id IS NULL OR soglia IS NOT NULL", name="diventa_soglia"),
        CheckConstraint("soglia IS NULL OR soglia >= 1", name="soglia"),
        CheckConstraint("stack_max IS NULL OR stack_max >= 1", name="stack_max"),
        CheckConstraint("durata_suggerita_s IS NULL OR durata_suggerita_s >= 1", name="durata"),
        CheckConstraint("tipo_danno_sistema IS NULL OR " + _in("tipo_danno_sistema", _TIPI_DANNO_SISTEMA),
                        name="tipo_danno_sistema"),
        CheckConstraint("tipo_danno_sistema IS NULL OR tipo_danno_voce_id IS NULL", name="tipo_danno"),
    )
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None, index=True)
    # D122: la regola di ramo. Vuoti = non dichiarati (si ereditano)
    unibile: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=None)
    priorita: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    eccezione_priorita: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    polarita: Mapped[str] = mapped_column(String(8), nullable=False, default="neutro", server_default="neutro")  # D466
    durata_suggerita_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)  # NULL = perenne
    # D124: il suggerimento è «finché l'origine lo mantiene» (vale più di `durata_suggerita_s`); vuoto = non
    # dichiarato, si eredita
    durata_suggerita_origine: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=None)
    stack_max: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    soglia: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    diventa_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None)
    dispellabile: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    tipo_danno_sistema: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    tipo_danno_voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    voce: Mapped[Voce] = relationship(lazy="joined", foreign_keys=[voce_id])


class StatusAllaScadenza(Base):
    """**«Alla scadenza applica» (D113 §6, D131)**: quando un'istanza dello status `status_id` scade per durata, chi
    la portava riceve un'applicazione di status completa, la stessa forma di ogni altro veicolo (D4,
    app/applicazione.py): lo status `applica_status_id` (anche lo stesso status: D119), la durata dei tre tipi
    (`durata_s` in secondi, `perenne`, `finche_origine`; nessuno = la durata suggerita dello status che arriva), gli
    stack, l'intensità (`valore`), la probabilità in %. Una riga per status al più; un derivato senza riga eredita
    quella dell'antenato più vicino, intera. Revisione 0045: prima erano le due colonne `status.alla_scadenza_*`
    (0039). Solo app/status.py la legge e la scrive."""
    __tablename__ = "status_alla_scadenza"
    __table_args__ = (
        CheckConstraint("durata_s IS NULL OR durata_s >= 1", name="durata"),
        CheckConstraint("(durata_s IS NOT NULL) + perenne + finche_origine <= 1", name="una_durata"),
        CheckConstraint("stack >= 1", name="stack"),
        CheckConstraint("probabilita > 0 AND probabilita <= 100", name="probabilita"),
    )
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), primary_key=True)
    applica_status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id"), index=True)
    durata_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    perenne: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    finche_origine: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    stack: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    valore: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    probabilita: Mapped[float] = mapped_column(Float, nullable=False, default=100, server_default="100")


class StatusMostra(Base):
    """**Che cosa uno status mostra a chi lo ha messo** (D717): finché dura, chi l'ha applicato vede quel campo della
    visione (`campo`, "" = tutto) di chi lo porta, con quel `grado`. «Pedinato» mostra le routine, un marchio la vita. Una
    riga per campo; un derivato senza righe eredita quelle dell'antenato più vicino, tutte. Revisione 0179. Solo
    app/status.py la legge e la scrive."""
    __tablename__ = "status_mostra"
    __table_args__ = (
        CheckConstraint(_in("campo", _CAMPI_VISIONE), name="campo"),
        CheckConstraint(f"grado >= 1 AND grado <= {_GRADO_VISIONE_MAX}", name="grado"),
    )
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), primary_key=True)
    campo: Mapped[str] = mapped_column(String(16), primary_key=True)
    grado: Mapped[int] = mapped_column(Integer, nullable=False)


class StatusGenitore(Base):
    """**Un genitore in più** di uno status (D122, come `abilita_genitore` di D99): «Ustione da freddo» deriva da
    «Assiderato» e da «Scottato», e per il motore è anche ciascuno dei due. `status.parent_id` resta **il primo
    genitore**; qui stanno solo gli altri, una riga per genitore. Chi risale gli antenati (`status.catena_di`) li
    percorre tutti e conta una volta sola un antenato comune. Mai sé stesso, mai un ciclo, mai un doppione del primo
    genitore: lo garantisce app/status.py, il solo modulo che legge e scrive questa tabella."""
    __tablename__ = "status_genitore"
    __table_args__ = (CheckConstraint("status_id <> genitore_id", name="distinti"),)
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), primary_key=True)
    genitore_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), primary_key=True, index=True)


class StatusCombinazione(Base):
    """Regola di combinazione fra due status (D12), creata dal Master: chi ha addosso `status_a_id` e `status_b_id`
    può vederli diventare `risultato_id`. Il sistema la riconosce e la propone (richiesta `combinazione_status`), non la
    applica mai da solo. L'ordine non conta: si salva con `status_a_id < status_b_id`. Vale anche per i derivati.
    **Risultato vuoto (D122, estensione di D12)**: accettata la combinazione, i due status si tolgono e non nasce
    nulla. Due regole uguali non si scrivono (lo controlla app/status.py: per SQLite due risultati vuoti sono diversi)."""
    __tablename__ = "status_combinazione"
    __table_args__ = (
        UniqueConstraint("status_a_id", "status_b_id", "risultato_id"),
        CheckConstraint("status_a_id < status_b_id", name="ordine"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status_a_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id"), index=True)
    status_b_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id"), index=True)
    risultato_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None)
    creata_da: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)


# ---------- Creature e istanze di status (passo 6b, SCHEMA.md §4.6 e §4.6b) ----------


class ConRarita:
    """**La rarità per id** (D3, D464; revisione 0107): ogni tabella con una rarità ha `rarita_id`, foreign key verso
    `rarita.voce_id`. `rarita` è la chiave stabile di quella rarità (sola lettura), per chi la mostra o la passa alle
    funzioni pure di app/rules.py: si legge dalla mappa d'identità della sessione (le rarità sono poche e restano in
    memoria), oppure dal quadro (app/quadro.py) per una riga non ancora in una sessione. Si scrive solo `rarita_id`,
    con l'id che dà `app/riferimenti.py` (`rarita`: un id, la chiave o il nome alla soglia)."""

    @property
    def rarita(self) -> str | None:
        rid = getattr(self, "rarita_id", None)
        if rid is None:
            return None
        from sqlalchemy.orm import object_session
        s = object_session(self)
        if s is not None:
            with s.no_autoflush:
                r = s.get(Rarita, rid)
            return r.chiave if r is not None else None
        from . import quadro  # import locale: il quadro legge i modelli solo dentro le sue funzioni
        return next((r["chiave"] for r in quadro.attuale()["rarita"] if r.get("id") == rid), None)


class Creatura(ConRarita, Base):
    """Voce del bestiario (D19): la specie. Bastano id e nome (D6): livello di base e rarità vuoti = non ancora
    definiti. `rarita` è la chiave del vocabolario chiuso (passo 9). Solo app/creature.py la legge e la scrive."""
    __tablename__ = "creatura"
    __table_args__ = (CheckConstraint("livello_base IS NULL OR livello_base >= 0", name="livello_base"),
                      CheckConstraint("taglia IS NULL OR " + _in("taglia", _TAGLIE), name="taglia"),
                      CheckConstraint("fugge_sotto_pct IS NULL OR (fugge_sotto_pct >= 1 AND fugge_sotto_pct <= 99)",
                                      name="fugge_sotto_pct"))
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    livello_base: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    # D344: un esemplare di questa specie si può cavalcare. Dalla revisione 0134 (D526) è un flag della voce
    cavalcabile: Mapped[bool] = _con_flag("cavalcabile", voce_id)
    # D407 (revisione 0100): la taglia che la specie propone a una riga di creature, come livello e rarità (D68);
    # vuota = non definita (la riga resta «Normale»)
    taglia: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    # D706 (revisione 0172): sotto quale parte della vita, in %, un suo esemplare scappa; vuota = combatte fino alla fine
    fugge_sotto_pct: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    voce: Mapped[Voce] = relationship(lazy="joined")


class SpecieMossa(Base):
    """**Quanto una specie preferisce una sua mossa** (D706, revisione 0172): fra le abilità pronte che può pagare un suo
    esemplare usa quella con la `priorita` più alta. Un'abilità senza riga vale 0. Solo app/creature.py la scrive."""
    __tablename__ = "specie_mossa"
    __table_args__ = (CheckConstraint("priorita > 0", name="priorita"),)
    creatura_id: Mapped[int] = mapped_column(ForeignKey("creatura.voce_id", ondelete="CASCADE"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    priorita: Mapped[int] = mapped_column(Integer, nullable=False)


class EsemplareMossa(Base):
    """**Quanto un esemplare preferisce una sua mossa** (D711, revisione 0174): la scrive il padrone di un pet. Un'abilità
    senza riga vale quanto dice la specie (`SpecieMossa`); 0 = nessuna preferenza. Solo app/creature.py la scrive."""
    __tablename__ = "esemplare_mossa"
    __table_args__ = (CheckConstraint("priorita >= 0", name="priorita"),)
    esemplare_id: Mapped[int] = mapped_column(ForeignKey("creatura_istanza.id", ondelete="CASCADE"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    priorita: Mapped[int] = mapped_column(Integer, nullable=False)


class SpecieStatistica(Base):
    """**Una statistica di una specie** (D345, revisione 0074): il valore `base` al livello di riferimento della specie
    (`creatura.livello_base`; vuoto = 1) e quanto `crescita` per ogni livello in più (o in meno). Il valore di un
    esemplare al livello L è `base + crescita × moltiplicatore della rarità × (L − riferimento)`, mai sotto zero: la
    rarità moltiplica la crescita (regole `crescita_<rarità>`, app/regole.py). Da quelle statistiche escono, con le
    formule di tutti, HP, MP, SP e rigenerazione dell'esemplare. Solo app/famigli.py la legge e la scrive."""
    __tablename__ = "specie_statistica"
    __table_args__ = (UniqueConstraint("creatura_id", "statistica_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    creatura_id: Mapped[int] = mapped_column(ForeignKey("creatura.voce_id", ondelete="CASCADE"), index=True)
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), index=True)
    base: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    crescita: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")


class CreaturaIstanza(ConRarita, Base):
    """Il singolo esemplare di una creatura: un portatore come un PG (D19). Nasce quando entra in uno scontro
    (`scontro_id` = l'ultimo scontro in cui è entrato) o quando si avvia l'incontro della Forgia da cui viene
    (`incontro_id`, D234); i suoi PV stanno in `pg_risorsa` e i suoi status in `status_istanza`, con `portatore_id`.
    `nome` = come si mostra («Lupo A»); vuoto = il nome della specie. Se l'incontro si toglie dalla libreria,
    l'esemplare resta senza incontro (SET NULL)."""
    __tablename__ = "creatura_istanza"
    __table_args__ = (CheckConstraint("livello >= 0", name="livello"),
                      CheckConstraint("exp_pct >= 0 AND exp_pct < 100", name="exp_pct"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id"), unique=True)  # D522: chi è, come portatore
    creatura_id: Mapped[int] = mapped_column(ForeignKey("creatura.voce_id"), index=True)
    nome: Mapped[str | None] = mapped_column(String(80), nullable=True, default=None)
    livello: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id"), nullable=True, default=None, index=True)
    incontro_id: Mapped[int | None] = mapped_column(ForeignKey("forge_entries.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    viva: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    created_at: Mapped[str] = istante()
    # D347 (revisione 0074): l'esperienza verso il livello dopo, in %, come per un PG: a 100 sale di livello da sé
    exp_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    # D349: ciò che di questo esemplare è scritto a mano (le passive dei famigli di prima); vuoto = niente
    descrizione: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    # D376 (revisione 0084): il possedimento-stalla a cui il pet è affidato; vuoto = con il padrone
    stalla_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    # D706, D707 (revisione 0172): la rarità di questo esemplare, se non è quella della sua specie (la preda migliore)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)
    creatura: Mapped[Creatura] = relationship(lazy="joined")

    @property
    def name(self) -> str:
        """Come si mostra (il nome, o quello della specie): lo stesso nome che i messaggi usano per PG e PNG."""
        return self.nome or self.creatura.voce.nome


class StatusIstanza(Base):
    """Uno status addosso a un portatore (D4): collegato alla definizione (`status_id`) e a chi lo porta, con dati
    propri. Solo app/status_istanze.py la scrive, con tre operazioni: applica, rimuovi, modifica.
    `durata_s` = secondi rimanenti (D15), vuoto = perenne. `valore` = intensità decisa da chi applica.
    `origine_voce_id` = la voce che l'ha causato, quando è una voce del catalogo (oggi lo status da cui nasce per
    soglia). Vuoto non vuol dire più «applicato dal Master»: come è arrivato lo dice `veicolo` (D55).
    **Origine (D55, passo 6c-3)**: `veicolo` = `mano` (il Master, a mano), `abilita` (un'abilità usata) o `sistema`
    (il programma: morte, combinazione, soglia, tempo); vuoto = non registrato, per le righe nate prima. Per
    un'abilità del catalogo (passo 7c): `origine_pg_abilita_id` = l'istanza che l'ha causato (vuota se l'istanza è
    stata tolta, o se l'abilità non è un'istanza: l'attacco base, l'abilità di una creatura) e `origine_voce_id` = la
    sua definizione; `usata_da_pg_id` = il PG che l'ha usata. Nessun nome salvato. `applicata_da` = l'utente che ha
    fatto la richiesta, sempre.
    Tre campi in più rispetto allo schema, serviti a non perdere ciò che lo scontro sa di un'istanza: `etichetta`
    (testo mostrato quando non è il nome della definizione: «Forma: Lupo»), `chiave` (a cosa si riferisce, quando è
    un vocabolario del motore: la statistica di combattimento di «Modifica», oppure uno dei tre tipi di danno di
    sistema) e `polarita` (solo quando la decide chi applica; vuoto = quella della definizione).
    `tipo_danno_voce_id` (D41) è il tipo di danno di un danno a turno, di una resistenza o di una vulnerabilità quando
    nasce da una voce del catalogo (sfera, dominio divino, status): lo stesso riferimento usato dal danno.
    `statistica_id` resta vuoto finché le modifiche non puntano a statistiche del catalogo (passo 8).
    Passo 6c-2: `visibile_al_giocatore` (D53) e `scatto_s` (D48)."""
    __tablename__ = "status_istanza"
    __table_args__ = (
        CheckConstraint("durata_s IS NULL OR durata_s >= 1", name="durata"),
        CheckConstraint("stack >= 1", name="stack"),
        CheckConstraint("polarita IS NULL OR " + _in("polarita", _POLARITA_STATUS), name="polarita"),
        CheckConstraint("veicolo IS NULL OR " + _in("veicolo", _VEICOLI_STATUS), name="veicolo"),
        # D89: il blocco indica un'abilità e il grado usabile insieme, o nessuno dei due
        CheckConstraint("(blocco_abilita_id IS NULL) = (blocco_grado IS NULL)", name="blocco"),
        CheckConstraint("blocco_grado IS NULL OR blocco_grado >= 1", name="blocco_grado"),
        CheckConstraint("blocco_rami IS NULL OR (blocco_abilita_id IS NOT NULL AND blocco_rami >= 0 AND blocco_rami <= 1)",
                        name="blocco_rami"),
        # D124: «finché l'origine lo mantiene» è un terzo tipo di durata, accanto ai secondi e al perenne
        CheckConstraint("finche_origine = 0 OR durata_s IS NULL", name="finche_origine"),
        CheckConstraint("occulta IS NULL OR occulta >= 1", name="occulta"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id"), index=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    durata_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)  # NULL = perenne
    stack: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    valore: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None)
    origine_voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    applicata_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, default=None)
    applicata_at: Mapped[str] = istante()
    etichetta: Mapped[str | None] = mapped_column(String(120), nullable=True, default=None)
    chiave: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None)
    polarita: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    tipo_danno_voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    # D53: lo decide il Master quando applica; uno status nascosto agisce ma il giocatore non lo riceve da nessuna API
    visibile_al_giocatore: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    # D714: di uno status nascosto su una copia, la Lettura che basta per accorgersene (vuoto = nessuna)
    occulta: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D48: secondi passati dall'ultimo scatto di un danno o di una cura a turno **perenne** (uno a tempo li conta
    # dalla durata che gli resta). Serve perché il risultato non dipenda da come il tempo viene diviso
    scatto_s: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # D55: l'origine (vedi sopra)
    veicolo: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    usata_da_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                              nullable=True, default=None)
    usata_da_pg_id = attore("usata_da_pg_id", "pg", "usata_da_portatore_id")
    usata_da_npc_id = attore("usata_da_npc_id", "npc", "usata_da_portatore_id")
    usata_da_creatura_id = attore("usata_da_creatura_id", "creatura", "usata_da_portatore_id")
    # D590 (revisione 0146): la personalità in scena di chi l'ha causato, se non era il PNG stesso (app/personalita.py)
    volto_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True, default=None,
                                                 index=True)
    origine_pg_abilita_id: Mapped[int | None] = mapped_column(ForeignKey("pg_abilita.id", ondelete="SET NULL"), nullable=True, default=None, index=True)
    # D124: chi l'ha causato quando non è un PG (D55 vale per ogni portatore: un PNG, l'esemplare di una creatura).
    # Al più uno dei tre `usata_da_*` è pieno
    # D124, la durata «finché l'origine lo mantiene»: `durata_s` è vuoto e il tempo non la fa scadere; si toglie
    # quando l'origine (`usata_da_*`, con l'abilità che lo mantiene) muore, perde l'abilità, smette di mantenerlo o
    # non è più insieme al portatore (D126). Lo controlla app/status_istanze.py (`controlla_mantenuti`)
    finche_origine: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    # D89, il **blocco**: lo status limita un'abilità del portatore a un grado usabile più basso del suo, per la
    # durata dello status. `blocco_abilita_id` = l'abilità del catalogo, per id; `blocco_grado` = il grado usabile;
    # `blocco_rami` = moltiplicatore del progresso dei rami che ne discendono (vuoto o 1 = nessun effetto, 0 = fermi).
    # Lo decide il Master quando applica. L'istanza personale non si tocca. Tolta l'abilità dal catalogo, il blocco
    # sparisce con lei
    blocco_abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), nullable=True, default=None, index=True)
    blocco_grado: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    blocco_rami: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D122: l'eccezione «si unisce comunque» data a questa istanza da un'abilità passiva di chi l'ha applicata, con
    # la sua priorità; vuoto = nessuna. Si scrive alla nascita e non cambia
    eccezione_priorita: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D120: ciò che l'istanza porta in più (gli effetti aggiunti); finiscono con lei
    aggiunte: Mapped[list["StatusIstanzaAggiunta"]] = relationship(
        order_by="StatusIstanzaAggiunta.id", cascade="all, delete-orphan", lazy="selectin")


class StatusIstanzaAggiunta(Base):
    """**Un effetto aggiunto** a un'istanza di status (D120): l'istanza porta anche ciò che lo status `status_id` fa
    da sé (i suoi flag e le sue righe), con l'intensità `valore`. Lo scrive, una volta alla nascita dell'istanza, un'
    abilità passiva di chi l'ha applicata (`aggiunta_status`); vale per chi porta l'istanza e finisce con lei (scade,
    si dissolve, si toglie: ON DELETE CASCADE). Solo app/status_istanze.py la scrive."""
    __tablename__ = "status_istanza_aggiunta"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status_istanza_id: Mapped[int] = mapped_column(ForeignKey("status_istanza.id", ondelete="CASCADE"), index=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id"), index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")


# ---------- Gli oggetti (D159–D170, pacchetto A, revisione 0049) ----------

class CategoriaOggetto(Base):
    """**Categoria degli oggetti** (D159): voce del catalogo senza altri campi, in un albero curato dal Master (macro
    categoria → sotto categoria). **Classifica soltanto**: nessun comportamento dipende dalla categoria (D112, D119).
    I genitori stanno tutti in `categoria_oggetto_genitore` (D160: più genitori). Solo app/oggetti.py la scrive."""
    __tablename__ = "categoria_oggetto"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    voce: Mapped[Voce] = relationship(lazy="joined")


class CategoriaOggettoGenitore(Base):
    """**Un genitore** di una categoria degli oggetti (D160): «Armi magiche» sta sotto «Armi». Una riga per genitore;
    nessuna riga = macro categoria. Diversamente da `status_genitore` e `abilita_genitore` non c'è un «primo genitore»
    in una colonna: una categoria non eredita nulla e non ha un posto principale nell'albero, quindi tutti i genitori
    valgono uguale. Mai sé stessa, mai un ciclo: lo garantisce app/oggetti.py."""
    __tablename__ = "categoria_oggetto_genitore"
    __table_args__ = (CheckConstraint("categoria_id <> genitore_id", name="distinti"),)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria_oggetto.voce_id", ondelete="CASCADE"), primary_key=True)
    genitore_id: Mapped[int] = mapped_column(ForeignKey("categoria_oggetto.voce_id", ondelete="CASCADE"), primary_key=True,
                                             index=True)


class Oggetto(ConRarita, Base):
    """**Definizione di un oggetto** (D163): voce del catalogo (nome, descrizione), uguale per tutte le copie. Le
    categorie (`oggetto_categoria`: D160), gli slot che occupa (`oggetto_slot`) e i requisiti sulle statistiche
    (`oggetto_requisito`) stanno in tabelle proprie. È una voce, quindi può essere la fonte di una concessione
    (`concessione.fonte_id`): ciò che concede e il suo uso arrivano con il pacchetto B.
    - `valore`: quanto vale, in **corone** (D161). Contratto: si scrive ma il programma non lo legge. Vuoto = non
      definito.
    - `peso` (kg) e `durabilita_max`: dati mostrati, regole in seguito (D167). Vuoti = non definiti.
    - `impilabile`: le copie dello stesso portatore stanno in una sola istanza con una quantità (D163). Un oggetto con
      le cariche sull'istanza non si impila (D204, CHECK `impilabile_cariche`, revisione 0055): ogni copia ha le sue.
    - `livello_richiesto`: il requisito di livello; vuoto = nessuno. Chi non raggiunge i requisiti non lo indossa
      (D649).
    - **L'uso** (D165, D166, D174; pacchetto B): `uso_id` = l'abilità del catalogo che usare l'oggetto esegue (bere
      la pozione, colpire con l'arma, leggere la pergamena: un'attiva, una skill o un incantesimo), con la sua
      meccanica, i suoi costi, la sua ricarica e i suoi bersagli; vuoto = non si usa. `uso_grado` (D174): il grado a
      cui la esegue, qualunque sia il grado di chi la usa; vuoto = 1. `uso_consuma`: usarlo consuma una copia (a zero
      l'istanza sparisce). `uso_vale_se`: si usa mentre è indossato oppure mentre lo si possiede (dalla borsa), come
      ciò che concede (D164); c'è solo con l'uso.
    Ciò che concede e le statistiche che dà sono righe di `concessione` e `fonte_statistica` con la definizione come
    fonte. Solo app/oggetti.py la legge e la scrive."""
    __tablename__ = "oggetto"
    __table_args__ = (
        CheckConstraint("valore IS NULL OR valore >= 0", name="valore"),
        CheckConstraint("peso IS NULL OR peso >= 0", name="peso"),
        CheckConstraint("durabilita_max IS NULL OR durabilita_max >= 1", name="durabilita_max"),
        CheckConstraint("livello_richiesto IS NULL OR livello_richiesto >= 1", name="livello_richiesto"),
        CheckConstraint("(uso_id IS NULL) = (uso_vale_se IS NULL)", name="uso_vale_se"),
        CheckConstraint("uso_vale_se IS NULL OR " + _in("uso_vale_se", _VALE_SE), name="uso_vale_se_valori"),
        CheckConstraint("uso_grado IS NULL OR (uso_id IS NOT NULL AND uso_grado >= 1)", name="uso_grado"),
        # D166 (revisione 0053): la carica sull'istanza, solo con l'uso; si ricarica solo se ci sono cariche
        CheckConstraint("uso_cariche IS NULL OR (uso_id IS NOT NULL AND uso_cariche >= 1)", name="uso_cariche"),
        CheckConstraint("uso_ricarica_s IS NULL OR (uso_cariche IS NOT NULL AND uso_ricarica_s >= 1)",
                        name="uso_ricarica_s"),
        # D204 (revisione 0055): le cariche si contano copia per copia, quindi un oggetto con cariche non si impila
        CheckConstraint("impilabile = 0 OR uso_cariche IS NULL", name="impilabile_cariche"),
        # D404 (revisione 0099): gli slot per gli incantesimi di un grimorio
        CheckConstraint("slot_incantesimi IS NULL OR slot_incantesimi >= 1", name="slot_incantesimi"),
        CheckConstraint("danno_base IS NULL OR danno_base >= 0", name="danno_base"),  # D456, revisione 0105
        # D506 (revisione 0121): il numero fisso dell'effetto dell'uso, solo con l'uso
        CheckConstraint("uso_valore IS NULL OR (uso_id IS NOT NULL AND uso_valore >= 0)", name="uso_valore"),
    )
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    peso: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    durabilita_max: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    impilabile: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    livello_richiesto: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    uso_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    uso_consuma: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    uso_vale_se: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    uso_grado: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)  # D174, revisione 0051
    # D166 (revisione 0056): **la carica sull'istanza** (una bacchetta da 5 usi). `uso_cariche` = quante cariche ha
    # ogni copia (vuoto = l'uso non ha cariche); `uso_ricarica_s` = in quanti secondi di tempo di gioco tornano, come
    # ogni ricarica (D73, D96: parte al primo uso fatto con tutte le cariche, e alla fine tornano tutte); vuoto =
    # non tornano con il tempo
    uso_cariche: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    uso_ricarica_s: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D404 (revisione 0099): **gli slot per gli incantesimi** (un grimorio): quanti incantesimi si scrivono in ogni
    # copia; vuoto = nessuno. Scrivere un incantesimo improvvisato in uno slot libero lo consolida subito. Gli slot
    # pieni sono della copia (`slot_grimorio`)
    slot_incantesimi: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D447 (revisione 0104): la rarità dell'oggetto, una rarità del catalogo per chiave (come titoli e talenti); vuota
    # = non detta. Il «Grimorio Basilare» è Epico: si dà a inizio gioco e poi si trova difficilmente
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    # D456 (revisione 0105): il danno base dell'arma («Base 20»), che l'attacco del suo uso legge (formula «arma»);
    # vuoto = dalla rarità dell'oggetto (`rarita.arma_base_min`–`arma_base_max`), e senza rarità quello di chi la usa
    danno_base: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D506 (revisione 0121): **l'effetto dell'oggetto**. `uso_valore` = il numero fisso che prende il posto delle
    # formule degli effetti dell'abilità dell'uso (danno, cura, scudo, risorse, intensità di uno status: «cura 80»);
    # vuoto = le formule dell'abilità, su chi lo usa. `uso_costo` = usarlo paga i costi dell'abilità; no (il seme) =
    # costa solo l'azione del turno e, se consuma, la copia
    uso_valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    uso_costo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    voce: Mapped[Voce] = relationship(lazy="joined")


class OggettoCategoria(Base):
    """Una categoria di un oggetto (D160): «Spada magica» sta in «Armi a una mano» e in «Armi magiche»."""
    __tablename__ = "oggetto_categoria"
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), primary_key=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria_oggetto.voce_id", ondelete="CASCADE"),
                                              primary_key=True, index=True)


class Slot(Base):
    """**Uno slot dove si indossa un oggetto** (D163, D534, revisione 0134): una voce del catalogo («Testa», «Anello 1»),
    che prima era un elenco chiuso del codice. `chiave` è stabile: è ciò che le richieste, le risposte e le bozze della
    Forgia usano per indicarlo; `lato` il lato del manichino su cui lo schermo lo mette (`_LATI_SLOT`), `ordine` il
    posto nell'elenco. Le funzioni pure lo leggono dal quadro della richiesta (`rules.slots`)."""
    __tablename__ = "slot"
    __table_args__ = (CheckConstraint(_in("lato", _LATI_SLOT), name="lato"),)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    chiave: Mapped[str] = mapped_column(String(20), unique=True)
    lato: Mapped[str] = mapped_column(String(10), nullable=False, default="bottom", server_default="bottom")
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    voce: Mapped[Voce] = relationship(lazy="joined")


class OggettoSlot(Base):
    """**Dove si indossa un oggetto** (D163, D6): un elenco di **alternative**, ciascuna un insieme di slot che
    l'oggetto occupa tutti insieme. Una riga per slot di un'alternativa (`alternativa` = 1, 2, …). Un anello ha due
    alternative di uno slot ({anello1} oppure {anello2}); una lancia a due mani ha un'alternativa di due slot
    ({manoPrincipale, manoSecondaria}); una spada a una mano due alternative di uno slot. Nessun caso «due mani»:
    occupare due slot è un'alternativa con due slot. Nessuna riga = non si indossa."""
    __tablename__ = "oggetto_slot"
    __table_args__ = (
        CheckConstraint("alternativa >= 1", name="alternativa"),
    )
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), primary_key=True)
    alternativa: Mapped[int] = mapped_column(Integer, primary_key=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("slot.voce_id"), primary_key=True)


class OggettoRequisito(Base):
    """Un requisito di un oggetto su una statistica del catalogo, per id (D6): il valore minimo del totale. Si calcola e
    si mostra, non vieta (D10, D30)."""
    __tablename__ = "oggetto_requisito"
    __table_args__ = (CheckConstraint("valore > 0", name="valore"),)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), primary_key=True)
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), primary_key=True, index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)


# Che cosa può portare un materiale all'oggetto in cui finisce (D677, D705): grammatica, app/materiali.py ha un conto per ognuna
_RIGHE_MATERIALE = ("danno", "durabilita", "requisito", "statistica", "valore", "valore_percento", "effetto")


class MaterialeRiga(Base):
    """**Che cosa un materiale porta all'oggetto in cui finisce** (D677, D705, revisione 0171): un numero con il segno, sommato una
    volta per ogni unità usata se il pezzo riesce. `statistica_id` per un requisito o una statistica; `valore_percento` = quanto
    sale il valore dell'oggetto, in percentuale; `effetto` (D724) = l'abilità `abilita_id`, al grado `valore`, che arriva a chi
    l'uso dell'oggetto raggiunge. Il «solo se» (D724): `con_materiale_id` = nello stesso pezzo c'è anche quel materiale,
    `abilita_minimo` = chi lo fa ha almeno quel grado nell'abilità del pezzo; una riga con un «solo se» conta una volta per pezzo.
    È del catalogo; chi gioca le legge solo quando c'è riuscito (`conoscenza.materiale_id`, e per queste ultime
    `conoscenza_riga`). La scrive solo app/materiali.py (e app/oggetti.py la copia su un'opera)."""
    __tablename__ = "materiale_riga"
    __table_args__ = (CheckConstraint(_in("cosa", _RIGHE_MATERIALE), name="cosa"),
                      CheckConstraint("(cosa IN ('requisito', 'statistica')) = (statistica_id IS NOT NULL)", name="statistica"),
                      CheckConstraint("valore <> 0", name="valore"),
                      CheckConstraint("(cosa = 'effetto') = (abilita_id IS NOT NULL)", name="abilita"),
                      CheckConstraint("cosa <> 'effetto' OR valore >= 1", name="grado"),
                      CheckConstraint("abilita_minimo IS NULL OR abilita_minimo >= 1", name="abilita_minimo"),
                      CheckConstraint("con_materiale_id IS NULL OR con_materiale_id <> oggetto_id", name="con_materiale"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), index=True)
    cosa: Mapped[str] = mapped_column(String(16), nullable=False)
    statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None, index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    con_materiale_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), nullable=True,
                                                         default=None, index=True)
    abilita_minimo: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class OperaPassa(Base):
    """**Che cosa un'opera passa a chi l'uso raggiunge** (D724, revisione 0183): l'abilità venuta da un suo materiale e il grado.
    Nasce con l'opera e si aggiunge all'uso che l'oggetto ha già; la legge solo il Master. La scrive solo app/materiali.py
    (e app/oggetti.py la copia su un'opera nata da questa)."""
    __tablename__ = "opera_passa"
    __table_args__ = (CheckConstraint("grado >= 1", name="grado"),)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    grado: Mapped[int] = mapped_column(Integer, nullable=False)


class OggettoInsegna(Base):
    """**Che cosa insegna un oggetto** (D699, revisione 0167): un'abilità e il grado a cui l'oggetto, per chi lo studia, è
    finito. È del catalogo: vale per ogni copia e per chiunque. Nessuna riga = non detto. La scrive solo
    app/oggetto_insegna_editor.py (e app/oggetti.py la copia su un'opera)."""
    __tablename__ = "oggetto_insegna"
    __table_args__ = (CheckConstraint("grado_max >= 1", name="grado_max"),
                      CheckConstraint("difficolta IS NULL OR difficolta > 0", name="difficolta"))
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    grado_max: Mapped[int] = mapped_column(Integer, nullable=False)
    # D702 (revisione 0169): quanto è difficile capirlo, contro la Comprensione di chi legge; vuoto = non detto
    difficolta: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


_MODI_PARTE = ("aggiunge", "sostituisce")


class OggettoParte(Base):
    """**Una parte del testo di un oggetto** (D507, revisione 0122): la descrizione della voce è il testo che tutti
    leggono; una parte si legge solo a una condizione, e allora **si aggiunge** al testo letto fin lì oppure **lo
    sostituisce** (`modo`). Le parti si leggono in ordine (`ordine`, poi `id`). È del catalogo: tutte le copie della
    definizione hanno le stesse parti.
    Le due condizioni (D507): **un'abilità a un grado minimo** (`abilita_id`, `grado_min`; vuoto = 1) di chi legge,
    oppure **una rivelazione del Master** a un PG, che è una riga della visione sul dato `parte` (app/visione.py,
    come «Rivela a…» per i PNG). Senza abilità la parte si legge solo per rivelazione. Una riga del Master a «non lo
    sa» la nega anche a chi ha l'abilità (la visione: il Master vince su tutto). Solo app/oggetto_parti.py la scrive."""
    __tablename__ = "oggetto_parte"
    __table_args__ = (
        CheckConstraint("ordine >= 1", name="ordine"),
        CheckConstraint(_in("modo", _MODI_PARTE), name="modo"),
        CheckConstraint("grado_min IS NULL OR (abilita_id IS NOT NULL AND grado_min >= 1)", name="grado_min"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    testo: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    modo: Mapped[str] = mapped_column(String(12), nullable=False, default="aggiunge", server_default="aggiunge")
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None,
                                                   index=True)
    grado_min: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class PngAlias(Base):
    """**Un altro nome di un PNG** (D508, revisione 0125): «Merrow» per chi conosce Merren con quel nome. Il nome del
    PNG (`npcs.name`) è quello che il Master usa; ogni alias è un dato del narrativo della visione (`di_alias_id`):
    lo conosce chi l'ha avuto rivelato dal Master («Rivela a…») o l'ha saputo da un altro. Tolto il PNG, i suoi alias
    se ne vanno con lui. Solo app/png_nomi.py la scrive."""
    __tablename__ = "png_alias"
    __table_args__ = (UniqueConstraint("npc_id", "nome"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    npc_id: Mapped[int] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[str] = istante()


# D586: come un PG ha incontrato un PNG la prima volta
_MODI_INCONTRO = ("scontro", "gesto", "presentato")


class PngIncontrato(Base):
    """**Un PNG che un PG ha incontrato** (D586, revisione 0144): una riga per coppia, quella del primo incontro, con
    l'ora di gioco del PG (`ora`, il suo presente) e come è successo (`modo`). Non dice che cosa il PG sa del PNG: quello
    è la visione. Non è un incontro di combattimento. Solo app/incontrati.py la scrive."""
    __tablename__ = "png_incontrato"
    __table_args__ = (
        UniqueConstraint("pg_id", "npc_id"),
        CheckConstraint("ora >= 0", name="ora"),
        CheckConstraint(_in("modo", _MODI_INCONTRO), name="modo"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    npc_id: Mapped[int] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), index=True)
    ora: Mapped[int] = mapped_column(Integer, nullable=False)
    modo: Mapped[str] = mapped_column(String(10), nullable=False)
    created_at: Mapped[str] = istante()


class Qualita(Base):
    """**Un gradino della scala delle qualità** di ciò che si crea (D647, D648, D665; revisione 0158). Il nome è della
    voce; `ordine` è il posto nella scala (0 = la peggiore); `punti_minimi` = da quanti punti del lavoro si raggiunge,
    anche sotto zero (vuoto = senza un minimo; revisione 0160); `moltiplicatore` = quanto conta sulla potenza di una promessa. Solo app/qualita.py la
    legge e la scrive."""
    __tablename__ = "qualita"
    __table_args__ = (
        CheckConstraint("ordine >= 0", name="ordine"),
        CheckConstraint("moltiplicatore >= 0", name="moltiplicatore"),
    )
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    punti_minimi: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    moltiplicatore: Mapped[float] = mapped_column(Float, nullable=False, default=1, server_default="1")
    voce: Mapped[Voce] = relationship(lazy="joined")


class Opera(Base):
    """**Un oggetto creato da qualcuno** (D682, revisione 0158): i suoi numeri stanno nella riga di `oggetto` indicata
    da `oggetto_id`, che nasce copiando la base; qui c'è da dove viene.
    - `base_id`: l'oggetto del catalogo da cui è nata, mai un'altra opera (D683: vale come la sua base se chi la dà la
      sceglie); vuota = non viene da un oggetto del catalogo (D644).
    - `fatta_da_id`: il portatore che l'ha fatta; vuoto = non detto, o non c'è più.
    - `progetto_id`, `lavoro_id` (revisione 0159): da quale progetto e da quale lavoro è uscita; vuoti = scritta dal
      Master.
    Un oggetto con la sua riga qui non è del catalogo del Master: non si elenca con gli altri, non si esporta e non esce
    dal tesoro. Solo app/opere.py la scrive."""
    __tablename__ = "opera"
    __table_args__ = (CheckConstraint("base_id IS NULL OR base_id <> oggetto_id", name="base"),)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), primary_key=True)
    base_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None, index=True)
    fatta_da_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    progetto_id: Mapped[int | None] = mapped_column(ForeignKey("progetto.voce_id"), nullable=True, default=None,
                                                    index=True)
    lavoro_id: Mapped[int | None] = mapped_column(ForeignKey("lavoro.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    created_at: Mapped[str] = istante()


class OperaPezzo(Base):
    """**Una promessa di un'opera** e com'è riuscita (D648, D665; revisione 0158). `promessa` è il testo, scritto come
    si parla in bottega (D685); `qualita_id` è la qualità **prima** del difetto, che si toglie in lettura: tolto il
    difetto torna da sola quella di prima (D665); `potenza` = la sua potenza (vuota = non detta); `difetto_id` = la
    passiva del catalogo che la indebolisce (D647). Solo app/opere.py la scrive."""
    __tablename__ = "opera_pezzo"
    __table_args__ = (
        UniqueConstraint("opera_id", "ordine"),
        CheckConstraint("ordine >= 0", name="ordine"),
        CheckConstraint("potenza IS NULL OR potenza >= 0", name="potenza"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opera_id: Mapped[int] = mapped_column(ForeignKey("opera.oggetto_id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    promessa: Mapped[str] = mapped_column(Text, nullable=False)
    qualita_id: Mapped[int] = mapped_column(ForeignKey("qualita.voce_id"), index=True)
    potenza: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    difetto_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)


# ---------- Il lavoro dell'artigiano (D643–D671, revisione 0159; docs/migrazione/SPEC_CRAFTING_DATI.md) ----------

# Che cosa può cambiare un pezzo (D684): grammatica, il motore ha un conto per ognuna (app/conti_lavoro.py)
_EFFETTI_PEZZO = ("danno", "durabilita", "statistica", "abilita", "requisito", "uso",  # «uso»: D694, revisione 0164
                  "alleggerisce", "toglie",  # D700, revisione 0168; D716, revisione 0178
                  "smonta")  # D718, revisione 0180
# Le voci di una ricetta che una versione migliora o peggiora (D671): grammatica, ognuna ha il suo conto (app/versioni.py)
_VOCI_VERSIONE = ("tempo", "materiali", "grado", "requisiti", "qualita")
# Quanto passa da un'abilità all'altra (D643, D664): i numeri sono regole
_LEGAMI_ABILITA = ("gemelle", "compatibili", "diverse")
_STATI_LAVORO = ("in_corso", "da_confermare", "concluso", "perso", "annullato")
_STATI_LAVORO_PEZZO = ("in_corso", "perso")
_COME_SI_CONOSCE = ("preset", "ricetta")


class AbilitaCompatibilita(Base):
    """**Quanto un'abilità aiuta un'altra** (D643, D664): gemelle, compatibili, diverse. Vale nei due sensi e si scrive una
    volta sola. Senza una riga non passa niente. Solo app/pezzi.py la scrive."""
    __tablename__ = "abilita_compatibilita"
    __table_args__ = (CheckConstraint(_in("legame", _LEGAMI_ABILITA), name="legame"),
                      CheckConstraint("abilita_id <> altra_id", name="due_abilita"))
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True)
    altra_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    legame: Mapped[str] = mapped_column(String(12), nullable=False)


class Pezzo(Base):
    """**Un pezzo**: che cosa si sa fare, letto una volta dal Master (D669). Il nome è della voce ed è ciò che promette,
    scritto come si parla in bottega (D685).
    - `abilita_id`, `statistica_id`: con che cosa si fa (D664).
    - `difficolta`: vuota = viene dalla forza delle promesse (D708); scritta = vale questa al suo posto.
    - `difetto_id`: la passiva proposta se il pezzo esce con un difetto (D647).
    - `deriva_da_id`: il pezzo di cui è una versione (D671).
    - `maestria_id`: la skill di chi sa fare questa promessa (D696): il suo grado divide tempo e fatica. Vuota finché
      nessuno l'ha fatta; nasce da sola (app/maestria.py) e da lì è un'abilità come le altre.
    Dal primo lavoro non cambia più: ciò che è già stato fatto resta com'è (D263). Solo app/pezzi.py la scrive."""
    __tablename__ = "pezzo"
    __table_args__ = (CheckConstraint("difficolta IS NULL OR difficolta >= 0", name="difficolta"),
                      CheckConstraint("deriva_da_id IS NULL OR deriva_da_id <> voce_id", name="deriva"))
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), index=True)
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), index=True)
    difficolta: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    difetto_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    deriva_da_id: Mapped[int | None] = mapped_column(ForeignKey("pezzo.voce_id"), nullable=True, default=None, index=True)
    maestria_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, unique=True)
    voce: Mapped[Voce] = relationship(lazy="joined")


class PezzoAusiliaria(Base):
    """Un'abilità che aiuta quella principale di un pezzo (D664), nell'ordine in cui pesa."""
    __tablename__ = "pezzo_ausiliaria"
    __table_args__ = (CheckConstraint("ordine >= 0", name="ordine"),)
    pezzo_id: Mapped[int] = mapped_column(ForeignKey("pezzo.voce_id", ondelete="CASCADE"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class PezzoEffetto(Base):
    """**Che cosa un pezzo cambia nell'oggetto** (D684, D694). `valore` vuoto = lo dice la potenza; scritto = vale quello.
    `statistica_id` per una statistica o un requisito; `alleggerisce` = quanti punti su cento il pezzo toglie al requisito
    che l'oggetto avrebbe (D700); `abilita_id` per un'abilità passiva o attiva; `uso` = quanto fa
    l'oggetto quando lo si usa (`oggetto.uso_valore`, D506); `toglie` = quale status (con ciò che ne deriva) leva dalla copia
    che si rielabora (D716); `smonta` = la disfa: si perde, e ne tornano una parte dei materiali e la sua base (D718). Un pezzo senza
    effetti non promette niente: non ha potenza e non prende posto."""
    __tablename__ = "pezzo_effetto"
    __table_args__ = (
        CheckConstraint(_in("cosa", _EFFETTI_PEZZO), name="cosa"),
        CheckConstraint("(cosa IN ('statistica', 'requisito', 'alleggerisce')) = (statistica_id IS NOT NULL)", name="statistica"),
        CheckConstraint("(cosa = 'abilita') = (abilita_id IS NOT NULL)", name="abilita"),
        CheckConstraint("(cosa = 'toglie') = (status_id IS NOT NULL)", name="toglie"),
        CheckConstraint("valore IS NULL OR valore > 0", name="valore"),
        CheckConstraint("cosa <> 'requisito' OR valore IS NOT NULL", name="requisito"),
        CheckConstraint("cosa <> 'alleggerisce' OR (valore IS NOT NULL AND valore < 100)", name="alleggerisce"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pezzo_id: Mapped[int] = mapped_column(ForeignKey("pezzo.voce_id", ondelete="CASCADE"), index=True)
    cosa: Mapped[str] = mapped_column(String(12), nullable=False)
    statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None,
                                                      index=True)
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    status_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None, index=True)
    valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class Progetto(Base):
    """**Un progetto**: quali pezzi, su quale base, per chi (D645, D658, D669).
    - `oggetto_id`: l'oggetto di base; vuoto = si rielabora la copia che si porta (D651).
    - `categoria_id`: se rielabora, solo le copie di quella categoria o di una sua sotto categoria (D716); vuota = qualunque.
    - `livello_richiesto` e le righe di `progetto_requisito`: l'obiettivo per chi userà l'oggetto; vuoti = quelli della
      base.
    - `quanti`: quante copie ne escono.
    - come ricetta (D644, D666): `qualita_id` = la qualità del bottone (vuota = quella che non cambia la potenza);
      `opera_id` = l'oggetto che esce dal bottone, uguale per ogni copia (vuoto = nasce la prima volta);
      `grado_richiesto`, nell'abilità del primo pezzo, e `classe_id`: chi lo può usare (vuoti = chiunque lo conosca).
    Dal primo lavoro non cambia più, come un pezzo, tranne ciò che riguarda la ricetta. Solo app/pezzi.py la scrive
    (`opera_id` anche app/lavoro.py, la prima volta)."""
    __tablename__ = "progetto"
    __table_args__ = (CheckConstraint("livello_richiesto IS NULL OR livello_richiesto >= 1", name="livello_richiesto"),
                      CheckConstraint("quanti >= 1", name="quanti"),
                      CheckConstraint("grado_richiesto IS NULL OR grado_richiesto >= 1", name="grado_richiesto"),
                      CheckConstraint("categoria_id IS NULL OR oggetto_id IS NULL", name="categoria"),
                      CheckConstraint("deriva_da_id IS NULL OR deriva_da_id <> voce_id", name="deriva"))
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None, index=True)
    categoria_id: Mapped[int | None] = mapped_column(ForeignKey("categoria_oggetto.voce_id"), nullable=True, default=None,
                                                     index=True)
    livello_richiesto: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    quanti: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    deriva_da_id: Mapped[int | None] = mapped_column(ForeignKey("progetto.voce_id"), nullable=True, default=None,
                                                     index=True)
    qualita_id: Mapped[int | None] = mapped_column(ForeignKey("qualita.voce_id"), nullable=True, default=None, index=True)
    opera_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None, index=True)
    grado_richiesto: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    classe_id: Mapped[int | None] = mapped_column(ForeignKey("classe.voce_id"), nullable=True, default=None, index=True)
    voce: Mapped[Voce] = relationship(lazy="joined")


class ProgettoVersione(Base):
    """**Di quanto una versione si sposta dalla ricetta originale** (D671, D718; revisione 0180): una riga per voce, `passi` in più =
    meglio, in meno = peggio. Un progetto senza righe non è una versione; l'originale è il primo, risalendo `deriva_da_id`, che
    non ne ha. Solo app/pezzi.py la scrive, quando la versione nasce."""
    __tablename__ = "progetto_versione"
    __table_args__ = (CheckConstraint(_in("voce", _VOCI_VERSIONE), name="voce"),
                      CheckConstraint("passi <> 0", name="passi"))
    progetto_id: Mapped[int] = mapped_column(ForeignKey("progetto.voce_id", ondelete="CASCADE"), primary_key=True)
    voce: Mapped[str] = mapped_column(String(10), primary_key=True)
    passi: Mapped[int] = mapped_column(Integer, nullable=False)


class ProgettoPezzo(Base):
    """Un pezzo di un progetto, nel suo ordine (D669)."""
    __tablename__ = "progetto_pezzo"
    __table_args__ = (CheckConstraint("ordine >= 0", name="ordine"),)
    progetto_id: Mapped[int] = mapped_column(ForeignKey("progetto.voce_id", ondelete="CASCADE"), primary_key=True)
    pezzo_id: Mapped[int] = mapped_column(ForeignKey("pezzo.voce_id"), primary_key=True, index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class ProgettoRequisito(Base):
    """Un requisito dell'oggetto che il progetto vuole ottenere (D658)."""
    __tablename__ = "progetto_requisito"
    __table_args__ = (CheckConstraint("valore > 0", name="valore"),)
    progetto_id: Mapped[int] = mapped_column(ForeignKey("progetto.voce_id", ondelete="CASCADE"), primary_key=True)
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), primary_key=True, index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)


class MaterialeRichiesto(Base):
    """Quante copie di un oggetto consuma un pezzo, oppure la base di un progetto (D668, D669): una delle due."""
    __tablename__ = "materiale_richiesto"
    __table_args__ = (
        CheckConstraint("(pezzo_id IS NULL) <> (progetto_id IS NULL)", name="di_chi"),
        CheckConstraint("quantita >= 1", name="quantita"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pezzo_id: Mapped[int | None] = mapped_column(ForeignKey("pezzo.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    progetto_id: Mapped[int | None] = mapped_column(ForeignKey("progetto.voce_id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    quantita: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")


class Lavoro(Base):
    """**Una volta che qualcuno ci prova** (D646, D663): chi lavora, a quale progetto, quando.
    - `istanza_id`: la copia che si rielabora (D651); vuota = si crea.
    - `stato`: in corso; da confermare (chi lavora ha finito, i difetti sono tirati, il Master dà l'ultima parola: D664);
      concluso; perso (si è rotta la copia che si rielaborava); annullato (prima di cominciare).
    - `inizio_ora`, `fine_ora`: l'ora di gioco; `pagato`: quanto si è dato ad altri per farlo (D656).
    - `bottone`: fatto con la ricetta, senza passaggi e senza conferma (D644).
    - `possedimento_id`: dove si lavora (D704, revisione 0171): finché dura valgono le passive che quel luogo dà a chi ci si
      trova. Vuoto = da nessuna parte in particolare.
    Solo app/lavoro.py la scrive."""
    __tablename__ = "lavoro"
    __table_args__ = (CheckConstraint(_in("stato", _STATI_LAVORO), name="stato"),
                      CheckConstraint("pagato >= 0", name="pagato"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    progetto_id: Mapped[int] = mapped_column(ForeignKey("progetto.voce_id"), index=True)
    istanza_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_istanza.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    rielabora: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    bottone: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    stato: Mapped[str] = mapped_column(String(14), nullable=False, default="in_corso", server_default="in_corso")
    inizio_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    fine_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    pagato: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    creato_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    created_at: Mapped[str] = istante()


class Conoscenza(Base):
    """**Che cosa un portatore sa fare** (D644, D666, D670): un progetto, un pezzo, un materiale, oppure una base.
    - `come`: di un progetto si ha il preset (si lavora a mano) o la ricetta (anche col bottone); vuoto per un pezzo.
    - `rarita_id`: di un pezzo, la rarità a cui puntava l'opera in cui chi lo sa l'ha risolto con le sue mani; vuota se gliel'ha insegnato
      qualcuno.
    - `materiale_id` (D705, revisione 0171): un materiale con cui è riuscito, e di cui legge che cosa porta.
    - `base_id` (D665, D718, revisione 0180): la base che ha imparato smontando un oggetto, da cui può far partire un progetto.
    - `lavoro_id`, `da_id`: il lavoro, o chi, da cui viene; vuoti = l'ha dato il Master.
    Solo app/conoscenza.py la scrive."""
    __tablename__ = "conoscenza"
    __table_args__ = (UniqueConstraint("portatore_id", "progetto_id"), UniqueConstraint("portatore_id", "pezzo_id"),
                      UniqueConstraint("portatore_id", "materiale_id"), UniqueConstraint("portatore_id", "base_id"),
                      CheckConstraint("(progetto_id IS NOT NULL) + (pezzo_id IS NOT NULL) + (materiale_id IS NOT NULL) + (base_id IS NOT NULL) = 1",
                                      name="di_che"),
                      CheckConstraint("(progetto_id IS NULL) = (come IS NULL)", name="come_del_progetto"),
                      CheckConstraint(_in("come", _COME_SI_CONOSCE), name="come"),
                      CheckConstraint("rarita_id IS NULL OR pezzo_id IS NOT NULL", name="rarita"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    progetto_id: Mapped[int | None] = mapped_column(ForeignKey("progetto.voce_id"), nullable=True, default=None, index=True)
    pezzo_id: Mapped[int | None] = mapped_column(ForeignKey("pezzo.voce_id"), nullable=True, default=None, index=True)
    materiale_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), nullable=True,
                                                     default=None, index=True)
    base_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None, index=True)
    come: Mapped[str | None] = mapped_column(String(10), nullable=True, default=None)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None, index=True)
    lavoro_id: Mapped[int | None] = mapped_column(ForeignKey("lavoro.id", ondelete="SET NULL"), nullable=True, default=None,
                                                  index=True)
    da_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True, default=None,
                                              index=True)
    created_at: Mapped[str] = istante()


class ConoscenzaRiga(Base):
    """**Una riga di un materiale che non si legge con le altre** (D724, revisione 0183): quella con un «solo se», che si legge
    quando è scattata in un proprio lavoro, e quella che passa un effetto, che si legge solo se qualcuno la dice. `conoscenza_id` =
    ciò che si sa del materiale. La scrive solo app/conoscenza.py."""
    __tablename__ = "conoscenza_riga"
    conoscenza_id: Mapped[int] = mapped_column(ForeignKey("conoscenza.id", ondelete="CASCADE"), primary_key=True)
    riga_id: Mapped[int] = mapped_column(ForeignKey("materiale_riga.id", ondelete="CASCADE"), primary_key=True, index=True)


class LavoroPezzo(Base):
    """**Un tentativo su un pezzo** di un lavoro (D669, D670). `portatore_id` = chi lo fa, se non è chi lavora; `punti` = la
    somma dei suoi passaggi; `sotto_zero` = ci è sceso almeno una volta, quindi a fine lavoro rischia un difetto; `stop` =
    a quanti punti chi lavora si ferma. Un pezzo perso resta, e il tentativo dopo è una riga nuova: quanti se ne sono
    persi si conta da qui. Un pezzo già pronto (D670) ha i punti senza nemmeno un passaggio. `rischio_difetto` e `tiro_difetto`: il tiro di fine lavoro (D647); c'è il difetto se il tiro è
    sotto il rischio."""
    __tablename__ = "lavoro_pezzo"
    __table_args__ = (UniqueConstraint("lavoro_id", "pezzo_id", "tentativo"),
                      CheckConstraint("tentativo >= 1", name="tentativo"),
                      CheckConstraint(_in("stato", _STATI_LAVORO_PEZZO), name="stato"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lavoro_id: Mapped[int] = mapped_column(ForeignKey("lavoro.id", ondelete="CASCADE"), index=True)
    pezzo_id: Mapped[int] = mapped_column(ForeignKey("pezzo.voce_id"), index=True)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    tentativo: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    punti: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    sotto_zero: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    stop: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    stato: Mapped[str] = mapped_column(String(10), nullable=False, default="in_corso", server_default="in_corso")
    rischio_difetto: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    tiro_difetto: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class LavoroForza(Base):
    """**La forza oltre cui chi lavora non vuole andare**, a qualità di base, in una promessa di quel lavoro (D708, revisione 0173):
    più bassa è, più il lavoro è facile. Senza riga = tutta quella che sa dare. Solo app/lavoro.py la scrive."""
    __tablename__ = "lavoro_forza"
    __table_args__ = (CheckConstraint("forza > 0", name="forza"),)
    lavoro_id: Mapped[int] = mapped_column(ForeignKey("lavoro.id", ondelete="CASCADE"), primary_key=True)
    pezzo_id: Mapped[int] = mapped_column(ForeignKey("pezzo.voce_id"), primary_key=True, index=True)
    forza: Mapped[float] = mapped_column(Float, nullable=False)


class LavoroInflusso(Base):
    """**Un influsso tirato alla fine di un lavoro** (D723, revisione 0182): `passiva_id` = la passiva che lo porta, `dona_id` = ciò
    che dà all'opera, `portatore_id` = chi lavorava e ne aveva le condizioni. `possibilita` e `tiro` da 0 a 100: arriva se il tiro
    è sotto. `vale` = arriva davvero, dopo l'ultima parola del Master. Solo app/influssi.py la scrive."""
    __tablename__ = "lavoro_influsso"
    lavoro_id: Mapped[int] = mapped_column(ForeignKey("lavoro.id", ondelete="CASCADE"), primary_key=True)
    passiva_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    dona_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), index=True)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True, default=None,
                                                     index=True)
    possibilita: Mapped[float] = mapped_column(Float, nullable=False)
    tiro: Mapped[float] = mapped_column(Float, nullable=False)
    vale: Mapped[bool] = mapped_column(Boolean, nullable=False)


class Passaggio(Base):
    """**Un tiro su un pezzo** (D646): `maestria` e `dado` fanno il `risultato`, già tolto il `malus` di stanchezza; contro la
    `difficolta` dà o toglie `punti`. `secondi` = quanto è durato, notti comprese; `ora_gioco` = quando è finito, per chi
    lo ha fatto. `fatica` = quanta ne è costata, dopo gli sconti di allora (D713, revisione 0175); vuota nei passaggi di prima. Solo
    aggiunte: è la storia del lavoro (D263)."""
    __tablename__ = "passaggio"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lavoro_pezzo_id: Mapped[int] = mapped_column(ForeignKey("lavoro_pezzo.id", ondelete="CASCADE"), index=True)
    maestria: Mapped[float] = mapped_column(Float, nullable=False)
    dado: Mapped[float] = mapped_column(Float, nullable=False)
    malus: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    risultato: Mapped[float] = mapped_column(Float, nullable=False)
    difficolta: Mapped[float] = mapped_column(Float, nullable=False)
    punti: Mapped[int] = mapped_column(Integer, nullable=False)
    critico: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    secondi: Mapped[int] = mapped_column(Integer, nullable=False)
    ora_gioco: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    fatica: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class OggettoIstanza(Base):
    """**La copia di un oggetto** che un portatore ha (D163): esattamente uno fra PG, PNG ed esemplare di creatura,
    come `status_istanza` e `gruppo_membro`. Indica la definizione per id e non ne copia nulla.
    - `quantita` ≥ 1: le copie di un oggetto impilabile stanno in una sola istanza (D163); a zero l'istanza sparisce.
    - quanto regge ancora non è un campo: è la durabilità massima meno l'usura che ha addosso (D716, `oggetti.durabilita_di`).
    - `alternativa`: se è indossata, quale alternativa di slot della definizione occupa (`oggetto_slot.alternativa`);
      vuota = nella borsa. Indossare un'alternativa toglie dalla persona le copie che ne occupano uno slot
      (app/oggetti.py `indossa`: uno slot, un'istanza).
    Tolto il portatore, le sue istanze se ne vanno con lui. Solo app/oggetti.py la scrive."""
    __tablename__ = "oggetto_istanza"
    __table_args__ = (
        CheckConstraint("quantita >= 1", name="quantita"),
        CheckConstraint("alternativa IS NULL OR alternativa >= 1", name="alternativa"),
        CheckConstraint("cariche_spese >= 0", name="cariche_spese"),
        CheckConstraint("ricarica_s IS NULL OR ricarica_s > 0", name="ricarica_s"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    quantita: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    alternativa: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D166 (revisione 0056): le cariche che questa copia ha speso da quando la sua ricarica è partita, e i secondi di
    # tempo di gioco che mancano perché tornino tutte (vuoto = nessuna ricarica che scorre). Le scrive solo
    # app/oggetti.py (`consuma`, `passa_cariche`)
    cariche_spese: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    ricarica_s: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    created_at: Mapped[str] = istante()
    # D661, D715 (revisione 0177): la copia come portatore dei suoi status (`status_istanza.portatore_id`), da non confondere
    # con `portatore_id`, che è chi ce l'ha. Vuoto = nessuno status le è mai stato messo
    suo_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True,
                                                         default=None, unique=True)
    oggetto: Mapped[Oggetto] = relationship(lazy="joined")


# ---------- Abilità: il catalogo (passo 7a, SCHEMA.md §3.4 e §3.5; D1, D3, D16, D20, D60) ----------

class CategoriaSkill(Base):
    """Categoria delle skill (D60): voce del catalogo in un elenco curato dal Master. Serve a raggruppare e a filtrare;
    non ha effetti sulle regole. `primo_grado` (D535, revisione 0135) = il testo che la Forgia propone per «come si
    ottiene il Grado I» di una skill nuova; vuoto = nessuna proposta. Solo app/abilita.py la legge e la scrive."""
    __tablename__ = "categoria_skill"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    primo_grado: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    voce: Mapped[Voce] = relationship(lazy="joined")


class _ElencoDelMondo:
    """Una voce di un elenco del mondo che il Master cura (D535, revisione 0135): nome e descrizione sono della voce,
    `ordine` è il posto nell'elenco. Solo app/elenchi.py legge e scrive queste tabelle."""

    @declared_attr
    def voce_id(cls) -> Mapped[int]:
        return mapped_column(ForeignKey("voce.id"), primary_key=True)

    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    @declared_attr
    def voce(cls) -> Mapped["Voce"]:
        return relationship(lazy="joined")


class Ambiente(_ElencoDelMondo, Base):
    """Dove si svolge un incontro (foresta, rovine…)."""
    __tablename__ = "ambiente"


class CategoriaBottino(_ElencoDelMondo, Base):
    """Una categoria di oggetti che il profilo di drop pesca (arma, consumabile…)."""
    __tablename__ = "categoria_bottino"


class ModoAcquisizione(_ElencoDelMondo, Base):
    """Come si acquisisce una skill (level up, libro…). La descrizione è il testo esteso che la Forgia mostra."""
    __tablename__ = "modo_acquisizione"


class RapportoRazze(_ElencoDelMondo, Base):
    """Il rapporto di una razza con un'altra (alleati, ostili…)."""
    __tablename__ = "rapporto_razze"


class Abilita(Base):
    """Definizione di base di un'abilità (D1): una sola per tutti, voce del catalogo (nome, descrizione, grado X).
    Il tipo è `voce.sottotipo`; `sottotipo` qui ne è la copia garantita dal database (foreign key composta verso
    `voce`), e serve ai vincoli: il dio è obbligatorio per i miracoli e vietato agli altri (D16), la derivazione è solo
    delle skill. La potenza `(1 + c × (grado − 1)) × (a + b × Fede)` (D67), la sfera, la categoria, il livello di lancio e
    «vale usando» valgono per ogni sottotipo: vuoti = non definiti, e il motore li usa dove ci sono (D526).
    `mech` è la meccanica validata da `app.mech.Mech`; vuota = non ancora definita. Al suo interno tipi di danno e
    status sono riferimenti (`fisico`, `voce:<id>`), mai nomi (D41). `sfera_id` è valorizzato solo sull'abilità
    «conoscenza della sfera», una per sfera (D3). `deriva_da_id`: la skill nasce come ramo di un'altra («Spada:
    Iaido» deriva da «Spada»), una sola definizione per ramo (D20).
    `rarita_id` (D697) = a quale rarità vale quando un pezzo la dà a un'opera: dice quanto posto prende. `dona_id` (D698) =
    l'abilità che chi possiede questa passiva dà agli oggetti che crea; con `vale_usando_id`, solo a quelli in cui l'ha usata.
    `vale_usando_id` (D112) è la **condizione d'uso** di un'abilità passiva: «usando quell'abilità o un suo
    discendente». Vuota = nessuna condizione d'uso. Vale per tutta l'abilità: ogni suo effetto e ogni sua riga di
    modificatore. Mai verso sé stessa (CHECK). Solo app/abilita.py la legge e la scrive."""
    __tablename__ = "abilita"
    __table_args__ = (
        ForeignKeyConstraint(["voce_id", "sottotipo"], ["voce.id", "voce.sottotipo"]),
        UniqueConstraint("sfera_id"),
        CheckConstraint(_in("sottotipo", _TIPI_ABILITA), name="sottotipo"),
        CheckConstraint("(sottotipo = 'miracolo') = (dio_id IS NOT NULL)", name="dio"),
        CheckConstraint("potenza_c IS NULL OR potenza_c >= 0", name="potenza_c"),
        CheckConstraint("sottotipo = 'skill' OR deriva_da_id IS NULL", name="solo_skill"),  # i rami sono delle skill (D20)
        CheckConstraint("deriva_da_id IS NULL OR deriva_da_id <> voce_id", name="deriva"),
        CheckConstraint("mech_versione >= 1", name="mech_versione"),
        # D526 (revisione 0134): potenza, sfera, categoria, livello di lancio e «vale usando» valgono per ogni sottotipo
        # D417 (revisione 0102): nessun tetto nel database; il livello massimo è la regola `magia_livello_massimo`
        CheckConstraint("livello_lancio IS NULL OR livello_lancio >= 1", name="livello_lancio"),
        CheckConstraint("efficacia IS NULL OR efficacia >= 1", name="efficacia"),
        # D112: la condizione d'uso non indica mai l'abilità stessa
        CheckConstraint("vale_usando_id IS NULL OR vale_usando_id <> voce_id", name="vale_usando"),
        CheckConstraint("dona_id IS NULL OR (sottotipo = 'passiva' AND dona_id <> voce_id)", name="dona"),
        # D723 (revisione 0182): l'influsso, un dono che non arriva sempre
        CheckConstraint("dona_id IS NOT NULL OR (dono_possibilita IS NULL AND dono_volte IS NULL AND dono_statistica_id IS NULL)",
                        name="influsso"),
        CheckConstraint("dono_possibilita IS NULL OR (dono_possibilita > 0 AND dono_possibilita <= 100)", name="dono_possibilita"),
        CheckConstraint("dono_volte IS NULL OR (dono_volte >= 1 AND vale_usando_id IS NOT NULL)", name="dono_volte"),
        CheckConstraint("(dono_statistica_id IS NULL) = (dono_minimo IS NULL)", name="dono_statistica"),
        # D405 (revisione 0099): una variante collegata è solo di un incantesimo, e non indica mai sé stessa
        CheckConstraint("variante_di_id IS NULL OR (sottotipo = 'incantesimo' AND variante_di_id <> voce_id)",
                        name="variante_di"),
    )
    voce_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sottotipo: Mapped[str] = mapped_column(String(20))
    dio_id: Mapped[int | None] = mapped_column(ForeignKey("dio.voce_id"), nullable=True, default=None, index=True)
    potenza_a: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    potenza_b: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D67: quanto il grado moltiplica la potenza, `(1 + c × (grado − 1)) × (a + b × Fede)`. Vuoto = 1 (ciò che
    # l'editor propone); 0 = il grado non conta
    potenza_c: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    mech: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    mech_versione: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    sfera_id: Mapped[int | None] = mapped_column(ForeignKey("sfera.voce_id"), nullable=True, default=None)
    deriva_da_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    categoria_id: Mapped[int | None] = mapped_column(ForeignKey("categoria_skill.voce_id"), nullable=True, default=None, index=True)
    livello_lancio: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)  # NULL = non stimato
    # l'efficacia della definizione (formule «× efficacia»); NULL = vale il grado con cui l'abilità viene usata
    efficacia: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D112: «vale usando quell'abilità o un suo discendente»; vuoto = nessuna condizione d'uso
    vale_usando_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    # D405 (revisione 0099): l'incantesimo di cui questo è una variante collegata (la stessa idea con altre sfere o
    # un'altra meccanica: l'imitazione di un incantesimo visto); vuoto = nessuna
    variante_di_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None,
                                                       index=True)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None, index=True)
    dona_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    # D723: la possibilità che il dono arrivi (0-100), quante volte va usata `vale_usando_id` mentre si lavora, e quanto deve
    # avere chi lavora in una statistica. Tutto vuoto = il dono di sempre; altrimenti è un influsso (app/influssi.py)
    dono_possibilita: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    dono_volte: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    dono_statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None,
                                                           index=True)
    dono_minimo: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D418 (revisione 0102): il costo in Mana e la ricarica di un incantesimo seguono le regole della magia
    # (`spell_cost`, `spell_cd` del suo livello) finché il Master non scrive un valore suo: vero = il valore nella
    # meccanica è quello della regola e si ricalcola alla lettura; falso = è il valore del Master e resta suo
    costo_dalla_regola: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    ricarica_dalla_regola: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    voce: Mapped[Voce] = relationship(lazy="joined", foreign_keys=[voce_id], primaryjoin="Abilita.voce_id == Voce.id")
    sfere: Mapped[list["IncantesimoSfera"]] = relationship(
        order_by="IncantesimoSfera.sfera_id", cascade="all, delete-orphan", lazy="selectin")


class IncantesimoSfera(Base):
    """Le sfere di un incantesimo (D3): una riga per sfera. `grado_richiesto` vuoto = non stimato (non «zero»):
    nessun controllo. Serve solo all'appartenenza: etichette, tipi di danno, ricerche per sfera."""
    __tablename__ = "incantesimo_sfera"
    __table_args__ = (CheckConstraint("grado_richiesto IS NULL OR grado_richiesto >= 1", name="grado"),)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True)
    sfera_id: Mapped[int] = mapped_column(ForeignKey("sfera.voce_id"), primary_key=True, index=True)
    grado_richiesto: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class AbilitaGenitore(Base):
    """**Un genitore in più** di una definizione di abilità (D99): una sintesi nasce da due rami e vale come ciascuno
    dei due. `abilita.deriva_da_id` resta **il primo genitore**, quello sotto cui sta l'istanza nell'albero del
    personaggio; qui stanno solo gli altri, una riga per genitore. Chi risale gli antenati (`abilita.catena`) li
    percorre tutti e conta una volta sola un antenato comune. Solo skill, mai sé stessa, mai un ciclo, mai un
    doppione del primo genitore: lo garantisce app/abilita.py, il solo modulo che legge e scrive questa tabella."""
    __tablename__ = "abilita_genitore"
    __table_args__ = (CheckConstraint("abilita_id <> genitore_id", name="distinti"),)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), primary_key=True)
    genitore_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), primary_key=True, index=True)


class AbilitaDato(_Derivata, Base):
    """**Il dato di un comportamento** di un'abilità passiva (D121): ciò su cui il comportamento agisce fa parte
    dell'abilità, per id. Una riga per elemento della lista: «Resistenza» o «Vulnerabilità» a un tipo di danno
    (`tipo_danno_sistema` oppure `tipo_danno_voce_id`), la resistenza anche a **ogni tipo di danno** (`ogni_tipo`,
    scelto apposta: mai il valore predefinito); «Statistica modificata» su una statistica del catalogo
    (`statistica_id`) o su una derivata (`derivata_id`); «Immunità» a uno
    status del catalogo (`status_id`: vale anche per i suoi derivati e per il suo danno, D4, D41); «Portata» a
    un'abilità del catalogo (`abilita_indicata_id`, D192: l'abilità raggiunge chi possiede la passiva ovunque si
    trovi); «Percepire» e «Celare» (D354, D372) su un campo della visione (`campo_visione`, "" = il portatore in sé)
    con il suo grado (`grado_visione`, 0–4: chi percepisce vede quel campo altrui con quel grado; chi cela fa partire
    da quel grado chi guarda il suo). Esattamente uno degli otto. Un comportamento che chiede un dato ne ha almeno una riga: lo garantisce
    app/dati_comportamento.py, il solo modulo che legge e scrive questa tabella."""
    __tablename__ = "abilita_dato"
    __table_args__ = (
        CheckConstraint("(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) "
                        "+ (statistica_id IS NOT NULL) + (derivata_id IS NOT NULL) + (status_id IS NOT NULL) "
                        "+ (abilita_indicata_id IS NOT NULL) + (campo_visione IS NOT NULL) = 1", name="un_dato"),
        CheckConstraint("campo_visione IS NULL OR " + _in("campo_visione", _CAMPI_VISIONE), name="campo_visione"),
        CheckConstraint("(campo_visione IS NULL) = (grado_visione IS NULL)", name="visione_con_grado"),
        CheckConstraint(f"grado_visione IS NULL OR grado_visione BETWEEN 0 AND {_GRADO_VISIONE_MAX}", name="grado_visione"),
        CheckConstraint("tipo_danno_sistema IS NULL OR " + _in("tipo_danno_sistema", _TIPI_DANNO_SISTEMA),
                        name="tipo_danno_sistema"),
        CheckConstraint("ogni_tipo = 0 OR comportamento = 'resistenza'", name="ogni_tipo"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), index=True)
    comportamento: Mapped[str] = mapped_column(String(40))
    ogni_tipo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    tipo_danno_sistema: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    tipo_danno_voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None)
    status_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None)
    abilita_indicata_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None)
    campo_visione: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    grado_visione: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class AggiuntaStatus(Base):
    """**«Quando applico lo status X, l'istanza porta anche ciò che fa lo status Y»** (D120), su un'abilità passiva di
    chi applica: `status_id` = X (vale anche per i suoi derivati), `aggiunge_status_id` = Y (ciò che fa da sé: flag e
    righe), `valore` = l'intensità dell'aggiunta (vuoto = quella dell'istanza). Vale con la condizione d'uso della
    passiva e si scrive sull'istanza una volta, alla nascita (`status_istanza_aggiunta`). Solo app/passive_status.py."""
    __tablename__ = "aggiunta_status"
    __table_args__ = (
        CheckConstraint("status_id <> aggiunge_status_id", name="distinti"),
        UniqueConstraint("abilita_id", "status_id", "aggiunge_status_id"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), index=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), index=True)
    aggiunge_status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), index=True)
    valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class EccezioneStatus(Base):
    """**«Gli status che applico si uniscono comunque»** (D122), su un'abilità passiva: lo status `status_id` (e i suoi
    derivati) applicato da chi possiede la passiva porta l'eccezione con la priorità `priorita` (numero più basso,
    precedenza più alta; la regola di ramo ha priorità 1). Vale con la condizione d'uso della passiva; il valore si
    scrive sull'istanza (`status_istanza.eccezione_priorita`). Solo app/passive_status.py."""
    __tablename__ = "eccezione_status"
    __table_args__ = (UniqueConstraint("abilita_id", "status_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), index=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), index=True)
    priorita: Mapped[int] = mapped_column(Integer, nullable=False)


# ---------- Abilità: l'istanza del personaggio e le sue particolarità (passo 7b, SCHEMA.md §4.3 e §4.4; D1, D2, D32) ----------

_TIPI_PARTICOLARITA = ("variante", "specializzazione")


class PgAbilita(Base):
    """L'istanza: «questo personaggio conosce quella definizione» (D1). Contiene solo i dati suoi: grado, percentuale,
    cicli chiusi, usi. **Un personaggio può averne più d'una della stessa definizione** (D62): chiuso un ciclo l'istanza
    resta al grado X, e per un nuovo ciclo ne nasce un'altra (`pg_abilita.riapprendi`). **Non ha né nome né meccanica**: l'abilità effettiva si calcola in lettura (base più
    particolarità, app/pg_abilita.py) e non si salva mai come copia. Il portatore è un PG, un PNG o (D346, revisione 0074) un esemplare di
    creatura: esattamente uno. `parent_id` è l'albero delle evoluzioni del personaggio (D2): l'istanza di un ramo («Spada: Iaido») sta sotto
    quella della skill da cui la sua definizione deriva. La foreign key composta
    `(parent_id, portatore_id)` fa garantire al database che il ramo e la madre siano dello stesso portatore; che la
    definizione del ramo derivi da quella della madre lo garantisce il servizio (con un test).
    `id` è ciò che usano storico d'uso, trigger e diario: non si riusa mai. Solo app/pg_abilita.py la scrive.
    (La ricarica non è dell'istanza ma dell'abilità: D86, tabella `ricarica`.)
    `concessione_id` (passo 9; D80): l'istanza esiste **perché una fonte la concede in modo vincolato** e vive finché
    quella concessione vale per il personaggio. Un'abilità consegnata da una concessione non vincolata è del
    personaggio: non ha `concessione_id`. Non è una copia dell'abilità (l'istanza non ha né nome né meccanica):
    è la riga che serve a usarla, con il suo id per ricariche, storico e diario. La crea e la toglie solo
    app/concessioni.py (`allinea`); se la concessione sparisce, il database la toglie con lei (ON DELETE CASCADE).
    **Livello concesso e progresso personale sono due righe distinte (D81).** L'istanza con `concessione_id` è il
    livello concesso: il suo grado è quello scritto nella concessione, e non raccoglie né usi né progresso. Al primo
    uso di un'abilità concessa nasce l'**istanza personale** del personaggio (senza `concessione_id`), allo 0%:
    `provvisoria` dice che è nata così. Raccoglie lo storico d'uso e il progresso che il Master alza. Quando
    l'accesso concesso finisce, un'istanza provvisoria ancora al grado I e allo 0% si toglie con il suo storico; con
    un qualsiasi progresso dato dal Master resta al personaggio e smette di essere provvisoria (D89).
    **L'istanza personale è l'unico dato di progresso (D89)**: non c'è un progresso «al grado concesso» o «al grado
    bloccato». Un avanzamento dato dal Master si scrive qui, moltiplicato per il cambio fra il grado a cui il
    personaggio agisce e il suo (`pg_abilita.avanza`). Specializzazioni e varianti nascono solo su un'istanza del
    personaggio, mai sul livello concesso.
    **Il nodo padroneggiato e i suoi percorsi (D100).** Per la stessa abilità un personaggio ha al massimo **un nodo
    padroneggiato** e le istanze ancora in apprendimento. Un'istanza sua che arriva a X mentre il nodo c'è già **si
    fonde** con lui: resta la sua riga, con `fuso_in_id` che indica il nodo. È un **percorso** del nodo: tiene il suo
    storico d'uso, la sua passiva (che così ricorda il ciclo da cui è nata) e i rami nati da lei (`parent_id` di un
    ramo indica il percorso da cui è nato; il nodo di quel percorso è il suo genitore nell'albero). Il grado del nodo
    è la somma dei gradi dei suoi percorsi. Un percorso non indica mai un altro percorso (nessuna catena), sta sullo
    stesso portatore (foreign key composta, come `parent_id`) e sulla stessa abilità (lo garantisce il servizio); un
    livello concesso non si fonde mai (CHECK).
    `particolarita_id` (D112): l'istanza esiste **perché quella specializzazione concede l'abilità**, come
    `concessione_id` per le altre fonti; tolta la specializzazione, il database toglie l'istanza con lei (ON DELETE
    CASCADE). Mai insieme a `concessione_id` (CHECK): un'istanza ha al massimo una fonte che la tiene in vita."""
    __tablename__ = "pg_abilita"
    __table_args__ = (
        # D62: un personaggio può avere **più istanze della stessa abilità** (chiuso un ciclo l'istanza resta a X e si
        # riapprende con un'istanza nuova): non c'è più un vincolo di unicità su portatore e abilità
        UniqueConstraint("id", "portatore_id"),
        ForeignKeyConstraint(["parent_id", "portatore_id"], ["pg_abilita.id", "pg_abilita.portatore_id"],
                             ondelete="CASCADE", name="fk_pg_abilita_parent_id_portatore_id_pg_abilita"),
        ForeignKeyConstraint(["fuso_in_id", "portatore_id"], ["pg_abilita.id", "pg_abilita.portatore_id"],
                             ondelete="CASCADE", name="fk_pg_abilita_fuso_in_id_portatore_id_pg_abilita"),
        CheckConstraint("parent_id IS NULL OR parent_id <> id", name="parent"),
        # D100: un percorso fuso indica il suo nodo, mai sé stesso; un livello concesso non si fonde
        CheckConstraint("fuso_in_id IS NULL OR (fuso_in_id <> id AND concessione_id IS NULL)", name="fuso_in"),
        # D112: tenuta in vita da una fonte del catalogo oppure da una specializzazione, mai da tutte e due
        CheckConstraint("concessione_id IS NULL OR particolarita_id IS NULL", name="una_fonte"),
        CheckConstraint("grado >= 1", name="grado"),
        CheckConstraint("pct >= 0 AND pct <= 100", name="pct"),
        CheckConstraint("cicli_chiusi >= 0", name="cicli_chiusi"),
        CheckConstraint("usi >= 0", name="usi"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    # D346 (revisione 0074): le abilità sue di un esemplare (un famiglio), che crescono come quelle di un PG
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None, index=True)
    grado: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    pct: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    cicli_chiusi: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    usi: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    acquisita_at: Mapped[str] = istante()
    concessione_id: Mapped[int | None] = mapped_column(ForeignKey("concessione.id", ondelete="CASCADE"),
                                                       nullable=True, default=None, index=True)
    provvisoria: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    # D100: il nodo padroneggiato con cui questo percorso si è fuso; vuoto = è un nodo o un'istanza in apprendimento
    fuso_in_id: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None, index=True)
    # D112: la specializzazione che concede questa istanza; vuoto = non viene da una specializzazione.
    # `use_alter`: `particolarita` indica già `pg_abilita` (`istanza_id`); così l'ordine delle tabelle resta definito
    # (con SQLite la foreign key si scrive comunque dentro la CREATE TABLE)
    particolarita_id: Mapped[int | None] = mapped_column(
        ForeignKey("particolarita.id", ondelete="CASCADE", use_alter=True), nullable=True, default=None, index=True)
    # D198: i secondi dall'ultimo scatto del danno o della cura a turno di un'abilità passiva, fuori dagli scontri
    # (0–5): come `status_istanza.scatto_s` per uno status perenne (D48). Lo scrive solo il tempo (app/status_istanze.py)
    scatto_s: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class Particolarita(Base):
    """Ciò che un personaggio ha di suo su un'abilità che conosce (D1, D32): appartiene all'istanza, non al catalogo.
    Specializzazione e variante **sono fonti** (D112, D113): non contengono né effetti né modificatori, indicano
    un'abilità del catalogo, passiva o attiva (`abilita_id`), e la concedono al personaggio (la sua istanza è la riga
    di `pg_abilita` con `particolarita_id`). La loro `mech` è vuota.
    `variante` = cambia come il personaggio usa la sua versione dell'abilità, prima della chiusura del ciclo (D32).
    Anche la variante di un miracolo che usa la potenza o infligge danno (D199, D200; la revisione 0054 ha convertito
    quelle rimaste sull'istanza). Una variante con `abilita_id` vuoto e una `mech` che **aggiunge** alla base è solo un
    dato scritto prima: si legge ancora così.
    `specializzazione` = nasce alla chiusura di un ciclo. Il database garantisce che una specializzazione abbia sempre
    `abilita_id` (CHECK `abilita`).
    `grado_nascita` e `ciclo`: il grado e il ciclo in cui è nata. `contesto_dio`: solo per i miracoli, un testo che il
    Master può considerare, senza logica (D2). `ticket_id`: la richiesta approvata da cui è nata (D13, passo 7d).
    `concessa_da` è sempre un account: chi ha concesso una particolarità non si elimina, si disattiva.
    Solo app/pg_abilita.py la scrive."""
    __tablename__ = "particolarita"
    __table_args__ = (
        CheckConstraint(_in("tipo", _TIPI_PARTICOLARITA), name="tipo"),
        CheckConstraint("mech_versione >= 1", name="mech_versione"),
        CheckConstraint("grado_nascita >= 1", name="grado_nascita"),
        CheckConstraint("ciclo >= 1", name="ciclo"),
        # D112: una specializzazione concede sempre un'abilità del catalogo; D113 (revisione 0053): anche una variante,
        # e con D199, D200 (revisione 0054) anche quella di un miracolo; il vincolo resta quello della 0053
        CheckConstraint("tipo <> 'specializzazione' OR abilita_id IS NOT NULL", name="abilita"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    istanza_id: Mapped[int] = mapped_column(ForeignKey("pg_abilita.id", ondelete="CASCADE"), index=True)
    tipo: Mapped[str] = mapped_column(String(20))
    mech: Mapped[dict] = mapped_column(JSON, nullable=False)
    mech_versione: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    concessa_da: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    grado_nascita: Mapped[int] = mapped_column(Integer, nullable=False)
    ciclo: Mapped[int] = mapped_column(Integer, nullable=False)
    contesto_dio: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True, default=None)
    # D112, D113: l'abilità del catalogo (passiva o attiva) che la specializzazione o la variante concede
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)


# ---------- Abilità: l'uso (passo 7c, SCHEMA.md §4.7; D2, D10, D30) ----------

class UsoAbilita(Quando, Base):
    """Lo storico d'uso di un'istanza (D2): quando, in quale scontro e round (`turno`), su chi (`bersagli`), insieme a
    cosa (`insieme_a`), con che esito. `grado` è il grado usato: quello del nodo scelto come paradigma, o la somma dei
    nodi combinati (D10); i nodi stanno in `uso_nodo`. `livello_lancio` e `overcast` (D30): l'overcast si calcola al
    lancio sul grado del paradigma; `overcast_calcolato` è ciò che il programma ha calcolato, `overcast` ciò che vale
    dopo l'eventuale correzione del Master. `usata_da` = l'utente che ha fatto la richiesta.
    `backlash` (D391, revisione 0095): ciò che il programma ha calcolato al lancio ({punti, fattori, probabilita,
    gravita, fascia (lo status della fascia, per id), tiro, avvenuto, calcolato…}, `rules.backlash_esito`); vuoto se
    il lancio non aveva rischio. `avvenuto` lo corregge il Master, `calcolato` resta ciò che il programma ha deciso.
    Un uso improvvisato (D401, revisione 0099) non ha istanza: porta la `definizione` in linea (nome, descrizione,
    sfere per id, livello richiesto, meccanica, fonti e visti citati) e il portatore
    (`portatore_id`). Nessuna abilità nasce. Solo app/uso.py la scrive."""
    __tablename__ = "uso_abilita"
    __table_args__ = (
        CheckConstraint("grado >= 0", name="grado"),
        CheckConstraint("turno IS NULL OR turno >= 0", name="turno"),
        # D401 (revisione 0099): un uso è di un'istanza oppure improvvisato (la definizione in linea, il portatore)
        CheckConstraint("(istanza_id IS NULL) = (definizione IS NOT NULL)", name="improvvisato"),
        CheckConstraint("istanza_id IS NOT NULL OR portatore_id IS NOT NULL", name="portatore"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    istanza_id: Mapped[int | None] = mapped_column(ForeignKey("pg_abilita.id", ondelete="CASCADE"), nullable=True,
                                                   default=None, index=True)
    # D401 (revisione 0099): **l'uso improvvisato**, senza istanza: chi ha lanciato (esattamente uno) e la definizione
    # portata in linea (app/improvvisati.py: nome, descrizione, sfere per id, livello richiesto, meccanica, fonti).
    # Non nasce nessuna abilità
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                     nullable=True, default=None, index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    definizione: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id", ondelete="SET NULL"), nullable=True, default=None, index=True)
    turno: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    bersagli: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    insieme_a: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    esito: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    grado: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    livello_lancio: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    overcast: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    overcast_calcolato: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    usata_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, default=None)
    backlash: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)  # D391
    # D590 (revisione 0146): la personalità in scena di chi ha agito, se non era il PNG stesso (app/personalita.py)
    volto_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True, default=None,
                                                 index=True)


class SlotGrimorio(Base):
    """**Uno slot pieno di un grimorio** (D404, revisione 0099): l'incantesimo scritto in una copia dell'oggetto, per
    id. Gli slot sono un numero della definizione (`oggetto.slot_incantesimi`); i liberi = quel numero meno le righe
    della copia. Scrivere un incantesimo improvvisato in uno slot libero lo consolida subito (`uso_id` = l'uso da cui
    viene). Solo app/improvvisati.py la scrive."""
    __tablename__ = "slot_grimorio"
    __table_args__ = (UniqueConstraint("oggetto_istanza_id", "abilita_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oggetto_istanza_id: Mapped[int] = mapped_column(ForeignKey("oggetto_istanza.id", ondelete="CASCADE"), index=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), index=True)
    uso_id: Mapped[int | None] = mapped_column(ForeignKey("uso_abilita.id", ondelete="SET NULL"), nullable=True,
                                               default=None)
    scritto_at: Mapped[str] = istante()


class IncantesimoVisto(Base):
    """**Un incantesimo che un PG ha visto lanciare** (D403, revisione 0099): ciò che quel PG ne ha potuto vedere, da
    citare per imitarlo. `chi` = chi l'ha lanciato ({tipo, id, nome}, come lo vedeva); `nome` e `descrizione` = ciò che
    ha visto; `mech` = gli effetti visti (la meccanica senza costi, ricarica né rischio); `sfere` = gli id delle sole
    sfere che riconosce (quelle che ha studiato). `abilita_id` = l'incantesimo del catalogo, se lo era (un
    improvvisato non ne ha); `uso_id` = l'uso osservato. Solo app/improvvisati.py la scrive."""
    __tablename__ = "incantesimo_visto"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    at: Mapped[str] = istante()
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id", ondelete="SET NULL"), nullable=True,
                                                   default=None)
    uso_id: Mapped[int | None] = mapped_column(ForeignKey("uso_abilita.id", ondelete="SET NULL"), nullable=True,
                                               default=None)
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    chi: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    descrizione: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    mech: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    sfere: Mapped[list] = mapped_column(JSON, nullable=False, default=list)


class Ricarica(Base):
    """La ricarica di un'abilità per un personaggio (D39, D73, D86): **una riga per portatore e abilità**, mai per
    istanza. Tutte le istanze della stessa abilità condividono la riga: usarne una mette in ricarica l'abilità,
    qualunque istanza si scelga dopo (D86). Il portatore è un PG, un PNG o (D400, revisione 0098) un esemplare di
    creatura: esattamente uno. L'abilità si indica per id
    della definizione, mai per nome.
    - `secondi`: il tempo di gioco che manca (D15). Lo fa scalare solo il tempo che passa per il portatore
      (`avanza_tempo`, e a fine turno il motore di combattimento): nessun uso dell'ora reale.
    - `usi`: gli usi fatti **da quando questa ricarica è partita** (D96). La ricarica parte al primo uso fatto con
      tutti gli usi disponibili; gli altri (gli **usi disponibili per ricarica** dell'abilità: predefinito 1, li
      cambia solo un modificatore `usi_ricarica`, D86) restano disponibili mentre scorre, e alla fine tornano tutti.
      0 = una ricarica scritta prima di D96: gli usi sono finiti.
    - `lunga` = la ricarica non è in turni (ore, giorni, mesi, anni): «Nuovo scontro» non la svuota.
    Una riga esiste solo finché la ricarica scorre, e resta al personaggio anche se perde l'abilità (D97). Solo
    app/ricariche.py la scrive."""
    __tablename__ = "ricarica"
    __table_args__ = (
        UniqueConstraint("portatore_id", "abilita_id"),
        CheckConstraint("secondi >= 0", name="secondi"),
        CheckConstraint("usi >= 0", name="usi"),
        CheckConstraint("secondi > 0 OR usi > 0", name="in_corso"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), index=True)
    secondi: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    lunga: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    usi: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class PassivaSpesa(Base):
    """**Lo scudo di un'abilità passiva assorbito in parte fuori dagli scontri** (D215, §13.1 di D113): ciò che il
    comportamento ha già consumato e non è ancora tornato. Come la ricarica è dell'abilità, non dell'istanza (D86):
    una riga per portatore e abilità, un PG, un PNG o un esemplare (D400; esattamente uno). Torna intero solo quando lo scudo si esaurisce
    (è un uso: parte la ricarica scritta nella meccanica) o quando la ricarica di quell'abilità finisce; finché non
    torna la riga resta, anche se il portatore perde l'abilità (come la ricarica, D97). Solo app/ricariche.py la
    scrive."""
    __tablename__ = "passiva_spesa"
    __table_args__ = (
        UniqueConstraint("portatore_id", "abilita_id"),
        CheckConstraint("scudo > 0", name="scudo"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id", ondelete="CASCADE"), index=True)
    scudo: Mapped[float] = mapped_column(Float, nullable=False)


class TrattoScatto(Base):
    """**I secondi dall'ultimo scatto di uno status posseduto come tratto** (D48, D198, pacchetto F): un tratto con un
    danno o una cura a turno scatta anche fuori dagli scontri, ogni 6 secondi finché il portatore lo ha, e i secondi
    dall'ultimo scatto si contano fra un passaggio di tempo e l'altro, come `status_istanza.scatto_s` per uno status
    perenne e `pg_abilita.scatto_s` per una passiva. Il tratto non ha una riga (si legge dalle concessioni): questa è
    la sola cosa che il tempo gli lascia. Una riga per portatore (un PG o un PNG, esattamente uno) e status; 0 = nessuna
    riga. Solo app/status_istanze.py la scrive."""
    __tablename__ = "tratto_scatto"
    __table_args__ = (
        UniqueConstraint("portatore_id", "status_id"),
        CheckConstraint("scatto_s > 0", name="scatto_s"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id", ondelete="CASCADE"), index=True)
    scatto_s: Mapped[int] = mapped_column(Integer, nullable=False)


class UsoNodo(Base):
    """Un nodo del paradigma scelto per un uso (D10): l'istanza con cui l'abilità è stata eseguita. Più righe = nodi
    combinati. Solo app/uso.py la scrive."""
    __tablename__ = "uso_nodo"
    uso_id: Mapped[int] = mapped_column(ForeignKey("uso_abilita.id", ondelete="CASCADE"), primary_key=True)
    istanza_id: Mapped[int] = mapped_column(ForeignKey("pg_abilita.id", ondelete="CASCADE"), primary_key=True, index=True)


class RollNodo(Base):
    """Un nodo allegato a un tiro (D10): l'istanza da cui viene il bonus, con il bonus (`mod`) e la nota. Il nome non
    si salva: si legge dal catalogo. Solo app/uso.py la scrive."""
    __tablename__ = "roll_nodo"
    roll_id: Mapped[int] = mapped_column(ForeignKey("rolls.id", ondelete="CASCADE"), primary_key=True)
    istanza_id: Mapped[int] = mapped_column(ForeignKey("pg_abilita.id", ondelete="CASCADE"), primary_key=True, index=True)
    mod: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    testo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


# ---------- Modificatori (passo 8, SCHEMA.md §3.8; D17, D25, D27, D33) ----------

# Vocabolari chiusi del calcolo (app/calcolo.py): la funzione unica fa una cosa diversa per ciascun valore.
_TIPI_MODIFICATORE = ("imposta", "somma", "aumenta", "tetto")  # D395: `tetto`, applicato per ultimo
_BERSAGLI_MODIFICATORE = ("statistica", "derivata", "risorsa_max", "potenza", "usi_ricarica", "costo",
                          "intensita_status", "contributo", "rischio_backlash", "tempo_lancio", "rigenerazione")
# Esattamente un bersaglio, coerente con `bersaglio_tipo`. La potenza non ha una colonna obbligatoria: senza
# `abilita_id` vale per tutti i miracoli del portatore. Gli usi per ricarica (D86) sono un parametro di un'abilità:
# `abilita_id` è obbligatorio. Li porta ciò che porta modificatori: un'abilità passiva, uno status.
_BERSAGLIO_COERENTE = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata_id IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata_id IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL "
    "AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL) OR "
    # D112: il costo dell'azione in corso (`risorsa_id` facoltativo: vuoto = ogni costo dell'azione)
    "(bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL "
    "AND abilita_id IS NULL) OR "
    # D112: l'intensità di uno status nel momento in cui un'azione lo applica (`status_id` obbligatorio)
    "(bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR "
    # D113 §5: il contributo di una statistica in ogni formula che la legge (`parametro`: `fattore` o `divisore`)
    "(bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL "
    "AND parametro IN ('fattore', 'divisore') "
    "AND risorsa_id IS NULL AND derivata_id IS NULL AND abilita_id IS NULL) OR "
    # D391: i punti di rischio di backlash di chi lancia (nessuna colonna di bersaglio)
    "(bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    # D433: il tempo di lancio degli incantesimi di chi lancia, in turni (nessuna colonna di bersaglio)
    "(bersaglio_tipo = 'tempo_lancio' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    # D476: la rigenerazione di una risorsa, a ogni scatto della sua regola (`risorsa_id` obbligatorio)
    "(bersaglio_tipo = 'rigenerazione' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata_id IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")


class Modificatore(_Derivata, Base):
    """Un modificatore (D9, D17, D25): chi lo concede cambia una statistica, una derivata (o un parametro della sua
    formula), il massimo di una risorsa, la potenza di un miracolo o gli usi disponibili per ricarica di un'abilità
    (D86); e, da D112, il **costo** dell'azione in corso (`risorsa_id` facoltativo: vuoto = ogni costo) e
    l'**intensità di uno status** nel momento in cui un'azione lo applica (`status_id`: vale anche per i derivati);
    e, da D113, il **contributo di una statistica** in ogni formula che la legge (`statistica_id`, `parametro` =
    `fattore` o `divisore`); e, da D391, i **punti di rischio di backlash** di chi lancia (`rischio_backlash`, senza
    colonna di bersaglio).
    - **Chi lo concede**: sempre una voce del catalogo (`voce_id`: uno status, un'abilità passiva). Una
      specializzazione non porta righe (D112): concede un'abilità del catalogo, e le righe sono di quella.
    - **Che cosa cambia**: `bersaglio_tipo` e la colonna che gli corrisponde, tutte per id. `parametro` è il
      nome di un parametro della formula.
    - **Come**: `tipo` (`imposta`, `somma`, `aumenta`), il dato di D17. Se la riga è un **effetto in corso** o un
      **effetto permanente** (D113 §2) non si scrive: lo decide chi la porta (uno status è in corso, un'abilità
      passiva è permanente).
    - `valore`: il numero (`aumenta` = punti percentuali). Vuoto, solo per una voce: vale l'intensità dell'istanza
      che lo porta (lo status applicato «al 20%»), per `fattore_intensita` (D395: vuoto = 1, −1 = la toglie).
    - `tipo` `tetto` (D395): applicato per ultimo, il valore non supera quel numero.
    Solo app/modificatori.py la scrive."""
    __tablename__ = "modificatore"
    __table_args__ = (
        CheckConstraint(_in("bersaglio_tipo", _BERSAGLI_MODIFICATORE), name="bersaglio_tipo"),
        CheckConstraint(_BERSAGLIO_COERENTE, name="bersaglio"),
        CheckConstraint(_in("tipo", _TIPI_MODIFICATORE), name="tipo"),
        # D112: lo status si indica solo per il bersaglio «intensità di uno status applicato»
        CheckConstraint("status_id IS NULL OR bersaglio_tipo = 'intensita_status'", name="status_id"),
        # D395: il fattore dell'intensità vale solo per una riga senza valore
        CheckConstraint("fattore_intensita IS NULL OR valore IS NULL", name="fattore_intensita"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), nullable=False, index=True)
    bersaglio_tipo: Mapped[str] = mapped_column(String(20))
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None)
    statistica_id: Mapped[int | None] = mapped_column(ForeignKey("statistica.voce_id"), nullable=True, default=None)
    risorsa_id: Mapped[int | None] = mapped_column(ForeignKey("risorsa.voce_id"), nullable=True, default=None)
    status_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None)
    parametro: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None)
    tipo: Mapped[str] = mapped_column(String(10))
    valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D395: solo per una riga senza valore: vale intensità × questo fattore (vuoto = 1; −1 = toglie l'intensità)
    fattore_intensita: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D477 (revisione 0109): la riga vale solo contro un bersaglio che porta questa etichetta (una voce `etichetta`,
    # D368): «+10% contro i non-morti». Vuota = vale sempre (con le altre condizioni della riga)
    contro_etichetta_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)


class VoceEtichetta(Base):
    """**Le etichette che una voce del catalogo porta** (D477, revisione 0109): una specie, una razza, uno status
    porta l'etichetta «Non-morto». Il bersaglio di un'azione porta le etichette della sua specie, della sua razza e
    degli status che ha addosso; una riga di `modificatore` con `contro_etichetta_id` vale solo contro chi ne porta
    una. Solo app/etichette.py la scrive."""
    __tablename__ = "voce_etichetta"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"), primary_key=True)
    etichetta_id: Mapped[int] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"), primary_key=True, index=True)


# ---------- Titoli e concessioni (passo 9, SCHEMA.md §3.7, §3.7b, §4.5; D6, D9, D18, D21) ----------

class Titolo(ConRarita, Base):
    """Un titolo del catalogo (D9): voce (nome, descrizione, altri nomi) più `rarita` (chiave del vocabolario chiuso;
    vuota = non ancora definita, D6) e `unico` (un solo possessore). Ciò che fa sono i suoi **tratti**: righe di
    `fonte_statistica` (i bonus fissi alle statistiche, D113 §3) e di `concessione` (le abilità e gli status che
    concede; ogni bonus con una condizione è una passiva concessa).
    Solo app/titoli.py la legge e la scrive."""
    __tablename__ = "titolo"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    unico: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    voce: Mapped[Voce] = relationship(lazy="joined")


class Concessione(ConRarita, Base):
    """«Una fonte concede un'entità» (D18, D80, D82): un solo meccanismo per titoli, talenti, classi e razze, ed è
    ciò che una fonte dà, oltre ai bonus fissi alle statistiche (`fonte_statistica`, D113 §3): un bonus con una
    condizione è una passiva concessa (una fonte non ha righe di `modificatore`). Concede anche uno status (D81).
    `fonte_id` = chi concede, `oggetto_id` = che cosa (il tipo di entità è `voce.tipo` dell'oggetto: un'abilità, uno
    status). `vincolata` (D80, scelta 1000): vera = vale solo finché il personaggio ha la fonte, e si calcola in
    lettura; falsa (predefinito) = consegnata al personaggio quando riceve la fonte, e da lì è sua. `parametri` =
    dati validati per tipo di oggetto (il grado di partenza di un'abilità; stack, intensità e durata di uno status).
    `rarita`: nel contratto, per ciò che un talento concede a una certa rarità; oggi sempre vuota.
    `limite_consegne` (D90): quante volte al massimo uno stesso personaggio riceve questa concessione; vuoto = senza
    limite (non zero). Il conto è in `consegna`.
    `vale_se` (D164): lo stato in cui il portatore deve detenere la fonte perché la concessione valga (per un oggetto:
    `indossato` o `posseduto`); vuoto per le fonti che non hanno stati. Ciò che si concede può essere anche un
    **oggetto** del catalogo (D170): si consegna una volta, con la quantità.
    **La fonte fuori dal catalogo (D264, revisione 0061)**: chi concede è esattamente uno fra una voce del catalogo
    (`fonte_id`), una missione (`missione_id`, D253: finché una sua partecipazione è aperta) e una sola partecipazione
    di una missione (`partecipazione_id`, D273, revisione 0063: finché è aperta, solo per i suoi titolari) e un
    evento (`innesco_id`, D385, revisione 0089: mentre dura, a chi dice il suo proprietario), un possedimento
    (`possedimento_id`) e un rango (`rango_id`) (D515, revisione 0127: le fonti del mondo, app/fonti_mondo.py; le
    organizzazioni, i tipi di possedimento e i contesti sono voci e stanno in `fonte_id`). Domani un dungeon avrà
    la sua colonna nello stesso vincolo.
    **La condizione sul grado (D703, revisione 0170)**: con `se_abilita_id` la concessione vale solo per chi in
    quell'abilità ha un grado suo da `se_grado_da` in su e/o sotto `se_grado_sotto` (0 se non la ha). Una sfera si
    indica con la skill che è la sua conoscenza (D3).
    Solo app/concessioni.py la legge e la scrive."""
    __tablename__ = "concessione"
    __table_args__ = (
        CheckConstraint("(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) "
                        "+ (innesco_id IS NOT NULL) + (possedimento_id IS NOT NULL) + (rango_id IS NOT NULL) = 1",
                        name="fonte"),
        CheckConstraint("fonte_id <> oggetto_id", name="non_se_stessa"),
        CheckConstraint("limite_consegne IS NULL OR limite_consegne >= 1", name="limite_consegne"),
        CheckConstraint("vale_se IS NULL OR " + _in("vale_se", _VALE_SE_CONCESSIONE), name="vale_se"),
        CheckConstraint("(se_abilita_id IS NULL) = (se_grado_da IS NULL AND se_grado_sotto IS NULL)", name="se_grado"),
        CheckConstraint("(se_grado_da IS NULL OR se_grado_da >= 1) AND (se_grado_sotto IS NULL OR se_grado_sotto >= 1) "
                        "AND (se_grado_da IS NULL OR se_grado_sotto IS NULL OR se_grado_da < se_grado_sotto)",
                        name="se_grado_valori"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fonte_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="CASCADE"), nullable=True, default=None, index=True)
    innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="CASCADE"), nullable=True,
                                                   default=None, index=True)
    # D515 (P-5, revisione 0127): un possedimento (chi ci vive o ci si trova, `vale_se`) e un rango di
    # un'organizzazione (chi lo tiene) concedono come ogni fonte
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    rango_id: Mapped[int | None] = mapped_column(ForeignKey("rango.id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    vincolata: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    parametri: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    # D90: quante volte al massimo questa concessione viene ricevuta da uno stesso personaggio; vuoto = senza limite
    limite_consegne: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    vale_se: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)  # D164
    # D703: il grado di chi riceve
    se_abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None,
                                                      index=True)
    se_grado_da: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    se_grado_sotto: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class Consegna(Base):
    """Quante volte un personaggio ha **ricevuto** una concessione (D90): una riga per concessione e portatore, con
    il conto. Serve al limite dichiarato sulla concessione (`concessione.limite_consegne`): raggiunto il limite, le
    ricezioni dopo non consegnano nulla e non danno insight. Conta ogni consegna di una concessione non vincolata.
    **Per una concessione vincolata la riga dice che è già valsa per quel personaggio (D95)**: nasce la prima volta
    che la concessione vale per lui, ed è ciò che il programma ricorda per non dare l'insight una seconda volta.
    Il portatore è un PG, un PNG o (D386, revisione 0090) un esemplare di creatura: esattamente uno.
    Sparita la concessione o il personaggio, il conto sparisce con loro. Solo app/consegne.py la legge e la scrive."""
    __tablename__ = "consegna"
    __table_args__ = (
        UniqueConstraint("concessione_id", "portatore_id"),
        CheckConstraint("quante >= 1", name="quante"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    concessione_id: Mapped[int] = mapped_column(ForeignKey("concessione.id", ondelete="CASCADE"), index=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    quante: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    ultima_at: Mapped[str] = istante()


_STATI_INSIGHT = ("applicato", "annullato", "riappreso")
_VERSI_INSIGHT = ("ricevuto", "percorso")


class Insight(Base):
    """Un **insight** (D88): l'avanzamento che il programma ha dato da solo all'istanza personale di un'abilità quando
    il personaggio l'ha ricevuta di nuovo a un grado non superiore al suo. `istanza_id` = l'istanza che è avanzata:
    il portatore e l'abilità sono i suoi (D534: si leggono da lì, non si ripetono); `concessione_id` = la concessione da cui viene (vuota se è stata tolta);
    `grado_concesso` = il grado ricevuto; `punti` = l'avanzamento dato, in punti percentuali al grado concesso;
    `grado_prima`/`pct_prima` e `grado_dopo`/`pct_dopo` = l'istanza prima e dopo, per poterlo annullare.
    `stato`: `applicato`; `annullato` (il Master lo ha tolto); `riappreso` (il giocatore ha preferito riapprendere
    l'abilità da zero come nuova istanza, D62: l'insight è stato tolto ed è nata `nuova_istanza_id`).
    `ticket_id` = l'avviso con cui il Master ne ha avuto notizia.
    `verso` (D91): `ricevuto` = il personaggio la aveva a un grado non inferiore, e il grado ricevuto è diventato
    avanzamento (D88: `punti` maturati al grado concesso); `percorso` = la aveva più in basso, è salito al grado
    consegnato (`grado_concesso`) e il suo percorso è diventato avanzamento (`punti` maturati a `grado_prima`).
    `istanza_nata` (D92): la aveva solo a X, e l'istanza su cui l'insight è scritto è nata per riceverlo.
    Solo app/insight.py la legge e la scrive."""
    __tablename__ = "insight"
    __table_args__ = (
        CheckConstraint(_in("stato", _STATI_INSIGHT), name="stato"),
        CheckConstraint("grado_concesso >= 1", name="grado_concesso"),
        CheckConstraint(_in("verso", _VERSI_INSIGHT), name="verso"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    istanza_id: Mapped[int] = mapped_column(ForeignKey("pg_abilita.id", ondelete="CASCADE"), index=True)
    portatore_id: Mapped[int] = column_property(
        select(PgAbilita.portatore_id).where(PgAbilita.id == istanza_id)
        .correlate_except(PgAbilita).scalar_subquery())
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    abilita_id: Mapped[int] = column_property(
        select(PgAbilita.abilita_id).where(PgAbilita.id == istanza_id)
        .correlate_except(PgAbilita).scalar_subquery())
    concessione_id: Mapped[int | None] = mapped_column(ForeignKey("concessione.id", ondelete="SET NULL"), nullable=True, default=None, index=True)
    grado_concesso: Mapped[int] = mapped_column(Integer, nullable=False)
    punti: Mapped[float] = mapped_column(Float, nullable=False, default=100, server_default="100")
    grado_prima: Mapped[int] = mapped_column(Integer, nullable=False)
    pct_prima: Mapped[float] = mapped_column(Float, nullable=False)
    grado_dopo: Mapped[int] = mapped_column(Integer, nullable=False)
    pct_dopo: Mapped[float] = mapped_column(Float, nullable=False)
    stato: Mapped[str] = mapped_column(String(10), nullable=False, default="applicato", server_default="applicato")
    nuova_istanza_id: Mapped[int | None] = mapped_column(ForeignKey("pg_abilita.id", ondelete="SET NULL"), nullable=True, default=None)
    verso: Mapped[str] = mapped_column(String(10), nullable=False, default="ricevuto", server_default="ricevuto")
    istanza_nata: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True, default=None)
    creato_at: Mapped[str] = istante()


class Rarita(Base):
    """**Un gradino della scala delle rarità** (D413, revisione 0101; una voce del catalogo dalla 0134, D534).
    `chiave` è stabile (le regole della crescita, i file e i testi la usano), il nome è quello della voce, `ordine` la posizione nella scala (1 = la più comune: il «grado» della rarità). I numeri che
    la rarità porta sono suoi: il danno base delle armi (`arma_base_min`–`arma_base_max`, vuoto = aperto in alto), il
    moltiplicatore delle creature (`molt_creatura`, grado³ nel seme) e l'ultimo livello per cui è la rarità tipica
    dell'arma (`fino_al_livello`, vuoto = da lì in su). Solo app/rarita.py la scrive; le funzioni pure la leggono dal
    quadro della richiesta (app/quadro.py)."""
    __tablename__ = "rarita"
    __table_args__ = (
        CheckConstraint("ordine >= 1", name="ordine"),
        CheckConstraint("arma_base_min >= 0", name="arma_base_min"),
        CheckConstraint("arma_base_max IS NULL OR arma_base_max >= arma_base_min", name="arma_base_max"),
        CheckConstraint("molt_creatura >= 0", name="molt_creatura"),
        CheckConstraint("fino_al_livello IS NULL OR fino_al_livello >= 0", name="fino_al_livello"),
        CheckConstraint("valore_oggetto IS NULL OR valore_oggetto >= 0", name="valore_oggetto"),  # D457, rev. 0105
    )
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    id = synonym("voce_id")
    chiave: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False)
    arma_base_min: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    arma_base_max: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    molt_creatura: Mapped[float] = mapped_column(Float, nullable=False, default=1, server_default="1")
    fino_al_livello: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D457 (revisione 0105): il valore, in corone, di un oggetto di questa rarità che non scrive il suo; vuoto =
    # nessuno (il canone non lo dice: nel seme è vuoto per ogni rarità)
    valore_oggetto: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    voce: Mapped[Voce] = relationship(lazy="joined")

    @property
    def nome(self) -> str:
        return self.voce.nome


class TabellaNomi(Base):
    """**Una tabella di nomi del gioco** (D462, revisione 0106): un elenco con nome che prima era scritto nel codice
    (scelta 5304): i gradi di potere, i profili del bottino, le zone magiche, le linee di potere, le
    metamagie. `chiave` è stabile (il programma la legge, l'import la indica), `nome` è ciò che si mostra,
    `righe` l'elenco in ordine (JSON), con i campi che il programma legge per quella chiave (app/tabelle_nomi.py
    `SCHEMI`, che le controlla). Solo app/tabelle_nomi.py la scrive; le funzioni pure la leggono dal quadro della
    richiesta (app/quadro.py)."""
    __tablename__ = "tabella_nomi"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chiave: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    righe: Mapped[list] = mapped_column(JSON, nullable=False, default=list)


# I formati con cui una derivata si mostra (D412): un verbo del telaio (il frontend li sa scrivere)
_FORMATI_DERIVATA = ("kg", "pct", "mult", "int", "int1", "dec", "permin")


class Derivata(Base):
    """**Una statistica derivata del catalogo** (D412, revisione 0101): precisione, evasione, difesa… La formula è un
    dato, `formula`: un piccolo albero di espressione (app/derivate.py: numeri, parametri, il contributo di una
    statistica, somma, prodotto, parte intera, «se», «se ha la statistica con il flag», il divisore magico), che il
    programma valuta senza mai eseguire testo. `chiave` è stabile: la indicano i modificatori (`derivata`) e il motore
    (precisione, evasione, critico…). `parametri` = {nome: valore di partenza} (i bersagli `derivata` + `parametro` dei
    modificatori), `tetto` = il tetto di partenza (D69; vuoto = nessun tetto), `solo_flag` = la derivata c'è solo per
    chi ha la statistica con quel flag. `testo` = la formula da leggere, se non la si vuole generata dall'albero;
    `coda_formula` e `coda_spiegazione` = ciò che segue la formula e il calcolo («%», « kg»); `nota` = il testo d'aiuto,
    con i segnaposto di app/derivate.py. `ordine` e `prima_delle_rigenerazioni` dicono dove sta sulla scheda (le
    rigenerazioni delle risorse di sistema vengono dopo le derivate con il flag). Solo app/derivate.py la scrive."""
    __tablename__ = "derivata"
    __table_args__ = (
        CheckConstraint(_in("formato", _FORMATI_DERIVATA), name="formato"),
        CheckConstraint("tetto IS NULL OR tetto >= 0", name="tetto"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chiave: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    formato: Mapped[str] = mapped_column(String(10), nullable=False)
    fonte: Mapped[str] = mapped_column(String(200), nullable=False, default="Regole", server_default="Regole")
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    prima_delle_rigenerazioni: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    solo_flag: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None)
    parametri: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    tetto: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    formula: Mapped[Any] = mapped_column(JSON, nullable=False)
    testo: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    coda_formula: Mapped[str] = mapped_column(String(60), nullable=False, default="", server_default="")
    coda_spiegazione: Mapped[str] = mapped_column(String(60), nullable=False, default="", server_default="")
    nota: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)


class Regola(Base):
    """Un **numero delle regole che il Master può cambiare** (D26: i valori di seed sono dati, non costanti nel
    codice). Una riga per regola: `chiave` (l'elenco è chiuso, in app/regole.py: aggiungerne una è scrivere lì il
    suo valore di partenza) e `valore`. Oggi: `rapporto_gradi`, il rapporto fra il peso di un grado e quello del
    grado prima (D88, D89: `peso(g) = rapporto ^ (g − 1)`). Solo app/regole.py la legge e la scrive. Un valore può
    essere 0 (revisione 0079): una regola sì/no, come `dadi_del_tavolo`, vale 0 per «no»."""
    __tablename__ = "regola"
    __table_args__ = (CheckConstraint("valore >= 0", name="valore"),)
    chiave: Mapped[str] = mapped_column(String(40), primary_key=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)


class FasciaVita(Base):
    """**Una fascia della vita a parole** (D506, revisione 0121): come legge la vita di un altro chi non la vede in
    cifre (D371). `soglia` in % del massimo: la fascia vale sopra la sua soglia; quella a 100 vale a vita piena, quella
    a 0 fino a 1 HP (a 0 HP si è inerme). Le soglie non si ripetono, e ci sono sempre 0 e 100 (app/fasce_vita.py, il
    solo che la scrive)."""
    __tablename__ = "fascia_vita"
    __table_args__ = (CheckConstraint("soglia >= 0 AND soglia <= 100", name="soglia"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False)
    soglia: Mapped[float] = mapped_column(Float, nullable=False, unique=True)


class TalentoLivello(Base):
    """**Un livello della scala dei talenti** (D18, D570; revisione 0143): salendo a `livello` a un PG spetta un talento
    della rarità indicata. Un livello senza riga non dà nulla: la scala non si estrapola. Solo app/talenti_livello.py la
    scrive; le funzioni pure la leggono dal quadro (app/quadro.py)."""
    __tablename__ = "talento_livello"
    __table_args__ = (CheckConstraint("livello >= 1", name="livello"),)
    livello: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    rarita_id: Mapped[int] = mapped_column(ForeignKey("rarita.voce_id"), nullable=False, index=True)


class RegolaCambio(Quando, Base):
    """La traccia di un cambio di regola (D419, revisione 0102): quale regola, il valore di prima (vuoto = non c'era)
    e quello dopo, chi l'ha cambiata (vuoto = il sistema, o un utente cancellato), quando (ora vera), in quale
    sessione e a quale ora di gioco. Si scrive solo cambiando una regola (app/regole.py `imposta`); la legge il Master
    (GET /api/regole/storia) e il racconto della sessione per il Master. `chiave` non ha una chiave esterna verso
    `regola`: è storia, e una regola senza riga vale il suo valore di partenza (D528)."""
    __tablename__ = "regola_cambio"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chiave: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    prima: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    dopo: Mapped[float] = mapped_column(Float, nullable=False)
    utente_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)


class PgTitolo(Base):
    """Un titolo posseduto da un portatore: un PG o un PNG, esattamente uno (D282, revisione 0066). `unico_blocco` vale
    `titolo_id` quando il titolo è unico e resta vuoto altrimenti: con `UNIQUE(unico_blocco)` **è il database a
    rifiutare un secondo possessore** (SCHEMA §4.5), fra i PG e i PNG insieme, e il vincolo `unico_blocco` impedisce
    di scriverci altro. Lo imposta app/titoli.py, il solo modulo che scrive qui. Eliminato il portatore, le sue righe
    spariscono con lui."""
    __tablename__ = "pg_titolo"
    __table_args__ = (
        UniqueConstraint("portatore_id", "titolo_id"),
        UniqueConstraint("unico_blocco"),
        CheckConstraint("unico_blocco IS NULL OR unico_blocco = titolo_id", name="unico_blocco"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    titolo_id: Mapped[int] = mapped_column(ForeignKey("titolo.voce_id"), index=True)
    acquisito_at: Mapped[str] = istante()
    unico_blocco: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class RollTitolo(Base):
    """Un titolo allegato a un tiro: il titolo posseduto da cui viene il bonus, con il bonus (`mod`) e la nota. Il nome
    non si salva: si legge dal catalogo, come per i nodi delle abilità (`roll_nodo`). Solo app/titoli.py la scrive."""
    __tablename__ = "roll_titolo"
    roll_id: Mapped[int] = mapped_column(ForeignKey("rolls.id", ondelete="CASCADE"), primary_key=True)
    titolo_id: Mapped[int] = mapped_column(ForeignKey("titolo.voce_id"), primary_key=True, index=True)
    mod: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    testo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


class Talento(ConRarita, Base):
    """Un talento del catalogo (passo 10; D18, SCHEMA.md §3.7): la voce (nome, descrizione, altri nomi) più `rarita`,
    una chiave del vocabolario chiuso o vuota = non ancora definita. Gli effetti sono la descrizione (D18); ciò che
    cambia ai numeri e ciò che concede sono righe di `fonte_statistica` (D113 §3) e di `concessione`, lo stesso
    meccanismo dei titoli. Solo app/talenti.py la legge e la scrive."""
    __tablename__ = "talento"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    voce: Mapped[Voce] = relationship(lazy="joined")


class PgTalento(ConRarita, Base):
    """Un talento posseduto (SCHEMA.md §4.5b). Il portatore è un PG o un PNG: esattamente uno. `rarita` è quella a cui
    il personaggio lo possiede (D18: già pronta per l'evoluzione futura); vuota = non definita. Non contiene né il
    nome né l'effetto: si leggono dal catalogo. Solo app/talenti.py la scrive. Eliminato il portatore, le sue righe
    spariscono con lui."""
    __tablename__ = "pg_talento"
    __table_args__ = (
        UniqueConstraint("portatore_id", "talento_id"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    talento_id: Mapped[int] = mapped_column(ForeignKey("talento.voce_id"), index=True)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    acquisito_at: Mapped[str] = istante()


class Devozione(Base):
    """**La devozione** (D137): un PG o un PNG (esattamente uno) è devoto di un dio del catalogo. Il dio è una fonte
    come un titolo o una classe: finché la devozione c'è, il portatore riceve ciò che il dio concede, con le regole di
    ogni concessione (app/concessioni.py). Un portatore può essere devoto di più dei, di ognuno una volta. La assegna
    e la toglie solo il Master; la scrive solo app/devozione.py. Eliminato il portatore, le sue righe spariscono con
    lui."""
    __tablename__ = "devozione"
    __table_args__ = (
        UniqueConstraint("portatore_id", "dio_id"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    dio_id: Mapped[int] = mapped_column(ForeignKey("dio.voce_id"), index=True)
    acquisito_at: Mapped[str] = istante()


class RollTalento(Base):
    """Un talento allegato a un tiro: il talento posseduto da cui viene il bonus, con il bonus (`mod`) e la nota. Il
    nome non si salva: si legge dal catalogo, come per i titoli (`roll_titolo`). Solo app/talenti.py la scrive."""
    __tablename__ = "roll_talento"
    roll_id: Mapped[int] = mapped_column(ForeignKey("rolls.id", ondelete="CASCADE"), primary_key=True)
    talento_id: Mapped[int] = mapped_column(ForeignKey("talento.voce_id"), primary_key=True, index=True)
    mod: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    testo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


class Classe(ConRarita, Base):
    """Una classe del catalogo (D6, D18): voce (nome, descrizione, altri nomi) più `parent_id` (la classe di cui è la
    specializzazione: albero, come skill e status) e `rarita` (chiave del vocabolario chiuso; vuota = non ancora
    definita). Ciò che dà a chi la possiede sono le sue righe di `concessione`, e nient'altro: una classe non porta
    né flag di comportamento né modificatori (D82, D83). `scelta_creazione` = si può scegliere creando un
    personaggio: è una proprietà della definizione, come la rarità (dice come la classe si propone nel catalogo, non
    che cosa succede a chi la possiede). L'equipaggiamento iniziale è una concessione di oggetti come le altre
    (D170, revisione 0050). **D486 (revisione 0110): come la classe si presenta** a chi la sceglie: `ruolo` (due o tre
    parole, «Cura e supporto»), `atmosfera` (una frase), `adatto_a` (per chi è), `colore` (#rrggbb) e `icona` (una
    chiave del vocabolario delle icone, `classi.ICONE`); vuoti = non ancora scritti. Dicono come si mostra, non che
    cosa dà. Solo app/classi.py la legge e la scrive."""
    __tablename__ = "classe"
    __table_args__ = (CheckConstraint("parent_id IS NULL OR parent_id <> voce_id", name="non_se_stessa"),)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("classe.voce_id"), nullable=True, default=None, index=True)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    scelta_creazione: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    ruolo: Mapped[str] = mapped_column(String(40), nullable=False, default="", server_default="")  # D486
    atmosfera: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    adatto_a: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    colore: Mapped[str] = mapped_column(String(7), nullable=False, default="", server_default="")
    icona: Mapped[str] = mapped_column(String(20), nullable=False, default="", server_default="")
    voce: Mapped[Voce] = relationship(lazy="joined")


class Razza(Base):
    """Una razza del catalogo (D6). Ciò che fa sono i suoi tratti: righe di `concessione`. `di_partenza` (D538,
    revisione 0136) = la razza con cui nasce ogni PG: al più una, lo impone l'indice. Solo app/razze.py la legge e la
    scrive."""
    __tablename__ = "razza"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    di_partenza: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    voce: Mapped[Voce] = relationship(lazy="joined")


Index("uq_razza_di_partenza", Razza.di_partenza, unique=True, sqlite_where=Razza.di_partenza.is_(True))


class PgClasse(Base):
    """Una classe acquisita da un portatore, un PG o un PNG (esattamente uno: D282, revisione 0066), con il livello a
    cui l'ha ottenuta (D18). L'elenco è la storia delle sue classi; **la classe attuale è l'ultima**. Ha preso il posto
    del testo `characters.classe`. La scrive solo app/classi.py. Eliminato il portatore, le sue righe spariscono con
    lui."""
    __tablename__ = "pg_classe"
    __table_args__ = (
        UniqueConstraint("portatore_id", "classe_id"),
        CheckConstraint("livello_ottenuta >= 1", name="livello_ottenuta"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    classe_id: Mapped[int] = mapped_column(ForeignKey("classe.voce_id"), index=True)
    livello_ottenuta: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    acquisita_at: Mapped[str] = istante()


# ---------- Le statistiche che una fonte dà (D113 §3, PIANO_D113 §6) ----------

class FonteStatistica(Base):
    """**Le statistiche che una fonte dà** (D113 §3): una riga per statistica, un bonus fisso senza condizioni.
    `fonte_id` = il titolo, la classe, la razza o il talento (lo controlla app/statistiche_fonte.py), `statistica_id`
    = la statistica del catalogo, `valore` = il bonus (mai 0). `vincolata` (D80, D82): vera = vale finché il portatore
    ha la fonte, e si calcola in lettura; falsa (predefinito) = consegnata quando la riceve (`dono_statistica`), e
    resta sua. Tutto ciò che ha una condizione, un innesco o cambia qualcosa che non è una statistica è un'abilità
    passiva concessa, non una riga qui. `vale_se` (D164): per una fonte che ha stati (un oggetto), lo stato in cui
    la riga vale (`indossato`, `posseduto`); vuoto per le altre. Solo app/statistiche_fonte.py la legge e la scrive."""
    __tablename__ = "fonte_statistica"
    __table_args__ = (
        UniqueConstraint("fonte_id", "statistica_id"),
        CheckConstraint("valore <> 0", name="valore"),
        CheckConstraint("vale_se IS NULL OR " + _in("vale_se", _VALE_SE), name="vale_se"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fonte_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)
    vincolata: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    vale_se: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)  # D164


class DonoStatistica(Base):
    """**Un bonus non vincolato consegnato** (D113 §3, D80): quando un portatore riceve una fonte, ogni sua riga di
    `fonte_statistica` non vincolata diventa un dono, che resta suo anche se perde la fonte. Il portatore è un PG o un
    PNG (esattamente uno). `fonte_statistica_id` = la riga da cui viene (vuota se è stata tolta dalla fonte: il dono
    resta); `fonte_id` = la fonte, per la spiegazione del numero anche quando la riga non c'è più; `at` = quando.
    Solo app/statistiche_fonte.py la legge e la scrive."""
    __tablename__ = "dono_statistica"
    __table_args__ = (
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    statistica_id: Mapped[int] = mapped_column(ForeignKey("statistica.voce_id"), index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)
    fonte_statistica_id: Mapped[int | None] = mapped_column(ForeignKey("fonte_statistica.id", ondelete="SET NULL"),
                                                           nullable=True, default=None, index=True)
    fonte_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    at: Mapped[str] = istante()


# ---------- Le missioni (D244–D255, revisione 0060). Solo app/missioni.py le legge e le scrive ----------

_STATI_PARTECIPAZIONE = ("aperta", "chiusa")
# D251: chi incassa quando il party è cambiato, i membri all'apertura o quelli alla chiusura; è anche il momento
# dell'istantanea dei membri (`missione_membro`)
_MOMENTI_MISSIONE = ("apertura", "chiusura")
# D259: che cosa il Master ha fatto della missione successiva proposta dal finale raggiunto
_SUCCESSIVA_MISSIONE = ("aperta", "scartata")
# D267: un'offerta di condivisione (revisione 0061)
_STATI_OFFERTA = ("aperta", "accettata", "rifiutata", "ritirata")
# Un obiettivo o un finale sta sulla definizione (il modello, copiato all'apertura) o su una partecipazione
_UN_PROPRIETARIO = "(missione_id IS NULL) <> (partecipazione_id IS NULL)"


class Missione(ConRarita, Base):
    """**Una missione** (D244): la definizione. Titolo, difficoltà sulle 8 rarità (necessaria, D275: revisione 0064),
    livello consigliato, descrizione; gli allegati (`missione_allegato`), gli obiettivi e i finali modello (copiati in ogni
    partecipazione all'apertura). `origine` = chi l'ha aperta: un PG (`origine_pg_id`), un PNG (`origine_npc_id`) o il
    Mondo (nessuno dei due); `origine_nome` = il nome di allora, da mostrare se l'origine non c'è più.
    I due limiti (D244): `max_chiusure` = quante partecipazioni diverse si possono chiudere con un finale che non è un
    fallimento; `max_per_titolare` = quante partecipazioni può avere lo stesso titolare. Vuoti = senza limite.
    `pubblica` (D250): la conoscono tutti i PG (una taglia affissa), oltre ai titolari."""
    __tablename__ = "missione"
    __table_args__ = (
        CheckConstraint("livello_consigliato IS NULL OR livello_consigliato >= 1", name="livello_consigliato"),
        CheckConstraint("max_chiusure IS NULL OR max_chiusure >= 1", name="max_chiusure"),
        CheckConstraint("max_per_titolare IS NULL OR max_per_titolare >= 1", name="max_per_titolare"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    titolo: Mapped[str] = mapped_column(String(120), nullable=False)
    rarita_id: Mapped[int] = mapped_column(ForeignKey("rarita.voce_id"), nullable=False)  # D464
    livello_consigliato: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    descrizione: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    origine_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                             nullable=True, default=None, index=True)
    origine_pg_id = attore("origine_pg_id", "pg", "origine_portatore_id")
    origine_npc_id = attore("origine_npc_id", "npc", "origine_portatore_id")
    origine_creatura_id = attore("origine_creatura_id", "creatura", "origine_portatore_id")
    origine_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    max_chiusure: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    max_per_titolare: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    pubblica: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    creata_at: Mapped[str] = istante()


class MissioneAllegato(Base):
    """Un allegato di una missione (D244): un'entità per id, esattamente una fra un PG, un PNG, l'esemplare di una
    creatura e una voce del catalogo (una specie del Bestiario, un oggetto, un titolo, un dio…). Una volta sola per
    missione. Tolto il PG, il PNG o l'esemplare, l'allegato se ne va con lui; le voci non si cancellano (si archiviano).
    I luoghi non sono ancora entità: si allegheranno con la loro colonna."""
    __tablename__ = "missione_allegato"
    __table_args__ = (
        CheckConstraint("(portatore_id IS NOT NULL) + (voce_id IS NOT NULL) = 1", name="entita"),
        UniqueConstraint("missione_id", "portatore_id"), UniqueConstraint("missione_id", "voce_id"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    missione_id: Mapped[int] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), index=True)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                     nullable=True, default=None)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    nota: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


class MissionePartecipazione(Base):
    """**Una partecipazione** (D244): un titolare che ha preso la missione, con i suoi obiettivi, i suoi finali, il suo
    tempo. Il titolare è esattamente uno fra un PG e un'organizzazione (`regno_id`: un regno, un party, un'associazione,
    un casato, D329–D332, revisione 0070; prima il gruppo aveva la sua colonna). `stato`: aperta o chiusa; chiusa = con il finale raggiunto (`missione_finale.raggiunto_at`).
    `incassano` (D251, solo per un gruppo): se il party è cambiato, i membri all'apertura o quelli alla chiusura.
    Il tempo (D261): `aperta_ora` e `chiusa_ora` = l'ora dell'orologio della campagna all'apertura e alla chiusura;
    il tempo impiegato è la differenza (D252).
    `resoconto` (D252) = ciò che il programma registra alla chiusura per la valutazione: obiettivi fatti, segreti
    rivelati, finali scaduti, tempo impiegato, chi incassa, che cosa è stato consegnato (D262).
    **La storia (D263, revisione 0061)**: eliminati la missione, il PG o il gruppo, una partecipazione **chiusa** resta
    (le colonne diventano vuote) e si legge con i nomi di allora (`missione_titolo`, `titolare_nome`); una aperta se ne
    va con loro (app/missioni.py la toglie prima, e i vincoli non ammettono una partecipazione aperta senza missione o
    senza titolare). `successiva` (D259): per una chiusa il cui finale apre una missione successiva, la scelta del
    Master: vuota = da decidere (è un avviso), `aperta`, `scartata`."""
    __tablename__ = "missione_partecipazione"
    __table_args__ = (
        CheckConstraint("(pg_id IS NOT NULL) + (regno_id IS NOT NULL) = 1 OR "
                        "(stato = 'chiusa' AND pg_id IS NULL AND regno_id IS NULL)",
                        name="titolare"),
        CheckConstraint("missione_id IS NOT NULL OR stato = 'chiusa'", name="missione"),
        CheckConstraint(_in("stato", _STATI_PARTECIPAZIONE), name="stato"),
        CheckConstraint("incassano IS NULL OR " + _in("incassano", _MOMENTI_MISSIONE), name="incassano"),
        CheckConstraint("successiva IS NULL OR " + _in("successiva", _SUCCESSIVA_MISSIONE), name="successiva"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    pg_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="SET NULL"), nullable=True,
                                              default=None, index=True)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    stato: Mapped[str] = mapped_column(String(10), nullable=False, default="aperta", server_default="aperta", index=True)
    incassano: Mapped[str | None] = mapped_column(String(10), nullable=True, default=None)
    aperta_at: Mapped[str] = istante()
    chiusa_at: Mapped[str | None] = istante_o_nulla()
    aperta_ora: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    chiusa_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    missione_titolo: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    titolare_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    successiva: Mapped[str | None] = mapped_column(String(10), nullable=True, default=None)
    resoconto: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)


class MissioneMembro(Base):
    """L'istantanea dei membri del titolare (D251), all'apertura e alla chiusura: un PG, un PNG o un esemplare, per
    id, con il nome di allora. Serve a sapere chi incassa se il party è cambiato. Eliminato il portatore la riga resta
    con il nome (D263: la storia di una partecipazione chiusa), senza id."""
    __tablename__ = "missione_membro"
    __table_args__ = (
        CheckConstraint(_in("momento", _MOMENTI_MISSIONE), name="momento"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    partecipazione_id: Mapped[int] = mapped_column(ForeignKey("missione_partecipazione.id", ondelete="CASCADE"),
                                                   index=True)
    momento: Mapped[str] = mapped_column(String(10), nullable=False)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                     nullable=True, default=None)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")


class MissioneObiettivo(Base):
    """**Un obiettivo** (D245): di una missione (il modello, copiato in ogni partecipazione che si apre) o di una
    partecipazione (copiato, o aggiunto in corso d'opera). Un conteggio facoltativo (`conteggio` di
    `conteggio_totale`); `segreto` = nato nascosto ai titolari, `rivelato_at` = quando il Master l'ha rivelato;
    `spuntato_at` = quando il Master l'ha spuntato."""
    __tablename__ = "missione_obiettivo"
    __table_args__ = (
        CheckConstraint(_UN_PROPRIETARIO, name="proprietario"),
        CheckConstraint("conteggio_totale IS NULL OR conteggio_totale >= 1", name="conteggio_totale"),
        CheckConstraint("conteggio >= 0", name="conteggio"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="CASCADE"), nullable=True, default=None, index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    testo: Mapped[str] = mapped_column(String(300), nullable=False)
    conteggio_totale: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    conteggio: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    segreto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    rivelato_at: Mapped[str | None] = istante_o_nulla()
    spuntato_at: Mapped[str | None] = istante_o_nulla()
    # D387 (revisione 0091): l'ora di gioco della spunta; None = non spuntato, o spuntato prima della 0091
    spuntato_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    creato_at: Mapped[str] = istante()


class MissioneFinale(Base):
    """**Un finale** (D247): di una missione (modello) o di una partecipazione. Le sue condizioni sono obiettivi da
    spuntare (`missione_condizione`); il **committente** (D246) è un PG, un PNG, il Mondo (`committente_mondo`) o
    nessuno, con il nome di allora (`committente_nome`, per l'avviso se non c'è più: D249); le ricompense probabili
    sono righe di `missione_ricompensa`. `fallimento` = è il finale del fallimento (D247): non conta per il limite
    delle chiusure. Segreto e rivelato come un obiettivo.
    Il tempo (D248, D261): `scadenza_s` = la scadenza in secondi di gioco (vuota = nessuna); in una partecipazione
    `scade_a` = l'ora dell'orologio della campagna a cui scade (all'apertura: l'ora di allora più `scadenza_s`).
    Quando l'orologio la raggiunge il finale è scaduto (`scaduto_at`): si chiude solo lui. `scadenza_vista` = il
    Master ha visto l'avviso. `raggiunto_at` = la partecipazione si è chiusa con questo finale. `apre_missione_id` =
    la missione successiva (missioni a catena)."""
    __tablename__ = "missione_finale"
    __table_args__ = (
        CheckConstraint(_UN_PROPRIETARIO, name="proprietario"),
        CheckConstraint("(committente_portatore_id IS NOT NULL) + committente_mondo <= 1", name="committente"),
        CheckConstraint("scadenza_s IS NULL OR scadenza_s >= 1", name="scadenza_s"),
        CheckConstraint("exp_pct IS NULL OR exp_pct >= 0", name="exp_pct"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="CASCADE"), nullable=True, default=None, index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    titolo: Mapped[str] = mapped_column(String(120), nullable=False)
    descrizione: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    fallimento: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    committente_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                                 nullable=True, default=None, index=True)
    committente_pg_id = attore("committente_pg_id", "pg", "committente_portatore_id")
    committente_npc_id = attore("committente_npc_id", "npc", "committente_portatore_id")
    committente_creatura_id = attore("committente_creatura_id", "creatura", "committente_portatore_id")
    committente_mondo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    committente_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    segreto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    rivelato_at: Mapped[str | None] = istante_o_nulla()
    scadenza_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    scade_a: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    scaduto_at: Mapped[str | None] = istante_o_nulla()
    scadenza_vista: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    raggiunto_at: Mapped[str | None] = istante_o_nulla()
    apre_missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="SET NULL"), nullable=True,
                                                         default=None, index=True)
    # D509 (revisione 0123): l'EXP che il finale dà, intera, a ogni PG che incassa, in % di un livello (15 = 15 punti
    # della barra); vuota = nessuna. Alla chiusura arriva da sola, con il level up (`ricompense.dai_exp`)
    exp_pct: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class MissioneCondizione(Base):
    """Una condizione di conclusione di un finale (D247): un obiettivo dello stesso proprietario da spuntare."""
    __tablename__ = "missione_condizione"
    __table_args__ = (UniqueConstraint("finale_id", "obiettivo_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    finale_id: Mapped[int] = mapped_column(ForeignKey("missione_finale.id", ondelete="CASCADE"), index=True)
    obiettivo_id: Mapped[int] = mapped_column(ForeignKey("missione_obiettivo.id", ondelete="CASCADE"), index=True)


class MissioneRicompensa(ConRarita, Base):
    """Una ricompensa (D251, D252): **probabile** se è di un finale (un indizio: rarità e che cosa), **vera** se è di
    una partecipazione chiusa (quella che il Master ha scelto alla chiusura). Un testo libero e/o una voce del
    catalogo per id (che cosa è lo dice la voce); `per_ciascuno` = ognuno di chi incassa la riceve, altrimenti una
    sola (al capogruppo di un gruppo). `durata_s` (D272, revisione 0063): per uno status, quanto dura la ricompensa;
    vuota = la durata suggerita dallo status del catalogo."""
    __tablename__ = "missione_ricompensa"
    __table_args__ = (
        CheckConstraint("(finale_id IS NULL) <> (partecipazione_id IS NULL)", name="proprietario"),
        CheckConstraint("testo <> '' OR voce_id IS NOT NULL", name="che_cosa"),
        CheckConstraint("quantita IS NULL OR quantita >= 1", name="quantita"),
        CheckConstraint("durata_s IS NULL OR durata_s >= 1", name="durata_s"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    finale_id: Mapped[int | None] = mapped_column(ForeignKey("missione_finale.id", ondelete="CASCADE"), nullable=True,
                                                  default=None, index=True)
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="CASCADE"), nullable=True, default=None, index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    testo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)  # D464
    quantita: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    per_ciascuno: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    durata_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)  # D272
    # D342 (revisione 0073): vero = alla chiusura la voce si **toglie** a chi incassa invece di darla (per uno status:
    # lui e i suoi derivati, come la Purificazione toglie una maledizione)
    toglie: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")


class MissioneOfferta(Base):
    """**Un'offerta di condivisione** (D267, D274, revisioni 0061 e 0063): il giocatore di `da_pg_id`, che ha accesso
    alla partecipazione aperta `partecipazione_id` (titolare, membro del gruppo titolare, o committente di un suo
    finale), la offre al PG di un altro giocatore (`a_pg_id`) o a un'organizzazione (`a_regno_id`: un gruppo, D274, la
    partecipazione nata è sua; un regno, D310, revisione 0068: chi siede in un suo seggio estende il mandato al regno;
    D332, revisione 0070: una colonna sola per ogni tipo): esattamente uno. Domani un PNG immortale avrà la sua colonna nello stesso vincolo (contratto,
    D271). `con_progresso` (D274): la partecipazione nata parte dagli obiettivi di quella
    condivisa com'erano all'accettazione (poi ognuna va per conto suo); falso = da capo. Il destinatario la accetta
    (nasce la partecipazione, `nata_id`) o la rifiuta; chi la offre la ritira. È una proposta fra giocatori: non passa
    dal Master (le richieste di decisione sono il canale verso chi decide)."""
    __tablename__ = "missione_offerta"
    __table_args__ = (
        CheckConstraint(_in("stato", _STATI_OFFERTA), name="stato"),
        CheckConstraint("a_pg_id IS NULL OR da_pg_id <> a_pg_id", name="altro_pg"),
        CheckConstraint("(a_pg_id IS NOT NULL) + (a_regno_id IS NOT NULL) = 1", name="destinatario"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    partecipazione_id: Mapped[int] = mapped_column(ForeignKey("missione_partecipazione.id", ondelete="CASCADE"),
                                                   index=True)
    da_pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    a_pg_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=True,
                                                default=None, index=True)
    a_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                   default=None, index=True)
    con_progresso: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    stato: Mapped[str] = mapped_column(String(10), nullable=False, default="aperta", server_default="aperta")
    creata_at: Mapped[str] = istante()
    decisa_at: Mapped[str | None] = istante_o_nulla()
    nata_id: Mapped[int | None] = mapped_column(ForeignKey("missione_partecipazione.id", ondelete="SET NULL"),
                                                nullable=True, default=None, index=True)


class MissioneOffertaPng(Base):
    """**Una missione offerta a un PG da parte di un PNG** (D509, revisione 0123): uno stato della missione, «offerta
    a». Il Master la offre al PG `a_pg_id` a nome del PNG `da_npc_id` (con il nome di allora, `da_nome`), con una nota.
    Il giocatore la vede fra le «Offerte» con chi la offre: «Accetta» la prende come «Me la prendo» (D280, con i suoi
    limiti: nasce `partecipazione_id`), «Rifiuta» la toglie dalle sue Offerte e il Master vede il rifiuto; il Master
    la ritira o la offre di nuovo (una riga nuova: le vecchie restano come storia). Finché è aperta il PG conosce la
    missione. Non è l'offerta a due lati di D500 (`offerta`) né la condivisione fra giocatori (`missione_offerta`).
    `ora` = l'ora del mondo dell'offerta. Solo app/missioni.py la scrive."""
    __tablename__ = "missione_offerta_png"
    __table_args__ = (
        CheckConstraint(_in("stato", _STATI_OFFERTA), name="stato"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    missione_id: Mapped[int] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), index=True)
    a_pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    da_npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    da_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    nota: Mapped[str] = mapped_column(String(300), nullable=False, default="", server_default="")
    stato: Mapped[str] = mapped_column(String(10), nullable=False, default="aperta", server_default="aperta")
    creata_at: Mapped[str] = istante()
    ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    decisa_at: Mapped[str | None] = istante_o_nulla()
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="SET NULL"), nullable=True, default=None)
    # D527 (revisione 0131): la missione com'era per il giocatore quando l'ha rifiutata (la forma di
    # `missioni.per_giocatore`); vuota se non è rifiutata o lo è da prima
    istantanea: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)


class MissioneReport(Quando, Base):
    """**Un report al committente** (D279, revisione 0065): il giocatore di `da_pg_id`, che tiene la partecipazione,
    riferisce al PG committente `a_pg_id` di un suo finale come sta andando. Il committente non vede le spunte dal
    vivo: vede ciò che gli è stato riferito. `obiettivi` = la fotografia, a quel momento, degli obiettivi che chi
    manda conosce: [{id, testo, spuntato, conteggio, conteggio_totale, segreto}]; `nota` = ciò che scrive. Tolta la partecipazione o il committente, il
    report se ne va; tolto chi l'ha mandato resta con il suo nome (`da_nome`). Solo app/missioni.py la scrive."""
    __tablename__ = "missione_report"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    partecipazione_id: Mapped[int] = mapped_column(ForeignKey("missione_partecipazione.id", ondelete="CASCADE"),
                                                   index=True)
    da_pg_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    da_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    a_pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    obiettivi: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    nota: Mapped[str] = mapped_column(String(2000), nullable=False, default="", server_default="")


# ---------- I regni (D289–D308, revisione 0067; scelte tecniche 4000–4099) ----------
# Solo app/regni.py legge e scrive queste tabelle.

_VERSI_MERCATO = ("produce", "cerca")  # D299
MODI_EXP = ("intera", "divisa")  # D408, D711: `rules.EXP_MODES`
ACCESSI_REGNO = ("aperto", "consigliato", "chiuso", "nascosto")  # D489: l'accesso alla creazione
_TIPI_MODIFICATORE_MISURA = ("somma", "aumenta")  # come `modificatore.tipo`, senza «imposta»
# La storia dei regni (D296, D301): un possedimento passa di mano, qualcuno siede in un seggio, il Master registra un
# innesco scattato (il dovuto di un vassallo, una ricorrenza). Gli spostamenti hanno la loro tabella (la mappa, D295)
_GENERI_EVENTO_REGNO = ("passaggio", "insediamento", "registrazione")


class Regno(Base):
    """**Un regno** (D289): una voce del catalogo (nome, descrizione; archiviata, non cancellata, D304) composta di
    pezzi per id: la forma di governo (una voce `forma_governo`, i cui modificatori agiscono sul regno, D290), la
    moneta (un oggetto) e il baratto (D311: `baratto` vero è una scelta del regno; nessuna moneta e nessun baratto =
    moneta non definita, che vale la corona di Valeria). Popoli, culti (`regno_culto`, D314: il maggioritario emerge
    dalla quota più alta), mercato, cambi, relazioni, seggi e possedimenti stanno nelle loro tabelle. `opportunita` (D291) = il testo che il giocatore legge alla creazione.
    `chiave` = la chiave stabile con cui il motore dei PNG indica il regno (D289; i preset lo indicano per id,
    `preset_ambito.regno_id`, D515), come `dio.chiave` per le bozze della Forgia.

    **D329–D332 (revisione 0070): la tabella è l'organizzazione.** Regni, party, associazioni e casati sono la stessa
    entità con un **tipo** (`tipo_id`, una voce `tipo_organizzazione` con i suoi flag: app/organizzazioni.py); il nome
    della tabella resta quello di sempre perché ogni pezzo la indica già (`regno_id` in possedimenti, seggi, relazioni,
    inneschi, storia, missioni). Ciò che un tipo non ha è un pezzo che manca (un party senza moneta né seggi). I membri
    e i ranghi stanno in `appartenenza` e `rango`; `max_membri` ed `esclusiva` sono i limiti dell'organizzazione stessa
    (D331), oltre a quelli del suo tipo.

    **D489 (revisione 0113): l'accesso alla creazione e la carta.** `accesso` dice se chi crea un PG può partire dal
    regno: `aperto` (il predefinito), `consigliato` (aperto e in evidenza), `chiuso` (si vede con il `motivo` scritto
    dal Master, non si sceglie), `nascosto` (un posto «????» senza nome né carta, non si sceglie). Il vocabolario è
    `ACCESSI_REGNO` (vincolo `ck_regno_accesso`). `exp_modo` (D711, revisione 0174) è l'impostazione di un party: l'EXP di una
    caccia è `divisa` fra chi partecipa (il predefinito) o `intera` a ognuno (`rules.EXP_MODES`). La carta è il gemello
    dell'aspetto delle classi (D486): `stile` (due o tre parole), `atmosfera`, `adatto_a`, `colore` (#rrggbb),
    `icona` (lo stesso vocabolario delle classi); vuoti = non ancora scritti."""
    __tablename__ = "regno"
    __table_args__ = (CheckConstraint(_in("accesso", ACCESSI_REGNO), name="accesso"),
                      CheckConstraint(_in("exp_modo", MODI_EXP), name="exp_modo"))
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    tipo_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), nullable=False, index=True)
    max_membri: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    esclusiva: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    chiave: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None, unique=True)
    opportunita: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    forma_governo_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    moneta_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None,
                                                  index=True)
    baratto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    accesso: Mapped[str] = mapped_column(String(12), nullable=False, default="aperto", server_default="aperto")  # D489
    motivo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    stile: Mapped[str] = mapped_column(String(40), nullable=False, default="", server_default="")
    atmosfera: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    adatto_a: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")
    colore: Mapped[str] = mapped_column(String(7), nullable=False, default="", server_default="")
    icona: Mapped[str] = mapped_column(String(20), nullable=False, default="", server_default="")
    exp_modo: Mapped[str] = mapped_column(String(8), nullable=False, default="divisa", server_default="divisa")  # D711
    # D508 (revisione 0125): la sede (un possedimento) e il regno a cui l'organizzazione appartiene (al più uno), per
    # id e facoltativi
    sede_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL", use_alter=True),
                                                nullable=True, default=None, index=True)
    nel_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    voce: Mapped[Voce] = relationship(lazy="joined", foreign_keys=[voce_id])


class AvvisoCombinazione(Base):
    """**Un avviso per una combinazione poco adatta** (D490, revisione 0113; D526, revisione 0134): il Master lega una o
    due voci qualsiasi del catalogo (una classe e un regno, per esempio) a un testo che chi crea un PG legge prima di
    confermare. Un avviso non vieta. Eliminata una delle voci, l'avviso sparisce con lei (CASCADE: un avviso che
    valesse per più scelte direbbe una cosa che il Master non ha scritto). Solo app/avvisi_combinazione.py la legge
    e la scrive."""
    __tablename__ = "avviso_combinazione"
    __table_args__ = (CheckConstraint("altra_id IS NULL OR altra_id <> voce_id", name="combinazione"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"), index=True)
    altra_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    testo: Mapped[str] = mapped_column(Text, nullable=False)


class RegnoPopolo(Base):
    """Un popolo di un regno (D289): una razza del catalogo e la sua quota su cento abitanti."""
    __tablename__ = "regno_popolo"
    __table_args__ = (UniqueConstraint("regno_id", "razza_id"),
                      CheckConstraint("quota >= 1 AND quota <= 100", name="quota"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    razza_id: Mapped[int] = mapped_column(ForeignKey("razza.voce_id"), index=True)
    quota: Mapped[int] = mapped_column(Integer, nullable=False)


class RegnoCulto(Base):
    """Un culto di un regno (D314, revisione 0068): un dio del catalogo e la sua quota su cento abitanti, come i popoli.
    Il culto maggioritario è quello con la quota più alta (emerge: nessuna colonna lo dice)."""
    __tablename__ = "regno_culto"
    __table_args__ = (UniqueConstraint("regno_id", "dio_id"),
                      CheckConstraint("quota >= 1 AND quota <= 100", name="quota"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    dio_id: Mapped[int] = mapped_column(ForeignKey("dio.voce_id", ondelete="CASCADE"), index=True)
    quota: Mapped[int] = mapped_column(Integer, nullable=False)


class RegnoMercato(Base):
    """Che cosa un regno produce o cerca (D299): un oggetto o una categoria di oggetti del catalogo, esattamente uno."""
    __tablename__ = "regno_mercato"
    __table_args__ = (UniqueConstraint("regno_id", "verso", "oggetto_id"),
                      UniqueConstraint("regno_id", "verso", "categoria_id"),
                      CheckConstraint(_in("verso", _VERSI_MERCATO), name="verso"),
                      CheckConstraint("(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1", name="voce"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    verso: Mapped[str] = mapped_column(String(10), nullable=False)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None)
    categoria_id: Mapped[int | None] = mapped_column(ForeignKey("categoria_oggetto.voce_id"), nullable=True,
                                                     default=None)
    nota: Mapped[str] = mapped_column(String(300), nullable=False, default="", server_default="")


class PossedimentoMercato(Base):
    """Che cosa un singolo luogo produce o cerca (D724, revisione 0183), come `regno_mercato`: in un verso, le righe di un luogo
    valgono al posto di quelle del suo regno."""
    __tablename__ = "possedimento_mercato"
    __table_args__ = (UniqueConstraint("possedimento_id", "verso", "oggetto_id"),
                      UniqueConstraint("possedimento_id", "verso", "categoria_id"),
                      CheckConstraint(_in("verso", _VERSI_MERCATO), name="verso"),
                      CheckConstraint("(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1", name="voce"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    possedimento_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), index=True)
    verso: Mapped[str] = mapped_column(String(10), nullable=False)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None)
    categoria_id: Mapped[int | None] = mapped_column(ForeignKey("categoria_oggetto.voce_id"), nullable=True, default=None)
    nota: Mapped[str] = mapped_column(String(300), nullable=False, default="", server_default="")


class RegnoCambio(Base):
    """Un cambio fra monete che un regno pratica (D299): una `moneta_id` vale `tasso` di `in_moneta_id` (il solare 1:1
    con la corona). Le monete sono oggetti del catalogo (D161)."""
    __tablename__ = "regno_cambio"
    __table_args__ = (UniqueConstraint("regno_id", "moneta_id", "in_moneta_id"),
                      CheckConstraint("tasso > 0", name="tasso"),
                      CheckConstraint("moneta_id <> in_moneta_id", name="monete"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    moneta_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"))
    in_moneta_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"))
    tasso: Mapped[float] = mapped_column(Float, nullable=False)


class RegnoRelazione(Base):
    """**Una relazione fra due regni** (D296): un tipo del catalogo (`tipo_relazione`: alleanza, guerra…), un inizio e,
    quando finisce, una fine sull'orologio della campagna. Le finite sono la storia: la stessa riga, separata nel tempo.
    `pubblica` (D308): i giocatori la vedono. `vista`: il Master ha visto l'inizio (o la fine): finché no è un avviso
    (D302, l'innesco a evento)."""
    __tablename__ = "regno_relazione"
    __table_args__ = (CheckConstraint("regno_id <> altro_id", name="due_regni"),
                      CheckConstraint("all_ora IS NULL OR all_ora >= dall_ora", name="fine"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    altro_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    tipo_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    dall_ora: Mapped[int] = mapped_column(Integer, nullable=False)
    all_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    pubblica: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    vista: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    nota: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")


class MisuraModificatore(Base):
    """**Ciò che un pezzo fa alle statistiche di un dominio** (D290, D292): la fonte (una voce: oggi la forma di
    governo) somma o aumenta in percentuale una misura del catalogo (`misura`: abitanti, produzione, ricchezza…)."""
    __tablename__ = "misura_modificatore"
    __table_args__ = (UniqueConstraint("fonte_id", "misura_id", "tipo"),
                      CheckConstraint(_in("tipo", _TIPI_MODIFICATORE_MISURA), name="tipo"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fonte_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    misura_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    valore: Mapped[float] = mapped_column(Float, nullable=False)


class TipoPossedimento(Base):
    """**Un tipo di possedimento** (D295): una voce del catalogo (città, castello, nave, provincia…). Un tipo può
    **emergere** da un altro (D294): chi tiene `emerge_soglia` possedimenti del tipo `emerge_da_id` ne ha uno (5 città
    fanno una provincia). La soglia è un dato, non una regola del codice. `portata` (la mappa, STUDIO_MAPPA): quanto
    territorio un possedimento di questo tipo si prende attorno, nelle unità del piano; il possedimento può avere la sua."""
    __tablename__ = "tipo_possedimento"
    __table_args__ = (CheckConstraint("(emerge_da_id IS NULL) = (emerge_soglia IS NULL)", name="emerge"),
                      CheckConstraint("emerge_soglia IS NULL OR emerge_soglia >= 1", name="emerge_soglia"),
                      CheckConstraint("portata IS NULL OR portata >= 0", name="portata"))
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    emerge_da_id: Mapped[int | None] = mapped_column(ForeignKey("tipo_possedimento.voce_id"), nullable=True,
                                                     default=None)
    emerge_soglia: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    portata: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    voce: Mapped[Voce] = relationship(lazy="joined")


class Possedimento(Base):
    """**Un possedimento** (D293, D295, D307): la stessa entità per tutti. Un tipo, i suoi numeri
    (`possedimento_misura`), un contenitore (un altro possedimento: il quartiere nella città, Valheim nella regione dei
    Liberi Confini), **un titolare** fra un PG, un PNG e un regno (al più uno; nessuno = terra di nessuno, conquistabile,
    D304; gilde e gruppi avranno la loro colonna nello stesso vincolo), un **amministratore** facoltativo (un PG, un PNG
    o un seggio). La posizione, con la sua storia, è in `possedimento_posizione`; `portata` (vuota = quella del tipo).
    `capitale`: è la capitale del suo titolare."""
    __tablename__ = "possedimento"
    __table_args__ = (
        CheckConstraint("(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) <= 1", name="titolare"),
        CheckConstraint("(amm_portatore_id IS NOT NULL) + (amm_seggio_id IS NOT NULL) <= 1", name="amministratore"),
        CheckConstraint("contenitore_id IS NULL OR contenitore_id <> id", name="contenitore"),
        CheckConstraint("portata IS NULL OR portata >= 0", name="portata"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    descrizione: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    tipo_id: Mapped[int] = mapped_column(ForeignKey("tipo_possedimento.voce_id"), index=True)
    contenitore_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"),
                                                       nullable=True, default=None, index=True)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                     nullable=True, default=None, index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    amm_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                         nullable=True, default=None)
    amm_pg_id = attore("amm_pg_id", "pg", "amm_portatore_id")
    amm_npc_id = attore("amm_npc_id", "npc", "amm_portatore_id")
    amm_creatura_id = attore("amm_creatura_id", "creatura", "amm_portatore_id")
    amm_seggio_id: Mapped[int | None] = mapped_column(ForeignKey("seggio.id", ondelete="SET NULL"), nullable=True,
                                                      default=None)
    capitale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    # D527 (revisione 0131): un PG che nasce può partire da qui (lo dice il Master)
    partenza: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    portata: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    creato_at: Mapped[str] = istante()


class PossedimentoMisura(Base):
    """Un numero di un possedimento (D295): una misura del catalogo e il suo valore."""
    __tablename__ = "possedimento_misura"
    possedimento_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), primary_key=True)
    misura_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)


class PossedimentoPosizione(Base):
    """**Dove sta un possedimento, e da quando** (D295, la mappa emergente): un piano del catalogo (il continente
    occidentale, Abyssos sotto il mare, il cielo di Traysimos…), x e y, dall'ora `da_ora` all'ora `a_ora` dell'orologio
    (vuota = adesso). Una riga per ogni spostamento (un'orda, una nave): la stessa tabella è la posizione di adesso e la
    sua storia. Nessun confine si calcola in questo passo."""
    __tablename__ = "possedimento_posizione"
    __table_args__ = (CheckConstraint("a_ora IS NULL OR a_ora >= da_ora", name="fine"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    possedimento_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), index=True)
    piano_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    x: Mapped[float] = mapped_column(Float, nullable=False)
    y: Mapped[float] = mapped_column(Float, nullable=False)
    da_ora: Mapped[int] = mapped_column(Integer, nullable=False)
    a_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class TerrenoCaccia(Base):
    """**Un terreno di caccia** (D707, revisione 0172): il punto da cui nascono i mostri che infestano una zona. Non è un
    luogo d'interesse: ha una posizione sua, che può essere la stessa casella di una miniera o di un villaggio. Che cosa
    ci nasce sta in `TerrenoSpecie`. Chi lo conosce lo dice la visione. Solo app/terreni.py lo scrive."""
    __tablename__ = "terreno_caccia"
    __table_args__ = (CheckConstraint("(piano_id IS NULL) = (x IS NULL) AND (x IS NULL) = (y IS NULL)", name="posizione"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    descrizione: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    piano_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    x: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    y: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    creato_at: Mapped[str] = istante()
    specie: Mapped[list["TerrenoSpecie"]] = relationship(order_by="TerrenoSpecie.creatura_id",
                                                         cascade="all, delete-orphan", passive_deletes=True)

    def riga(self, specie_id: int) -> "TerrenoSpecie | None":
        """Come ci nasce quella specie; None se non ci nasce."""
        return next((s for s in self.specie if s.creatura_id == specie_id), None)


class TerrenoSpecie(Base):
    """Che cosa nasce in un terreno di caccia (D707, revisione 0172): una specie, fra che livelli, e ogni quanto se ne
    trova un esemplare, in secondi di gioco."""
    __tablename__ = "terreno_specie"
    __table_args__ = (CheckConstraint("livello_da >= 1 AND livello_a >= livello_da", name="livelli"),
                      CheckConstraint("ogni_s >= 1", name="ogni_s"))
    terreno_id: Mapped[int] = mapped_column(ForeignKey("terreno_caccia.id", ondelete="CASCADE"), primary_key=True)
    creatura_id: Mapped[int] = mapped_column(ForeignKey("creatura.voce_id"), primary_key=True, index=True)
    livello_da: Mapped[int] = mapped_column(Integer, nullable=False)
    livello_a: Mapped[int] = mapped_column(Integer, nullable=False)
    ogni_s: Mapped[int] = mapped_column(Integer, nullable=False)
    branco: Mapped[list["TerrenoBranco"]] = relationship(
        order_by="TerrenoBranco.con_id", cascade="all, delete-orphan", passive_deletes=True,
        primaryjoin="and_(TerrenoSpecie.terreno_id == TerrenoBranco.terreno_id, TerrenoSpecie.creatura_id == TerrenoBranco.creatura_id)",
        foreign_keys="[TerrenoBranco.terreno_id, TerrenoBranco.creatura_id]")


class TerrenoBranco(Base):
    """**Con chi si presenta una specie di un terreno di caccia** (D710, revisione 0174): da `da` ad `a` esemplari di
    `con_id`, un'altra specie che nasce lì, o altri della stessa. Una specie senza righe si presenta da sola. Solo
    app/terreni.py la legge e la scrive."""
    __tablename__ = "terreno_branco"
    __table_args__ = (
        ForeignKeyConstraint(["terreno_id", "creatura_id"], ["terreno_specie.terreno_id", "terreno_specie.creatura_id"],
                             name="fk_terreno_branco_terreno_id_terreno_specie", ondelete="CASCADE"),
        ForeignKeyConstraint(["terreno_id", "con_id"], ["terreno_specie.terreno_id", "terreno_specie.creatura_id"],
                             name="fk_terreno_branco_con_id_terreno_specie", ondelete="CASCADE"),
        CheckConstraint("da >= 0 AND a >= 1 AND a >= da", name="quanti"))
    terreno_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    creatura_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    con_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    da: Mapped[int] = mapped_column(Integer, nullable=False)
    a: Mapped[int] = mapped_column(Integer, nullable=False)


class TerrenoVinte(Base):
    """Quante prede di una specie un PG ha vinto in un terreno da quando gliene è apparsa una migliore (D706, D707;
    revisione 0172): più sono, più è probabile che ne appaia un'altra. Solo app/terreni.py la scrive."""
    __tablename__ = "terreno_vinte"
    __table_args__ = (CheckConstraint("quante >= 0", name="quante"),)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), primary_key=True)
    terreno_id: Mapped[int] = mapped_column(ForeignKey("terreno_caccia.id", ondelete="CASCADE"), primary_key=True,
                                            index=True)
    creatura_id: Mapped[int] = mapped_column(ForeignKey("creatura.voce_id"), primary_key=True, index=True)
    quante: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class MezzoViaggio(Base):
    """**Un mezzo di viaggio** (D510; revisione 0124): a piedi, a cavallo, in nave… Un dato del mondo scritto dal
    Master; le distanze lo indicano per id. Nessuna velocità: le regole non ne hanno."""
    __tablename__ = "mezzo_viaggio"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)


class Distanza(Base):
    """**Una distanza fra due possedimenti** (D510; revisione 0124), facoltativa: da `da_id` ad `a_id` con il mezzo
    `mezzo_id` servono `ore` ore. Una riga sola vale anche al ritorno, finché il Master non scrive la riga del ritorno
    (app/viaggi.py). Un dato da leggere e da proporre; lo legge anche il mercato, quando c'è (D608). La mappa futura
    potrà incapsularlo."""
    __tablename__ = "distanza"
    __table_args__ = (UniqueConstraint("da_id", "a_id", "mezzo_id"),
                      CheckConstraint("da_id <> a_id", name="luoghi"),
                      CheckConstraint("ore > 0", name="ore"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    da_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), index=True)
    a_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), index=True)
    mezzo_id: Mapped[int] = mapped_column(ForeignKey("mezzo_viaggio.id", ondelete="CASCADE"), index=True)
    ore: Mapped[float] = mapped_column(Float, nullable=False)
    nota: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


class Vassallaggio(Base):
    """**Un vassallaggio** (D293, D306): il vassallo (un PG, un PNG o un regno) e il suo signore (uno dei tre), con
    l'inizio e, quando si rompe, la fine sull'orologio. Il contratto (che cosa deve dare, quanto, ogni quanto) sono i
    suoi inneschi a ricorrenza (`innesco.vassallaggio_id`, D358)."""
    __tablename__ = "vassallaggio"
    __table_args__ = (
        CheckConstraint("(vassallo_portatore_id IS NOT NULL) + (vassallo_regno_id IS NOT NULL) = 1", name="vassallo"),
        CheckConstraint("(signore_portatore_id IS NOT NULL) + (signore_regno_id IS NOT NULL) = 1", name="signore"),
        CheckConstraint("all_ora IS NULL OR all_ora >= dall_ora", name="fine"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vassallo_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                              nullable=True, default=None, index=True)
    vassallo_pg_id = attore("vassallo_pg_id", "pg", "vassallo_portatore_id")
    vassallo_npc_id = attore("vassallo_npc_id", "npc", "vassallo_portatore_id")
    vassallo_creatura_id = attore("vassallo_creatura_id", "creatura", "vassallo_portatore_id")
    vassallo_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"),
                                                          nullable=True, default=None, index=True)
    signore_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                             nullable=True, default=None, index=True)
    signore_pg_id = attore("signore_pg_id", "pg", "signore_portatore_id")
    signore_npc_id = attore("signore_npc_id", "npc", "signore_portatore_id")
    signore_creatura_id = attore("signore_creatura_id", "creatura", "signore_portatore_id")
    signore_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"),
                                                         nullable=True, default=None, index=True)
    dall_ora: Mapped[int] = mapped_column(Integer, nullable=False)
    all_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    nota: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")


class Seggio(Base):
    """**Un seggio del governo di un regno** (D297, D300): chi siede (un PG o un PNG, o nessuno), il **titolo** che
    sedervi dà (l'autorità sul regno, e da lì le facoltà), il **mandato** in secondi di gioco (vuoto = a vita), la
    **legge di successione** (una voce `legge_successione`), l'ora in cui chi siede è stato insediato."""
    __tablename__ = "seggio"
    __table_args__ = (CheckConstraint("mandato_s IS NULL OR mandato_s > 0", name="mandato_s"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    descrizione: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    titolo_id: Mapped[int | None] = mapped_column(ForeignKey("titolo.voce_id"), nullable=True, default=None,
                                                  index=True)
    legge_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    mandato_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                     nullable=True, default=None, index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    insediato_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    # D322 (revisione 0069): le **facoltà** del seggio, un dato suo: i codici di `regni.FACOLTA` (oggi
    # `estende_missioni`, D274: estendere una missione al regno). Un re sì, un funzionario forse no: lo dice il seggio
    facolta: Mapped[list] = mapped_column(JSON, nullable=False, default=list, server_default="[]")


class SeggioElettore(Base):
    """**Chi sceglie chi siede** in un seggio (D300): un altro seggio (chi vi siede) oppure i membri di
    un'organizzazione (`elettore_regno_id`: la torre di Valheim che elegge il suo arcialchimista, un party, una gilda;
    D332, revisione 0070)."""
    __tablename__ = "seggio_elettore"
    __table_args__ = (UniqueConstraint("seggio_id", "elettore_seggio_id"),
                      UniqueConstraint("seggio_id", "elettore_regno_id"),
                      CheckConstraint("(elettore_seggio_id IS NOT NULL) + (elettore_regno_id IS NOT NULL) = 1",
                                      name="elettore"),
                      CheckConstraint("elettore_seggio_id IS NULL OR elettore_seggio_id <> seggio_id",
                                      name="non_se_stesso"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seggio_id: Mapped[int] = mapped_column(ForeignKey("seggio.id", ondelete="CASCADE"), index=True)
    elettore_seggio_id: Mapped[int | None] = mapped_column(ForeignKey("seggio.id", ondelete="CASCADE"), nullable=True,
                                                           default=None, index=True)
    elettore_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"),
                                                          nullable=True, default=None, index=True)


# ---------- L'organizzazione: membri, ranghi, requisiti (D329–D332, revisione 0070) ----------

_GENERI_REQUISITO = ("cittadinanza", "razza", "livello", "titolo", "classe")  # D331: ciò che il programma controlla


class Rango(Base):
    """**Un rango di un'organizzazione** (D330): un pezzo suo (Apprendista, Membro, Maestro, Capogruppo…), con
    `ordine` (più alto = più in su), il numero massimo di chi lo tiene (D331, vuoto = nessun limite) e, se è un seggio,
    `seggio_id` (D330: il Capo della gilda; dare il rango insedia nel seggio). `capo` (D251): chi lo tiene riceve le
    ricompense «una sola» e decide per l'organizzazione (D278); al più un rango così per organizzazione e tenuto da uno
    solo (lo garantisce il database: il vincolo unico ignora i vuoti, e il capo ha `max_membri` = 1)."""
    __tablename__ = "rango"
    __table_args__ = (UniqueConstraint("regno_id", "nome"), UniqueConstraint("regno_id", "capo"),
                      CheckConstraint("capo IS NULL OR capo = 1", name="capo"),
                      CheckConstraint("capo IS NULL OR max_membri = 1", name="capo_uno"),
                      CheckConstraint("max_membri IS NULL OR max_membri >= 1", name="max_membri"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(80), nullable=False)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    max_membri: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    capo: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=None)
    seggio_id: Mapped[int | None] = mapped_column(ForeignKey("seggio.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    # D508 (revisione 0125): un rango che guida l'organizzazione; possono essere più d'uno (il capo resta uno, D251)
    guida: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")


class Appartenenza(Base):
    """**Un portatore in un'organizzazione** (D330, D332): un PG, un PNG o l'esemplare di una creatura, con il suo
    rango (vuoto = membro senza rango). Si sta in più organizzazioni; in ognuna una volta sola. **L'esclusiva per tipo**
    (D331) la tiene anche il database: `esclusiva_tipo_id` è il tipo dell'organizzazione quando il tipo è esclusivo
    (vuoto altrimenti) e un portatore non ha due righe con lo stesso tipo esclusivo (app/organizzazioni.py lo scrive).
    Tolta l'organizzazione o il portatore, la riga se ne va con loro."""
    __tablename__ = "appartenenza"
    __table_args__ = (UniqueConstraint("regno_id", "portatore_id"), UniqueConstraint("portatore_id",
                                                                                     "esclusiva_tipo_id"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), index=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    rango_id: Mapped[int | None] = mapped_column(ForeignKey("rango.id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    esclusiva_tipo_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    entrato_at: Mapped[str] = istante()


class RequisitoIngresso(Base):
    """**Un requisito d'ingresso** (D331) di un'organizzazione (`regno_id`) o di tutte quelle di un tipo (`tipo_id`):
    esattamente uno dei due. `genere`: la cittadinanza (un regno), la razza, un titolo o una classe (la voce,
    `voce_id`), oppure il livello minimo (`livello`). Il Master può forzare l'ingresso."""
    __tablename__ = "requisito_ingresso"
    __table_args__ = (CheckConstraint("(regno_id IS NOT NULL) + (tipo_id IS NOT NULL) = 1", name="proprietario"),
                      CheckConstraint(_in("genere", _GENERI_REQUISITO), name="genere"),
                      CheckConstraint("(genere = 'livello') = (livello IS NOT NULL)", name="livello"),
                      CheckConstraint("(genere = 'livello') = (voce_id IS NULL)", name="voce"),
                      CheckConstraint("livello IS NULL OR livello >= 1", name="livello_min"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    tipo_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"), nullable=True,
                                                default=None, index=True)
    genere: Mapped[str] = mapped_column(String(20), nullable=False)
    voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"), nullable=True,
                                                default=None)
    livello: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


# ---------- La reputazione (D333–D336, revisione 0071) ----------
# Solo app/reputazione.py legge e scrive queste tabelle (app/missioni.py la chiama alla chiusura).

# `affinita` (D535, revisione 0135): non un bersaglio della reputazione di un PG, ma le parole dell'affinità di un PNG
_BERSAGLI_REPUTAZIONE = ("png", "dio", "organizzazione", "affinita")
_ORIGINI_REPUTAZIONE = ("master", "missione", "innesco", "conversione")
_UN_BERSAGLIO = "(npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1"


class ScalaReputazione(Base):
    """**La scala della reputazione** verso un tipo di bersaglio (D334): una voce del catalogo, con la `portata` (il
    valore sta fra −portata e +portata) e le fasce (`fascia_reputazione`). Per i PNG, per i dei, per le organizzazioni
    (`tipo_organizzazione_id` vuoto: tutte; pieno: quelle di quel tipo, i regni)."""
    __tablename__ = "scala_reputazione"
    __table_args__ = (UniqueConstraint("bersaglio", "tipo_organizzazione_id"),
                      CheckConstraint(_in("bersaglio", _BERSAGLI_REPUTAZIONE), name="bersaglio"),
                      CheckConstraint("tipo_organizzazione_id IS NULL OR bersaglio = 'organizzazione'", name="tipo"),
                      CheckConstraint("portata >= 1", name="portata"))
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    bersaglio: Mapped[str] = mapped_column(String(20), nullable=False)
    tipo_organizzazione_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id", ondelete="CASCADE"),
                                                               nullable=True, default=None, index=True)
    portata: Mapped[int] = mapped_column(Integer, nullable=False)


class FasciaReputazione(Base):
    """**Una fascia** di una scala (D334): il nome (Ostile, Neutrale, Amico, Venerato…) e il valore `da` cui comincia;
    vale fino alla fascia dopo. L'etichetta di una reputazione emerge dal valore."""
    __tablename__ = "fascia_reputazione"
    __table_args__ = (UniqueConstraint("scala_id", "nome"), UniqueConstraint("scala_id", "da"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scala_id: Mapped[int] = mapped_column(ForeignKey("scala_reputazione.voce_id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(40), nullable=False)
    da: Mapped[int] = mapped_column(Integer, nullable=False)


class Reputazione(Base):
    """**La reputazione di un PG verso un'entità** (D333): un PNG, un dio o un'organizzazione (un regno, una gilda, un
    party), esattamente uno; una riga per coppia. Il tipo non si scrive: viene dal bersaglio."""
    __tablename__ = "reputazione"
    __table_args__ = (CheckConstraint(_UN_BERSAGLIO, name="bersaglio"),
                      UniqueConstraint("portatore_id", "npc_id"), UniqueConstraint("portatore_id", "dio_id"),
                      UniqueConstraint("portatore_id", "regno_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), nullable=True, default=None,
                                               index=True)
    dio_id: Mapped[int | None] = mapped_column(ForeignKey("dio.voce_id", ondelete="CASCADE"), nullable=True,
                                               default=None, index=True)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    valore: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class ReputazioneEvento(Quando, Base):
    """**La storia della reputazione** (D335): un cambio, di quanto (`delta`), il valore dopo, il motivo e da dove
    (il Master, una missione, un innesco, la conversione della revisione 0071). Tolto il bersaglio resta con il nome di
    allora (`bersaglio_nome`)."""
    __tablename__ = "reputazione_evento"
    __table_args__ = (CheckConstraint(_in("origine", _ORIGINI_REPUTAZIONE), name="origine"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    pg_id = attore("pg_id", "pg")
    npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="SET NULL"), nullable=True,
                                               default=None, index=True)
    dio_id: Mapped[int | None] = mapped_column(ForeignKey("dio.voce_id", ondelete="SET NULL"), nullable=True,
                                               default=None, index=True)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    bersaglio_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    valore_dopo: Mapped[int] = mapped_column(Integer, nullable=False)
    motivo: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")
    origine: Mapped[str] = mapped_column(String(20), nullable=False)
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="SET NULL"), nullable=True, default=None, index=True)


class MissioneReputazione(Base):
    """**Reputazione come ricompensa** (D335): un finale o un obiettivo (del modello o di una partecipazione: si copia
    con loro) dà o toglie `valore` di reputazione verso il committente del finale (`verso_committente`) o verso
    un'entità (un PNG, un dio, un'organizzazione). Alla chiusura vale per il finale raggiunto e per gli obiettivi
    fatti, per ognuno di chi incassa (app/missioni.py, `chiudi`)."""
    __tablename__ = "missione_reputazione"
    __table_args__ = (CheckConstraint("(finale_id IS NOT NULL) + (obiettivo_id IS NOT NULL) = 1", name="elemento"),
                      CheckConstraint("verso_committente + (npc_id IS NOT NULL) + (dio_id IS NOT NULL) + "
                                      "(regno_id IS NOT NULL) = 1", name="verso"),
                      CheckConstraint("valore <> 0", name="valore"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    finale_id: Mapped[int | None] = mapped_column(ForeignKey("missione_finale.id", ondelete="CASCADE"), nullable=True,
                                                  default=None, index=True)
    obiettivo_id: Mapped[int | None] = mapped_column(ForeignKey("missione_obiettivo.id", ondelete="CASCADE"),
                                                     nullable=True, default=None, index=True)
    verso_committente: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), nullable=True, default=None)
    dio_id: Mapped[int | None] = mapped_column(ForeignKey("dio.voce_id", ondelete="CASCADE"), nullable=True,
                                               default=None)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None)
    valore: Mapped[int] = mapped_column(Integer, nullable=False)


class Innesco(Base):
    """**Un innesco, uno solo per tutti i sistemi** (D358, revisione 0075; scelte tecniche 4550–4569). Quando scatta
    (`prossima_ora` sull'orologio della campagna, D261) e ogni quanto (`ogni_s`; vuota = una volta), attivo o fermo
    (`attivo`: falso quando è finito o il Master lo ha fermato), il testo, e chi lo possiede per id: un'organizzazione
    (`regno_id`: un regno, una gilda, un party), un vassallaggio (il contratto, D306) o un PG; al più uno (D383).
    **L'effetto è un'azione verso un'entità per id** (`azione`, il nome di un tipo di azione di app/inneschi.py, con i
    suoi dati): `avviso` (solo il testo e la missione da proporre, D302), `dovuto` (il contratto di un vassallaggio:
    la misura, la `percentuale` del dominio del vassallo oppure una `quantita`, D306), `reputazione` (la reputazione
    del PG verso il bersaglio cambia di `delta`, D335). Un sistema nuovo aggiunge un tipo di azione, non una tabella.
    Scattato è un avviso finché il Master non lo registra (app/inneschi.py). `missione_id`: la missione da proporre.
    D383 (revisione 0088): senza proprietario è **del mondo** (un evento); `durata_s` quanto dura (un evento);
    `pubblico` lo sanno tutti (come una relazione pubblica); `avvisa` falso = scattato non è un avviso per il Master."""
    __tablename__ = "innesco"
    __table_args__ = (
        CheckConstraint("(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL) + "
                        "(possedimento_id IS NOT NULL) <= 1", name="proprietario"),
        CheckConstraint("durata_s IS NULL OR durata_s > 0", name="durata_s"),
        CheckConstraint("(bersaglio_npc_id IS NOT NULL) + (bersaglio_dio_id IS NOT NULL) + "
                        "(bersaglio_regno_id IS NOT NULL) <= 1", name="bersaglio"),
        CheckConstraint("ogni_s IS NULL OR ogni_s > 0", name="ogni_s"),
        CheckConstraint("(percentuale IS NULL) OR (quantita IS NULL)", name="dovuto"),
        CheckConstraint("delta IS NULL OR delta <> 0", name="delta"),
        CheckConstraint("(da_portatore_id IS NOT NULL) + (da_possedimento_id IS NOT NULL) <= 1", name="da"),
        CheckConstraint("(a_portatore_id IS NOT NULL) + (a_possedimento_id IS NOT NULL) <= 1", name="a"),
        CheckConstraint("residuo IS NULL OR residuo >= 0", name="residuo"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    azione: Mapped[str] = mapped_column(String(30), nullable=False)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    vassallaggio_id: Mapped[int | None] = mapped_column(ForeignKey("vassallaggio.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    pg_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=True,
                                              default=None, index=True)
    # D641 (revisione 0156): l'evento **di un luogo**; tolto il luogo, se ne va con lui
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    testo: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")
    prossima_ora: Mapped[int] = mapped_column(Integer, nullable=False)
    ogni_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    attivo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="SET NULL"), nullable=True,
                                                    default=None)
    bersaglio_npc_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), nullable=True,
                                                         default=None)
    bersaglio_dio_id: Mapped[int | None] = mapped_column(ForeignKey("dio.voce_id", ondelete="CASCADE"),
                                                         nullable=True, default=None)
    bersaglio_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"),
                                                           nullable=True, default=None)
    delta: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    misura_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None)
    percentuale: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    quantita: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    durata_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    pubblico: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    avvisa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    # D612, D624–D627 (revisione 0152): **un pagamento che scatta sull'orologio** (azione «pagamento», app/scadenze.py).
    # Chi paga (`da_…`) e chi incassa (`a_…`): un portatore, oppure un luogo (la sua cassa: il tesoriere si legge quando
    # si registra); tutti e due vuoti da un lato = il mondo (D605). Tolto il portatore o il luogo, la scadenza se ne va
    # con lui. `oggetto_id`: che cosa passa (vuoto = monete, per un importo nella moneta di conto); quanto per volta è
    # `quantita`. `residuo`: quanto resta da pagare in tutto (vuoto = senza fine); a zero la scadenza è finita.
    da_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), nullable=True,
                                                        default=None, index=True)
    a_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), nullable=True,
                                                       default=None, index=True)
    da_possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                           nullable=True, default=None, index=True)
    a_possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                          nullable=True, default=None, index=True)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None)
    residuo: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class InnescoMercato(Base):
    """**Ciò che un evento fa cercare o produrre ai luoghi mentre dura** (D641, revisione 0156): come una riga di
    `regno_mercato` (D299), un oggetto o una categoria di oggetti, esattamente uno. `percentuale`: di quanto sposta il
    prezzo (vuota = la regola del verso, `prezzo_cerca` o `prezzo_produce`); il segno lo dà il verso. La scrive solo
    app/eventi_luoghi.py."""
    __tablename__ = "innesco_mercato"
    __table_args__ = (UniqueConstraint("innesco_id", "verso", "oggetto_id"),
                      UniqueConstraint("innesco_id", "verso", "categoria_id"),
                      CheckConstraint(_in("verso", _VERSI_MERCATO), name="verso"),
                      CheckConstraint("(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1", name="voce"),
                      CheckConstraint("percentuale IS NULL OR percentuale > 0", name="percentuale"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    innesco_id: Mapped[int] = mapped_column(ForeignKey("innesco.id", ondelete="CASCADE"), index=True)
    verso: Mapped[str] = mapped_column(String(10), nullable=False)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None)
    categoria_id: Mapped[int | None] = mapped_column(ForeignKey("categoria_oggetto.voce_id"), nullable=True,
                                                     default=None)
    percentuale: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class InnescoMisura(Base):
    """**Ciò che un evento fa a una misura dei luoghi mentre dura** (D641, revisione 0156): come una riga di
    `misura_modificatore` (D290), somma o aumenta in percentuale una misura del catalogo, ma la fonte è un evento e
    vale per i luoghi che l'evento tocca e che hanno quella misura. La scrive solo app/eventi_luoghi.py."""
    __tablename__ = "innesco_misura"
    __table_args__ = (UniqueConstraint("innesco_id", "misura_id", "tipo"),
                      CheckConstraint(_in("tipo", _TIPI_MODIFICATORE_MISURA), name="tipo"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    innesco_id: Mapped[int] = mapped_column(ForeignKey("innesco.id", ondelete="CASCADE"), index=True)
    misura_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    valore: Mapped[float] = mapped_column(Float, nullable=False)


class RazzaEvento(Quando, Base):
    """**La storia della razza di un portatore** (D554, revisione 0140): la razza di prima e quella dopo (vuote = senza
    razza), per id e con i nomi di allora (D263), e chi l'ha cambiata (vuoto = il sistema). La scrive solo
    app/razze.py `assegna`, a ogni cambio."""
    __tablename__ = "razza_evento"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    prima_id: Mapped[int | None] = mapped_column(ForeignKey("razza.voce_id"), nullable=True, default=None, index=True)
    dopo_id: Mapped[int | None] = mapped_column(ForeignKey("razza.voce_id"), nullable=True, default=None, index=True)
    prima_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    dopo_nome: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    utente_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)


class RegnoEvento(Quando, Base):
    """**La storia dei regni** (D296, D301): un possedimento passa di mano, qualcuno siede in un seggio (successione o
    usurpazione), il Master registra un innesco scattato. Con i nomi di allora (`da_nome`, `a_nome`): tolte le entità,
    la storia resta."""
    __tablename__ = "regno_evento"
    __table_args__ = (CheckConstraint(_in("genere", _GENERI_EVENTO_REGNO), name="genere"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    genere: Mapped[str] = mapped_column(String(20), nullable=False)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"),
                                                        nullable=True, default=None, index=True)
    seggio_id: Mapped[int | None] = mapped_column(ForeignKey("seggio.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    da_nome: Mapped[str] = mapped_column(String(160), nullable=False, default="", server_default="")
    a_nome: Mapped[str] = mapped_column(String(160), nullable=False, default="", server_default="")
    dati: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)
    nota: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")


class Visione(Base):
    """**Un permesso del Master** (D354, D371, D592; revisioni 0081 e 0147): chi guarda (`osservatore`), che cosa (il
    `dato`, e facoltativamente un suo `campo`), con che `grado` (0 nulla, 1 esiste, 2 minimo, 3 esatto, 4 intero). Vince
    su tutto, anche se abbassa. Vale **da** `dal` (compreso) **a** `al` (escluso; vuoto = finché il Master non lo
    toglie), secondi dell'orologio letti al presente di chi guarda. Le altre fonti (esserne parte, percepire) si
    calcolano in lettura: app/visione.py, l'unico lettore. Ciò che si sa da un altro è un `Ricordo` (D591).
    Chi guarda è esattamente uno fra un PG, un PNG, un esemplare e un'organizzazione (`regno_id`: i membri ereditano,
    D371). Il dato è esattamente uno fra un PG, un PNG, un esemplare, un'istanza di status e, dal narrativo (D373,
    revisione 0083), un legame, un segreto di un legame, una missione, un obiettivo, un finale, una relazione fra regni
    e, dai fatti nel tempo (D382, revisione 0087), un innesco, un seggio (il mandato), un vassallaggio, un evento della
    storia dei regni, un evento della reputazione, una posizione di un possedimento e, da D489 (revisione 0114), un
    regno in sé (`di_regno_id`: conoscerne l'esistenza, per i nascosti) e, da D507 (revisione 0122), una parte del
    testo di un oggetto (`di_parte_id`) e, da D508 (revisione 0125), un altro nome di un PNG (`di_alias_id`) e, da
    D590 (revisione 0146), di chi è in realtà una personalità (`di_identita_id`) e, da D595 (revisione 0148), un luogo
    (`di_possedimento_id`, con le sue parti). `campo` vuoto = l'entità
    in sé (nome, presenza). `chiave` (scritta da app/visione.py) dice la terna osservatore-dato-campo, unica con il
    giorno d'inizio: SQLite non confronta i NULL nei vincoli di unicità."""
    __tablename__ = "visione"
    __table_args__ = (
        CheckConstraint("(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) = 1", name="osservatore"),
        CheckConstraint("(di_portatore_id IS NOT NULL) "
                        "+ (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) "
                        "+ (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) "
                        "+ (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) "
                        "+ (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) "
                        "+ (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) "
                        "+ (di_regno_id IS NOT NULL) + (di_parte_id IS NOT NULL) + (di_alias_id IS NOT NULL) "
                        "+ (di_identita_id IS NOT NULL) + (di_possedimento_id IS NOT NULL) "
                        "+ (di_terreno_id IS NOT NULL) = 1", name="dato"),
        CheckConstraint(_in("campo", (*_CAMPI_VISIONE, *_CAMPI_LUOGO[1:])), name="campo"),
        CheckConstraint("dal >= 0 AND (al IS NULL OR al > dal)", name="periodo"),
        UniqueConstraint("chiave", "dal", name="uq_visione_chiave_dal"),
        CheckConstraint(f"grado >= 0 AND grado <= {_GRADO_VISIONE_MAX}", name="grado"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chiave: Mapped[str] = mapped_column(String(120), nullable=False)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                     nullable=True, default=None, index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    di_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    di_pg_id = attore("di_pg_id", "pg", "di_portatore_id")
    di_npc_id = attore("di_npc_id", "npc", "di_portatore_id")
    di_creatura_id = attore("di_creatura_id", "creatura", "di_portatore_id")
    di_status_id: Mapped[int | None] = mapped_column(ForeignKey("status_istanza.id", ondelete="CASCADE"),
                                                     nullable=True, default=None, index=True)
    di_legame_id: Mapped[int | None] = mapped_column(ForeignKey("legami.id", ondelete="CASCADE"), nullable=True,
                                                     default=None, index=True)
    di_segreto_id: Mapped[int | None] = mapped_column(ForeignKey("segreti_legami.id", ondelete="CASCADE"),
                                                      nullable=True, default=None, index=True)
    di_missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), nullable=True,
                                                       default=None, index=True)
    di_obiettivo_id: Mapped[int | None] = mapped_column(ForeignKey("missione_obiettivo.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    di_finale_id: Mapped[int | None] = mapped_column(ForeignKey("missione_finale.id", ondelete="CASCADE"),
                                                     nullable=True, default=None, index=True)
    di_relazione_id: Mapped[int | None] = mapped_column(ForeignKey("regno_relazione.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    # D382 (revisione 0087): i fatti nel tempo che il calendario mostra
    di_innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="CASCADE"), nullable=True,
                                                      default=None, index=True)
    di_seggio_id: Mapped[int | None] = mapped_column(ForeignKey("seggio.id", ondelete="CASCADE"), nullable=True,
                                                     default=None, index=True)
    di_vassallaggio_id: Mapped[int | None] = mapped_column(ForeignKey("vassallaggio.id", ondelete="CASCADE"),
                                                           nullable=True, default=None, index=True)
    di_evento_id: Mapped[int | None] = mapped_column(ForeignKey("regno_evento.id", ondelete="CASCADE"), nullable=True,
                                                     default=None, index=True)
    di_reputazione_evento_id: Mapped[int | None] = mapped_column(
        ForeignKey("reputazione_evento.id", ondelete="CASCADE"), nullable=True, default=None, index=True)
    di_posizione_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento_posizione.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    # D489 (revisione 0114): il regno in sé (sì/no), per i regni nascosti
    di_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    # D507 (revisione 0122): una parte del testo di un oggetto (sì/no): il Master la rivela a un PG
    di_parte_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_parte.id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    # D508 (revisione 0125): un altro nome di un PNG (sì/no): chi lo conosce
    di_alias_id: Mapped[int | None] = mapped_column(ForeignKey("png_alias.id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    # D590 (revisione 0146): di chi è in realtà una personalità (sì/no)
    di_identita_id: Mapped[int | None] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), nullable=True,
                                                       default=None, index=True)
    # D595 (revisione 0148): un luogo; il campo dice quale parte
    di_possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                           nullable=True, default=None, index=True)
    # D707 (revisione 0172): un terreno di caccia (nulla, esiste o esatto)
    di_terreno_id: Mapped[int | None] = mapped_column(ForeignKey("terreno_caccia.id", ondelete="CASCADE"), nullable=True,
                                                      default=None, index=True)
    campo: Mapped[str] = mapped_column(String(20), nullable=False, default="", server_default="")
    grado: Mapped[int] = mapped_column(Integer, nullable=False)
    # D592 (revisione 0147): da quando e fino a quando vale
    dal: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    al: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    nota: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")
    at: Mapped[str] = istante()


# D587, D591, D593: da dove si sa una cosa. `altri` = raccontata da qualcuno; `archivio` = letta in quello di
# un'organizzazione
# `status` = lo mostrava uno status che gli ha messo addosso (D717)
_FONTI_RICORDO = ("scontro", "gesto", "master", "altri", "archivio", "status")


class Ricordo(Base):
    """**Che cosa un PG o un PNG ha visto, com'era** (D587, D588, D593; revisione 0145), o gli è stato raccontato, anche il
    falso (D591; revisione 0147): chi ricorda (`portatore_id`; oppure `regno_id`: una voce dell'archivio di
    un'organizzazione), che cosa (una colonna per tipo di dato, come `Visione`, e il suo `campo`), a che `grado`, il `valore` visto (salvato, non
    ricalcolato: è storia, D263) e il `nome` sotto cui la conosceva. `ora` = quando era vero, nel presente di chi ricorda;
    `vista_fino` = l'ultima ora a cui l'ha rivista uguale. Cambia qualcosa, nasce una riga nuova: le vecchie restano.
    Nasce con un dato solo; se il dato sparisce dal mondo il ricordo resta, con il nome e il valore (nessun dato pieno).
    Uno status indica chi lo porta (campo «status»), un altro nome il suo PNG. Solo app/ricordi.py la scrive.
    **Di ciò che si sa da altri** `saputo` è il giorno in cui lo si è saputo (vuoto: visto da sé, o mostrato dal Master),
    `ora` quello che dichiara chi racconta, `da_portatore_id` chi l'ha detto, `da_regno_id` l'archivio in cui lo si è
    letto, `origine_id` il ricordo di chi parla: la catena, che vede solo il Master."""
    __tablename__ = "ricordo"
    __table_args__ = (
        CheckConstraint("(di_portatore_id IS NOT NULL) "
                        "+ (di_legame_id IS NOT NULL) "
                        "+ (di_segreto_id IS NOT NULL) "
                        "+ (di_missione_id IS NOT NULL) "
                        "+ (di_obiettivo_id IS NOT NULL) "
                        "+ (di_finale_id IS NOT NULL) "
                        "+ (di_relazione_id IS NOT NULL) "
                        "+ (di_innesco_id IS NOT NULL) "
                        "+ (di_seggio_id IS NOT NULL) "
                        "+ (di_vassallaggio_id IS NOT NULL) "
                        "+ (di_evento_id IS NOT NULL) "
                        "+ (di_reputazione_evento_id IS NOT NULL) "
                        "+ (di_posizione_id IS NOT NULL) "
                        "+ (di_regno_id IS NOT NULL) "
                        "+ (di_parte_id IS NOT NULL) "
                        "+ (di_possedimento_id IS NOT NULL) "
                        "+ (di_terreno_id IS NOT NULL) <= 1", name="dato"),
        CheckConstraint(_in("campo", (*_CAMPI_VISIONE, *_CAMPI_LUOGO[1:])), name="campo"),
        CheckConstraint(_in("fonte", _FONTI_RICORDO), name="fonte"),
        CheckConstraint(f"grado >= 1 AND grado <= {_GRADO_VISIONE_MAX}", name="grado"),
        CheckConstraint("ora >= 0 AND vista_fino >= ora", name="ora"),
        CheckConstraint("(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) = 1", name="chi"),
        CheckConstraint("fonte NOT IN ('altri', 'archivio') OR saputo IS NOT NULL", name="saputo"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), nullable=True,
                                                     default=None, index=True)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    di_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    di_legame_id: Mapped[int | None] = mapped_column(ForeignKey("legami.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    di_segreto_id: Mapped[int | None] = mapped_column(ForeignKey("segreti_legami.id", ondelete="SET NULL"), nullable=True,
                                                      default=None, index=True)
    di_missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="SET NULL"), nullable=True,
                                                       default=None, index=True)
    di_obiettivo_id: Mapped[int | None] = mapped_column(ForeignKey("missione_obiettivo.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    di_finale_id: Mapped[int | None] = mapped_column(ForeignKey("missione_finale.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    di_relazione_id: Mapped[int | None] = mapped_column(ForeignKey("regno_relazione.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    di_innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="SET NULL"), nullable=True,
                                                      default=None, index=True)
    di_seggio_id: Mapped[int | None] = mapped_column(ForeignKey("seggio.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    di_vassallaggio_id: Mapped[int | None] = mapped_column(ForeignKey("vassallaggio.id", ondelete="SET NULL"), nullable=True,
                                                           default=None, index=True)
    di_evento_id: Mapped[int | None] = mapped_column(ForeignKey("regno_evento.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    di_reputazione_evento_id: Mapped[int | None] = mapped_column(ForeignKey("reputazione_evento.id", ondelete="SET NULL"), nullable=True,
                                                                 default=None, index=True)
    di_posizione_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento_posizione.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    di_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    di_parte_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_parte.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    di_possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"),
                                                           nullable=True, default=None, index=True)
    di_terreno_id: Mapped[int | None] = mapped_column(ForeignKey("terreno_caccia.id", ondelete="SET NULL"), nullable=True,
                                                      default=None, index=True)  # D707 (revisione 0172)
    campo: Mapped[str] = mapped_column(String(20), nullable=False, default="", server_default="")
    grado: Mapped[int] = mapped_column(Integer, nullable=False)
    nome: Mapped[str] = mapped_column(String(250), nullable=False)
    valore: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ora: Mapped[int] = mapped_column(Integer, nullable=False)
    vista_fino: Mapped[int] = mapped_column(Integer, nullable=False)
    fonte: Mapped[str] = mapped_column(String(10), nullable=False)
    da_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    saputo: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    da_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    origine_id: Mapped[int | None] = mapped_column(ForeignKey("ricordo.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    created_at: Mapped[str] = istante()


class Porzione(Base):
    """**Una porzione del calendario** (D379, D387; revisione 0091): una finestra di tempo più un filtro, con un nome,
    del Master. La finestra è fissa (`da_ora`, `a_ora`: secondi dell'orologio) o relativa all'adesso (`prima_s` prima
    e `dopo_s` dopo: «gli ultimi 30 giorni» si sposta con l'orologio). `generi` = i generi delle voci (vuoto: tutti);
    `entita` = [{tipo, id}] (vuoto: tutte; una voce passa se ne tocca una). `pg_id` = guardare come quel PG (ciò che
    sa, la visione); None = tutto. La lettura e il confronto sono in app/porzioni.py.
    D389 (revisione 0093): il terzo modo è **una sessione del tavolo** (`sessione_id`) o **l'ultima**
    (`sessione_ultima`, segue la sessione in corso): dall'ora a cui è cominciata all'inizio della successiva."""
    __tablename__ = "porzione"
    __table_args__ = (
        CheckConstraint("(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL "
                        "AND a_ora >= da_ora AND sessione_id IS NULL AND sessione_ultima = 0) "
                        "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL "
                        "AND prima_s >= 0 AND dopo_s >= 0 AND sessione_id IS NULL AND sessione_ultima = 0) "
                        "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NULL AND dopo_s IS NULL "
                        "AND ((sessione_id IS NOT NULL AND sessione_ultima = 0) "
                        "OR (sessione_id IS NULL AND sessione_ultima = 1)))", name="finestra"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    da_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    a_ora: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    prima_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    dopo_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    sessione_id: Mapped[int | None] = mapped_column(ForeignKey("sessione_tavolo.id"), nullable=True, default=None)
    sessione_ultima: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    generi: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    entita: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    pg_id: Mapped[int | None] = mapped_column(ForeignKey("characters.id", ondelete="SET NULL"), nullable=True,
                                              index=True)
    creato_at: Mapped[str] = istante()


class TempoVissuto(Base):
    """**Fino a che ora del mondo ha vissuto** un portatore (D205, D379, D388; revisione 0092): il tempo pigro di PNG
    ed esemplari, e (D468, revisione 0108) **il presente di un PG**. Una riga per portatore; `ora` = secondi dell'orologio della campagna. Un PNG o un esemplare che qualcuno legge a un presente
    più avanti vive il tempo che manca, come un riposo (`tempo.vivi`). Un PG vive solo il tempo che il Master fa
    passare per lui, uno scontro, un riposo (app/presenti.py). `in_conta` (solo di un PG, D470): conta per la
    frontiera; il Master lo toglie e lo rimette. Sta in una tabella sua perché recuperare il tempo non è cambiare il
    portatore (la sua versione, il blocco ottimistico, resta quella). Nasce con il portatore, all'ora di gioco di
    allora."""
    __tablename__ = "tempo_vissuto"
    __table_args__ = (
        CheckConstraint("ora >= 0", name="ora"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), unique=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    creatura_id = attore("creatura_id", "creatura")
    ora: Mapped[int] = mapped_column(Integer, nullable=False)
    in_conta: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")


class Istantanea(Base):
    """**Una copia dello stato di un portatore** (D561-T, revisione 0142; studio del tempo asincrono §9): com'era dall'ora
    `da` fino al cambio che l'ha superato, all'ora `a`. Nasce nel tempo pigro (`tempo.vivi`), prima che un PNG o un
    esemplare viva oltre la frontiera: chi è indietro lo legge a T dalla copia con `da ≤ T < a`, fatta vivere fino a T
    (`tempo.leggi_a`). `stato`: le righe delle tabelle che il tempo e il gesto cambiano (app/istantanee.py). Nessuno scrive
    mai su una copia: lo stato vero è uno solo."""
    __tablename__ = "istantanea"
    __table_args__ = (
        CheckConstraint("da <= a", name="intervallo"),
        Index("ix_istantanea_portatore_a", "portatore_id", "a"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), nullable=False)
    da: Mapped[int] = mapped_column(Integer, nullable=False)
    a: Mapped[int] = mapped_column(Integer, nullable=False)
    stato: Mapped[dict] = mapped_column(JSON, nullable=False)


# D473: l'entità condivisa che un PG tocca, per id: una colonna per tipo, esattamente una piena
_UNA_ENTITA = ("(su_portatore_id IS NOT NULL) + (su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) + (su_possedimento_id IS NOT NULL) = 1")
# D481: come il PG ha fissato l'entità: agendoci (`tocco`) o leggendola (`lettura`, un'osservazione)
_MODI_TOCCO = ("tocco", "lettura")
_SCELTE_CONTATTO = ("canone", "paradosso", "backlash")


class ToccoTempo(Base):
    """**Che cosa ha toccato un PG, e a quale suo presente** (D473, revisione 0108): una riga per PG ed entità
    condivisa (un altro PG, un PNG, un esemplare, la copia di un oggetto, un regno o un'organizzazione), con l'ora
    più avanti a cui l'ha toccata. Il contatto è il confronto di queste righe con il presente di chi agisce (app/
    presenti.py). D481 (revisione 0109): è anche il registro minimo delle osservazioni: un regno o un luogo che il
    PG legge si fissa al suo presente come uno su cui agisce (`modo` = `lettura`)."""
    __tablename__ = "tocco_tempo"
    __table_args__ = (
        CheckConstraint(_UNA_ENTITA, name="entita"),
        CheckConstraint("ora >= 0", name="ora"),
        CheckConstraint(_in("modo", _MODI_TOCCO), name="modo"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    su_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)
    su_pg_id = attore("su_pg_id", "pg", "su_portatore_id")
    su_npc_id = attore("su_npc_id", "npc", "su_portatore_id")
    su_creatura_id = attore("su_creatura_id", "creatura", "su_portatore_id")
    su_oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_istanza.id", ondelete="CASCADE"),
                                                      nullable=True, default=None, index=True)
    su_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    # D481 (revisione 0109): anche un luogo (un possedimento: la città, il quartiere)
    su_possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                           nullable=True, default=None, index=True)
    ora: Mapped[int] = mapped_column(Integer, nullable=False)
    # D481: come l'ha fissata l'ultima volta: agendoci (`tocco`) o leggendola (`lettura`, un'osservazione)
    modo: Mapped[str] = mapped_column(String(10), nullable=False, default="tocco", server_default="tocco")


class ContattoTempo(Quando, Base):
    """**Un contatto** (D473, revisione 0108): il PG `pg_id`, al suo presente `presente`, ha agito su un'entità
    condivisa che un altro PG (`altro_pg_id`) aveva già vissuto più avanti (`presente_altro`). È solo un avviso per il
    Master: l'azione del giocatore è già avvenuta e non si vieta mai. La decisione del Master (`scelta`): `canone`
    (la contraddizione si accetta), `paradosso` (resta come paradosso), `backlash` (un backlash di Tempus della
    fascia `fascia`, una chiave delle fasce del backlash, D391: lo status della fascia addosso a chi ha agito,
    `status_istanza_id`). Vuota = da decidere. `ora_gioco` = l'orologio della campagna
    quando il contatto è stato visto (`presente` è quello di chi ha agito). Solo app/presenti.py la scrive."""
    __tablename__ = "contatto_tempo"
    __table_args__ = (
        CheckConstraint(_UNA_ENTITA, name="entita"),
        CheckConstraint("presente >= 0 AND presente_altro >= 0", name="presenti"),
        CheckConstraint("scelta IS NULL OR " + _in("scelta", _SCELTE_CONTATTO), name="scelta"),
        CheckConstraint("(scelta = 'backlash') = (fascia IS NOT NULL)", name="fascia"),
        CheckConstraint(_in("modo", _MODI_TOCCO), name="modo"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    presente: Mapped[int] = mapped_column(Integer, nullable=False)
    altro_pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    presente_altro: Mapped[int] = mapped_column(Integer, nullable=False)
    su_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"),
                                                        nullable=True, default=None)
    su_pg_id = attore("su_pg_id", "pg", "su_portatore_id")
    su_npc_id = attore("su_npc_id", "npc", "su_portatore_id")
    su_creatura_id = attore("su_creatura_id", "creatura", "su_portatore_id")
    su_oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_istanza.id", ondelete="CASCADE"),
                                                      nullable=True, default=None)
    su_regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                    default=None)
    su_possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                           nullable=True, default=None)  # D481
    # D481: come chi ha agito ha incontrato l'entità: agendoci (`tocco`) o leggendola (`lettura`)
    modo: Mapped[str] = mapped_column(String(10), nullable=False, default="tocco", server_default="tocco")
    scelta: Mapped[str | None] = mapped_column(String(10), nullable=True, default=None)
    fascia: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    status_istanza_id: Mapped[int | None] = mapped_column(ForeignKey("status_istanza.id", ondelete="SET NULL"),
                                                          nullable=True, default=None)
    nota: Mapped[str] = mapped_column(String(500), nullable=False, default="", server_default="")
    decisa_at: Mapped[str | None] = istante_o_nulla()
    decisa_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)


class EventoPartecipante(Base):
    """**Chi partecipa a un evento** (D474, revisione 0108): un PG per riga, per un innesco con l'azione «evento»
    (D383; un campionato, una Guild War del mondo reale, D380). Quando il presente di un partecipante arriva all'inizio
    dell'evento e un altro è ancora indietro, il Master riceve un avviso; durante l'evento chi non partecipa non conta
    per la frontiera. Un evento senza righe non dichiara partecipanti: niente cambia. Solo app/presenti.py la
    scrive."""
    __tablename__ = "evento_partecipante"
    __table_args__ = (UniqueConstraint("innesco_id", "pg_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    innesco_id: Mapped[int] = mapped_column(ForeignKey("innesco.id", ondelete="CASCADE"), index=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)


class SessioneTavolo(Base):
    """**Una sessione del tavolo** (C11, D380, D389; revisione 0093): il suo numero (come `Campaign.session`) e l'ora
    di gioco a cui è cominciata (`ora_inizio`; None = non si sa, la scrive il Master). «Nuova sessione» ne apre una
    all'ora di adesso. Una porzione può essere una sessione (dal suo inizio a quello della successiva); il calendario
    ne mostra l'inizio. Le funzioni sono in app/sessioni.py."""
    __tablename__ = "sessione_tavolo"
    __table_args__ = (
        CheckConstraint("numero >= 1", name="numero"),
        CheckConstraint("ora_inizio IS NULL OR ora_inizio >= 0", name="ora_inizio"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    ora_inizio: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D444 (revisione 0103): la sessione ha detto chi è al tavolo. Vera e senza righe di presenza = «nessuno al
    # tavolo»; falsa = non dichiarata («tutti»)
    presenza_dichiarata: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False,
                                                      server_default="0")


class SessionePresenza(Base):
    """**Chi è al tavolo** in una sessione (D406, revisione 0100): una riga per PG presente. Il Master la scrive quando
    apre la sessione e la cambia durante. Una sessione senza righe non ha detto chi c'è: le azioni di gruppo fanno
    come prima. Le funzioni sono in app/sessioni.py."""
    __tablename__ = "sessione_presenza"
    __table_args__ = (UniqueConstraint("sessione_id", "pg_id"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sessione_id: Mapped[int] = mapped_column(ForeignKey("sessione_tavolo.id", ondelete="CASCADE"), index=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)


class Ricompensa(Quando, Base):
    """**Ciò che un PG ha ricevuto alla chiusura di uno scontro o di un incontro** (D408, revisione 0100): l'EXP (in %
    del livello, `exp_pct`) oppure un oggetto del catalogo con la sua quantità (`oggetto_id`, `quantita`: il bottino,
    monete comprese, D161). `da_creatura_id` = l'esemplare dalla cui borsa viene l'oggetto (vuoto = dato dal
    catalogo). La lettura della sessione la racconta. Solo app/ricompense.py
    la scrive."""
    __tablename__ = "ricompensa"
    __table_args__ = (
        CheckConstraint("(exp_pct IS NULL) <> (oggetto_id IS NULL)", name="cosa"),
        CheckConstraint("exp_pct IS NULL OR exp_pct >= 0", name="exp_pct"),
        CheckConstraint("(oggetto_id IS NULL) = (quantita IS NULL)", name="quantita"),
        CheckConstraint("quantita IS NULL OR quantita >= 1", name="quantita_positiva"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    incontro_id: Mapped[int | None] = mapped_column(ForeignKey("forge_entries.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    # D509 (revisione 0123): la partecipazione chiusa da cui viene l'EXP (le novità dicono «dalla missione …»)
    partecipazione_id: Mapped[int | None] = mapped_column(
        ForeignKey("missione_partecipazione.id", ondelete="SET NULL"), nullable=True, default=None, index=True)
    exp_pct: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None,
                                                   index=True)
    quantita: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    da_creatura_id: Mapped[int | None] = mapped_column(ForeignKey("creatura_istanza.id", ondelete="SET NULL"),
                                                       nullable=True, default=None)
    assegnata_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                     default=None)



_STATI_ROUTINE = ("proposta", "approvata", "rifiutata")


class Routine(Base):
    """**Il modello di una routine** (D381, D390; revisione 0094): un'abitudine di un PG, un ciclo di passi
    (`RoutinePasso`) in un contesto (`contesto_id`: che cosa fa il PG in quel tempo, D15), con le condizioni di stop
    (`stop`: [{risorsa_id, sotto_pct}], la routine si ferma quando una risorsa scende sotto quella percentuale del
    massimo). Il Master approva il modello la prima volta (`stato`; la richiesta di decisione «routine» è `ticket_id`);
    cambiare ciò che rende (contesto, passi, stop) lo rimette in approvazione. **Quando si fa** è un innesco con
    l'azione «routine» (`innesco_id`, D358): una volta (una macro) o ricorrente, con la durata del blocco; due blocchi
    dello stesso PG che si sovrappongono li ordina `priorita` (prevale il più alto). Si ferma anche per i pet che porta a
    caccia (D711, revisione 0174): quando ne sono andati giù `pet_giu`, o quando la vita di uno scende sotto `pet_sotto_pct`
    per cento. Le funzioni sono in app/routine.py."""
    __tablename__ = "routine"
    __table_args__ = (CheckConstraint(_in("stato", _STATI_ROUTINE), name="stato"),
                      CheckConstraint("pet_giu IS NULL OR pet_giu >= 1", name="pet_giu"),
                      CheckConstraint("pet_sotto_pct IS NULL OR (pet_sotto_pct >= 1 AND pet_sotto_pct <= 99)", name="pet_sotto_pct"),
                      {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    contesto_id: Mapped[int] = mapped_column(ForeignKey("contesto.voce_id"), index=True)
    stato: Mapped[str] = mapped_column(String(12), nullable=False, default="proposta", server_default="proposta")
    priorita: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    stop: Mapped[list | None] = mapped_column(JSON, nullable=True, default=None)
    pet_giu: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    pet_sotto_pct: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, unique=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    creato_at: Mapped[str] = istante()
    passi: Mapped[list["RoutinePasso"]] = relationship(order_by="RoutinePasso.ordine", cascade="all, delete-orphan",
                                                      passive_deletes=True)
    compagni: Mapped[list["RoutineCompagno"]] = relationship(order_by="RoutineCompagno.portatore_id",
                                                             cascade="all, delete-orphan", passive_deletes=True)


_RISPOSTE_COMPAGNO = ("invitato", "accettato", "rifiutato")


class RoutineCompagno(Base):
    """**Chi caccia con il PG di una routine** (D711, revisione 0174): un PNG del gruppo, oppure un altro PG se il suo giocatore
    accetta (`risposta`). `abilita_id` = con che cosa combatte un PG, scelta da chi accetta (vuota: l'attacco base); un PNG sceglie
    da sé. Le funzioni sono in app/routine.py."""
    __tablename__ = "routine_compagno"
    __table_args__ = (CheckConstraint(_in("risposta", _RISPOSTE_COMPAGNO), name="risposta"),)
    routine_id: Mapped[int] = mapped_column(ForeignKey("routine.id", ondelete="CASCADE"), primary_key=True)
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), primary_key=True, index=True)
    pg_id = attore("pg_id", "pg")
    npc_id = attore("npc_id", "npc")
    risposta: Mapped[str] = mapped_column(String(12), nullable=False, default="invitato", server_default="invitato")
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)


class RoutinePasso(Base):
    """**Un passo del ciclo di una routine** (D381, D390; revisione 0094): un gesto (D224). `abilita_id` = l'abilità
    che il PG usa (vuota: solo il tempo che passa nel contesto, es. meditare; con una preda, l'attacco base);
    `terreno_id` e `specie_id` = la preda: un esemplare vero di quella specie, cercato in quel terreno di caccia, che ne
    dice il livello e ogni quanto se ne trova (D707); `oggetto_id` = la fonte (un manuale); `durata_s` = quanto dura il
    passo (senza preda è obbligatoria: con una preda è per quanto si caccia, e vuota vuol dire una preda sola).
    `sua_copia` (D714, revisione 0176) = il PG studia una copia sua, `copia_id`; se la copia non c'è più `copia_id` resta
    vuoto e la routine si ferma. Falso = una copia non sua, com'è scritta nel catalogo.
    `progetto_id` e `possedimento_id` (D716, revisione 0178) = la ricetta con cui raccoglie, e dove."""
    __tablename__ = "routine_passo"
    __table_args__ = (
        UniqueConstraint("routine_id", "ordine"),
        CheckConstraint("ordine >= 0", name="ordine"),
        CheckConstraint("(specie_id IS NULL) = (terreno_id IS NULL)", name="preda"),
        CheckConstraint("durata_s IS NULL OR durata_s > 0", name="durata_s"),
        CheckConstraint("durata_s IS NOT NULL OR specie_id IS NOT NULL", name="quanto_dura"),
        CheckConstraint("sua_copia OR copia_id IS NULL", name="sua_copia"),
        CheckConstraint("progetto_id IS NOT NULL OR possedimento_id IS NULL", name="dove"),
        CheckConstraint("progetto_id IS NULL OR (abilita_id IS NULL AND specie_id IS NULL AND oggetto_id IS NULL)", name="raccolta"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    routine_id: Mapped[int] = mapped_column(ForeignKey("routine.id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False)
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None,
                                                   index=True)
    specie_id: Mapped[int | None] = mapped_column(ForeignKey("creatura.voce_id"), nullable=True, default=None,
                                                  index=True)
    terreno_id: Mapped[int | None] = mapped_column(ForeignKey("terreno_caccia.id"), nullable=True, default=None,
                                                   index=True)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None,
                                                   index=True)
    durata_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    copia_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_istanza.id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    sua_copia: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    progetto_id: Mapped[int | None] = mapped_column(ForeignKey("progetto.voce_id"), nullable=True, default=None, index=True)
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"), nullable=True,
                                                        default=None, index=True)
    pet: Mapped[list["RoutinePassoPet"]] = relationship(order_by="RoutinePassoPet.ordine", cascade="all, delete-orphan",
                                                        passive_deletes=True)


class LibroAperto(Base):
    """**L'oggetto che un portatore ha aperto e sta studiando al tavolo** (D719, revisione 0181): al più uno. `sua_copia` e `copia_id`
    come in un passo di una routine (D714): se la copia non c'è più lo studio finisce. `abilita_id` = ciò che ci studia (vuota: lo
    legge e basta). `letto_s` = i secondi di gioco passati da quando è aperto, da cui vengono i punti proposti (D702). `da_ora` =
    l'ora in cui l'ha aperto. Lo scrive solo app/studio_al_tavolo.py."""
    __tablename__ = "libro_aperto"
    __table_args__ = (
        CheckConstraint("sua_copia OR copia_id IS NULL", name="sua_copia"),
        CheckConstraint("letto_s >= 0", name="letto_s"),
        CheckConstraint("da_ora >= 0", name="da_ora"))
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), primary_key=True, autoincrement=False)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    copia_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto_istanza.id", ondelete="SET NULL"), nullable=True,
                                                 default=None, index=True)
    sua_copia: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    abilita_id: Mapped[int | None] = mapped_column(ForeignKey("abilita.voce_id"), nullable=True, default=None, index=True)
    letto_s: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    da_ora: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    colpi: Mapped[list["LibroApertoColpo"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class LibroApertoColpo(Base):
    """Gli status dell'oggetto aperto che hanno già colpito chi lo studia (D719): per loro il tempo non si ferma più."""
    __tablename__ = "libro_aperto_colpo"
    portatore_id: Mapped[int] = mapped_column(ForeignKey("libro_aperto.portatore_id", ondelete="CASCADE"), primary_key=True)
    status_id: Mapped[int] = mapped_column(ForeignKey("status.voce_id"), primary_key=True, index=True)


class RoutinePassoPet(Base):
    """I pet che il PG porta a caccia in un passo (D711, revisione 0174), nell'ordine in cui li chiama: se uno va giù entra il
    successivo."""
    __tablename__ = "routine_passo_pet"
    __table_args__ = (UniqueConstraint("passo_id", "ordine"), CheckConstraint("ordine >= 0", name="ordine"))
    passo_id: Mapped[int] = mapped_column(ForeignKey("routine_passo.id", ondelete="CASCADE"), primary_key=True)
    esemplare_id: Mapped[int] = mapped_column(ForeignKey("creatura_istanza.id", ondelete="CASCADE"), primary_key=True, index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False)


class RoutineEsito(Base):
    """**Com'è andato un blocco di routine** (D695, revisione 0165): quando il PG l'ha vissuto, quanti giri interi, i
    secondi vissuti dai passi, la condizione di stop che l'ha fermato, gli avvisi. Con le abilità usate
    (`RoutineEsitoUso`) e le risorse (`RoutineEsitoRisorsa`). È storia: `nome` è quello di allora (D263), e resta se la
    routine o il suo innesco non ci sono più. `innesco_id` = quando era in programma: su di lui sta la visione di chi la
    conosce. `richiesta_id` = la richiesta di progresso del salto. `caduto` (D703, revisione 0170): il PG è arrivato a
    terra e `fine` è l'ora in cui è successo; `caduto_status_id` = lo status che gli ha tolto più vita,
    `caduto_oggetto_id` = l'oggetto che stava studiando. Con le prede incontrate (`RoutineEsitoPreda`) e ciò che portavano
    (`RoutineEsitoBottino`); `scontro_id` = lo scontro che si è aperto al tavolo e ha fermato la routine (D706, revisione
    0172). Solo app/routine_esiti.py la scrive."""
    __tablename__ = "routine_esito"
    __table_args__ = (
        CheckConstraint("inizio >= 0 AND fine > inizio", name="periodo"),
        CheckConstraint("giri >= 0 AND vissuto_s >= 0", name="quanto"),
        CheckConstraint("(stop_risorsa_id IS NULL) = (stop_pct IS NULL)", name="stop"),
        CheckConstraint("(stop_oggetto_id IS NULL) = (stop_grado IS NULL)", name="stop_oggetto"),
        CheckConstraint("caduto OR (caduto_status_id IS NULL AND caduto_oggetto_id IS NULL)", name="caduto"),
        Index("ix_routine_esito_pg_id_inizio", "pg_id", "inizio"),
        {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"))
    routine_id: Mapped[int | None] = mapped_column(ForeignKey("routine.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    richiesta_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True,
                                                     default=None, index=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    contesto_id: Mapped[int] = mapped_column(ForeignKey("contesto.voce_id"), index=True)
    inizio: Mapped[int] = mapped_column(Integer, nullable=False)
    fine: Mapped[int] = mapped_column(Integer, nullable=False)
    giri: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    vissuto_s: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    stop_risorsa_id: Mapped[int | None] = mapped_column(ForeignKey("risorsa.voce_id"), nullable=True, default=None,
                                                        index=True)
    stop_pct: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    # D699 (revisione 0167): l'oggetto finito che l'ha fermata, e il grado a cui finiva allora
    stop_oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None,
                                                        index=True)
    stop_grado: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    caduto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    caduto_status_id: Mapped[int | None] = mapped_column(ForeignKey("status.voce_id"), nullable=True, default=None,
                                                         index=True)
    caduto_oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id"), nullable=True, default=None,
                                                          index=True)
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    avvisi: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    prede: Mapped[list["RoutineEsitoPreda"]] = relationship(order_by="RoutineEsitoPreda.id",
                                                            cascade="all, delete-orphan", passive_deletes=True)
    bottino: Mapped[list["RoutineEsitoBottino"]] = relationship(order_by="RoutineEsitoBottino.oggetto_id",
                                                                cascade="all, delete-orphan", passive_deletes=True)
    usi: Mapped[list["RoutineEsitoUso"]] = relationship(order_by="RoutineEsitoUso.abilita_id",
                                                        cascade="all, delete-orphan", passive_deletes=True)
    risorse: Mapped[list["RoutineEsitoRisorsa"]] = relationship(order_by="RoutineEsitoRisorsa.risorsa_id",
                                                                cascade="all, delete-orphan", passive_deletes=True)


class RoutineEsitoUso(Base):
    """Quante volte il PG ha usato un'abilità in un blocco di routine (D695, revisione 0165)."""
    __tablename__ = "routine_esito_uso"
    __table_args__ = (CheckConstraint("volte >= 1", name="volte"),)
    esito_id: Mapped[int] = mapped_column(ForeignKey("routine_esito.id", ondelete="CASCADE"), primary_key=True)
    abilita_id: Mapped[int] = mapped_column(ForeignKey("abilita.voce_id"), primary_key=True, index=True)
    volte: Mapped[int] = mapped_column(Integer, nullable=False)


class RoutineEsitoRisorsa(Base):
    """Una risorsa in un blocco di routine (D695, revisione 0165): quanta ne hanno spesa le abilità (`spesa`), quanta il
    PG ne aveva all'inizio e alla fine dei passi. Fra i due c'è anche ciò che ha ripreso col tempo."""
    __tablename__ = "routine_esito_risorsa"
    __table_args__ = (CheckConstraint("spesa >= 0", name="spesa"),)
    esito_id: Mapped[int] = mapped_column(ForeignKey("routine_esito.id", ondelete="CASCADE"), primary_key=True)
    risorsa_id: Mapped[int] = mapped_column(ForeignKey("risorsa.voce_id"), primary_key=True, index=True)
    spesa: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    prima: Mapped[float] = mapped_column(Float, nullable=False)
    dopo: Mapped[float] = mapped_column(Float, nullable=False)


_FINALI_PREDA = ("vinta", "fuggita", "persa", "al_tavolo")


class RoutineEsitoPreda(Base):
    """Le prede incontrate in un blocco di routine (D706, revisione 0172): di che specie, livello e rarità, com'è finita e
    quante. `finale`: `vinta`, `fuggita`, `persa` (il PG è caduto) o `al_tavolo` (lo scontro si gioca al tavolo).
    `exp_pct` = l'EXP che hanno dato tutte insieme."""
    __tablename__ = "routine_esito_preda"
    __table_args__ = (CheckConstraint(_in("finale", _FINALI_PREDA), name="finale"),
                      CheckConstraint("quante >= 1 AND exp_pct >= 0", name="quante"), {"sqlite_autoincrement": True})
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    esito_id: Mapped[int] = mapped_column(ForeignKey("routine_esito.id", ondelete="CASCADE"), index=True)
    specie_id: Mapped[int] = mapped_column(ForeignKey("creatura.voce_id"), index=True)
    livello: Mapped[int] = mapped_column(Integer, nullable=False)
    rarita_id: Mapped[int | None] = mapped_column(ForeignKey("rarita.voce_id"), nullable=True, default=None)
    finale: Mapped[str] = mapped_column(String(12), nullable=False)
    quante: Mapped[int] = mapped_column(Integer, nullable=False)
    exp_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")


class RoutineEsitoBottino(Base):
    """Ciò che portavano le prede vinte in un blocco di routine (D706, revisione 0172), finito nella borsa del PG."""
    __tablename__ = "routine_esito_bottino"
    __table_args__ = (CheckConstraint("quantita >= 1", name="quantita"),)
    esito_id: Mapped[int] = mapped_column(ForeignKey("routine_esito.id", ondelete="CASCADE"), primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), primary_key=True, index=True)
    quantita: Mapped[int] = mapped_column(Integer, nullable=False)


class NovitaVista(Base):
    """**Ciò che il giocatore ha già visto di un suo PG** (D497, revisione 0116; tavolo simulato del 7 dicembre: oggetti
    ricevuti, livello, missioni chiuse e reputazione cambiata arrivavano senza un avviso). L'istantanea è la scheda e le
    missioni come il giocatore le vede (le stesse rotte, quindi la stessa visione), ridotte a sezioni di voci per id:
    `{sezione: {ref: [nome, valore]}}`. Le novità sono la differenza fra questa e la scheda di adesso (app/novita.py).
    `at` cambia a ogni confronto: due confronti insieme non scrivono due volte le stesse novità."""
    __tablename__ = "novita_vista"
    __table_args__ = (UniqueConstraint("user_id", "pg_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    istantanea: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    at: Mapped[str] = istante()


class Novita(Quando, Base):
    """**Una novità per il giocatore** (D497, revisione 0116): una voce di una sezione della scheda (per id, `ref`) che
    è comparsa, sparita o cambiata dall'ultima volta che il giocatore ha guardato; `testo` la dice con i nomi di
    allora. Resta finché non è letta (`letta`); se ne tengono le ultime 200 per giocatore e PG."""
    __tablename__ = "novita"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    pg_id: Mapped[int] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), index=True)
    sezione: Mapped[str] = mapped_column(String(20), nullable=False)
    ref: Mapped[str] = mapped_column(String(40), nullable=False, default="", server_default="")
    testo: Mapped[str] = mapped_column(String(300), nullable=False)
    letta: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    # D504 (revisione 0120): `ora_gioco` è il presente del PG a cui è arrivata; vuota per quelle di prima


class RollOggetto(Base):
    """**Un oggetto allegato a un tiro** (D499, revisione 0117): la copia che il PG possedeva (`istanza_id`, senza
    chiave: la copia può sparire) della definizione `oggetto_id`, con il bonus (`mod`) e la nota. Il nome si legge dal
    catalogo, come per titoli e talenti (`roll_titolo`). Solo app/esito_tiro.py la scrive."""
    __tablename__ = "roll_oggetto"
    roll_id: Mapped[int] = mapped_column(ForeignKey("rolls.id", ondelete="CASCADE"), primary_key=True)
    istanza_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    mod: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    testo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


class RollRettifica(Quando, Base):
    """**La rettifica del Master su un tiro** (D499, revisione 0117): un bonus o un malus (`mod`) e/o una soglia nuova
    (`soglia`), con il motivo. Il tiro non si riscrive: il giocatore vede il calcolo di allora, le rettifiche e l'esito
    che ne viene. Solo app/esito_tiro.py la scrive."""
    __tablename__ = "roll_rettifica"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    roll_id: Mapped[int] = mapped_column(ForeignKey("rolls.id", ondelete="CASCADE"), index=True)
    autore_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, default=None)
    mod: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    soglia: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    motivo: Mapped[str] = mapped_column(String(200), nullable=False, default="", server_default="")


# D500: un'offerta fra due parti (revisione 0118)
_LATI_OFFERTA = ("dai", "chiedi")


class Offerta(Base):
    """**Un'offerta fra due parti** (D500, revisione 0118): chi offre (`da_*`: un PG o un PNG) propone a qualcuno
    (`a_*`: un PG o un PNG) ciò che dà e ciò che chiede in cambio (`offerta_voce`), e facoltativamente una missione da
    prendere (`missione_id`, per un PG). Il destinatario la accetta (tutto passa insieme, tutto o niente; nasce la
    partecipazione `partecipazione_id`) o la rifiuta; chi la fa la ritira. Per un PNG decide il Master. La condivisione
    di una partecipazione fra giocatori resta `missione_offerta` (D267). Solo app/offerte.py la scrive."""
    __tablename__ = "offerta"
    __table_args__ = (
        CheckConstraint(_in("stato", _STATI_OFFERTA), name="stato"),
        CheckConstraint("da_portatore_id <> a_portatore_id", name="altro"),
        CheckConstraint("ritocco_tipo IS NULL OR " + _in("ritocco_tipo", _TIPI_MODIFICATORE), name="ritocco_tipo"),
        CheckConstraint("(ritocco_tipo IS NULL) = (ritocco_valore IS NULL) "
                        "AND (ritocco_tipo IS NULL) = (ritocco_motivo IS NULL)", name="ritocco"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    da_portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    da_pg_id = attore("da_pg_id", "pg", "da_portatore_id")
    da_npc_id = attore("da_npc_id", "npc", "da_portatore_id")
    da_creatura_id = attore("da_creatura_id", "creatura", "da_portatore_id")
    a_portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), index=True)
    a_pg_id = attore("a_pg_id", "pg", "a_portatore_id")
    a_npc_id = attore("a_npc_id", "npc", "a_portatore_id")
    a_creatura_id = attore("a_creatura_id", "creatura", "a_portatore_id")
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="CASCADE"), nullable=True,
                                                    default=None, index=True)
    nota: Mapped[str] = mapped_column(String(300), nullable=False, default="", server_default="")
    stato: Mapped[str] = mapped_column(String(10), nullable=False, default="aperta", server_default="aperta")
    autore_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    creata_at: Mapped[str] = istante()
    decisa_at: Mapped[str | None] = istante_o_nulla()
    partecipazione_id: Mapped[int | None] = mapped_column(ForeignKey("missione_partecipazione.id", ondelete="SET NULL"),
                                                          nullable=True, default=None)
    # D554 (revisione 0140): il destinatario l'ha rimandata (resta aperta: ci pensa); vuoto = mai rimandata
    rimandata_at: Mapped[str | None] = istante_o_nulla()
    # D619 (revisione 0150): l'offerta **al prezzo**. Le parti non scrivono le monete: il conguaglio lo calcola il
    # programma quando viene accettata (app/scambi.py), e accettare è eseguire lo scambio.
    # - `possedimento_id`: il luogo scritto dal Master (vuoto = quello della controparte, D605);
    # - `ritocco_*`: il ritocco del Master al valore di mercato, con il suo motivo (tutti e tre o nessuno);
    # - `prezzo_visto`: il conguaglio dell'ultima anteprima che chi offre ha visto (più di zero = paga chi offre);
    # - `resto_mancante_accettato`: chi offre, se paga lui, accetta che il resto non torni tutto (D615, D616).
    al_prezzo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"),
                                                        nullable=True, default=None, index=True)
    ritocco_tipo: Mapped[str | None] = mapped_column(String(8), nullable=True, default=None)
    ritocco_valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    ritocco_motivo: Mapped[str | None] = mapped_column(String(200), nullable=True, default=None)
    prezzo_visto: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    resto_mancante_accettato: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False,
                                                           server_default="0")


class OffertaVoce(Base):
    """**Una voce di un'offerta** (D500, revisione 0118): un oggetto per definizione e quantità, che chi offre dà
    (`lato` «dai») o chiede in cambio («chiedi»). All'accettazione si prendono le copie di quella definizione dalla
    borsa di chi la dà; `dal_catalogo` (solo per un PNG, scritto dal Master) = nasce dal catalogo, come «Dai».
    Solo app/offerte.py la scrive."""
    __tablename__ = "offerta_voce"
    __table_args__ = (
        CheckConstraint(_in("lato", _LATI_OFFERTA), name="lato"),
        CheckConstraint("quantita >= 1", name="quantita"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offerta_id: Mapped[int] = mapped_column(ForeignKey("offerta.id", ondelete="CASCADE"), index=True)
    lato: Mapped[str] = mapped_column(String(6), nullable=False)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    quantita: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    dal_catalogo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")


class OffertaDono(Base):
    """**Ciò che un'offerta dà dal catalogo, oltre agli oggetti** (D554, revisione 0140): una voce del catalogo per id
    (una razza, un titolo, un talento, uno status…), che il destinatario, un PG, riceve accettando con il `dai` del suo
    tipo di voce (`richieste_catalogo.dai_voce`), come le ricompense di una missione. `durata_s`: per uno status,
    quanto dura (vuota = la durata suggerita). La offre il Master. `sapere` (D724, revisione 0183): non la voce, che è un
    materiale, ma ciò che chi offre ne sa. Solo app/offerte.py la scrive."""
    __tablename__ = "offerta_dono"
    __table_args__ = (
        CheckConstraint("durata_s IS NULL OR durata_s >= 1", name="durata_s"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    offerta_id: Mapped[int] = mapped_column(ForeignKey("offerta.id", ondelete="CASCADE"), index=True)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    durata_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    sapere: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")


# ---------- Il registro dei movimenti (D609, D605-T, revisione 0149) ----------

# Le cause di un movimento: vocabolario del motore, la sola fonte (app/registro.py lo importa e dice che cosa indica
# ognuna). Forma scelta dall'autore il 21/12/2026: un tipo da un elenco chiuso più gli id di ciò che l'ha causato,
# come l'azione di un `Innesco`.
_CAUSE_MOVIMENTO = ("master", "giocatore", "offerta", "ricompensa", "missione", "concessione", "uso", "richiesta",
                    "forgia", "scambio", "rettifica", "lavoro")


class Scambio(Quando, Base):
    """**Uno scambio avvenuto** (D605, D609; revisione 0149): l'insieme dei movimenti di un gesto. L'`Offerta` resta la
    proposta fra due parti; lo scambio è ciò che è successo. `possedimento_id` = il luogo (vuoto = non detto, D6);
    `eseguito_da` = l'utente che lo ha eseguito; sessione, ora di gioco e ora vera come ogni registro (`Quando`).
    Le righe del prezzo sono in `scambio_riga`. Solo app/registro.py la scrive."""
    __tablename__ = "scambio"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="SET NULL"),
                                                        nullable=True, default=None, index=True)
    eseguito_da: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                    default=None)
    # D619 (revisione 0150): lo scambio eseguito. `offerta_id` = la proposta da cui viene; chi ha agito (chi ha
    # proposto) e la controparte; `prezzo` = il conguaglio nella moneta di conto prima dell'arrotondamento (più di zero
    # = ha pagato chi agisce; vuoto = prezzo scritto dalle parti); `scarto` = lo scarto in punti percentuali.
    offerta_id: Mapped[int | None] = mapped_column(ForeignKey("offerta.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    agisce_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                            nullable=True, default=None, index=True)
    controparte_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                                 nullable=True, default=None, index=True)
    prezzo: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    scarto: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    # D620, D623 (revisione 0151): **l'annullamento è uno scambio**. Questa riga rifà all'indietro i movimenti dello
    # scambio indicato; la riga annullata non si tocca (D263). Uno scambio si annulla una volta sola (indice unico).
    annulla_scambio_id: Mapped[int | None] = mapped_column(ForeignKey("scambio.id", ondelete="SET NULL"),
                                                           nullable=True, default=None, unique=True)
    # D612, D624 (revisione 0152): la scadenza da cui viene il pagamento (un innesco con l'azione «pagamento»). Tolta
    # la scadenza, lo scambio resta (D263): che cos'era lo dice la sua riga del prezzo.
    innesco_id: Mapped[int | None] = mapped_column(ForeignKey("innesco.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    # D607 (revisione 0153): l'ora dell'orologio del mondo quando lo scambio è avvenuto. `ora_gioco` è il presente di
    # chi agisce (D617); la pressione del mercato si conta e si riassorbe sul mondo (D566). Vuota = scritto prima
    # che il mercato ci fosse: non conta per la pressione.
    ora_mondo: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class Pressione(Base):
    """**La pressione di un mercato** (D607, D605-T; revisione 0153): per un luogo e una categoria di oggetti, quanta
    merce, in valore (la moneta di conto, D637; revisione 0155), è stata comprata (più di zero) o venduta (meno di zero)
    e non ancora riassorbita. `valore` valeva all'ora `ora` dell'orologio del mondo: il riassorbimento si calcola alla lettura dal tempo trascorso, senza scrivere.
    **È una memoria**: si ricostruisce dal registro (gli scambi, nell'ordine di scrittura) e dai ritocchi del Master
    (`pressione_ritocco`). Il giro e la scorta non si salvano: si calcolano. Solo app/mercato.py la scrive."""
    __tablename__ = "pressione"
    possedimento_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), primary_key=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria_oggetto.voce_id", ondelete="CASCADE"),
                                              primary_key=True, index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)
    ora: Mapped[int] = mapped_column(Integer, nullable=False)


class PressioneRitocco(Quando, Base):
    """**Una correzione del Master alla pressione di un mercato** (D607; revisione 0153): da quel momento la pressione
    di quel luogo e di quella categoria vale `valore` (0 = azzerata), per il `motivo` scritto. Solo aggiunte (D263):
    serve a ricostruire la pressione. `ora_gioco` è l'ora del mondo; `dopo_scambio_id` = l'ultimo scambio scritto prima
    della correzione (vuoto = nessuno): dice dove sta nell'ordine dei fatti. Solo app/mercato.py la scrive."""
    __tablename__ = "pressione_ritocco"
    __table_args__ = ({"sqlite_autoincrement": True},)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    possedimento_id: Mapped[int] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"), index=True)
    categoria_id: Mapped[int] = mapped_column(ForeignKey("categoria_oggetto.voce_id", ondelete="CASCADE"), index=True)
    valore: Mapped[float] = mapped_column(Float, nullable=False)
    motivo: Mapped[str] = mapped_column(String(200), nullable=False)
    autore_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    dopo_scambio_id: Mapped[int | None] = mapped_column(ForeignKey("scambio.id", ondelete="SET NULL"), nullable=True,
                                                        default=None)


# I passi del prezzo (D605): vocabolario del motore, la sola fonte (app/prezzi.py lo importa).
_PASSI_PREZZO = ("valore", "mercato", "scarto", "pagamento")


class ScambioRiga(Base):
    """**Una riga del prezzo di uno scambio eseguito** (D605, D619; revisione 0150): il perché del prezzo, com'era
    quando lo scambio è avvenuto. `passo` è uno di `_PASSI_PREZZO`; `oggetto_id` = l'oggetto di cui parla (vuoto = di
    tutto lo scambio: lo scarto, il pagamento); `testo` ed `effetto` si leggono; `totale` = il totale dopo la riga, se
    lo dice. Solo aggiunte, come i movimenti (D263). Solo app/registro.py la scrive."""
    __tablename__ = "scambio_riga"
    __table_args__ = (
        CheckConstraint(_in("passo", _PASSI_PREZZO), name="passo"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scambio_id: Mapped[int] = mapped_column(ForeignKey("scambio.id", ondelete="CASCADE"), index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False)
    oggetto_id: Mapped[int | None] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    passo: Mapped[str] = mapped_column(String(10), nullable=False)
    testo: Mapped[str] = mapped_column(String(300), nullable=False)
    effetto: Mapped[str] = mapped_column(String(60), nullable=False, default="", server_default="")
    totale: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)



class Movimento(Quando, Base):
    """**Un movimento di copie di un oggetto** (D609; revisione 0149): che cosa (`oggetto_id`), quanto (`quantita`),
    da chi e a chi (`da_portatore_id`, `a_portatore_id`: vuoto = il mondo, D605: ciò che arriva da nessuno nasce, ciò che
    va a nessuno sparisce), quando (`Quando`), per quale causa e a quale valore. **Solo aggiunte**: una riga non si
    corregge e non si toglie (D263); l'ordine dei fatti è l'`id`, non l'ora, perché l'orologio può tornare indietro
    (D269). Tolto un portatore, le sue righe restano con il lato vuoto.
    - `causa`: una di `_CAUSE_MOVIMENTO`; le colonne per id dicono che cosa l'ha causato, quando c'è una riga da
      indicare (un'offerta, uno scontro, un incontro della Forgia, una richiesta, una missione, la voce che concede o
      l'abilità usata, l'utente che ha agito). Vuote se non c'è o non c'è più.
    - `valore`: il valore di una copia in quel momento, nella moneta di conto; vuoto = non definito (D6).
    - `valore_mercato` (D610, D632; revisione 0154): quanto valeva una copia **sul mercato** in quel momento, nel luogo
      dello scambio (il regno, i prezzi del luogo, la pressione; per una moneta il cambio). Fuori da uno scambio non c'è
      un luogo: è il valore. Vuoto = non definito, o un movimento scritto prima della 0154.
    - `scambio_id`: lo scambio di cui fa parte, se ce n'è uno.
    Solo app/registro.py la scrive."""
    __tablename__ = "movimento"
    __table_args__ = (
        CheckConstraint("quantita >= 1", name="quantita"),
        CheckConstraint(_in("causa", _CAUSE_MOVIMENTO), name="causa"),
        CheckConstraint("da_portatore_id IS NULL OR a_portatore_id IS NULL OR da_portatore_id <> a_portatore_id",
                        name="altro"),
        CheckConstraint("valore IS NULL OR valore >= 0", name="valore"),
        CheckConstraint("valore_mercato IS NULL OR valore_mercato >= 0", name="valore_mercato"),
        CheckConstraint("costo IS NULL OR costo >= 0", name="costo"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id"), index=True)
    quantita: Mapped[int] = mapped_column(Integer, nullable=False)
    da_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                        nullable=True, default=None, index=True)
    a_portatore_id: Mapped[int | None] = mapped_column(ForeignKey("portatore.id", ondelete="SET NULL"),
                                                       nullable=True, default=None, index=True)
    causa: Mapped[str] = mapped_column(String(12), nullable=False)
    valore: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    valore_mercato: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    scambio_id: Mapped[int | None] = mapped_column(ForeignKey("scambio.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    offerta_id: Mapped[int | None] = mapped_column(ForeignKey("offerta.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    scontro_id: Mapped[int | None] = mapped_column(ForeignKey("scontri.id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    incontro_id: Mapped[int | None] = mapped_column(ForeignKey("forge_entries.id", ondelete="SET NULL"),
                                                    nullable=True, default=None, index=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    missione_id: Mapped[int | None] = mapped_column(ForeignKey("missione.id", ondelete="SET NULL"), nullable=True,
                                                    default=None, index=True)
    voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id", ondelete="SET NULL"), nullable=True,
                                                default=None, index=True)
    autore_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
                                                  default=None)
    # D656 (revisione 0159): il lavoro che ha consumato o prodotto le copie, e quanto è costata una copia: i materiali che
    # escono con il loro costo, l'opera che entra con ciò che ci è entrato. Vuoto = non definito (D6)
    lavoro_id: Mapped[int | None] = mapped_column(ForeignKey("lavoro.id", ondelete="SET NULL"), nullable=True,
                                                  default=None, index=True)
    costo: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)


class CostoMedio(Base):
    """**Quanto è costato ciò che un portatore ha** (D610, D605-T; revisione 0154): per un oggetto, le copie dal costo
    noto (`copie`), quanto sono costate insieme (`costo`, nella moneta di conto) e le copie il cui costo non è definito
    (`ignote`, D6). **È una memoria**: si ricostruisce dal registro, nell'ordine di scrittura (`guadagno.ricostruisci`).
    Una riga senza copie non c'è. Solo app/guadagno.py la scrive."""
    __tablename__ = "costo_medio"
    __table_args__ = (CheckConstraint("copie >= 0 AND ignote >= 0 AND copie + ignote >= 1", name="copie"),
                      CheckConstraint("costo >= 0", name="costo"))
    portatore_id: Mapped[int] = mapped_column(ForeignKey("portatore.id", ondelete="CASCADE"), primary_key=True)
    oggetto_id: Mapped[int] = mapped_column(ForeignKey("oggetto.voce_id", ondelete="CASCADE"), primary_key=True,
                                            index=True)
    copie: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    costo: Mapped[float] = mapped_column(Float, nullable=False, default=0, server_default="0")
    ignote: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class VoceGuadagno(Base):
    """**Una voce del guadagno** (D610, D632; revisione 0154): una voce del catalogo (il guadagno del mercante, l'utile
    di bottega, il reddito…) che legge il registro di un portatore. `formula` è un dato (D412): un piccolo albero sulle
    grandezze del registro (`voci_guadagno.GRANDEZZE`); vuota = non definita (D6). `periodo_s` = quanto indietro guarda, in
    secondi di tempo di gioco (D15); vuoto = da sempre. `ordine` = il posto nell'elenco. Solo app/voci_guadagno.py la
    scrive."""
    __tablename__ = "voce_guadagno"
    __table_args__ = (CheckConstraint("periodo_s IS NULL OR periodo_s >= 1", name="periodo_s"),)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    formula: Mapped[Any] = mapped_column(JSON(none_as_null=True), nullable=True, default=None)
    periodo_s: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    voce: Mapped[Voce] = relationship(lazy="joined")


# ---------- I preset dei PNG (D515, revisione 0126; studio dei preset, docs/migrazione/STUDIO_PRESET_PNG.md) ----------

_MODI_PEZZO = ("aggiungi", "solo", "togli")


class Preset(Base):
    """**Un preset dei PNG** (D515): una voce del catalogo che compone per id pezzi che esistono già e che si applica
    a un PNG perché il Master la sceglie o perché il PNG sta nel suo ambito (`preset_ambito`). Un tipo solo (risposta 6):
    `aspetto_id` è un'etichetta facoltativa (Ruolo, Età, Razza, Regno…), un dato e non un tipo. `eredita_id`: il
    preset da cui prende tutto (un livello). `dati`: lo strato (scale, testi, atteggiamento, mestiere come testo) e i
    campi che il motore legge (anni, fascia di livello, longevità, stile dei nomi `nomi`…), nella forma di
    `app/png/dati.CAMPI_PRESET`. `fonti`: FONTE o PROPOSTA per percorso («rose.vuole», «livello»). Le rose e gli
    elenchi sono `preset_pezzo`. Solo app/preset.py la scrive."""
    __tablename__ = "preset"
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True)
    eredita_id: Mapped[int | None] = mapped_column(ForeignKey("preset.voce_id", ondelete="SET NULL"), nullable=True,
                                                   default=None, index=True)
    aspetto_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    dati: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    fonti: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    voce: Mapped[Voce] = relationship(foreign_keys=[voce_id], lazy="joined")


class PresetPezzo(Base):
    """**Un pezzo di un preset** (D515): una voce del catalogo che il preset porta a chi ne nasce, per id. Uno
    **spunto** in un elenco (`elenco`: una rosa come «vuole» o un elenco come «sa»; `modo`: aggiungi, solo, togli, come
    nei file di prima), un'**abilità** (il mestiere, `elenco` «mestiere», con la fascia di grado da 1 a 10), un oggetto
    (`quantita_min/max`) o uno status. Le righe di uno stesso `gruppo` sono una tabella di generazione: se ne pescano
    tante quante dice `dati.gruppi` del preset, con i pesi (`peso`); `probabilita` (0–100): la riga c'è solo con
    quella probabilità. `ordine`: l'ordine dell'elenco. Solo app/preset.py la scrive."""
    __tablename__ = "preset_pezzo"
    __table_args__ = (
        UniqueConstraint("preset_id", "elenco", "gruppo", "modo", "voce_id"),
        CheckConstraint(_in("modo", _MODI_PEZZO), name="modo"),
        CheckConstraint("(grado_min IS NULL OR (grado_min >= 1 AND grado_min <= 10)) AND "
                        "(grado_max IS NULL OR (grado_max >= 1 AND grado_max <= 10))", name="grado"),
        CheckConstraint("probabilita IS NULL OR (probabilita >= 0 AND probabilita <= 100)", name="probabilita"),
        CheckConstraint("peso IS NULL OR peso >= 0", name="peso"),
        CheckConstraint("(quantita_min IS NULL OR quantita_min >= 0) AND (quantita_max IS NULL OR quantita_max >= 0)",
                        name="quantita"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    preset_id: Mapped[int] = mapped_column(ForeignKey("preset.voce_id", ondelete="CASCADE"), index=True)
    voce_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), index=True)
    elenco: Mapped[str | None] = mapped_column(String(20), nullable=True, default=None)
    modo: Mapped[str] = mapped_column(String(10), nullable=False, default="aggiungi", server_default="aggiungi")
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    gruppo: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None)
    peso: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    probabilita: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    grado_min: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    grado_max: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    quantita_min: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    quantita_max: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)


class PresetAmbito(Base):
    """**Dove un preset si applica** (D515, studio §2.4): esattamente uno fra una voce del catalogo (una razza, un tipo
    di possedimento, un altro preset, un contesto, una specie…), un'organizzazione (`regno_id`) e un possedimento. Un
    preset con più righe si applica quando **tutte** valgono; fra due preset vince quello con più righe. Le righe che
    indicano un'organizzazione o un possedimento sono dati del mondo (come la concessione di una missione): non
    viaggiano nell'export del catalogo. Domani una colonna in più per un pezzo della mappa. Solo app/preset.py la
    scrive."""
    __tablename__ = "preset_ambito"
    __table_args__ = (
        CheckConstraint("(voce_id IS NOT NULL) + (regno_id IS NOT NULL) + (possedimento_id IS NOT NULL) = 1",
                        name="ambito"),
        UniqueConstraint("preset_id", "voce_id"),
        UniqueConstraint("preset_id", "regno_id"),
        UniqueConstraint("preset_id", "possedimento_id"),
        {"sqlite_autoincrement": True},
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    preset_id: Mapped[int] = mapped_column(ForeignKey("preset.voce_id", ondelete="CASCADE"), index=True)
    voce_id: Mapped[int | None] = mapped_column(ForeignKey("voce.id"), nullable=True, default=None, index=True)
    regno_id: Mapped[int | None] = mapped_column(ForeignKey("regno.voce_id", ondelete="CASCADE"), nullable=True,
                                                 default=None, index=True)
    possedimento_id: Mapped[int | None] = mapped_column(ForeignKey("possedimento.id", ondelete="CASCADE"),
                                                        nullable=True, default=None, index=True)


class NpcPreset(Base):
    """**Da quali preset è nato un PNG** (D515), per id e in ordine di applicazione. Stato del portatore. Solo
    app/preset.py la scrive."""
    __tablename__ = "npc_preset"
    npc_id: Mapped[int] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), primary_key=True)
    preset_id: Mapped[int] = mapped_column(ForeignKey("preset.voce_id", ondelete="CASCADE"), primary_key=True,
                                           index=True)
    ordine: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class NpcSpunto(Base):
    """**Gli spunti pescati per un PNG** (D515, risposta 11): il difetto, il tratto, ciò che vuole e teme…, per id,
    con l'elenco da cui vengono. Il testo della scheda resta quello che il Master riscrive. Solo app/preset.py la
    scrive."""
    __tablename__ = "npc_spunto"
    npc_id: Mapped[int] = mapped_column(ForeignKey("npcs.id", ondelete="CASCADE"), primary_key=True)
    elenco: Mapped[str] = mapped_column(String(20), primary_key=True)
    spunto_id: Mapped[int] = mapped_column(ForeignKey("voce.id"), primary_key=True, index=True)


registra(Portatore.__table__, pg=Character, npc=Npc, creatura=CreaturaIstanza)
registra_copie(OggettoIstanza)


# D590: le righe di un portatore che, in un PNG con più personalità, sono del corpo (in comune); ogni altra riga con un
# portatore (organizzazioni, missioni, seggi, luoghi…) è della singola personalità. Le manda al corpo app/portatore.py.
_DEL_CORPO = (StatusIstanza, OggettoIstanza, PgAbilita, PgClasse, PgRisorsa, PgStatistica, PgTalento, PgTitolo,
              Devozione, DonoStatistica, PassivaSpesa, RazzaEvento, Ricarica, TrattoScatto, UsoAbilita, Visione, Ricordo)
