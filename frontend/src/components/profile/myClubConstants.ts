export type Member = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  elo: number;
  is_admin: boolean;
};

export type JoinRequest = {
  id: number;
  user_id: number;
  requester_name: string;
  requester_email: string;
  motivation: string;
  status: "pending" | "approved" | "rejected";
  created_at: string;
};

export type ClubLadder = {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  team_size: number;
  rules: string;
  team_count: number;
  gender_restriction: string | null;
  min_age: number | null;
  max_age: number | null;
};

export const STATUS_LABEL: Record<
  JoinRequest["status"],
  { label: string; color: string }
> = {
  pending: { label: "In behandeling", color: "#f59e0b" },
  approved: { label: "Goedgekeurd", color: "#22c55e" },
  rejected: { label: "Afgewezen", color: "#ef4444" },
};

export const GENDER_OPTIONS: Array<{ value: string; label: string }> = [
  { value: "", label: "Geen restrictie (iedereen mag joinen)" },
  { value: "male", label: "Mannen" },
  { value: "female", label: "Vrouwen" },
  { value: "non_binary", label: "Non-binair" },
  { value: "other", label: "Other" },
];

export const GENDER_LABEL: Record<string, string> = {
  male: "Mannen",
  female: "Vrouwen",
  non_binary: "Non-binair",
  other: "Other",
};

export const authHeader = () => ({
  Authorization: `Bearer ${localStorage.getItem("token")}`,
});

export const TODAY = new Date().toISOString().split("T")[0];
