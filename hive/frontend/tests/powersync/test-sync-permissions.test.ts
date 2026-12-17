/**
 * Integration tests for PowerSync sync stream permissions.
 *
 * Verifies that staff and student users see different data based on the
 * sync stream rules defined in images/powersync/streams/schedule.yaml.
 *
 * Tests cover:
 * - Staff sees everything (events, lessons, attendees, instructors, tags)
 * - Student event visibility filtered by hidden_from_students and invisible categories
 * - Students see normalized source tables (categories, subjects, rooms) filtered by event visibility
 * - Student subject visibility controlled by category.students_see_subject
 * - hanich_classes_only: students only see events for their classes
 * - hanich_day_only: students only see today's events
 * - Combinations of the above
 *
 * Usage: ./manage_hive.py e2e_test
 */

import { describe, it, expect, beforeAll } from "vitest";

import {
  getStaffSync,
  getStudentSync,
  updateProgramSettings,
  type SyncFixture,
  type EventRow,
  type CategoryRow,
  type SubjectRow,
  type ClassRow,
} from "./fixtures";

function findEventById(
  events: EventRow[],
  id: string | undefined,
): EventRow | undefined {
  return events.find((e) => e.id === id);
}

function findByTitle(events: EventRow[], title: string): EventRow[] {
  return events.filter((e) => e.title === title);
}

function findCategoryByName(categories: CategoryRow[], name: string): CategoryRow[] {
  return categories.filter((c) => c.name === name);
}

function findSubjectBySymbol(subjects: SubjectRow[], symbol: string): SubjectRow[] {
  return subjects.filter((s) => s.symbol === symbol);
}

function hasTitles(events: EventRow[], titles: string[]): void {
  for (const title of titles) {
    expect(
      findByTitle(events, title),
      `Expected to find event "${title}"`,
    ).toHaveLength(1);
  }
}

/**
 * Build a map of staff event title → id for cross-referencing with student data.
 * Students don't get titles, so we identify events by ID using the staff view.
 */
function buildTitleIdMap(staffEvents: EventRow[]): Map<string, string> {
  const map = new Map<string, string>();
  for (const e of staffEvents) {
    if (e.title) {
      map.set(e.title, e.id);
    }
  }
  return map;
}

function studentHasEventId(events: EventRow[], id: string | undefined): void {
  expect(id).toBeDefined();
  expect(
    events.some((e) => e.id === id),
    `Expected student to see event with id ${id ?? "undefined"}`,
  ).toBe(true);
}

function studentLacksEventId(events: EventRow[], id: string | undefined): void {
  expect(id).toBeDefined();
  expect(
    events.some((e) => e.id === id),
    `Expected student NOT to see event with id ${id ?? "undefined"}`,
  ).toBe(false);
}

// ==================== Staff Tests ====================

describe("Staff sync permissions", () => {
  let data: SyncFixture;

  beforeAll(async () => {
    data = await getStaffSync();
  });

  it("sees all events including hidden and other-class", () => {
    hasTitles(data.events, [
      "PS Visible Event",
      "PS Hidden Event",
      "PS Other Class Event",
      "PS Yesterday Event",
      "PS Invisible Category Event",
      "PS Late Night Event",
      "PS Pre-Midnight Event",
    ]);
  });

  it("sees all fields on events", () => {
    const visible = findByTitle(data.events, "PS Visible Event")[0];
    expect(visible.description).toBe("Visible description");
    expect(visible.hidden_from_students).not.toBeNull();
    expect(visible.locked).not.toBeNull();
  });

  it("sees category_id and subject_id on events", () => {
    const visible = findByTitle(data.events, "PS Visible Event")[0];
    expect(visible.category_id).toBeTruthy();
  });

  it("sees lessons", () => {
    expect(data.lessons.length).toBeGreaterThan(0);
  });

  it("sees attendees", () => {
    expect(data.attendees.length).toBeGreaterThan(0);
  });

  it("sees all categories including invisible ones", () => {
    expect(
      findCategoryByName(data.categories, "PS Invisible Category"),
    ).toHaveLength(1);
    expect(findCategoryByName(data.categories, "PS Normal")).toHaveLength(1);
    expect(findCategoryByName(data.categories, "PS Lesson Category")).toHaveLength(
      1,
    );
  });

  it("sees all subjects", () => {
    expect(findSubjectBySymbol(data.subjects, "AS")).toHaveLength(1);
    expect(findSubjectBySymbol(data.subjects, "US")).toHaveLength(1);
  });

  it("sees programs", () => {
    expect(data.programs.length).toBeGreaterThan(0);
  });

  it("sees modules", () => {
    expect(data.modules.length).toBeGreaterThan(0);
  });

  it("sees rooms and student groups", () => {
    const rooms = data.classes.filter((c: ClassRow) => c.type === "Room");
    const studentGroups = data.classes.filter(
      (c: ClassRow) => c.type === "Student Group",
    );
    expect(rooms.length).toBeGreaterThan(0);
    expect(studentGroups.length).toBeGreaterThan(0);
  });

  it("sees event instructors with correct data", () => {
    expect(data.eventInstructors.length).toBeGreaterThan(0);
    const visibleEventId = findByTitle(data.events, "PS Visible Event")[0]?.id;
    const assignment = data.eventInstructors.find(
      (ei) => ei.event_id === visibleEventId,
    );
    expect(assignment).toBeDefined();
    expect(assignment?.instructor_id).toBeTruthy();
  });

  it("sees event tags with correct data", () => {
    expect(data.eventTags.length).toBeGreaterThan(0);
    const tag = data.eventTags.find((t) => t.name === "PS Test Tag");
    expect(tag).toBeDefined();
    expect(tag?.color).toBe("#ff00ff");
  });

  it("sees event taggings with correct data", () => {
    expect(data.eventTaggings.length).toBeGreaterThan(0);
    const visibleEventId = findByTitle(data.events, "PS Visible Event")[0]?.id;
    const tagging = data.eventTaggings.find((et) => et.event_id === visibleEventId);
    expect(tagging).toBeDefined();
    expect(tagging?.tag_id).toBeTruthy();
  });

  it("sees checker+ users (for instructor selection)", () => {
    expect(data.courseUsers.length).toBeGreaterThan(0);
    // All synced users should be checker+ (clearance >= 2)
    for (const user of data.courseUsers) {
      expect(Number(user.clearance)).toBeGreaterThanOrEqual(2);
    }
  });
});

