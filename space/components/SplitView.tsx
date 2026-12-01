"use client";

import { useState } from "react";

export function SplitView({
  aLabel,
  bLabel,
  a,
  b,
}: {
  aLabel: string;
  bLabel: string;
  a: React.ReactNode;
  b: React.ReactNode;
}) {
  const [which, setWhich] = useState<"a" | "b">("a");
  return (
    <div className="split">
      <div className="tabs" role="tablist" aria-label="Seed split">
        <button type="button" role="tab" aria-selected={which === "a"} onClick={() => setWhich("a")}>
          {aLabel}
        </button>
        <button type="button" role="tab" aria-selected={which === "b"} onClick={() => setWhich("b")}>
          {bLabel}
        </button>
      </div>
      <div role="tabpanel" hidden={which !== "a"}>
        {a}
      </div>
      <div role="tabpanel" hidden={which !== "b"}>
        {b}
      </div>
    </div>
  );
}
