"""La lettura di ciò che è datato: voci, porzioni, resoconto della sessione (D382)."""
from __future__ import annotations

from typing import Literal

from .. import calendario
from .base import Forma, campo, forse
from .comuni import Breve


class DataLettaDateMese(Forma):
    id: int
    nome: str
    ordine: int


class DataLettaDate(Forma):
    calendario_id: int
    testo: str
    anno: int
    mese: DataLettaDateMese
    giorno: int
    giorno_anno: int
    settimana: Breve | None
    era: Breve | None
    ora: int
    minuto: int
    secondo: int


class DataLetta(Forma):
    """Una data letta nei calendari (app/calendari.leggi)."""
    secondi: int
    testo: str
    date: list[DataLettaDate]


type GenereVoce = Literal[*calendario.GENERI]


class VoceCalendarioDato(Forma):
    tipo: str
    id: int


class EntitaVoce(Forma):
    tipo: str
    id: int | None
    nome: str = forse()
    nascosto: bool = forse()


class DeltaVoceVerso(Forma):
    tipo: str | None
    id: int | None
    nome: str
    nascosto: bool = forse()


class DeltaVoce(Forma):
    """D387: ciò che una voce cambia e la fonte conosce (la reputazione verso qualcuno, un possedimento che passa)"""
    entita: EntitaVoce
    misura: Literal[*calendario.MISURE]
    verso: DeltaVoceVerso | None
    valore: int


class EsitoRoutineUso(Forma):
    abilita_id: int
    nome: str
    volte: int


class EsitoRoutineRisorsa(Forma):
    risorsa_id: int
    nome: str
    spesa: float = campo("quanto ne hanno speso le abilità")
    prima: float
    dopo: float = campo("alla fine dei passi, con ciò che ha ripreso col tempo")


class EsitoRoutineStop(Forma):
    """una risorsa sotto una soglia, oppure un oggetto finito (D699)"""
    nome: str = campo("della risorsa o dell'oggetto")
    risorsa_id: int | None
    sotto_pct: int | None
    oggetto_id: int | None
    grado: int | None = campo("il grado fino a cui l'oggetto insegnava")


class EsitoRoutineCaduta(Forma):
    """D703: il PG è arrivato a terra, e il blocco finisce in quell'istante"""
    status_id: int | None
    status: str | None = campo("lo status che gli ha tolto più vita; vuoto se non si sa")
    oggetto_id: int | None
    oggetto: str | None = campo("l'oggetto che stava studiando")
    contro: str | None = campo("D706: la preda che l'ha battuto")


class EsitoRoutinePreda(Forma):
    """D706: le prede di quella specie, livello e rarità finite allo stesso modo"""
    specie_id: int
    nome: str
    livello: int
    rarita: str | None = campo("il nome della rarità; vuoto = quella tipica del livello")
    finale: Literal["vinta", "fuggita", "persa", "al_tavolo"]
    quante: int
    exp_pct: float = campo("l'EXP che hanno dato tutte insieme")


class EsitoRoutineBottino(Forma):
    oggetto_id: int
    nome: str
    quantita: int


class EsitoRoutineScontro(Forma):
    """D706: lo scontro che è passato al tavolo e ha fermato la routine"""
    id: int
    nome: str
    finito: bool


class EsitoRoutineProgresso(Forma):
    richiesta_id: int
    stato: Literal["in_attesa", "dato", "rifiutato"]


class EsitoRoutine(Forma):
    """D695: com'è andato un blocco di routine"""
    id: int
    giri: int
    vissuto_s: int
    contesto: Breve
    usi: list[EsitoRoutineUso]
    risorse: list[EsitoRoutineRisorsa]
    stop: EsitoRoutineStop | None = campo("la condizione che l'ha fermata")
    caduta: EsitoRoutineCaduta | None = campo("se il PG è caduto, e perché")
    prede: list[EsitoRoutinePreda] = campo("D706: le prede incontrate")
    bottino: list[EsitoRoutineBottino] = campo("D706: ciò che portavano quelle vinte")
    scontro: EsitoRoutineScontro | None
    avvisi: list[str] = forse("solo al giocatore del PG e al Master")
    progresso: EsitoRoutineProgresso | None = forse("solo al giocatore del PG e al Master: la richiesta di progresso")


