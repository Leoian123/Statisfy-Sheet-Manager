"""Le missioni (D244-D255)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .calendari import DataCalendario
from .comuni import Breve, EntitaNome, TipoPortatore
from .organizzazioni import RepMissione
from .titoli import Concessione


class EntitaM(Forma):
    """Un'entità come la rende il server: "assente" = c'era e non c'è più (resta il nome di allora, D263)."""
    tipo: TipoPortatore | Literal["gruppo", "voce", "mondo", "nessuno", "assente", "regno"]
    id: int | None
    nome: str
    presente: bool
    voce_tipo: str = forse()


class MissioneAllegati(EntitaM):
    nota: str


class Obiettivo(Forma):
    id: int
    testo: str
    ordine: int
    conteggio: int
    conteggio_totale: int | None
    segreto: bool
    rivelato: bool
    spuntato: bool
    spuntato_at: str | None
    spuntato_ora: int | None = forse("D387: l'ora di gioco della spunta (null: non spuntato, o spuntato prima che "
                                     "si ricordasse)")
    reputazione: list[RepMissione] = forse("D335: la reputazione che dà quando è fatto")


class FinaleCommittente(EntitaM):
    vivo: bool


class FinaleCalendario(Forma):
    secondi: int
    testo: str
    date: list[DataCalendario]


type StatoFinale = Literal["aperto", "scaduto", "raggiunto"]


class RicompensaVoce(Forma):
    id: int
    nome: str
    tipo: str


class Ricompensa(Forma):
    id: int
    testo: str
    voce: RicompensaVoce | None
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    quantita: int | None
    per_ciascuno: bool
    durata_s: int | None = campo("D272: per uno status; vuota = la durata suggerita dal catalogo")
    toglie: bool = forse("D342: la voce si toglie a chi incassa invece di darla (uno status e i suoi derivati: una "
                         "maledizione)")


class FinaleApreMissione(Forma):
    id: int
    titolo: str


class Finale(Forma):
    id: int
    titolo: str
    descrizione: str | None
    ordine: int
    fallimento: bool
    committente: FinaleCommittente
    segreto: bool
    rivelato: bool
    scadenza_s: int | None
    scade_a: int | None
    secondi_rimasti: int | None
    calendario: FinaleCalendario | None
    stato: StatoFinale
    scadenza_vista: bool
    condizioni: list[int]
    pronto: bool
    ricompense: list[Ricompensa]
    apre_missione: FinaleApreMissione | None
    reputazione: list[RepMissione] = forse("D335: la reputazione che dà quando è raggiunto")
    exp_pct: float | None = forse("D509: l'EXP che dà, intera a ogni PG che incassa, in % di un livello; null = "
                                  "nessuna")


type Incassano = Literal["apertura", "chiusura"]


class PartecipazioneFinaleRaggiunto(Forma):
    id: int
    titolo: str
    fallimento: bool


class MembroMissione(Forma):
    tipo: TipoPortatore | Literal["assente"]
    id: int | None
    nome: str


class ResocontoSegreti(Forma):
    obiettivi: list[int]
    finali: list[int]


class ResocontoIncassano(Forma):
    tipo: str
    id: int | None
    nome: str


class Consegna(Forma):
    ricompensa_id: int
    voce_id: int | None
    voce: str | None
    a: ResocontoIncassano
    consegnata: bool
    note: list[str]
    toglie: bool = forse()


class CambioReputazioneA(Forma):
    pg: Breve
    bersaglio: ResocontoIncassano
    valore: int
    fascia: str


class CambioReputazione(Forma):
    """D335, scelta 4281: un cambio di reputazione della chiusura, come lo scrive il resoconto: da quale finale o
    obiettivo (`da`), verso chi (`verso`: il tipo, o «committente»), di quanto, e per ogni PG il bersaglio, il
    valore nuovo e la fascia; `note` se non è cambiata (il committente non è un PNG, il bersaglio non c'è più)."""
    verso: str
    da: str
    valore: int
    a: list[CambioReputazioneA]
    note: list[str]


