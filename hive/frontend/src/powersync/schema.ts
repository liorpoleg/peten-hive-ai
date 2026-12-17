import { DrizzleAppSchema } from "@powersync/drizzle-driver";
import { integer, sqliteTable, text } from "drizzle-orm/sqlite-core";

export const schedule_event = sqliteTable("schedule_event", {
  id: text("id").primaryKey(),
  title: text("title"),
  start: text("start").notNull(),
  end: text("end").notNull(),
  category_id: text("category_id"),
  room_id: text("room_id"),
  lesson_id: text("lesson_id"),
  subject_id: text("subject_id"),
  hidden_from_students: integer("hidden_from_students"),
  locked: integer("locked"),
  description: text("description"),
});

export const schedule_eventcategory = sqliteTable("schedule_eventcategory", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  color: text("color").notNull(),
  students_see_subject: integer("students_see_subject"),
  visible_to_students: integer("visible_to_students"),
  has_lesson: integer("has_lesson"),
  hide_details_in_review: integer("hide_details_in_review"),
});

export const schedule_eventattendee = sqliteTable("schedule_eventattendee", {
  id: text("id").primaryKey(),
  event_id: text("event_id").notNull(),
  attendee_class_id: text("attendee_class_id").notNull(),
});

export const management_courseuser = sqliteTable("management_courseuser", {
  id: text("id").primaryKey(),
  first_name: text("first_name"),
  last_name: text("last_name"),
  clearance: text("clearance"),
});

export const management_class = sqliteTable("management_class", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  type: text("type"),
  program_id: text("program_id"),
});

export const schedule_lesson = sqliteTable("schedule_lesson", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  module_id: text("module_id"),
  subject_id: text("subject_id"),
});

export const course_program = sqliteTable("course_program", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
});

export const course_module = sqliteTable("course_module", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  order: text("order"),
  parent_subject_id: text("parent_subject_id"),
});

export const course_subject = sqliteTable("course_subject", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  symbol: text("symbol"),
  color: text("color"),
  parent_program_id: text("parent_program_id"),
});

export const schedule_eventinstructor = sqliteTable("schedule_eventinstructor", {
  id: text("id").primaryKey(),
  event_id: text("event_id").notNull(),
  instructor_id: text("instructor_id").notNull(),
});

export const schedule_eventtag = sqliteTable("schedule_eventtag", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  color: text("color").notNull(),
});

export const schedule_eventtagging = sqliteTable("schedule_eventtagging", {
  id: text("id").primaryKey(),
  event_id: text("event_id").notNull(),
  tag_id: text("tag_id").notNull(),
});

export const appSchema = new DrizzleAppSchema({
  schedule_event,
  schedule_eventcategory,
  schedule_eventattendee,
  schedule_eventinstructor,
  schedule_eventtag,
  schedule_eventtagging,
  management_courseuser,
  management_class,
  schedule_lesson,
  course_program,
  course_module,
  course_subject,
});
