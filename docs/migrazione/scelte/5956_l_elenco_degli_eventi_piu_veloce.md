# Scelte tecniche: L'elenco degli eventi più veloce (22/12) (5956)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### L'elenco degli eventi più veloce (22/12) (5956)

5956. **Ciò che l'elenco degli eventi chiedeva al DB per ogni evento si legge una volta per richiesta**: il nome di chi lo possiede, ciò che concede (alle persone e ai luoghi) e i calendari, con la memoria che c'è già (`app/memo.py`, scelta 3950). Con mille eventi l'elenco impiegava 1,6 secondi, ora 0,25. Ciò che mostra è lo stesso.
