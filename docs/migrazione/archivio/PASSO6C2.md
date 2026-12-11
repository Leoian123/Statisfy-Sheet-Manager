# Passo 6c-2 — Le risposte D42 e D47–D54 applicate al codice: un solo elenco di status

Applica [DECISIONI.md](../DECISIONI.md) D42, D47, D48, D49, D50, D51, D52, D53, D54 e D39 per gli status. Le scelte di costruzione sono le righe 146–173 di «Scelte tecniche». Completa il [passo 6c-1](PASSO6C1.md).

## Cosa è stato migrato

Revisione `0011`. Nessun valore dei personaggi cambia.

- **Status addosso**: due campi in più. «Visibile al giocatore» (D53), che parte da sì; e i secondi passati dall'ultimo scatto di un danno a turno perenne (D48), che parte da zero.
- **Catalogo degli status**: tre voci nuove.
  - «Bagnato» (D42): negativo, senza effetti propri.
  - «Debolezza post-mortem» e «Slancio di rinascita» (D50): il malus e il bonus della morte.
- **Etichette interne nuove**: «finisce con lo scontro» su Legame e Provocato (D51); «resta dopo la morte» sui due status della morte (D50).
- **Durate suggerite** (D47): scritte solo dove la durata era vuota. La tabella è qui sotto.
- **Effetti scritti a mano sulle plance** (D52): non si convertono. Restano dove sono e la migrazione li elenca nel suo registro. Nei dati reali non ce ne sono.

## Durate suggerite proposte (D47)

Sono valori provvisori: li correggi dall'editor quando ci sarà. Un turno di scontro dura 6 secondi.

| Durata | Status |
|---|---|
| 1 turno | Stordito, Congelato, Inafferrabile, Invulnerabile, Azione extra, Reazione extra, Lancio doppio |
| 2 turni | Immobilizzato, Silenzio, Disarmato, Provocato, Charme, Confuso |
| 3 turni | Veleno, Bruciatura, Sanguinamento, Rigenerazione, Gelo, Sonno, Invisibile, Rivelato, Marchio, Vulnerabile, Resistente, Ferita grave, Potenziato, Indebolito, Furto di vita, Spine, Scudo, Legame, Modifica |
| 5 turni | Bagnato |
| 30 minuti | Slancio di rinascita |
| 1 ora | Debolezza post-mortem |
| nessuna: resta finché non viene rimosso | Forma, Salvavita, Neutrale |

Criterio: uno status che toglie il turno dura un turno; gli altri controlli due; danni, cure e modificatori tre, come lo scudo di una cura in eccesso di oggi.

Dove vale: quando il Master dà uno status senza indicare la durata, per il risultato di una combinazione accettata, per i due status della morte. Un'abilità continua a dire lei quanti turni dura ciò che applica.

## Cosa fa ora il programma

- **D48 — danni e cure a turno anche fuori dagli scontri.**
  - Quando per qualcuno passa il tempo, in qualsiasi contesto, Veleno, Bruciatura, Sanguinamento e Rigenerazione agiscono una volta per ogni turno trascorso, fino alla scadenza.
  - È lo stesso calcolo dell'inizio turno in uno scontro.
  - Rigenerazione e scatti si intrecciano: il risultato non dipende da come il tempo viene diviso.
- **D49 e D51 — dopo lo scontro.** Gli status restano addosso, compresi quelli di controllo. Legame e Provocato si tolgono alla chiusura.
- **D50 — morte.**
  - Chi muore perde gli status senza l'etichetta «resta dopo la morte».
  - Poi, se il livello non è protetto, riceve i due status della morte. Non cambiano ancora i numeri: arrivano con i modificatori (passo 8).
  - «Nuovo scontro» non tocca gli status.
- **D52 — un solo elenco.**
  - La plancia non ha più «Effetti attivi»; «Aggiungi effetto» è «Applica status», del Master.
  - Un'abilità usata dalla scheda applica gli status sul personaggio, con lo stesso meccanismo dello scontro.
  - Il danno dato a mano consuma lo status Scudo.
  - Prima di uno scontro il Master vede gli status già addosso ai personaggi.
- **D53 — status nascosti.**
  - Il Master sceglie se il giocatore vede lo status, quando lo applica o dopo.
  - Il programma non manda mai uno status nascosto a un giocatore, e nei registri che lui legge non lo nomina.
  - Lo status agisce comunque.
- **D54 — per difetto.** Il valore di una risorsa si legge per difetto in ogni schermata e riga di registro (99,6 → 99). Il programma salva e confronta il valore esatto.
- **D42 e D47.** «Bagnato» è nel catalogo; ogni status di partenza ha la sua durata suggerita, e il modulo «Applica status» parte da quella.

## Cosa cambia al tavolo

L'elenco completo, con i numeri di Kelvin, è in [SCHEMA.md](../SCHEMA.md) §12, punti 37–50. In breve:

1. **Un veleno rimasto addosso fa danno anche fuori dallo scontro**, quando fai passare il tempo o alla «Fine turno» della plancia. Lo Scudo assorbe anche quel danno.
2. **Sulla plancia c'è un elenco solo.** Uno status lo applica il Master; il giocatore lo vede e non lo tocca.
3. **Un'abilità usata dalla scheda vale nello scontro successivo**, e chi è stordito non la può usare nemmeno fuori.
4. **Uno status dato senza durata dura quanto suggerito**, non più «finché non lo tolgo».
5. **Legame e Provocato finiscono con lo scontro.**
6. **La morte toglie gli status** e lascia addosso i suoi due, che scadono con il tempo.
7. **Il Master può dare uno status che il giocatore non vede.**
8. **I numeri delle risorse si leggono per difetto**: 776,5 MP sono 776, non 777.
9. **«Riposo del gruppo» e «Nuovo scontro» non tolgono gli status.**

