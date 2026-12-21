"""Le missioni (D244–D284, revisioni 0060–0065; scelte tecniche 3850–3949). È **il solo modulo che legge e scrive** le
tabelle `missione*`: le rotte (routers/missioni.py), il diario (routers/journal.py), il tempo (app/tempo.py) e le
richieste (app/decisioni.py) passano da qui. Tutto per id, mai per nome.

**Definizione e partecipazione (D244).** Una missione è una definizione: titolo, difficoltà sulle 8 rarità
(necessaria, D275: una missione nasce con la sua rarità), livello consigliato, descrizione, allegati (entità per id), obiettivi e finali **modello**. Ogni titolare
che la prende (un PG, un gruppo, D125, o un regno, D310; le gilde arriveranno con la loro entità: `TITOLARI`) ha la sua
**partecipazione**:
all'apertura gli obiettivi e i finali modello si **copiano** nella partecipazione (come oggetto e copia), e da lì
vivono per conto loro: il Master ne aggiunge in corso d'opera (D245), li spunta, li rivela. Due limiti sulla
definizione: quante partecipazioni si possono chiudere con un finale che non è un fallimento (`max_chiusure`: la
taglia, una sola) e quante partecipazioni può avere lo stesso titolare (`max_per_titolare`: la chiamata alle armi non
si rifà). Vuoti = senza limite.

**Finali (D247, D248).** Un finale ha le sue condizioni (obiettivi della stessa partecipazione da spuntare), il suo
committente (un PG, un PNG, il Mondo o nessuno: D246), le ricompense probabili, ed è visibile o segreto come un
obiettivo. Anche il fallimento è un finale (`fallimento`). **Si chiude una partecipazione con un finale**
(`chiudi`) solo se le sue condizioni sono tutte spuntate e il finale non è scaduto: è il Master che chiude, perché alla
chiusura sceglie le ricompense vere (D252, D257). Un finale può proporre la missione successiva: chiuso, è un avviso
(«pronta la missione successiva») e il Master la apre, anche dopo averla ritoccata (`successiva`, D259).
Ogni finale può avere una scadenza in tempo di gioco, **un'ora dell'orologio della campagna** (D261, `scade_a`:
all'apertura l'ora di allora più la scadenza), uguale per tutti. Ogni volta che l'orologio si muove
(app/tempo.py, `avanza_orologio`) i finali la cui ora è passata sono scaduti (`_scadenze`): si chiude solo quel
finale; niente fallisce da solo. Il Master riceve gli avvisi (`avvisi`): finale scaduto, nessun finale aperto (più
evidente), committente morto o sparito (D249), missione successiva da confermare (D259).

**Chi conosce (D250, D266, D373).** Senza una riga di visione del Master (tabella `visione`, app/visione.py: la
missione, l'obiettivo o il finale come dato, grado esatto = conosce, nulla = non conosce) vale la regola di partenza: una missione la
conoscono i PG titolari di una sua partecipazione (il PG, o i PG membri del gruppo), il PG che l'ha aperta e, se è
pubblica, tutti; un obiettivo o un finale li conosce chi conosce la sua missione (modello) o chi è titolare della sua
partecipazione, ma uno segreto nessuno finché il Master non lo rivela. Una riga dice per un PG, o per i membri di un
gruppo, «conosce» o «non conosce» e vince sulla regola («tutti tranne lui»); quella del PG vince su quella del suo
gruppo. Al giocatore arriva solo ciò che conosce il PG con cui guarda (D371: niente unione; senza PG indicato il
suo primo PG, `pg_che_guarda`): il resto non si manda affatto.

**Chi incassa (D251).** All'apertura e alla chiusura si fotografano i membri del titolare (`missione_membro`). Se il
party di un gruppo è cambiato, alla chiusura il Master sceglie se incassano i membri all'apertura o quelli alla
chiusura (`incassano`). Ogni ricompensa è «per ciascuno» o «una sola» (al capogruppo del gruppo, app/gruppi.py).

**La missione di un regno (D310, D320–D322).** I membri di un regno titolare sono i PG suoi cittadini (D298): la
conoscono. Ciò che concede non va a loro ma a chi la sta facendo (D320): chi ne tiene una partecipazione sua (un PG,
un gruppo). La può chiudere chiunque, anche un PG straniero (D321): alla chiusura il Master indica il PG
(`chiude_pg_id`), che riceve ogni ricompensa, «per ciascuno» e «una sola». Chi siede in un seggio del regno che ne ha
la facoltà (D322, un dato del seggio) estende il mandato di una missione al regno (D274): la offre al regno, e
l'offerta la decide chi vi siede.

**Ricompense (D252, D262).** Le probabili sono un indizio (rarità, un testo, una voce del catalogo facoltativa). Alla
chiusura il Master sceglie quelle vere, e **quelle con una voce del catalogo arrivano davvero**: a ciascuno di chi
incassa, o una sola al capogruppo (o al PG titolare), con il `dai` del modulo di quel tipo di voce
(`richieste_catalogo.dai_voce`: la stessa strada di una richiesta accettata). Un testo resta un testo. Il resoconto
registra ciò che servirà alla valutazione: obiettivi fatti, segreti rivelati, finali scaduti, tempo impiegato, chi
incassa, che cosa è stato consegnato.

**Concessioni temporanee (D253, D264).** Una missione è una fonte di concessioni **fuori dal catalogo**
(`concessione.missione_id`, app/concessioni.py): le sue passive e i suoi status valgono per chi detiene una sua
partecipazione aperta (i membri del titolare, `titolari_aperti`), finché resta aperta (D124: «finché l'origine lo
mantiene»). Si aprono e si chiudono con la partecipazione (`_riallinea`). Un regno titolare non detiene (D320): ciò
che concede la sua partecipazione va a chi fa la stessa missione con una partecipazione sua.

**La storia (D263).** Eliminati la missione, il PG o il gruppo, le partecipazioni chiuse restano con i nomi di
allora; le aperte se ne vanno con loro (`titolare_eliminato`, `elimina`).

**Condividere (D267, D274).** Chi ha accesso a una partecipazione (un PG titolare o il PG committente di un suo
finale) la offre al PG di un altro giocatore o a un gruppo (`condividi`), con il suo progresso o da capo; il
destinatario la accetta e ha la sua partecipazione, copiata da quella condivisa: un segreto resta un segreto, e chi
riceve conosce ciò che conosce chi condivide (`accetta_offerta`). Il regno è un destinatario (D274, D310): l'offerta la
fa e la decide chi siede in un suo seggio. Il PNG immortale come destinatario è un contratto (`DESTINATARI`).

**Il committente sa ciò che gli viene riferito (D279).** Il PG committente non vede le spunte dal vivo della
partecipazione che giudica: chi la tiene gli manda un report (`manda_report`: la fotografia degli obiettivi che
conosce e una nota), e il committente vede quello stato (`riferita`); condividendo «con il progresso» dà quello
di ciò che i report gli hanno riferito (D285: per ogni obiettivo l'ultimo che ne parla). Un'offerta a un gruppo la decide il capogruppo (D278, `decidono_per_gruppo`). Una missione che
conosce, il giocatore se la prende da sé, entro i limiti (D280, `prendi`).

**Gli immortali (D271).** Le missioni sono il meta-gioco dei giocatori dell'MMO: le vede, le incassa e riceve ciò
che concedono solo un immortale (`immortale`: oggi un PG; il PNG immortale è un contratto).

**L'orologio (D268–D270).** Le scadenze si leggono dall'ora della campagna nei due versi (`_all_orologio`): avanti
scadono, indietro (il Master regola l'orologio, «Annulla» di uno scontro) si riaprono, solo nelle partecipazioni
aperte. `scadenze_attraversate` è l'avviso del Master che regola l'orologio.

**Una sola partecipazione come fonte (D273).** Accanto alla missione, una partecipazione concede solo ai suoi
titolari finché è aperta (`concessione.partecipazione_id`, tipo di fonte `partecipazione`).

**Chi propone (D254).** Il giocatore propone una missione per un suo PG con una richiesta di decisione `missione`,
con la sua rarità (D275); il Master la accetta (anche modificata, e senza rarità non la accetta): la missione nasce con origine il PG, con una partecipazione aperta per lui,
e il Master la struttura (obiettivi, finali).

Le scritture sono solo del Master (D246); il giocatore legge ciò che conosce e propone. Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import delete, event, func, or_, select, update
from sqlalchemy.orm import Session, object_session

from . import attori
from .portatore import e_portatore
from . import portatore as PT
from . import concessioni as CN
from . import accesso, decisioni, gruppi, inneschi, registro, rules, sessioni
from . import organizzazioni as OR
from . import reputazione as RP
from . import regni as RG
from . import status_istanze as SI
from . import visione as V
from .png import archivio
from .models import (Character, CreaturaIstanza, Missione, MissioneAllegato, MissioneReputazione,
                     MissioneCondizione, MissioneFinale, MissioneMembro, MissioneObiettivo,
                     MissioneOfferta, MissioneOffertaPng, MissionePartecipazione, MissioneReport,
                     MissioneRicompensa, Npc, Regno,
                     Ticket, User, Visione, Voce)

TITOLO_MAX = 120
TESTO_MAX = 300
DESCRIZIONE_MAX = 5000
NOTA_MAX = 200
RICOMPENSA_MAX = 200
RIGHE_MAX = 50
LIMITE_MAX = 999
LIVELLO_MAX = 10000
QUANTITA_MAX = 10 ** 6
SCADENZA_MAX = 100 * 365 * 24 * 3600  # cento anni di gioco, in secondi
EXP_MAX = 100_000  # D509: come «Dai EXP» (D502), un tetto contro i refusi, non una regola del gioco
TIPO_DECISIONE = "missione"
TIPO_PASSO = "passo_missione"  # D558: il passo che il giocatore dice fatto
APERTA, CHIUSA = "aperta", "chiusa"
TIPO_FONTE = "missione"  # D264: il tipo di fonte di concessioni fuori dal catalogo (app/concessioni.py)
TIPO_FONTE_PARTECIPAZIONE = "partecipazione"  # D273: una sola partecipazione come fonte, accanto alla missione


class MissioneNonValida(ValueError):
    """Dati non ammessi (422)."""


class MissioneNonTrovata(LookupError):
    """La missione, la partecipazione, l'obiettivo o il finale non c'è (404)."""


class MissioneInConflitto(ValueError):
    """Si può fare, ma non adesso: un limite raggiunto, una condizione non spuntata, una partecipazione chiusa (409)."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ora_gioco(db: Session) -> int:
    """L'ora dell'orologio della campagna (D261), da app/tempo.py."""
    from . import tempo  # import locale: il tempo carica le missioni per la reazione all'orologio
    return tempo.ora_di_gioco(db)


def _ora_della(db: Session, p: MissionePartecipazione | None, orologio: int | None = None) -> int:
    """**L'ora a cui si leggono le scadenze di una partecipazione** (D482): il presente del PG che la tiene (D468);
    per un'organizzazione (o un modello), l'orologio della campagna. `orologio` = l'ora della campagna già letta."""
    if p is not None and p.pg_id is not None:
        from . import presenti  # import locale: presenti legge l'orologio
        ora = presenti.presente_di_id(db, p.pg_id)
        if ora is not None:
            return ora
    return _ora_gioco(db) if orologio is None else orologio


def _calendario(db: Session, secondi: int | None) -> dict | None:
    """Un'ora di gioco letta dai calendari (D261, D380: app/tempo.py, `calendario`)."""
    from . import tempo
    return tempo.calendario(db, secondi) if secondi is not None else None


# ---------------------------------------------------------------- i dati in ingresso (le rotte li validano)

