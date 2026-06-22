import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SubmitResults from "../pages/SubmitResults";

const mockNavigate = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>(
    "react-router-dom"
  );
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  };
});

const makeMatch = (overrides = {}) => ({
  id: 1,
  sport: "Tennis",
  ...overrides,
});

const renderComponent = (matchId = "1") =>
  render(
    <MemoryRouter initialEntries={[`/matches/${matchId}/submit-results`]}>
      <Routes>
        <Route path="/matches/:matchId/submit-results" element={<SubmitResults />} />
      </Routes>
    </MemoryRouter>
  );

describe("SubmitResults page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.setItem("token", "fake-token");

    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input.toString();

        if (url === "/api/matches" && (!init?.method || init.method === "GET")) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                success: true,
                matches: [makeMatch()],
              }),
          } as Response);
        }

        if (url === "/api/matches/1/result" && init?.method === "POST") {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve({ success: true }),
          } as Response);
        }

        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ error: "unknown" }),
        } as Response);
      })
    );
  });

  it("renders the submit results page with set inputs", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    expect(screen.getAllByText(/Set 1/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/Set 2/).length).toBeGreaterThanOrEqual(1);

    expect(screen.getByText(/Tennis/)).toBeInTheDocument();
  });

  it("picks up the sport from the matched match in the API response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input.toString();

        if (url === "/api/matches" && (!init?.method || init.method === "GET")) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({
                success: true,
                matches: [makeMatch({ sport: "Padel" })],
              }),
          } as Response);
        }

        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ error: "unknown" }),
        } as Response);
      })
    );

    renderComponent();

    await waitFor(() =>
      expect(screen.getByText(/Padel/)).toBeInTheDocument()
    );
  });

  it("shows an error when a set is not filled in", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    fireEvent.click(screen.getByRole("button", { name: /submit results/i }));

    await waitFor(() =>
      expect(
        screen.getByText(/Set 1 is not filled in/i)
      ).toBeInTheDocument()
    );
  });

  it("shows an error when a set is a draw", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    const allInputs = document.querySelectorAll("input.sr-input");
    fireEvent.change(allInputs[0], { target: { value: "6" } }); // set 1 home
    fireEvent.change(allInputs[1], { target: { value: "6" } }); // set 1 away — draw
    fireEvent.change(allInputs[2], { target: { value: "6" } }); // set 2 home
    fireEvent.change(allInputs[3], { target: { value: "4" } }); // set 2 away

    fireEvent.click(screen.getByRole("button", { name: /submit results/i }));

    await waitFor(() =>
      expect(
        screen.getByText(/Set 1 cannot be a draw/i)
      ).toBeInTheDocument()
    );
  });

  it("adds a set when '+ Add Set' is clicked", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    fireEvent.click(screen.getByRole("button", { name: /add set/i }));

    expect(screen.getAllByText(/Set 3/).length).toBeGreaterThanOrEqual(1);
  });

  it("does not add more than 5 sets", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    const addBtn = screen.getByRole("button", { name: /add set/i });

    fireEvent.click(addBtn);
    fireEvent.click(addBtn);
    fireEvent.click(addBtn);
    fireEvent.click(addBtn);

    expect(screen.getAllByText(/Set 5/).length).toBeGreaterThanOrEqual(1);
    expect(screen.queryAllByText(/Set 6/).length).toBe(0);
  });

  it("removes a set when the remove button is clicked", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    fireEvent.click(screen.getByRole("button", { name: /add set/i }));
    expect(screen.getAllByText(/Set 3/).length).toBeGreaterThanOrEqual(1);

    const removeBtns = screen.getAllByText("✕");
    fireEvent.click(removeBtns[0]);

    await waitFor(() =>
      expect(screen.queryAllByText(/Set 3/).length).toBe(0)
    );
  });

  it("calls the result endpoint with correct payload on valid submit", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    const allInputs = document.querySelectorAll("input.sr-input");
    fireEvent.change(allInputs[0], { target: { value: "6" } }); // set 1 home
    fireEvent.change(allInputs[1], { target: { value: "4" } }); // set 1 away
    fireEvent.change(allInputs[2], { target: { value: "6" } }); // set 2 home
    fireEvent.change(allInputs[3], { target: { value: "3" } }); // set 2 away

    fireEvent.click(screen.getByRole("button", { name: /submit results/i }));

    await waitFor(() =>
      expect(globalThis.fetch).toHaveBeenCalledWith(
        "/api/matches/1/result",
        expect.objectContaining({
          method: "POST",
          body: JSON.stringify({
            sets: [
              { set: 1, home_score: 6, away_score: 4 },
              { set: 2, home_score: 6, away_score: 3 },
            ],
          }),
        })
      )
    );
  });

  it("navigates to /matches after successful submit", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    const allInputs = document.querySelectorAll("input.sr-input");
    fireEvent.change(allInputs[0], { target: { value: "6" } });
    fireEvent.change(allInputs[1], { target: { value: "4" } });
    fireEvent.change(allInputs[2], { target: { value: "6" } });
    fireEvent.change(allInputs[3], { target: { value: "3" } });

    fireEvent.click(screen.getByRole("button", { name: /submit results/i }));

    await waitFor(() =>
      expect(mockNavigate).toHaveBeenCalledWith("/matches")
    );
  });

  it("shows server error message when result endpoint returns an error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input.toString();

        if (url === "/api/matches" && (!init?.method || init.method === "GET")) {
          return Promise.resolve({
            ok: true,
            json: () =>
              Promise.resolve({ success: true, matches: [makeMatch()] }),
          } as Response);
        }

        if (url === "/api/matches/1/result" && init?.method === "POST") {
          return Promise.resolve({
            ok: false,
            json: () =>
              Promise.resolve({ error: "match_not_found" }),
          } as Response);
        }

        return Promise.resolve({
          ok: false,
          json: () => Promise.resolve({ error: "unknown" }),
        } as Response);
      })
    );

    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    const allInputs = document.querySelectorAll("input.sr-input");
    fireEvent.change(allInputs[0], { target: { value: "6" } });
    fireEvent.change(allInputs[1], { target: { value: "4" } });
    fireEvent.change(allInputs[2], { target: { value: "6" } });
    fireEvent.change(allInputs[3], { target: { value: "3" } });

    fireEvent.click(screen.getByRole("button", { name: /submit results/i }));

    await waitFor(() =>
      expect(screen.getByText("match_not_found")).toBeInTheDocument()
    );
  });

  it("navigates back to /matches when back button is clicked", async () => {
    renderComponent();

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Submit Results" })).toBeInTheDocument()
    );

    fireEvent.click(screen.getByRole("button", { name: /back to matches/i }));

    expect(mockNavigate).toHaveBeenCalledWith("/matches");
  });

  it("shows loading state initially", () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        () =>
          new Promise(() => {
          })
      )
    );

    renderComponent();

    expect(screen.getByText("Loading match...")).toBeInTheDocument();
  });
});