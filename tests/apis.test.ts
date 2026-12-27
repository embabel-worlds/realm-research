/// <reference types="vite/client" />
import { describe, expect, it } from "vitest";
import { matchInstitutions } from "../wasm/handlers";
import type { RorContext } from "../wasm/handlers";
import apis from "../apis/apis.yml?raw";
import rorSpec from "../apis/ror.yaml?raw";

/** The `operation-ids` listed for one API in apis/apis.yml. */
function listed(api: string): string[] {
  const entry = apis.split(/^- /m).find((text) => text.includes(`\n  name: ${api}\n`)) ?? "";
  const ids = /^  operation-ids:\n((?:    - .*\n)+)/m.exec(entry)?.[1] ?? "";
  return [...ids.matchAll(/^    - (\w+)/gm)].map(([, id]) => id);
}

// The host lets a function call only the operations apis.yml lists, and matchInstitutions drops a name whose
// lookup fails, so an unlisted operation would show up as "no institution is known" rather than as an error.
describe("apis/apis.yml", () => {
  it("lists the ROR operations matchInstitutions calls, and no other", async () => {
    const called = new Set<string>();
    const ror = new Proxy({}, {
      get: (_target, operation) => async () => {
        called.add(String(operation));
        return { items: [] };
      },
    }) as RorContext["gateway"]["ror"];
    await matchInstitutions({ names: ["Example General Hospital"] }, { gateway: { ror } });
    expect(listed("ror")).toEqual([...called]);
  });

  it("lists only operations ror.yaml defines", () => {
    const defined = [...rorSpec.matchAll(/^\s+operationId: (\w+)$/gm)].map(([, id]) => id);
    expect(listed("ror").length).toBeGreaterThan(0);
    expect(defined).toEqual(expect.arrayContaining(listed("ror")));
  });
});