class ExpData(Forma):
    """D509: l'EXP data a un PG alla chiusura (`riga` = la riga del registro della plancia)."""
    pg: RicompensaVoce
    pct: float
    livello: int
    saliti: int
    riga: str


# D509: alla chiusura, il destino di un obiettivo rimasto aperto.
type EsitoAperto = Literal["non_fatto", "fatto", "nuova"]


class ResocontoObiettiviAperti(Forma):
    id: int
    testo: str
    esito: EsitoAperto
    missione_id: int = forse()


class Resoconto(Forma):
    finale_id: int = campo("`obiettivi` = quanti; gli altri elenchi sono id")
    finale: str
    fallimento: bool
    obiettivi: int
    obiettivi_fatti: list[int]
    segreti: ResocontoSegreti
    segreti_rivelati: ResocontoSegreti
    finali_scaduti: list[int]
    secondi_impiegati: int
    incassano: list[ResocontoIncassano]
    capogruppo: RicompensaVoce | None
    consegne: list[Consegna] = forse()
    reputazione: list[CambioReputazione] = forse()
    exp: list[ExpData] = forse("D509: l'EXP data a ogni PG che incassa")
    obiettivi_aperti: list[ResocontoObiettiviAperti] = forse(
        "D509: che cosa è successo agli obiettivi rimasti aperti")
    chiusa_da: EntitaNome = forse()


class ObiettivoRiferito(Forma):
    """D279: un report del titolare al PG committente: la fotografia degli obiettivi che chi lo manda conosceva, e una
    nota."""
    id: int
    testo: str
    spuntato: bool
    conteggio: int
    conteggio_totale: int | None
    segreto: bool


class Report(Forma):
    id: int
    da: EntitaM
    a: EntitaM
    obiettivi: list[ObiettivoRiferito]
    nota: str
    creato_at: str
    ora: int
    calendario: FinaleCalendario | None


class Partecipazione(Forma):
    id: int
    missione_id: int | None
    missione_titolo: str
    titolare: EntitaM
    stato: Literal["aperta", "chiusa"]
    aperta_at: str
    chiusa_at: str | None
    aperta_ora: int
    chiusa_ora: int | None
    secondi_trascorsi: int
    incassano: Incassano | None
    capogruppo: RicompensaVoce | None
    successiva: Literal["aperta", "scartata"] | None
    obiettivi: list[Obiettivo]
    finali: list[Finale]
    finale_raggiunto: PartecipazioneFinaleRaggiunto | None
    membri_apertura: list[MembroMissione]
    membri_chiusura: list[MembroMissione]
    ricompense: list[Ricompensa]
    resoconto: Resoconto | None = forse()
    concessioni: list[Concessione] = forse()
    riferita: bool = forse("D279: vero = chi guarda ne è solo committente: obiettivi e «pronto» sono quelli "
                           "dell'ultimo report ricevuto")
    report: list[Report] = forse("D279: il Master tutti; il giocatore quelli mandati o ricevuti dai suoi PG")


class RigaConoscenza(Forma):
    id: int
    pg: EntitaM | None
    gruppo: EntitaM | None
    missione_id: int | None
    obiettivo_id: int | None
    finale_id: int | None
    conosce: bool


class OffertaPngMissione(Forma):
    id: int
    titolo: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    descrizione: str | None
    livello_consigliato: float | None


class OffertaPng(Forma):
    """D509: la missione offerta a un PG da parte di un PNG («offerta a»), da accettare o rifiutare."""
    id: int
    stato: Literal["aperta", "accettata", "rifiutata", "ritirata"]
    nota: str
    creata_at: str
    decisa_at: str | None
    ora: int | None
    calendario: FinaleCalendario | None
    partecipazione_id: int | None
    missione: OffertaPngMissione
    da: EntitaM
    a: EntitaM