class Rif(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int


class AllegatoIn(BaseModel):
    """Un'entità allegata (D244): un PG, un PNG, l'esemplare di una creatura o una voce del catalogo, per id."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura", "voce"]
    id: int
    nota: str = Field("", max_length=NOTA_MAX)


class OrigineIn(BaseModel):
    """Chi ha aperto la missione: un PG, un PNG, o il Mondo (senza id)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura", "mondo"]
    id: int | None = None


class CommittenteIn(BaseModel):
    """Chi giudica (D246): un PG, un PNG, il Mondo o nessuno (gli ultimi due senza id)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura", "mondo", "nessuno"]
    id: int | None = None


class RicompensaIn(BaseModel):
    """Una ricompensa: un testo e/o una voce del catalogo (che cosa è lo dice la voce), la rarità, la quantità, e se
    va a ciascuno o è una sola (D251)."""
    model_config = ConfigDict(extra="forbid")
    testo: str = Field("", max_length=RICOMPENSA_MAX)
    voce_id: int | None = None
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    quantita: int | None = Field(None, ge=1, le=QUANTITA_MAX)
    per_ciascuno: bool = True
    # D272: per una voce che dura (uno status), quanto dura; vuota = la durata suggerita dalla voce del catalogo
    durata_s: int | None = Field(None, ge=1, le=SCADENZA_MAX)
    # D342: la voce si **toglie** a chi incassa invece di darla (uno status, con i suoi derivati: una maledizione)
    toglie: bool = False


class MissioneIn(BaseModel):
    """La definizione. `rarita` è necessaria (D275): lo schema la lascia facoltativa solo perché il rifiuto (422) dica
    che cosa manca con parole sue."""
    model_config = ConfigDict(extra="forbid")
    titolo: str = Field(min_length=1, max_length=TITOLO_MAX)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    livello_consigliato: int | None = Field(None, ge=1, le=LIVELLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    origine: OrigineIn | None = None  # vuota = il Mondo
    max_chiusure: int | None = Field(None, ge=1, le=LIMITE_MAX)
    max_per_titolare: int | None = Field(None, ge=1, le=LIMITE_MAX)
    pubblica: bool = False
    allegati: list[AllegatoIn] = Field(default_factory=list, max_length=RIGHE_MAX)


class MissioneModifica(BaseModel):
    """Cambiano solo i campi indicati; `allegati` è l'elenco intero."""
    model_config = ConfigDict(extra="forbid")
    titolo: str | None = Field(None, min_length=1, max_length=TITOLO_MAX)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    livello_consigliato: int | None = Field(None, ge=1, le=LIVELLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    origine: OrigineIn | None = None
    max_chiusure: int | None = Field(None, ge=1, le=LIMITE_MAX)
    max_per_titolare: int | None = Field(None, ge=1, le=LIMITE_MAX)
    pubblica: bool | None = None
    allegati: list[AllegatoIn] | None = Field(None, max_length=RIGHE_MAX)


class TitolareIn(BaseModel):
    """Il titolare di una partecipazione: un PG, un gruppo (D244, D125) o un regno (D310)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "gruppo", "regno"]
    id: int


# Chi può essere titolare di una partecipazione: {tipo: (modello, colonna di missione_partecipazione)}. D332
# (revisione 0070): un gruppo, una gilda, un regno sono la stessa entità, un'organizzazione (`regno_id`); «gruppo» e
# «regno» restano le due parole delle rotte di sempre (`organizzazioni.etichetta`), con la stessa colonna.
TITOLARI = {"pg": (Character, "pg_id"), "gruppo": (Regno, "regno_id"), "regno": (Regno, "regno_id")}


class AperturaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titolare: TitolareIn
    incassano: Literal["apertura", "chiusura"] | None = None


class ReputazioneIn(BaseModel):
    """D335: reputazione data (`valore` > 0) o tolta (< 0) a chi incassa, verso il committente del finale
    (`verso` = «committente») o verso un'entità (`npc`, `dio`, `organizzazione`, con `id`)."""
    model_config = ConfigDict(extra="forbid")
    verso: Literal["committente", "npc", "dio", "organizzazione", "regno", "gruppo"]
    id: int | None = None
    valore: int = Field(ge=-1_000_000, le=1_000_000)


class ObiettivoIn(BaseModel):
    """Un obiettivo di una missione (modello) o di una partecipazione (esattamente uno dei due)."""
    model_config = ConfigDict(extra="forbid")
    missione_id: int | None = None
    partecipazione_id: int | None = None
    testo: str = Field(min_length=1, max_length=TESTO_MAX)
    conteggio_totale: int | None = Field(None, ge=1, le=QUANTITA_MAX)
    conteggio: int = Field(0, ge=0, le=QUANTITA_MAX)
    segreto: bool = False
    reputazione: list[ReputazioneIn] = Field(default_factory=list, max_length=RIGHE_MAX)


class ObiettivoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    testo: str | None = Field(None, min_length=1, max_length=TESTO_MAX)
    conteggio_totale: int | None = Field(None, ge=1, le=QUANTITA_MAX)
    conteggio: int | None = Field(None, ge=0, le=QUANTITA_MAX)
    spuntato: bool | None = None
    rivelato: bool | None = None
    ordine: int | None = Field(None, ge=0, le=RIGHE_MAX * 10)
    reputazione: list[ReputazioneIn] | None = Field(None, max_length=RIGHE_MAX)


class FinaleIn(BaseModel):
    """Un finale di una missione (modello) o di una partecipazione (esattamente uno dei due). `condizioni` = id
    degli obiettivi dello stesso proprietario che lo chiudono."""
    model_config = ConfigDict(extra="forbid")
    missione_id: int | None = None
    partecipazione_id: int | None = None
    titolo: str = Field(min_length=1, max_length=TITOLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    fallimento: bool = False
    committente: CommittenteIn | None = None  # vuoto = nessuno
    segreto: bool = False
    scadenza_s: int | None = Field(None, ge=1, le=SCADENZA_MAX)
    apre_missione_id: int | None = None
    condizioni: list[int] = Field(default_factory=list, max_length=RIGHE_MAX)
    ricompense: list[RicompensaIn] = Field(default_factory=list, max_length=RIGHE_MAX)
    reputazione: list[ReputazioneIn] = Field(default_factory=list, max_length=RIGHE_MAX)
    # D509: l'EXP del finale, in % di un livello, intera a ogni PG che incassa; vuota o 0 = nessuna
    exp_pct: float | None = Field(None, ge=0, le=EXP_MAX, allow_inf_nan=False)


class FinaleModifica(BaseModel):
    """Cambiano solo i campi indicati. `secondi_rimasti`: il Master corregge il tempo che resta (in una
    partecipazione: la scadenza diventa l'ora di adesso più questi secondi, D261); `scadenza_vista`: ha visto
    l'avviso del finale scaduto."""
    model_config = ConfigDict(extra="forbid")
    titolo: str | None = Field(None, min_length=1, max_length=TITOLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    fallimento: bool | None = None
    committente: CommittenteIn | None = None
    rivelato: bool | None = None
    scadenza_s: int | None = Field(None, ge=1, le=SCADENZA_MAX)
    secondi_rimasti: int | None = Field(None, ge=0, le=SCADENZA_MAX)
    scadenza_vista: bool | None = None
    apre_missione_id: int | None = None
    condizioni: list[int] | None = Field(None, max_length=RIGHE_MAX)
    ricompense: list[RicompensaIn] | None = Field(None, max_length=RIGHE_MAX)
    reputazione: list[ReputazioneIn] | None = Field(None, max_length=RIGHE_MAX)
    ordine: int | None = Field(None, ge=0, le=RIGHE_MAX * 10)
    exp_pct: float | None = Field(None, ge=0, le=EXP_MAX, allow_inf_nan=False)  # D509


class ObiettivoApertoIn(BaseModel):
    """D509: alla chiusura, che cosa succede a un obiettivo rimasto aperto: resta non fatto nella storia
    (`non_fatto`, come prima), è fatto (`fatto`: si spunta prima di guardare le condizioni del finale), o va in una
    missione nuova (`nuova`)."""
    model_config = ConfigDict(extra="forbid")
    obiettivo_id: int
    esito: Literal["non_fatto", "fatto", "nuova"]


class ChiusuraIn(BaseModel):
    """La chiusura con un finale (D247, D251, D252): chi incassa (solo per un gruppo il cui party è cambiato) e le
    ricompense vere scelte dal Master. D509: `exp_pct` = l'EXP vera, intera a ogni PG che incassa (vuota = quella del
    finale; 0 = nessuna); `obiettivi_aperti` = il destino degli obiettivi rimasti aperti (chi non è detto resta non
    fatto); `apri_nuova` = la missione nuova degli obiettivi spostati si apre subito per lo stesso titolare."""
    model_config = ConfigDict(extra="forbid")
    finale_id: int
    incassano: Literal["apertura", "chiusura"] | None = None
    chiude_pg_id: int | None = None  # D310: per una missione di un regno, il PG che la chiude (e incassa)
    ricompense: list[RicompensaIn] = Field(default_factory=list, max_length=RIGHE_MAX)
    exp_pct: float | None = Field(None, ge=0, le=EXP_MAX, allow_inf_nan=False)
    obiettivi_aperti: list[ObiettivoApertoIn] = Field(default_factory=list, max_length=RIGHE_MAX)
    apri_nuova: bool = True


class ConoscenzaIn(BaseModel):
    """Il PG (`pg_id`), o i membri di un gruppo (`gruppo_id`, D266: uno dei due), conoscono (vero) o non conoscono
    (falso) una missione, un obiettivo o un finale (esattamente uno); null = torna la regola di partenza (D250)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int | None = None
    gruppo_id: int | None = None
    missione_id: int | None = None
    obiettivo_id: int | None = None
    finale_id: int | None = None
    conosce: bool | None


class SuccessivaIn(BaseModel):
    """La missione successiva proposta dal finale raggiunto (D259): il Master la apre per lo stesso titolare
    (`apri` vero, con chi incassa per un gruppo) o la scarta (falso)."""
    model_config = ConfigDict(extra="forbid")
    apri: bool
    incassano: Literal["apertura", "chiusura"] | None = None


class ConcessioniIn(BaseModel):
    """Ciò che una missione concede finché è aperta (D253, D264): le righe come per ogni fonte (`concessioni`,
    l'elenco intero) e/o dei bonus da cui nascono le passive (`bonus`), come nell'editor di una fonte. Sempre
    vincolate: valgono solo finché la partecipazione è aperta (D124)."""
    model_config = ConfigDict(extra="forbid")
    concessioni: list[CN.RigaIn] | None = Field(None, max_length=CN.MAX_RIGHE)
    bonus: list[CN.BonusIn] | None = Field(None, max_length=CN.MAX_BONUS)


class CondivisioneIn(BaseModel):
    """D267, D274: il PG del giocatore (`da_pg_id`: titolare, membro del gruppo titolare o committente di un finale
    della partecipazione) la offre al PG di un altro giocatore (`a_pg_id`), a un gruppo (`a_gruppo_id`) o al regno in
    un cui seggio siede (`a_regno_id`, D274, D310): uno solo. `con_progresso`: chi riceve parte dagli obiettivi di questa partecipazione com'erano all'accettazione;
    falso (predefinito) = da capo."""
    model_config = ConfigDict(extra="forbid")
    da_pg_id: int
    a_pg_id: int | None = None
    a_gruppo_id: int | None = None
    a_regno_id: int | None = None
    con_progresso: bool = False


REPORT_NOTA_MAX = 2000


class ReportIn(BaseModel):
    """D279: il PG del giocatore che tiene la partecipazione (`da_pg_id`) riferisce al PG committente di un suo finale
    (`a_pg_id`; vuoto = l'unico committente PG dei finali che conosce) come sta andando, con una nota."""
    model_config = ConfigDict(extra="forbid")
    da_pg_id: int
    a_pg_id: int | None = None
    nota: str = Field("", max_length=REPORT_NOTA_MAX)
    # D285: gli obiettivi che riferisce (fra quelli che conosce); vuoto = tutti. Ciò che tace il committente non lo sa
    # da questo report; mentire non si può: le spunte riferite sono quelle vere.
    obiettivi: list[int] | None = None


class PresaIn(BaseModel):
    """D280: il giocatore prende da sé una missione che conosce: per il suo PG (`pg_id`) o, con `per_gruppo`, per il
    gruppo di quel PG (se ne decide lui per il gruppo, D278: il capogruppo, o chiunque se il gruppo non ne ha uno)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    per_gruppo: bool = False


class OffertaPngIn(BaseModel):
    """D509: il Master offre la missione al PG `a_pg_id` da parte del PNG `da_npc_id`, con una nota."""
    model_config = ConfigDict(extra="forbid")
    a_pg_id: int
    da_npc_id: int
    nota: str = Field("", max_length=TESTO_MAX)


# ---------------------------------------------------------------- lettura

def missione(db: Session, mid: int) -> Missione:
    m = accesso.per_id(db, Missione, mid)
    if m is None:
        raise MissioneNonTrovata("Missione non trovata.")
    return m


def partecipazione(db: Session, pid: int) -> MissionePartecipazione:
    p = accesso.per_id(db, MissionePartecipazione, pid)
    if p is None:
        raise MissioneNonTrovata("Partecipazione non trovata.")
    return p


def obiettivo(db: Session, oid: int) -> MissioneObiettivo:
    o = accesso.per_id(db, MissioneObiettivo, oid)
    if o is None:
        raise MissioneNonTrovata("Obiettivo non trovato.")
    return o


def finale(db: Session, fid: int) -> MissioneFinale:
    f = accesso.per_id(db, MissioneFinale, fid)
    if f is None:
        raise MissioneNonTrovata("Finale non trovato.")
    return f


def tutte(db: Session) -> list[Missione]:
    return list(db.scalars(select(Missione).order_by(Missione.id)))


def partecipazioni(db: Session, m: Missione) -> list[MissionePartecipazione]:
    return list(db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.missione_id == m.id)
                           .order_by(MissionePartecipazione.id)))


def obiettivi_di(db: Session, *, missione_id: int | None = None, partecipazione_id: int | None = None
                 ) -> list[MissioneObiettivo]:
    col = MissioneObiettivo.missione_id if missione_id is not None else MissioneObiettivo.partecipazione_id
    return list(db.scalars(select(MissioneObiettivo).where(col == (missione_id if missione_id is not None
                                                                   else partecipazione_id))
                           .order_by(MissioneObiettivo.ordine, MissioneObiettivo.id)))


def finali_di(db: Session, *, missione_id: int | None = None, partecipazione_id: int | None = None
              ) -> list[MissioneFinale]:
    col = MissioneFinale.missione_id if missione_id is not None else MissioneFinale.partecipazione_id
    return list(db.scalars(select(MissioneFinale).where(col == (missione_id if missione_id is not None
                                                                else partecipazione_id))
                           .order_by(MissioneFinale.ordine, MissioneFinale.id)))


def _condizioni(db: Session, f: MissioneFinale) -> list[MissioneObiettivo]:
    return list(db.scalars(select(MissioneObiettivo).join(MissioneCondizione,
                                                          MissioneCondizione.obiettivo_id == MissioneObiettivo.id)
                           .where(MissioneCondizione.finale_id == f.id).order_by(MissioneObiettivo.ordine,
                                                                                 MissioneObiettivo.id)))


def _ricompense(db: Session, *, finale_id: int | None = None, partecipazione_id: int | None = None
                ) -> list[MissioneRicompensa]:
    col = MissioneRicompensa.finale_id if finale_id is not None else MissioneRicompensa.partecipazione_id
    return list(db.scalars(select(MissioneRicompensa).where(col == (finale_id if finale_id is not None
                                                                    else partecipazione_id))
                           .order_by(MissioneRicompensa.ordine, MissioneRicompensa.id)))


def _allegati(db: Session, m: Missione) -> list[MissioneAllegato]:
    return list(db.scalars(select(MissioneAllegato).where(MissioneAllegato.missione_id == m.id)
                           .order_by(MissioneAllegato.ordine, MissioneAllegato.id)))


def chi_tiene(db: Session, p: MissionePartecipazione) -> tuple[str, int] | tuple[None, None]:
    """(tipo, id) del titolare di una partecipazione (`TITOLARI`: «pg», o la parola dell'organizzazione); (None,
    None) se non c'è più (D263)."""
    if p.pg_id is not None:
        return "pg", p.pg_id
    if p.regno_id is not None:
        r = db.get(Regno, p.regno_id)
        return (OR.etichetta(db, r), p.regno_id) if r is not None else (None, None)
    return None, None


def titolare(db: Session, p: MissionePartecipazione) -> Character | Regno | None:
    """Il PG o l'organizzazione titolare (un gruppo, una gilda, un regno); None per una partecipazione chiusa il cui
    titolare non c'è più (D263)."""
    tipo, tid = chi_tiene(db, p)
    return db.get(TITOLARI[tipo][0], tid) if tipo is not None else None


def _org(db: Session, p: MissionePartecipazione) -> Regno | None:
    return db.get(Regno, p.regno_id) if p.regno_id is not None else None


def _chi_chiude(db: Session, p: MissionePartecipazione) -> bool:
    """D310, D320, D321: il titolare è un'organizzazione il cui tipo ha il pezzo `incassa_chi_chiude` (un regno): la
    incassa chi la chiude e ciò che concede va a chi la fa, non ai suoi membri."""
    return OR.ha(db, _org(db, p), OR.INCASSA_CHI_CHIUDE)


def _incassano_i_membri(db: Session, p: MissionePartecipazione) -> bool:
    """D251: il titolare è un'organizzazione i cui membri incassano (un gruppo, una gilda): solo per lei si sceglie
    se incassano i membri all'apertura o alla chiusura, e una ricompensa «una sola» va al capo."""
    return p.regno_id is not None and not _chi_chiude(db, p)


def membri_del_titolare(db: Session, p: MissionePartecipazione) -> list:
    """I portatori del titolare adesso: il PG, o chi fa parte dell'organizzazione (i membri, PG, PNG ed esemplari, e
    i PG cittadini se il suo tipo dà la cittadinanza: `organizzazioni.partecipanti`)."""
    t = titolare(db, p)
    if t is None:
        return []
    return [t] if isinstance(t, Character) else OR.partecipanti(db, t)


def immortale(x) -> bool:
    """**Chi è un immortale** (D271): un giocatore dell'MMO, per cui le missioni sono meta-gioco. Solo un immortale le
    vede (il giocatore le legge attraverso i suoi PG), le incassa e riceve ciò che concedono. Oggi sono i PG.
    **Contratto: il PNG immortale** (un PNG che è un giocatore). Entrerà qui, con il dato che lo dice (oggi non c'è
    nessuna colonna), e chi chiede «è un immortale?» (chi incassa, chi riceve le concessioni, a chi si condivide) lo
    seguirà senza altri cambi. Per un PNG del mondo, anche membro di un gruppo titolare, una missione è un incarico
    con un mandato e nulla più."""
    return isinstance(x, Character)


def _chiave_immortale(db: Session, k: dict) -> bool:
    """`immortale` per un membro come lo dicono l'istantanea o `gruppi.chiave_api` ({tipo, id}). Chi non c'è più
    (D263) resta com'era registrato: non si sa più chi fosse, e una consegna non gli arriva comunque."""
    modello = PT.MODELLI.get(k.get("tipo"))
    if modello is None or k.get("id") is None:
        return k.get("tipo") == "assente"
    x = db.get(modello, k["id"])
    return x is not None and immortale(x)


def _nome_titolare(t) -> str:
    if t is None:
        return ""
    return (t.name if isinstance(t, Character) else t.voce.nome)[:TITOLO_MAX]


def titolari_aperti(db: Session, m: Missione) -> list:
    """Chi detiene la missione adesso (D253): i membri dei titolari delle sue partecipazioni aperte, una volta sola.
    È ciò che la missione dice alle concessioni come fonte (`_detentori`). **Chi la sta facendo** (D320): un regno
    titolare non detiene, e i suoi cittadini nemmeno; la detiene chi ne tiene una partecipazione sua (PG o gruppo)."""
    out, visti = [], set()
    for p in partecipazioni(db, m):
        if p.stato != APERTA or _chi_chiude(db, p):
            continue
        for x in membri_del_titolare(db, p):
            k = (type(x), x.id)
            if k not in visti:
                visti.add(k)
                out.append(x)
    return out


def _chiusure_riuscite(db: Session, m: Missione, tranne: int | None = None, fino_a: str | None = None) -> int:
    """Quante partecipazioni sono chiuse con un finale che non è un fallimento (il limite `max_chiusure`); `fino_a` =
    solo quelle chiuse entro quell'ora vera (D525: la missione ferma al rifiuto)."""
    q = (select(func.count()).select_from(MissionePartecipazione)
         .join(MissioneFinale, MissioneFinale.partecipazione_id == MissionePartecipazione.id)
         .where(MissionePartecipazione.missione_id == m.id, MissionePartecipazione.stato == CHIUSA,
                MissioneFinale.raggiunto_at.is_not(None), MissioneFinale.fallimento.is_(False)))
    if tranne is not None:
        q = q.where(MissionePartecipazione.id != tranne)
    if fino_a is not None:
        q = q.where(MissionePartecipazione.chiusa_at <= fino_a)
    return db.scalar(q) or 0


def _partecipazioni_del(db: Session, m: Missione, t: TitolareIn) -> int:
    col = getattr(MissionePartecipazione, TITOLARI[t.tipo][1])
    return db.scalar(select(func.count()).select_from(MissionePartecipazione)
                     .where(MissionePartecipazione.missione_id == m.id, col == t.id)) or 0


# ---------------------------------------------------------------- chi conosce (D250)

class _Lettore:
    """Le domande «questo PG conosce…?» per un insieme di PG, con le organizzazioni di ognuno (quelle di cui è membro
    e quella di cui è cittadino, D298, D332) lette una volta."""

    def __init__(self, db: Session, pgs: list[Character]):
        self.db, self.pgs = db, pgs
        ids = [pg.id for pg in pgs]
        self.org = OR.ids_di(db, ids)
        for pg in pgs:
            if pg.cittadinanza_id is not None:
                self.org.setdefault(pg.id, set()).add(pg.cittadinanza_id)
        # D373: le righe del Master stanno nella visione; un lettore per PG, letto una volta
        self.vis = {pg.id: V.Lettore(db, pg) for pg in pgs}
        # D509: le missioni offerte da un PNG ancora da decidere: chi la riceve la conosce. {pg_id: {missioni}}
        self.offerte_png: dict[int, set[int]] = {}
        if ids:
            for mid, pid in db.execute(select(MissioneOffertaPng.missione_id, MissioneOffertaPng.a_pg_id).where(
                    MissioneOffertaPng.a_pg_id.in_(ids), MissioneOffertaPng.stato == "aperta")).all():
                self.offerte_png.setdefault(pid, set()).add(mid)
        # D525: le missioni offerte da un PNG e rifiutate: chi l'ha rifiutata la conosce, ferma a com'era all'ultimo
        # rifiuto (`fermo`). {pg_id: {missione: decisa_at}}; D527: e l'istantanea salvata allora
        self.rifiutate: dict[int, dict[int, str]] = {}
        self.istantanee: dict[tuple[int, int], dict | None] = {}
        if ids:
            for mid, pid, at, ist in db.execute(select(
                    MissioneOffertaPng.missione_id, MissioneOffertaPng.a_pg_id, MissioneOffertaPng.decisa_at,
                    MissioneOffertaPng.istantanea).where(
                    MissioneOffertaPng.a_pg_id.in_(ids), MissioneOffertaPng.stato == "rifiutata")
                    .order_by(MissioneOffertaPng.id)).all():
                vista = self.rifiutate.setdefault(pid, {})
                if (at or "") >= (vista.get(mid) or ""):  # l'ultimo rifiuto
                    vista[mid], self.istantanee[pid, mid] = at or "", ist
        # D274: il PG committente di un finale ha accesso a ciò che giudica: la missione (un finale del modello o di
        # una partecipazione) e la partecipazione di cui è committente. {pg_id: {missioni}}, {pg_id: {partecipazioni}}
        self.committente_m: dict[int, set[int]] = {}
        self.committente_p: dict[int, set[int]] = {}
        if ids:
            for f, mid in db.execute(select(MissioneFinale, MissionePartecipazione.missione_id).outerjoin(
                    MissionePartecipazione, MissionePartecipazione.id == MissioneFinale.partecipazione_id)
                    .where(MissioneFinale.committente_pg_id.in_(ids))).all():
                m_id = f.missione_id if f.missione_id is not None else mid
                if m_id is not None:
                    self.committente_m.setdefault(f.committente_pg_id, set()).add(m_id)
                if f.partecipazione_id is not None:
                    self.committente_p.setdefault(f.committente_pg_id, set()).add(f.partecipazione_id)

    def committente(self, pg: Character, p: MissionePartecipazione) -> bool:
        """D274: il PG è committente di un finale della partecipazione (la giudica: ci ha accesso)."""
        return p.id in self.committente_p.get(pg.id, ())

    def accede(self, pg: Character, p: MissionePartecipazione) -> bool:
        """Il PG ha accesso alla partecipazione: la tiene, o ne è committente (D274)."""
        return self.tiene(pg, p) or self.committente(pg, p)

    def riga(self, chiave: str, eid: int, pg: Character) -> bool | None:
        """La riga del Master che vale per il PG (D250, D266, D373: una visione): la sua; altrimenti quelle delle sue
        organizzazioni (basta che una dica «conosce»); None = la regola."""
        el = self.db.get(_ELEMENTI[chiave], eid)
        if el is None:
            return None
        let = self.vis.get(pg.id) or self.vis.setdefault(pg.id, V.Lettore(self.db, pg))
        g = let.del_master(el)
        return None if g is None else g >= V.ESATTO

    def tiene(self, pg: Character, p: MissionePartecipazione) -> bool:
        """Il PG è (o è fra) il titolare della partecipazione, adesso: il PG, un membro dell'organizzazione o un suo
        cittadino (D310, D332)."""
        return p.pg_id == pg.id or (p.regno_id is not None and p.regno_id in self.org.get(pg.id, ()))

    def _dal_vivo(self, pg: Character, m: Missione) -> bool | None:
        """Il PG conosce la missione com'è adesso (True), il Master gliela nega (False), oppure nessuna via lo dice
        (None: resta il rifiuto, D525)."""
        if m.id in self.offerte_png.get(pg.id, ()):  # D509: un'offerta aperta la fa conoscere
            return True
        r = self.riga("missione_id", m.id, pg)
        if r is not None:
            return r
        if m.pubblica or m.origine_pg_id == pg.id or m.id in self.committente_m.get(pg.id, ()):
            return True
        return True if any(self.tiene(pg, p) for p in partecipazioni(self.db, m)) else None

    def conosce_missione(self, pg: Character, m: Missione) -> bool:
        v = self._dal_vivo(pg, m)
        if v is not None:
            return v
        return m.id in self.rifiutate.get(pg.id, {})  # D525: chi l'ha rifiutata la conosce ancora

    def fermo(self, m: Missione) -> str | None:
        """**D525: la missione è conosciuta solo per un rifiuto**: l'ora vera dell'ultimo rifiuto, a cui chi guarda la
        vede ferma (nessun PG che guarda la conosce per un'altra via); None = la vede com'è adesso."""
        quando = []
        for pg in self.pgs:
            v = self._dal_vivo(pg, m)
            if v:
                return None
            if v is None and m.id in self.rifiutate.get(pg.id, {}):
                quando.append(self.rifiutate[pg.id][m.id])
        return max(quando) if quando else None

    def istantanea(self, m: Missione) -> dict | None:
        """D527: la missione com'era all'ultimo rifiuto, per chi la vede ferma (`fermo`); None = il rifiuto è di prima
        che si salvasse."""
        ultimo = max(((self.rifiutate[pg.id][m.id], pg.id) for pg in self.pgs
                      if m.id in self.rifiutate.get(pg.id, {}) and self._dal_vivo(pg, m) is None), default=None)
        return self.istantanee.get((ultimo[1], m.id)) if ultimo is not None else None

    def fermi(self, chiave: str, salvati: list[dict], vivi: list, api) -> list[dict]:
        """D527: gli obiettivi o i finali di un'istantanea (`salvati`), tranne dove il Master ha scritto una riga per
        chi guarda: «conosce» mostra l'elemento com'è adesso (`api`), «non conosce» lo toglie."""
        righe = {el.id: [self.riga(chiave, el.id, pg) for pg in self.pgs] for el in vivi}
        mostrati = {el.id: api(el) for el in vivi if True in righe[el.id]}
        tolti = {i for i, rr in righe.items() if rr and all(r is False for r in rr)}
        noti = {x["id"] for x in salvati}
        return ([mostrati.get(x["id"], x) for x in salvati if x["id"] not in tolti]
                + [x for i, x in mostrati.items() if i not in noti])

    def noto_al(self, chiave: str, el, fermo: str | None) -> bool:
        """D525: un obiettivo o un finale com'era al rifiuto (`fermo`): non c'è se è nato dopo (`creato_at`, dove la
        tabella lo scrive), resta segreto se è stato rivelato dopo. Una riga del Master per chi guarda vince."""
        if fermo is None or any(self.riga(chiave, el.id, pg) is not None for pg in self.pgs):
            return True
        if (getattr(el, "creato_at", "") or "") > fermo:
            return False
        return not (el.segreto and (el.rivelato_at or "") > fermo)

    def per_riga(self, pg: Character, chiave: str, el) -> bool | None:
        """Un obiettivo o un finale (D250): la riga di chi conosce vince; senza riga, uno segreto non rivelato non lo
        conosce nessuno. None = nessuna delle due dice: decide chi chiede (`_conosce_elemento`, `_LettoreStorico`)."""
        r = self.riga(chiave, el.id, pg)
        if r is not None:
            return r
        return False if el.segreto and el.rivelato_at is None else None

    def _conosce_elemento(self, pg: Character, chiave: str, el, m: Missione) -> bool:
        if not self.conosce_missione(pg, m):
            return False
        r = self.per_riga(pg, chiave, el)
        if r is not None:
            return r
        if el.partecipazione_id is not None:
            return self.accede(pg, self.db.get(MissionePartecipazione, el.partecipazione_id))
        return True

    def conosce_obiettivo(self, pg: Character, o: MissioneObiettivo, m: Missione) -> bool:
        return self._conosce_elemento(pg, "obiettivo_id", o, m)

    def conosce_finale(self, pg: Character, f: MissioneFinale, m: Missione) -> bool:
        return self._conosce_elemento(pg, "finale_id", f, m)

    def qualcuno(self, fn, *args) -> bool:
        return any(fn(pg, *args) for pg in self.pgs)


def conosce(db: Session, pg: Character, m: Missione) -> bool:
    """Il PG conosce la missione? (D250)"""
    return _Lettore(db, [pg]).conosce_missione(pg, m)


_ELEMENTI = {"missione_id": Missione, "obiettivo_id": MissioneObiettivo, "finale_id": MissioneFinale}


def conosce_per_regola(db: Session, pg: Character, el) -> bool:
    """Per app/visione.py (D373): il PG conosce la missione, l'obiettivo o il finale per la regola di partenza (o per
    le righe sulla sua missione)? La visione la chiede solo quando sull'elemento stesso non c'è una riga del Master."""
    let = _Lettore(db, [pg])
    if isinstance(el, Missione):
        return let.conosce_missione(pg, el)
    m = _missione_di(db, el)
    if m is None:
        return False
    return (let.conosce_obiettivo if isinstance(el, MissioneObiettivo) else let.conosce_finale)(pg, el, m)


def _missione_di(db: Session, el) -> Missione | None:
    if el.missione_id is not None:
        return db.get(Missione, el.missione_id)
    p = db.get(MissionePartecipazione, el.partecipazione_id) if el.partecipazione_id is not None else None
    return db.get(Missione, p.missione_id) if p is not None and p.missione_id is not None else None


def pg_dell_utente(db: Session, user: User) -> list[Character]:
    """Tutti i PG di chi chiede: per ciò che fanno (le offerte, i seggi), non per ciò che sanno."""
    return accesso.suoi_pg(db, user)


def pg_che_guarda(db: Session, user: User) -> list[Character]:
    """D371: si guarda con un PG, niente unione. Senza PG indicato, il primo PG di chi chiede (nessuno: niente)."""
    return accesso.suoi_pg(db, user)[:1]


def note(db: Session, user: User, pg: Character | None = None) -> list[Missione]:
    """Le missioni che l'utente conosce: il Master tutte; il giocatore quelle che un suo PG conosce (solo `pg`, se
    si indica)."""
    if user.role == "master":
        return tutte(db)
    pgs = [pg] if pg is not None else pg_che_guarda(db, user)
    let = _Lettore(db, pgs)
    return [m for m in tutte(db) if let.qualcuno(let.conosce_missione, m)]


# ---------------------------------------------------------------- per le API

def _nome_portatore(p) -> str:
    return p.name


def _entita(db: Session, tipo: str, eid: int | None) -> dict:
    """{tipo, id, nome, presente} di un PG, un PNG, un esemplare, un gruppo, un regno o una voce."""
    modello = {**PT.MODELLI, "gruppo": Regno, "regno": Regno, "voce": Voce}[tipo]
    x = db.get(modello, eid) if eid is not None else None
    if x is None:
        return {"tipo": tipo, "id": eid, "nome": "", "presente": False}
    nome = x.nome if isinstance(x, Voce) else x.voce.nome if isinstance(x, Regno) else _nome_portatore(x)
    out = {"tipo": tipo, "id": eid, "nome": nome, "presente": True}
    if isinstance(x, Voce):
        out["voce_tipo"] = x.tipo
    return out


def _origine_api(db: Session, m: Missione) -> dict:
    chi = attori.chi_e(db, m.origine_portatore_id)
    if chi is not None:
        return _entita(db, *chi)
    if m.origine_nome:  # c'era un'origine e non c'è più
        return {"tipo": "assente", "id": None, "nome": m.origine_nome, "presente": False}
    return {"tipo": "mondo", "id": None, "nome": "il Mondo", "presente": True}


def _committente_api(db: Session, f: MissioneFinale) -> dict:
    chi = attori.chi_e(db, f.committente_portatore_id)
    if chi is not None:
        x = PT.entita(db, f.committente_portatore_id)
        vivo = archivio.vivo(db, x) if isinstance(x, Npc) else x.viva if isinstance(x, CreaturaIstanza) else True
        return {**_entita(db, *chi), "vivo": vivo}
    if f.committente_mondo:
        return {"tipo": "mondo", "id": None, "nome": "il Mondo", "presente": True, "vivo": True}
    if f.committente_nome:  # c'era un committente e non c'è più (D249)
        return {"tipo": "assente", "id": None, "nome": f.committente_nome, "presente": False, "vivo": False}
    return {"tipo": "nessuno", "id": None, "nome": "", "presente": True, "vivo": True}


def _ricompensa_api(db: Session, r: MissioneRicompensa) -> dict:
    v = db.get(Voce, r.voce_id) if r.voce_id is not None else None
    return {"id": r.id, "testo": r.testo, "voce": ({"id": v.id, "nome": v.nome, "tipo": v.tipo} if v else None),
            "rarita": r.rarita, "rarita_id": r.rarita_id, "rarita_nome": rules.rarita_nome(r.rarita), "quantita": r.quantita,
            "per_ciascuno": r.per_ciascuno, "durata_s": r.durata_s, "toglie": bool(r.toglie)}


def _obiettivo_api(o: MissioneObiettivo) -> dict:
    return {"id": o.id, "testo": o.testo, "ordine": o.ordine, "conteggio": o.conteggio,
            "conteggio_totale": o.conteggio_totale, "segreto": o.segreto, "rivelato": o.rivelato_at is not None,
            "spuntato": o.spuntato_at is not None, "spuntato_at": o.spuntato_at, "spuntato_ora": o.spuntato_ora,
            "reputazione": [_reputazione_api(object_session(o), r)
                            for r in _reputazioni(object_session(o), obiettivo_id=o.id)]}


def _stato_finale(f: MissioneFinale) -> str:
    return "raggiunto" if f.raggiunto_at else "scaduto" if f.scaduto_at else "aperto"


def _secondi_rimasti(f: MissioneFinale, ora: int) -> int | None:
    """Quanto manca alla scadenza, dall'ora data (D261; il presente del PG che tiene la partecipazione, D482); None
    senza scadenza o per un modello."""
    return inneschi.rimasti(f.scade_a, ora)  # il nucleo comune degli inneschi (D302)


def _finale_api(db: Session, f: MissioneFinale, missioni_note=None, ora: int | None = None) -> dict:
    cond = _condizioni(db, f)
    succ = db.get(Missione, f.apre_missione_id) if f.apre_missione_id is not None else None
    if succ is not None and missioni_note is not None and succ.id not in missioni_note:
        succ = None  # il giocatore non sa nulla della missione successiva che non conosce
    ora = _ora_gioco(db) if ora is None else ora
    if f.partecipazione_id is not None:  # D482: al presente del PG che la tiene
        ora = _ora_della(db, db.get(MissionePartecipazione, f.partecipazione_id), ora)
    return {"id": f.id, "titolo": f.titolo, "descrizione": f.descrizione, "ordine": f.ordine,
            "fallimento": f.fallimento, "committente": _committente_api(db, f), "segreto": f.segreto,
            "rivelato": f.rivelato_at is not None, "scadenza_s": f.scadenza_s, "scade_a": f.scade_a,
            "secondi_rimasti": _secondi_rimasti(f, ora), "calendario": _calendario(db, f.scade_a),
            "stato": _stato_finale(f), "scadenza_vista": f.scadenza_vista,
            "condizioni": [o.id for o in cond],
            "pronto": _stato_finale(f) == "aperto" and all(o.spuntato_at for o in cond),
            "ricompense": [_ricompensa_api(db, r) for r in _ricompense(db, finale_id=f.id)],
            "reputazione": [_reputazione_api(db, r) for r in _reputazioni(db, finale_id=f.id)],
            "exp_pct": f.exp_pct,  # D509
            "apre_missione": {"id": succ.id, "titolo": succ.titolo} if succ is not None else None}


def _membri_api(db: Session, p: MissionePartecipazione, momento: str) -> list[dict]:
    out = []
    for r in db.scalars(select(MissioneMembro).where(MissioneMembro.partecipazione_id == p.id,
                                                     MissioneMembro.momento == momento).order_by(MissioneMembro.id)):
        tipo, ident = attori.chi_e(db, r.portatore_id) or ("assente", None)
        out.append({"tipo": tipo, "id": ident, "nome": r.nome})  # D263: senza id, non c'è più
    return out


def _titolare_api(db: Session, p: MissionePartecipazione) -> dict:
    tipo, tid = chi_tiene(db, p)
    if tipo is None:  # D263: il titolare non c'è più
        return {"tipo": "assente", "id": None, "nome": p.titolare_nome, "presente": False}
    return _entita(db, tipo, tid)


def _secondi_trascorsi(p: MissionePartecipazione, ora: int) -> int:
    """Il tempo impiegato (D252, D261): dall'apertura alla chiusura, o a adesso."""
    return max(0, (p.chiusa_ora if p.chiusa_ora is not None else ora) - p.aperta_ora)


def _report(db: Session, pid: int, *, a_pg_ids: list[int] | None = None) -> list[MissioneReport]:
    """I report di una partecipazione (D279), dal primo; `a_pg_ids` = solo quelli mandati a questi committenti."""
    q = select(MissioneReport).where(MissioneReport.partecipazione_id == pid)
    if a_pg_ids is not None:
        q = q.where(MissioneReport.a_pg_id.in_(a_pg_ids or [-1]))
    return list(db.scalars(q.order_by(MissioneReport.id)))


def _report_api(db: Session, r: MissioneReport) -> dict:
    da = _entita(db, "pg", r.da_pg_id) if r.da_pg_id is not None else {
        "tipo": "assente", "id": None, "nome": r.da_nome, "presente": False}
    return {"id": r.id, "da": da, "a": _entita(db, "pg", r.a_pg_id), "obiettivi": list(r.obiettivi or []),
            "nota": r.nota, "creato_at": r.at, "ora": r.ora_gioco, "calendario": _calendario(db, r.ora_gioco)}


def _detto(ricevuti: list[MissioneReport]) -> dict[int, dict]:
    """Ciò che i report ricevuti hanno detto di ogni obiettivo: per ognuno, l'ultimo report che ne parla (D279, D285:
    un report può tacerne alcuni, e per quelli resta ciò che ne disse un report di prima)."""
    detto: dict[int, dict] = {}
    for r in ricevuti:
        for x in r.obiettivi or []:
            if isinstance(x, dict):
                detto[x["id"]] = x
    return detto


def _riferiti(obs_noti: list[MissioneObiettivo], tutti: list[MissioneObiettivo],
              ricevuti: list[MissioneReport]) -> list[dict]:
    """**Ciò che il committente sa degli obiettivi** (D279, D285): non le spunte dal vivo, ma ciò che i report che ha
    ricevuto gli hanno detto (per ognuno l'ultimo che ne parla). Gli obiettivi sono quelli che conosce (senza report:
    da capo, niente spuntato e conteggi a zero) più quelli che un report gli ha detto."""
    detto = _detto(ricevuti)
    noti = {o.id for o in obs_noti}
    out = []
    for o in tutti:
        if o.id not in noti and o.id not in detto:
            continue
        r = detto.get(o.id)
        out.append({**_obiettivo_api(o), "spuntato": bool(r and r.get("spuntato")), "spuntato_at": None,
                    "conteggio": int((r or {}).get("conteggio") or 0)})
    return out


def _partecipazione_api(db: Session, p: MissionePartecipazione, filtro=None, *,
                        pgs: list[Character] | None = None) -> dict:
    """`filtro` = (lettore, missione, missioni note) per il giocatore: solo gli obiettivi e i finali che conosce.
    `pgs` = i PG di chi guarda (il giocatore): se nessuno la tiene e uno ne è committente, **vede ciò che gli è stato
    riferito** (D279: per ogni obiettivo l'ultimo report che ne parla, D285, `riferita` vero); i report sono solo quelli mandati da loro o
    a loro. Il Master (senza filtro) vede tutto, report compresi."""
    t = titolare(db, p)
    ora = _ora_gioco(db)
    tutti = obiettivi_di(db, partecipazione_id=p.id)
    obs = tutti
    fins = finali_di(db, partecipazione_id=p.id)
    note_ids = None
    riferita = False
    if filtro is not None:
        let, m, note_ids = filtro
        obs = [o for o in obs if let.qualcuno(let.conosce_obiettivo, o, m)]
        fins = [f for f in fins if let.qualcuno(let.conosce_finale, f, m)]
        if pgs and isinstance(let, _Lettore):
            riferita = not any(let.tiene(pg, p) for pg in pgs) and any(let.committente(pg, p) for pg in pgs)
    raggiunto = next((f for f in finali_di(db, partecipazione_id=p.id) if f.raggiunto_at), None)
    capo = OR.capo(db, t) if isinstance(t, Regno) else None
    if riferita:
        ids = [pg.id for pg in pgs]
        ricevuti = _report(db, p.id, a_pg_ids=ids)
        obiettivi = _riferiti(obs, tutti, ricevuti)
    else:
        obiettivi = [_obiettivo_api(o) for o in obs]
    finali = [_finale_api(db, f, note_ids, ora) for f in fins]
    if riferita:  # «pronto» come lo dice l'ultimo report, non come stanno le spunte adesso
        fatti_ = {o["id"] for o in obiettivi if o["spuntato"]}
        for f in finali:
            f["pronto"] = f["stato"] == "aperto" and all(c in fatti_ for c in f["condizioni"])
    out = {"id": p.id, "missione_id": p.missione_id, "missione_titolo": p.missione_titolo,
           "titolare": _titolare_api(db, p),
           "stato": p.stato, "aperta_at": p.aperta_at, "chiusa_at": p.chiusa_at,
           "aperta_ora": p.aperta_ora, "chiusa_ora": p.chiusa_ora,
           "secondi_trascorsi": _secondi_trascorsi(p, ora), "incassano": p.incassano,
           "capogruppo": gruppi.chiave_api(capo) if capo is not None else None,
           "successiva": p.successiva,
           "obiettivi": obiettivi,
           "finali": finali,
           "finale_raggiunto": ({"id": raggiunto.id, "titolo": raggiunto.titolo, "fallimento": raggiunto.fallimento}
                                if raggiunto is not None and (filtro is None or raggiunto in fins) else None),
           "membri_apertura": _membri_api(db, p, "apertura"), "membri_chiusura": _membri_api(db, p, "chiusura"),
           "ricompense": [_ricompensa_api(db, r) for r in _ricompense(db, partecipazione_id=p.id)],
           "riferita": riferita}
    if filtro is None:
        out["resoconto"] = p.resoconto
        out["concessioni"] = CN.di_esterna(db, _fonte_partecipazione(db, p))  # D273
        out["report"] = [_report_api(db, r) for r in _report(db, p.id)]  # D279: il Master li vede tutti
    elif pgs:
        ids = {pg.id for pg in pgs}
        out["report"] = [_report_api(db, r) for r in _report(db, p.id) if r.da_pg_id in ids or r.a_pg_id in ids]
    return out


def _allegato_api(db: Session, a: MissioneAllegato) -> dict:
    tipo, eid = next((t, getattr(a, c)) for t, c in (("pg", "pg_id"), ("npc", "npc_id"), ("creatura", "creatura_id"),
                                                     ("voce", "voce_id")) if getattr(a, c) is not None)
    return {"id": a.id, **_entita(db, tipo, eid), "nota": a.nota}


def _base_api(db: Session, m: Missione) -> dict:
    return {"id": m.id, "titolo": m.titolo, "rarita": m.rarita, "rarita_id": m.rarita_id, "rarita_nome": rules.rarita_nome(m.rarita),
            "livello_consigliato": m.livello_consigliato, "descrizione": m.descrizione,
            "origine": _origine_api(db, m), "max_chiusure": m.max_chiusure, "max_per_titolare": m.max_per_titolare,
            "pubblica": m.pubblica, "creata_at": m.creata_at, "chiusure": _chiusure_riuscite(db, m),
            "allegati": [_allegato_api(db, a) for a in _allegati(db, m)]}


def per_master(db: Session, m: Missione) -> dict:
    """Tutto della missione: modello, partecipazioni, chi conosce (le righe che cambiano la regola di partenza)."""
    obs = obiettivi_di(db, missione_id=m.id)
    fins = finali_di(db, missione_id=m.id)
    pars = partecipazioni(db, m)
    ob_ids = [o.id for o in obs] + [o.id for p in pars for o in obiettivi_di(db, partecipazione_id=p.id)]
    fi_ids = [f.id for f in fins] + [f.id for p in pars for f in finali_di(db, partecipazione_id=p.id)]
    righe = V.in_corso(db, db.scalars(select(Visione).where(or_(
        Visione.di_missione_id == m.id, Visione.di_obiettivo_id.in_(ob_ids or [-1]),
        Visione.di_finale_id.in_(fi_ids or [-1]))).order_by(Visione.id)))
    return {**_base_api(db, m), "obiettivi": [_obiettivo_api(o) for o in obs],
            "finali": [_finale_api(db, f) for f in fins],
            "partecipazioni": [_partecipazione_api(db, p) for p in pars],
            "conoscenza": [{"id": r.id, "pg": _entita(db, "pg", r.pg_id) if r.pg_id is not None else None,
                            "gruppo": _entita(db, "gruppo", r.regno_id) if r.regno_id is not None else None,
                            "missione_id": r.di_missione_id, "obiettivo_id": r.di_obiettivo_id,
                            "finale_id": r.di_finale_id, "conosce": r.grado >= V.ESATTO} for r in righe],
            "concessioni": CN.di_esterna(db, _fonte(db, m)),
            # D509: le offerte da un PNG, anche rifiutate e ritirate (la storia, dalla più nuova)
            "offerte_png": [_offerta_png_api(db, o) for o in db.scalars(
                select(MissioneOffertaPng).where(MissioneOffertaPng.missione_id == m.id)
                .order_by(MissioneOffertaPng.id.desc()))]}


def per_giocatore(db: Session, m: Missione, pgs: list[Character], note_ids: set[int] | None = None) -> dict | None:
    """Ciò che i PG del giocatore conoscono della missione (D250), o None se nessuno la conosce. Le partecipazioni
    sono solo quelle di cui un suo PG è titolare o committente (D274); obiettivi e finali solo quelli conosciuti."""
    let = _Lettore(db, pgs)
    if not let.qualcuno(let.conosce_missione, m):
        return None
    if note_ids is None:
        note_ids = {x.id for x in tutte(db) if let.qualcuno(let.conosce_missione, x)}
    filtro = (let, m, note_ids)
    fermo = let.fermo(m)  # D525: conosciuta solo per un rifiuto, ferma a com'era allora
    base = _base_api(db, m)
    if fermo is not None:
        base["chiusure"] = _chiusure_riuscite(db, m, fino_a=fermo)
        ist = let.istantanea(m)
        if ist is not None:  # D527: tutto com'era, titolo e descrizione compresi
            return {**base, **ist, "ferma_al": fermo, "partecipazioni": [],
                    "obiettivi": let.fermi("obiettivo_id", ist["obiettivi"], obiettivi_di(db, missione_id=m.id),
                                           _obiettivo_api),
                    "finali": let.fermi("finale_id", ist["finali"], finali_di(db, missione_id=m.id),
                                        lambda f: _finale_api(db, f, note_ids))}
    return {**base, "ferma_al": fermo,
            "obiettivi": [_obiettivo_api(o) for o in obiettivi_di(db, missione_id=m.id)
                          if let.qualcuno(let.conosce_obiettivo, o, m) and let.noto_al("obiettivo_id", o, fermo)],
            "finali": [_finale_api(db, f, note_ids) for f in finali_di(db, missione_id=m.id)
                       if let.qualcuno(let.conosce_finale, f, m) and let.noto_al("finale_id", f, fermo)],
            "partecipazioni": [_partecipazione_api(db, p, filtro, pgs=pgs) for p in partecipazioni(db, m)
                               if any(let.accede(pg, p) for pg in pgs)]}


def pg_di(db: Session, user: User, pg_id: int) -> Character:
    """Un PG di chi chiede (il Master: ognuno); per gli altri non esiste."""
    pg = accesso.per_id(db, Character, pg_id)
    if pg is None or not accesso.vede(user, pg):
        raise MissioneNonTrovata("Personaggio non trovato.")
    return pg


def elenco(db: Session, user: User, pgs: list[Character] | None = None) -> list[dict]:
    """Le missioni per chi chiede: il Master tutte, il giocatore quelle che i suoi PG conoscono. Con `pgs` (la scheda
    di un PG, passo 3 delle missioni) ciò che conoscono quei PG soltanto, anche per il Master: come lo vede il
    giocatore."""
    if pgs is None and user.role == "master":
        return [per_master(db, m) for m in tutte(db)]
    pgs = pg_che_guarda(db, user) if pgs is None else pgs
    let = _Lettore(db, pgs)
    note_ids = {m.id for m in tutte(db) if let.qualcuno(let.conosce_missione, m)}
    return [x for m in tutte(db) if m.id in note_ids and (x := per_giocatore(db, m, pgs, note_ids)) is not None]


def dettaglio(db: Session, user: User, mid: int, pgs: list[Character] | None = None) -> dict:
    """La missione: il Master tutta; il giocatore ciò che ne conosce il PG con cui guarda (`pgs`, D371; senza, il suo
    primo PG). Con `pgs` anche il Master la vede come il giocatore."""
    m = missione(db, mid)
    if user.role == "master" and pgs is None:
        return per_master(db, m)
    out = per_giocatore(db, m, pg_che_guarda(db, user) if pgs is None else pgs)
    if out is None:
        raise MissioneNonTrovata("Missione non trovata.")  # di ciò che non conosce non sa nemmeno che esiste
    return out


# ---------------------------------------------------------------- scrittura (solo il Master, D246)

def _rarita(db: Session, v) -> int | None:
    """La rarità: l'**id** di una rarità del catalogo (D464); alla soglia anche la chiave o il nome
    (`riferimenti.rarita`). Vuota = None."""
    from . import riferimenti  # import locale: il traduttore dei riferimenti dipende dal catalogo
    try:
        return riferimenti.rarita(db, v)
    except riferimenti.RiferimentoNonValido as e:
        raise MissioneNonValida(str(e)) from None


RARITA_NECESSARIA = "La rarità della missione è necessaria: scegline una delle 8 (D275)."


def _rarita_missione(db: Session, v) -> int:
    """D275: una missione nasce con la sua rarità; non esiste una missione «da stimare»."""
    k = _rarita(db, v)
    if k is None:
        raise MissioneNonValida(RARITA_NECESSARIA)
    return k


def _testo_pulito(s: str | None) -> str | None:
    if s is None:
        return None
    t = s.strip()
    return t or None


def _titolo(s: str) -> str:
    t = " ".join(str(s or "").split())
    if not t:
        raise MissioneNonValida("Il titolo non può essere vuoto.")
    return t[:TITOLO_MAX]


def _imposta_origine(db: Session, m: Missione, o: OrigineIn | None) -> None:
    m.origine_portatore_id = None
    m.origine_nome = ""
    if o is None or o.tipo == "mondo":
        return
    x = PT.prendi(db, o.tipo, o.id)
    if x is None:
        raise MissioneNonValida(f"Origine non trovata: {o.tipo} {o.id}.")
    m.origine_portatore_id = x.portatore_id
    m.origine_nome = x.name[:TITOLO_MAX]


def imposta_allegati(db: Session, m: Missione, righe: list[AllegatoIn]) -> None:
    """Gli allegati diventano esattamente questi (D244), nell'ordine dato, senza doppioni."""
    modelli = {**PT.MODELLI, "voce": Voce}
    nuovi, visti = [], set()
    for a in righe:
        if (a.tipo, a.id) in visti:
            continue
        if db.get(modelli[a.tipo], a.id) is None:
            raise MissioneNonValida(f"Allegato non trovato: {a.tipo} {a.id}.")
        visti.add((a.tipo, a.id))
        nuovi.append(a)
    for r in _allegati(db, m):
        db.delete(r)
    db.flush()
    for i, a in enumerate(nuovi):
        col = {"pg": "pg_id", "npc": "npc_id", "creatura": "creatura_id", "voce": "voce_id"}[a.tipo]
        db.add(MissioneAllegato(missione_id=m.id, ordine=i, nota=a.nota.strip(), **{col: a.id}))
    db.flush()


def crea(db: Session, dati: MissioneIn) -> Missione:
    m = Missione(titolo=_titolo(dati.titolo), rarita_id=_rarita_missione(db, dati.rarita), livello_consigliato=dati.livello_consigliato,
                 descrizione=_testo_pulito(dati.descrizione), max_chiusure=dati.max_chiusure,
                 max_per_titolare=dati.max_per_titolare, pubblica=dati.pubblica, creata_at=_ora())
    _imposta_origine(db, m, dati.origine)
    db.add(m)
    db.flush()
    imposta_allegati(db, m, dati.allegati)
    return m


def modifica(db: Session, m: Missione, dati: MissioneModifica) -> Missione:
    campi = dati.model_fields_set
    if "titolo" in campi and dati.titolo is not None:
        m.titolo = _titolo(dati.titolo)
    if "rarita" in campi:
        m.rarita_id = _rarita_missione(db, dati.rarita)
    if "livello_consigliato" in campi:
        m.livello_consigliato = dati.livello_consigliato
    if "descrizione" in campi:
        m.descrizione = _testo_pulito(dati.descrizione)
    if "origine" in campi:
        _imposta_origine(db, m, dati.origine)
    if "max_chiusure" in campi:
        m.max_chiusure = dati.max_chiusure
    if "max_per_titolare" in campi:
        m.max_per_titolare = dati.max_per_titolare
    if "pubblica" in campi and dati.pubblica is not None:
        m.pubblica = dati.pubblica
    if "allegati" in campi and dati.allegati is not None:
        imposta_allegati(db, m, dati.allegati)
    db.flush()
    return m


def elimina(db: Session, m: Missione) -> None:
    """La missione non c'è più (D263): le partecipazioni aperte se ne vanno (e con loro ciò che la missione concedeva,
    D253), quelle chiuse restano come storia, con il titolo di allora. Il modello, le concessioni e chi conosce se ne
    vanno con lei. Un finale di un'altra missione che la apriva non apre più nulla."""
    aperte = [p for p in partecipazioni(db, m) if p.stato == APERTA]
    for p in partecipazioni(db, m):
        p.missione_titolo = m.titolo[:TITOLO_MAX]
    for p in aperte:
        annulla(db, p)
    db.delete(m)
    db.flush()
    db.expire_all()  # il database ha svuotato le colonne (SET NULL): la sessione le rilegga


@event.listens_for(Session, "before_flush")
def _eliminati(session: Session, _ctx, _instances) -> None:
    """**Punto unico di D263**: chiunque elimini un PG, un gruppo o una missione (una rotta, un test, uno script), al
    salvataggio le partecipazioni aperte di cui era titolare (o della missione) se ne vanno, e quelle chiuse tengono
    il nome di allora: il database poi svuota le colonne (SET NULL). Chi vuole anche togliere subito ai membri ciò
    che la missione concedeva chiama prima `titolare_eliminato` (il gruppo) o `elimina` (la missione)."""
    via = [o for o in session.deleted if isinstance(o, (Character, Regno, Missione))]
    if not via:
        return
    with session.no_autoflush:
        for o in via:
            col = {Character: MissionePartecipazione.pg_id, Regno: MissionePartecipazione.regno_id,
                   Missione: MissionePartecipazione.missione_id}[type(o)]
            ident = o.voce_id if isinstance(o, Regno) else o.id
            # subito, prima che il salvataggio elimini il titolare (e il database svuoti la colonna di una aperta)
            session.execute(delete(MissionePartecipazione).where(col == ident, MissionePartecipazione.stato == APERTA)
                            .execution_options(synchronize_session="fetch"))
            nome = {"missione_titolo": o.titolo[:TITOLO_MAX]} if isinstance(o, Missione) \
                else {"titolare_nome": _nome_titolare(o)}
            session.execute(update(MissionePartecipazione).where(col == ident).values(**nome)
                            .execution_options(synchronize_session="fetch"))


def titolare_eliminato(db: Session, *, pg: Character | None = None, gruppo: Regno | None = None) -> None:
    """**Il PG o il gruppo (un'organizzazione) sta per essere eliminato** (D263): le sue partecipazioni aperte se ne
    vanno (con ciò che concedevano ai membri), quelle chiuse restano con il nome di allora. La chiama chi elimina,
    prima di farlo."""
    col, tid = (MissionePartecipazione.pg_id, pg.id) if pg is not None else (MissionePartecipazione.regno_id,
                                                                             gruppo.voce_id)
    t = pg if pg is not None else gruppo
    for p in list(db.scalars(select(MissionePartecipazione).where(col == tid))):
        p.titolare_nome = _nome_titolare(t)
        if p.stato == APERTA:
            annulla(db, p)
    db.flush()


# ---- partecipazioni

def _fotografa(db: Session, p: MissionePartecipazione, momento: str) -> list:
    chi = membri_del_titolare(db, p)
    for x in chi:
        db.add(MissioneMembro(partecipazione_id=p.id, momento=momento, nome=_nome_portatore(x)[:120],
                              portatore_id=x.portatore_id))
    db.flush()
    return chi


# ---- la reputazione come ricompensa (D335, revisione 0071)

def _reputazioni(db: Session, *, finale_id: int | None = None, obiettivo_id: int | None = None
                 ) -> list[MissioneReputazione]:
    col = MissioneReputazione.finale_id if finale_id is not None else MissioneReputazione.obiettivo_id
    return list(db.scalars(select(MissioneReputazione).where(col == (finale_id if finale_id is not None
                                                                     else obiettivo_id))
                           .order_by(MissioneReputazione.id)))


def _verso_di(r: MissioneReputazione) -> tuple[str, int | None]:
    if r.verso_committente:
        return "committente", None
    for tipo, col in (("npc", "npc_id"), ("dio", "dio_id"), ("organizzazione", "regno_id")):
        if getattr(r, col) is not None:
            return tipo, getattr(r, col)
    return "", None


def _reputazione_api(db: Session, r: MissioneReputazione) -> dict:
    tipo, bid = _verso_di(r)
    x = RP.TIPI[tipo][2] if tipo in RP.TIPI else None
    nome = RP.nome_bersaglio(db, db.get(x, bid)) if x is not None and bid is not None else ""
    return {"id": r.id, "verso": tipo, "bersaglio": {"tipo": tipo, "id": bid, "nome": nome} if bid else None,
            "valore": r.valore}


def _salva_reputazioni(db: Session, righe: list, **dove) -> None:
    for x in righe or []:
        if x.valore == 0:
            raise MissioneNonValida("Una reputazione come ricompensa dà o toglie qualcosa: il valore non è zero.")
        if x.verso == "committente":
            db.add(MissioneReputazione(verso_committente=True, valore=x.valore, **dove))
            continue
        if x.id is None:
            raise MissioneNonValida("Indica verso chi va la reputazione (`id`), o «committente».")
        try:
            col, bid, _e = RP.bersaglio(db, x.verso, x.id)
        except RP.ReputazioneNonValida as e:
            raise MissioneNonValida(str(e)) from None
        db.add(MissioneReputazione(verso_committente=False, valore=x.valore, **{col: bid}, **dove))
    db.flush()


def _imposta_reputazioni(db: Session, righe: list, **dove) -> None:
    for r in _reputazioni(db, **dove):
        db.delete(r)
    db.flush()
    _salva_reputazioni(db, righe, **dove)


def _copia_reputazioni(db: Session, da: list[MissioneReputazione], **dove) -> None:
    for r in da:
        db.add(MissioneReputazione(verso_committente=r.verso_committente, npc_id=r.npc_id, dio_id=r.dio_id,
                                   regno_id=r.regno_id, valore=r.valore, **dove))


def _consegna_reputazione(db: Session, p: MissionePartecipazione, f: MissioneFinale, m: Missione,
                          incassano: list[dict]) -> list[dict]:
    """D335: alla chiusura la reputazione del finale raggiunto e degli obiettivi fatti cambia per ognuno di chi
    incassa (i PG). «Verso il committente» vale se il committente del finale è un PNG (la reputazione è verso
    un'entità: un PG o il Mondo non lo sono); altrimenti resta registrata con il motivo."""
    righe = [(r, f"finale «{f.titolo}»") for r in _reputazioni(db, finale_id=f.id)]
    for o in obiettivi_di(db, partecipazione_id=p.id):
        if o.spuntato_at:
            righe += [(r, f"obiettivo «{o.testo}»") for r in _reputazioni(db, obiettivo_id=o.id)]
    out = []
    for r, da in righe:
        tipo, bid = _verso_di(r)
        if tipo == "committente":
            tipo, bid = ("npc", f.committente_npc_id) if f.committente_npc_id is not None else ("", None)
        esito = {"verso": _reputazione_api(db, r)["verso"], "da": da, "valore": r.valore, "a": [], "note": []}
        if bid is None:
            esito["note"].append(f"La reputazione del {da} va al committente, che non è un PNG: non cambia.")
            out.append(esito)
            continue
        for x in incassano:
            pg = db.get(Character, x["id"]) if x["tipo"] == "pg" and x["id"] is not None else None
            if pg is None:
                continue
            try:
                riga = RP.cambia(db, pg, tipo, bid, delta=r.valore, motivo=f"Missione «{m.titolo}»: {da}",
                                 origine="missione", partecipazione_id=p.id)
            except RP.ReputazioneNonValida as e:  # il bersaglio non c'è più: si registra, la chiusura resta
                esito["note"].append(f"{pg.name}: {e}")
                continue
            esito["a"].append({"pg": {"id": pg.id, "nome": pg.name}, "bersaglio": riga["bersaglio"],
                               "valore": riga["valore"], "fascia": riga["fascia"]})
        out.append(esito)
    return out


def _copia_ricompense(db: Session, da: list[MissioneRicompensa], **verso) -> None:
    for r in da:
        db.add(MissioneRicompensa(ordine=r.ordine, testo=r.testo, voce_id=r.voce_id, rarita_id=r.rarita_id,
                                  quantita=r.quantita, per_ciascuno=r.per_ciascuno, durata_s=r.durata_s,
                                  toglie=bool(r.toglie), **verso))


def _pieno(o: MissioneObiettivo) -> bool:
    """D258: un obiettivo a conteggio arrivato al numero («3 di 3») è fatto."""
    return o.conteggio_totale is not None and o.conteggio >= o.conteggio_totale


def _ha_concessioni(db: Session, mid: int | None, pid: int | None = None) -> bool:
    """La missione, o la partecipazione (D273), concede qualcosa? Anche: una partecipazione aperta di un regno della
    stessa missione concede qualcosa (D320: va a chi la sta facendo, quindi cambia con le loro partecipazioni)."""
    if (mid is not None and mid in CN.esterne_che_concedono(db, TIPO_FONTE)) or (
            pid is not None and pid in CN.esterne_che_concedono(db, TIPO_FONTE_PARTECIPAZIONE)):
        return True
    del_regno = CN.esterne_che_concedono(db, TIPO_FONTE_PARTECIPAZIONE)
    return mid is not None and bool(del_regno) and db.scalar(
        select(MissionePartecipazione.id).where(MissionePartecipazione.missione_id == mid,
                                                MissionePartecipazione.regno_id.in_(_orgs_chi_chiude(db)),
                                                MissionePartecipazione.stato == APERTA,
                                                MissionePartecipazione.id.in_(del_regno)).limit(1)) is not None


def _chi_riallineare(db: Session, p: MissionePartecipazione) -> list:
    """Chi detiene ciò che la partecipazione concede, adesso: i membri del titolare; per un regno chi sta facendo la
    stessa missione (D320), perché i cittadini non ricevono nulla."""
    if not _chi_chiude(db, p):
        return membri_del_titolare(db, p)
    m = db.get(Missione, p.missione_id) if p.missione_id is not None else None
    return titolari_aperti(db, m) if m is not None else []


def _riallinea(db: Session, chi: list, mid: int | None, pid: int | None = None, *, concedeva: bool = False) -> None:
    """D253, D273: ciò che la missione (o la sola partecipazione `pid`) concede comincia o smette di valere per questi
    portatori (una partecipazione aperta, chiusa o tolta, un membro entrato o uscito). Gli status vincolati si leggono
    da sé; le abilità chiedono le loro istanze (`concessioni.allinea`). Solo se c'è qualcosa di concesso (`concedeva`:
    lo si è chiesto prima di togliere la partecipazione, che porta via con sé le sue concessioni)."""
    if not (concedeva or _ha_concessioni(db, mid, pid)):
        return
    for x in chi:
        CN.allinea(db, x)


def apri(db: Session, m: Missione, t: TitolareIn, incassano: str | None = None, *,
         da: MissionePartecipazione | None = None, conosciuto=None, con_progresso: bool = False,
         progresso=None) -> MissionePartecipazione:
    """**Un titolare prende la missione** (D244): nasce la partecipazione, con la copia degli obiettivi e dei finali
    modello (con le loro condizioni e ricompense; ogni scadenza è l'ora di adesso più la sua durata, D261; un
    obiettivo a conteggio già pieno nasce spuntato, D258) e l'istantanea dei membri. Rifiutata se un limite è
    raggiunto. Ciò che la missione concede comincia a valere per i membri (D253).
    **Da una partecipazione (D267, D274)**: con `da` la copia viene da lì e non dal modello, con le stesse scadenze
    (un'ora dell'orologio, uguale per tutti). Il progresso: con `con_progresso` spunte e conteggi sono quelli di `da`
    adesso (una copia: poi ognuna va per conto suo), altrimenti da capo. `conosciuto(el)` dice se chi la condivide
    conosce l'obiettivo o il finale: un segreto resta un segreto (D274: è solo una questione di accesso), rivelato per
    chi riceve solo se chi condivide lo conosce; ciò che chi condivide non conosce arriva come un segreto non
    rivelato. Il Master vede tutto.
    `progresso(obiettivo)` → (spuntato_at, conteggio), con `con_progresso`: il progresso viene da lì e non da `da`
    (D279: il committente condivide quello che i report gli hanno riferito, D285)."""
    modello, colonna = TITOLARI[t.tipo]
    x = accesso.per_id(db, modello, t.id)
    if x is None:
        raise MissioneNonValida(f"Titolare non trovato: {t.tipo} {t.id}.")
    if incassano is not None and not (isinstance(x, Regno) and not OR.ha(db, x, OR.INCASSA_CHI_CHIUDE)):
        raise MissioneNonValida("Chi incassa si sceglie solo per un gruppo (D251).")
    if m.max_per_titolare is not None and _partecipazioni_del(db, m, t) >= m.max_per_titolare:
        raise MissioneInConflitto(f"«{m.titolo}»: {_nome_titolare(x)} l'ha già presa "
                                  f"{m.max_per_titolare} volte, il massimo per lo stesso titolare.")
    if m.max_chiusure is not None and _chiusure_riuscite(db, m) >= m.max_chiusure:
        raise MissioneInConflitto(f"«{m.titolo}» è già stata chiusa {m.max_chiusure} volte, il massimo.")
    ora, adesso = _ora(), _ora_gioco(db)
    p = MissionePartecipazione(missione_id=m.id, stato=APERTA, aperta_at=ora, aperta_ora=adesso, incassano=incassano,
                               missione_titolo=m.titolo[:TITOLO_MAX], titolare_nome=_nome_titolare(x),
                               **{colonna: t.id})
    db.add(p)
    db.flush()
    presente = _ora_della(db, p, adesso)  # D482: le scadenze partono dal presente del PG che la prende
    sorgente = {"missione_id": m.id} if da is None else {"partecipazione_id": da.id}

    def segreto(el) -> bool:  # D267: ciò che chi condivide non conosce arriva come un segreto non rivelato
        return el.segreto if da is None else (el.segreto or not conosciuto(el))

    def rivelato(el) -> str | None:  # D274: un segreto che chi condivide conosce lo conosce anche chi riceve
        return None if da is None or not el.segreto or not conosciuto(el) else (el.rivelato_at or ora)
    copie: dict[int, int] = {}
    for o in obiettivi_di(db, **sorgente):
        if da is None:
            spuntato_at, conteggio = None, o.conteggio
        elif not con_progresso:
            spuntato_at, conteggio = None, 0
        elif progresso is not None:
            spuntato_at, conteggio = progresso(o)
        else:
            spuntato_at, conteggio = o.spuntato_at, o.conteggio
        c = MissioneObiettivo(partecipazione_id=p.id, ordine=o.ordine, testo=o.testo,
                              conteggio_totale=o.conteggio_totale, conteggio=conteggio,
                              segreto=segreto(o), rivelato_at=rivelato(o), creato_at=ora, spuntato_at=spuntato_at)
        if da is None and _pieno(c):
            c.spuntato_at = ora  # D258
        # D387: l'ora di gioco della spunta; copiata dalla fonte se la spunta è la sua, altrimenti adesso
        c.spuntato_ora = (None if c.spuntato_at is None else o.spuntato_ora
                          if o.spuntato_at is not None and c.spuntato_at == o.spuntato_at else adesso)
        db.add(c)
        db.flush()
        copie[o.id] = c.id
        _copia_reputazioni(db, _reputazioni(db, obiettivo_id=o.id), obiettivo_id=c.id)
    for f in finali_di(db, **sorgente):
        scade = (presente + f.scadenza_s if f.scadenza_s is not None else None) if da is None else f.scade_a
        c = MissioneFinale(partecipazione_id=p.id, ordine=f.ordine, titolo=f.titolo, descrizione=f.descrizione,
                           fallimento=f.fallimento, committente_portatore_id=f.committente_portatore_id,
                           committente_mondo=f.committente_mondo,
                           committente_nome=f.committente_nome, segreto=segreto(f), rivelato_at=rivelato(f),
                           scadenza_s=f.scadenza_s,
                           scade_a=scade, apre_missione_id=f.apre_missione_id, exp_pct=f.exp_pct)
        db.add(c)
        db.flush()
        for o in _condizioni(db, f):
            db.add(MissioneCondizione(finale_id=c.id, obiettivo_id=copie[o.id]))
        _copia_ricompense(db, _ricompense(db, finale_id=f.id), finale_id=c.id)
        _copia_reputazioni(db, _reputazioni(db, finale_id=f.id), finale_id=c.id)
    db.flush()
    chi = _fotografa(db, p, "apertura")
    _scadenze(db, adesso, [p])
    _riallinea(db, chi, m.id)
    return p


def modifica_partecipazione(db: Session, p: MissionePartecipazione, incassano: str | None) -> None:
    if not _incassano_i_membri(db, p) and incassano is not None:
        raise MissioneNonValida("Chi incassa si sceglie solo per un gruppo (D251).")
    p.incassano = incassano
    db.flush()


def annulla(db: Session, p: MissionePartecipazione) -> None:
    """Il Master toglie una partecipazione aperta per errore, con i suoi obiettivi e finali; ciò che la missione
    concedeva ai membri smette di valere (D253)."""
    chi, mid = _chi_riallineare(db, p), p.missione_id
    concedeva = _ha_concessioni(db, mid, p.id)  # D273: le sue concessioni se ne vanno con lei
    db.delete(p)
    db.flush()
    _riallinea(db, chi, mid, concedeva=concedeva)


def _salva_ricompense(db: Session, righe: list[RicompensaIn], **verso) -> None:
    from . import richieste_catalogo as RC  # import locale: le richieste conoscono i moduli delle voci
    for i, r in enumerate(righe):
        testo = " ".join(r.testo.split())
        v = db.get(Voce, r.voce_id) if r.voce_id is not None else None
        if r.voce_id is not None and v is None:
            raise MissioneNonValida(f"Voce del catalogo non trovata: {r.voce_id}.")
        if not testo and r.voce_id is None:
            raise MissioneNonValida("Una ricompensa ha un testo o una voce del catalogo.")
        if r.durata_s is not None and (v is None or not RC.a_durata(v.tipo)):
            raise MissioneNonValida("Una durata vale solo per una ricompensa che dura (uno status del catalogo, D272).")
        if r.toglie and (v is None or not RC.si_toglie(v.tipo)):
            raise MissioneNonValida("Una ricompensa toglie solo una voce del catalogo che si toglie a un personaggio "
                                    "(uno status, con i suoi derivati: D342).")
        if r.toglie and (r.durata_s is not None or (r.quantita or 1) > 1):
            raise MissioneNonValida("Una ricompensa che toglie non ha durata né quantità (D342).")
        motivo = RC.durata_da_chiedere(db, v) if v is not None and r.durata_s is None and not r.toglie else ""
        if motivo:  # D284: ciò che il tipo di voce dice (uno status «finché l'origine lo mantiene»), mai un caso qui
            raise MissioneNonValida(f"«{v.nome}»: {motivo} Come ricompensa indica per quanto dura (D284).")
        db.add(MissioneRicompensa(ordine=i, testo=testo, voce_id=r.voce_id, rarita_id=_rarita(db, r.rarita),
                                  quantita=r.quantita, per_ciascuno=r.per_ciascuno, durata_s=r.durata_s,
                                  toglie=r.toglie, **verso))
    db.flush()


def _resoconto(db: Session, p: MissionePartecipazione, f: MissioneFinale, incassano: list) -> dict:
    """Ciò che la valutazione degli sforzi avrà a disposizione (D252)."""
    obs = obiettivi_di(db, partecipazione_id=p.id)
    fins = finali_di(db, partecipazione_id=p.id)
    t = titolare(db, p)
    capo = OR.capo(db, t) if isinstance(t, Regno) else None
    return {"finale_id": f.id, "finale": f.titolo, "fallimento": f.fallimento,
            "obiettivi": len(obs), "obiettivi_fatti": [o.id for o in obs if o.spuntato_at],
            "segreti": {"obiettivi": [o.id for o in obs if o.segreto], "finali": [x.id for x in fins if x.segreto]},
            "segreti_rivelati": {"obiettivi": [o.id for o in obs if o.segreto and o.rivelato_at],
                                 "finali": [x.id for x in fins if x.segreto and x.rivelato_at]},
            "finali_scaduti": [x.id for x in fins if x.scaduto_at],
            "secondi_impiegati": _secondi_trascorsi(p, p.chiusa_ora if p.chiusa_ora is not None else 0),
            "incassano": incassano,
            "capogruppo": gruppi.chiave_api(capo) if capo is not None else None}


def _chi_riceve_una_sola(db: Session, p: MissionePartecipazione) -> Character | None:
    """D251, D262: chi riceve una ricompensa «una sola»: il PG titolare, il capogruppo del gruppo (se è un PG) o, per
    un regno, chi la chiude (D310, nel resoconto)."""
    if _chi_chiude(db, p):
        chi = (p.resoconto or {}).get("chiusa_da") or {}
        return db.get(Character, chi["id"]) if chi.get("id") is not None else None
    t = titolare(db, p)
    if isinstance(t, Character):
        return t
    capo = OR.capo(db, t) if isinstance(t, Regno) else None
    return capo if isinstance(capo, Character) else None


def _consegna(db: Session, r: MissioneRicompensa, a: dict, pg: Character | None, causa: registro.Causa) -> dict:
    """D262: una ricompensa vera con una voce del catalogo arriva a un PG, con il `dai` del suo tipo di voce
    (`richieste_catalogo.dai_voce`), in un punto di salvataggio: se non si può dare (la ha già, non si dà a un
    personaggio…) resta registrata con il motivo e il resto della chiusura va avanti."""
    from . import richieste_catalogo as RC  # import locale: le richieste conoscono i moduli delle voci
    v = db.get(Voce, r.voce_id)
    esito = {"ricompensa_id": r.id, "voce_id": v.id, "voce": v.nome, "a": a, "consegnata": False, "note": []}
    if pg is None:
        chi = a.get("nome") or "Chi non c'è più"
        esito["note"].append(f"{chi} non riceve «{v.nome}»: le voci del catalogo si danno ai PG.")
        return esito
    if r.toglie:  # D342: la ricompensa toglie la voce (uno status e i suoi derivati) invece di darla
        esito["toglie"] = True
        try:
            with db.begin_nested():
                esito["note"] += RC.togli_voce(db, pg, v.id, applicata_da=decisioni.master_che_agisce(db))
            esito["consegnata"] = True
        except Exception as e:  # noqa: BLE001  come per il dare: il motivo si registra, la chiusura resta
            esito["note"].append(f"«{v.nome}» non è stata tolta a {pg.name}: {e}")
        return esito
    if not RC.si_da(v.tipo):
        esito["note"].append(f"«{v.nome}» non si dà a un personaggio: resta registrata.")
        return esito
    q = r.quantita or 1
    if q > 1 and not RC.a_quantita(v.tipo):
        esito["note"].append(f"«{v.nome}» si dà una volta: la quantità non conta.")
        q = 1
    try:
        with db.begin_nested(), registro.per(db, causa):
            # D272: uno status dura quanto dice la ricompensa o, senza, quanto suggerisce lo status del catalogo
            esito["note"] += RC.dai_voce(db, pg, v.id, quantita=q, durata_s=r.durata_s,
                                         applicata_da=decisioni.master_che_agisce(db))
        esito["consegnata"] = True
    except Exception as e:  # noqa: BLE001  ogni modulo ha i suoi errori: il motivo si registra, la chiusura resta
        esito["note"].append(f"«{v.nome}» non è stata data a {pg.name}: {e}")
    return esito


def _consegna_ricompense(db: Session, p: MissionePartecipazione, incassano: list[dict]) -> list[dict]:
    """D262: le ricompense vere con una voce del catalogo arrivano davvero: «per ciascuno» a ognuno di chi incassa
    (i PG; PNG ed esemplari no), «una sola» al capogruppo o al PG titolare. Un testo resta un testo."""
    out = []
    unico = _chi_riceve_una_sola(db, p)
    causa = registro.Causa("missione", missione_id=p.missione_id, autore_id=decisioni.master_che_agisce(db))  # D609
    for r in _ricompense(db, partecipazione_id=p.id):
        if r.voce_id is None:
            continue
        if r.per_ciascuno:
            for x in incassano:
                pg = db.get(Character, x["id"]) if x["tipo"] == "pg" and x["id"] is not None else None
                out.append(_consegna(db, r, x, pg, causa))
        else:
            out.append(_consegna(db, r, gruppi.chiave_api(unico) if unico else {"tipo": "", "id": None, "nome": ""},
                                 unico, causa))
    return out


def chiudi(db: Session, p: MissionePartecipazione, dati: ChiusuraIn) -> dict:
    """**La partecipazione si chiude con un finale** (D247, D257): le sue condizioni sono tutte spuntate e non è
    scaduto. Il Master sceglie le ricompense vere (D252) e quelle con una voce del catalogo arrivano davvero (D262);
    il programma fotografa i membri e scrive il resoconto; ciò che la missione concedeva smette di valere (D253). Se il
    finale apre una missione successiva **non la apre**: diventa un avviso per il Master (D259, `successiva`).
    Ritorna {note: [testo], consegne: [...], successiva: la missione proposta {id, titolo} o null}."""
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è già chiusa.")
    f = db.get(MissioneFinale, dati.finale_id)
    if f is None or f.partecipazione_id != p.id:
        raise MissioneNonValida("Il finale non è di questa partecipazione.")
    if f.scaduto_at:
        raise MissioneInConflitto(f"Il finale «{f.titolo}» è scaduto (D248): non si raggiunge più.")
    aperti = _esiti_aperti(db, p, dati.obiettivi_aperti)
    for o, esito in aperti:  # D509: «fatto» si spunta prima di guardare le condizioni del finale
        if esito == "fatto":
            modifica_obiettivo(db, o, ObiettivoModifica(spuntato=True))
    mancanti = [o.testo for o in _condizioni(db, f) if o.spuntato_at is None]
    if mancanti:
        raise MissioneInConflitto(f"Il finale «{f.titolo}» chiede ancora: " + "; ".join(f"«{t}»" for t in mancanti)
                                  + ".")
    m = db.get(Missione, p.missione_id)
    if not f.fallimento and m.max_chiusure is not None and _chiusure_riuscite(db, m) >= m.max_chiusure:
        raise MissioneInConflitto(f"«{m.titolo}» è già stata chiusa {m.max_chiusure} volte, il massimo: chiudila con "
                                  "un finale di fallimento.")
    # D271: incassano solo gli immortali (i PG); un PNG del gruppo no, e un suo ingresso o uscita non cambia chi incassa
    apertura = [x for x in _membri_api(db, p, "apertura") if _chiave_immortale(db, x)]
    adesso = [gruppi.chiave_api(x) for x in membri_del_titolare(db, p) if immortale(x)]
    if _incassano_i_membri(db, p):
        scelta = dati.incassano or p.incassano
        cambiato = {(x["tipo"], x["id"]) for x in apertura} != {(x["tipo"], x["id"]) for x in adesso}
        if cambiato and scelta is None:
            raise MissioneInConflitto("Il party è cambiato dall'apertura: scegli se incassano i membri all'apertura "
                                      "o quelli di adesso (D251).")
        p.incassano = scelta
    elif dati.incassano is not None:
        raise MissioneNonValida("Chi incassa si sceglie solo per un gruppo (D251).")
    chiude = None
    if _chi_chiude(db, p):  # D310: incassa chi la chiude
        chiude = db.get(Character, dati.chiude_pg_id) if dati.chiude_pg_id is not None else None
        if chiude is None:
            raise MissioneNonValida("Una missione di un regno la incassa chi la chiude (D310): indica il PG "
                                    "(`chiude_pg_id`).")
    elif dati.chiude_pg_id is not None:
        raise MissioneNonValida("Chi la chiude si indica solo per la missione di un regno (D310).")
    if _incassano_i_membri(db, p) and _chi_riceve_una_sola(db, p) is None and any(
            r.voce_id is not None and not r.per_ciascuno for r in dati.ricompense):
        raise MissioneInConflitto("Una ricompensa «una sola» va al capogruppo (D251, D262): il gruppo non ne ha uno "
                                  "che sia un PG. Sceglilo prima di chiudere, o dalla «per ciascuno».")
    chi = _fotografa(db, p, "chiusura")
    if _chi_chiude(db, p):  # D320: ciò che concede la partecipazione del regno è di chi fa la missione
        chi = _chi_riallineare(db, p)
    incassano = [gruppi.chiave_api(chiude)] if chiude is not None else apertura if p.incassano == "apertura" else adesso
    _salva_ricompense(db, dati.ricompense, partecipazione_id=p.id)
    ora = _ora()
    f.raggiunto_at = ora
    p.stato, p.chiusa_at, p.chiusa_ora = CHIUSA, ora, _ora_gioco(db)
    p.missione_titolo, p.titolare_nome = m.titolo[:TITOLO_MAX], _nome_titolare(titolare(db, p))
    chi_incassa = [{"tipo": x["tipo"], "id": x["id"], "nome": x["nome"]} for x in incassano]
    p.resoconto = _resoconto(db, p, f, chi_incassa)
    if chiude is not None:
        p.resoconto = {**p.resoconto, "chiusa_da": chi_incassa[0]}
    db.flush()
    consegne = _consegna_ricompense(db, p, chi_incassa)
    reputazione = _consegna_reputazione(db, p, f, m, chi_incassa)
    exp = _consegna_exp(db, p, f, m, chi_incassa, dati.exp_pct)
    p.resoconto = {**p.resoconto, "consegne": consegne, **({"reputazione": reputazione} if reputazione else {}),
                   **({"exp": exp} if exp else {})}
    db.flush()
    _riallinea(db, chi, m.id, p.id)
    ritirate = _ritira_offerte(db, p, m, chi_incassa, ora)
    nuova = _missione_nuova(db, p, m, [o for o, e in aperti if e == "nuova"], dati.apri_nuova)
    if aperti:
        p.resoconto = {**p.resoconto, "obiettivi_aperti": [
            {"id": o.id, "testo": o.testo, "esito": e, **({"missione_id": nuova["id"]} if e == "nuova" else {})}
            for o, e in aperti]}
        db.flush()
    note: list[str] = [n for c in consegne + reputazione for n in c["note"]] + [x["riga"] for x in exp]
    if ritirate:
        note.append(f"Ritirate le offerte ancora aperte della missione ({ritirate}).")
    if nuova is not None:
        note.append(f"Gli obiettivi rimasti aperti sono nella missione nuova «{nuova['titolo']}»"
                    + (f", aperta per {_nome_titolare(titolare(db, p))}." if nuova["partecipazione_id"] else
                       ": aprila tu."))
    successiva = None
    if f.apre_missione_id is not None:
        seguente = db.get(Missione, f.apre_missione_id)
        successiva = {"id": seguente.id, "titolo": seguente.titolo}
        note.append(f"È pronta la missione successiva «{seguente.titolo}»: aprila tu (D259), anche dopo averla "
                    "ritoccata.")
    return {"note": note, "consegne": consegne, "reputazione": reputazione, "successiva": successiva, "exp": exp,
            "nuova": nuova}


# D558: chi tiene altrove offerte che portano una missione (app/offerte.py, che importa questo modulo) registra qui come
# si ritirano: (db, missione, id dei PG, istante) → quante
ALTRE_OFFERTE: list[Callable[[Session, Missione, list[int], str], int]] = []


def _ritira_offerte(db: Session, p: MissionePartecipazione, m: Missione, chi_incassa: list[dict], ora: str) -> int:
    """La chiusura ritira le offerte rimaste aperte: le condivisioni di questa partecipazione (D267) e le offerte della
    stessa missione ai PG che l'hanno appena chiusa, dette da un PNG (D509) o dentro un'offerta che porta anche altro
    (D500, `ALTRE_OFFERTE`). Restano come storia, «ritirata»."""
    n = 0
    for o in db.scalars(select(MissioneOfferta).where(MissioneOfferta.partecipazione_id == p.id,
                                                      MissioneOfferta.stato == "aperta")):
        o.stato, o.decisa_at = "ritirata", ora
        n += 1
    pg = [x["id"] for x in chi_incassa if x["tipo"] == "pg" and x["id"] is not None]
    if pg:
        for o in db.scalars(select(MissioneOffertaPng).where(MissioneOffertaPng.missione_id == m.id,
                                                             MissioneOffertaPng.a_pg_id.in_(pg),
                                                             MissioneOffertaPng.stato == "aperta")):
            o.stato, o.decisa_at = "ritirata", ora
            n += 1
        n += sum(ritira(db, m, pg, ora) for ritira in ALTRE_OFFERTE)
    if n:
        db.flush()
    return n


def _esiti_aperti(db: Session, p: MissionePartecipazione, righe: list[ObiettivoApertoIn]
                  ) -> list[tuple[MissioneObiettivo, str]]:
    """D509: il destino di ogni obiettivo rimasto aperto alla chiusura. Chi non è detto resta non fatto (come prima
    di D509); un obiettivo già fatto o di un'altra partecipazione è rifiutato."""
    scelti = {r.obiettivo_id: r.esito for r in righe}
    if len(scelti) != len(righe):
        raise MissioneNonValida("Ogni obiettivo aperto si decide una volta sola (D509).")
    out = []
    for o in obiettivi_di(db, partecipazione_id=p.id):
        if o.id in scelti:
            if o.spuntato_at is not None:
                raise MissioneNonValida(f"L'obiettivo «{o.testo}» è già fatto: non è fra quelli aperti (D509).")
            out.append((o, scelti.pop(o.id)))
        elif o.spuntato_at is None:
            out.append((o, "non_fatto"))
    if scelti:
        raise MissioneNonValida("Un obiettivo scelto non è di questa partecipazione (D509).")
    return out


def _consegna_exp(db: Session, p: MissionePartecipazione, f: MissioneFinale, m: Missione, incassano: list[dict],
                  pct: float | None) -> list[dict]:
    """D509: l'EXP del finale (o quella scelta alla chiusura) arriva **intera** a ogni PG che incassa, per la stessa
    via della chiusura di uno scontro e di «Dai EXP» (D502): `ricompense.dai_exp` (level up, risorse piene, D431, la
    riga nel registro della plancia) e la riga di ricompensa con la partecipazione (le novità: «dalla missione …»)."""
    from . import ricompense  # import locale: le ricompense conoscono il tempo e la sessione
    quanta = f.exp_pct if pct is None else pct
    if not quanta or quanta <= 0:
        return []
    out = []
    for x in incassano:
        c = db.get(Character, x["id"]) if x["tipo"] == "pg" and x["id"] is not None else None
        if c is None:
            continue
        fatto = ricompense.dai_exp(db, c, quanta, f"Missione «{m.titolo}» chiusa con «{f.titolo}»")
        ricompense.registra_exp(db, c, quanta, partecipazione_id=p.id, utente=decisioni.master_che_agisce(db))
        out.append({"pg": {"tipo": "pg", "id": c.id, "nome": c.name}, "pct": quanta, "livello": fatto["livello"],
                    "saliti": fatto["saliti"], "riga": fatto["riga"]})
    db.flush()
    return out


def _missione_nuova(db: Session, p: MissionePartecipazione, m: Missione, obs: list[MissioneObiettivo],
                    apri_subito: bool) -> dict | None:
    """D509: gli obiettivi rimasti aperti che il Master sposta vanno in **una** missione nuova (`crea`, con la rarità,
    il livello e l'origine di quella chiusa), come obiettivi del modello, con il loro conteggio, segreto e
    reputazione. Con `apri_subito` si apre per lo stesso titolare (`apri`), come la missione successiva (D259);
    altrimenti la apre il Master. Nella partecipazione chiusa restano non fatti (la storia)."""
    if not obs:
        return None
    chi = attori.chi_e(db, m.origine_portatore_id)
    origine = OrigineIn(tipo=chi[0], id=chi[1]) if chi is not None else None
    nuova = crea(db, MissioneIn(titolo=f"{m.titolo}"[:TITOLO_MAX - 10] + " (seguito)", rarita=m.rarita_id,
                                livello_consigliato=m.livello_consigliato, origine=origine,
                                descrizione=f"Gli obiettivi rimasti aperti di «{m.titolo}»."))
    for i, o in enumerate(obs, 1):
        c = MissioneObiettivo(missione_id=nuova.id, ordine=i, testo=o.testo, conteggio_totale=o.conteggio_totale,
                              conteggio=o.conteggio, segreto=o.segreto and o.rivelato_at is None, creato_at=_ora())
        db.add(c)
        db.flush()
        _copia_reputazioni(db, _reputazioni(db, obiettivo_id=o.id), obiettivo_id=c.id)
    q = None
    tipo, tid = chi_tiene(db, p)
    if apri_subito and tipo is not None:
        q = apri(db, nuova, TitolareIn(tipo=tipo, id=tid), p.incassano if _incassano_i_membri(db, p) else None)
    db.flush()
    return {"id": nuova.id, "titolo": nuova.titolo, "partecipazione_id": q.id if q is not None else None}


def _successiva_pendente(db: Session, p: MissionePartecipazione) -> Missione | None:
    """D259: la missione successiva proposta dal finale raggiunto, se il Master non ha ancora deciso."""
    if p.stato != CHIUSA or p.successiva is not None:
        return None
    f = next((x for x in finali_di(db, partecipazione_id=p.id) if x.raggiunto_at), None)
    return db.get(Missione, f.apre_missione_id) if f is not None and f.apre_missione_id is not None else None


def successiva(db: Session, p: MissionePartecipazione, dati: SuccessivaIn) -> MissionePartecipazione | None:
    """**La missione successiva la conferma il Master** (D259): `apri` = la apre per lo stesso titolare (come è
    adesso: il Master può averla ritoccata), con chi incassa per un gruppo; altrimenti la scarta. In tutti e due i
    casi l'avviso sparisce. Ritorna la partecipazione nata, o None."""
    nuova = _successiva_pendente(db, p)
    if nuova is None:
        raise MissioneInConflitto("Non c'è una missione successiva da confermare per questa partecipazione.")
    if not dati.apri:
        p.successiva = "scartata"
        db.flush()
        return None
    tipo, tid = chi_tiene(db, p)
    if tipo is None:
        raise MissioneInConflitto("Il titolare non c'è più: apri la missione successiva per qualcun altro.")
    t = TitolareIn(tipo=tipo, id=tid)
    q = apri(db, nuova, t, dati.incassano if _incassano_i_membri(db, p) else None)
    p.successiva = "aperta"
    db.flush()
    return q


# ---- obiettivi e finali

def _proprietario(db: Session, missione_id: int | None, partecipazione_id: int | None) -> dict:
    if (missione_id is None) == (partecipazione_id is None):
        raise MissioneNonValida("Indica la missione (modello) oppure la partecipazione, una sola.")
    if missione_id is not None:
        missione(db, missione_id)
        return {"missione_id": missione_id}
    p = partecipazione(db, partecipazione_id)
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa.")
    return {"partecipazione_id": partecipazione_id}


def _aperto(db: Session, el) -> None:
    """Un elemento di una partecipazione chiusa non si tocca più (il resoconto lo ha registrato)."""
    if el.partecipazione_id is not None and db.get(MissionePartecipazione, el.partecipazione_id).stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa.")


def _prossimo(db: Session, modello, prop: dict) -> int:
    col = getattr(modello, next(iter(prop)))
    return (db.scalar(select(func.max(modello.ordine)).where(col == next(iter(prop.values())))) or 0) + 1


def aggiungi_obiettivo(db: Session, dati: ObiettivoIn) -> MissioneObiettivo:
    prop = _proprietario(db, dati.missione_id, dati.partecipazione_id)
    o = MissioneObiettivo(**prop, ordine=_prossimo(db, MissioneObiettivo, prop), testo=" ".join(dati.testo.split()),
                          conteggio_totale=dati.conteggio_totale, conteggio=dati.conteggio, segreto=dati.segreto,
                          creato_at=_ora())
    if not o.testo:
        raise MissioneNonValida("L'obiettivo ha un testo.")
    if "partecipazione_id" in prop and _pieno(o):
        o.spuntato_at = o.creato_at  # D258
        o.spuntato_ora = _ora_gioco(db)  # D387
    db.add(o)
    db.flush()
    _salva_reputazioni(db, dati.reputazione, obiettivo_id=o.id)
    return o


def modifica_obiettivo(db: Session, o: MissioneObiettivo, dati: ObiettivoModifica) -> MissioneObiettivo:
    """Il Master cambia il testo o il conteggio, spunta o toglie la spunta, rivela (D245, D246). **Il conteggio che
    arriva al numero spunta l'obiettivo** (D258: «3 di 3» è fatto), quando il conteggio o il totale cambiano; il
    Master può sempre togliere la spunta (e la spunta che manda vince sul conteggio della stessa modifica)."""
    _aperto(db, o)
    campi = dati.model_fields_set
    era_pieno, era_spuntato = _pieno(o), o.spuntato_at
    if "testo" in campi and dati.testo is not None:
        o.testo = " ".join(dati.testo.split()) or o.testo
    if "conteggio_totale" in campi:
        o.conteggio_totale = dati.conteggio_totale
    if "conteggio" in campi and dati.conteggio is not None:
        o.conteggio = dati.conteggio
    if o.partecipazione_id is not None and _pieno(o) and not era_pieno:
        o.spuntato_at = o.spuntato_at or _ora()  # D258
    if "spuntato" in campi and dati.spuntato is not None:
        o.spuntato_at = (o.spuntato_at or _ora()) if dati.spuntato else None
    if o.spuntato_at is None:  # D387: l'ora di gioco della spunta
        o.spuntato_ora = None
    elif era_spuntato is None:
        o.spuntato_ora = _ora_gioco(db)
    if "rivelato" in campi and dati.rivelato is not None:
        o.rivelato_at = (o.rivelato_at or _ora()) if dati.rivelato else None
    if "ordine" in campi and dati.ordine is not None:
        o.ordine = dati.ordine
    if "reputazione" in campi and dati.reputazione is not None:
        _imposta_reputazioni(db, dati.reputazione, obiettivo_id=o.id)
    db.flush()
    return o


def elimina_obiettivo(db: Session, o: MissioneObiettivo) -> None:
    _aperto(db, o)
    db.delete(o)
    db.flush()


def _imposta_committente(db: Session, f: MissioneFinale, c: CommittenteIn | None) -> None:
    f.committente_portatore_id = None
    f.committente_mondo = False
    f.committente_nome = ""
    if c is None or c.tipo == "nessuno":
        return
    if c.tipo == "mondo":
        f.committente_mondo = True
        return
    x = PT.prendi(db, c.tipo, c.id)
    if x is None:
        raise MissioneNonValida(f"Committente non trovato: {c.tipo} {c.id}.")
    f.committente_portatore_id = x.portatore_id
    f.committente_nome = x.name[:TITOLO_MAX]


def _imposta_condizioni(db: Session, f: MissioneFinale, ids: list[int]) -> None:
    for r in db.scalars(select(MissioneCondizione).where(MissioneCondizione.finale_id == f.id)):
        db.delete(r)
    db.flush()
    for oid in dict.fromkeys(ids):
        o = db.get(MissioneObiettivo, oid)
        if o is None or (o.missione_id, o.partecipazione_id) != (f.missione_id, f.partecipazione_id):
            raise MissioneNonValida(f"La condizione {oid} non è un obiettivo dello stesso proprietario del finale.")
        db.add(MissioneCondizione(finale_id=f.id, obiettivo_id=oid))
    db.flush()


def _apre(db: Session, mid: int | None) -> int | None:
    if mid is None:
        return None
    missione(db, mid)
    return mid


def aggiungi_finale(db: Session, dati: FinaleIn) -> MissioneFinale:
    prop = _proprietario(db, dati.missione_id, dati.partecipazione_id)
    f = MissioneFinale(**prop, ordine=_prossimo(db, MissioneFinale, prop), titolo=_titolo(dati.titolo),
                       descrizione=_testo_pulito(dati.descrizione), fallimento=dati.fallimento, segreto=dati.segreto,
                       scadenza_s=dati.scadenza_s,
                       scade_a=(_ora_della(db, db.get(MissionePartecipazione, prop["partecipazione_id"])) + dati.scadenza_s
                                if "partecipazione_id" in prop and dati.scadenza_s is not None else None),
                       apre_missione_id=_apre(db, dati.apre_missione_id), exp_pct=dati.exp_pct or None)
    _imposta_committente(db, f, dati.committente)
    db.add(f)
    db.flush()
    _imposta_condizioni(db, f, dati.condizioni)
    _salva_ricompense(db, dati.ricompense, finale_id=f.id)
    _salva_reputazioni(db, dati.reputazione, finale_id=f.id)
    return f


def modifica_finale(db: Session, f: MissioneFinale, dati: FinaleModifica) -> MissioneFinale:
    """Il Master cambia un finale (D246): anche il committente (D249: lo eredita qualcuno), la scadenza, il tempo
    che resta. Cambiare la scadenza di un finale di una partecipazione la fa ripartire piena dall'ora di adesso
    (D261); un finale scaduto che riceve dei secondi (`secondi_rimasti` o `scadenza_s`) torna aperto. Zero secondi
    rimasti = scade adesso."""
    _aperto(db, f)
    campi = dati.model_fields_set
    adesso = _ora_della(db, db.get(MissionePartecipazione, f.partecipazione_id)
                        if f.partecipazione_id is not None else None)  # D482
    if "titolo" in campi and dati.titolo is not None:
        f.titolo = _titolo(dati.titolo)
    if "descrizione" in campi:
        f.descrizione = _testo_pulito(dati.descrizione)
    if "fallimento" in campi and dati.fallimento is not None:
        f.fallimento = dati.fallimento
    if "committente" in campi:
        _imposta_committente(db, f, dati.committente)
    if "rivelato" in campi and dati.rivelato is not None:
        f.rivelato_at = (f.rivelato_at or _ora()) if dati.rivelato else None
    if "scadenza_s" in campi:
        f.scadenza_s = dati.scadenza_s
        if f.partecipazione_id is not None:
            f.scade_a = adesso + dati.scadenza_s if dati.scadenza_s is not None else None
            if dati.scadenza_s is not None or f.scaduto_at:
                f.scaduto_at, f.scadenza_vista = None, False
    if "secondi_rimasti" in campi and f.partecipazione_id is not None:
        if f.scadenza_s is None and dati.secondi_rimasti is not None:
            raise MissioneNonValida("Il finale non ha una scadenza: dagliene una con «scadenza_s».")
        f.scade_a = adesso + dati.secondi_rimasti if dati.secondi_rimasti is not None else None
        if dati.secondi_rimasti:
            f.scaduto_at, f.scadenza_vista = None, False
    if "scadenza_vista" in campi and dati.scadenza_vista is not None:
        f.scadenza_vista = dati.scadenza_vista
    if "apre_missione_id" in campi:
        f.apre_missione_id = _apre(db, dati.apre_missione_id)
    if "ordine" in campi and dati.ordine is not None:
        f.ordine = dati.ordine
    if "condizioni" in campi and dati.condizioni is not None:
        _imposta_condizioni(db, f, dati.condizioni)
    if "ricompense" in campi and dati.ricompense is not None:
        for r in _ricompense(db, finale_id=f.id):
            db.delete(r)
        db.flush()
        _salva_ricompense(db, dati.ricompense, finale_id=f.id)
    if "reputazione" in campi and dati.reputazione is not None:
        _imposta_reputazioni(db, dati.reputazione, finale_id=f.id)
    if "exp_pct" in campi:  # D509: vuota o 0 = nessuna EXP
        f.exp_pct = dati.exp_pct or None
    db.flush()
    if f.partecipazione_id is not None:
        _scadenze(db, adesso, [db.get(MissionePartecipazione, f.partecipazione_id)])
    return f


def elimina_finale(db: Session, f: MissioneFinale) -> None:
    _aperto(db, f)
    db.delete(f)
    db.flush()


# ---- chi conosce

def imposta_conoscenza(db: Session, dati: ConoscenzaIn) -> tuple[Character | Regno, Missione | MissioneObiettivo | MissioneFinale]:
    """Il PG, o i membri di un gruppo (D266), conoscono o non conoscono l'elemento (D250); `conosce` null = torna la
    regola di partenza. Domani anche una gilda o un regno: un'altra colonna di chi conosce, nello stesso vincolo.
    Ritorna chi conosce e l'elemento."""
    elementi = {k: v for k, v in (("missione_id", dati.missione_id), ("obiettivo_id", dati.obiettivo_id),
                                  ("finale_id", dati.finale_id)) if v is not None}
    if len(elementi) != 1:
        raise MissioneNonValida("Indica una missione, un obiettivo o un finale, uno solo.")
    soggetti = {k: v for k, v in (("pg_id", dati.pg_id), ("regno_id", dati.gruppo_id)) if v is not None}
    if len(soggetti) != 1:
        raise MissioneNonValida("Indica chi conosce: un PG o un gruppo, uno solo.")
    (chi, sid), = soggetti.items()
    if accesso.per_id(db, Character if chi == "pg_id" else Regno, sid) is None:
        raise MissioneNonValida(f"{'PG' if chi == 'pg_id' else 'Gruppo'} non trovato: {sid}.")
    (col, eid), = elementi.items()
    el = {"missione_id": missione, "obiettivo_id": obiettivo, "finale_id": finale}[col](db, eid)
    oss = db.get(Character if chi == "pg_id" else Regno, sid)
    if dati.conosce is None:  # D373: una riga di visione del Master; tolta, torna la regola
        r = V.riga(db, oss, el)
        if r is not None:
            V.togli(db, r.id)
    else:
        V.rivela(db, oss, el, "", V.ESATTO if dati.conosce else V.NULLA)
    db.flush()
    return oss, el


# ---------------------------------------------------------------- il tempo (D248)

def _scadenze(db: Session, adesso: int, pars: list[MissionePartecipazione] | None = None) -> None:
    """**Le scadenze si leggono dall'orologio della campagna** (D248, D261): un finale aperto di una partecipazione
    aperta la cui ora di scadenza è arrivata è scaduto; si chiude solo lui (niente fallisce da solo). È la reazione
    all'orologio (`tempo.registra_orologio`): scatta ogni volta che l'orologio si muove, per tutti allo stesso modo;
    si valuta anche quando il Master cambia una scadenza o apre una partecipazione (`pars`: solo quelle). **D482**:
    la partecipazione di un PG si legge al presente del PG (`_ora_della`), non all'orologio: scatta anche quando il
    presente del PG si muove (`presenti.avanza`, `indietro`)."""
    ora = _ora()
    for f, p in _aperti_con_scadenza(db, pars, scaduti=False):
        if f.scade_a <= _ora_della(db, p, adesso):
            f.scaduto_at = ora
    db.flush()


def _aperti_con_scadenza(db: Session, pars: list | None, *, scaduti: bool) -> list[tuple]:
    """[(finale, partecipazione)] dei finali non raggiunti con una scadenza, nelle partecipazioni aperte (`pars`:
    solo quelle), scaduti o no."""
    q = (select(MissioneFinale, MissionePartecipazione)
         .join(MissionePartecipazione, MissionePartecipazione.id == MissioneFinale.partecipazione_id)
         .where(MissionePartecipazione.stato == APERTA, MissioneFinale.scade_a.is_not(None),
                MissioneFinale.raggiunto_at.is_(None),
                MissioneFinale.scaduto_at.is_not(None) if scaduti else MissioneFinale.scaduto_at.is_(None)))
    if pars is not None:
        ids = [p.id for p in pars if p is not None]
        if not ids:
            return []
        q = q.where(MissionePartecipazione.id.in_(ids))
    return list(db.execute(q.order_by(MissioneFinale.id)).all())


def _riaperti(db: Session, adesso: int, pars: list | None = None) -> list[MissioneFinale]:
    """I finali scaduti di partecipazioni aperte la cui ora di scadenza è tornata nel futuro (l'orologio è andato
    indietro: D269, D270; o il presente del PG che la tiene, D482). Un finale raggiunto o di una partecipazione
    chiusa non è fra loro."""
    return [f for f, p in _aperti_con_scadenza(db, pars, scaduti=True) if f.scade_a > _ora_della(db, p, adesso)]


def _all_orologio(db: Session, adesso: int) -> None:
    """**La reazione all'orologio** (D248, D261, D269, D270): dice come stanno le scadenze a quell'ora, nei due versi.
    Avanti: un finale aperto la cui ora è passata scade. Indietro (il Master regola l'orologio, «Annulla» di uno
    scontro): un finale scaduto la cui ora torna nel futuro si riapre, con l'avviso da rivedere. Solo nelle
    partecipazioni aperte: ciò che il Master ha chiuso resta chiuso (scelta 3898). D482: le partecipazioni di un PG
    all'ora del suo presente."""
    _scadenze(db, adesso)
    for f in _riaperti(db, adesso):
        f.scaduto_at, f.scadenza_vista = None, False
    db.flush()


def presenti_mossi(db: Session, pg_ids: list[int]) -> None:
    """D482: il presente di questi PG si è mosso (vivere, «Annulla», raggiungere il gruppo): le scadenze delle loro
    partecipazioni si rileggono al nuovo presente, nei due versi."""
    pars = list(db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.stato == APERTA,
                                                                MissionePartecipazione.pg_id.in_(list(pg_ids)))))
    if not pars:
        return
    adesso = _ora_gioco(db)
    _scadenze(db, adesso, pars)
    for f in _riaperti(db, adesso, pars):
        f.scaduto_at, f.scadenza_vista = None, False
    db.flush()


def scadenze_attraversate(db: Session, da: int, a: int) -> list[dict]:
    """**L'avviso del Master che regola l'orologio** (D269): le scadenze che passare dall'ora `da` all'ora `a`
    attraversa, nelle partecipazioni aperte. Avanti: i finali aperti la cui ora arriva (`scade`); indietro: i finali
    scaduti la cui ora torna nel futuro (`riapre`). [{effetto, missione_id, missione, partecipazione_id, titolare,
    finale_id, finale, scade_a}]. D482: la partecipazione di un PG solo se il suo presente è all'orologio (lo segue,
    D468)."""
    if a == da:
        return []
    q = (select(MissioneFinale, MissionePartecipazione)
         .join(MissionePartecipazione, MissionePartecipazione.id == MissioneFinale.partecipazione_id)
         .where(MissionePartecipazione.stato == APERTA, MissioneFinale.scade_a.is_not(None),
                MissioneFinale.raggiunto_at.is_(None)))
    if a > da:
        q, effetto = q.where(MissioneFinale.scaduto_at.is_(None), MissioneFinale.scade_a <= a), "scade"
    else:
        q, effetto = q.where(MissioneFinale.scaduto_at.is_not(None), MissioneFinale.scade_a > a), "riapre"
    out = []
    for f, p in db.execute(q.order_by(MissioneFinale.scade_a, MissioneFinale.id)).all():
        if _ora_della(db, p, da) != da:  # D482: il presente del PG non è all'orologio, non segue la correzione
            continue
        out.append({"effetto": effetto, "missione_id": p.missione_id, "missione": p.missione_titolo,
                    "partecipazione_id": p.id, "titolare": _titolare_api(db, p)["nome"], "finale_id": f.id,
                    "finale": f.titolo, "scade_a": f.scade_a, "calendario": _calendario(db, f.scade_a)})
    return out


def avviso_scadenze(scadenze: list[dict]) -> str:
    """Il testo dell'avviso di `scadenze_attraversate`, per il Master; vuoto se il cambio non ne attraversa."""
    if not scadenze:
        return ""
    righe = [f"«{x['missione']}» ({x['titolare']}): il finale «{x['finale']}» "
             f"{'scade' if x['effetto'] == 'scade' else 'si riapre'}" for x in scadenze]
    return "Il cambio dell'ora attraversa delle scadenze: " + "; ".join(righe) + "."


def avvisi(db: Session) -> list[dict]:
    """Gli avvisi per la plancia del Master (D248, D249), per ogni partecipazione aperta: un finale scaduto (finché
    il Master non l'ha visto), nessun finale aperto (evidente se c'erano finali e sono scaduti tutti), un committente
    morto o sparito su un finale aperto; per ogni partecipazione chiusa, la missione successiva da confermare (D259,
    `missione_successiva`, con `apre_missione_id`). [{tipo, evidente, missione_id, partecipazione_id, finale_id,
    testo}]."""
    out = []
    for p in db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.stato == CHIUSA,
                                                             MissionePartecipazione.successiva.is_(None))
                        .order_by(MissionePartecipazione.id)):
        nuova = _successiva_pendente(db, p)
        if nuova is not None:
            out.append({"tipo": "missione_successiva", "evidente": False, "missione_id": p.missione_id,
                        "partecipazione_id": p.id, "finale_id": None, "apre_missione_id": nuova.id,
                        "testo": f"«{p.missione_titolo}» ({_titolare_api(db, p)['nome']}): è pronta la missione "
                                 f"successiva «{nuova.titolo}». Aprila (anche dopo averla ritoccata) o scartala."})
    for p in db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.stato == APERTA)
                        .order_by(MissionePartecipazione.id)):
        m = db.get(Missione, p.missione_id)
        chi = _titolare_api(db, p)["nome"]
        base = {"missione_id": m.id, "partecipazione_id": p.id}
        fins = finali_di(db, partecipazione_id=p.id)
        aperti = [f for f in fins if _stato_finale(f) == "aperto"]
        for f in fins:
            if f.scaduto_at and not f.scadenza_vista:
                out.append({**base, "tipo": "finale_scaduto", "evidente": False, "finale_id": f.id,
                            "testo": f"«{m.titolo}» ({chi}): il finale «{f.titolo}» è scaduto."})
        for f in aperti:  # D558: le condizioni del finale sono fatte, il Master può chiudere (non si chiude da sola)
            conds = _condizioni(db, f)
            if conds and all(o.spuntato_at is not None for o in conds):
                out.append({**base, "tipo": "finale_pronto", "evidente": True, "finale_id": f.id,
                            "testo": f"«{m.titolo}» ({chi}): le condizioni del finale «{f.titolo}» sono fatte. "
                                     "Chiudila con questo finale?"})
        if not aperti:
            out.append({**base, "tipo": "nessun_finale_aperto", "evidente": bool(fins), "finale_id": None,
                        "testo": f"«{m.titolo}» ({chi}): nessun finale aperto. Aggiungine uno o falla fallire."})
        for f in aperti:
            c = _committente_api(db, f)
            if not c["vivo"]:
                out.append({**base, "tipo": "committente_morto", "evidente": False, "finale_id": f.id,
                            "testo": f"«{m.titolo}» ({chi}): il committente del finale «{f.titolo}», {c['nome']}, "
                                     "è morto o non c'è più. Qualcuno lo eredita, o il finale fallisce."})
    return out


