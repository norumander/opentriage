"use client";

import { useEffect } from "react";

const JANE = {
  id: "946da617-1234-5678-9abc-def012345678",
  label: "Jane TestPatient",
  description: "47F, T2 diabetes, hypertension, penicillin allergy, on metformin + lisinopril",
};

interface SamplePatientsProps {
  onSelect: (id: string) => void;
  disabled?: boolean;
}

export function SamplePatients({ onSelect, disabled }: SamplePatientsProps) {
  // Auto-select the only available patient on mount
  useEffect(() => {
    onSelect(JANE.id);
  }, [onSelect]);

  return (
    <div className="border-b border-slate-400 px-4 py-2">
      <span className="text-xs font-medium uppercase tracking-wide text-amber-600">
        Demo only
      </span>
      <div className="mt-1.5">
        <div
          className="rounded-md border border-clinical-primary bg-clinical-primary/5 px-3 py-2 text-xs"
          aria-disabled={disabled}
        >
          <span className="font-medium text-slate-800">{JANE.label}</span>
          <span className="ml-2 text-slate-500">{JANE.description}</span>
        </div>
      </div>
    </div>
  );
}
