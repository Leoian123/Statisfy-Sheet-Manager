# Scelte tecniche: D381, D390: le routine, passo R-1 — il modello, l'approvazione, quando si fa (5100–5109)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D381, D390: le routine, passo R-1 — il modello, l'approvazione, quando si fa (5100–5109)

5100. **Il modello** (revisione 0094): `routine` (il PG, il nome, il contesto, lo stato `proposta`/`approvata`/`rifiutata`, la priorità, gli stop `[{risorsa_id, sotto_pct}]`, l'innesco, la richiesta) e `routine_passo` (l'ordine, l'abilità, la preda `specie_id` + `livello`, la fonte `oggetto_id`, la durata). Tutto per id. Un passo senza preda ha una durata; una preda ha specie e livello insieme. Le due tabelle sono dello stato (`catalogo_json`), non del catalogo.
5101. **L'approvazione** è una richiesta di decisione «routine» (D13; `app/routine.py`): il contenuto è il modello, accettato anche ritoccato. Il Master scrive modelli già approvati. Cambiare contesto, passi o stop (D390) apre una richiesta nuova e ritira quella di prima (`decisioni.ritira`); decide solo l'ultima. Il Master che cambia un modello in attesa lo approva così (la richiesta si ritira). **Rifiutata** non ha un esecutore: lo stato `rifiutata` si legge dalla richiesta respinta.
5102. **Quando si fa** è un innesco «routine» del PG (D358), con la durata del blocco (al più un mese di gioco; una ricorrenza non più breve del blocco). Non avvisa il Master: il blocco si risolverà da sé (R-2). Un modello si pianifica anche prima dell'approvazione; i blocchi di un modello non approvato non si risolveranno. Togliere il modello toglie il blocco.
5103. **Prevale** (D390): pianificare un blocco che si sovrappone, entro un anno di gioco, a quelli di un'altra routine del PG risponde 409 con i conflitti (quale routine, se ricorre, quante volte, la prima); con `prevale` «questa» la routine va sopra tutte quelle in conflitto (`priorita` = la più alta + 1), con «altre» sotto. In ogni blocco vale la routine più alta (a parità, la più recente): una una tantum che prevale toglie un blocco solo, una ricorrente tutti quelli sovrapposti, senza scritture in più.
5104. **L'agenda** (`routine.agenda`, `GET /api/routine/agenda`) e il calendario: i blocchi con quello che li supera. Gli inneschi hanno un gancio nuovo, `Azione.stato`, con cui un'azione dice lo stato di una sua voce: per la routine «superata». Il genere «routine» è nuovo nel calendario; la visione è quella degli inneschi (il PG sa i suoi, gli altri no: D381).
5105. **I test** sono in `backend/tests/test_routine_modello.py`.

