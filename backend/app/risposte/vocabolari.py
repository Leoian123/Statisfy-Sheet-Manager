"""I vocabolari del motore che il client riceve (app/vocabolari.py)."""
from __future__ import annotations

from .base import Forma, campo
from .comuni import Opzione


class UnitaTempo(Forma):
    chiave: str
    uno: str
    tanti: str
    secondi: int


class VocabolariAnteprimaPotenza(Forma):
    gradi: list[int]
    fedi: list[int]


class ParteLuogo(Forma):
    v: str
    nome: str
    gradi: list[str] = campo("che cosa se ne sa, da 0 (niente) a 4 (tutto)")


class VocabolariVisione(Forma):
    gradi: list[str]
    campi: list[Opzione]
    osservatori: list[Opzione]
    dati: list[Opzione]
    narrativo: list[str] = campo("i dati senza campo: grado 0 (non lo sa), 1 (sa che c'è, D596) o 3 (lo sa)")
    portatori: list[str] = campo("i dati che hanno i campi di `campi`")
    luogo: list[ParteLuogo] = campo("le parti di un luogo (D595), ognuna con il suo grado")


class VocabolariTipiAbilita(Forma):
    v: str
    nome: str
    plurale: str


class VocabolariOrganizzazioniFlag(Forma):
    v: str
    nome: str
    spiega: str


class VocabolariOrganizzazioniGeneriRequisito(Forma):
    v: str
    nome: str
    tipo_voce: str | None


class VocabolariOrganizzazioni(Forma):
    flag: list[VocabolariOrganizzazioniFlag]
    generi_requisito: list[VocabolariOrganizzazioniGeneriRequisito]


class VocabolariComportamentiOgniTipo(Forma):
    rif: str
    per: list[str]


class VocabolariComportamenti(Forma):
    dati_richiesti: dict[str, str | None]
    un_solo: list[str]
    ogni_tipo: VocabolariComportamentiOgniTipo
    flag_danno: list[str]
    si_consumano: list[str]


class VocabolariDiario(Forma):
    title: int
    body: int
    tags: int
    tag: int
    attachments: int


class VocabolariPortatori(Forma):
    v: str
    nome: str
    plurale: str


class RigaMaterialeOpzione(Opzione):
    con_statistica: bool
    con_abilita: bool = campo("D724: vuole un'abilità e il suo grado")


class VocabolariLavoro(Forma):
    """Il lavoro dell'artigiano: che cosa cambia un pezzo, quanto due abilità si aiutano, lo stato di un lavoro, che cosa
    fa chi è stanco."""
    effetti: list[Opzione]
    righe_materiale: list[RigaMaterialeOpzione] = campo("D705: che cosa può portare un materiale")
    legami: list[Opzione]
    stati: list[Opzione]
    come: list[Opzione]
    modi: list[Opzione]
    nuove: list[Opzione]


class Vocabolari(Forma):
    romani: list[str]
    posizioni: list[str]
    distanze: list[str] = campo("le posizioni sull'asse della distanza, in ordine (quelle che «sposta» muove)")
    unita_tempo: list[UnitaTempo] = campo("le unità del tempo di gioco (app/mech.py `CD_SECONDI`): minuti, ore, "
                                          "giorni, settimana, mesi (30 g), anni (360 g, D315)")
    turno_secondi: int = campo("la regola `turno_secondi` (D461)")
    regole: dict[str, float] = campo("D528: i numeri delle regole che i testi del client citano, per chiave "
                                     "(`regola`)")
    atteggiamenti: list[Opzione] = campo("D528: gli atteggiamenti di un PNG, in ordine, con il nome mostrato")
    portatori: list[VocabolariPortatori] = campo("D522: i tipi di portatore (PG, PNG, esemplare) con il nome mostrato")
    anteprima_potenza: VocabolariAnteprimaPotenza = campo("i gradi e i valori di Fede dell'anteprima della potenza "
                                                          "di un miracolo (D16, D67)")
    visione: VocabolariVisione
    tipi_voce: dict[str, str] = campo("tipo di voce → nome mostrato")
    tipi_abilita: list[VocabolariTipiAbilita]
    tipi_richiesta_abilita: list[str]
    organizzazioni: VocabolariOrganizzazioni
    comportamenti: VocabolariComportamenti
    fonti_punti: list[str] = campo("le origini dei punti di una statistica, in ordine (i nomi in "
                                   "`RulesConfig.sources`)")
    diario: VocabolariDiario
    lavoro: VocabolariLavoro
    rarita_del_grado: list[str] = campo("per ogni grado di maestria da 0 a 10, la chiave della rarità del suo colore")
