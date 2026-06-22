import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BrowserRouter } from "react-router-dom";
import FriendlyMatches from "../pages/FriendlyMatches";

const mockUseAuth = vi.fn();
const mockShowMessage = vi.fn();
const mockClearMessage = vi.fn();

vi.mock("../context/AuthContext", () => ({
  useAuth: () => mockUseAuth(),
}));

vi.mock("../hooks/useMessage", () => ({
  useMessage: () => ({
    message: "",
    clearMessage: mockClearMessage,
    showMessage: mockShowMessage,
  }),
}));

vi.mock("../components/MessageBanner", () => ({
  default: () => null,
}));

describe("FriendlyMatches page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    localStorage.setItem("token", "fake-token");
    mockUseAuth.mockReturnValue({ loggedInUser: "Test User" });
  });

  it("renders the creator view by default", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = typeof input === "string" ? input : input.toString();

        if (url === "/api/profile") {
          return {
            ok: true,
            json: async () => ({
              id: 1,
              first_name: "Current",
              last_name: "User",
              email: "current@test.com",
            }),
          } as Response;
        }

        if (url === "/api/friendly-matches/sports") {
          return {
            ok: true,
            json: async () => ({
              success: true,
              sports: [
                { id: 11, name: "Tennis", team_size: 1 },
                { id: 22, name: "Padel", team_size: 2 },
              ],
            }),
          } as Response;
        }

        if (url === "/api/friendly-matches/candidates") {
          return {
            ok: true,
            json: async () => ({
              success: true,
              candidates: [],
            }),
          } as Response;
        }

        throw new Error(`Unexpected fetch: ${url}`);
      }) as unknown as typeof fetch
    );

    render(
      <BrowserRouter>
        <FriendlyMatches />
      </BrowserRouter>
    );

    await waitFor(() => expect(screen.getByText("Friendly Match")).toBeInTheDocument());
    expect(screen.getByRole("tab", { name: "Create Match" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Choose your sport")).toBeInTheDocument();
  });

  it("shows pending invites and accepts an invite", async () => {
    const updatedMatch = {
      id: 100,
      sport: { id: 11, name: "Tennis", team_size: 1 },
      sport_id: 11,
      created_by: 2,
      played_at: "2026-05-10T18:00:00Z",
      status: "accepted",
      rules_text: "Best of 3",
      notes: "Center court",
      reported_by: null,
      confirmed_by: null,
      created_at: "2026-04-10T18:00:00Z",
      players: [
        { id: 1, user_id: 2, side: "A", user: { id: 2, first_name: "Alice", last_name: "Host", email: "a@test.com" } },
        { id: 2, user_id: 1, side: "B", user: { id: 1, first_name: "Current", last_name: "User", email: "current@test.com" } },
      ],
      responses: [
        { id: 1, user_id: 2, status: "accepted", responded_at: "2026-04-10T18:01:00Z", user: { id: 2, first_name: "Alice", last_name: "Host", email: "a@test.com" } },
        { id: 2, user_id: 1, status: "accepted", responded_at: "2026-04-10T18:02:00Z", user: { id: 1, first_name: "Current", last_name: "User", email: "current@test.com" } },
      ],
      my_response: {
        id: 2,
        user_id: 1,
        status: "accepted",
        responded_at: "2026-04-10T18:02:00Z",
        user: { id: 1, first_name: "Current", last_name: "User", email: "current@test.com" },
      },
      sets: [],
    };

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input.toString();

        if (url === "/api/profile") {
          return {
            ok: true,
            json: async () => ({
              id: 1,
              first_name: "Current",
              last_name: "User",
              email: "current@test.com",
            }),
          } as Response;
        }

        if (url === "/api/users/1/friendly-history") {
          return {
            ok: true,
            json: async () => ({
              success: true,
              user_id: 1,
              matches: [
                {
                  id: 100,
                  sport: { id: 11, name: "Tennis", team_size: 1 },
                  sport_id: 11,
                  created_by: 2,
                  played_at: "2026-05-10T18:00:00Z",
                  status: "pending",
                  rules_text: "Best of 3",
                  notes: "Center court",
                  reported_by: null,
                  confirmed_by: null,
                  created_at: "2026-04-10T18:00:00Z",
                  players: [
                    { id: 1, user_id: 2, side: "A", user: { id: 2, first_name: "Alice", last_name: "Host", email: "a@test.com" } },
                    { id: 2, user_id: 1, side: "B", user: { id: 1, first_name: "Current", last_name: "User", email: "current@test.com" } },
                  ],
                  responses: [
                    { id: 1, user_id: 2, status: "accepted", responded_at: "2026-04-10T18:01:00Z", user: { id: 2, first_name: "Alice", last_name: "Host", email: "a@test.com" } },
                    { id: 2, user_id: 1, status: "pending", responded_at: null, user: { id: 1, first_name: "Current", last_name: "User", email: "current@test.com" } },
                  ],
                  my_response: {
                    id: 2,
                    user_id: 1,
                    status: "pending",
                    responded_at: null,
                    user: { id: 1, first_name: "Current", last_name: "User", email: "current@test.com" },
                  },
                  sets: [],
                },
              ],
            }),
          } as Response;
        }

        if (url === "/api/friendly-matches/100/accept" && init?.method === "POST") {
          return {
            ok: true,
            json: async () => ({
              success: true,
              message: "friendly_match_accepted",
              friendly_match: updatedMatch,
            }),
          } as Response;
        }

        if (url === "/api/friendly-matches/sports") {
          return {
            ok: true,
            json: async () => ({
              success: true,
              sports: [],
            }),
          } as Response;
        }

        if (url === "/api/friendly-matches/candidates") {
          return {
            ok: true,
            json: async () => ({
              success: true,
              candidates: [],
            }),
          } as Response;
        }

        throw new Error(`Unexpected fetch: ${url}`);
      }) as unknown as typeof fetch
    );

    render(
      <BrowserRouter>
        <FriendlyMatches />
      </BrowserRouter>
    );

    const invitesTab = await screen.findByRole("tab", { name: "My Matches" });
    await waitFor(() => expect(vi.mocked(fetch)).toHaveBeenCalledWith("/api/profile", expect.anything()));
    fireEvent.click(invitesTab);

    await waitFor(() => expect(screen.getByText("Respond to your friendly matches")).toBeInTheDocument());
    expect(screen.getByText("Alice Host")).toBeInTheDocument();

    await waitFor(() => expect(screen.getByText("Respond to your friendly matches")).toBeInTheDocument());
    expect(screen.getByText("Alice Host")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Accept" }));

    await waitFor(() =>
      expect(mockShowMessage).toHaveBeenCalledWith("Invite accepted.", "success")
    );
    await waitFor(() => expect(screen.getByText("No open invites.")).toBeInTheDocument());
  });
});