def storico(db: Session) -> list[dict]:
    """D263: le partecipazioni chiuse la cui missione non c'è più (per il Master), con il titolo di allora."""
    return [_partecipazione_api(db, p) for p in db.scalars(
        select(MissionePartecipazione).where(MissionePartecipazione.missione_id.is_(None))
        .order_by(MissionePartecipazione.id))]


# Il nome da mostrare dei tipi di voce che non hanno un modulo fra le richieste di voci (le abilità hanno la loro
# richiesta): solo un'etichetta, nessuna regola
_NOMI_TIPO = {"abilita": "Abilità"}


def voci_per_editor(db: Session) -> list[dict]:
    """Le voci del catalogo fra cui l'editor delle missioni sceglie (scelta 3910): un allegato (ogni voce, D244) o
    una ricompensa (D252, D262). Per ognuna ciò che il suo tipo dichiara, senza casi per tipo: `si_da` (si consegna
    a un personaggio), `quantita` (in più copie), `durata` (dura un tempo, D272), `si_toglie` (una ricompensa può
    toglierla, D342: uno status). Le archiviate no.
    [{id, nome, tipo, tipo_nome, si_da, quantita, durata, durata_necessaria, si_toglie}]."""
    from . import richieste_catalogo as RC  # import locale: le richieste conoscono i moduli delle voci
    out = []
    for v in db.scalars(select(Voce).where(Voce.stato != "archiviata").order_by(Voce.tipo, Voce.nome_norm)):
        t = RC.TIPI_VOCE.get(v.tipo)
        out.append({"id": v.id, "nome": v.nome, "tipo": v.tipo,
                    "tipo_nome": t.nome if t is not None else _NOMI_TIPO.get(v.tipo, v.tipo.capitalize()),
                    "si_da": RC.si_da(v.tipo), "quantita": RC.a_quantita(v.tipo), "durata": RC.a_durata(v.tipo),
                    # D284: la durata va scritta (vuota non vale: uno status «finché l'origine lo mantiene»)
                    "durata_necessaria": bool(RC.durata_da_chiedere(db, v)),
                    # D342: una ricompensa può toglierla invece di darla (uno status e i suoi derivati)
                    "si_toglie": RC.si_toglie(v.tipo)})
    return out


