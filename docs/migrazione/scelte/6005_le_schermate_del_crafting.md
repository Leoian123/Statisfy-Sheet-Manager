# Scelte tecniche: Le schermate del crafting (26/12) (6005–6009)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le schermate del crafting (26/12) (6005–6009)

6005. **I lavori da confermare si contano nel menu del Master**, su Mondo e sulla linguetta Lavori (`GET /api/tickets/summary`, campo `lavori`). Non diventano richieste: l'elenco delle richieste resta com'è (D196) e la conferma si fa al banco (D664).
6006. **In Mondo → Lavori si sceglie di chi**: un PNG non ha una scheda come il personaggio, e qui il Master vede che cosa sa fare e gli insegna. Usa la stessa schermata della scheda del personaggio.
6007. **Dal lavoro concluso si apre la scheda di ciò che ne è uscito**, se chi ha lavorato l'ha ancora con sé; se no lo si dice.
6008. **Nell'elenco viene prima ciò che aspetta qualcuno**: da confermare, al banco, poi i chiusi. L'ordine lo mette lo schermo, la risposta del server non cambia.
6009. **Un pagamento in oggetti non parla di monete**: il modulo chiede quanti darne e non mostra la casella del resto, che vale solo per le monete (D616).
