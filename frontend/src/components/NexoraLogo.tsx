interface NexoraLogoProps {
  size?: number;
  variant?: "light" | "dark";
}

export function NexoraLogo({ size = 34, variant = "light" }: NexoraLogoProps) {
  const bg = variant === "light" ? "#FFFFFF" : "#173568";
  const fg = variant === "light" ? "#173568" : "#FFFFFF";
  const accent = "#20A6A6";
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
      style={{ flexShrink: 0 }}
    >
      <rect width="40" height="40" rx="8" fill={bg} />
      <path d="M11 29V11H15.5L24.5 22.5V11H29V29H24.5L15.5 17.5V29H11Z" fill={fg} />
      <circle cx="13.2" cy="11" r="2.2" fill={accent} />
      <circle cx="26.8" cy="29" r="2.2" fill={accent} />
    </svg>
  );
}