class _LettoreStorico:
    """Chi conosce che cosa di una partecipazione chiusa la cui missione non c'è più (scelta 3906): i PG che c'erano
    (`chi`). La missione non c'è più, quindi non si chiede chi la conosce: un obiettivo o un finale lo conoscono se
    una riga di chi conosce lo dice (del PG o del suo gruppo, D250, D266), altrimenti se non è segreto o è stato
    rivelato. Stessa forma delle domande di `_Lettore`, per `_partecipazione_api`."""

    def __init__(self, let: _Lettore, chi: list[Character]):
        self.let, self.chi = let, chi

    def _conosce(self, pg: Character, chiave: str, el) -> bool:
        r = self.let.per_riga(pg, chiave, el)
        return True if r is None else r

    def conosce_obiettivo(self, pg: Character, o: MissioneObiettivo, _m) -> bool:
        return self._conosce(pg, "obiettivo_id", o)

    def conosce_finale(self, pg: Character, f: MissioneFinale, _m) -> bool:
        return self._conosce(pg, "finale_id", f)

    def qualcuno(self, fn, *args) -> bool:
        return any(fn(pg, *args) for pg in self.chi)


def storico_per_giocatore(db: Session, user: User, pgs: list[Character] | None = None) -> list[dict]:
    """**Il giocatore rilegge la sua storia** (D263, scelta 3906): le partecipazioni chiuse rimaste senza missione di
    cui un suo PG era titolare (il PG, o il gruppo di cui è membro) o fra i membri all'apertura o alla chiusura, con
    solo ciò che conosceva (`_LettoreStorico`). Senza il resoconto, che è del Master. `pgs` = solo quei PG."""
    pgs = pg_che_guarda(db, user) if pgs is None else pgs
    if not pgs:
        return []
    let = _Lettore(db, pgs)
    ids = {pg.id for pg in pgs}
    out = []
    for p in db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.missione_id.is_(None))
                        .order_by(MissionePartecipazione.id)):
        membri = set(db.scalars(select(MissioneMembro.pg_id).where(MissioneMembro.partecipazione_id == p.id,
                                                                   MissioneMembro.pg_id.in_(ids))))
        chi = [pg for pg in pgs if let.tiene(pg, p) or pg.id in membri]
        if chi:
            out.append(_partecipazione_api(db, p, (_LettoreStorico(let, chi), None, set()), pgs=chi))
    return out


