# Passo 4 — Risorse e tempo

Applica [SCHEMA.md](../SCHEMA.md) §3.2 e §4.2, [DECISIONI.md](../DECISIONI.md) D9, D15, D16, D26, D28, D29 e [INVENTARI.md](../INVENTARI.md) righe 3–15. Le scelte di costruzione sono le righe 46–66 di «Scelte tecniche». **Al tavolo cambia solo ciò che è scritto in «Cosa cambia».**

## Cosa è stato migrato

- **Tabelle nuove** (revisione `0006`): `contesto`, `formula`, `formula_termine`, `risorsa`, `risorsa_rigenerazione` (il catalogo) e `pg_risorsa` (il valore attuale di ogni risorsa su ogni scheda).
- **Catalogo di partenza** (valori provvisori, sono le regole che il programma applicava già):

  | Risorsa | Massimo | Rigenerazione |
  |---|---|---|
  | HP — Vita (di sistema) | 100 + VIT×15 | VIT / 10 ogni 60 s in «Fuori combattimento» |
  | MP — Mana (di sistema) | 50 + INT×10 | 15% del massimo di MP ogni 6 s in «Combattimento» |
  | SP — Stamina (di sistema) | 50 + STR×5 + DEX×5 | 25% del massimo di SP ogni 6 s in «Combattimento» |
  | KI (del catalogo) | 100 + KI×8 | VIT / 30 ogni 6 s in «Combattimento»; VIT / 15 ogni 60 s in «Fuori combattimento»; VIT / 5 ogni 60 s in «Meditazione» |

  Tre contesti: «Combattimento» (è quello del turno di scontro), «Fuori combattimento», «Meditazione».
- **Dati dei personaggi**: per ogni PG una riga per HP, MP e SP con il valore che aveva; il KI solo a chi ha la statistica KI.
- **Vecchia colonna `characters.resources`**: è rimasta nel database, intatta, ma il programma non la legge e non la aggiorna più. Si toglie più avanti, solo dopo conferma.

## Cosa fa ora il programma

- **Nessun elenco fisso di risorse.** Barre, costi delle abilità, «spendi» e «ripristina», morte e rinascita, riposo, scontri e simulatore lavorano sulle risorse che il personaggio possiede. Una risorsa nuova del catalogo si comporta come il KI senza toccare il programma.
- **Massimi e rigenerazioni sono dati**, non più formule scritte nel codice: una sola funzione li calcola («base + statistica o massimo di un'altra risorsa × moltiplicatore / divisore»). Una formula che si riferisce a se stessa, o due risorse che dipendono l'una dall'altra, vengono rifiutate con un messaggio chiaro.
- **Il tempo passa in un solo modo**: a fine turno (6 secondi nel contesto del turno di scontro) oppure quando il Master lo fa passare. Ogni risorsa con una regola per quel contesto recupera, mai oltre il massimo; senza regola non recupera.
- **Area Master → «Il tempo passa»**: si spuntano i personaggi, si scrive per quanto (minuti, ore, giorni) e si sceglie facendo cosa. Passando sopra al contesto si leggono le sue regole. Il risultato elenca chi ha recuperato cosa, e ognuno ha una riga nel registro.
- **Un solo modulo** (`backend/app/risorse.py`) legge e scrive risorse, formule e contesti; `backend/app/tempo.py` è l'operazione del tempo, con l'elenco delle reazioni a cui il passo 6 aggiungerà la durata degli status.
- **Frontend**: le barre prendono nome, sigla e colore dalla definizione della risorsa. Per HP, MP, SP e KI l'aspetto è quello di prima.

## Cosa cambia al tavolo

1. **Gli HP si rigenerano fuori dal combattimento** quando il Master fa passare il tempo (VIT/10 al minuto), e così il KI fuori combattimento e in meditazione. Prima erano numeri solo mostrati. (SCHEMA §12, punti 1–2)
2. **Negli scontri il KI sale di un numero intero a turno** (per Corax +17 invece di +16,83), come già sulla scheda.
3. **MP e SP si rigenerano a fine turno per chiunque li possieda**, non solo per i PG. Oggi le creature non li hanno, quindi in pratica non cambia nulla finché non esistono PNG o creature con quelle risorse. (D29)
4. **La Fede non è più fra i costi** delle abilità, e i modelli dei miracoli nascono senza costo. Nei dati non c'era nessun costo in Fede. (D16)
5. **Nello scontro si vede la barra del KI** sulla scheda di chi ce l'ha.
6. Il promemoria «A fine turno» della plancia mostra i numeri («MP +137, SP +840») invece di «+15% e +25%».

Tutto il resto è identico: stessi valori, stessi testi, stesse righe nel registro.

## Verifica sui dati reali (24/11/2026)

Fatta su due copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato.

1. **Prima**: copia portata alla revisione `0005` con il programma di prima; salvata la risposta completa di `GET /api/characters/{id}` per ogni personaggio.
2. **Dopo**: copia migrata con `python -m migrations` (da nessuna revisione a `0006`); `python -m migrations verifica` risponde «Tutto a posto»; salvata la stessa risposta con il programma nuovo.

Risultato della migrazione: **3 contesti, 4 risorse, 10 formule, 25 righe** di risorse per **8 personaggi** (3 a testa, più il KI di Corax).

| Personaggio | Differenze in `resources`, `derived`, `stats`, `totals` | Differenze nel resto della risposta |
|---|---|---|
| Kelvin | 0 | solo il campo nuovo `risorse` |
| Eric | 0 | solo il campo nuovo `risorse` |
| Corax | 0 | solo il campo nuovo `risorse` |
| Deniel | 0 | solo il campo nuovo `risorse` |
| Connor | 0 | solo il campo nuovo `risorse` |
| Dante | 0 | solo il campo nuovo `risorse` |
| Kyle | 0 | solo il campo nuovo `risorse` |
| Lock | 0 | solo il campo nuovo `risorse` |

Valori, massimi, etichette, formule, spiegazioni e ordine delle derivate sono identici carattere per carattere. L'unica aggiunta è `risorse`: l'elenco delle risorse possedute con nome, sigla, colore, valore e massimo, che il frontend usa per le barre.

## Test

- Backend: 575 test (551 di prima + 24 nuovi in `tests/test_risorse.py`).
- Frontend: controllo dei tipi senza errori, 64 test.

## Rimane da fare (non in questo passo)

- **Contrarre** la colonna `characters.resources`, quando lo confermi.
- **Editor del catalogo**: creare risorse e contesti, cambiare formule e rigenerazioni, assegnare una risorsa a un personaggio. Finché non c'è valgono i valori di partenza.
- **Tre domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md); i punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 4».
