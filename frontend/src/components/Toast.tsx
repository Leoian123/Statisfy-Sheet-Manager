import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";

interface ToastMsg { id: number; tag: string; lines: string[]; gold?: boolean; bad?: boolean }
type Show = (tag: string, lines: string[], opts?: { gold?: boolean; bad?: boolean }) => void;

const Ctx = createContext<Show>(() => {});
const SinkCtx = createContext<(fn: Show | null) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [msg, setMsg] = useState<ToastMsg | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const sink = useRef<Show | null>(null);
  const setSink = useCallback((fn: Show | null) => { sink.current = fn; }, []);

  const show = useCallback<Show>((tag, lines, opts) => {
    if (sink.current) { sink.current(tag, lines, opts); return; }
    window.clearTimeout(timer.current);
    setMsg({ id: Date.now(), tag, lines, gold: opts?.gold, bad: opts?.bad });
    timer.current = window.setTimeout(() => setMsg(null), opts?.bad ? 6000 : 4000);
  }, []);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  return (
    <Ctx.Provider value={show}>
      <SinkCtx.Provider value={setSink}>{children}</SinkCtx.Provider>
      <div className="toast" aria-live="polite">
        {msg && (
          <div key={msg.id} className={`sysmsg anim-in${msg.gold ? " gold" : ""}${msg.bad ? " bad" : ""}`} role="status">
            <span className="tag">[{msg.tag}]</span>
            {msg.lines.map((l, i) => <span key={i}>{l}</span>)}
          </div>
        )}
      </div>
    </Ctx.Provider>
  );
}

export function useToast(): Show {
  return useContext(Ctx);
}

/** Finché il componente che lo chiama è montato, gli avvisi vanno a `fn` invece che nel riquadro fisso in basso a
    destra: la pagina dello scontro li mostra nella sua riga «Ultimo», al loro posto, senza coprire i pulsanti
    (scelta tecnica 5833). `fn` deve essere stabile (useCallback). */
export function useToastSink(fn: Show): void {
  const set = useContext(SinkCtx);
  useEffect(() => { set(fn); return () => set(null); }, [fn, set]);
}

export type { Show as ToastShow };
