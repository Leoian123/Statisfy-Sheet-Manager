import { test } from "node:test";
import assert from "node:assert/strict";
import type { Legame } from "../src/api/legami.ts";
import { corto, curvature, disponi, filtra, frase, iniziali, inizialiUniche, percorso, riquadro, vicini, visLabel } from "../src/lib/legami.ts";

const L = (id: number, da: string, a: string, extra: Partial<Legame> = {}): Legame => ({
  id, da, a, tipo: "amicizia", nota: "", reciproco: false, char_id: null, autore: "Master", mio: true, visibilita: "alcuni",
  visibile_a: [], segreto: null, rivelato_a: [], scoperto: false, version: 1, updated_at: "", ...extra,
});

test("disponi: deterministica, centro fermo, fissi rispettati, nodi separati", () => {
  const keys = ["pg:1", "png:1", "png:2", "png:3", "per:1"];
  const archi: [string, string][] = [["pg:1", "png:1"], ["pg:1", "png:2"], ["png:2", "png:3"]];
  const a = disponi(keys, archi, "pg:1", { "per:1": { x: 500, y: 500 } });
  const b = disponi(keys, archi, "pg:1", { "per:1": { x: 500, y: 500 } });
  assert.deepEqual(a, b);
  assert.deepEqual(a["pg:1"], { x: 0, y: 0 });
  assert.deepEqual(a["per:1"], { x: 500, y: 500 });
  for (let i = 0; i < keys.length; i++) for (let j = i + 1; j < keys.length; j++) {
    const p = a[keys[i]], q = a[keys[j]];
    assert.ok(Math.hypot(p.x - q.x, p.y - q.y) > 30, `${keys[i]} e ${keys[j]} troppo vicini`);
  }
  for (const p of Object.values(a)) assert.ok(Number.isFinite(p.x) && Number.isFinite(p.y));
});

test("disponi: vuoto, un nodo, nodi sovrapposti e archi verso nodi assenti", () => {
  assert.deepEqual(disponi([], []), {});
  assert.equal(Object.keys(disponi(["pg:1"], [["pg:1", "pg:9"]])).length, 1);
  const p = disponi(["a", "b"], [["a", "b"], ["a", "a"]], null, { a: { x: 0, y: 0 }, b: { x: 0, y: 0 } });
  assert.ok(Number.isFinite(p.a.x) && Number.isFinite(p.b.y));
});

test("disponi: 150 nodi restano finiti", () => {
  const keys = Array.from({ length: 150 }, (_, i) => `png:${i}`);
  const archi = keys.slice(1).map((k, i) => [keys[i], k] as [string, string]);
  const p = disponi(keys, archi);
  assert.ok(Object.values(p).every((q) => Number.isFinite(q.x) && Number.isFinite(q.y)));
});

test("disponi: una catena lunga viene girata in orizzontale", () => {
  const keys = ["a", "b", "c", "d", "e", "f"];
  const archi = keys.slice(1).map((k, i) => [keys[i], k] as [string, string]);
  const p = disponi(keys, archi);
  const xs = keys.map((k) => p[k].x), ys = keys.map((k) => p[k].y);
  assert.ok(Math.max(...xs) - Math.min(...xs) >= (Math.max(...ys) - Math.min(...ys)) / 1.1);
});

test("disponi: con i semi della mappa di prima i nodi restano vicini a dov'erano", () => {
  const keys = ["pg:1", "a", "b", "c", "d"];
  const archi: [string, string][] = [["pg:1", "a"], ["pg:1", "b"], ["b", "c"], ["c", "d"]];
  const prima = disponi(keys, archi, "pg:1");
  const dopo = disponi([...keys, "e"], [...archi, ["pg:1", "e"]], "pg:1", {}, prima);
  for (const k of keys) assert.ok(Math.hypot(prima[k].x - dopo[k].x, prima[k].y - dopo[k].y) < 120, k);
});

test("riquadro: minimo garantito e margine", () => {
  assert.deepEqual(riquadro({}), { x: -200, y: -150, w: 400, h: 300 });
  const r = riquadro({ a: { x: 0, y: 0 } });
  assert.ok(r.w >= 420 && r.h >= 300 && r.x < 0 && r.y < 0);
  const big = riquadro({ a: { x: -1000, y: 0 }, b: { x: 1000, y: 10 } });
  assert.ok(big.w > 2000);
});

test("curvature: un arco dritto, più archi separati, versi opposti non si sovrappongono", () => {
  assert.deepEqual(curvature([L(1, "a", "b")]), { 1: 0 });
  const c = curvature([L(1, "a", "b"), L(2, "b", "a")]);
  // geometricamente opposti: stesso segno rispetto al verso da→a vuol dire lati diversi... qui verifichiamo che i
  // due archi finiscano su lati diversi della retta a-b
  const p = { x: 0, y: 0 }, q = { x: 100, y: 0 };
  const m1 = percorso(p, q, c[1]).mezzo, m2 = percorso(q, p, c[2]).mezzo;
  assert.ok(Math.sign(m1.y) !== Math.sign(m2.y) && m1.y !== 0);
  const tre = curvature([L(1, "a", "b"), L(2, "a", "b"), L(3, "a", "b")]);
  assert.deepEqual(Object.values(tre).sort(), [-1, 0, 1]);
});

test("percorso: accorcia senza invertire anche con nodi vicinissimi", () => {
  const { d } = percorso({ x: 0, y: 0 }, { x: 10, y: 0 }, 0);
  assert.ok(!d.includes("NaN"));
  const s = percorso({ x: 0, y: 0 }, { x: 0, y: 0 }, 1);
  assert.ok(!s.d.includes("NaN"));
});