# ---------------------------------------------------------------- la missione come fonte (D253, D264)

def _fonte(db: Session, m: Missione) -> CN.FonteEsterna:
    return CN.fonte_esterna(db, TIPO_FONTE, m.id)


def _detenute(db: Session, p) -> list[dict]:
    """Le missioni che il portatore detiene adesso come fonti di concessioni (D253): quelle con una partecipazione
    aperta di cui è titolare (il PG) o di cui il suo gruppo è titolare, e che concedono qualcosa. Solo un immortale
    (D271): un PNG del gruppo no. La cittadinanza non conta (D320): la missione di un regno la detiene chi la fa."""
    if not e_portatore(p) or not immortale(p):
        return []
    che_concedono = CN.esterne_che_concedono(db, TIPO_FONTE)
    if not che_concedono:  # quasi sempre: nessuna missione concede nulla
        return []
    orgs = _orgs_dei_membri(db, p)
    chi = [MissionePartecipazione.regno_id.in_(orgs)] if orgs else []
    if isinstance(p, Character):
        chi.append(MissionePartecipazione.pg_id == p.id)
    if not chi:
        return []
    righe = db.execute(
        select(Missione.id, Missione.titolo, func.min(MissionePartecipazione.aperta_at))
        .join(MissionePartecipazione, MissionePartecipazione.missione_id == Missione.id)
        .where(MissionePartecipazione.stato == APERTA, or_(*chi), Missione.id.in_(che_concedono))
        .group_by(Missione.id, Missione.titolo)).all()
    return [{"voce_id": None, "esterna": ("missione_id", mid), "tipo": TIPO_FONTE, "nome": titolo,
             "acquisito_at": at or ""} for mid, titolo, at in righe]


