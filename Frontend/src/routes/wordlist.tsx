import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { useAppData } from "@/hooks/useAppData";
import { messagesFor, readLocale, useI18n } from "@/i18n";
import { PageHeader, PageLoading } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { ApiError, api } from "@/services/api";
import type { Deck, WordlistState } from "@/types";

export const Route = createFileRoute("/wordlist")({
  head: () => {
    const copy = messagesFor(readLocale());
    return {
      meta: [
        { title: copy.meta.wordlist },
        { name: "description", content: copy.meta.wordlistDescription },
        { property: "og:title", content: copy.meta.wordlist },
        { property: "og:description", content: copy.meta.wordlistDescription },
      ],
    };
  },
  component: WordlistPage,
});

function detailOf(error: unknown): string {
  if (!(error instanceof ApiError)) return "";
  const detail = (error.body as { detail?: unknown } | null)?.detail;
  return typeof detail === "string" ? detail : "";
}

function WordlistPage() {
  const { ready, rememberDeck, rememberLearnedWord, attachDeckWord } = useAppData();
  const { t } = useI18n();
  const [list, setList] = useState<WordlistState | null>(null);
  const [loading, setLoading] = useState(true);
  const [replacing, setReplacing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [translation, setTranslation] = useState("");

  useEffect(() => {
    let active = true;
    void api
      .wordlist()
      .then((next) => {
        if (active) setList(next);
      })
      .catch(() => {
        if (active) toast.error(t.common.failed);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [t.common.failed]);

  if (!ready || loading) return <PageLoading />;
  if (!list) {
    return (
      <div className="fade-up mx-auto max-w-3xl">
        <PageHeader title={t.wordlist.title} description={t.wordlist.description} />
        <p className="text-muted-foreground">{t.common.failed}</p>
      </div>
    );
  }

  const showImport = !list.imported || replacing;

  const learn = async (event: React.FormEvent) => {
    event.preventDefault();
    const text = translation.trim();
    if (!text || busy) return;
    setBusy(true);
    try {
      const result = await api.learnWordlist(text);
      rememberLearnedWord(result.word, result.wordlist.deckId);
      setList(result.wordlist);
      setTranslation("");
    } catch (error) {
      const detail = detailOf(error);
      if (detail === "wordlist-known" || detail === "wordlist-done" || detail === "wordlist-finished") {
        const next = await api.wordlist().catch(() => null);
        if (next) setList(next);
      }
      toast.error(detail === "wordlist-known" ? t.wordlist.known : t.wordlist.addFailed);
    } finally {
      setBusy(false);
    }
  };

  const skip = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const result = await api.skipWordlist();
      if (result.wordlist.deckId) attachDeckWord(result.wordlist.deckId, result.wordId);
      setList(result.wordlist);
      setTranslation("");
    } catch {
      toast.error(t.common.failed);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fade-up mx-auto max-w-3xl">
      <PageHeader
        title={t.wordlist.title}
        description={t.wordlist.description}
        actions={
          list.imported && !replacing ? (
            <Button type="button" variant="outline" size="sm" onClick={() => setReplacing(true)}>
              {t.wordlist.replace}
            </Button>
          ) : undefined
        }
      />
      {showImport ? (
        <ImportForm
          busy={busy}
          {...(list.imported ? { onCancel: () => setReplacing(false) } : {})}
          onImported={(next, deck) => {
            setList(next);
            setReplacing(false);
            setTranslation("");
            if (deck) rememberDeck(deck);
            toast.success(t.wordlist.imported(next.total));
          }}
        />
      ) : (
        <StudyCard
          list={list}
          translation={translation}
          busy={busy}
          onTranslation={setTranslation}
          onLearn={learn}
          onSkip={() => void skip()}
        />
      )}
    </div>
  );
}

function ImportForm({
  busy,
  onCancel,
  onImported,
}: {
  busy: boolean;
  onCancel?: () => void;
  onImported: (list: WordlistState, deck: Deck | null) => void;
}) {
  const { t } = useI18n();
  const [csv, setCsv] = useState("");
  const [fileName, setFileName] = useState("");
  const [deckOn, setDeckOn] = useState(false);
  const [deckName, setDeckName] = useState("");
  const [saving, setSaving] = useState(false);
  const nameOk = !deckOn || deckName.trim().length > 0;
  const canImport = csv.trim().length > 0 && nameOk && !saving && !busy;

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!canImport) return;
    setSaving(true);
    try {
      const result = await api.importWordlist(csv, deckOn ? deckName.trim() : null);
      onImported(result.wordlist, result.deck);
    } catch {
      toast.error(t.wordlist.importFailed);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="surface-lg grid gap-5 p-6 md:p-8">
      <div>
        <div className="text-sm font-semibold">{t.wordlist.importTitle}</div>
        <p className="mt-1 text-xs text-muted-foreground">{t.wordlist.importHint}</p>
      </div>
      <div className="grid gap-1.5">
        <Label htmlFor="wordlist-file">{t.wordlist.file}</Label>
        <Input
          id="wordlist-file"
          type="file"
          accept=".csv,text/csv"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (!file) {
              setCsv("");
              setFileName("");
              return;
            }
            setFileName(file.name);
            void file.text().then(setCsv);
          }}
          className="h-11 rounded-2xl bg-background file:mr-3 file:rounded-full file:border-0 file:bg-ink file:px-3 file:py-1 file:text-xs file:font-bold file:text-ink-foreground"
        />
        {fileName && <p className="text-xs text-muted-foreground">{fileName}</p>}
      </div>
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-sm font-semibold">{t.wordlist.deckToggle}</div>
          <p className="mt-1 text-xs text-muted-foreground">{t.wordlist.deckHint}</p>
        </div>
        <Switch checked={deckOn} onCheckedChange={setDeckOn} aria-label={t.wordlist.deckToggle} />
      </div>
      {deckOn && (
        <div className="grid gap-1.5">
          <Label htmlFor="wordlist-deck">{t.wordlist.deckName}</Label>
          <Input
            id="wordlist-deck"
            value={deckName}
            onChange={(event) => setDeckName(event.target.value)}
            className="h-11 rounded-2xl bg-background"
          />
          {deckName.trim() === "" && <p className="text-xs text-muted-foreground">{t.wordlist.deckNameMissing}</p>}
        </div>
      )}
      <div className="flex justify-end gap-2">
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel}>
            {t.common.cancel}
          </Button>
        )}
        <Button type="submit" variant="pop" disabled={!canImport}>
          {t.wordlist.importAction}
        </Button>
      </div>
    </form>
  );
}

