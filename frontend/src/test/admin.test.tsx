import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach } from "vitest";
import Admin from "../pages/Admin";

// Mocks for navigation and messaging functions
const mockNavigate = vi.fn();
const mockShowMessage = vi.fn();
const mockClearMessage = vi.fn();

// Mock the necessary modules and hooks
vi.mock("react-router-dom", () => ({ useNavigate: () => mockNavigate }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ isAdmin: true }),
}));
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

// Mock an example user and data for clubs/teams
const mockUser = {
  id: 1,
  first_name: "John",
  last_name: "Doe",
  email: "john@example.com",
  date_of_birth: "1990-01-01",
  created_at: "2024-01-10T00:00:00.000Z",
};
const mockClubs = [{ id: 1, name: "Club One", city: "Antwerp" }];
const mockTeams = [{ id: 1, name: "Team One", member_count: 1 }];

// Generate a valid token and store it in localStorage before each test is executed
beforeEach(() => {
  vi.clearAllMocks();
  localStorage.setItem("token", "fake-token");
  vi.stubGlobal(
    "fetch",
    vi.fn((url: RequestInfo | URL) => {
      if (typeof url === "string" && url === "/api/admin/users") {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve([mockUser]),
        } as Response);
      }
      if (typeof url === "string" && url === "/api/admin/clubs") {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(mockClubs),
        } as Response);
      }
      if (typeof url === "string" && url === "/api/admin/teams") {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(mockTeams),
        } as Response);
      }
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve({}),
      } as Response);
    }),
  );
});

describe("Admin", () => {
  it("renders users after loading", async () => {
    render(<Admin />);
    await waitFor(() => expect(screen.getByText("John")).toBeInTheDocument());
  });

  it("opens edit modal when clicking Edit", async () => {
    render(<Admin />);

    await waitFor(() => expect(screen.getByText("John")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));

    await waitFor(() =>
      expect(screen.getByText("Edit User")).toBeInTheDocument(),
    );
    await waitFor(() => {
      expect(
        screen.getByRole("option", { name: "Club One (Antwerp)" }),
      ).toBeInTheDocument();
    });
  });

  it("shows empty state when no users", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((url: RequestInfo | URL) => {
        if (typeof url === "string" && url === "/api/admin/users") {
          return Promise.resolve({
            ok: true,
            json: () => Promise.resolve([]),
          } as Response);
        }
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve([]),
        } as Response);
      }),
    );
    render(<Admin />);
    await waitFor(() =>
      expect(screen.getByText("No users found.")).toBeInTheDocument(),
    );
  });

  it("shows error message on fetch failure", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve({
          ok: false,
          json: () => Promise.resolve({}),
        } as Response),
      ),
    );
    render(<Admin />);
    await waitFor(() =>
      expect(mockShowMessage).toHaveBeenCalledWith(
        "Could not load users",
        "error",
      ),
    );
  });
});
