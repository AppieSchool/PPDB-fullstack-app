export type Club = {
  id: number;
  name: string;
  city: string;
  sports: string[];
  has_pending_request: boolean;
  request_status: "none" | "pending" | "member";
};

export type AttachedFile = {
  file: File;
  preview?: string;
};

export const MAX_FILES = 5;
export const MAX_SIZE_MB = 5;