def _orgs_chi_chiude(db: Session) -> list[int]:
    """Gli id delle organizzazioni il cui tipo ha `incassa_chi_chiude` (D310, D320: i regni)."""
    tipi = OR.tipi_con(db, OR.INCASSA_CHI_CHIUDE)
    return list(db.scalars(select(Regno.voce_id).where(Regno.tipo_id.in_(tipi or [-1])))) or [-1]


def _orgs_dei_membri(db: Session, p) -> list[int]:
    """Le organizzazioni del portatore le cui missioni detiene da membro (D253, D332): tutte tranne quelle il cui
    tipo ha `incassa_chi_chiude` (D320: la missione di un regno la detiene chi la fa)."""
    return [o.voce_id for o in OR.di(db, p) if not OR.ha(db, o, OR.INCASSA_CHI_CHIUDE)]


def _detentori(db: Session, mid: int) -> list:
    m = db.get(Missione, mid)
    return [x for x in titolari_aperti(db, m) if immortale(x)] if m is not None else []


def _nome_fonte(db: Session, mid: int) -> str:
    m = db.get(Missione, mid)
    return m.titolo if m is not None else "una missione"


CN.registra_fonte(TIPO_FONTE, _detenute, _detentori, colonna="missione_id", nome=_nome_fonte, solo_vincolate=True,
                  vincolata_proposta=True)


# ---- una sola partecipazione come fonte (D273)

def _detenute_partecipazioni(db: Session, p) -> list[dict]:
    """Le partecipazioni aperte che il portatore detiene adesso come fonti di concessioni (D273): quelle di cui è
    titolare (il PG) o di cui il suo gruppo è titolare, e che concedono qualcosa. Solo un immortale (D271). Quella di
    un regno la detiene chi fa la stessa missione con una partecipazione aperta sua (D320), non il cittadino."""
    if not e_portatore(p) or not immortale(p):
        return []
    che_concedono = CN.esterne_che_concedono(db, TIPO_FONTE_PARTECIPAZIONE)
    if not che_concedono:
        return []
    orgs = _orgs_dei_membri(db, p)
    chi = [MissionePartecipazione.pg_id == p.id]
    if orgs:
        chi.append(MissionePartecipazione.regno_id.in_(orgs))
    fa = select(MissionePartecipazione.missione_id).where(MissionePartecipazione.stato == APERTA, or_(*chi))
    chi.append(MissionePartecipazione.regno_id.in_(_orgs_chi_chiude(db))
               & MissionePartecipazione.missione_id.in_(fa))  # D320
    righe = db.scalars(select(MissionePartecipazione).where(
        MissionePartecipazione.stato == APERTA, or_(*chi), MissionePartecipazione.id.in_(che_concedono))
        .order_by(MissionePartecipazione.id))
    return [{"voce_id": None, "esterna": ("partecipazione_id", x.id), "tipo": TIPO_FONTE_PARTECIPAZIONE,
             "nome": _nome_partecipazione(db, x.id), "acquisito_at": x.aperta_at or ""} for x in righe]