class VoceCalendario(Forma):
    chiave: str
    ora: int
    fine: int | None
    genere: GenereVoce
    dato: VoceCalendarioDato = campo("il dato della visione: ciò che il Master rivela")
    testo: str
    entita: list[EntitaVoce]
    delta: list[DeltaVoce] = forse("D387: i delta che la fonte conosce")
    stato: str = campo("detto dalla fonte: scaduto, scattato, ricorre, aperta, chiusa, rotto…")
    quando: Literal["passato", "in_corso", "futuro"]
    data: DataLetta
    data_fine: DataLetta | None
    esito: EsitoRoutine = forse("D695: com'è andato un blocco di routine vissuto, se chi guarda lo sa")


class LetturaCalendario(Forma):
    adesso: DataLetta
    da: int
    a: int
    voci: list[VoceCalendario]
    troncato: bool
    pg: Breve | None
    orologio: DataLetta = forse("D504: solo al Master, l'ora del mondo (con `pg_id`, `adesso` è il presente del PG, "
                                "D472)")


class Porzione(Forma):
    """D387: una porzione del calendario (del Master): una finestra fissa, relativa all'adesso o una sessione del
    tavolo (D389: `sessione` = il numero; `sessione_ultima` = segue la sessione in corso) più un filtro"""
    id: int
    nome: str
    modo: Literal["fissa", "relativa", "sessione"]
    da_ora: int | None
    a_ora: int | None
    prima_s: int | None
    dopo_s: int | None
    sessione: int | None
    sessione_ultima: bool
    generi: list[GenereVoce]
    entita: list[EntitaVoce]
    pg: Breve | None
    da: int | None = campo("la finestra adesso (null: una sessione senza ora d'inizio)")
    a: int | None
    data_da: DataLetta | None
    data_a: DataLetta | None


class ContoGenere(Forma):
    voci: int
    cominciate: int
    finite: int


class MisuraCalendario(Forma):
    misura: Literal[*calendario.MISURE]
    verso: DeltaVoceVerso | None
    valore: int


class RigaRiepilogo(Forma):
    """una riga del riepilogo per entità; `entita` null = le voci di nessuno (il mondo)"""
    entita: EntitaVoce | None
    generi: dict[str, ContoGenere]
    misure: list[MisuraCalendario]


class LetturaPorzione(Forma):
    porzione: Porzione
    adesso: DataLetta
    voci: list[VoceCalendario]
    troncato: bool
    riepilogo: list[RigaRiepilogo]


class ConfrontoPorzioniA(Forma):
    porzione: Porzione
    voci: list[VoceCalendario]
    troncato: bool


class DifferenzaMisure(Forma):
    misura: Literal[*calendario.MISURE]
    verso: DeltaVoceVerso | None
    a: int
    b: int
    differenza: int


class Differenza(Forma):
    generi: dict[str, int]
    misure: list[DifferenzaMisure]


class ConfrontoPorzioniRighe(Forma):
    entita: EntitaVoce | None
    a: RigaRiepilogo | None
    b: RigaRiepilogo | None
    differenza: Differenza


class ConfrontoPorzioni(Forma):
    a: ConfrontoPorzioniA
    b: ConfrontoPorzioniA
    adesso: DataLetta
    righe: list[ConfrontoPorzioniRighe]


class SessioneTavolo(Forma):
    """D389: una sessione del tavolo, con l'ora di gioco a cui è cominciata (null: non si sa) e la fine (l'inizio della
    successiva che ha un'ora; null: dura fino ad adesso)"""
    id: int | None
    numero: int
    ora_inizio: int | None
    data: DataLetta | None
    fine: int | None
    data_fine: DataLetta | None
    corrente: bool
    presenti: list[int] | None = campo("D406: i PG al tavolo (id); null = la sessione non lo dice (le azioni di "
                                       "gruppo toccano tutti); D444: [] = «nessuno al tavolo», uno stato a sé")


