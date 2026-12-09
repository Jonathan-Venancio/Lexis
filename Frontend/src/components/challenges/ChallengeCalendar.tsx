import { useMemo } from "react";
import { useI18n } from "@/i18n";
import { parseDay } from "@/lib/dates";
import { cn } from "@/lib/utils";
import type { Challenge, ChallengeDayStatus } from "@/types";

const WEEKDAYS = {
  pt: ["D", "S", "T", "Q", "Q", "S", "S"],
  en: ["S", "M", "T", "W", "T", "F", "S"],
};

function monthKey(value: Date) {
  return `${value.getFullYear()}-${value.getMonth()}`;
}

function monthsBetween(start: Date, end: Date) {
  const months: Date[] = [];
  const cursor = new Date(start.getFullYear(), start.getMonth(), 1);
  const last = new Date(end.getFullYear(), end.getMonth(), 1);
  while (cursor <= last) {
    months.push(new Date(cursor));
    cursor.setMonth(cursor.getMonth() + 1);
  }
  return months;
}

export function ChallengeCalendar({ challenge }: { challenge: Challenge }) {
  const { t, locale } = useI18n();
  const byDate = useMemo(() => new Map(challenge.days.map((day) => [day.date, day.status])), [challenge.days]);
  const start = parseDay(challenge.startOn);
  const end = challenge.days.length ? parseDay(challenge.days[challenge.days.length - 1]!.date) : start;
  const months = monthsBetween(start, end);
  const labels = locale === "en" ? WEEKDAYS.en : WEEKDAYS.pt;

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap gap-3 text-xs font-semibold text-muted-foreground">
        <Legend tone="bg-mint" label={t.challenges.done} />
        <Legend tone="bg-coral" label={t.challenges.missed} />
        <Legend tone="border-2 border-ink bg-background" label={t.challenges.today} />
        <Legend tone="bg-muted" label={t.challenges.upcoming} />
      </div>
      <div className="grid gap-8 md:grid-cols-2">
        {months.map((month) => (
          <MonthGrid
            key={monthKey(month)}
            month={month}
            byDate={byDate}
            startOn={challenge.startOn}
            labels={labels}
            locale={locale}
          />
        ))}
      </div>
    </div>
  );
}

function MonthGrid({
  month,
  byDate,
  startOn,
  labels,
  locale,
}: {
  month: Date;
  byDate: Map<string, ChallengeDayStatus>;
  startOn: string;
  labels: string[];
  locale: string;
}) {
  const year = month.getFullYear();
  const monthIndex = month.getMonth();
  const first = new Date(year, monthIndex, 1);
  const blanks = first.getDay();
  const total = new Date(year, monthIndex + 1, 0).getDate();
  const title = month.toLocaleDateString(locale === "en" ? "en-GB" : "pt-BR", { month: "long", year: "numeric" });
  const cells = [
    ...Array.from({ length: blanks }, () => null),
    ...Array.from({ length: total }, (_, index) => index + 1),
  ];

  return (
    <div>
      <div className="mb-3 font-display text-lg font-extrabold capitalize">{title}</div>
      <div className="grid grid-cols-7 gap-1 text-center text-[11px] font-bold uppercase text-muted-foreground">
        {labels.map((label, index) => (
          <div key={`${label}-${index}`}>{label}</div>
        ))}
      </div>
      <div className="mt-1 grid grid-cols-7 gap-1">
        {cells.map((day, index) => {
          if (day == null) return <div key={`empty-${index}`} />;
          const iso = `${year}-${String(monthIndex + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
          const status = byDate.get(iso);
          const started = iso === startOn;
          return (
            <div
              key={iso}
              title={iso}
              className={cn(
                "grid aspect-square place-items-center rounded-xl text-sm font-bold",
                tone(status),
                started && "ring-2 ring-sun",
              )}
            >
              {day}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function tone(status: ChallengeDayStatus | undefined) {
  if (status === "done") return "bg-mint text-mint-foreground";
  if (status === "missed") return "bg-coral text-coral-foreground";
  if (status === "today") return "border-2 border-ink bg-background";
  if (status === "upcoming") return "bg-muted text-muted-foreground";
  return "text-muted-foreground";
}

function Legend({ tone, label }: { tone: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-2">
      <span className={cn("size-3 rounded-full", tone)} />
      {label}
    </span>
  );
}
