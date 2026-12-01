import { ChangeEvent } from "react";

interface CopCurrencyInputProps {
  value: string;
  onChange: (rawDigits: string) => void;
  placeholder?: string;
  ariaLabel?: string;
}

export function formatCopInputDisplay(raw: string): string {
  const digits = raw.replace(/\D/g, "");
  if (!digits) return "";
  const formatted = Number(digits).toLocaleString("es-CO");
  return `$ ${formatted}`;
}

export function CopCurrencyInput({
  value,
  onChange,
  placeholder = "$ 200.000.000",
  ariaLabel = "Valor en pesos colombianos",
}: CopCurrencyInputProps) {
  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    const digits = e.target.value.replace(/\D/g, "");
    onChange(digits);
  };

  return (
    <input
      type="text"
      inputMode="numeric"
      aria-label={ariaLabel}
      className="input"
      value={formatCopInputDisplay(value)}
      onChange={handleChange}
      placeholder={placeholder}
    />
  );
}