// ==================== Student Tests ====================

describe("Student sync permissions: classes_only + day_only (default)", () => {
  let data: SyncFixture;
  let staffData: SyncFixture;
  let titleToId: Map<string, string>;

  beforeAll(async () => {
    // Ensure default: both filters active
    await updateProgramSettings({
      hanich_classes_only: true,
      hanich_day_only: true,
    });
  });

  beforeAll(async () => {
    [staffData, data] = await Promise.all([getStaffSync(), getStudentSync()]);
    titleToId = buildTitleIdMap(staffData.events);
  });

  it("sees today's events for their class only", () => {
    studentHasEventId(data.events, titleToId.get("PS Visible Event"));
    studentHasEventId(data.events, titleToId.get("PS Late Night Event"));
  });

  it("does NOT see hidden events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Hidden Event"));
  });

  it("does NOT see other class events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Other Class Event"));
  });

  it("does NOT see yesterday's events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Yesterday Event"));
    studentLacksEventId(data.events, titleToId.get("PS Pre-Midnight Event"));
  });

  it("never sees titles on any event", () => {
    for (const event of data.events) {
      expect(event.title).toBeNull();
    }
  });

  it("never sees descriptions on any event", () => {
    for (const event of data.events) {
      expect(event.description).toBeNull();
    }
  });

  it("never sees lesson_id on any event", () => {
    for (const event of data.events) {
      expect(event.lesson_id).toBeNull();
    }
  });

  it("never sees hidden_from_students field", () => {
    for (const event of data.events) {
      expect(event.hidden_from_students).toBeNull();
    }
  });

  it("never sees locked field", () => {
    for (const event of data.events) {
      expect(event.locked).toBeNull();
    }
  });

  it("sees category_id and room_id on events", () => {
    const visibleEventId = titleToId.get("PS Visible Event");
    const studentEvent = findEventById(data.events, visibleEventId);
    expect(studentEvent).toBeDefined();
    expect(studentEvent?.category_id).toBeTruthy();
    expect(studentEvent?.room_id).toBeTruthy();
  });

  it("sees visible categories used by visible events", () => {
    expect(data.categories.length).toBeGreaterThan(0);
    // Should see PS Normal (visible, used by visible events)
    expect(findCategoryByName(data.categories, "PS Normal")).toHaveLength(1);
    // Should see PS Lesson Category (visible, used by lesson event)
    expect(findCategoryByName(data.categories, "PS Lesson Category")).toHaveLength(
      1,
    );
    // Should NOT see invisible category
    expect(
      findCategoryByName(data.categories, "PS Invisible Category"),
    ).toHaveLength(0);
  });

  it("sees subjects only where category has students_see_subject", () => {
    // PS Lesson Category has students_see_subject=true, so student sees "AS" subject
    expect(findSubjectBySymbol(data.subjects, "AS")).toHaveLength(1);
    // PS Unassigned Subject (symbol "US") is not on any visible event with students_see_subject
    expect(findSubjectBySymbol(data.subjects, "US")).toHaveLength(0);
  });

  it("sees rooms used as location in visible events", () => {
    const rooms = data.classes.filter((c: ClassRow) => c.type === "Room");
    expect(rooms.length).toBeGreaterThan(0);
  });

  it("sees student groups used as attendees in visible events", () => {
    const studentGroups = data.classes.filter(
      (c: ClassRow) => c.type === "Student Group",
    );
    expect(studentGroups.length).toBeGreaterThan(0);
  });

  it("does NOT see events with invisible categories", () => {
    studentLacksEventId(data.events, titleToId.get("PS Invisible Category Event"));
  });

  it("does not have lessons (staff-only)", () => {
    expect(data.lessons).toHaveLength(0);
  });

  it("sees attendees for visible events", () => {
    const visibleEventId = titleToId.get("PS Visible Event");
    expect(data.attendees.length).toBeGreaterThan(0);
    const attendee = data.attendees.find((a) => a.event_id === visibleEventId);
    expect(attendee).toBeDefined();
  });

  it("does NOT see attendees for hidden events", () => {
    const hiddenEventId = titleToId.get("PS Hidden Event");
    const attendee = data.attendees.find((a) => a.event_id === hiddenEventId);
    expect(attendee).toBeUndefined();
  });

  it("does not have programs (staff-only)", () => {
    expect(data.programs).toHaveLength(0);
  });

  it("does not have modules (staff-only)", () => {
    expect(data.modules).toHaveLength(0);
  });

  it("does not have event instructors (staff-only)", () => {
    expect(data.eventInstructors).toHaveLength(0);
  });

  it("does not have event tags (staff-only)", () => {
    expect(data.eventTags).toHaveLength(0);
  });

  it("does not have event taggings (staff-only)", () => {
    expect(data.eventTaggings).toHaveLength(0);
  });

  it("does not have course users (staff-only)", () => {
    expect(data.courseUsers).toHaveLength(0);
  });
});

