export type Role = "student" | "teacher" | "admin";
export type Difficulty = "easy" | "medium" | "hard";

export interface User {
  id: number;
  username: string;
  full_name: string;
  email: string | null;
  role: Role;
  is_active: boolean;
  xp: number;
  level: number;
  xp_into_level: number;
  xp_for_next: number;
  created_at: string;
  last_active_at: string | null;
}

export interface ExerciseCard {
  id: number;
  code: string;
  title: string;
  difficulty: Difficulty;
  order: number;
  is_published: boolean;
  xp: number;
  best_score: number;
  attempts: number;
  solved: boolean;
}

export interface ModuleInfo {
  id: number;
  code: string;
  title: string;
  description: string;
  topics: string[];
  order: number;
  language: string;
  icon: string;
}

export interface ModuleProgress extends ModuleInfo {
  unlocked: boolean;
  completion: number;
  solved: number;
  total: number;
  exercises: ExerciseCard[];
}

export interface Example {
  input: string;
  output: string;
  explanation?: string;
}

export interface ExerciseDetail {
  id: number;
  code: string;
  title: string;
  difficulty: Difficulty;
  language: string;
  statement: string;
  concept: string;
  objectives: string[];
  constraints: string[];
  hints: string[];
  starter_code: string;
  examples: Example[];
  test_count: number;
  hidden_test_count: number;
  xp: number;
  module: { id: number; code: string; title: string };
  progress: { best_score: number; attempts: number; solved: boolean; xp_earned: number; last_code: string | null };
  prev_id: number | null;
  next_id: number | null;
  limits: { time_s: number; memory_mb: number };
}

export interface TestResult {
  index: number;
  test_id?: number;
  name: string;
  hidden: boolean;
  passed: boolean;
  status: string;
  input?: string;
  expected?: string;
  actual?: string;
  stderr?: string;
  exit_code?: number | null;
  time_ms: number;
  message: string;
  failure_hint?: string;
}

export interface SubmissionBrief {
  id: number;
  exercise_id: number;
  status: string;
  score: number;
  passed: number;
  total: number;
  xp_awarded: number;
  created_at: string;
  duration_ms: number;
}

export interface Submission extends SubmissionBrief {
  code: string;
  compile_output: string;
  results: TestResult[];
}

export interface BadgeInfo {
  key: string;
  name: string;
  description: string;
  icon: string;
  tier: "bronze" | "silver" | "gold";
  awarded_at: string | null;
}

export interface SubmitResponse {
  submission: Submission;
  xp_gained: number;
  new_badges: BadgeInfo[];
  unlocked_modules: { id: number; code: string; title: string }[];
  best_score: number;
  total_xp: number;
  tips: string[];
}

export interface RunResponse {
  status: string;
  compile_output: string;
  stdout: string;
  stderr: string;
  exit_code: number | null;
  time_ms: number;
  message: string;
  tips: string[];
}

export interface CompileResponse {
  ok: boolean;
  status: string;
  output: string;
  duration_ms: number;
  tips: string[];
}

export interface LeaderboardRow {
  rank: number;
  user_id: number;
  username: string;
  full_name: string;
  xp: number;
  total_xp: number;
  solved: number;
  submissions: number;
  accuracy: number;
  badges: number;
  last_active: string | null;
}

export interface Dashboard {
  user: User;
  rank: number | null;
  streak: { current: number; longest: number };
  stats: {
    submissions: number;
    tests_passed: number;
    accuracy: number;
    solved: number;
    total_exercises: number;
    modules_completed: number;
    modules_total: number;
  };
  modules: (ModuleInfo & { completion: number; solved: number; total: number; unlocked: boolean })[];
  badges: BadgeInfo[];
  next_exercise: { id: number; code: string; title: string; difficulty: Difficulty; module: string } | null;
  recent_submissions: (SubmissionBrief & { exercise_code: string; exercise_title: string })[];
  activity: Record<string, number>;
}

export interface TestCase {
  id: number;
  name: string;
  input: string;
  expected: string;
  hidden: boolean;
  enabled: boolean;
  compare_mode: "exact" | "normalized" | "tokens" | "numeric";
  weight: number;
  order: number;
  failure_hint: string;
}

export interface ExerciseFull {
  id: number;
  module_id: number;
  code: string;
  title: string;
  difficulty: Difficulty;
  order: number;
  language: string;
  is_published: boolean;
  statement: string;
  concept: string;
  objectives: string[];
  examples: Example[];
  constraints: string[];
  hints: string[];
  starter_code: string;
  solution_code: string;
  tests: TestCase[];
  created_at?: string;
  updated_at?: string;
  module?: { id: number; code: string; title: string };
}

export interface GradeReport {
  status: string;
  score: number;
  passed: number;
  total: number;
  compile_output: string;
  results: TestResult[];
  duration_ms: number;
}

export interface ExerciseAnalytics {
  id: number;
  code: string;
  title: string;
  difficulty: Difficulty;
  module_code: string;
  is_published: boolean;
  submissions: number;
  students_attempted: number;
  students_solved: number;
  success_rate: number;
  avg_attempts: number;
  avg_score: number;
  avg_best_score: number;
  common_failures: { status: string; count: number }[];
  common_compile_errors: { message: string; count: number }[];
  most_failed_tests: { test_id: number; name: string; hidden: boolean | null; failures: number; runs: number; fail_rate: number }[];
  best_score_distribution?: { range: string; count: number }[];
}