function StudyCard({
  list,
  translation,
  busy,
  onTranslation,
  onLearn,
  onSkip,
}: {
  list: WordlistState;
  translation: string;
  busy: boolean;
  onTranslation: (value: string) => void;
  onLearn: (event: React.FormEvent) => void;
  onSkip: () => void;
}) {
  const { t } = useI18n();
  return (
    <section className="surface-lg grid gap-5 p-6 md:p-8">
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted-foreground">
        <span className="font-semibold text-foreground">{t.wordlist.progress(list.addedToday, list.goal)}</span>
        <span>{t.wordlist.pending(list.pending)}</span>
      </div>
      {list.doneForToday ? (
        <div>
          <h2 className="font-display text-3xl font-extrabold">{t.wordlist.doneTitle}</h2>
          <p className="mt-2 text-muted-foreground">{t.wordlist.doneHint}</p>
        </div>
      ) : !list.currentLemma ? (
        <div>
          <h2 className="font-display text-3xl font-extrabold">{t.wordlist.finishedTitle}</h2>
          <p className="mt-2 text-muted-foreground">{t.wordlist.finishedHint}</p>
        </div>
      ) : (
        <div className="grid gap-5">
          <div>
            <div className="text-xs font-bold uppercase tracking-[0.16em] text-muted-foreground">
              {t.wordlist.rank(list.currentRank ?? 0)}
            </div>
            <h2 className="mt-1 font-display text-5xl font-extrabold">{list.currentLemma}</h2>
            {list.deckName && <p className="mt-2 text-sm text-muted-foreground">{t.wordlist.deckLine(list.deckName)}</p>}
          </div>
          {list.alreadyKnown ? (
            <div className="grid gap-4">
              <div>
                <p className="font-semibold text-coral">{t.wordlist.known}</p>
                <p className="mt-1 text-sm text-muted-foreground">{t.wordlist.knownHint}</p>
              </div>
              <div className="flex justify-end">
                <Button type="button" variant="ink" disabled={busy} onClick={onSkip}>
                  {t.wordlist.knownAction}
                </Button>
              </div>
            </div>
          ) : (
            <form onSubmit={onLearn} className="grid gap-4">
              <div className="grid gap-1.5">
                <Label htmlFor="wordlist-translation">{t.wordlist.translation}</Label>
                <Input
                  id="wordlist-translation"
                  value={translation}
                  onChange={(event) => onTranslation(event.target.value)}
                  placeholder={t.wordlist.translationPlaceholder}
                  className="h-11 rounded-2xl bg-background"
                  autoFocus
                />
              </div>
              <div className="flex justify-end">
                <Button type="submit" variant="pop" disabled={busy || translation.trim().length === 0}>
                  {t.wordlist.add}
                </Button>
              </div>
            </form>
          )}
        </div>
      )}
    </section>
  );
}