class RaccontoSessioneGesti(Forma):
    id: int
    ora_gioco: int | None
    data: DataLetta | None
    chi: str
    abilita: str
    bersagli: list[str]
    esito: str
    presente: bool = forse()


class RaccontoSessioneScontriAlleati(Forma):
    nome: str
    a_terra: bool
    uscito: bool


class RaccontoSessioneScontri(Forma):
    id: int
    nome: str
    esito: Literal["vittoria", "sconfitta", "chiuso", "in corso", "in attesa"]
    round: int | None
    ora_inizio: int | None
    data_inizio: DataLetta | None
    ora_fine: int | None
    data_fine: DataLetta | None
    durata_s: int | None
    alleati: list[RaccontoSessioneScontriAlleati]
    sconfitti: list[str]
    fuggiti: list[str]
    in_piedi: list[str]


class RaccontoSessioneDiario(Forma):
    id: int
    titolo: str
    pg: str | None
    ora_gioco: int | None
    data: DataLetta | None
    visibilita: str
    scritta_nella_sessione: int = forse()


class RaccontoSessioneCadute(Forma):
    scontro_id: int
    scontro: str
    round: int | None
    evento: Literal["a_terra", "rialzato"]
    chi: str
    da: str | None


class RaccontoSessioneImprovvisati(Forma):
    id: int
    ora_gioco: int | None
    data: DataLetta | None
    chi: str
    abilita: str
    scontro_id: int | None
    livello: int = forse()


class RaccontoSessioneBacklash(Forma):
    id: int
    ora_gioco: int | None
    data: DataLetta | None
    chi: str
    abilita: str
    scontro_id: int | None
    fascia: str | None
    fascia_nome: str
    gravita: int | None = forse()
    tiro: int | None = forse()


class RaccontoSessioneRicompense(Forma):
    id: int
    pg_id: int
    pg: str
    exp_pct: float | None
    oggetto_id: int | None
    oggetto: str | None
    quantita: float | None
    scontro_id: int | None
    scontro: str | None
    incontro_id: int | None
    ora_gioco: int | None
    partecipazione_id: int | None


class RaccontoSessioneRegole(Forma):
    id: int
    chiave: str
    nome: str
    prima: float | None
    dopo: float
    utente: str | None
    at: str
    ora_gioco: int
    utente_id: int
    sessione: int


class RaccontoSessione(Forma):
    """D409: il racconto di una sessione. «qualcuno» = chi il PG che guarda non sa che esiste."""
    numero: int
    corrente: bool
    ora_inizio: int | None
    data: DataLetta | None
    fine: int | None
    data_fine: DataLetta | None
    tempo_passato_s: int | None
    adesso: int
    presenti: list[Breve]
    gesti: list[RaccontoSessioneGesti] = campo("`presente` (D423): un gesto altrui visto al tavolo; nome "
                                               "dell'abilità secondo la visione, nessun esito")
    scontri: list[RaccontoSessioneScontri]
    diario: list[RaccontoSessioneDiario] = campo("D450: `scritta_nella_sessione` = la pagina ha la data di questa "
                                                 "sessione ma è stata scritta in un'altra")
    cadute: list[RaccontoSessioneCadute] = campo("D450: chi è rimasto inerme e chi è stato rialzato negli scontri; "
                                                 "`da` = chi l'ha fatto (null: non si sa)")
    improvvisati: list[RaccontoSessioneImprovvisati] = campo(
        "D450: gli incantesimi improvvisati; `livello` solo per chi li legge per intero")
    backlash: list[RaccontoSessioneBacklash] = campo("D450: i backlash avvenuti, con la fascia")
    ricompense: list[RaccontoSessioneRicompense]
    regole: list[RaccontoSessioneRegole] = forse("D419: i cambi di regola della sessione; c'è solo per il Master")