def _detentori_partecipazione(db: Session, pid: int) -> list:
    p = db.get(MissionePartecipazione, pid)
    return [x for x in _chi_riallineare(db, p) if immortale(x)] if p is not None and p.stato == APERTA else []


def _nome_partecipazione(db: Session, pid: int) -> str:
    p = db.get(MissionePartecipazione, pid)
    if p is None:
        return "una partecipazione"
    return f"{p.missione_titolo} ({_titolare_api(db, p)['nome']})"


CN.registra_fonte(TIPO_FONTE_PARTECIPAZIONE, _detenute_partecipazioni, _detentori_partecipazione,
                  colonna="partecipazione_id", nome=_nome_partecipazione, solo_vincolate=True, vincolata_proposta=True)


def imposta_concessioni(db: Session, m: Missione, dati: ConcessioniIn, applicata_da: int | None = None) -> list[str]:
    """**Ciò che la missione concede finché è aperta** (D253): le concessioni (l'elenco intero, se indicato) e i
    bonus da cui nascono le passive, con il meccanismo di ogni fonte (app/concessioni.py), sempre vincolate. Chi
    detiene già la missione le riceve subito. Ritorna le note."""
    f = _fonte(db, m)
    note: list[str] = []
    try:
        if dati.concessioni is not None:
            note += CN.imposta(db, f, CN.righe_di(dati.concessioni), applicata_da=applicata_da)
        if dati.bonus:
            note += CN.aggiungi_bonus(db, f, CN.bonus_di(dati.bonus), creata_da=applicata_da)
    except CN.ConcessioneNonValida as e:
        raise MissioneNonValida(str(e)) from None
    return note


def _fonte_partecipazione(db: Session, p: MissionePartecipazione) -> CN.FonteEsterna:
    return CN.fonte_esterna(db, TIPO_FONTE_PARTECIPAZIONE, p.id)


def imposta_concessioni_partecipazione(db: Session, p: MissionePartecipazione, dati: ConcessioniIn,
                                       applicata_da: int | None = None) -> list[str]:
    """**Ciò che una sola partecipazione concede finché è aperta** (D273: chi ha scoperto il segreto, non tutti):
    lo stesso meccanismo di `imposta_concessioni`, con la partecipazione come fonte (una fonte per riga). Vale per i
    titolari di quella partecipazione, smette alla sua chiusura. Solo su una partecipazione aperta."""
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa: non concede più nulla.")
    f = _fonte_partecipazione(db, p)
    note: list[str] = []
    try:
        if dati.concessioni is not None:
            note += CN.imposta(db, f, CN.righe_di(dati.concessioni), applicata_da=applicata_da)
        if dati.bonus:
            note += CN.aggiungi_bonus(db, f, CN.bonus_di(dati.bonus), creata_da=applicata_da)
    except CN.ConcessioneNonValida as e:
        raise MissioneNonValida(str(e)) from None
    return note


def membri_cambiati(db: Session, chi: list) -> None:
    """Questi portatori sono entrati in un gruppo o ne sono usciti (app/gruppi.py): ciò che le missioni aperte del
    gruppo concedono comincia o smette di valere per loro (D253)."""
    if chi and (CN.esterne_che_concedono(db, TIPO_FONTE) or CN.esterne_che_concedono(db, TIPO_FONTE_PARTECIPAZIONE)):
        for x in dict.fromkeys(PT.corpo(x) for x in chi):  # D590: riceve il corpo
            CN.allinea(db, x)


# ---------------------------------------------------------------- condividere (D267, D274)

def _offerta(db: Session, oid: int) -> MissioneOfferta:
    o = accesso.per_id(db, MissioneOfferta, oid)
    if o is None:
        raise MissioneNonTrovata("Offerta non trovata.")
    return o


# D274: a chi si condivide, come lo dice un'offerta: {tipo: colonna}. È il punto di estensione dei destinatari. Il
# regno (D274, D310, D322): chi siede in un suo seggio che ha la facoltà di estendere le missioni (un dato del seggio)
# estende il mandato al regno, e l'offerta la decide chi vi siede (`decidono_per_regno`). **Contratto** il PNG
# immortale (D271: quando un PNG potrà
# essere un giocatore, una sua colonna `a_npc_id`, decisa da chi lo gioca). Ognuno con la sua colonna nel vincolo
# `destinatario` della tabella e la sua riga qui, in `_destinatario` e in `_chi_decide`; il resto non cambia.
DESTINATARI = {"pg": ("a_pg_id", Character), "gruppo": ("a_regno_id", Regno), "regno": ("a_regno_id", Regno)}


def _a_chi(db: Session, o: MissioneOfferta) -> tuple[str, int] | tuple[None, None]:
    if o.a_pg_id is not None:
        return "pg", o.a_pg_id
    r = db.get(Regno, o.a_regno_id) if o.a_regno_id is not None else None
    return (OR.etichetta(db, r), r.voce_id) if r is not None else (None, None)


def _destinatario(db: Session, o: MissioneOfferta) -> Character | Regno | None:
    tipo, aid = _a_chi(db, o)
    return db.get(DESTINATARI[tipo][1], aid) if tipo is not None else None


def seduti(db: Session, regno_id: int) -> list[Character]:
    """I PG che siedono in un seggio del regno con la facoltà di estendergli una missione (D274, D322: sedere non
    basta, la facoltà è un dato del seggio)."""
    ids = [pid for _r, pid in RG.con_facolta(db, RG.ESTENDE_MISSIONI, regno_id=regno_id)]
    return list(db.scalars(select(Character).where(Character.id.in_(ids)).order_by(Character.id))) if ids else []


def _regni_con_facolta(db: Session, pg_ids: list[int]) -> list[int]:
    """D322: i regni in cui uno di questi PG siede in un seggio con la facoltà di estendere le missioni."""
    return sorted({rid for rid, _p in RG.con_facolta(db, RG.ESTENDE_MISSIONI, pg_ids=pg_ids)})


def decidono_per_regno(db: Session, regno_id: int) -> set[int]:
    """D274, D310, D322: gli utenti che decidono un'offerta a un regno: i giocatori dei PG che siedono nei suoi seggi
    con la facoltà di estendere le missioni."""
    return {pg.owner_id for pg in seduti(db, regno_id) if pg.owner_id is not None}


def capo_che_decide(db: Session, g: Regno) -> Character | None:
    """D278: chi decide per il gruppo: il capogruppo (il rango di capo, D332), se è un PG (un immortale); None = il
    gruppo non ne ha uno che decida, e decide qualunque giocatore che vi ha un PG."""
    capo = OR.capo(db, g)
    return capo if isinstance(capo, Character) and immortale(capo) and capo.owner_id is not None else None


def decidono_per_gruppo(db: Session, g: Regno) -> set[int]:
    """D278, D274, D322, D332: gli utenti che decidono per un'organizzazione (un'offerta, una missione da prendere):
    il giocatore del capo, se è un PG; altrimenti, se l'organizzazione ha seggi con la facoltà di estendere le
    missioni (un regno), i giocatori dei PG che vi siedono (`decidono_per_regno`); senza quel pezzo (un party), ogni
    giocatore che vi ha un PG."""
    capo = capo_che_decide(db, g)
    if capo is not None:
        return {capo.owner_id}
    if RG.ha_facolta(db, RG.ESTENDE_MISSIONI, g.voce_id):
        return decidono_per_regno(db, g.voce_id)
    return {x.owner_id for x in OR.membri(db, g) if isinstance(x, Character) and x.owner_id is not None}


def _offerta_api(db: Session, o: MissioneOfferta) -> dict:
    p = db.get(MissionePartecipazione, o.partecipazione_id)
    m = db.get(Missione, p.missione_id) if p is not None and p.missione_id is not None else None
    g = db.get(Regno, o.a_regno_id) if o.a_regno_id is not None else None
    capo = capo_che_decide(db, g) if g is not None else None
    return {"id": o.id, "stato": o.stato, "creata_at": o.creata_at, "decisa_at": o.decisa_at,
            # D278: per un gruppo la decide il capogruppo (null = qualunque membro)
            "decide": _entita(db, "pg", capo.id) if capo is not None else None,
            "partecipazione_id": o.partecipazione_id, "nata_id": o.nata_id, "con_progresso": o.con_progresso,
            "missione": ({"id": m.id, "titolo": m.titolo, "rarita": m.rarita, "rarita_id": m.rarita_id, "rarita_nome": rules.rarita_nome(m.rarita),
                          "descrizione": m.descrizione} if m is not None else None),
            "da": _entita(db, "pg", o.da_pg_id),
            "a": _entita(db, *_a_chi(db, o))}


def _gruppi_dei(db: Session, pgs: list[Character]) -> list[int]:
    """Le organizzazioni di cui i PG sono membri (D332)."""
    return sorted({g for v in OR.ids_di(db, [pg.id for pg in pgs]).values() for g in v})


def offerte(db: Session, user: User, pgs: list[Character] | None = None) -> list[dict]:
    """Le offerte di condivisione: il Master tutte; il giocatore quelle fatte o ricevute dai suoi PG e quelle fatte
    al gruppo di un suo PG o a un regno in un cui seggio con la facoltà siede un suo PG (D274, D322). `pgs` = solo
    quelle di quei PG (anche per il Master)."""
    q = select(MissioneOfferta).order_by(MissioneOfferta.id)
    if user.role != "master" or pgs is not None:
        pgs = pg_dell_utente(db, user) if pgs is None else pgs
        ids = [pg.id for pg in pgs] or [-1]
        regni = _regni_con_facolta(db, ids)
        q = q.where(or_(MissioneOfferta.da_pg_id.in_(ids), MissioneOfferta.a_pg_id.in_(ids),
                        MissioneOfferta.a_regno_id.in_(sorted(set(_gruppi_dei(db, pgs)) | set(regni)) or [-1])))
    return [_offerta_api(db, o) for o in db.scalars(q)]


def destinatari(db: Session, user: User) -> dict:
    """A chi un giocatore può offrire una missione (D267, D274, passo 3): i PG degli altri giocatori, con il nome del
    giocatore, i gruppi e i regni in un cui seggio con la facoltà siede un suo PG (D274, D322: il Master, tutti); solo
    i nomi. Il Master:
    tutti i PG. Chi accetta lo decide poi `condividi`."""
    q = select(Character).order_by(Character.name, Character.id)
    if user.role != "master":
        q = q.where(Character.owner_id.is_not(None), Character.owner_id != user.id)
    giocatori = {u.id: u.display_name or u.username for u in db.scalars(select(User))}
    return {"pg": [{"id": c.id, "nome": c.name, "giocatore": giocatori.get(c.owner_id, "")} for c in db.scalars(q)],
            # D332: «gruppi» = le organizzazioni che non sono regni (un party, una gilda, un casato)
            "gruppi": [{"id": g.voce_id, "nome": g.voce.nome} for g in OR.tutte(db, archiviate=False)
                       if not OR.ha(db, g, OR.CITTADINANZA)],
            "regni": [{"id": r.voce_id, "nome": r.voce.nome} for r in _regni_di(db, user)]}


def _regni_di(db: Session, user: User) -> list[Regno]:
    """I regni a cui l'utente può estendere una missione (D274, D322): quelli in un cui seggio con la facoltà siede
    un suo PG; il Master tutti quelli non archiviati."""
    q = (select(Regno).join(Voce, Voce.id == Regno.voce_id).where(Voce.stato != "archiviata")
         .where(Regno.tipo_id.in_(OR.tipi_con(db, OR.CITTADINANZA) or [-1])).order_by(Voce.nome_norm))
    if user.role != "master":
        q = q.where(Regno.voce_id.in_(_regni_con_facolta(db, [pg.id for pg in pg_dell_utente(db, user)]) or [-1]))
    return list(db.scalars(q))


def condividi(db: Session, user: User, p: MissionePartecipazione, dati: CondivisioneIn) -> MissioneOfferta:
    """**Chi ha accesso a una missione la offre a un altro** (D267, D274). Chi la offre è un PG del giocatore che ha
    accesso alla partecipazione aperta: il titolare (o un membro del gruppo titolare) o il committente di un suo
    finale (un mandante sospettoso ingaggia un secondo). Chi la riceve è il PG di un altro giocatore, o un gruppo (la
    partecipazione che nasce è del gruppo). `con_progresso`: chi riceve parte dagli obiettivi di questa partecipazione
    com'erano all'accettazione, oppure da capo. Nasce un'offerta aperta, che il destinatario accetta o rifiuta."""
    da = db.get(Character, dati.da_pg_id)
    if da is None or not accesso.vede(user, da):
        raise MissioneNonTrovata("Personaggio non trovato.")
    if sum(x is not None for x in (dati.a_pg_id, dati.a_gruppo_id, dati.a_regno_id)) != 1:
        raise MissioneNonValida("Indica a chi la offri: il PG di un altro giocatore, un gruppo o un regno, uno solo.")
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa: non si condivide.")
    if not _Lettore(db, [da]).accede(da, p):
        raise MissioneNonTrovata("Partecipazione non trovata.")  # non ci ha accesso: per lui non esiste
    if dati.a_pg_id is not None:
        a = db.get(Character, dati.a_pg_id)
        if a is None:
            raise MissioneNonValida(f"PG non trovato: {dati.a_pg_id}.")
        if a.owner_id == da.owner_id:
            raise MissioneNonValida("Si condivide con il PG di un altro giocatore (D267).")
        if _Lettore(db, [a]).tiene(a, p):
            raise MissioneInConflitto(f"{a.name} è già fra i titolari di questa partecipazione.")
        nome, col = a.name, MissioneOfferta.a_pg_id
    else:  # D332: un gruppo o un regno sono un'organizzazione, con la stessa colonna
        aid = dati.a_regno_id if dati.a_regno_id is not None else dati.a_gruppo_id
        a = accesso.per_id(db, Regno, aid)
        if a is None:
            raise MissioneNonValida(f"{'Regno' if dati.a_regno_id is not None else 'Gruppo'} non trovato: {aid}.")
        # D274, D322: se l'organizzazione ha seggi con la facoltà (un regno), la estende solo chi vi siede
        if RG.ha_facolta(db, RG.ESTENDE_MISSIONI, a.voce_id) and da.id not in {pg.id for pg in seduti(db, a.voce_id)}:
            raise MissioneInConflitto(f"Estende una missione a {a.voce.nome} solo chi siede in un suo seggio che ne ha "
                                      "la facoltà (D274, D322).")
        if p.regno_id == a.voce_id:
            raise MissioneInConflitto(f"«{a.voce.nome}» è già il titolare di questa partecipazione.")
        nome, col = a.voce.nome, MissioneOfferta.a_regno_id
    aid = a.id if isinstance(a, Character) else a.voce_id
    if db.scalar(select(MissioneOfferta.id).where(MissioneOfferta.partecipazione_id == p.id, col == aid,
                                                  MissioneOfferta.stato == "aperta")) is not None:
        raise MissioneInConflitto(f"{nome} ha già un'offerta aperta per questa missione.")
    o = MissioneOfferta(partecipazione_id=p.id, da_pg_id=da.id, a_pg_id=dati.a_pg_id,
                        a_regno_id=None if isinstance(a, Character) else a.voce_id,
                        con_progresso=dati.con_progresso, stato="aperta", creata_at=_ora())
    db.add(o)
    db.flush()
    return o


def _chi_decide(db: Session, o: MissioneOfferta) -> set[int]:
    """Gli utenti che accettano o rifiutano l'offerta: il giocatore del PG; per un gruppo il giocatore del
    capogruppo, e se il gruppo non ne ha uno ogni giocatore che vi ha un PG (D278, `decidono_per_gruppo`); per un
    regno i giocatori dei PG che siedono nei suoi seggi con la facoltà (D274, D322, `decidono_per_regno`)."""
    a = _destinatario(db, o)
    if isinstance(a, Character):
        return {a.owner_id}
    if isinstance(a, Regno):
        return decidono_per_gruppo(db, a)
    return set()


def _decidibile(db: Session, user: User, o: MissioneOfferta, chi: str) -> None:
    if o.stato != "aperta":
        raise MissioneInConflitto("L'offerta è già chiusa.")
    if user.role == "master":
        return
    if chi == "a":
        if user.id not in _chi_decide(db, o):
            g = db.get(Regno, o.a_regno_id) if o.a_regno_id is not None else None
            capo = capo_che_decide(db, g) if g is not None else None
            if capo is not None and any(isinstance(x, Character) and x.owner_id == user.id for x in OR.membri(db, g)):
                raise MissioneInConflitto(f"Per «{g.voce.nome}» la decide il capogruppo, {capo.name} (D278).")
            raise MissioneNonTrovata("Offerta non trovata.")
        return
    if not accesso.e_suo(user, db.get(Character, o.da_pg_id)):
        raise MissioneNonTrovata("Offerta non trovata.")


def accetta_offerta(db: Session, user: User, o: MissioneOfferta) -> MissionePartecipazione:
    """**Il destinatario accetta l'offerta** (D267, D274): nasce la sua partecipazione (del PG, o del gruppo), entro i
    limiti della missione, copiata da quella condivisa (`apri` con `da`), con il progresso di adesso se l'offerta lo
    porta, altrimenti da capo. Un segreto resta un segreto: rivelato per chi riceve solo se chi condivide lo conosce;
    ciò che chi condivide non conosce arriva come un segreto non rivelato (il Master vede tutto). Le scadenze sono le
    stesse (un'ora dell'orologio della campagna)."""
    _decidibile(db, user, o, "a")
    p = db.get(MissionePartecipazione, o.partecipazione_id)
    if p is None or p.stato != APERTA or p.missione_id is None:
        raise MissioneInConflitto("La missione condivisa non è più aperta per chi l'ha offerta.")
    da = db.get(Character, o.da_pg_id)
    m = db.get(Missione, p.missione_id)
    let = _Lettore(db, [da])
    conosciuto = (lambda el: let.conosce_obiettivo(da, el, m) if isinstance(el, MissioneObiettivo)  # noqa: E731
                  else let.conosce_finale(da, el, m))
    t = TitolareIn(tipo=_a_chi(db, o)[0], id=_a_chi(db, o)[1])
    progresso = None
    if o.con_progresso and not let.tiene(da, p):
        # D279: il committente non vede le spunte: condivide il progresso che i report gli hanno riferito (senza
        # report, da capo)
        ricevuti = _report(db, p.id, a_pg_ids=[da.id])
        detto = _detto(ricevuti)
        adesso = _ora()

        def progresso(el: MissioneObiettivo) -> tuple[str | None, int]:
            r = detto.get(el.id) or {}
            return (adesso if r.get("spuntato") else None), int(r.get("conteggio") or 0)
    nata = apri(db, m, t, da=p, conosciuto=conosciuto, con_progresso=o.con_progresso, progresso=progresso)
    o.stato, o.decisa_at, o.nata_id = "accettata", _ora(), nata.id
    db.flush()
    return nata


def rifiuta_offerta(db: Session, user: User, o: MissioneOfferta) -> None:
    _decidibile(db, user, o, "a")
    o.stato, o.decisa_at = "rifiutata", _ora()
    db.flush()


def ritira_offerta(db: Session, user: User, o: MissioneOfferta) -> None:
    _decidibile(db, user, o, "da")
    o.stato, o.decisa_at = "ritirata", _ora()
    db.flush()


# ---------------------------------------------------------------- il report al committente (D279)

def committenti_pg(db: Session, pg: Character, p: MissionePartecipazione) -> list[Character]:
    """I PG committenti dei finali della partecipazione che `pg` conosce (a chi può mandare un report), senza lui."""
    m = db.get(Missione, p.missione_id) if p.missione_id is not None else None
    if m is None:
        return []
    let = _Lettore(db, [pg])
    out: dict[int, Character] = {}
    for f in finali_di(db, partecipazione_id=p.id):
        if f.committente_pg_id is not None and f.committente_pg_id != pg.id and let.conosce_finale(pg, f, m):
            c = db.get(Character, f.committente_pg_id)
            if c is not None:
                out.setdefault(c.id, c)
    return list(out.values())


def manda_report(db: Session, user: User, p: MissionePartecipazione, dati: ReportIn) -> MissioneReport:
    """**Il titolare riferisce al committente** (D279): il committente PG non vede le spunte dal vivo; il giocatore che
    tiene la partecipazione gli manda la fotografia degli obiettivi che conosce, adesso, e una nota. Lo manda il PG
    del giocatore che la tiene (titolare o membro del gruppo titolare) a un PG committente di un finale che conosce."""
    da = accesso.per_id(db, Character, dati.da_pg_id)
    if da is None or not accesso.vede(user, da):
        raise MissioneNonTrovata("Personaggio non trovato.")
    let = _Lettore(db, [da])
    if not let.accede(da, p):
        raise MissioneNonTrovata("Partecipazione non trovata.")  # per lui non esiste
    if not let.tiene(da, p):
        raise MissioneNonValida(f"Il report lo manda chi fa la missione: {da.name} non è fra i titolari (D279).")
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa: il resoconto l'ha registrata, non serve un report.")
    possibili = committenti_pg(db, da, p)
    if dati.a_pg_id is None:
        if not possibili:
            raise MissioneInConflitto("Nessun finale che conosci ha un committente PG a cui riferire (D279).")
        if len(possibili) > 1:
            raise MissioneNonValida("I committenti sono più di uno: indica a chi mandi il report ("
                                    + ", ".join(c.name for c in possibili) + ").")
        a = possibili[0]
    else:
        a = next((c for c in possibili if c.id == dati.a_pg_id), None)
        if a is None:
            raise MissioneNonValida("Il report va al PG committente di un finale che conosci (D279).")
    m = db.get(Missione, p.missione_id)
    noti = [o for o in obiettivi_di(db, partecipazione_id=p.id) if let.conosce_obiettivo(da, o, m)]
    if dati.obiettivi is not None:  # D285: riferisce solo ciò che sceglie, fra ciò che conosce
        scelti = set(dati.obiettivi)
        if scelti - {o.id for o in noti}:
            raise MissioneNonValida("Puoi riferire solo obiettivi di questa missione che conosci (D285).")
        noti = [o for o in noti if o.id in scelti]
    foto = [{"id": o.id, "testo": o.testo, "spuntato": o.spuntato_at is not None, "conteggio": o.conteggio,
             "conteggio_totale": o.conteggio_totale, "segreto": o.segreto} for o in noti]
    r = MissioneReport(partecipazione_id=p.id, da_pg_id=da.id, da_nome=da.name[:120], a_pg_id=a.id, obiettivi=foto,
                       nota=dati.nota.strip()[:REPORT_NOTA_MAX], **sessioni.quando_di(db, da.id))  # D540
    db.add(r)
    db.flush()
    return r


