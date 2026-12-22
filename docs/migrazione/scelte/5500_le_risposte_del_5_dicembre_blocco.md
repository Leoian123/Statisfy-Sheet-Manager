# Scelte tecniche: Le risposte del 5 dicembre, blocco 3 — il motore: D451–D454 (5500–5519)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 5 dicembre, blocco 3 — il motore: D451–D454 (5500–5519)

5500. **D451: `uso._allinea_mana`**, chiamata da `correggi_livello` quando il livello cambia. Per ogni costo al lancio
  della meccanica dell'improvvisato (non stack né cariche): se il valore scritto è `rules.spell_cost(livello di prima,
  combinato)` — come lo scrive `improvvisati.valida` (T1 del 05/12) — diventa quello del livello nuovo; altrimenti
  resta (D418). Il grado è quello dei pezzi del backlash registrati (`_grado_del_costo`; senza, il grado dell'uso).
5501. **Il pagato** prima e dopo è `costo_sul_grado(scritto, fattore_del_costo(L, livello_del_costo(L, [grado])))`
  (D395). I modificatori del costo che valevano al lancio (una passiva che lo riduce, uno status) non si rileggono: la
  differenza è fra le due formule. La differenza passa dal nucleo del portatore (`carica` → `engine.risorsa_di` →
  `salva`), fino al massimo e non sotto 0, come la vita di D421.
5502. **La traccia** sta nella definizione dell'uso, `mana_corretto` = [{risorsa, pagato_prima, pagato_ora, cambio}]
  (cambio + = tolto, − = restituito): l'uso non ha una colonna per i costi, e la definizione è già ciò che il Master
  corregge (livello, meccanica). Nessuna revisione.
5503. **D452: `famigli.dai_exp`** usava già `rules.gain_exp` (l'avanzo di D431); ora, se l'esemplare sale, chiama
  `risorse.piene(e)`, la stessa funzione del level up di un PG. La rettifica del Master (`PATCH`, livello scritto a
  mano) resta una correzione: non riempie le risorse, come per un PG.
5504. **D453**: `uso.per_motore` dà ai comportamenti di una passiva senza intensità la regola `intensita_partenza`
  (prima 0); `modificatori._statistica_modificata` lo stesso (prima 0). Le righe dei modificatori l'avevano già (5444).
  Una concessione con un'intensità scritta (anche 0) o lo status che concede con il suo valore restano come sono.
5505. **D454**: nessun codice. Il Mana si paga in `engine.pay` prima di `_cast`; `interrompi_lancio` segna la
  canalizzazione annullata e non restituisce nulla, senza status; `_cast` non canalizza una reazione (5431); `uso._passato`
  è già il massimo (5443). Le prove lo fissano.
5519. I test sono in `backend/tests/test_blocco3_motore.py`.
