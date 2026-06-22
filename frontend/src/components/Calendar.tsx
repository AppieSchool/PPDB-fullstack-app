import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import "../styles/Calendar.css";

interface CalendarProps {
  showMessage: (text: string, type: "error" | "success") => void;
  readOnly?: boolean;
}

type CalendarEvent = {
  id: string;
  type: "match" | "friendly_match";
  date: string;
  datetime: string | null;
  title: string;
  status: string;
  duration_minutes?: number | null;
};

type AvailabilitySlot = {
  id?: number;
  date: string;
  start_time: string;
  end_time: string;
};

type AvailabilityMode = "day" | "week";

type CalendarResponse = {
  success: boolean;
  availability_dates?: string[];
  availability_slots?: AvailabilitySlot[];
  calendar_feed_url?: string | null;
  events?: CalendarEvent[];
};

const MIN_REPEAT_WEEKS = 1;
const MAX_REPEAT_WEEKS = 52;

/**
 * Props for the Calendar component.
 *
 * @typedef {Object} CalendarProps
 * @property {(text: string, type: "error" | "success") => void} showMessage - Callback to display feedback messages.
 * @property {boolean} [readOnly=false] - If true, the calendar is in view-only mode.
 */

/**
 * A comprehensive calendar component for managing availability, viewing matches, and syncing via iCal.
 *
 * @param {CalendarProps} props - The component props.
 * @returns {JSX.Element} The rendered Calendar component.
 */
const toLocalDate = (dateStr: string) => new Date(`${dateStr}T00:00:00`);

