# Passo 7 — Piano (abilità)

Concordato con l'autore il 25/11/2026. Decisioni: D59 (nessuna conversione, un'abilità fuori dal catalogo non si usa), D60 (categorie delle skill come elenco del catalogo). Schema: SCHEMA §3.4, §3.5, §4.3, §4.4, §4.7, §4.7b, §7, §9.

Quattro parti, ognuna verificata e committata da sola, nell'ordine:

| Parte | Contenuto |
|---|---|
| 7a | Catalogo: `abilita` (sottotipo skill / incantesimo / miracolo / passiva / attiva), `categoria_skill` (D60), `incantesimo_sfera`, `deriva_da_id`; tipi di danno della `Mech` per id; Gravità = Spatium (D36). Editor del Master e Forgia che scrivono nel catalogo. |
| 7b | `pg_abilita` (grado, %, cicli, albero dei rami, PG o PNG) e `particolarita` (variante, specializzazione). Schermata per dare un'abilità del catalogo a un personaggio. Le abilità vecchie delle schede restano solo leggibili e non si usano (D59). |
| 7c | Uso: scelta del nodo (paradigma), `uso_abilita`, `uso_nodo`, `roll_nodo`; overcast calcolato al lancio sul nodo; le tre letture del grado; i quattro punti di §7 (avvisi al posto dei blocchi). Scontro e «Usa abilità» leggono solo `pg_abilita`. |
| 7d | Richieste `evoluzione`, `variante`, `specializzazione`, `miracolo` con i loro esecutori; potenza dei miracoli `a + b × Fede` (D16, D27); niente blocchi di Fede, classe o favore. |

La contrazione delle colonne vecchie (`skills`, `active_skills`) si propone a fine passo, con conferma (D5).
