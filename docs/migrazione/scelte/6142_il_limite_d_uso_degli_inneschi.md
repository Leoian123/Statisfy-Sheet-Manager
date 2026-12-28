# Scelte tecniche: Il limite d'uso degli inneschi (23/12) (6142–6145)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il limite d'uso degli inneschi (23/12) (6142–6145)

6142. **Uno scatto si conta con la stessa funzione dello scudo e del salvavita** (`engine.innesco`, che chiama `segna_uso`), in ogni punto da cui parte un innesco. Conta se almeno un effetto è arrivato a un bersaglio (D642); un effetto ritardato conta quando parte.
6143. **Fuori da uno scontro gli usi «per scontro» di un innesco non si contano**, come prima: altrimenti 24 secondi in una volta darebbero un risultato diverso da 6 secondi per quattro volte.
6144. **Un'abilità attiva che ascolta mentre è mantenuta non spende altri usi**: il suo lo ha speso il lancio, e la sua ricarica non ferma gli inneschi.
6145. **Finiti gli usi restano ciò che la passiva dà «sempre» e il grado in più a un'etichetta**, come per i comportamenti (scelta 2565): tace solo ciò che scatta.
