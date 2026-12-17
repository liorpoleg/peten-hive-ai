/**
 * Test data fixtures for PowerSync permission tests.
 *
 * Syncs as staff and student users and queries tables via drizzle.
 */

import { asc } from "drizzle-orm";

import {
  course_module,
  course_program,
  course_subject,
  management_class,
  management_courseuser,
  schedule_event,
  schedule_eventattendee,
  schedule_eventcategory,
  schedule_eventinstructor,
  schedule_eventtag,
  schedule_eventtagging,
  schedule_lesson,
} from "src/powersync/schema";

import { withSyncedDb, type DrizzleDb } from "./setup";

import type { InferSelectModel } from "drizzle-orm";

// ==================== Types ====================

export type EventRow = InferSelectModel<typeof schedule_event>;
export type LessonRow = InferSelectModel<typeof schedule_lesson>;
export type AttendeeRow = InferSelectModel<typeof schedule_eventattendee>;
export type CategoryRow = InferSelectModel<typeof schedule_eventcategory>;
export type SubjectRow = InferSelectModel<typeof course_subject>;
export type ProgramRow = InferSelectModel<typeof course_program>;
export type ModuleRow = InferSelectModel<typeof course_module>;
export type EventInstructorRow = InferSelectModel<typeof schedule_eventinstructor>;
export type EventTagRow = InferSelectModel<typeof schedule_eventtag>;
export type EventTaggingRow = InferSelectModel<typeof schedule_eventtagging>;
export type CourseUserRow = InferSelectModel<typeof management_courseuser>;
export type ClassRow = InferSelectModel<typeof management_class>;

export interface SyncFixture {
  events: EventRow[];
  lessons: LessonRow[];
  attendees: AttendeeRow[];
  categories: CategoryRow[];
  subjects: SubjectRow[];
  programs: ProgramRow[];
  modules: ModuleRow[];
  eventInstructors: EventInstructorRow[];
  eventTags: EventTagRow[];
  eventTaggings: EventTaggingRow[];
  courseUsers: CourseUserRow[];
  classes: ClassRow[];
}

// ==================== Queries ====================

async function queryAll(db: DrizzleDb): Promise<SyncFixture> {
  const events = await db
    .select()
    .from(schedule_event)
    .orderBy(asc(schedule_event.start), asc(schedule_event.id));
  const lessons = await db.select().from(schedule_lesson);
  const attendees = await db.select().from(schedule_eventattendee);
  const categories = await db.select().from(schedule_eventcategory);
  const subjects = await db.select().from(course_subject);
  const programs = await db.select().from(course_program);
  const modules = await db.select().from(course_module);
  const eventInstructors = await db.select().from(schedule_eventinstructor);
  const eventTags = await db.select().from(schedule_eventtag);
  const eventTaggings = await db.select().from(schedule_eventtagging);
  const courseUsers = await db.select().from(management_courseuser);
  const classes = await db.select().from(management_class);

  return {
    events,
    lessons,
    attendees,
    categories,
    subjects,
    programs,
    modules,
    eventInstructors,
    eventTags,
    eventTaggings,
    courseUsers,
    classes,
  };
}

// ==================== Fixtures ====================

const STAFF = { username: "ps_staff", password: "123" };
const STUDENT = { username: "ps_student", password: "123" };
const ADMIN = { username: "ps_admin", password: "123" };

export async function getStaffSync(): Promise<SyncFixture> {
  return withSyncedDb(STAFF.username, STAFF.password, queryAll);
}

export async function getStudentSync(): Promise<SyncFixture> {
  return withSyncedDb(STUDENT.username, STUDENT.password, queryAll);
}

// ==================== Admin API helpers ====================

const HIVE_API = "http://core:3000";

async function adminLogin(): Promise<string> {
  const res = await fetch(`${HIVE_API}/token/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: ADMIN.username, password: ADMIN.password }),
  });
  if (!res.ok) throw new Error(`Admin login failed: ${res.status}`);
  const { access } = (await res.json()) as { access: string };
  return access;
}

/**
 * Update program settings via the REST API.
 * Requires ps_admin user (superuser) to be seeded.
 */
export async function updateProgramSettings(settings: {
  hanich_day_only?: boolean;
  hanich_classes_only?: boolean;
}): Promise<void> {
  const token = await adminLogin();

  // Find the E2E Test Program by name
  const listRes = await fetch(`${HIVE_API}/course/programs/`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!listRes.ok) throw new Error(`List programs failed: ${listRes.status}`);
  const programs = (await listRes.json()) as { id: number; name: string }[];
  const program = programs.find((p) => p.name === "E2E Test Program");
  if (!program) throw new Error("E2E Test Program not found");
  const programId = program.id;

  // Patch the program
  const patchRes = await fetch(`${HIVE_API}/course/programs/${programId}/`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(settings),
  });
  if (!patchRes.ok) {
    const body = await patchRes.text();
    throw new Error(`Patch program failed: ${patchRes.status} ${body}`);
  }
}