Tutto il resto è identico.

## Verifica sui dati reali (24/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato da questo passo.

- **Migrazione**: dalla `0010` alla `0011`, e dal database com'era prima di ogni revisione fino alla `0011`. In tutti e due i casi `python -m migrations verifica` risponde «Tutto a posto»: 38 status, 35 con durata suggerita, nessuno status addosso, 25 righe di risorse come prima, nessun effetto rimasto sulle plance.
- **Confronto delle risposte**, stesso copione dei passi 6a–6c-1 (schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore; 554 status, 3.547 righe di registro). Prima = programma di prima alla `0010`, dopo = programma nuovo alla `0011`.
  - Poiché ora gli status applicati dalla scheda restano addosso, il copione li toglie prima di aprire lo scontro: così lo scontro parte com'era e si confronta riga per riga.
  - Le differenze sono solo queste:

  | Differenza | Quante | Decisione |
  |---|---|---|
  | riga di registro con gli HP scritti per difetto («HP 17.129» → «HP 17.128») | 152 | D54 |
  | id della riga di uno status, spostato di 4 (le quattro righe nate prima, usando le abilità dalla scheda) | 61 | D52 |
  | «Bagnato» indica lo status del catalogo invece di un'etichetta senza id | 14 | D42 |
  | effetti della plancia nati da «Usa abilità», che ora non ci sono | 13 | D52 |
  | status addosso al PG dopo «Usa abilità», che prima non c'erano | 11 | D52 |
  | registro della plancia e risposta: lo Scudo di una cura in eccesso si somma a quello addosso («Scudo ×2») | 5 | D52 |
  | status nuovi nell'elenco dell'editor delle meccaniche (Bagnato e i due della morte) | 3 | D42, D50 |

  Nessun'altra differenza: danni, tiri, risorse, ordine dei turni, simulatore, schede dei personaggi sono identici.
  - Senza togliere gli status prima dello scontro, lo scontro del copione cambia come deve (D52): Kelvin entra con lo Scudo da 5.200, la forma di lupo e il Salvavita lanciati dalla scheda, Eric con il Legame, e Kelvin chiude lo scontro a 2.890 HP invece che a terra.
- **Rigenerazione e ricariche**, PG per PG (il copione del passo 6c-1): 96 valori su 96 identici.
- **Status dentro e fuori dagli scontri** (il copione del passo 6b): risultato identico, riga per riga.
- **Le differenze volute**, su un'altra copia, con Kelvin:

  | Passo | Risultato |
  |---|---|
  | Veleno 25 per 3 turni, 18 secondi fuori combattimento, da 1.445 HP | 1.375,58 HP: in una volta, 6+6+6, 5+5+8, un secondo per volta |
  | Lo stesso da 2.885 HP e da 20 HP | 2.815,58 e 0, uguali comunque si divida il tempo |
  | Un'ora fuori combattimento con quel Veleno | HP +1.116, Veleno −75, status terminato |
  | Rigenerazione 15 (3 turni) e Sanguinamento 30 (2 turni) con uno Scudo da 40 | +45 e −20: lo scudo ha assorbito 40 |
  | HP 99,6 e un danno di 10 | restano 89,6; il registro dice «HP 89» |
  | Veleno nascosto, poi «Fine turno» del giocatore | il giocatore non ha status; −25 HP; registro «−25 HP.» |
  | Scontro chiuso con Provocato e Stordito su Kelvin, Legame e Silenzio su Eric | restano Stordito e Silenzio |
  | Morte di Kelvin con Veleno e Scudo | livello 77 → 75 · 50%; persi Veleno e Scudo; addosso i due status della morte |

## Prova nel browser

Su un database di prova, come Master e come giocatore:

- «Applica status» sulla plancia di Kelvin: scegliendo Veleno la durata parte da 3 turni; applicato nascosto, con intensità 5.
- Il Master lo vede con l'etichetta «nascosto» e il pulsante per mostrarlo.
- «Fine turno»: HP da 2.410 a 2.405, MP 776 (sono 776,5), registro «−5 HP.».
- Il giocatore di Kelvin: «Nessuno status addosso», nessun «Veleno» nella pagina, nessun pulsante per applicare.
- Morte: il messaggio mostra i due status ricevuti; l'elenco degli status li contiene.
- Avvio di uno scontro, come Master: il riquadro «Status già addosso» elenca quelli di Kelvin.

Le immagini della pagina non erano disponibili in questa sessione: i controlli sono stati fatti leggendo il contenuto della pagina. Vale la pena guardare a occhio il modulo «Applica status» e il messaggio della morte.

## Test

- Backend: 682 test (657 di prima, una ventina aggiornati, più 25 in `tests/test_passo6c2.py`).
- Frontend: controllo dei tipi senza errori, 66 test (64 di prima più 2 sulla formattazione per difetto).

## Rimane da fare

- **Tre domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 6c-2»: se un giocatore può darsi uno status, se il riposo toglie gli status, cosa succede al malus di chi muore due volte.
- **I due status della morte non cambiano i numeri** fino ai modificatori (passo 8).
- **Schermata per gli status di PNG e creature**, e l'editor del catalogo degli status (durate suggerite, etichette).
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 6c-2».
