"use client";

interface SamplePatient {
  id: string;
  label: string;
  description: string;
}

const SAMPLE_PATIENTS: SamplePatient[] = [
  {
    id: "946da617-1234-5678-9abc-def012345678",
    label: "Jane TestPatient",
    description: "47F, T2 diabetes, hypertension, penicillin allergy, on metformin + lisinopril",
  },
  {
    id: "a1b2c3d4-5678-9abc-def0-111111111111",
    label: "Robert Chen",
    description: "72M, AFib on warfarin, CKD stage 3, aspirin + atorvastatin",
  },
  {
    id: "b2c3d4e5-6789-abcd-ef01-222222222222",
    label: "Maria Santos",
    description: "31F, 28wk pregnant, gestational diabetes, prenatal vitamins",
  },
  {
    id: "c3d4e5f6-789a-bcde-f012-333333333333",
    label: "David Okafor",
    description: "58M, COPD, CHF (EF 35%), on furosemide + carvedilol + tiotropium",
  },
  {
    id: "d4e5f6a7-89ab-cdef-0123-444444444444",
    label: "Emily Park",
    description: "8F, asthma, egg allergy, albuterol PRN + fluticasone",
  },
];

interface SamplePatientsProps {
  onSelect: (id: string) => void;
  disabled?: boolean;
}

export function SamplePatients({ onSelect, disabled }: SamplePatientsProps) {
  return (
    <div className="border-b border-slate-400 px-4 py-2">
      <span className="text-xs font-medium uppercase tracking-wide text-amber-600">
        Demo only
      </span>
      <span className="ml-2 text-xs text-slate-500">Sample patients:</span>
      <div className="mt-1.5 flex flex-wrap gap-2">
        {SAMPLE_PATIENTS.map((patient) => (
          <button
            key={patient.id}
            onClick={() => onSelect(patient.id)}
            disabled={disabled}
            className="rounded-md border border-slate-400 bg-white px-2.5 py-1 text-xs transition-colors hover:border-clinical-primary hover:bg-clinical-primary/5 disabled:opacity-50"
            title={`${patient.description}\n${patient.id}`}
          >
            <span className="font-medium">{patient.label}</span>
            <span className="ml-1.5 text-slate-500">{patient.description}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
