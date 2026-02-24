"use client";

import { useState, useCallback } from "react";

interface CollapsiblePanelProps {
  title: string;
  defaultOpen?: boolean;
  children: React.ReactNode;
}

/** Reusable accordion panel with toggle. */
export function CollapsiblePanel({ title, defaultOpen = false, children }: CollapsiblePanelProps) {
  const [isOpen, setIsOpen] = useState(defaultOpen);

  const toggle = useCallback(() => setIsOpen((prev) => !prev), []);

  return (
    <div className="border-t border-slate-200">
      <button
        onClick={toggle}
        className="flex w-full items-center justify-between px-4 py-2 text-left text-xs font-medium text-slate-500 hover:text-slate-700"
        aria-expanded={isOpen}
      >
        {title}
        <span className={`transition-transform ${isOpen ? "rotate-180" : ""}`}>&#9660;</span>
      </button>
      {isOpen && <div className="px-4 pb-3">{children}</div>}
    </div>
  );
}