test("frase, vicini, filtra", () => {
  const nomi = { "pg:1": "Kelvin", "png:2": "Bram" };
  assert.equal(frase(L(1, "pg:1", "png:2"), nomi), "Kelvin → Bram");
  assert.equal(frase(L(1, "pg:1", "png:9", { reciproco: true }), nomi), "Kelvin ↔ ?");
  const ls = [
    L(1, "pg:1", "png:2", { nota: "debito al porto" }),
    L(2, "png:2", "png:3", { visibilita: "nessuno", segreto: { tipo: "ostilita", nota: "Gilda" } }),
    L(3, "pg:1", "png:3", { char_id: 1, autore: "Kelvin" }),
  ];
  assert.deepEqual([...vicini(ls, "pg:1")].sort(), ["pg:1", "png:2", "png:3"]);
  assert.deepEqual(filtra(ls, "master", "", nomi).map((l) => l.id), [1, 2]);
  assert.deepEqual(filtra(ls, "giocatori", "", nomi).map((l) => l.id), [3]);
  assert.deepEqual(filtra(ls, "nascosti", "", nomi).map((l) => l.id), [2]);
  assert.deepEqual(filtra(ls, "segreti", "", nomi).map((l) => l.id), [2]);
  assert.deepEqual(filtra(ls, "tutti", "  PORTO ", nomi).map((l) => l.id), [1]);
  assert.deepEqual(filtra(ls, "tutti", "gilda", nomi).map((l) => l.id), [2]);
  assert.deepEqual(filtra(ls, "tutti", "bram", nomi).map((l) => l.id), [1, 2]);
});

test("etichette brevi", () => {
  assert.equal(iniziali("Bram Ferraguto"), "BF");
  assert.equal(iniziali("«il fabbro»"), "IF");
  assert.equal(iniziali("   "), "?");
  assert.equal(iniziali("Tek"), "TE");
  assert.equal(corto("Gilda dei Ladri di Alba Chiara", 10), "Gilda dei…");
  assert.equal(visLabel("nessuno", true), "Nascosto ai giocatori");
  assert.equal(visLabel("nessuno", false), "Solo tu (e il Master)");
  assert.equal(visLabel("alcuni", true, 1), "Visibile a 1 personaggio");
});

test("inizialiUniche: niente doppioni", () => {
  const n = [{ key: "a", nome: "Capitano Orsino" }, { key: "b", nome: "Corax" }, { key: "c", nome: "Corvo Oscuro" }, { key: "d", nome: "Bram" }];
  const u = inizialiUniche(n);
  assert.equal(new Set(Object.values(u)).size, 4);
  assert.equal(u.d, "BR");
  const tanti = inizialiUniche(Array.from({ length: 12 }, (_, i) => ({ key: String(i), nome: "Tizio" })));
  assert.equal(new Set(Object.values(tanti)).size, 12);
});

test("disponi: chi non ha legami va in fila sotto, senza allargare la mappa", () => {
  const keys = ["pg:1", "a", "b", "s1", "s2", "s3"];
  const archi: [string, string][] = [["pg:1", "a"], ["pg:1", "b"]];
  const p = disponi(keys, archi, "pg:1");
  const maxY = Math.max(p["pg:1"].y, p.a.y, p.b.y);
  for (const s of ["s1", "s2", "s3"]) assert.ok(p[s].y > maxY, s);
  assert.ok(Object.values(p).every((q) => Number.isFinite(q.x) && Number.isFinite(q.y)));
  // solo nodi isolati: nessuna ricorsione infinita
  assert.equal(Object.keys(disponi(["x", "y"], [])).length, 2);
});

test("disponi: oltre 12 isolati non vengono disegnati", () => {
  const keys = ["pg:1", "a", ...Array.from({ length: 20 }, (_, i) => `s${i}`)];
  const p = disponi(keys, [["pg:1", "a"]], "pg:1");
  assert.equal(Object.keys(p).length, 2 + 12);
});

import { cercaNodi, inquadraTutto, viewBox, zoomA, ZOOM_MAX, ZOOM_MIN } from "../src/lib/legami.ts";

test("zoom: tiene fermo il punto sotto il cursore e rispetta i limiti", () => {
  const box = { x: -100, y: -50, w: 400, h: 200 };
  const v = inquadraTutto(box);
  assert.deepEqual(viewBox(box, v), box);
  const p = { x: 50, y: 20 };
  const z = zoomA(v, 2, p);
  const vb = viewBox(box, z);
  // p resta nella stessa frazione del riquadro prima e dopo
  assert.ok(Math.abs((p.x - box.x) / box.w - (p.x - vb.x) / vb.w) < 1e-9);
  assert.ok(Math.abs((p.y - box.y) / box.h - (p.y - vb.y) / vb.h) < 1e-9);
  let w = v;
  for (let i = 0; i < 50; i++) w = zoomA(w, 2, p);
  assert.equal(w.s, ZOOM_MAX);
  for (let i = 0; i < 50; i++) w = zoomA(w, 0.5, p);
  assert.equal(w.s, ZOOM_MIN);
});

test("cercaNodi: senza accenti, prima chi inizia per il testo", () => {
  const n = [{ nome: "Fra' Teodoro" }, { nome: "Teo il Rosso" }, { nome: "Città", sotto: "vive a Teodoria" }, { nome: "Bram" }];
  assert.deepEqual(cercaNodi(n, "teo").map((x) => x.nome), ["Fra' Teodoro", "Teo il Rosso", "Città"]);
  assert.deepEqual(cercaNodi(n, "CITTA").map((x) => x.nome), ["Città"]);
  assert.deepEqual(cercaNodi(n, "   "), []);
  assert.equal(cercaNodi(Array.from({ length: 30 }, (_, i) => ({ nome: `Tizio ${i}` })), "tiz").length, 8);
});
