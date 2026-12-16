export type WordStatus = "new" | "learning" | "review" | "mastered";

export type PartOfSpeech =
  | "noun"
  | "verb"
  | "adjective"
  | "adverb"
  | "conjunction"
  | "preposition"
  | "pronoun"
  | "other";

export interface Word {
  id: string;
  term: string;
  translation: string;
  definition: string;
  example: string;
  notes?: string;
  partOfSpeech?: PartOfSpeech;
  status: WordStatus;
  /** Last review button the user pressed. Empty until the word is reviewed. */
  lastGrade: ReviewGrade | null;
  createdAt: string; // ISO
  // Spaced repetition state (Anki SM-2)
  difficulty: number; // 1 (easy) .. 5 (hard), derived from ease
  ease: number;
  learningStep: number;
  relearning: boolean;
  reviewCount: number;
  successCount: number;
  lastReviewedAt: string | null;
  nextReviewAt: string; // ISO
  intervalDays: number;
}

export type WordInput = Pick<
  Word,
  "term" | "translation" | "definition" | "example" | "notes" | "partOfSpeech"
>;

export interface Sentence {
  id: string;
  text: string;
  translation?: string;
  notes?: string;
  createdAt: string;
}

export type SentenceInput = Pick<Sentence, "text" | "translation" | "notes">;

export interface Song {
  id: string;
  title: string;
  artist: string;
  album?: string;
  url?: string;
  lyrics: string;
  myTranslation: string;
  referenceTranslation: string;
  createdAt: string;
  updatedAt: string;
}

export type SongInput = Pick<
  Song,
  "title" | "artist" | "album" | "url" | "lyrics" | "myTranslation" | "referenceTranslation"
>;

export type ReviewGrade = "again" | "hard" | "good" | "easy";

export interface ReviewCard {
  wordId: string;
  word: Word;
}

export interface ReviewSession {
  startedAt: string;
  cards: ReviewCard[];
  index: number;
  results: Record<ReviewGrade, number>;
  finished: boolean;
}

/** Built-in deck that always contains every saved word. It is not stored. */
export const ALL_DECK_ID = "all";

export interface Deck {
  id: string;
  name: string;
  wordIds: string[];
  createdAt: string;
}

export interface WordlistState {
  imported: boolean;
  total: number;
  pending: number;
  addedToday: number;
  goal: number;
  doneForToday: boolean;
  deckId?: string | null;
  deckName?: string | null;
  currentLemma?: string | null;
  currentRank?: number | null;
  alreadyKnown: boolean;
}

export type ChallengeStatus = "scheduled" | "active" | "completed";
export type ChallengeDayStatus = "done" | "missed" | "today" | "upcoming";

export interface ChallengeStageInput {
  title: string;
  durationDays: number;
  instructions: string;
}

export interface ChallengeInput {
  title: string;
  description?: string;
  startOn: string;
  stages: ChallengeStageInput[];
}

export interface ChallengeStage {
  id: string;
  position: number;
  title: string;
  durationDays: number;
  instructions: string;
  startOn: string;
  endOn: string;
  extraDays: number;
  doneDays: number;
}

export interface ChallengeDay {
  date: string;
  stageId: string;
  status: ChallengeDayStatus;
}

export interface Challenge {
  id: string;
  title: string;
  description?: string | null;
  startOn: string;
  createdAt: string;
  status: ChallengeStatus;
  todayDone: boolean;
  currentStageId: string | null;
  stages: ChallengeStage[];
  days: ChallengeDay[];
  checkins: string[];
}

export interface Profile {
  name: string;
  email: string;
  dailyGoal: number;
  streakDays: number;
  emailReminders: boolean;
  reminderTime: string;
  reminderLateTime?: string | null;
  remindersReady: boolean;
  pushReady: boolean;
  pushPublicKey: string;
}

export type ThemeMode = "light" | "dark";

export interface AppData {
  words: Word[];
  sentences: Sentence[];
  songs: Song[];
  decks: Deck[];
  challenges: Challenge[];
  profile: Profile;
}

export type LineMatch = "correct" | "close" | "different" | "missing";
