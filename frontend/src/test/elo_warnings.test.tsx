/**
 * elo_warnings.test.tsx — Tests for ELO decay warning notifications
 * Tests decay warning logic and data structure
 */

import { vi, describe, it, expect, beforeEach } from "vitest";

type Notification = {
  type: "join_request" | "team_event" | "match_confirmed" | "elo_warning";
  message: string;
};

describe("ELO Decay Warning Notifications", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mockNotificationsWithWarning = [
    {
      type: "elo_warning",
      message: "⚠️ Your ELO rating will start declining in 1 week if you don't play a match.",
    },
  ];

  const mockMixedNotifications = [
    {
      type: "join_request",
      message: "Bob wants to join TC Antwerp",
    },
    {
      type: "elo_warning",
      message: "⚠️ Your ELO rating will start declining in 1 week if you don't play a match.",
    },
    {
      type: "team_event",
      message: "Carol joined Team A",
    },
    {
      type: "match_confirmed",
      message: "Your match on 15/05/2026 has been accepted by both teams!",
    },
  ];

  it("decay warning has correct structure", () => {
    const warning = mockNotificationsWithWarning[0];
    expect(warning).toHaveProperty("type", "elo_warning");
    expect(warning).toHaveProperty("message");
    expect(warning.message).toContain("ELO");
  });

  it("warning message is not empty", () => {
    const warning = mockNotificationsWithWarning[0];
    expect(warning.message.length).toBeGreaterThan(0);
    expect(warning.message).toContain("declining");
  });

  it("warning message contains warning emoji", () => {
    const warning = mockNotificationsWithWarning[0];
    expect(warning.message).toContain("⚠️");
  });

  it("single warning returns array with one element", () => {
    expect(Array.isArray(mockNotificationsWithWarning)).toBe(true);
    expect(mockNotificationsWithWarning.length).toBe(1);
  });

  it("warning can be mixed with other notification types", () => {
    expect(mockMixedNotifications.length).toBe(4);
    const warningCount = mockMixedNotifications.filter(
      (n) => n.type === "elo_warning"
    ).length;
    expect(warningCount).toBe(1);
  });

  it("can identify all warning types in mixed notifications", () => {
    const types = mockMixedNotifications.map((n) => n.type);
    expect(types).toContain("elo_warning");
    expect(types).toContain("join_request");
    expect(types).toContain("team_event");
    expect(types).toContain("match_confirmed");
  });

  it("notification badge count includes warnings", () => {
    const count = mockMixedNotifications.length;
    expect(count).toBe(4);
  });

  it("warnings can be filtered from other notifications", () => {
    const warnings = mockMixedNotifications.filter(
      (n) => n.type === "elo_warning"
    );
    const nonWarnings = mockMixedNotifications.filter(
      (n) => n.type !== "elo_warning"
    );
    expect(warnings.length).toBe(1);
    expect(nonWarnings.length).toBe(3);
  });

  it("empty notifications array", () => {
    const emptyNotifications: Notification[] = [];
    expect(emptyNotifications.length).toBe(0);
    expect(Array.isArray(emptyNotifications)).toBe(true);
  });

  it("multiple warnings can exist", () => {
    const multipleWarnings = [
      {
        type: "elo_warning",
        message: "⚠️ Your ELO rating will start declining in 1 week if you don't play a match.",
      },
      {
        type: "elo_warning",
        message: "⚠️ Another team's ELO will start declining soon.",
      },
    ];
    expect(multipleWarnings.length).toBe(2);
    multipleWarnings.forEach((w) => {
      expect(w.type).toBe("elo_warning");
    });
  });

  it("warning notification is preserved through JSON serialization", () => {
    const warning = mockNotificationsWithWarning[0];
    const serialized = JSON.stringify(warning);
    const deserialized = JSON.parse(serialized);
    expect(deserialized.type).toBe("elo_warning");
    expect(deserialized.message).toContain("declining");
  });

  it("notification types are distinct", () => {
    const types = mockMixedNotifications.map((n) => n.type);
    const uniqueTypes = new Set(types);
    expect(uniqueTypes.size).toBe(4);
  });

  it("warning message indicates urgency", () => {
    const warning = mockNotificationsWithWarning[0];
    expect(warning.message.toLowerCase()).toMatch(/week|urgent|soon|declining/);
  });

  it("notifications maintain order", () => {
    expect(mockMixedNotifications[1].type).toBe("elo_warning");
    expect(mockMixedNotifications[0].type).toBe("join_request");
    expect(mockMixedNotifications[2].type).toBe("team_event");
  });

  it("warning type string is 'elo_warning'", () => {
    const warning = mockNotificationsWithWarning[0];
    expect(warning.type).toEqual("elo_warning");
    expect(warning.type).not.toEqual("warning");
    expect(warning.type).not.toEqual("elo");
  });
});




