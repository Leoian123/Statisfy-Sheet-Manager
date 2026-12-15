# Scelte tecniche: D351, D378: le abilità di comando (5000–5009)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D351, D378: le abilità di comando (5000–5009)

5000. **Un lato nuovo del bersaglio**, `pet` («I propri pet», `mech.SIDES`): vale con ogni forma (singolo, tutti, area, catena, casuale). Nessuna revisione: la meccanica è un dato JSON.
5001. **Il motore** (`engine.propri_pet`): i combattenti vivi con `padrone` = chi agisce; con il comportamento passivo «comanda le evocazioni» anche quelli con `evocazione.fonte` = chi agisce. `pick_targets` sceglie solo lì: singolo = quello scelto, o l'unico; con più pet e nessuna scelta 422 («Scegli quale dei tuoi pet»). Un alleato scelto che non è suo pet non vale. Senza pet `EngineError` prima di ogni costo: lo scontro non cambia (versione e risorse). Un effetto reattivo con il lato `pet` non va sul bersaglio dell'evento.
5002. **«Comanda le evocazioni»** è un comportamento solo delle passive (`catalogo.COMPORTAMENTI_ABILITA`, come percepire e celare), senza dato: non è un modificatore di uno status, quindi il motore lo legge sull'abilità (`engine.passiva_con`, come `immunita_di`) con la sua condizione d'uso. Uno status che lo vuole dare concede la passiva (D113).
5003. **Fuori dallo scontro** (il gesto, `gesto._pet_del_pg`): se un effetto dell'abilità ha il lato `pet` e chi agisce è un PG, i suoi pet vivi con lui (`famigli.con_padrone`) entrano nello stato con `padrone` = chi agisce e dalla sua parte, anche se non scelti; quelli scelti lo diventano. Ciò che cambia su di loro si salva come per ogni bersaglio. Un pet affidato non c'è.
5004. **Nell'interfaccia** il pannello delle azioni dello scontro propone come bersagli i pet di chi agisce e le sue evocazioni (il motore decide se valgono); il gesto non chiede un bersaglio, come per un alleato.
5005. **I test** sono in `backend/tests/test_comandi_pet.py`.
5006. **Un difetto trovato strada facendo**: un pet di una specie senza statistiche proprie non ha la riga della vita e entrava in campo morto. Ora `risorse.dell_esemplare` gli dà la vita dalla scala del suo livello (`rules.scala_del_livello`), come a ogni creatura senza riga. — test: `test_famigli_campo.py::test_un_pet_senza_statistiche_entra_con_la_vita_della_scala`

