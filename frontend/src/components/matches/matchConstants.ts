export type Score = { set: number; home_score: number; away_score: number };

export type Match = {
  id: number;
  date: string;
  match_time: string | null;
  home_team_id: number;
  away_team_id: number;
  status: "pending" | "confirmed" | "completed" | "cancelled";
  cancelled: boolean;
  home_confirmed: boolean;
  sport: string | null;
  away_confirmed: boolean;
  reported_by: number | null;
  reported_by_team_id: number | null;
  reporter_is_my_team: boolean;
  scheduled_by: number | null;
  scores: Score[];
};

export type ConfirmPopup = {
  matchId: number;
  scores: Score[];
  step: "preview" | "warning";
};

export type OtherPlayer = { name: string; phone_number: string; side: string };

export type SchedulingStep =
  | "loading"
  | "pick-date"
  | "pick-time"
  | "confirm"
  | "conflict";

export type SchedulingModal = {
  matchId: number;
  step: SchedulingStep;
  overlappingDates: string[];
  otherPlayers: OtherPlayer[];
  chosenDate: string;
  chosenTime: string;
  conflictNames: string[];
  saving: boolean;
};

export type TabKey = "all" | "pending" | "confirmed" | "cancelled";

export const SUGGESTED_TIMES = [
  "09:00",
  "10:00",
  "11:00",
  "12:00",
  "13:00",
  "14:00",
  "15:00",
  "16:00",
  "17:00",
  "18:00",
  "19:00",
  "20:00",
  "21:00",
];

export const formatDate = (d: string) => {
  if (!d) return "";
  const [y, m, day] = d.split("-");
  return `${day}/${m}/${y}`;
};
