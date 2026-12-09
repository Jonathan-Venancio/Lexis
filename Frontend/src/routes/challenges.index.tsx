import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { Flag, Plus } from "lucide-react";
import { useAppData } from "@/hooks/useAppData";
import { messagesFor, readLocale, useI18n } from "@/i18n";
import { formatDay } from "@/lib/dates";
import { PageHeader, PageLoading } from "@/components/layout/AppShell";
import { EmptyState } from "@/components/shared/EmptyState";
import { ChallengeFormDialog } from "@/components/challenges/ChallengeFormDialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export const Route = createFileRoute("/challenges/")({
  head: () => {
    const copy = messagesFor(readLocale());
    return {
      meta: [
        { title: copy.meta.challenges },
        { name: "description", content: copy.meta.challengesDescription },
        { property: "og:title", content: copy.meta.challenges },
        { property: "og:description", content: copy.meta.challengesDescription },
      ],
    };
  },
  component: ChallengesPage,
});

function ChallengesPage() {
  const { ready, challenges } = useAppData();
  const { t, locale } = useI18n();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  if (!ready) return <PageLoading />;

  return (
    <div className="fade-up">
      <PageHeader
        title={t.challenges.title}
        description={t.challenges.description}
        actions={
          <Button variant="pop" onClick={() => setOpen(true)}>
            <Plus /> {t.challenges.add}
          </Button>
        }
      />

      {challenges.length === 0 ? (
        <EmptyState
          icon={Flag}
          title={t.challenges.empty}
          description={t.challenges.emptyHint}
          action={
            <Button variant="ink" onClick={() => setOpen(true)}>
              <Plus /> {t.challenges.add}
            </Button>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {challenges.map((challenge) => {
            const planned = challenge.stages.reduce((sum, stage) => sum + stage.durationDays, 0);
            const done = challenge.checkins.length;
            const last = challenge.days[challenge.days.length - 1];
            return (
              <Link
                key={challenge.id}
                to="/challenges/$challengeId"
                params={{ challengeId: challenge.id }}
                className="surface flex flex-col p-6 transition-transform hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="font-display text-2xl font-extrabold leading-tight">{challenge.title}</div>
                  <Badge variant={challenge.status === "completed" ? "mastered" : challenge.status === "scheduled" ? "muted" : "grape-soft"}>
                    {t.challenges[challenge.status]}
                  </Badge>
                </div>
                <p className="mt-2 text-sm text-muted-foreground">
                  {t.challenges.started} {formatDay(challenge.startOn, locale)}
                  {last ? ` · ${t.challenges.ends} ${formatDay(last.date, locale)}` : ""}
                </p>
                <p className="mt-3 text-sm font-semibold">{t.challenges.progress(done, planned)}</p>
                {!challenge.todayDone && challenge.status === "active" && (
                  <p className="mt-2 text-sm font-semibold text-coral">{t.home.challengePending}</p>
                )}
              </Link>
            );
          })}
        </div>
      )}

      <ChallengeFormDialog
        open={open}
        onOpenChange={setOpen}
        onSaved={(challenge) => void navigate({ to: "/challenges/$challengeId", params: { challengeId: challenge.id } })}
      />
    </div>
  );
}
