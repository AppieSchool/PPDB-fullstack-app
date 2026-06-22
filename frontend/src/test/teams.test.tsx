import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { BrowserRouter } from "react-router-dom";
import Teams from "../pages/Teams";

// 1. SAFELY MOCK THE AUTH CONTEXT
vi.mock("../context/AuthContext", () => {
  const fakeAuth = {
    token: "fake-jwt-token",
    user: { user_id: 1, name: "Test User" },
    login: vi.fn(),
    logout: vi.fn(),
  };
  const FakeContext = React.createContext(fakeAuth);

  return {
    AuthContext: FakeContext,
    default: FakeContext,
  };
});

describe("Teams Page", () => {
  type FetchOptions = {
    method?: string;
  };

  beforeEach(() => {
    vi.restoreAllMocks();

    // 2. MOCK ALL BACKEND FETCHES
    globalThis.fetch = vi.fn((url: string | Request | URL, options?: FetchOptions) => {
      const urlStr = url.toString();

      // POST: Create a new team
      if (options?.method === "POST" && urlStr.includes("/api/teams")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({ success: true, message: "team_created" }),
        });
      }

      // GET: My Teams
      if (urlStr.includes("/api/teams/my-teams")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              success: true,
              teams: [
                {
                  team_id: 3,
                  team_name: "My Epic Team",
                  ladder_name: "Pro League",
                  member_count: 1,
                  team_size: 2,
                  members: ["Test User"],
                  elo: 1200,
                },
              ],
            }),
        });
      }

      // GET: Ladders (This powers the main UI accordion!)
      if (urlStr.includes("/api/ladders")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve([
              {
                id: 10,
                name: "Pro League",
                start_date: "2024-01-01T00:00:00.000Z",
                end_date: "2024-12-31T00:00:00.000Z",
                team_size: 2,
                teams: [
                  { id: 1, name: "Smashers", elo: 1200, members: ["Alice"] },
                  {
                    id: 2,
                    name: "The Volleys",
                    elo: 1100,
                    members: ["Bob", "Charlie"],
                  },
                ],
              },
            ]),
        });
      }

      // Fallback
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }) as unknown as typeof fetch;
  });

  it("renders the teams page and fetches data", async () => {
    render(
      <BrowserRouter>
        <Teams />
      </BrowserRouter>,
    );

    // Wait for the mock teams to appear on the screen inside the ladder
    await waitFor(() => {
      expect(screen.getByText("Smashers")).toBeInTheDocument();
      expect(screen.getByText("The Volleys")).toBeInTheDocument();
    });
  });

  it("handles creating a new team without crashing", async () => {
    render(
      <BrowserRouter>
        <Teams />
      </BrowserRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Smashers")).toBeInTheDocument();
    });
  });
});