class Missione(Forma):
    id: int = campo("D275: la rarità è necessaria")
    titolo: str
    rarita: str
    rarita_id: int = forse()
    rarita_nome: str
    livello_consigliato: int | None
    descrizione: str | None
    origine: EntitaM
    max_chiusure: int | None
    max_per_titolare: int | None
    pubblica: bool
    creata_at: str
    chiusure: int
    allegati: list[MissioneAllegati]
    obiettivi: list[Obiettivo]
    finali: list[Finale]
    partecipazioni: list[Partecipazione]
    conoscenza: list[RigaConoscenza] = forse()
    concessioni: list[Concessione] = forse()
    offerte_png: list[OffertaPng] = forse("D509, solo il Master: le offerte da un PNG di questa missione, anche "
                                          "rifiutate e ritirate (dalla più nuova)")
    ferma_al: str | None = forse("D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a "
                                 "quest'ora vera; null = adesso")


class OffertaMissioneMissione(Forma):
    id: int
    titolo: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    descrizione: str | None


class OffertaMissione(Forma):
    id: int
    stato: Literal["aperta", "accettata", "rifiutata", "ritirata"]
    creata_at: str
    decisa_at: str | None
    partecipazione_id: int
    nata_id: int | None
    con_progresso: bool
    decide: EntitaM | None = forse("D278: per un gruppo la decide il capogruppo (null = qualunque membro, o "
                                   "un'offerta a un PG)")
    missione: OffertaMissioneMissione | None
    da: EntitaM
    a: EntitaM


type TipoAvviso = Literal["finale_scaduto", "nessun_finale_aperto", "committente_morto", "missione_successiva",
                          "finale_pronto"]


class Avviso(Forma):
    tipo: TipoAvviso
    evidente: bool
    missione_id: int | None
    partecipazione_id: int
    finale_id: int | None
    apre_missione_id: int = forse()
    testo: str


class ElencoMissioni(Forma):
    missioni: list[Missione]
    offerte: list[OffertaMissione]
    avvisi: list[Avviso] = forse()
    storico: list[Partecipazione] = forse()
    ora_gioco: int = forse()
    offerte_png: list[OffertaPng] = forse("D509: le missioni offerte da un PNG ancora da decidere")


class DestinatariMissionePg(Forma):
    id: int
    nome: str
    giocatore: str


class DestinatariMissione(Forma):
    """A chi si offre una missione (D267, D274): i PG degli altri giocatori e i gruppi, solo i nomi (scelta 3928)."""
    pg: list[DestinatariMissionePg]
    gruppi: list[Breve]
    regni: list[Breve]


class VoceEditor(Forma):
    """Scelta 3910: le voci del catalogo per allegati e ricompense, con ciò che il loro tipo dichiara."""
    id: int
    nome: str
    tipo: str
    tipo_nome: str
    si_da: bool
    quantita: bool
    durata: bool
    durata_necessaria: bool = forse("D284: come ricompensa la durata va scritta (uno status «finché l'origine lo "
                                    "mantiene»)")
    si_toglie: bool = forse("D342: una ricompensa può toglierla invece di darla (uno status)")


class ConNota(Missione):
    note: list[str] = forse()


class EsitoChiusuraNuova(Forma):
    id: int
    titolo: str
    partecipazione_id: int | None


class EsitoChiusura(Missione):
    note: list[str]
    consegne: list[Consegna]
    successiva: FinaleApreMissione | None
    reputazione: list[CambioReputazione] = forse("scelta 4281: i cambi di reputazione, gli stessi del resoconto "
                                                 "(facoltativo: una risposta di prima non li ha)")
    exp: list[ExpData] = forse("D509: l'EXP data e la missione nuova degli obiettivi spostati")
    nuova: EsitoChiusuraNuova | None = forse()


class Orologio(Forma):
    ora_gioco: int
    calendario: FinaleCalendario


class ScadenzaAttraversata(Forma):
    """Una scadenza che il cambio dell'ora attraversa (D269)."""
    effetto: Literal["scade", "riapre"]
    missione_id: int | None
    missione: str
    partecipazione_id: int
    titolare: str
    finale_id: int
    finale: str
    scade_a: int
    calendario: FinaleCalendario | None
