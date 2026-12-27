import { describe, expect, it } from "vitest";
import * as handlers from "../wasm/handlers";
import manifest from "../dist/manifest.json";

// dist/manifest.json is kept by hand, so nothing else notices a function added, renamed or dropped in one alone.
describe("dist/manifest.json", () => {
  it("lists every exported function, and no other", () => {
    expect(manifest.entries.map((entry) => entry.name).sort()).toEqual(Object.keys(handlers).sort());
  });

  it("keeps them in the institutions namespace", () => {
    expect(new Set(manifest.entries.map((entry) => entry.namespace))).toEqual(new Set(["institutions"]));
  });
});
