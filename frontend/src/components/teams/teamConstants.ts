export interface LadderTeam {
  id: number;
  name: string;
  elo: number;
  members: string[];
}

export interface Ladder {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  team_size: number;
  gender_restriction: string | null;
  min_age: number | null;
  max_age: number | null;
  teams: LadderTeam[];
}

export interface MyTeam {
  team_id: number;
  team_name: string;
  ladder_name: string;
  team_size: number;
  is_solo: boolean;
  member_count: number;
  members: string[];
  elo: number;
}

export const GENDER_LABEL: Record<string, string> = {
  male: "Mannen",
  female: "Vrouwen",
  non_binary: "Non-binair",
  other: "Other",
};

export const RESTRICTION_FALLBACK: Record<string, string> = {
  gender_not_allowed: "This ladder is reserved for a specific gender.",
  age_too_low: "You don't meet the minimum age for this ladder.",
  age_too_high: "You don't meet the maximum age for this ladder.",
  age_unknown:
    "This ladder has an age restriction but your date of birth isn't set.",
};

export const RESTRICTION_ERROR_CODES = new Set(Object.keys(RESTRICTION_FALLBACK));

export const token = () => localStorage.getItem("token") ?? "";
export const authHeader = () => ({ Authorization: `Bearer ${token()}` });

export function medalFor(rank: number) {
  return ["🥇", "🥈", "🥉"][rank] ?? null;
}

export function medalColor(rank: number) {
  return ["#f6c90e", "#b8c0cc", "#cd7f32"][rank] ?? "var(--text-muted)";
}
