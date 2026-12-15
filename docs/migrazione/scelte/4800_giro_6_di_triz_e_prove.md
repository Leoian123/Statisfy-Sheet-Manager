# Scelte tecniche: Giro 6 di TRIZ e prove al tavolo della notte del 02–03/12 (scelte 4800–4803)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Giro 6 di TRIZ e prove al tavolo della notte del 02–03/12 (scelte 4800–4803)

4800. **Un'abilità nata al volo è un abbozzo** (D6, come status, oggetti, titoli e specie). `POST /api/abilita` accetta `abbozzo: true` (solo alla creazione; `PATCH` lo rifiuta con 422): la voce nasce con `stato = "abbozzo"` e compare in «Da completare» (D360). Qualunque modifica del Master (`abilita.modifica`) la rende definita (`catalogo.definisci`). La usano `ConcessioniEditor` e la Forgia (`forge/Concesse.tsx`). **Una lingua no**: ha solo il nome, come una statistica (44), e nasce definita.
4801. **Il campo con ricerca in un contenitore a colonna** (`.field`, `.mc-f`) è alto quanto il suo contenuto: la base `flex: 1 1 160px` di `.sr` vale per le righe e in colonna diventava un'altezza di 160px (il buco sopra «Effetto» nell'editor delle meccaniche, e nel modulo «+ Lega pet»). Il chip «abbozzo» dello status non si allarga più a tutta la colonna.
4802. **Cambiando l'effetto, la formula d'ufficio non passa a un effetto che non la chiede.** Un effetto nuovo nasce «Danno» con la formula «Arma»; passando ad «Applica status» (o a un altro effetto fuori da `FORMULA_OPS`) la formula restava, la casella «Usa una formula» risultava spuntata e l'intensità dello status sarebbe stata il danno dell'arma senza che il Master l'avesse scelto. Ora si toglie; chi la vuole la rimette con la casella.
4803. **I test** sono in `backend/tests/test_abilita_abbozzo.py`. Le prove al tavolo sono in DA_RIVEDERE, «Prove al tavolo e TRIZ, giro 6».

