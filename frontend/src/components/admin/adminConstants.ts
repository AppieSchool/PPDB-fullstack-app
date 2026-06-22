export type AdminUser = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
  date_of_birth: string;
  created_at: string;
};

export type Club = { id: number; name: string; city: string };

export type LadderMembership = {
  team_id: number;
  team_name: string;
  ladder_id: number;
  ladder_name: string;
  is_solo: boolean;
  member_count: number;
  members: string[];
};

export const authHeader = () => ({
  Authorization: `Bearer ${localStorage.getItem("token")}`,
});
