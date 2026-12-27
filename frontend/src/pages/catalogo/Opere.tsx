/* Catalogo → Opere (solo Master, D682): gli oggetti creati da qualcuno. Un'opera nasce copiando un oggetto del catalogo
   e porta i suoi numeri; qui si creano, si cambiano e si danno. Una copia già in mano a qualcuno si rielabora dalla sua
   borsa. Ciò che dà e il suo uso si scrivono con lo stesso pannello di ogni oggetto. */
import { useState, type FormEvent } from "react";
import { oggettiApi, type DefinizioneOggetto, type SezOggetti, type SezOpere } from "../../api/oggetti";
import { Attesa, Azioni, Elenco, Scheda, useBozza, useScelta, useSezione, type Fai } from "../../components/catalogo/Comuni";
import { ComportamentoOggetto } from "../../components/oggetti/ComportamentoOggetto";
import { EffettiDaiMateriali } from "../../components/oggetti/MaterialeOggetto";
import { EtichetteOggetto } from "../../components/oggetti/EtichetteOggetto";
import { BottoneDaiOggetto } from "../../components/oggetti/GestioneOggetti";
import { CampiOpera } from "../../components/oggetti/ModuloOpera";
import { SceltaRicerca } from "../../components/SceltaRicerca";
import { useToast } from "../../components/Toast";
import { Win } from "../../components/Win";
import { dettaglioOggetto, requisitiTesto } from "../../lib/oggetti";
import { bozzaOpera, corpoOpera, testoPromessa, type BozzaOpera } from "../../lib/opere";
import "../../styles/oggetti.css";

const carica = async (): Promise<Dati> => {
  const [opere, catalogo] = await Promise.all([oggettiApi.opere(), oggettiApi.sezione()]);
  return { ...opere, catalogo };
};
type Dati = SezOpere & { catalogo: SezOggetti };

export function Opere() {
  const { dati, errore, busy, error, setError, fai } = useSezione(carica);
  const sc = useScelta(setError);
  if (!dati) return <Attesa titolo="Opere" errore={errore} pronto={false} />;
  const aperta = typeof sc.scelta === "number" ? dati.opere.find((o) => o.id === sc.scelta) ?? null : null;
  // ciò che l'opera dà si scrive dalle rotte degli oggetti: poi si rilegge la sezione intera
  const faiOggetto: Fai<SezOggetti> = async (fn) => {
    let r: SezOggetti | undefined;
    await fai(async () => { r = await fn(); return carica(); });
    return r;
  };
  return (
    <div className="ab-pagina">
      <Elenco titolo="Opere" voci={dati.opere} scelta={sc.scelta} onScegli={sc.apri} onNuova={() => sc.apri("nuova")} nuova="Nuova opera"
              vuoto="Nessuna opera: qui stanno gli oggetti creati o rielaborati da qualcuno."
              altro={(o) => [o.descrizione, o.opera?.base, o.opera?.fatta_da?.nome, ...(o.opera?.promesse ?? []).map((p) => p.promessa)]}
              riga={(o) => ({
                sotto: [o.opera?.qualita?.nome, o.opera?.base ? `da ${o.opera.base}` : "", o.opera?.fatta_da ? `di ${o.opera.fatta_da.nome}` : "",
                  requisitiTesto(o), `${o.copie} ${o.copie === 1 ? "copia" : "copie"}`].filter(Boolean).join(" · "),
                dettaglio: [dettaglioOggetto(o, dati.catalogo.categorie, dati.catalogo.slot), ...(o.opera?.promesse ?? []).map(testoPromessa)].join("\n"),
              })} />
      <div className="ab-lato">
        {sc.scelta === "nuova" ? <Nuova key={sc.chiaveNuova} dati={dati} busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} creata={sc.creato} />
          : aperta ? <>
            <Modifica key={`p${aperta.id}-${aperta.archiviata}`} opera={aperta} dati={dati} busy={busy} errore={error} fai={fai} chiudi={sc.chiudi} />
            <ComportamentoOggetto key={`b${aperta.id}`} ogg={aperta} dati={dati.catalogo} busy={busy} fai={faiOggetto} />
            <EffettiDaiMateriali key={`p${aperta.id}`} ogg={aperta} />
            <EtichetteOggetto key={`e${aperta.id}`} id={aperta.id} nome={aperta.nome} />
          </> : (
            <Win title="Scheda dell'opera">
              <p className="small muted">Un'opera è un oggetto con i suoi numeri, nato da uno del catalogo. Quello di partenza non cambia.</p>
              <p className="hint">Per rielaborare un oggetto che qualcuno ha già, apri la sua borsa e premi ⚒ sulla copia.</p>
            </Win>
          )}
      </div>
    </div>
  );
}

