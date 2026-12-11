# Passo 6a — Catalogo degli status

Applica [SCHEMA.md](../SCHEMA.md) §3.6 e [DECISIONI.md](../DECISIONI.md) D4, D12, D13. Le scelte di costruzione sono le righe 80–99 di «Scelte tecniche». **Al tavolo non cambia nulla**, salvo i due casi limite scritti in «Cosa cambia».

Il passo 6 è diviso in due. Questo è il **6a**: il catalogo e tutto ciò che non sposta gli status. Il **6b** (da fare) salva gli status sul personaggio, passa le durate ai secondi e porta le creature fra le entità.

## Cosa è stato migrato

- **Tabelle nuove** (revisione `0008`): `status` e `status_combinazione`.
- **Catalogo di partenza**: i 35 status che il programma teneva scritti al suo interno, copiati come erano.
  - Per ognuno: nome, descrizione, positivo o negativo, stack massimi, tipo di danno predefinito.
  - **Gelo** ha la soglia 3 e diventa **Congelato**: resta automatico (D12).
  - I **29 modificatori** («salta il turno», «assorbe danni»…) sono ora etichette interne della voce: 37 in tutto sui 35 status.
  - **Invisibile** ha l'etichetta «è un'invisibilità»; **Indebolito** «il valore conta con il segno meno»; **Forma** ha la categoria `forma`.
- **Regole di combinazione**: la tabella nasce vuota. Le crea il Master.
- **Dati dei personaggi**: nessuno. Nei dati reali non c'è nessuno status salvato.
- **Vuoti per scelta**: durata suggerita ed effetti numerici propri dello status. Oggi non esistono.

## Cosa fa ora il programma

- **Nessun controllo sul nome di uno status.** Invisibile e Rivelato, Salvavita, Legame, Spine, Scudo, «Forma: …», «Modifica: …» si riconoscono da etichette interne e categoria. Rinominarli non rompe nulla (lo prova un test).
- **Un solo modulo**, `backend/app/status.py`, legge e scrive status e regole.
- **Derivazione**: uno status può derivare da un altro («Veleno forte» da «Veleno»). Eredita etichette e campi vuoti, e per il programma è anche un Veleno: condizioni, rimozioni e regole di combinazione valgono anche per lui. Una sola funzione risale i genitori.
- **Il nome diventa un id in un punto solo.** Le meccaniche salvate non sono state riscritte: tengono il nome. «veleno» è il Veleno del catalogo.
- **Niente status creati al volo**: un nome che non è nel catalogo resta un'etichetta senza meccanica, come prima, e non diventa mai una voce.
- **Combinazioni (D12)**:
  1. il Master scrive una regola: «Bruciatura + Gelo → Stordito»;
  2. in uno scontro, quando un combattente si trova addosso i due status, lo status si applica comunque e lo scontro prosegue;
  3. fra le richieste del Master compare una **Decisione** con tutte le combinazioni possibili;
  4. accettata: i due status si tolgono e arriva il risultato. Rifiutata: non succede nulla. Con modifiche: il Master sceglie fra più alternative, o cambia risultato e durata.
- **Rotte nuove** per il Master: elenco degli status, crea e togli una regola di combinazione (`docs/API.md`). Nessuna schermata.
- **Frontend**: nessuna modifica visibile. Ogni status sulla plancia porta in più l'id della sua definizione.

## Cosa cambia al tavolo

Due casi limite, voluti da D4; nei dati di oggi non ce n'è nessuno:
1. «veleno» scritto minuscolo in un'abilità ora è il Veleno del catalogo (prima non faceva nulla).
2. Una trasformazione toglie anche uno status «Forma» applicato direttamente da un'abilità.

## Cosa non cambia (e arriva con il 6b)

- Gli status vivono ancora nello stato dello scontro, durano in turni e spariscono alla chiusura.
- Usare un'abilità dalla scheda li trasforma ancora in «effetti» della plancia.
- Il Master non può ancora applicare uno status fuori da uno scontro.
- Le creature restano nello stato dello scontro.

## Status liberi trovati

- **Nei dati reali: nessuno.**
- **Nel programma**: «Bagnato» e «Carica», in due modelli della Forgia. Funzionano come prima. La decisione è tua: [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 6 — status liberi».

## Verifica sui dati reali (24/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato.

1. **Base comune**: una copia portata alla revisione `0007` con il programma di prima; ai primi due personaggi (Kelvin ed Eric) sono state date 32 abilità di prova.
2. **Prima**: una copia della base, con il programma di prima.
3. **Dopo**: un'altra copia della base, portata da `0007` a `0008` con il programma nuovo; `python -m migrations verifica` risponde «Tutto a posto».
4. **Da zero**: una copia intatta (il DB reale non ha ancora nessuna revisione) portata fino a `0008`; verifica «Tutto a posto», 35 status, 37 etichette, 0 regole.

| Risposte | Quante | Differenze |
|---|---|---|
| Regole (`/api/rules`) | 1 | 0 |
| Opzioni della Forgia, con vocabolario e status dell'editor | 1 | 1 |
| Elenco e schede dei personaggi | 1 + 8 | 0 |
| Abilità usabili dalla scheda | 8 | 0 |
| Simulatore (ogni PG, con e senza bonus ai danni) | 16 | 0 |
| Uso di un'abilità dalla scheda (anteprima e uso) | 20 | 0 |
| Scontro dalle API: 58 passi, tiri del server con seme fisso | 58 | 0 |
| Schede dopo l'uso e dopo lo scontro | 4 | 0 |
| Motore: tutti i 74 modelli con i PG veri | 74 | 0 |
| Motore: copione di 28 status applicati e 12 turni | 40 | 0 |

- **L'unica differenza**: nell'elenco degli status dell'editor, Gelo ha ora `"mod": {}` (scelta tecnica 92).
- Lo scontro e i copioni provano: veleno e sanguinamento a turno, Gelo fino alla soglia e Congelato, detonazione che consuma Gelo, Invisibile contro Rivelato, Scudo che assorbe e si somma, Legame, Spine, Salvavita, due forme di seguito, modifiche alle statistiche, Indebolito, Potenziato, Marchio, Sonno che si rompe, dissolvi, ruba buff, purifica, «Bagnato» come condizione e «Carica» come costo.
- Confrontate **554 istanze di status** e **3.548 righe di registro**: stessi nomi, stack, turni, valori, modificatori, stesso ordine.
- Non contate come differenze: la chiave nuova `status_id` su ogni istanza (554) e gli orari (155).

## Test

- Backend: 611 test (590 di prima + 21 nuovi in `tests/test_status.py`).
- Frontend: controllo dei tipi senza errori, 64 test.

## Rimane da fare (non in questo passo)

- **Passo 6b**: `status_istanza`, durate in secondi, creature come esemplari.
- **Editor del catalogo degli status** e schermata delle regole di combinazione; togliere il testo libero dall'editor delle meccaniche.
- **Aggiornare SCHEMA.md §3.6 e §11** con il campo e le due etichette in più, se li approvi.
- **Quattro domande** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md); i punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 6a».
