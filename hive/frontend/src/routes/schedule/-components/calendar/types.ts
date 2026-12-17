export interface ContainerSize {
  width: number;
  height: number;
}

/** Thresholds in em units (resolved against the event element's font size) */
export const EVENT_SIZE_THRESHOLDS = {
  /** 1 row: title only */
  H_SMALL: 2.5,
  /** 2 rows: title + chips */
  H_MEDIUM: 5,
};

export interface CalendarEvent {
  // Event fields
  id: string;
  title: string;
  start: Date;
  end: Date;
  description: string;
  hidden_from_students: boolean;
  locked: boolean;
  // FKs (as string IDs from PowerSync)
  category_id: string | null;
  room_id: string | null;
  lesson_id: string | null;
  subject_id: string | null;
  module_id: string | null;
  // Resolved display fields (from JOINs to source tables)
  category_name: string | null;
  category_has_lesson: number | null;
  category_color: string | null;
  subject_color: string | null;
  room_name: string | null;
  lesson_name: string | null;
  subject_symbol: string | null;
  // Attendee class names
  attendee_names: string[];
  // Set by Calendar when in resource view (room shown as column header)
  hideRoom?: boolean;
}
