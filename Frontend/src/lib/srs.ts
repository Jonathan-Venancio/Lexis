import type { ReviewGrade, Word, WordStatus } from "@/types";

const MINUTE = 60 * 1000;
const DAY = 24 * 60 * MINUTE;

const LEARNING_STEPS = [1 * MINUTE, 10 * MINUTE];
const RELEARNING_STEPS = [10 * MINUTE];
export const STARTING_EASE = 2.5;
const MIN_EASE = 1.3;
const MAX_EASE = 6;
const HARD_FACTOR = 1.2;
const EASY_BONUS = 1.3;
const GRADUATING_INTERVAL = 1;
const EASY_INTERVAL = 4;
const MIN_INTERVAL = 1;
const MAX_INTERVAL = 36500;
const AGAIN_EASE_PENALTY = 0.2;
const HARD_EASE_PENALTY = 0.15;
const EASY_EASE_BONUS = 0.15;

export interface ScheduleResult {
  intervalDays: number;
  delayMs: number;
  status: WordStatus;
  ease: number;
  learningStep: number;
  relearning: boolean;
}

function clampEase(ease: number): number {
  return Math.min(MAX_EASE, Math.max(MIN_EASE, ease));
}

function roundInterval(value: number): number {
  return Math.min(MAX_INTERVAL, Math.max(MIN_INTERVAL, Math.floor(value + 0.5)));
}

function statusFor(days: number, learning: boolean): WordStatus {
  if (learning) return "learning";
  if (days >= 30) return "mastered";
  return "review";
}

function difficultyFromEase(ease: number): number {
  return Math.min(5, Math.max(1, Math.round((8.5 - ease * 2.2) * 10) / 10));
}

export function isLearningCard(word: Word): boolean {
  return word.relearning || word.status === "new" || word.status === "learning";
}

function isLearning(word: Word): boolean {
  return isLearningCard(word);
}

/** Next schedule for a word given a grade. Pure function. Anki-style SM-2. */
export function schedule(word: Word, grade: ReviewGrade): ScheduleResult {
  let ease = word.ease || STARTING_EASE;
  let step = word.learningStep || 0;
  let relearning = word.relearning;
  let interval = word.intervalDays || 0;

  if (isLearning(word)) {
    const steps = relearning ? RELEARNING_STEPS : LEARNING_STEPS;
    step = Math.max(0, Math.min(step, steps.length - 1));

    if (grade === "again") {
      return {
        intervalDays: relearning ? Math.max(interval, MIN_INTERVAL) : 0,
        delayMs: steps[0] ?? 10 * MINUTE,
        status: "learning",
        ease,
        learningStep: 0,
        relearning,
      };
    }

    if (grade === "hard") {
      const current = steps[step] ?? 10 * MINUTE;
      const next = steps[step + 1] ?? current * 2;
      return {
        intervalDays: relearning ? interval : 0,
        delayMs: Math.floor((current + next) / 2),
        status: "learning",
        ease,
        learningStep: step,
        relearning,
      };
    }

    if (grade === "good") {
      const nextStep = steps[step + 1];
      if (nextStep != null) {
        return {
          intervalDays: relearning ? interval : 0,
          delayMs: nextStep,
          status: "learning",
          ease,
          learningStep: step + 1,
          relearning,
        };
      }
      const days = relearning ? roundInterval(interval) : GRADUATING_INTERVAL;
      return {
        intervalDays: days,
        delayMs: days * DAY,
        status: statusFor(days, false),
        ease,
        learningStep: 0,
        relearning: false,
      };
    }

    ease = clampEase(ease + EASY_EASE_BONUS);
    const days = roundInterval(Math.max(EASY_INTERVAL, relearning ? interval : 0));
    return {
      intervalDays: days,
      delayMs: days * DAY,
      status: statusFor(days, false),
      ease,
      learningStep: 0,
      relearning: false,
    };
  }

  interval = Math.max(interval, MIN_INTERVAL);

  if (grade === "again") {
    ease = clampEase(ease - AGAIN_EASE_PENALTY);
    const lapse = roundInterval(interval * 0);
    return {
      intervalDays: lapse,
      delayMs: RELEARNING_STEPS[0] ?? 10 * MINUTE,
      status: "learning",
      ease,
      learningStep: 0,
      relearning: true,
    };
  }

  if (grade === "hard") {
    ease = clampEase(ease - HARD_EASE_PENALTY);
    const days = roundInterval(interval * HARD_FACTOR);
    return {
      intervalDays: days,
      delayMs: days * DAY,
      status: statusFor(days, false),
      ease,
      learningStep: 0,
      relearning: false,
    };
  }

  if (grade === "good") {
    const days = Math.max(interval + 1, roundInterval(interval * ease));
    return {
      intervalDays: days,
      delayMs: days * DAY,
      status: statusFor(days, false),
      ease,
      learningStep: 0,
      relearning: false,
    };
  }

  ease = clampEase(ease + EASY_EASE_BONUS);
  const days = Math.max(interval + 1, roundInterval(interval * ease * EASY_BONUS));
  return {
    intervalDays: days,
    delayMs: days * DAY,
    status: statusFor(days, false),
    ease,
    learningStep: 0,
    relearning: false,
  };
}

