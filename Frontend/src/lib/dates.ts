export function localDay(value = new Date()): string {
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
  return `${value.getFullYear()}-${month}-${day}`;
}

export function parseDay(value: string): Date {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year ?? 0, (month ?? 1) - 1, day ?? 1);
}

export function formatDay(value: string, locale: string): string {
  return parseDay(value).toLocaleDateString(locale === "en" ? "en-GB" : "pt-BR", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
