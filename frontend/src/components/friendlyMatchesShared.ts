export type Step = 1 | 2 | 3 | 4;
export type SportKey = "tennis" | "padel";

export type SportOption = {
  key: SportKey;
  label: string;
  sportId: number;
  teamSize: 1 | 2;
};

export type CandidateUser = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
};

export type ProfileResponse = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
};

export type FriendlyMatchUser = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
};

export type FriendlyMatchPlayer = {
  id: number;
  user_id: number;
  side: "A" | "B";
  user: FriendlyMatchUser | null;
};

export type FriendlyMatchResponse = {
  id: number;
  user_id: number;
  status: "pending" | "accepted" | "rejected";
  responded_at: string | null;
  user: FriendlyMatchUser | null;
};

export type FriendlyMatch = {
  id: number;
  sport: {
    id: number;
    name: string;
    team_size: number;
  } | null;
  sport_id: number;
  created_by: number;
  played_at: string | null;
  duration_minutes: number;
  status: "pending" | "accepted" | "cancelled" | "completed";
  rules_text: string | null;
  notes: string | null;
  reported_by: number | null;
  confirmed_by: number | null;
  created_at: string | null;
  players: FriendlyMatchPlayer[];
  responses: FriendlyMatchResponse[];
  my_response: FriendlyMatchResponse | null;
  sets: Array<{
    set: number;
    side_a_score: number;
    side_b_score: number;
  }>;
};

export const SPORT_ORDER: Array<{ key: SportKey; label: string; teamSize: 1 | 2; icon: string; desc: string }> = [
  { key: "tennis", label: "Tennis", teamSize: 1, icon: "T", desc: "Singles or doubles" },
  { key: "padel", label: "Padel", teamSize: 2, icon: "P", desc: "Doubles format" },
];

export const STEPS = ["Sport", "Players", "Details", "Confirm"];

export const resolveSportKey = (sport: { name: string; team_size: number }): SportKey | null => {
  const n = sport.name.trim().toLowerCase();
  if (n.includes("tennis")) return "tennis";
  if (n.includes("padel")) return "padel";
  if (sport.team_size === 1) return "tennis";
  if (sport.team_size === 2) return "padel";
  return null;
};

export const isFutureDateTime = (value: string) => {
  if (!value) return false;
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return false;
  return parsed.getTime() > Date.now();
};

export const formatPersonName = (user: FriendlyMatchUser | ProfileResponse | CandidateUser | null) => {
  if (!user) return "Unknown user";
  return `${user.first_name} ${user.last_name}`;
};

export const formatFriendlyMatchDate = (value: string | null) => {
  if (!value) return "Unknown date";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString("nl-BE", { dateStyle: "medium", timeStyle: "short" });
};

export const formatFriendlyMatchDateRange = (value: string | null, durationMinutes?: number | null) => {
  if (!value) return "Unknown date";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  const duration = durationMinutes && durationMinutes > 0 ? durationMinutes : 90;
  const end = new Date(parsed.getTime() + duration * 60_000);
  return `${parsed.toLocaleDateString("nl-BE", { dateStyle: "medium" })}, ${parsed.toLocaleTimeString("nl-BE", { hour: "2-digit", minute: "2-digit" })} - ${end.toLocaleTimeString("nl-BE", { hour: "2-digit", minute: "2-digit" })}`;
};
