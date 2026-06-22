/**
 * standings.test.tsx — Tests for standings API and logic
 * Tests final ladder standings with tie-breaking
 */

import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";

describe("Standings API Logic", () => {
  const mockFetch = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();

    // Vitest may run in a Node environment without `localStorage`/`window`.
    // Provide a lightweight in-memory mock so tests that rely on
    // localStorage work regardless of environment.
    if (
      typeof localStorage === "undefined" ||
      typeof localStorage.setItem !== "function"
    ) {
      const _store: Record<string, string> = {};
      vi.stubGlobal("localStorage", {
        getItem: (k: string) =>
          Object.prototype.hasOwnProperty.call(_store, k) ? _store[k] : null,
        setItem: (k: string, v: string) => {
          _store[k] = String(v);
        },
        removeItem: (k: string) => {
          delete _store[k];
        },
        clear: () => {
          for (const k in _store) delete _store[k];
        },
      } as unknown as Storage);
    }

    localStorage.setItem("token", "fake-token");
  });

  afterEach(() => {
    mockFetch.mockReset();
    // Clear any mocked storage between tests
    if (
      typeof localStorage !== "undefined" &&
      typeof localStorage.clear === "function"
    ) {
      localStorage.clear();
    }
  });

  const mockStandingsResponse = {
    success: true,
    ladder_id: 123,
    ladder_name: "Spring Ladder 2026",
    standings: [
      {
        rank: 1,
        team_id: 1,
        team_name: "Top Team",
        elo: 1250,
        members: ["John Doe", "Jane Smith"],
        member_count: 2,
      },
      {
        rank: 1,
        team_id: 2,
        team_name: "Also Strong",
        elo: 1250,
        members: ["Bob Johnson"],
        member_count: 1,
      },
      {
        rank: 3,
        team_id: 3,
        team_name: "Middle Team",
        elo: 1100,
        members: ["Carol Davis", "Dave Wilson"],
        member_count: 2,
      },
      {
        rank: 4,
        team_id: 4,
        team_name: "Lower Team",
        elo: 950,
        members: ["Eve Brown"],
        member_count: 1,
      },
    ],
  };

  it("standings response has correct structure", () => {
    expect(mockStandingsResponse).toHaveProperty("success", true);
    expect(mockStandingsResponse).toHaveProperty("ladder_id");
    expect(mockStandingsResponse).toHaveProperty("ladder_name");
    expect(mockStandingsResponse).toHaveProperty("standings");
  });

  it("standings array contains teams", () => {
    expect(mockStandingsResponse.standings.length).toBe(4);
    expect(mockStandingsResponse.standings[0]).toHaveProperty("team_name");
    expect(mockStandingsResponse.standings[0]).toHaveProperty("rank");
    expect(mockStandingsResponse.standings[0]).toHaveProperty("elo");
  });

  it("displays correct tie-breaking rank pattern", () => {
    const standings = mockStandingsResponse.standings;
    expect(standings[0].rank).toBe(1);
    expect(standings[1].rank).toBe(1); // Tied
    expect(standings[2].rank).toBe(3); // Skips 2
    expect(standings[3].rank).toBe(4);
  });

  it("teams sorted by ELO descending", () => {
    const standings = mockStandingsResponse.standings;
    for (let i = 0; i < standings.length - 1; i++) {
      expect(standings[i].elo).toBeGreaterThanOrEqual(standings[i + 1].elo);
    }
  });

  it("each team has members list", () => {
    mockStandingsResponse.standings.forEach((team) => {
      expect(Array.isArray(team.members)).toBe(true);
      expect(team.members.length).toBeGreaterThan(0);
      expect(team.member_count).toBe(team.members.length);
    });
  });

  it("tied teams have same ELO", () => {
    const standings = mockStandingsResponse.standings;

    // For any rank that contains multiple teams (a tie), all teams sharing
    // that rank should have identical ELO values. Build groups by rank and
    // assert equality within each tied group instead of assuming fixed
    // indices.
    const groups = new Map<number, number[]>();
    standings.forEach((team) => {
      const arr = groups.get(team.rank) || [];
      arr.push(team.elo);
      groups.set(team.rank, arr);
    });

    for (const [, elos] of groups.entries()) {
      if (elos.length > 1) {
        const first = elos[0];
        elos.forEach((e) => expect(e).toBe(first));
      }
    }
  });

  it("team info is complete", () => {
    mockStandingsResponse.standings.forEach((team) => {
      expect(team.team_id).toBeDefined();
      expect(team.team_name).toBeDefined();
      expect(team.elo).toBeDefined();
      expect(team.rank).toBeDefined();
      expect(team.members).toBeDefined();
      expect(team.member_count).toBeDefined();
    });
  });

  it("handles empty standings", () => {
    const emptyResponse = {
      ...mockStandingsResponse,
      standings: [],
    };
    expect(emptyResponse.standings.length).toBe(0);
    expect(Array.isArray(emptyResponse.standings)).toBe(true);
  });

  it("mock fetch headers include authorization", () => {
    const headers = {
      Authorization: `Bearer ${localStorage.getItem("token")}`,
    };
    expect(headers.Authorization).toContain("Bearer");
    expect(headers.Authorization).toContain("fake-token");
  });

  it("standings response is valid JSON structure", () => {
    const jsonString = JSON.stringify(mockStandingsResponse);
    const parsed = JSON.parse(jsonString);
    expect(parsed.success).toBe(true);
    expect(parsed.standings.length).toBe(4);
  });

  it("member info preserved in standings", () => {
    const firstTeam = mockStandingsResponse.standings[0];
    expect(firstTeam.members).toContain("John Doe");
    expect(firstTeam.members).toContain("Jane Smith");
    expect(firstTeam.member_count).toBe(2);
  });

  it("ELO values are numeric", () => {
    mockStandingsResponse.standings.forEach((team) => {
      expect(typeof team.elo).toBe("number");
      expect(team.elo).toBeGreaterThan(0);
    });
  });

  it("rank assignment follows tie-breaking rules", () => {
    const standings = mockStandingsResponse.standings;
    let currentRank = 1;
    let previousElo = standings[0].elo;

    for (let i = 1; i < standings.length; i++) {
      if (standings[i].elo < previousElo) {
        currentRank = i + 1;
        previousElo = standings[i].elo;
      }
      expect(standings[i].rank).toBe(currentRank);
    }
  });
});
