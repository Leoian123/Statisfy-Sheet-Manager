# Scelte tecniche: D102, D104: occasione di una vincolata, usi calcolati sul momento (2050–2057)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D102, D104: occasione di una vincolata, usi calcolati sul momento (2050–2057)

Riassunto in [D102_D104.md](../archivio/D102_D104.md). Nessuna revisione: lo schema non cambia. Il codice faceva già ciò che le due decisioni chiedono; sono stati aggiunti solo i test (`test_d102_d104.py`) e una nota in `ricariche.py`.

**L'occasione di una concessione vincolata (D102)**

2050. **L'occasione è la riga di `consegna` che `concessioni._prima_volta` scrive la prima volta che la concessione vale.** La scrive prima di decidere che cosa dare, quindi sempre: con l'insight, con il prestito, e anche quando non c'è nulla da dare (l'abilità non matura progresso). È la stessa riga di D95: nessuna colonna nuova per distinguere «ha dato un insight» da «ha dato un prestito».
2051. **Riprendere la fonte non guarda il grado di adesso.** `_prima_volta` salta ogni concessione già segnata senza confrontare i gradi: chi nel frattempo ha superato il grado concesso, o è sceso sotto, non riceve nulla. Vale per titoli, classi e status vincolanti allo stesso modo.
2052. **L'occasione è della concessione, non dell'abilità.** Una riga di concessione che cambia oggetto è una concessione nuova (scelta di D95, invariata), e un'altra fonte che concede la stessa abilità ha la sua occasione. D102 non lo cambia.
2053. **Imparare l'abilità mentre la fonte manca non riapre nulla.** È il caso già coperto da D95 («chi non la aveva quando la concessione è valsa la prima volta»): ora ha un test con il nome di D102.

**Gli usi disponibili sul momento (D104)**

2054. **La riga `ricarica` non ricorda gli usi per ricarica di quando è partita.** Tiene solo `secondi` e `usi` (quelli spesi). Gli usi disponibili li calcola chi legge, con `calcolo.usi_disponibili(spesi, usi di adesso, scorre)`: una funzione sola per la scheda, per l'elenco di «Usa abilità» e per il motore dello scontro. Non c'è nessun valore in cache da aggiornare.
2055. **Il conto degli spesi non si ritocca quando gli usi scendono.** Con 2 spesi e 1 uso per ricarica la riga resta a 2 e gli usi disponibili sono 0. Se lo status torna mentre la ricarica scorre, i due usi restano spesi: è «non si restituisce nulla».
2056. **`usi_fatti` nell'elenco di «Usa abilità» è «usi per ricarica meno disponibili»**, quindi non supera mai gli usi di adesso (nell'esempio dice 1 di 1, non 2 di 1). È un valore da mostrare; il conto vero è nella riga. Lasciato com'è.
2057. **Una ricarica in corso senza un conto (scritta prima di D96) vale come usi finiti**, anche se gli usi per ricarica poi salgono: non si sa quanti ne siano stati spesi (scelta di D96, invariata). Riguarda solo dati di prima di D96, che l'hosting azzera (D59).

