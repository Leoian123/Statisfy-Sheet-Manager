"""I modelli delle risposte (D530): che cosa manda ogni rotta, un modulo per dominio.

Servono a tre cose: la documentazione OpenAPI, i tipi TypeScript del frontend (generati, `npm run tipi`) e il
controllo nei test (`tests/conftest.py`: ogni risposta della suite si confronta con il suo modello). **A run time non
fanno nulla**: una rotta li dichiara con `responses=RISP.forma(…)`, che non tocca la risposta (app/risposte/base.py).

I nomi sono unici in tutto il pacchetto e qui stanno tutti insieme: una rotta scrive `from .. import risposte as RISP`.
"""
from .base import Forma, campo, forma, forse
from .abilita import *
from .accesso import *
from .admin import *
from .avvisi_combinazione import *
from .backlash import *
from .calendari import *
from .calendario import *
from .catalogo import *
from .classi import *
from .comuni import *
from .devozione import *
from .diario import *
from .esiti import *
from .famigli import *
from .fonti import *
from .forgia import *
from .gesto import *
from .gruppi import *
from .improvvisati import *
from .inneschi import *
from .legami import *
from .luoghi import *
from .mech import *
from .missioni import *
from .lavoro import *
from .modificatori import *
from .novita import *
from .offerte import *
from .economia import *
from .mercato import *
from .oggetti import *
from .oggetto_insegna import *
from .oggetto_parti import *
from .organizzazioni import *
from .organizzazioni_giocatore import *
from .partenza import *
from .pg_abilita import *
from .png import *
from .presenti import *
from .preset import *
from .regni import *
from .regni_pubblici import *
from .reputazione import *
from .richieste import *
from .richieste_abilita import *
from .routine import *
from .scheda import *
from .ricordi import *
from .scontri import *
from .status import *
from .studio import *
from .talenti import *
from .tavolo import *
from .tempo import *
from .titoli import *
from .viaggi import *
from .terreni import *
from .visione import *
from .vocabolari import *
