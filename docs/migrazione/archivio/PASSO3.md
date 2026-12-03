# Passo 3 — Statistiche

Applica [SCHEMA.md](../SCHEMA.md) §3.1 e §4.1, [DECISIONI.md](../DECISIONI.md) D6, D9, D21 e [INVENTARI.md](../INVENTARI.md) righe 1, 2, 16, 18, 19. Le scelte di costruzione sono le righe 32–45 di "Scelte tecniche". **Al tavolo non cambia nulla.**

## Cosa è stato migrato

- **Tabelle nuove** (revisione `0005`): `statistica` (una voce del catalogo per ogni statistica, con codice e "di sistema") e `pg_statistica` (le righe della scheda: iniziale, creazione, investiti, level up, altro, titoli, nota, posizione).
- **Dati**: per ogni personaggio, ogni riga del vecchio elenco `characters.stats` è passata tale e quale nella tabella nuova. Ogni codice trovato è diventato una voce del catalogo; sono "di sistema" solo STR, DEX, VIT, INT.
- **Fortuna e Fede**: la voce con codice LCK ha ricevuto l'etichetta `fortuna`. Nessuno ha la Fede: quando nascerà (codice FED/FEDE o nome «Fede») avrà l'etichetta `fede`.
- **Colonna "titoli"**: resta salvata com'è; diventa calcolata al passo 9 (D21).
- **Vecchio elenco `characters.stats`**: è rimasto nel database, intatto, ma il programma non lo legge e non lo aggiorna più. Si toglie più avanti, solo dopo conferma.

## Cosa fa ora il programma

- Un solo modulo (`backend/app/statistiche.py`) legge e scrive le statistiche. Modifica del Master, creazione del personaggio, level up, distribuzione dei punti, titoli, Forgia, scontri, richieste e dati di prova passano tutti da lì.
- Il Master aggiunge una statistica nuova scrivendone codice e nome sulla scheda: la voce del catalogo nasce con lo stesso gesto. Toglierla da una scheda non la toglie dalle altre né dal catalogo.
- Evasione e Bonus Fortuna riconoscono la Fortuna dall'etichetta, non dal codice LCK; la Fede dei miracoli dall'etichetta `fede`. Una sola funzione (`rules.emergent`) cerca una statistica emergente e risponde "assente" se il personaggio non ce l'ha.
- L'elenco fisso dei codici nelle spiegazioni delle formule è stato tolto; i testi mostrati sono gli stessi.
- La Forgia propone le quattro statistiche di sistema più tutte quelle del catalogo; FIN e AUT non hanno più un trattamento speciale. Il frontend legge l'elenco dalle API.
- Le derivate del KI non sono state toccate: passano ai dati al passo 4.

## Verifica sui dati reali (24/11/2026)

Fatta su due copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato.

1. **Prima**: copia portata alla revisione `0004` con il codice precedente; salvata la risposta completa di `GET /api/characters/{id}` per ogni personaggio.
2. **Dopo**: copia migrata con `python -m migrations` (da nessuna revisione a `0005`); `python -m migrations verifica` risponde "Tutto a posto"; salvata la stessa risposta con il codice nuovo.

Risultato della migrazione: **11 voci di statistica** (STR, DEX, VIT, INT di sistema; FIN, AUT, CHA, WIS, SHA, KI, LCK emergenti), **41 righe** per **8 personaggi**, 1 etichetta (`fortuna` su LCK), nessun alias.

| Personaggio | Differenze in `stats`, `totals`, `derived`, `free_points` | Differenze nel resto della risposta |
|---|---|---|
| Kelvin | 0 | 0 |
| Eric | 0 | 0 |
| Corax | 0 | 0 |
| Deniel | 0 | 0 |
| Connor | 0 | 0 |
| Dante | 0 | 0 |
| Kyle | 0 | 0 |
| Lock | 0 | 0 |

Unica differenza di scrittura, non di valore: le 42 celle delle statistiche di Corax erano salvate come `10.0` e ora escono `10` (scelta tecnica 41). Per gli altri sette personaggi la risposta è identica carattere per carattere.

## Test

- Backend: 551 test (536 di prima + 15 nuovi in `tests/test_statistiche.py`).
- Frontend: controllo dei tipi senza errori, 64 test.

## Rimane da fare (non in questo passo)

- **Contrarre** la colonna `characters.stats`, quando lo confermi.
- **Editor delle statistiche del catalogo**: oggi il Master non ha una schermata per cambiare il codice di una statistica emergente o per dare/togliere le etichette `fortuna` e `fede`. Finché non c'è, valgono le etichette di nascita (scelta tecnica 33).
- Nessuna domanda in sospeso sulle regole del gioco.