# ---------------------------------------------------------------- prendersi una missione conosciuta (D280)

def prendi(db: Session, user: User, m: Missione, dati: PresaIn) -> MissionePartecipazione:
    """**Il giocatore prende da sé una missione che conosce** (D280: una taglia affissa). Si apre la partecipazione
    del suo PG o, con `per_gruppo`, del gruppo di quel PG: per il gruppo decide chi decide per lui (D278: il
    capogruppo; senza capogruppo, qualunque membro). Valgono i limiti della missione (D256: le chiusure riuscite, le
    partecipazioni dello stesso titolare) e il titolare non deve averne già una aperta. Il Master la vede nel
    promemoria come ogni partecipazione aperta."""
    pg = pg_di(db, user, dati.pg_id)
    let = _Lettore(db, [pg])
    if not let.conosce_missione(pg, m):
        raise MissioneNonTrovata("Missione non trovata.")  # di ciò che non conosce non sa nemmeno che esiste
    if let.fermo(m) is not None:  # D525: la conosce ferma al rifiuto; prenderla di nuovo passa da un'offerta nuova
        raise MissioneInConflitto(f"{pg.name} ha rifiutato «{m.titolo}»: il Master può offrirgliela di nuovo.")
    if dati.per_gruppo:
        g = gruppi.gruppo_di(db, pg)
        if g is None:
            raise MissioneNonValida(f"{pg.name} non è in un gruppo.")
        if user.role != "master" and user.id not in decidono_per_gruppo(db, g):
            capo = capo_che_decide(db, g)
            raise MissioneInConflitto(f"Per «{g.voce.nome}» la prende il capogruppo"
                                      + (f", {capo.name}" if capo is not None else "") + " (D278).")
        t, col, nome = TitolareIn(tipo="gruppo", id=g.voce_id), MissionePartecipazione.regno_id, g.voce.nome
    else:
        t, col, nome = TitolareIn(tipo="pg", id=pg.id), MissionePartecipazione.pg_id, pg.name
    if db.scalar(select(MissionePartecipazione.id).where(MissionePartecipazione.missione_id == m.id, col == t.id,
                                                         MissionePartecipazione.stato == APERTA)) is not None:
        raise MissioneInConflitto(f"{nome} ha già «{m.titolo}» in corso.")
    return apri(db, m, t)


# ---------------------------------------------------------------- la missione offerta da un PNG (D509)

# D527: ciò che il rifiuto non ferma: l'identità, le partecipazioni (chi rifiuta non ne ha) e l'ora stessa
FUORI_ISTANTANEA = ("id", "partecipazioni", "ferma_al")


def _offerta_png(db: Session, oid: int) -> MissioneOffertaPng:
    o = accesso.per_id(db, MissioneOffertaPng, oid)
    if o is None:
        raise MissioneNonTrovata("Offerta non trovata.")
    return o


def _offerta_png_api(db: Session, o: MissioneOffertaPng) -> dict:
    m = db.get(Missione, o.missione_id)
    da = (_entita(db, "npc", o.da_npc_id) if o.da_npc_id is not None
          else {"tipo": "assente", "id": None, "nome": o.da_nome, "presente": False})
    return {"id": o.id, "stato": o.stato, "nota": o.nota, "creata_at": o.creata_at, "decisa_at": o.decisa_at,
            "ora": o.ora, "calendario": _calendario(db, o.ora), "partecipazione_id": o.partecipazione_id,
            "missione": {"id": m.id, "titolo": m.titolo, "rarita": m.rarita, "rarita_id": m.rarita_id,
                         "rarita_nome": rules.rarita_nome(m.rarita), "descrizione": m.descrizione,
                         "livello_consigliato": m.livello_consigliato},
            "da": da, "a": _entita(db, "pg", o.a_pg_id)}


def offerte_png(db: Session, user: User, pgs: list[Character] | None = None) -> list[dict]:
    """D509: le missioni offerte da un PNG ancora da decidere: al giocatore quelle ai suoi PG (o a `pgs`); il Master
    senza `pgs` le vede tutte (anche nella scheda di ogni missione, con la storia dei rifiuti)."""
    q = select(MissioneOffertaPng).where(MissioneOffertaPng.stato == "aperta").order_by(MissioneOffertaPng.id)
    if user.role != "master" or pgs is not None:
        pgs = pg_dell_utente(db, user) if pgs is None else pgs
        q = q.where(MissioneOffertaPng.a_pg_id.in_([pg.id for pg in pgs] or [-1]))
    return [_offerta_png_api(db, o) for o in db.scalars(q)]


def offri_da_png(db: Session, m: Missione, dati: OffertaPngIn) -> MissioneOffertaPng:
    """**Il Master offre la missione a un PG da parte di un PNG** (D509): uno stato della missione, «offerta a». Il
    PG la conosce finché l'offerta è aperta e la trova fra le Offerte con chi gliela offre. Un'offerta aperta per lo
    stesso PG basta; dopo un rifiuto (o un ritiro) il Master la offre di nuovo con una riga nuova."""
    pg = accesso.per_id(db, Character, dati.a_pg_id)
    if pg is None:
        raise MissioneNonValida(f"Personaggio non trovato: {dati.a_pg_id}.")
    npc = accesso.per_id(db, Npc, dati.da_npc_id)
    if npc is None:
        raise MissioneNonValida(f"PNG non trovato: {dati.da_npc_id}.")
    if db.scalar(select(MissioneOffertaPng.id).where(MissioneOffertaPng.missione_id == m.id,
                                                    MissioneOffertaPng.a_pg_id == pg.id,
                                                    MissioneOffertaPng.stato == "aperta")) is not None:
        raise MissioneInConflitto(f"«{m.titolo}» è già offerta a {pg.name}: aspetta la risposta o ritirala.")
    if db.scalar(select(MissionePartecipazione.id).where(MissionePartecipazione.missione_id == m.id,
                                                         MissionePartecipazione.pg_id == pg.id,
                                                         MissionePartecipazione.stato == APERTA)) is not None:
        raise MissioneInConflitto(f"{pg.name} ha già «{m.titolo}» in corso.")
    o = MissioneOffertaPng(missione_id=m.id, a_pg_id=pg.id, da_npc_id=npc.id, da_nome=npc.name[:TITOLO_MAX],
                           nota=" ".join(dati.nota.split()), creata_at=_ora(), ora=_ora_gioco(db))
    db.add(o)
    db.flush()
    return o


def _decide_offerta_png(db: Session, user: User, o: MissioneOffertaPng) -> Character:
    pg = db.get(Character, o.a_pg_id)
    if pg is None or not accesso.vede(user, pg) or (user.role != "master" and pg.owner_id != user.id):
        raise MissioneNonTrovata("Offerta non trovata.")
    if o.stato != "aperta":
        raise MissioneInConflitto(f"L'offerta è già {o.stato}.")
    return pg


def accetta_offerta_png(db: Session, user: User, o: MissioneOffertaPng, per_gruppo: bool = False
                        ) -> MissionePartecipazione:
    """D509: il giocatore accetta: la prende come «Me la prendo» (D280), per il suo PG o per il suo gruppo, con gli
    stessi limiti; l'offerta ricorda la partecipazione nata."""
    pg = _decide_offerta_png(db, user, o)
    p = prendi(db, user, missione(db, o.missione_id), PresaIn(pg_id=pg.id, per_gruppo=per_gruppo))
    o.stato, o.decisa_at, o.partecipazione_id = "accettata", _ora(), p.id
    db.flush()
    return p


def rifiuta_offerta_png(db: Session, user: User, o: MissioneOffertaPng) -> None:
    """D509: il giocatore rifiuta: l'offerta esce dalle sue Offerte e il Master vede il rifiuto. La missione resta
    conosciuta com'è adesso per lui (D525, D527: l'`istantanea`)."""
    pg = _decide_offerta_png(db, user, o)
    vista = per_giocatore(db, missione(db, o.missione_id), [pg])
    if vista is not None:
        o.istantanea = {k: v for k, v in vista.items() if k not in FUORI_ISTANTANEA}
    o.stato, o.decisa_at = "rifiutata", _ora()
    db.flush()


def ritira_offerta_png(db: Session, user: User, o: MissioneOffertaPng) -> None:
    """D509: il Master ritira un'offerta ancora aperta."""
    if user.role != "master":
        raise MissioneNonTrovata("Offerta non trovata.")
    if o.stato != "aperta":
        raise MissioneInConflitto(f"L'offerta è già {o.stato}.")
    o.stato, o.decisa_at = "ritirata", _ora()
    db.flush()


# ---------------------------------------------------------------- la proposta del giocatore (D254)

class ContenutoMissione(BaseModel):
    """La missione che un giocatore propone per un suo PG (D254): solo il titolo e ciò che racconta, con la rarità
    (D275: necessaria). Il Master la accetta (anche modificata) e la struttura. Lo schema lascia la rarità facoltativa
    perché una proposta di prima senza rarità si legga ancora: proporla così è rifiutato (`proponi`), accettarla senza
    sceglierla anche (`_esegui_proposta`)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    titolo: str = Field(min_length=1, max_length=TITOLO_MAX)
    descrizione: str = Field("", max_length=DESCRIZIONE_MAX)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    livello_consigliato: int | None = Field(None, ge=1, le=LIVELLO_MAX)


class NonPermesso(Exception):
    """Il PG non è di chi propone."""


def proponi(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    try:
        c = ContenutoMissione.model_validate(contenuto)
    except ValidationError as e:
        dove = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'contenuto'}: {x['msg']}" for x in e.errors()[:5])
        raise decisioni.DecisioneNonValida(f"Contenuto non valido: {dove}.") from None
    pg = db.get(Character, c.pg_id)
    if pg is None or not accesso.vede(user, pg):
        raise NonPermesso()
    _rarita_missione(db, c.rarita)
    titolo = _titolo(c.titolo)
    testo = (f"{pg.name} si prende un incarico: «{titolo}»."
             + (f"\n{c.descrizione.strip()}" if c.descrizione.strip() else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nSe accetti la missione nasce (origine: il PG) con una partecipazione aperta per lui; poi la "
               "strutturi con obiettivi e finali.")
    return decisioni.proponi(db, TIPO_DECISIONE, {**c.model_dump(mode="json"), "titolo": titolo},
                             autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
                             titolo=f"Missione: {titolo} ({pg.name})", testo=testo[:5000], char_id=pg.id,
                             destinatario_id=pg.owner_id if user.role == "master" else None)


def _esegui_proposta(db: Session, _tk: Ticket, c: ContenutoMissione) -> dict:
    pg = db.get(Character, c.pg_id)
    if pg is None:
        raise decisioni.DecisioneNonValida("Il personaggio non c'è più.")
    if c.rarita is None or (isinstance(c.rarita, str) and not c.rarita.strip()):  # D275
        raise decisioni.DecisioneNonValida("La missione proposta non ha una rarità: sceglila con «Accetta con modifiche» "
                                           "prima di accettarla (D275).")
    try:
        m = crea(db, MissioneIn(titolo=c.titolo, descrizione=c.descrizione or None, rarita=c.rarita,
                                livello_consigliato=c.livello_consigliato, origine=OrigineIn(tipo="pg", id=pg.id)))
        p = apri(db, m, TitolareIn(tipo="pg", id=pg.id))
    except (MissioneNonValida, MissioneInConflitto) as e:
        raise decisioni.DecisioneNonValida(str(e)) from None
    return {"missione_id": m.id, "partecipazione_id": p.id, "titolo": m.titolo, "pg_id": pg.id}


decisioni.registra(TIPO_DECISIONE, ContenutoMissione, _esegui_proposta)


def _registra_tempo() -> None:
    from . import tempo
    if not any(n == "missioni" for n, _ in tempo.OROLOGIO):
        tempo.registra_orologio("missioni", _all_orologio)


_registra_tempo()


# ---------------------------------------------------------------- il calendario (D382)

def _voci_calendario(db: Session, f, lettore) -> list[dict]:
    """La fonte del calendario: le partecipazioni (dall'apertura alla chiusura) e le scadenze dei loro finali. Il
    Master tutte; un PG quelle di cui è titolare lui o una sua organizzazione, della missione che conosce, e dei
    finali che conosce (la visione, D373)."""
    from . import calendario as CAL
    pg = None if lettore.master else lettore.oss
    if not lettore.master and not isinstance(pg, Character):
        return []
    orgs = {r.voce_id for r in OR.di(db, pg, archiviate=False)} if pg is not None else set()

    def sua(p: MissionePartecipazione) -> bool:
        return lettore.master or p.pg_id == pg.id or (p.regno_id is not None and p.regno_id in orgs)

    def chi(p: MissionePartecipazione) -> list[dict]:
        if p.pg_id is not None:
            return [{"tipo": "pg", "id": p.pg_id}]
        return [{"tipo": "regno", "id": p.regno_id}] if p.regno_id is not None else []

    out = []
    q = select(MissionePartecipazione).where(
        MissionePartecipazione.aperta_ora <= f.a,
        or_(MissionePartecipazione.chiusa_ora.is_(None), MissionePartecipazione.chiusa_ora >= f.da))
    for p in db.scalars(q.order_by(MissionePartecipazione.aperta_ora, MissionePartecipazione.id)):
        m = db.get(Missione, p.missione_id) if p.missione_id is not None else None
        if not sua(p) or (m is not None and not lettore.conosce(m)) or (m is None and not lettore.master):
            continue
        titolo = m.titolo if m is not None else p.missione_titolo
        ents = chi(p) + ([{"tipo": "missione", "id": m.id, "nome": m.titolo}] if m is not None else [])
        out.append(CAL.intervallo(CAL.voce(
            db, p.aperta_ora, "missione", dato=("missione", m.id) if m is not None else ("partecipazione", p.id),
            fine=p.chiusa_ora, testo=f"«{titolo}»" + (f", {p.titolare_nome}" if p.titolare_nome else ""),
            entita=ents, stato=p.stato), p.chiusa_ora))
    q = select(MissioneFinale).where(MissioneFinale.partecipazione_id.is_not(None),
                                     MissioneFinale.scade_a >= f.da, MissioneFinale.scade_a <= f.a)
    for fi in db.scalars(q.order_by(MissioneFinale.scade_a, MissioneFinale.id)):
        p = db.get(MissionePartecipazione, fi.partecipazione_id)
        if p is None or not sua(p) or not lettore.conosce(fi):
            continue
        m = db.get(Missione, p.missione_id) if p.missione_id is not None else None
        titolo = m.titolo if m is not None else p.missione_titolo
        stato = "raggiunto" if fi.raggiunto_at else "scaduto" if fi.scaduto_at else ""
        ents = chi(p) + ([{"tipo": "missione", "id": m.id, "nome": m.titolo}] if m is not None else [])
        out.append(CAL.voce(db, fi.scade_a, "scadenza", dato=("finale", fi.id),
                            testo=f"Scade «{fi.titolo}» di «{titolo}»", entita=ents, stato=stato))
    # D387: gli obiettivi spuntati, all'ora di gioco della spunta (quelli spuntati prima della 0091 non l'hanno)
    q = select(MissioneObiettivo).where(MissioneObiettivo.partecipazione_id.is_not(None),
                                        MissioneObiettivo.spuntato_ora >= f.da, MissioneObiettivo.spuntato_ora <= f.a)
    for o in db.scalars(q.order_by(MissioneObiettivo.spuntato_ora, MissioneObiettivo.id)):
        p = db.get(MissionePartecipazione, o.partecipazione_id)
        if p is None or not sua(p) or not lettore.conosce(o):
            continue
        m = db.get(Missione, p.missione_id) if p.missione_id is not None else None
        if m is not None and not lettore.conosce(m):
            continue
        titolo = m.titolo if m is not None else p.missione_titolo
        ents = chi(p) + ([{"tipo": "missione", "id": m.id, "nome": m.titolo}] if m is not None else [])
        out.append(CAL.voce(db, o.spuntato_ora, "obiettivo", dato=("obiettivo", o.id),
                            testo=f"Fatto «{o.testo}» di «{titolo}»", entita=ents, stato="spuntato"))
    return out


def _registra_calendario() -> None:
    from . import calendario
    calendario.registra_fonte("missioni", _voci_calendario)


_registra_calendario()


# ---------------------------------------------------------------- dati di esempio

def seed(db: Session, pg: dict[str, Character], png: Npc | None = None) -> None:
    """Le missioni di esempio, come le quest dei dati di esempio di prima (`pg` = i PG per nome, solo qui):
    «Il Wyrm che non brucia» presa da Kelvin (un obiettivo a conteggio, uno segreto, un finale con la ricompensa
    probabile), «Ambasceria a Qadesh» presa da Eric (Kelvin non la conosce) e «Taglia su Dante», pubblica e senza
    partecipazioni, che Dante non conosce (D250: «tutti tranne lui»)."""
    if tutte(db) or not {"Kelvin", "Eric", "Dante"} <= set(pg):
        return
    wyrm = crea(db, MissioneIn(titolo="Il Wyrm che non brucia", rarita="raro", livello_consigliato=70,
                               descrizione="Un wyrm del fuoco che non brucia: qualcuno lo ha visto sopra le paludi.",
                               origine=OrigineIn(tipo="npc", id=png.id) if png is not None else None))
    o = aggiungi_obiettivo(db, ObiettivoIn(missione_id=wyrm.id, testo="Raccogli gli indizi sul wyrm",
                                           conteggio_totale=3))
    aggiungi_obiettivo(db, ObiettivoIn(missione_id=wyrm.id, testo="Scopri chi protegge il nido", segreto=True))
    aggiungi_finale(db, FinaleIn(missione_id=wyrm.id, titolo="L'uovo di wyrm", condizioni=[o.id],
                                 committente=CommittenteIn(tipo="npc", id=png.id) if png is not None else None,
                                 ricompense=[RicompensaIn(testo="Uovo di Wyrm", rarita="raro", per_ciascuno=False)]))
    p = apri(db, wyrm, TitolareIn(tipo="pg", id=pg["Kelvin"].id))
    next(x for x in obiettivi_di(db, partecipazione_id=p.id) if x.conteggio_totale).conteggio = 2
    qadesh = crea(db, MissioneIn(titolo="Ambasceria a Qadesh", rarita="raro",
                                 descrizione="Portare il messaggio del regno di Valeria alla corte di Qadesh."))
    aggiungi_finale(db, FinaleIn(missione_id=qadesh.id, titolo="Il messaggio consegnato",
                                 committente=CommittenteIn(tipo="mondo")))
    apri(db, qadesh, TitolareIn(tipo="pg", id=pg["Eric"].id))
    taglia = crea(db, MissioneIn(titolo="Taglia su Dante", rarita="epico", pubblica=True, max_chiusure=1,
                                 descrizione="Chi porta Dante alla caserma di Alba Chiara riceve la taglia."))
    aggiungi_finale(db, FinaleIn(missione_id=taglia.id, titolo="Dante consegnato",
                                 committente=CommittenteIn(tipo="mondo"), scadenza_s=24 * 3600,
                                 ricompense=[RicompensaIn(testo="La taglia", rarita="epico", per_ciascuno=False)]))
    imposta_conoscenza(db, ConoscenzaIn(pg_id=pg["Dante"].id, missione_id=taglia.id, conosce=False))
    db.flush()


# ---------------------------------------------------------------- D558: il giocatore dice fatto un passo

class ContenutoPasso(BaseModel):
    """D558: il PG (`pg_id`) che tiene la partecipazione dice fatto l'obiettivo `obiettivo_id`. Se il Master accetta,
    l'obiettivo si spunta come dalla sua plancia; i passi li spunta sempre lui."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    obiettivo_id: int


def proponi_passo(db: Session, user: User, oid: int, pg_id: int, nota: str = "") -> Ticket:
    """La richiesta (D13): la apre il giocatore che tiene la partecipazione, su un obiettivo che conosce e non ancora
    fatto. Non blocca nulla: la missione va avanti, e il Master decide."""
    pg = accesso.per_id(db, Character, pg_id)
    if pg is None or not accesso.vede(user, pg):
        raise MissioneNonTrovata("Personaggio non trovato.")
    o = db.get(MissioneObiettivo, oid)
    p = db.get(MissionePartecipazione, o.partecipazione_id) if o is not None and o.partecipazione_id else None
    let = _Lettore(db, [pg])
    if p is None or not let.tiene(pg, p) or not let.conosce_obiettivo(pg, o, db.get(Missione, p.missione_id)):
        raise MissioneNonTrovata("Obiettivo non trovato.")  # per lui non esiste
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa.")
    if o.spuntato_at is not None:
        raise MissioneInConflitto(f"«{o.testo}» è già fatto.")
    titolo_m = db.get(Missione, p.missione_id).titolo
    testo = (f"{pg.name} dice fatto il passo «{o.testo}» della missione «{titolo_m}»."
             + (f"\n\n{nota.strip()}" if nota.strip() else "")
             + "\n\nSe accetti, il passo si spunta.")
    return decisioni.proponi(db, TIPO_PASSO, {"pg_id": pg.id, "obiettivo_id": o.id},
                             autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
                             titolo=f"Passo fatto: {o.testo} ({pg.name})"[:120], testo=testo[:5000], char_id=pg.id)


def _esegui_passo(db: Session, _tk: Ticket, c: ContenutoPasso) -> dict:
    o = db.get(MissioneObiettivo, c.obiettivo_id)
    p = db.get(MissionePartecipazione, o.partecipazione_id) if o is not None and o.partecipazione_id else None
    if p is None or p.stato != APERTA:
        raise decisioni.DecisioneNonValida("La missione non è più aperta.")
    if o.spuntato_at is None:
        modifica_obiettivo(db, o, ObiettivoModifica(spuntato=True))
    return {"obiettivo_id": o.id, "partecipazione_id": p.id, "spuntato": True}


decisioni.registra(TIPO_PASSO, ContenutoPasso, _esegui_passo)
