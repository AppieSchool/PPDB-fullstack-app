import { render, screen, waitFor } from "@testing-library/react";
import { vi, describe, it, beforeEach, expect } from "vitest";
import Ladders from "../pages/Ladder";

const mockShowMessage = vi.fn();
const mockClearMessage = vi.fn();

vi.mock("../hooks/useMessage", () => ({
  useMessage: () => ({
    message: "",
    clearMessage: mockClearMessage,
    showMessage: mockShowMessage,
  }),
}));

vi.mock("../components/MessageBanner", () => ({
  default: ({ message }: { message: string }) =>
    message ? <div>{message}</div> : null,
}));

describe("Ladders page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem("token", "fake-token");

    vi.stubGlobal(
      "fetch",
      vi.fn((url: RequestInfo | URL) => {
        const u = typeof url === "string" ? url : "";

        if (u === "/api/ladders") {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve([
                {
                  id: 1,
                  name: "Test Ladder",
                  start_date: "2026-01-01",
                  end_date: "2026-12-31",
                  team_size: 2,
                  teams: [
                    {
                      id: 10,
                      name: "Alpha Team",
                      elo: 1200,
                      members: ["Alice", "Bob"],
                    },
                    {
                      id: 11,
                      name: "Beta Team",
                      elo: 1100,
                      members: ["Charlie", "Dave"],
                    },
                  ],
                },
              ]),
          } as Response);
        }

        if (u === "/api/teams/my-teams") {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                success: true,
                teams: [
                  {
                    team_id: 10,
                    team_name: "Alpha Team",
                    ladder_name: "Test Ladder",
                  },
                ],
              }),
          } as Response);
        }

        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ success: false }),
        } as Response);
      }),
    );
  });

  it("renders ladders, rankings and enrolled state", async () => {
    render(<Ladders />);

    // title
    expect(screen.getByText("Ladders")).toBeInTheDocument();

    // wait for data load
    await waitFor(() =>
      expect(screen.queryByText("Loading…")).not.toBeInTheDocument(),
    );

    // ladder name shown
    const testLadderElements = screen.getAllByText("Test Ladder");
    if (testLadderElements.length == 2) {
      expect(testLadderElements[1]).toBeInTheDocument();
    } else {
      expect(testLadderElements[0]).toBeInTheDocument();
    }

    // rankings shown
    expect(screen.getByText("Alpha Team")).toBeInTheDocument();
    expect(screen.getByText("Beta Team")).toBeInTheDocument();

    // elo values
    expect(screen.getByText("1200")).toBeInTheDocument();
    expect(screen.getByText("1100")).toBeInTheDocument();

    // enrolled state (because myTeams includes ladder_name match)
    expect(screen.getByText("✓ Enrolled")).toBeInTheDocument();
  });

  it("shows Join Ladder button when not enrolled", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((url: RequestInfo | URL) => {
        const u = typeof url === "string" ? url : "";

        if (u === "/api/ladders") {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve([
                {
                  id: 2,
                  name: "Another Ladder",
                  start_date: "2026-01-01",
                  end_date: "2026-12-31",
                  team_size: 1,
                  teams: [],
                },
              ]),
          } as Response);
        }

        if (u === "/api/teams/my-teams") {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                success: true,
                teams: [],
              }),
          } as Response);
        }

        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ success: false }),
        } as Response);
      }),
    );

    render(<Ladders />);

    await waitFor(() =>
      expect(screen.queryByText("Loading…")).not.toBeInTheDocument(),
    );

    expect(screen.getByText("Join Ladder")).toBeInTheDocument();
  });
});