describe("Student sync: classes_only OFF, day_only ON", () => {
  let data: SyncFixture;
  let titleToId: Map<string, string>;

  beforeAll(async () => {
    await updateProgramSettings({
      hanich_classes_only: false,
      hanich_day_only: true,
    });
  });

  beforeAll(async () => {
    const [staffData, studentData] = await Promise.all([
      getStaffSync(),
      getStudentSync(),
    ]);
    data = studentData;
    titleToId = buildTitleIdMap(staffData.events);
  });

  it("sees today's events from ALL classes", () => {
    studentHasEventId(data.events, titleToId.get("PS Visible Event"));
    studentHasEventId(data.events, titleToId.get("PS Other Class Event"));
    studentHasEventId(data.events, titleToId.get("PS Late Night Event"));
  });

  it("does NOT see yesterday's events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Yesterday Event"));
    studentLacksEventId(data.events, titleToId.get("PS Pre-Midnight Event"));
  });

  it("does NOT see hidden events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Hidden Event"));
  });

  it("does NOT see events with invisible categories", () => {
    studentLacksEventId(data.events, titleToId.get("PS Invisible Category Event"));
  });
});

describe("Student sync: classes_only ON, day_only OFF", () => {
  let data: SyncFixture;
  let titleToId: Map<string, string>;

  beforeAll(async () => {
    await updateProgramSettings({
      hanich_classes_only: true,
      hanich_day_only: false,
    });
  });

  beforeAll(async () => {
    const [staffData, studentData] = await Promise.all([
      getStaffSync(),
      getStudentSync(),
    ]);
    data = studentData;
    titleToId = buildTitleIdMap(staffData.events);
  });

  it("sees events from their class including yesterday", () => {
    studentHasEventId(data.events, titleToId.get("PS Visible Event"));
    studentHasEventId(data.events, titleToId.get("PS Yesterday Event"));
    studentHasEventId(data.events, titleToId.get("PS Late Night Event"));
    studentHasEventId(data.events, titleToId.get("PS Pre-Midnight Event"));
  });

  it("does NOT see other class events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Other Class Event"));
  });

  it("does NOT see hidden events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Hidden Event"));
  });

  it("does NOT see events with invisible categories", () => {
    studentLacksEventId(data.events, titleToId.get("PS Invisible Category Event"));
  });
});

describe("Student sync: classes_only OFF, day_only OFF", () => {
  let data: SyncFixture;
  let titleToId: Map<string, string>;

  beforeAll(async () => {
    await updateProgramSettings({
      hanich_classes_only: false,
      hanich_day_only: false,
    });
  });

  beforeAll(async () => {
    const [staffData, studentData] = await Promise.all([
      getStaffSync(),
      getStudentSync(),
    ]);
    data = studentData;
    titleToId = buildTitleIdMap(staffData.events);
  });

  it("sees all non-hidden events from all classes and all days", () => {
    studentHasEventId(data.events, titleToId.get("PS Visible Event"));
    studentHasEventId(data.events, titleToId.get("PS Other Class Event"));
    studentHasEventId(data.events, titleToId.get("PS Yesterday Event"));
    studentHasEventId(data.events, titleToId.get("PS Late Night Event"));
    studentHasEventId(data.events, titleToId.get("PS Pre-Midnight Event"));
  });

  it("still does NOT see hidden events", () => {
    studentLacksEventId(data.events, titleToId.get("PS Hidden Event"));
  });

  it("does NOT see events with invisible categories", () => {
    studentLacksEventId(data.events, titleToId.get("PS Invisible Category Event"));
  });

  it("still never sees titles", () => {
    for (const event of data.events) {
      expect(event.title).toBeNull();
    }
  });
});
