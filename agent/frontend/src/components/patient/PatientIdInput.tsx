"use client";

import { useState, useCallback } from "react";

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

interface PatientIdInputProps {
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
}

export function PatientIdInput({ value, onChange, disabled }: PatientIdInputProps) {
  const [touched, setTouched] = useState(false);
  const isValid = UUID_PATTERN.test(value);
  const showError = touched && value.length > 0 && !isValid;

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onChange(e.target.value.trim());
    },
    [onChange],
  );

  const handleBlur = useCallback(() => {
    setTouched(true);
  }, []);

  return (
    <div className="flex items-center gap-3 border-b border-slate-200 px-4 py-3">
      <label htmlFor="patient-id" className="text-sm font-medium whitespace-nowrap text-slate-700">
        Patient ID
      </label>
      <input
        id="patient-id"
        type="text"
        value={value}
        onChange={handleChange}
        onBlur={handleBlur}
        disabled={disabled}
        placeholder="550e8400-e29b-41d4-a716-446655440000"
        className={`flex-1 rounded-md border px-3 py-1.5 font-mono text-sm ${
          showError
            ? "border-safety-alert focus:ring-safety-alert/20"
            : "focus:ring-clinical-primary/20 border-slate-300"
        } focus:ring-2 focus:outline-none disabled:bg-slate-100 disabled:text-slate-500`}
        aria-invalid={showError}
        aria-describedby={showError ? "patient-id-error" : undefined}
      />
      {showError && (
        <span id="patient-id-error" className="text-safety-alert text-xs">
          Enter a valid UUID
        </span>
      )}
      {isValid && (
        <span className="text-confidence-high text-xs" aria-label="Valid UUID">
          Valid
        </span>
      )}
    </div>
  );
}
