/* «Rielabora» (D651, D682): quella copia sola diventa un'opera con i suoi numeri; le altre copie restano com'erano. Il
   modulo parte da ciò che la copia è adesso. Solo Master: è la correzione a mano, finché non c'è il lavoro dell'artigiano. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { oggettiApi, type SezOggetti, type SezOpere } from "../../api/oggetti";
import type { IstanzaOggetto } from "../../api/types";
import { bozzaOpera, corpoOpera, type BozzaOpera } from "../../lib/opere";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";
import { Finestra, type DopoGesto } from "./GestioneOggetti";
import { CampiOpera } from "./ModuloOpera";

export function RielaboraIstanza({ istanza, chiudi, onFatto }: { istanza: IstanzaOggetto; chiudi: () => void; onFatto?: DopoGesto }) {
  const toast = useToast();
  const [dati, setDati] = useState<{ sez: SezOggetti; opere: SezOpere } | null>(null);
  const [m, setM] = useState<BozzaOpera | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    Promise.all([oggettiApi.sezione(), oggettiApi.opere()]).then(([sez, opere]) => {
      if (!vivo) return;
      setDati({ sez, opere });
      setM(bozzaOpera([...sez.oggetti, ...opere.opere].find((o) => o.id === istanza.oggetto_id) ?? null));
    }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [istanza.oggetto_id]);
  const corpo = m ? corpoOpera(m) : "";
  const guasto = typeof corpo === "string" ? corpo : "";
  async function salva() {
    if (typeof corpo === "string") return;
    setBusy(true); setErr(null);
    try {
      const r = await oggettiApi.rielabora(istanza.id, corpo);
      toast("OGGETTI", [`«${istanza.nome}» rielaborato: ora è «${corpo.nome}».`, ...r.note], { gold: true });
      onFatto?.([r.a]);
      chiudi();
    } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  return (
    <Finestra titolo={`Rielabora «${istanza.nome}»`} chiudi={chiudi} piede={<>
      <span className="hint bad" role="alert">{busy ? "" : guasto}</span>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !m || !!guasto} onClick={salva}>Rielabora</button>
    </>}>
      <p className="small muted ogg-testo">Cambia solo questa copia{istanza.quantita > 1 ? `, una delle ${istanza.quantita} della pila` : ""}. Ciò che concede e l'uso li cambi poi da Catalogo → Opere.</p>
      {!dati || !m ? (err ? null : <Loading />) : (
        <div className="ab-form"><CampiOpera id={`rielabora-${istanza.id}`} m={m} set={(p) => setM((x) => (x ? { ...x, ...p } : x))} dati={dati.sez} scala={dati.opere.qualita} /></div>
      )}
      <InlineError message={err} />
    </Finestra>
  );
}
