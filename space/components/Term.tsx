"use client";

import { useEffect, useId, useState } from "react";

export function Term({ label, definition }: { label: string; definition: string }) {
  const [open, setOpen] = useState(false);
  const id = useId();

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <span className={open ? "term is-open" : "term"}>
      <button
        type="button"
        className="term-btn"
        aria-expanded={open}
        aria-describedby={id}
        onClick={() => setOpen((value) => !value)}
      >
        {label}
      </button>
      <span id={id} className="term-def" role="tooltip">
        {definition}
      </span>
    </span>
  );
}
