import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useAppData } from "@/hooks/useAppData";
import { useI18n } from "@/i18n";
import { localDay } from "@/lib/dates";
import type { Challenge, ChallengeStageInput } from "@/types";

interface ChallengeFormDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  challenge?: Challenge;
  onSaved?: (challenge: Challenge) => void;
}

const emptyStage = (): ChallengeStageInput => ({ title: "", durationDays: 30, instructions: "" });

export function ChallengeFormDialog({ open, onOpenChange, challenge, onSaved }: ChallengeFormDialogProps) {
  const { addChallenge, updateChallenge } = useAppData();
  const { t } = useI18n();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [startOn, setStartOn] = useState(localDay());
  const [stages, setStages] = useState<ChallengeStageInput[]>([emptyStage()]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    if (challenge) {
      setTitle(challenge.title);
      setDescription(challenge.description ?? "");
      setStartOn(challenge.startOn);
      setStages(
        challenge.stages.map((stage) => ({
          title: stage.title,
          durationDays: stage.durationDays,
          instructions: stage.instructions,
        })),
      );
      return;
    }
    setTitle("");
    setDescription("");
    setStartOn(localDay());
    setStages([emptyStage()]);
  }, [open, challenge]);

  const canSave =
    title.trim().length > 0 &&
    stages.length > 0 &&
    stages.every((stage) => stage.title.trim() && stage.instructions.trim() && stage.durationDays >= 1) &&
    !saving;

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!canSave) return;
    setSaving(true);
    try {
      const notes = description.trim();
      const input = {
        title: title.trim(),
        startOn,
        stages: stages.map((stage) => ({
          title: stage.title.trim(),
          durationDays: Number(stage.durationDays),
          instructions: stage.instructions.trim(),
        })),
        ...(notes ? { description: notes } : {}),
      };
      const saved = challenge
        ? await updateChallenge(challenge.id, { ...input, description: notes })
        : await addChallenge(input);
      toast.success(challenge ? t.challenges.updated : t.challenges.created);
      onOpenChange(false);
      onSaved?.(saved);
    } catch {
      toast.error(t.common.failed);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto rounded-3xl sm:max-w-xl">
        <form onSubmit={(event) => void save(event)} className="grid gap-4">
          <DialogHeader>
            <DialogTitle className="font-display text-2xl font-extrabold">
              {challenge ? t.challenges.edit : t.challenges.add}
            </DialogTitle>
            <DialogDescription>{t.challenges.formHint}</DialogDescription>
          </DialogHeader>

          <div className="grid gap-1.5">
            <Label htmlFor="challenge-title">{t.challenges.titleLabel}</Label>
            <Input
              id="challenge-title"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              className="h-11 rounded-2xl"
            />
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="challenge-start">{t.challenges.startLabel}</Label>
            <Input
              id="challenge-start"
              type="date"
              value={startOn}
              onChange={(event) => setStartOn(event.target.value)}
              className="h-11 rounded-2xl"
            />
          </div>
          <div className="grid gap-1.5">
            <Label htmlFor="challenge-notes">{t.challenges.notesLabel}</Label>
            <Textarea
              id="challenge-notes"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              className="min-h-20 rounded-2xl"
            />
          </div>

          <div className="grid gap-3">
            {stages.map((stage, index) => (
              <div key={index} className="surface grid gap-3 p-4">
                <div className="flex items-center justify-between">
                  <div className="font-display text-lg font-extrabold">{t.challenges.stageN(index + 1)}</div>
                  {stages.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setStages(stages.filter((_, current) => current !== index))}
                      className="grid size-8 cursor-pointer place-items-center rounded-full text-muted-foreground hover:bg-background"
                      aria-label={t.challenges.removeStage}
                    >
                      <Trash2 className="size-4" />
                    </button>
                  )}
                </div>
                <Input
                  value={stage.title}
                  placeholder={t.challenges.stageTitle}
                  onChange={(event) =>
                    setStages(stages.map((item, current) => (current === index ? { ...item, title: event.target.value } : item)))
                  }
                  className="h-10 rounded-2xl"
                />
                <div className="grid gap-1.5">
                  <Label>{t.challenges.daysLabel}</Label>
                  <Input
                    type="number"
                    min={1}
                    max={365}
                    value={stage.durationDays}
                    onChange={(event) =>
                      setStages(
                        stages.map((item, current) =>
                          current === index ? { ...item, durationDays: Number(event.target.value) } : item,
                        ),
                      )
                    }
                    className="h-10 rounded-2xl"
                  />
                </div>
                <Textarea
                  value={stage.instructions}
                  placeholder={t.challenges.stageTask}
                  onChange={(event) =>
                    setStages(
                      stages.map((item, current) =>
                        current === index ? { ...item, instructions: event.target.value } : item,
                      ),
                    )
                  }
                  className="min-h-24 rounded-2xl"
                />
              </div>
            ))}
            {stages.length < 12 && (
              <Button type="button" variant="outline" onClick={() => setStages([...stages, emptyStage()])}>
                <Plus /> {t.challenges.addStage}
              </Button>
            )}
          </div>

          <DialogFooter>
            <Button type="submit" variant="pop" disabled={!canSave}>
              {challenge ? t.common.saveChanges : t.challenges.create}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
