import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Matches from "../pages/Matches";

const mockShowMessage = vi.fn();
const mockClearMessage = vi.fn();
const mockLogout = vi.fn();
let mockIsAdmin = false;
let mockMyTeams: Array<{ team_id: number }> = [];

vi.mock("../hooks/useMessage", () => ({
  useMessage: () => ({
    message: null,
    clearMessage: mockClearMessage,
    showMessage: mockShowMessage,
  }),
}));

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    logout: mockLogout,
    isAdmin: mockIsAdmin,
  }),
}));

vi.mock("../components/MessageBanner", () => ({
  default: () => null,
}));

const makeMatch = (overrides = {}) => ({
  id: 1,
  date: "2026-10-01",
  match_time: null,
  scheduled_by: null,
  home_team_id: 10,
  away_team_id: 12,
  status: "pending",
  cancelled: false,
  home_confirmed: false,
  away_confirmed: false,
  reported_by: null,
  reported_by_team_id: null,
  reporter_is_my_team: false,
  scores: [],
  sport: null,
  ...overrides,
});

describe("Matches page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockIsAdmin = false;
    mockMyTeams = [];
    localStorage.setItem("token", "fake-token");

    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input.toString();

        if (
          url === "/api/matches" &&
          (!init || !init.method || init.method === "GET")
        ) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                success: true,
                matches: [makeMatch()],
              }),
          } as Response);
        }

        if (
          url === "/api/teams/my-teams" &&
          (!init || !init.method || init.method === "GET")
        ) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ teams: mockMyTeams }),
          } as Response);
        }

        if (url === "/api/matches/1/confirm" && init?.method === "POST") {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ success: true, status: "pending" }),
          } as Response);
        }

        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ error: "unknown" }),
        } as Response);
      }),
    );
  });

  it("renders match cards from API", async () => {
    render(
      <MemoryRouter>
        <Matches />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByText("Match #1")).toBeInTheDocument(),
    );
    expect(screen.getByText(/Team 10/)).toBeInTheDocument();
    expect(screen.getByText("pending")).toBeInTheDocument();
    // No accept button visible when user is not a participant
    expect(
      screen.queryByRole("button", { name: /accept/i }),
    ).not.toBeInTheDocument();
  });

  it("calls confirm endpoint when user accepts a match", async () => {
    mockMyTeams = [{ team_id: 10 }];

    // Override fetch to return a match that already has a scheduled time.
    // Accept/decline buttons are only shown after a match_time is set.
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input.toString();

        if (
          url === "/api/matches" &&
          (!init?.method || init.method === "GET")
        ) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                success: true,
                matches: [makeMatch({ match_time: "10:00", scheduled_by: 99 })],
              }),
          } as Response);
        }
        if (
          url === "/api/teams/my-teams" &&
          (!init?.method || init.method === "GET")
        ) {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ teams: mockMyTeams }),
          } as Response);
        }
        if (url === "/api/matches/1/confirm" && init?.method === "POST") {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ success: true, status: "pending" }),
          } as Response);
        }
        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ error: "unknown" }),
        } as Response);
      }),
    );

    render(
      <MemoryRouter>
        <Matches />
      </MemoryRouter>,
    );

    await waitFor(() =>
      expect(screen.getByText("Match #1")).toBeInTheDocument(),
    );

    // Button text is "✓ Accept" — match with /accept/i
    fireEvent.click(screen.getByRole("button", { name: /accept/i }));

    await waitFor(() =>
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/matches/1/confirm",
        expect.objectContaining({ method: "POST" }),
      ),
    );
  });

  it("logs out when matches endpoint returns 401", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve({
          ok: false,
          status: 401,
          json: () => Promise.resolve({ error: "Invalid token" }),
        } as Response),
      ),
    );

    render(
      <MemoryRouter>
        <Matches />
      </MemoryRouter>,
    );

    await waitFor(() => expect(mockLogout).toHaveBeenCalled());
    // Message matches what Matches.tsx actually passes to showMessage on 401
    expect(mockShowMessage).toHaveBeenCalledWith("Session expired", "error");
  });
});
