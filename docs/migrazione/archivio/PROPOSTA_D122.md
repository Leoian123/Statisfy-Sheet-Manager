# Proposta di conversione per D122 — da confermare prima di eseguirla

D122 chiede: il campo categoria degli status sparisce, ogni categoria diventa uno status capostipite e i suoi status ne diventano derivati; prima di eseguire, la conversione va proposta all'autore, con gli alberi di status esistenti e, per ciascuno, se il comportamento cambia.

Dati letti da una copia del database vero (revisione 0035), in sola lettura.

## Gli alberi di oggi

- **39 status, tutti capostipiti.** Nessuno ha un genitore (`parent_id` vuoto per tutti). Quindi non c'è nessun albero con più di un elemento.
- **Una sola categoria in uso: `forma`**, e la porta un solo status: «Forma» (id 71), lo status di base delle trasformazioni.
- Gli altri 38 status non hanno categoria.

| Albero | Status | Categoria oggi | Con D122 | Il comportamento cambia? |
|---|---|---|---|---|
| Forma | Forma (71) | `forma` | capostipite, `unibile` = no (dichiarato) | vedi sotto |
| ognuno degli altri 38 | lo status stesso | nessuna | capostipite, nulla da dichiarare | **no**: due status senza antenati in comune convivono, come oggi |

## Dove il comportamento cambia: le trasformazioni

Oggi la categoria serve a una sola cosa nel codice. L'operazione di meccanica `trasforma` (`engine.py`) toglie dal bersaglio ogni status della categoria `forma`, poi applica lo status di base «Forma» con un'etichetta: «Forma: Lupo», «Forma: Drago». Lupo e Drago non sono status del catalogo: sono **etichette** sulla stessa istanza di «Forma».

Con D122, senza categoria:
- due etichette dello stesso status sono lo **stesso status riapplicato**, che segue la logica degli stack e non la regola di ramo. Quindi «Lupo, poi Drago» non darebbe più «resta il Drago»;
- per avere il risultato del test di D122 («Lupo, poi Drago → resta il Drago»), Lupo e Drago devono essere **status derivati** da «Forma», non etichette.

**Proposta:**
1. Il campo `status.categoria` sparisce (revisione nuova).
2. «Forma» dichiara `unibile` = no.
3. L'operazione `trasforma` sparisce: una trasformazione è l'applicazione (`status_applica`) di uno status derivato da «Forma», per id. La regola di ramo fa il resto: arrivato il Drago, il Lupo viene tolto.
4. Nessuna meccanica salvata nel database usa oggi `trasforma` (verificato: l'unica abilità attiva salvata è «All In»), quindi non c'è nulla da convertire nelle abilità. I modelli della Forgia che la usano si aggiornano nel codice.
5. Le forme (Lupo, Drago, Rana…) non si creano da sole: le crei tu come status derivati da «Forma» quando servono.

## Che cosa serve in più per la regola di ramo

- Uno status deve poter avere **più genitori** (l'esempio di D122: «Ustione da freddo» ← «Assiderato», «Scottato»). Oggi `status.parent_id` ne ammette uno. Serve una tabella `status_genitore` (come `abilita_genitore` di D99), con la stessa regola di eredità di flag e righe.
- Colonne nuove su `status`: `unibile` (sì/no/non dichiarato), `priorita` (intero, non dichiarato = ereditato), `eccezione_unibile` (sì/no) con `eccezione_priorita`.
- Sull'istanza: l'eccezione data da un'abilità passiva di chi applica (D122, «il valore sta sull'istanza»).
- D12 esteso: una regola di combinazione può avere risultato vuoto.

## Che cosa non cambia

- Due status qualsiasi fra i 38 senza categoria convivono come oggi.
- Lo stesso status riapplicato segue gli stack di oggi.
- Le combinazioni restano richieste, non automatiche.