function Nuova({ dati, busy, errore, fai, chiudi, creata }: {
  dati: Dati; busy: boolean; errore: string | null; fai: Fai<Dati>; chiudi: () => void; creata: (id: number) => void;
}) {
  const toast = useToast();
  const [base, setBase] = useState("");
  const [m, setM] = useState<BozzaOpera>(() => bozzaOpera(null));
  const partenza = dati.catalogo.oggetti.find((o) => String(o.id) === base) ?? null;
  const scegli = (id: string) => {
    setBase(id);
    const o = dati.catalogo.oggetti.find((x) => String(x.id) === id);
    if (o) setM((x) => ({ ...bozzaOpera(o), promesse: x.promesse, fattaDa: x.fattaDa }));
  };
  const corpo = corpoOpera(m);
  const guasto = !partenza ? "Scegli l'oggetto di partenza." : typeof corpo === "string" ? corpo : "";
  async function salva(e: FormEvent) {
    e.preventDefault();
    if (!partenza || typeof corpo === "string") return;
    let nuova: SezOpere | undefined;
    const r = await fai(async () => { nuova = await oggettiApi.creaOpera({ ...corpo, base_id: partenza.id }); return carica(); });
    if (!r || nuova?.id == null) return;
    toast("CATALOGO", [`«${corpo.nome}» è fra le opere.`, ...(nuova.note ?? [])], { gold: true });
    creata(nuova.id);
  }
  return (
    <Scheda titolo="Nuova opera" chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        <div className="field ab-largo"><span className="label">Da quale oggetto</span>
          <SceltaRicerca label="Oggetto di partenza" value={base} onChange={scegli} placeholder="Scegli l'oggetto da copiare…"
                         opzioni={dati.catalogo.oggetti.filter((o) => !o.archiviata).map((o) => ({ value: String(o.id), nome: o.nome }))} /></div>
        {partenza && <CampiOpera id="opera-nuova" m={m} set={(p) => setM((x) => ({ ...x, ...p }))} dati={dati.catalogo} scala={dati.qualita} />}
        <Azioni esiste={false} archiviata={false} busy={busy} guasto={guasto} errore={errore} onArchivia={() => undefined} />
      </form>
    </Scheda>
  );
}

function Modifica({ opera, dati, busy, errore, fai, chiudi }: {
  opera: DefinizioneOggetto; dati: Dati; busy: boolean; errore: string | null; fai: Fai<Dati>; chiudi: () => void;
}) {
  const toast = useToast();
  const [m, setM] = useState<BozzaOpera>(() => bozzaOpera(opera));
  const bozza = useBozza("opere", opera.id, m, setM);
  const corpo = corpoOpera(m);
  const guasto = typeof corpo === "string" ? corpo : "";
  async function salva(e: FormEvent) {
    e.preventDefault();
    if (typeof corpo === "string") return;
    const { promesse, fatta_da, ...numeri } = corpo;
    let note: string[] = [];
    const r = await fai(async () => {
      await oggettiApi.modificaOggetto(opera.id, numeri);
      note = (await oggettiApi.modificaOpera(opera.id, { promesse, fatta_da })).note ?? [];
      return carica();
    });
    if (!r) return;
    bozza.salvato();
    toast("CATALOGO", [`«${corpo.nome}» aggiornata: vale subito per chi ne ha una copia.`, ...note]);
  }
  return (
    <Scheda titolo={`Opera · ${opera.nome}`} chiudi={chiudi}>
      <form className="ab-form" onSubmit={salva}>
        {bozza.avviso}
        <p className="small muted ab-largo">{[opera.opera?.qualita ? `Qualità: ${opera.opera.qualita.nome}` : "Nessuna promessa: la qualità non è detta",
          opera.opera?.base ? `nata da «${opera.opera.base}»` : ""].filter(Boolean).join(" · ")}</p>
        <CampiOpera id={`opera-${opera.id}`} m={m} set={(p) => setM((x) => ({ ...x, ...p }))} dati={dati.catalogo} scala={dati.qualita} />
        <Azioni esiste archiviata={opera.archiviata} busy={busy} guasto={guasto} errore={errore} sporco={bozza.sporco}
                onArchivia={() => fai(async () => { await oggettiApi.archiviaOggetto(opera.id, !opera.archiviata); return carica(); })} />
      </form>
      {!opera.archiviata && (
        <div className="row" style={{ marginTop: 8 }}>
          <span className="small muted">{opera.copie} {opera.copie === 1 ? "copia" : "copie"} nel mondo</span>
          <span className="spacer" />
          <BottoneDaiOggetto oggetto={opera} label="Dai a…" onFatto={() => { void fai(carica); }} />
        </div>
      )}
    </Scheda>
  );
}