export function applyGrade(word: Word, grade: ReviewGrade, now = new Date()): Word {
  const s = schedule(word, grade);
  const success = grade === "good" || grade === "easy";
  return {
    ...word,
    ease: s.ease,
    learningStep: s.learningStep,
    relearning: s.relearning,
    difficulty: difficultyFromEase(s.ease),
    reviewCount: word.reviewCount + 1,
    successCount: word.successCount + (success ? 1 : 0),
    lastReviewedAt: now.toISOString(),
    nextReviewAt: new Date(now.getTime() + s.delayMs).toISOString(),
    intervalDays: s.intervalDays,
    status: s.status,
    lastGrade: grade,
  };
}

export function previewInterval(word: Word, grade: ReviewGrade): string {
  const s = schedule(word, grade);
  const mins = Math.round(s.delayMs / MINUTE);
  if (mins < 1.5) return "< 1 min";
  if (mins < 60) return `${mins} min`;
  const days = Math.round(s.delayMs / DAY);
  if (days === 1) return "1 day";
  if (days < 30) return `${days} days`;
  if (days < 60) return "1 month";
  return `${Math.round(days / 30)} months`;
}

export function isDue(word: Word, now = new Date()): boolean {
  return new Date(word.nextReviewAt).getTime() <= now.getTime();
}

export function dueWords(words: Word[], now = new Date()): Word[] {
  return words
    .filter((w) => isDue(w, now))
    .sort((a, b) => new Date(a.nextReviewAt).getTime() - new Date(b.nextReviewAt).getTime());
}

/** Reinsert elapsed learning cards two spots after the one just graded (or 1 / next). */
export function insertDueLearningCards(
  queue: Word[],
  gradedIndex: number,
  freshWords: Word[],
  now = new Date(),
): { queue: Word[]; nextIndex: number; done: boolean } {
  const nextIndex = gradedIndex + 1;
  const gradedId = queue[gradedIndex]?.id;
  const remaining = queue.slice(nextIndex);
  const remainingIds = new Set(remaining.map((word) => word.id));
  const byId = new Map(freshWords.map((word) => [word.id, word]));
  const sessionIds = new Set(queue.map((word) => word.id));

  const dueBack = [...sessionIds]
    .map((id) => byId.get(id))
    .filter((word): word is Word => Boolean(word))
    .filter((word) => word.id !== gradedId)
    .filter((word) => isDue(word, now) && isLearningCard(word))
    .filter((word) => !remainingIds.has(word.id))
    .sort((a, b) => new Date(a.nextReviewAt).getTime() - new Date(b.nextReviewAt).getTime());

  if (dueBack.length === 0) {
    return { queue, nextIndex, done: nextIndex >= queue.length };
  }

  const insertAt = nextIndex + Math.min(2, remaining.length);
  return {
    queue: [...queue.slice(0, insertAt), ...dueBack, ...queue.slice(insertAt)],
    nextIndex,
    done: false,
  };
}

export function successRate(word: Word): number {
  if (word.reviewCount === 0) return 0;
  return Math.round((word.successCount / word.reviewCount) * 100);
}
