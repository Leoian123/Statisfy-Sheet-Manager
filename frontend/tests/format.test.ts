import { test } from "node:test";
import assert from "node:assert/strict";
import { n, nDelta, nRes } from "../src/lib/format.ts";

test("il valore di una risorsa si mostra per difetto: ciò che si legge è ciò che si può spendere", () => {
  assert.equal(nRes(99.6), "99");
  assert.equal(nRes(99.999999), "99");
  assert.equal(nRes(100), "100");
  assert.equal(nRes(0.4), "0");
  assert.equal(nRes(0), "0");
  assert.equal(nRes(null), "0");
  assert.equal(nRes(undefined), "0");
  // un valore esatto che i decimali del calcolo hanno portato appena sotto l'intero resta quell'intero
  assert.equal(nRes(29.999999999999996), "30");
  assert.equal(nRes(0.1 + 0.2 + 99.7), "100");
  // migliaia all'italiana, come ogni altro numero
  assert.match(nRes(2410.9), /^2\.?410$/);
});

test("massimi, quantità e variazioni restano arrotondati come prima", () => {
  assert.equal(n(99.6), "100");
  assert.equal(n(99.4), "99");
  assert.equal(nDelta(16.83), "+17");
  assert.equal(nDelta(0.4), "+<1");
  assert.equal(nDelta(-3), "−3");
});
