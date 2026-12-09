import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { ArrowLeft, Flag, Pencil, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { useAppData } from "@/hooks/useAppData";
import { messagesFor, readLocale, useI18n } from "@/i18n";
import { formatDay, localDay } from "@/lib/dates";
import { PageLoading } from "@/components/layout/AppShell";
import { EmptyState } from "@/components/shared/EmptyState";
import { ConfirmDialog } from "@/components/shared/ConfirmDialog";
import { ChallengeCalendar } from "@/components/challenges/ChallengeCalendar";
import { ChallengeFormDialog } from "@/components/challenges/ChallengeFormDialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export const Route = createFileRoute("/challenges/$challengeId")({
  head: () => {
    const copy = messagesFor(readLocale());
    return {
      meta: [
        { title: copy.meta.challenge },
        { name: "description", content: copy.meta.challengeDescription },
        { property: "og:title", content: copy.meta.challenge },
        { property: "og:description", content: copy.meta.challengeDescription },
      ],
    };
  },
  component: ChallengeDetailPage,
});

function ChallengeDetailPage() {
  const { challengeId } = Route.useParams();
  const { ready, challenges, markChallengeDay, unmarkChallengeDay, deleteChallenge } = useAppData();
  const { t, locale } = useI18n();
  const navigate = useNavigate();
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const challenge = challenges.find((item) => item.id === challengeId);
  const today = localDay();

  if (!ready) return <PageLoading />;
  if (!challenge) {
    return (
      <EmptyState
        icon={Flag}
        title={t.challenges.notFound}
        action={
          <Button asChild variant="ink">
            <Link to="/challenges">{t.challenges.back}</Link>
          </Button>
        }
      />
    );
  }

  const todayEntry = challenge.days.find((day) => day.date === today);
  const current =
    challenge.stages.find((stage) => stage.id === (challenge.currentStageId ?? todayEntry?.stageId)) ??
    challenge.stages[0];
  const last = challenge.days[challenge.days.length - 1];
  const checkedToday = challenge.checkins.includes(today);
  const canToggleToday = challenge.days.some((day) => day.date === today && (day.status === "today" || day.status === "done"));

  const toggleToday = async () => {
    setSaving(true);
    try {
      if (checkedToday) await unmarkChallengeDay(challenge.id, today);
      else await markChallengeDay(challenge.id, today);
    } catch {
      toast.error(t.common.failed);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fade-up mx-auto max-w-4xl">
      <Link
        to="/challenges"
        className="mb-4 inline-flex items-center gap-2 text-sm font-semibold text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" /> {t.challenges.back}
      </Link>

      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="font-display text-3xl font-extrabold md:text-4xl">{challenge.title}</h1>
            <Badge variant={challenge.status === "completed" ? "mastered" : "grape-soft"}>
              {t.challenges[challenge.status]}
            </Badge>
          </div>
          {challenge.description && <p className="mt-2 text-muted-foreground">{challenge.description}</p>}
          <p className="mt-2 text-sm text-muted-foreground">
            {t.challenges.started} {formatDay(challenge.startOn, locale)}
            {last ? ` · ${t.challenges.ends} ${formatDay(last.date, locale)}` : ""}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => setEditOpen(true)}>
            <Pencil /> {t.challenges.edit}
          </Button>
          <Button variant="outline" onClick={() => setDeleteOpen(true)} aria-label={t.common.delete}>
            <Trash2 />
          </Button>
        </div>
      </div>

      {current && challenge.status !== "completed" && (
        <section className="mb-6 rounded-[26px] bg-ink p-6 text-ink-foreground md:p-8">
          <div className="text-sm font-semibold uppercase tracking-[0.2em] text-ink-foreground/50">
            {t.challenges.todayTask}
          </div>
          <div className="mt-2 font-display text-2xl font-extrabold">{current.title}</div>
          <p className="mt-2 text-ink-foreground/80">{current.instructions}</p>
          {canToggleToday && (
            <Button variant="pop" className="mt-5" disabled={saving} onClick={() => void toggleToday()}>
              {checkedToday ? t.challenges.unmarkToday : t.challenges.markToday}
            </Button>
          )}
        </section>
      )}

      <section className="surface-lg mb-6 p-6 md:p-8">
        <ChallengeCalendar challenge={challenge} />
        <p className="mt-4 text-xs text-muted-foreground">{t.challenges.startRing}</p>
      </section>

      <section className="grid gap-4">
        {challenge.stages.map((stage, index) => (
          <div key={stage.id} className="surface p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="font-display text-xl font-extrabold">
                {t.challenges.stageN(index + 1)} · {stage.title}
              </div>
              <div className="text-sm font-semibold text-muted-foreground">
                {t.challenges.progress(stage.doneDays, stage.durationDays)}
              </div>
            </div>
            <p className="mt-2 text-sm text-muted-foreground">{stage.instructions}</p>
            <p className="mt-2 text-sm">
              {formatDay(stage.startOn, locale)} — {formatDay(stage.endOn, locale)}
              {stage.extraDays > 0 ? ` · ${t.challenges.extra(stage.extraDays)}` : ""}
            </p>
          </div>
        ))}
      </section>

      <ChallengeFormDialog open={editOpen} onOpenChange={setEditOpen} challenge={challenge} />
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title={t.challenges.deleteTitle}
        description={t.challenges.deleteHint}
        destructive
        onConfirm={() => {
          void deleteChallenge(challenge.id).then(
            () => {
              toast.success(t.challenges.deleted);
              void navigate({ to: "/challenges" });
            },
            () => toast.error(t.common.failed),
          );
        }}
      />
    </div>
  );
}
