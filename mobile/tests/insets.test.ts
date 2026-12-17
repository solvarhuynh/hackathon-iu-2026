/// <reference types="node" />
import assert from "node:assert/strict";
import { test } from "node:test";
import { scrollInsets } from "../src/lib/insets";

test("native tabs count the iPhone status area only once", () => {
  for (const top of [20, 47, 59, 62]) {
    const safe = { top, bottom: 34 };
    const brand = scrollInsets("ios", safe, true);
    assert.equal(brand.behavior, "automatic");
    assert.equal(brand.top, 14);
    assert.equal(scrollInsets("ios", safe, false).top, 19);
    assert.equal(brand.bottom, 14);
    assert.equal(scrollInsets("ios", safe, false).bottom, 20);
  }
});
test("Android applies the top edge manually and web clears its floating dock", () => {
  const safe = { top: 24, bottom: 16 };
  assert.deepEqual(scrollInsets("android", safe, true), {
    behavior: "never",
    top: 38,
    bottom: 20,
  });
  assert.deepEqual(scrollInsets("web", safe, true), {
    behavior: "never",
    top: 38,
    bottom: 131,
  });
});
