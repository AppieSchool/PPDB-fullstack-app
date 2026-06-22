import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { vi, describe, it, expect, beforeEach, afterEach } from "vitest";
import Calendar from "../components/Calendar";

const mockFetch = vi.fn();
const mockNavigate = vi.fn();

const formatTestDate = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

vi.mock("react-router-dom", () => ({
  useNavigate: () => mockNavigate,
}));

describe("Calendar Component", () => {
  const mockShowMessage = vi.fn();

  beforeEach(() => {
    vi.spyOn(Storage.prototype, "getItem").mockReturnValue("fake-token");
    globalThis.fetch = mockFetch as never;
    Object.assign(navigator, {
      clipboard: {
        writeText: vi.fn().mockResolvedValue(undefined),
      },
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    mockFetch.mockReset();
    mockNavigate.mockReset();
  });

  it("renders the calendar and fetches initial calendar data", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        success: true,
        availability_dates: ["2026-03-15", "2026-03-16"],
        calendar_feed_url: "http://localhost/api/calendar/feed/test-token.ics",
        events: [
          {
            id: "match-1",
            type: "match",
            date: "2026-03-15",
            datetime: null,
            title: "Match vs Team B",
            status: "pending",
          },
        ],
      }),
    });

    render(<Calendar showMessage={mockShowMessage} />);

    expect(
      screen.getByRole("button", { name: /Save Availability/i }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("button", { name: /Copy iCal link/i }),
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        "/api/calendar",
        expect.objectContaining({
          method: "GET",
          headers: { Authorization: "Bearer fake-token" },
        }),
      );
    });
  });

  it("copies the iCal subscription link", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        success: true,
        availability_dates: [],
        calendar_feed_url: "http://localhost/api/calendar/feed/test-token.ics",
        events: [],
      }),
    });

    render(<Calendar showMessage={mockShowMessage} />);
    const copyButton = await screen.findByRole("button", {
      name: /Copy iCal link/i,
    });

    await waitFor(() => {
      expect(copyButton).not.toBeDisabled();
    });

    fireEvent.click(copyButton);

    await waitFor(() => {
      expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
        "http://localhost/api/calendar/feed/test-token.ics",
      );
      expect(mockShowMessage).toHaveBeenCalledWith(
        "iCal link copied.",
        "success",
      );
    });
  });

  it("copies the iCal subscription link without clipboard API", async () => {
    Object.assign(navigator, { clipboard: undefined });
    Object.defineProperty(document, "execCommand", {
      configurable: true,
      value: vi.fn(),
    });
    const execCommand = vi.spyOn(document, "execCommand").mockReturnValue(true);
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        success: true,
        availability_dates: [],
        calendar_feed_url: "http://localhost/api/calendar/feed/test-token.ics",
        events: [],
      }),
    });

    render(<Calendar showMessage={mockShowMessage} />);
    const copyButton = await screen.findByRole("button", {
      name: /Copy iCal link/i,
    });

    await waitFor(() => {
      expect(copyButton).not.toBeDisabled();
    });

    fireEvent.click(copyButton);

    await waitFor(() => {
      expect(execCommand).toHaveBeenCalledWith("copy");
      expect(mockShowMessage).toHaveBeenCalledWith(
        "iCal link copied.",
        "success",
      );
    });
  });

  it("can add and remove availability slots for a selected date", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, availability_dates: [], events: [] }),
    });

    render(<Calendar showMessage={mockShowMessage} />);

    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    const dayButton = screen
      .getByText("15", { selector: ".calendar-day-number" })
      .closest("button");
    expect(dayButton).not.toBeNull();

    fireEvent.click(dayButton!);
    fireEvent.click(screen.getByRole("button", { name: /Add availability/i }));

    expect(dayButton).toHaveClass("calendar-day--available");
    expect(screen.getByText("18:00 - 20:00")).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", { name: /Remove 18:00 to 20:00/i }),
    );
    expect(dayButton).not.toHaveClass("calendar-day--available");
  });

  it("shows match details for the selected date", async () => {
    const eventDate = formatTestDate(
      new Date(new Date().getFullYear(), new Date().getMonth(), 15),
    );

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        success: true,
        availability_dates: [],
        events: [
          {
            id: "match-1",
            type: "match",
            date: eventDate,
            datetime: null,
            title: "Match vs Team B",
            status: "confirmed",
          },
          {
            id: "friendly-2",
            type: "friendly_match",
            date: eventDate,
            datetime: `${eventDate}T19:30:00`,
            title: "Friendly match",
            status: "pending",
            duration_minutes: 90,
          },
        ],
      }),
    });

    render(<Calendar showMessage={mockShowMessage} />);
    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    const dayButton = screen
      .getByText("15", { selector: ".calendar-day-number" })
      .closest("button");
    fireEvent.click(dayButton!);

    expect(screen.getByText("Match vs Team B")).toBeInTheDocument();
    expect(screen.getByText("Friendly match")).toBeInTheDocument();

    const openButtons = screen.getAllByRole("button", { name: /Open/i });
    fireEvent.click(openButtons[0]);
    expect(mockNavigate).toHaveBeenCalledWith("/matches");

    fireEvent.click(openButtons[1]);
    expect(mockNavigate).toHaveBeenCalledWith("/friendly-matches?view=matches");
  });

  it("saves the selected availability and shows a success message", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, availability_dates: [], events: [] }),
    });

    render(<Calendar showMessage={mockShowMessage} />);
    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    const dayButton = screen
      .getByText("10", { selector: ".calendar-day-number" })
      .closest("button");
    fireEvent.click(dayButton!);
    fireEvent.click(screen.getByRole("button", { name: /Add availability/i }));

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ message: "Successfully saved!" }),
    });

    const saveButton = screen.getByRole("button", {
      name: /Save Availability/i,
    });
    fireEvent.click(saveButton);

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        "/api/availability",
        expect.objectContaining({
          method: "POST",
          body: expect.stringContaining("slots"),
        }),
      );
      expect(mockShowMessage).toHaveBeenCalledWith(
        "🎉 Successfully saved!",
        "success",
      );
    });
  });

  it("shows an error message if the save API call fails", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, availability_dates: [], events: [] }),
    });

    render(<Calendar showMessage={mockShowMessage} />);
    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    mockFetch.mockResolvedValueOnce({
      ok: false,
      json: async () => ({ error: "Network error" }),
    });

    const saveButton = screen.getByRole("button", {
      name: /Save Availability/i,
    });
    fireEvent.click(saveButton);

    await waitFor(() => {
      expect(mockShowMessage).toHaveBeenCalledWith(
        "Error: Network error",
        "error",
      );
    });
  });

  it("renders correctly in readOnly mode and navigates to /availability", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, availability_dates: [], events: [] }),
    });

    render(<Calendar showMessage={mockShowMessage} readOnly={true} />);
    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    expect(
      screen.queryByRole("button", { name: /Save Availability/i }),
    ).not.toBeInTheDocument();

    const setAvailButton = screen.getByRole("button", {
      name: /Set your availability/i,
    });
    expect(setAvailButton).toBeInTheDocument();

    fireEvent.click(setAvailButton);
    expect(mockNavigate).toHaveBeenCalledWith("/availability");

    const dayButton = screen
      .getByText("15", { selector: ".calendar-day-number" })
      .closest("button");
    fireEvent.click(dayButton!);
    expect(dayButton).not.toHaveClass("calendar-day--available");
  });

  it("can repeat a slot for a custom week count", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, availability_dates: [], events: [] }),
    });

    render(<Calendar showMessage={mockShowMessage} readOnly={false} />);
    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    const repeatStartDay = 6;
    const dayButton = screen
      .getByText(String(repeatStartDay), { selector: ".calendar-day-number" })
      .closest("button");
    fireEvent.click(dayButton!);

    const repeatWeeksInput = screen.getByLabelText("Repeat for");

    fireEvent.change(repeatWeeksInput, { target: { value: "4" } });

    fireEvent.click(screen.getByRole("button", { name: /Add availability/i }));

    const selectedButtons = screen
      .getAllByRole("button")
      .filter((btn) => btn.classList.contains("calendar-day--available"));
    expect(selectedButtons.length).toBeGreaterThanOrEqual(4);
  });

  it("can add a weekly schedule for selected weekdays", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ success: true, availability_dates: [], events: [] }),
    });

    render(<Calendar showMessage={mockShowMessage} readOnly={false} />);
    await waitFor(() => expect(mockFetch).toHaveBeenCalledTimes(1));

    fireEvent.click(screen.getByRole("tab", { name: "Week" }));

    const selectedDay = 15;
    const selectedDate = new Date(
      new Date().getFullYear(),
      new Date().getMonth(),
      selectedDay,
    );
    const selectedWeekdayIndex =
      selectedDate.getDay() === 0 ? 6 : selectedDate.getDay() - 1;
    const weekdayLabels = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];
    const targetWeekdayIndexes = [0, 2, 4];

    const dayButton = screen
      .getByText(String(selectedDay), { selector: ".calendar-day-number" })
      .closest("button");
    fireEvent.click(dayButton!);

    if (!targetWeekdayIndexes.includes(selectedWeekdayIndex)) {
      fireEvent.click(
        screen.getByRole("button", {
          name: weekdayLabels[selectedWeekdayIndex],
        }),
      );
    }

    targetWeekdayIndexes.forEach((weekdayIndex) => {
      if (weekdayIndex !== selectedWeekdayIndex) {
        fireEvent.click(
          screen.getByRole("button", { name: weekdayLabels[weekdayIndex] }),
        );
      }
    });

    fireEvent.change(screen.getByLabelText("Repeat for"), {
      target: { value: "2" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: /Add weekly availability/i }),
    );

    const weekStart = new Date(selectedDate);
    weekStart.setDate(selectedDate.getDate() - selectedWeekdayIndex);
    const expectedSlots = [];

    for (let week = 0; week < 2; week += 1) {
      for (const weekdayIndex of targetWeekdayIndexes) {
        const expectedDate = new Date(weekStart);
        expectedDate.setDate(weekStart.getDate() + week * 7 + weekdayIndex);
        expectedSlots.push({
          date: formatTestDate(expectedDate),
          start_time: "18:00",
          end_time: "20:00",
        });
        if (expectedDate.getMonth() !== selectedDate.getMonth()) continue;

        const expectedDayButton = screen
          .getByText(String(expectedDate.getDate()), {
            selector: ".calendar-day-number",
          })
          .closest("button");
        expect(expectedDayButton).toHaveClass("calendar-day--available");
      }
    }

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ message: "Successfully saved!" }),
    });

    fireEvent.click(
      screen.getByRole("button", { name: /Save Availability/i }),
    );

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledWith(
        "/api/availability",
        expect.objectContaining({ method: "POST" }),
      );
    });

    const saveRequest = mockFetch.mock.calls.find(
      ([url]) => url === "/api/availability",
    );
    expect(saveRequest).toBeDefined();

    const saveBody = JSON.parse(saveRequest![1].body as string);
    expect(saveBody.slots).toEqual(expectedSlots);
    expect(saveBody.dates).toEqual(expectedSlots.map((slot) => slot.date));
  });
});
