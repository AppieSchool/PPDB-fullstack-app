export interface Team {
  id: number;
  name: string;
  elo: number;
  members: string[];
}

export interface LadderData {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  team_size: number;
  gender_restriction: string | null;
  min_age: number | null;
  max_age: number | null;
  teams: Team[];
}

export interface MyTeam {
  team_id: number;
  team_name: string;
  ladder_name: string;
}

export const GENDER_LABEL: Record<string, string> = {
  male: "Mannen",
  female: "Vrouwen",
  non_binary: "Non-binair",
  other: "Other",
};

export const RESTRICTION_FALLBACK: Record<string, string> = {
  gender_not_allowed: "Deze ladder is voorbehouden aan een specifiek geslacht.",
  age_too_low: "Je voldoet niet aan de minimale leeftijd voor deze ladder.",
  age_too_high: "Je voldoet niet aan de maximale leeftijd voor deze ladder.",
  age_unknown:
    "Deze ladder heeft een leeftijdsrestrictie, maar je geboortedatum is niet ingesteld.",
};

export const RESTRICTION_ERROR_CODES = new Set(Object.keys(RESTRICTION_FALLBACK));

export const medalEmoji = (i: number) => ["🥇", "🥈", "🥉"][i] ?? `#${i + 1}`;
export const medalColor = (i: number) =>
  ["#f6c90e", "#b8c0cc", "#cd7f32"][i] ?? "var(--text-muted)";