const formatDateString = (date: Date) =>
  `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;

const formatDateLabel = (dateStr: string) =>
  toLocalDate(dateStr).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });

const formatShortDateLabel = (dateStr: string) =>
  toLocalDate(dateStr).toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });

const getWeekdayIndex = (dateStr: string) => {
  const jsDay = toLocalDate(dateStr).getDay();
  return jsDay === 0 ? 6 : jsDay - 1;
};

const getWeekStartDate = (dateStr: string) => {
  const date = toLocalDate(dateStr);
  const weekStart = new Date(date);
  weekStart.setDate(date.getDate() - getWeekdayIndex(dateStr));
  return weekStart;
};

const getWeekDates = (dateStr: string) => {
  const weekStart = getWeekStartDate(dateStr);
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(weekStart);
    date.setDate(weekStart.getDate() + index);
    return formatDateString(date);
  });
};

const formatWeekRange = (dateStr: string) => {
  const weekDates = getWeekDates(dateStr);
  const start = toLocalDate(weekDates[0]).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
  });
  const end = toLocalDate(weekDates[6]).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  return `${start} - ${end}`;
};

const formatEventTime = (event: CalendarEvent) => {
  if (!event.datetime) return "Time not set";

  const start = new Date(event.datetime);
  if (Number.isNaN(start.getTime())) return "Time not set";

  const startTime = start.toLocaleTimeString("nl-BE", {
    hour: "2-digit",
    minute: "2-digit",
  });

  if (!event.duration_minutes) return startTime;

  const end = new Date(start.getTime() + event.duration_minutes * 60_000);
  return `${startTime} - ${end.toLocaleTimeString("nl-BE", {
    hour: "2-digit",
    minute: "2-digit",
  })}`;
};

const getEventDestination = (event: CalendarEvent) =>
  event.type === "friendly_match" ? "/friendly-matches?view=matches" : "/matches";

const getEventTypeLabel = (event: CalendarEvent) =>
  event.type === "friendly_match" ? "Friendly" : "Match";

export default function Calendar({
  showMessage,
  readOnly = false,
}: CalendarProps) {
  const navigate = useNavigate();
  const [currentDate, setCurrentDate] = useState(new Date());
  const [legacyAvailableDates, setLegacyAvailableDates] = useState<string[]>([]);
  const [availableSlots, setAvailableSlots] = useState<AvailabilitySlot[]>([]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [availabilityMode, setAvailabilityMode] = useState<AvailabilityMode>("day");
  const [selectedWeekDays, setSelectedWeekDays] = useState<number[]>([]);
  const [slotStartTime, setSlotStartTime] = useState("18:00");
  const [slotEndTime, setSlotEndTime] = useState("20:00");
  const [repeatWeeks, setRepeatWeeks] = useState(1);
  const [calendarFeedUrl, setCalendarFeedUrl] = useState<string | null>(null);

  useEffect(() => {
    const loadCalendar = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) return;

        const response = await fetch("/api/calendar", {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.ok) {
          const data = (await response.json()) as CalendarResponse;
          setLegacyAvailableDates(data.availability_dates ?? []);
          setAvailableSlots(data.availability_slots ?? []);
          setCalendarFeedUrl(data.calendar_feed_url ?? null);
          setEvents(data.events ?? []);
        }
      } catch (error) {
        console.error("Error while retrieving calendar:", error);
      }
    };

    void loadCalendar();
  }, []);

  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();

  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const firstDayOfMonth = new Date(year, month, 1).getDay();

  const startOffset = firstDayOfMonth === 0 ? 6 : firstDayOfMonth - 1;

  const monthNames = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
  ];

  const weekDays = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];

  const eventsByDate = useMemo(() => {
    return events.reduce<Record<string, CalendarEvent[]>>((acc, event) => {
      if (!acc[event.date]) acc[event.date] = [];
      acc[event.date].push(event);
      return acc;
    }, {});
  }, [events]);

  const slotsByDate = useMemo(() => {
    return availableSlots.reduce<Record<string, AvailabilitySlot[]>>((acc, slot) => {
      if (!acc[slot.date]) acc[slot.date] = [];
      acc[slot.date].push(slot);
      return acc;
    }, {});
  }, [availableSlots]);

  const availableDates = useMemo(() => {
    const dates = new Set(legacyAvailableDates);
    for (const slot of availableSlots) dates.add(slot.date);
    return Array.from(dates);
  }, [legacyAvailableDates, availableSlots]);

  const selectedDateEvents = selectedDate ? eventsByDate[selectedDate] ?? [] : [];
  const selectedDateSlots = selectedDate ? slotsByDate[selectedDate] ?? [] : [];
  const selectedWeekDates = selectedDate ? getWeekDates(selectedDate) : [];
  const selectedWeekDateSet = new Set(selectedWeekDates);
  const selectedWeekEvents = selectedWeekDates
    .flatMap((date) => eventsByDate[date] ?? [])
    .sort((a, b) => `${a.date} ${a.datetime ?? ""}`.localeCompare(`${b.date} ${b.datetime ?? ""}`));
  const selectedWeekSlots = selectedWeekDates
    .flatMap((date) => slotsByDate[date] ?? [])
    .sort((a, b) => `${a.date} ${a.start_time}`.localeCompare(`${b.date} ${b.start_time}`));
  const selectedDateHasLegacyAvailability = selectedDate
    ? legacyAvailableDates.includes(selectedDate)
    : false;
  const selectedDateAvailabilityText =
    selectedDateSlots.length > 0
      ? `${selectedDateSlots.length} availability ${
          selectedDateSlots.length === 1 ? "slot" : "slots"
        }`
      : selectedDateHasLegacyAvailability
        ? "Available"
        : "No availability added";
  const selectedWeekAvailabilityDays = selectedWeekDates.filter((date) =>
    availableDates.includes(date),
  ).length;
  const selectedWeekAvailabilityText =
    selectedWeekSlots.length > 0
      ? `${selectedWeekSlots.length} availability ${
          selectedWeekSlots.length === 1 ? "slot" : "slots"
        }`
      : selectedWeekAvailabilityDays > 0
        ? `${selectedWeekAvailabilityDays} ${
            selectedWeekAvailabilityDays === 1 ? "day" : "days"
          } with availability`
        : "No availability added";
  const selectedPanelEvents =
    availabilityMode === "week" ? selectedWeekEvents : selectedDateEvents;
  const selectedPanelSlots =
    availabilityMode === "week" ? selectedWeekSlots : selectedDateSlots;
  const selectedPanelAvailabilityText =
    availabilityMode === "week"
      ? selectedWeekAvailabilityText
      : selectedDateAvailabilityText;
  const canAddAvailability =
    Boolean(selectedDate) &&
    !readOnly &&
    Boolean(slotStartTime) &&
    Boolean(slotEndTime) &&
    slotEndTime > slotStartTime;
  const canAddWeeklyAvailability =
    canAddAvailability && availabilityMode === "week" && selectedWeekDays.length > 0;

  const handleModeChange = (mode: AvailabilityMode) => {
    setAvailabilityMode(mode);
    if (mode === "week" && selectedDate && selectedWeekDays.length === 0) {
      setSelectedWeekDays([getWeekdayIndex(selectedDate)]);
    }
  };

  const handleDateClick = (day: number) => {
    const dateStr = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    if (availabilityMode === "week") {
      const currentWeekStart = selectedDate
        ? formatDateString(getWeekStartDate(selectedDate))
        : null;
      const nextWeekStart = formatDateString(getWeekStartDate(dateStr));
      setSelectedWeekDays((prev) =>
        currentWeekStart === nextWeekStart && prev.length > 0
          ? prev
          : [getWeekdayIndex(dateStr)],
      );
    }
    setSelectedDate(dateStr);
  };

  const toggleSelectedWeekDay = (dayIndex: number) => {
    setSelectedWeekDays((prev) =>
      prev.includes(dayIndex)
        ? prev.filter((index) => index !== dayIndex)
        : [...prev, dayIndex].sort((a, b) => a - b),
    );
  };

  const handleRepeatWeeksChange = (value: string) => {
    const parsedValue = Number(value);
    const nextRepeatWeeks = Number.isFinite(parsedValue)
      ? Math.floor(parsedValue)
      : MIN_REPEAT_WEEKS;

    setRepeatWeeks(
      Math.min(Math.max(nextRepeatWeeks, MIN_REPEAT_WEEKS), MAX_REPEAT_WEEKS),
    );
  };

  function mergeAvailabilitySlots(slotsToAdd: AvailabilitySlot[]) {
    setAvailableSlots((prev) => {
      const existing = new Set(prev.map((slot) => `${slot.date}|${slot.start_time}|${slot.end_time}`));
      const merged = [...prev];
      for (const slot of slotsToAdd) {
        const key = `${slot.date}|${slot.start_time}|${slot.end_time}`;
        if (!existing.has(key)) {
          existing.add(key);
          merged.push(slot);
        }
      }
      return merged.sort((a, b) => `${a.date} ${a.start_time}`.localeCompare(`${b.date} ${b.start_time}`));
    });
  }

  function addAvailabilitySlot(startTime = slotStartTime, endTime = slotEndTime) {
    if (!selectedDate || readOnly) return;
    if (!startTime || !endTime || endTime <= startTime) {
      showMessage("Choose a valid start and end time.", "error");
      return;
    }

    const slotsToAdd: AvailabilitySlot[] = [];
    const baseDate = new Date(`${selectedDate}T00:00:00`);
    const weeksToRepeat = Math.min(
      Math.max(Math.floor(repeatWeeks), MIN_REPEAT_WEEKS),
      MAX_REPEAT_WEEKS,
    );

    for (let week = 0; week < weeksToRepeat; week += 1) {
      const date = new Date(baseDate);
      date.setDate(baseDate.getDate() + week * 7);
      const dateStr = formatDateString(date);
      slotsToAdd.push({ date: dateStr, start_time: startTime, end_time: endTime });
    }

    mergeAvailabilitySlots(slotsToAdd);
  }

  function addWeeklyAvailability() {
    if (!selectedDate || readOnly) return;
    if (!slotStartTime || !slotEndTime || slotEndTime <= slotStartTime) {
      showMessage("Choose a valid start and end time.", "error");
      return;
    }
    if (selectedWeekDays.length === 0) {
      showMessage("Choose at least one day in the week.", "error");
      return;
    }

    const slotsToAdd: AvailabilitySlot[] = [];
    const weekStart = getWeekStartDate(selectedDate);
    const weeksToRepeat = Math.min(
      Math.max(Math.floor(repeatWeeks), MIN_REPEAT_WEEKS),
      MAX_REPEAT_WEEKS,
    );

    for (let week = 0; week < weeksToRepeat; week += 1) {
      for (const dayIndex of selectedWeekDays) {
        const date = new Date(weekStart);
        date.setDate(weekStart.getDate() + week * 7 + dayIndex);
        slotsToAdd.push({
          date: formatDateString(date),
          start_time: slotStartTime,
          end_time: slotEndTime,
        });
      }
    }

    mergeAvailabilitySlots(slotsToAdd);
  }

  const removeAvailabilitySlot = (slotToRemove: AvailabilitySlot) => {
    setAvailableSlots((prev) =>
      prev.filter(
        (slot) =>
          !(
            slot.date === slotToRemove.date &&
            slot.start_time === slotToRemove.start_time &&
            slot.end_time === slotToRemove.end_time
          ),
      ),
    );
  };

  const nextMonth = () => setCurrentDate(new Date(year, month + 1, 1));
  const prevMonth = () => setCurrentDate(new Date(year, month - 1, 1));

  const saveAvailability = async () => {
    try {
      const token = localStorage.getItem("token");

      const response = await fetch("/api/availability", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ dates: availableDates, slots: availableSlots }),
      });

      const data = await response.json();

      if (response.ok) {
        showMessage("🎉 " + data.message, "success");
      } else {
        showMessage("Error: " + data.error, "error");
      }
    } catch (error) {
      console.error("Error while saving:", error);
      showMessage(
        "Something went wrong while trying to connect to the server.",
        "error",
      );
    }
  };

  const copyIcsLink = async () => {
    if (!calendarFeedUrl) {
      showMessage("Calendar link is not ready yet.", "error");
      return;
    }

    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(calendarFeedUrl);
      } else {
        const textArea = document.createElement("textarea");
        textArea.value = calendarFeedUrl;
        textArea.setAttribute("readonly", "true");
        textArea.style.position = "fixed";
        textArea.style.left = "-9999px";
        textArea.style.top = "0";
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        const copied = document.execCommand("copy");
        textArea.remove();
        if (!copied) throw new Error("Copy command failed");
      }
      showMessage("iCal link copied.", "success");
    } catch (error) {
      console.error("Error while copying calendar link:", error);
      showMessage("Could not copy automatically. Open the link and copy it from the address bar.", "error");
    }
  };

  return (
    <div className="calendar-container">
      <div className="calendar-header">
        <button onClick={prevMonth} className="calendar-nav-btn">
          &larr;
        </button>
        <h2>
          {monthNames[month]}{" "}
          <span style={{ color: "var(--text-muted)" }}>{year}</span>
        </h2>
        <button onClick={nextMonth} className="calendar-nav-btn">
          &rarr;
        </button>
      </div>

      <div className="calendar-grid">
        {weekDays.map((day) => (
          <div key={day} className="calendar-day-header">
            {day}
          </div>
        ))}

        {Array.from({ length: startOffset }).map((_, i) => (
          <div key={`empty-${i}`} />
        ))}

        {Array.from({ length: daysInMonth }).map((_, i) => {
          const day = i + 1;
          const dateStr = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
          const hasAvailability = availableDates.includes(dateStr);
          const dayEvents = eventsByDate[dateStr] ?? [];
          const hasMatch = dayEvents.some((event) => event.type === "match");
          const hasFriendly = dayEvents.some((event) => event.type === "friendly_match");
          const isFocused = selectedDate === dateStr;
          const isInFocusedWeek =
            availabilityMode === "week" && selectedWeekDateSet.has(dateStr);

          return (
            <button
              key={day}
              onClick={() => handleDateClick(day)}
              className={`calendar-day ${hasAvailability ? "calendar-day--available" : ""} ${readOnly ? "readonly" : ""} ${isInFocusedWeek ? "calendar-day--week-focused" : ""} ${isFocused ? "calendar-day--focused" : ""}`}
              style={readOnly ? { cursor: "default" } : {}}
            >
              <span className="calendar-day-number">{day}</span>
              <span className="calendar-day-markers" aria-hidden="true">
                {hasAvailability && <span className="calendar-marker calendar-marker--availability" />}
                {hasMatch && <span className="calendar-marker calendar-marker--match" />}
                {hasFriendly && <span className="calendar-marker calendar-marker--friendly" />}
              </span>
            </button>
          );
        })}
      </div>

      <div className="calendar-legend">
        <span className="calendar-legend-item">
          <span className="calendar-marker calendar-marker--availability" />
          Availability
        </span>
        <span className="calendar-legend-item">
          <span className="calendar-marker calendar-marker--match" />
          Match
        </span>
        <span className="calendar-legend-item">
          <span className="calendar-marker calendar-marker--friendly" />
          Friendly
        </span>
      </div>

      {!readOnly && (
        <div className="calendar-mode-switch" role="tablist" aria-label="Availability mode">
          <button
            type="button"
            className={availabilityMode === "day" ? "active" : ""}
            onClick={() => handleModeChange("day")}
            role="tab"
            aria-selected={availabilityMode === "day"}
          >
            Day
          </button>
          <button
            type="button"
            className={availabilityMode === "week" ? "active" : ""}
            onClick={() => handleModeChange("week")}
            role="tab"
            aria-selected={availabilityMode === "week"}
          >
            Week
          </button>
        </div>
      )}

      {selectedDate && (
        <div className="calendar-day-panel">
          <div className="calendar-day-panel-header">
            <strong>
              {availabilityMode === "week"
                ? `Week of ${formatWeekRange(selectedDate)}`
                : formatDateLabel(selectedDate)}
            </strong>
            <span>{selectedPanelAvailabilityText}</span>
          </div>

          {!readOnly && (
            <div className="calendar-slot-editor">
              {availabilityMode === "week" && (
                <>
                  <h3>Which days are you free?</h3>
                  <div className="calendar-weekday-toggle-group">
                    {weekDays.map((day, index) => (
                      <button
                        key={day}
                        type="button"
                        className={`calendar-weekday-toggle ${selectedWeekDays.includes(index) ? "active" : ""}`}
                        onClick={() => toggleSelectedWeekDay(index)}
                        aria-pressed={selectedWeekDays.includes(index)}
                      >
                        {day}
                      </button>
                    ))}
                  </div>
                </>
              )}
              <h3>When are you free?</h3>
              <div className="calendar-time-row">
                <label>
                  Start
                  <input type="time" value={slotStartTime} onChange={(event) => setSlotStartTime(event.target.value)} />
                </label>
                <label>
                  End
                  <input type="time" value={slotEndTime} onChange={(event) => setSlotEndTime(event.target.value)} />
                </label>
              </div>
              <div className="calendar-repeat-row">
                <label htmlFor="calendar-repeat-weeks">
                  Repeat for
                </label>
                <div className="calendar-repeat-control">
                  <input
                    id="calendar-repeat-weeks"
                    type="number"
                    min={MIN_REPEAT_WEEKS}
                    max={MAX_REPEAT_WEEKS}
                    value={repeatWeeks}
                    onChange={(event) => handleRepeatWeeksChange(event.target.value)}
                  />
                  <span>{repeatWeeks === 1 ? "week" : "weeks"}</span>
                </div>
              </div>
              <button
                type="button"
                className="calendar-slot-add"
                onClick={() =>
                  availabilityMode === "week"
                    ? addWeeklyAvailability()
                    : addAvailabilitySlot()
                }
                disabled={
                  availabilityMode === "week"
                    ? !canAddWeeklyAvailability
                    : !canAddAvailability
                }
              >
                {availabilityMode === "week"
                  ? "Add weekly availability"
                  : "Add availability"}
              </button>
            </div>
          )}

          {selectedPanelSlots.length > 0 && (
            <div className="calendar-panel-section">
              <div className="calendar-section-title">
                {availabilityMode === "week" ? "Available this week" : "Available times"}
              </div>
              <div className="calendar-slot-list">
                {selectedPanelSlots.map((slot) => (
                  <div key={`${slot.date}-${slot.start_time}-${slot.end_time}`} className="calendar-slot-pill">
                    <span>
                      {availabilityMode === "week"
                        ? `${formatShortDateLabel(slot.date)} · `
                        : ""}
                      {slot.start_time} - {slot.end_time}
                    </span>
                    {!readOnly && (
                      <button type="button" onClick={() => removeAvailabilitySlot(slot)} aria-label={`Remove ${slot.start_time} to ${slot.end_time}`}>
                        x
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="calendar-panel-section">
            <div className="calendar-section-title">
              {availabilityMode === "week" ? "Matches this week" : "Matches on this day"}
            </div>
            {selectedPanelEvents.length === 0 ? (
              <p className="calendar-day-empty">
                {availabilityMode === "week"
                  ? "No matches this week."
                  : "No matches on this day."}
              </p>
            ) : (
              <div className="calendar-day-events">
                {selectedPanelEvents.map((event) => (
                  <div
                    key={event.id}
                    className={`calendar-day-event calendar-day-event--${event.type === "friendly_match" ? "friendly" : "match"}`}
                  >
                    <div className="calendar-day-event-main">
                      <span
                        className={`calendar-marker ${
                          event.type === "friendly_match"
                            ? "calendar-marker--friendly"
                            : "calendar-marker--match"
                        }`}
                        aria-hidden="true"
                      />
                      <div className="calendar-day-event-copy">
                        <div className="calendar-day-event-title-row">
                          <span className="calendar-day-event-kind">{getEventTypeLabel(event)}</span>
                          <span>{event.title}</span>
                        </div>
                        <div className="calendar-day-event-time">
                          {availabilityMode === "week"
                            ? `${formatShortDateLabel(event.date)} · `
                            : ""}
                          {formatEventTime(event)}
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      className="calendar-event-link"
                      onClick={() => navigate(getEventDestination(event))}
                    >
                      Open
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {readOnly ? (
        <button
          onClick={() => navigate("/availability")}
          className="btn-submit"
          style={{ marginTop: "1.5rem" }}
        >
          Set your availability
        </button>
      ) : (
        <button
          onClick={saveAvailability}
          className="btn-submit"
          style={{ marginTop: "1.5rem" }}
        >
          Save Availability
        </button>
      )}

      <div className="calendar-ics-actions">
        <button type="button" className="btn-secondary" onClick={copyIcsLink} disabled={!calendarFeedUrl}>
          Copy iCal link
        </button>
        {calendarFeedUrl && (
          <a className="calendar-feed-link" href={calendarFeedUrl}>
            Open link
          </a>
        )}
      </div>
    </div>
  );
}
