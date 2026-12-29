const rubFormatter = new Intl.NumberFormat("ru-RU", {
  style: "currency",
  currency: "RUB",
  maximumFractionDigits: 0,
});

const numberFormatter = new Intl.NumberFormat("ru-RU");

export function formatRub(value) {
  if (value === null || value === undefined || value === "") return "—";
  return rubFormatter.format(Number(value));
}

export function formatNumber(value) {
  if (value === null || value === undefined) return "—";
  return numberFormatter.format(Number(value));
}

export function formatPercent(value) {
  if (value === null || value === undefined) return "—";
  return `${Math.round(Number(value))}%`;
}
