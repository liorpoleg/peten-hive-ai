import AddIcon from "@mui/icons-material/Add";
import EditIcon from "@mui/icons-material/Edit";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Checkbox from "@mui/material/Checkbox";
import FormControlLabel from "@mui/material/FormControlLabel";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import MuiTextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { asc, eq } from "drizzle-orm";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import { useCallback, useState } from "react";
import * as Yup from "yup";

import { ObjectButton } from "src/backend/components/ObjectButton";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";
import { ObjectSelect } from "src/components/ObjectSelect";
import { useDrizzle, useDrizzleQuery } from "src/powersync/hooks";
import {
  course_module,
  course_program,
  course_subject,
  management_class,
  management_courseuser,
  schedule_eventcategory,
  schedule_eventtag,
  schedule_lesson,
} from "src/powersync/schema";

import { CategoryCreate, CategoryEdit } from "./Category";
import { EventTagCreate, EventTagEdit } from "./EventTag";
import { LessonCreate } from "./Lesson";

export interface EventFormValues {
  title: string;
  start: string;
  end: string;
  category_id: string;
  room_id: string;
  lesson_id: string;
  description: string;
  hidden_from_students: boolean;
  locked: boolean;
  instructor_ids: string[];
  tag_ids: string[];
  attendee_class_ids: string[];
}

interface InstructorOption {
  id: string;
  first_name: string | null;
  last_name: string | null;
}

interface LessonOption {
  id: string;
  name: string;
  program_name: string | null;
  subject_symbol: string | null;
  subject_name: string | null;
  module_order: string | null;
  module_name: string | null;
}

interface CategoryOption {
  id: string;
  name: string;
  color: string;
  has_lesson: number | null;
  visible_to_students: number | null;
  students_see_subject: number | null;
  hide_details_in_review: number | null;
}

interface TagOption {
  id: string;
  name: string;
  color: string;
}

const lessonToString = (lesson: LessonOption) => {
  const parts: string[] = [];
  if (lesson.program_name) parts.push(lesson.program_name);
  if (lesson.subject_symbol && lesson.subject_name) {
    parts.push(`${lesson.subject_symbol}. ${lesson.subject_name}`);
  }
  if (lesson.module_order && lesson.module_name) {
    parts.push(`${lesson.module_order} - ${lesson.module_name}`);
  }
  parts.push(lesson.name);
  return parts.join(" / ");
};

const getInstructorName = (i: InstructorOption) =>
  [i.first_name, i.last_name].filter(Boolean).join(" ") || `User ${i.id}`;

const buildValidationSchema = (categories: CategoryOption[]) =>
  Yup.object({
    category_id: Yup.string().required("Category is required"),
    start: Yup.string().required("Start time is required"),
    end: Yup.string().required("End time is required"),
    lesson_id: Yup.string().when("category_id", {
      is: (id: string) => categories.find((c) => c.id === id)?.has_lesson === 1,
      then: (schema) => schema.required("Lesson is required"),
    }),
  });

export const EventForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  formCacheName,
  cacheOverrides,
}: {
  initialValues: EventFormValues;
  onSubmit: (values: EventFormValues) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  cacheOverrides?: Record<string, unknown>;
}) => {
  const db = useDrizzle();
  const [pendingLessonId, setPendingLessonId] = useState<string | null>(null);
  const [pendingTagId, setPendingTagId] = useState<string | null>(null);
  const [pendingCategoryId, setPendingCategoryId] = useState<string | null>(null);

  const [editCategory, setEditCategory] = useState<CategoryOption | null>(null);
  const [editTag, setEditTag] = useState<TagOption | null>(null);

  const { data: categories } = useDrizzleQuery(
    db
      .select({
        id: schedule_eventcategory.id,
        name: schedule_eventcategory.name,
        color: schedule_eventcategory.color,
        has_lesson: schedule_eventcategory.has_lesson,
        visible_to_students: schedule_eventcategory.visible_to_students,
        students_see_subject: schedule_eventcategory.students_see_subject,
        hide_details_in_review: schedule_eventcategory.hide_details_in_review,
      })
      .from(schedule_eventcategory)
      .orderBy(asc(schedule_eventcategory.name)),
    { streams: [{ name: "staff_schedule", waitForStream: true }] },
  );
  const { data: rooms } = useDrizzleQuery(
    db
      .select({
        id: management_class.id,
        name: management_class.name,
        program_name: course_program.name,
      })
      .from(management_class)
      .leftJoin(course_program, eq(management_class.program_id, course_program.id))
      .where(eq(management_class.type, "Room"))
      .orderBy(asc(course_program.name), asc(management_class.name)),
    {
      streams: [
        { name: "staff_management", waitForStream: true },
        { name: "staff_course", waitForStream: true },
      ],
    },
  );
  const { data: studentGroups } = useDrizzleQuery(
    db
      .select({
        id: management_class.id,
        name: management_class.name,
        program_name: course_program.name,
      })
      .from(management_class)
      .leftJoin(course_program, eq(management_class.program_id, course_program.id))
      .where(eq(management_class.type, "Student Group"))
      .orderBy(asc(course_program.name), asc(management_class.name)),
    {
      streams: [
        { name: "staff_management", waitForStream: true },
        { name: "staff_course", waitForStream: true },
      ],
    },
  );
  const { data: lessons } = useDrizzleQuery(
    db
      .select({
        id: schedule_lesson.id,
        name: schedule_lesson.name,
        program_name: course_program.name,
        subject_symbol: course_subject.symbol,
        subject_name: course_subject.name,
        module_order: course_module.order,
        module_name: course_module.name,
      })
      .from(schedule_lesson)
      .leftJoin(course_module, eq(schedule_lesson.module_id, course_module.id))
      .leftJoin(course_subject, eq(schedule_lesson.subject_id, course_subject.id))
      .leftJoin(
        course_program,
        eq(course_subject.parent_program_id, course_program.id),
      )
      .orderBy(
        asc(course_subject.symbol),
        asc(course_module.order),
        asc(schedule_lesson.name),
      ),
    {
      streams: [
        { name: "staff_schedule", waitForStream: true },
        { name: "staff_course", waitForStream: true },
      ],
    },
  );
  const { data: instructors } = useDrizzleQuery(
    db
      .select({
        id: management_courseuser.id,
        first_name: management_courseuser.first_name,
        last_name: management_courseuser.last_name,
      })
      .from(management_courseuser)
      .orderBy(
        asc(management_courseuser.last_name),
        asc(management_courseuser.first_name),
      ),
    { streams: [{ name: "staff_management", waitForStream: true }] },
  );
  const { data: tags } = useDrizzleQuery(
    db
      .select({
        id: schedule_eventtag.id,
        name: schedule_eventtag.name,
        color: schedule_eventtag.color,
      })
      .from(schedule_eventtag)
      .orderBy(asc(schedule_eventtag.name)),
    { streams: [{ name: "staff_schedule", waitForStream: true }] },
  );

  const handleSubmit = useCallback(
    (values: EventFormValues) => {
      const cat = categories.find((c) => c.id === values.category_id);
      const isLesson = cat?.has_lesson === 1;
      onSubmit({
        ...values,
        title: isLesson ? "" : values.title,
        lesson_id: isLesson ? values.lesson_id : "",
      });
    },
    [categories, onSubmit],
  );

  const closeEditCategory = () => {
    setEditCategory(null);
  };
  const closeEditTag = () => {
    setEditTag(null);
  };

  return (
    <>
      <ClosableDialog
        name="Edit Category"
        open={editCategory !== null}
        onClose={closeEditCategory}
      >
        <Boundary skeleton>
          {editCategory && (
            <CategoryEdit
              id={editCategory.id}
              data={editCategory}
              onUpdate={closeEditCategory}
              onDestroy={closeEditCategory}
              onCancel={closeEditCategory}
            />
          )}
        </Boundary>
      </ClosableDialog>
      <ClosableDialog name="Edit Tag" open={editTag !== null} onClose={closeEditTag}>
        <Boundary skeleton>
          {editTag && (
            <EventTagEdit
              id={editTag.id}
              data={editTag}
              onUpdate={closeEditTag}
              onDestroy={closeEditTag}
              onCancel={closeEditTag}
            />
          )}
        </Boundary>
      </ClosableDialog>
      <Formik
        enableReinitialize
        initialValues={initialValues}
        validationSchema={buildValidationSchema(categories)}
        onSubmit={(response, actions) => {
          handleSubmit(response);
          actions.setSubmitting(false);
        }}
      >
        {({ submitForm, isSubmitting, isValid, values, setFieldValue }) => {
          // Apply pending selections from create dialogs
          if (pendingCategoryId && values.category_id !== pendingCategoryId) {
            setFieldValue("category_id", pendingCategoryId);
            setPendingCategoryId(null);
          }
          if (pendingLessonId && values.lesson_id !== pendingLessonId) {
            setFieldValue("lesson_id", pendingLessonId);
            setPendingLessonId(null);
          }
          if (pendingTagId && !values.tag_ids.includes(pendingTagId)) {
            setFieldValue("tag_ids", [...values.tag_ids, pendingTagId]);
            setPendingTagId(null);
          }

          const selectedCategory =
            categories.find((c) => c.id === values.category_id) ?? null;
          const isLessonCategory = selectedCategory?.has_lesson === 1;
          const isCategoryInvisible = selectedCategory?.visible_to_students === 0;
          const selectedLesson =
            lessons.find((l) => l.id === values.lesson_id) ?? null;

          return (
            <ObjectForm
              formCacheName={formCacheName}
              cacheOverrides={cacheOverrides}
              submitForm={submitForm}
              enabled={!isSubmitting && isValid}
              onCancel={onCancel}
              onDestroy={onDestroy}
              isDestroying={isDestroying}
              saveButtonLabel={saveButtonLabel}
              name="this event"
              isLoading={isLoading}
            >
              <Grid container spacing={2}>
                <Grid size={12}>
                  <Stack direction="row" spacing={1} alignItems="center">
                    <ObjectSelect
                      objects={categories}
                      objectToString={(c) => c.name}
                      value={selectedCategory}
                      setValue={(value) => {
                        const newCatId = value?.id ?? "";
                        setFieldValue("category_id", newCatId);
                        if (value?.has_lesson === 1) {
                          setFieldValue("title", "");
                        } else {
                          setFieldValue("lesson_id", "");
                        }
                        if (value?.visible_to_students === 0) {
                          setFieldValue("hidden_from_students", true);
                        }
                      }}
                      getId={(c) => c.id}
                      name="category_id"
                      label="Category"
                      required
                      disabled={values.locked}
                      customRender={(item) => (
                        <Stack
                          direction="row"
                          spacing={1}
                          alignItems="center"
                          sx={{ width: "100%" }}
                        >
                          <span
                            style={{
                              width: 12,
                              height: 12,
                              borderRadius: "50%",
                              backgroundColor: item.color,
                              display: "inline-block",
                              flexShrink: 0,
                            }}
                          />
                          <span style={{ flex: 1 }}>{item.name}</span>
                          <IconButton
                            color="primary"
                            size="small"
                            onClick={(e) => {
                              e.stopPropagation();
                              setEditCategory(item);
                            }}
                          >
                            <EditIcon />
                          </IconButton>
                        </Stack>
                      )}
                    />
                    <ObjectButton
                      edit={false}
                      icon
                      name="Category"
                      customIcon={<AddIcon />}
                      disabled={values.locked}
                    >
                      {(closeCallback) => (
                        <CategoryCreate
                          onCreate={(id) => {
                            setPendingCategoryId(id);
                            closeCallback();
                          }}
                          onCancel={closeCallback}
                        />
                      )}
                    </ObjectButton>
                  </Stack>
                </Grid>

                {selectedCategory &&
                  (isLessonCategory ? (
                    <Grid size={12}>
                      <Stack direction="row" spacing={1} alignItems="center">
                        <ObjectSelect
                          objects={lessons}
                          objectToString={lessonToString}
                          value={selectedLesson}
                          setValue={(value) => {
                            setFieldValue("lesson_id", value?.id ?? "");
                          }}
                          getId={(lesson) => lesson.id}
                          name="lesson_id"
                          label="Lesson"
                          required
                          disabled={values.locked}
                          customRender={(item) => (
                            <Breadcrumbs dir="auto">
                              {item.program_name && (
                                <Typography>{item.program_name}</Typography>
                              )}
                              {item.subject_symbol && item.subject_name && (
                                <Typography>
                                  {item.subject_symbol}. {item.subject_name}
                                </Typography>
                              )}
                              {item.module_order && item.module_name && (
                                <Typography>
                                  {item.module_order} - {item.module_name}
                                </Typography>
                              )}
                              <Typography sx={{ fontWeight: "bold" }}>
                                {item.name}
                              </Typography>
                            </Breadcrumbs>
                          )}
                        />
                        <ObjectButton
                          edit={false}
                          icon
                          name="Lesson"
                          customIcon={<AddIcon />}
                          disabled={values.locked}
                        >
                          {(closeCallback) => (
                            <LessonCreate
                              onCreate={(id) => {
                                setPendingLessonId(id);
                                closeCallback();
                              }}
                              onCancel={closeCallback}
                            />
                          )}
                        </ObjectButton>
                      </Stack>
                    </Grid>
                  ) : (
                    <Grid size={12}>
                      <Field
                        component={TextField}
                        name="title"
                        label="Title"
                        sx={{ width: "100%" }}
                        disabled={values.locked}
                      />
                    </Grid>
                  ))}

                <Grid size={6}>
                  <Field
                    component={TextField}
                    name="start"
                    label="Start"
                    type="datetime-local"
                    sx={{ width: "100%" }}
                    required
                    disabled={values.locked}
                    slotProps={{ inputLabel: { shrink: true } }}
                  />
                </Grid>
                <Grid size={6}>
                  <Field
                    component={TextField}
                    name="end"
                    label="End"
                    type="datetime-local"
                    sx={{ width: "100%" }}
                    required
                    disabled={values.locked}
                    slotProps={{ inputLabel: { shrink: true } }}
                  />
                </Grid>

                <Grid size={12}>
                  <ObjectSelect
                    objects={rooms}
                    objectToString={(r) =>
                      r.program_name ? `${r.program_name} / ${r.name}` : r.name
                    }
                    value={rooms.find((r) => r.id === values.room_id) ?? null}
                    setValue={(value) => {
                      setFieldValue("room_id", value?.id ?? "");
                    }}
                    getId={(r) => r.id}
                    name="room_id"
                    label="Location"
                    disabled={values.locked}
                    customRender={(item) => (
                      <Breadcrumbs dir="auto">
                        {item.program_name && (
                          <Typography>{item.program_name}</Typography>
                        )}
                        <Typography sx={{ fontWeight: "bold" }}>
                          {item.name}
                        </Typography>
                      </Breadcrumbs>
                    )}
                  />
                </Grid>

                <Grid size={12}>
                  <ObjectSelect
                    objects={instructors}
                    objectToString={getInstructorName}
                    value={instructors.filter((i) =>
                      values.instructor_ids.includes(i.id),
                    )}
                    setValue={(value) => {
                      setFieldValue(
                        "instructor_ids",
                        value.map((v) => v.id),
                      );
                    }}
                    getId={(i) => i.id}
                    name="instructor_ids"
                    label="Instructors"
                    multiple
                    disabled={values.locked}
                  />
                </Grid>

                <Grid size={12}>
                  <ObjectSelect
                    objects={studentGroups}
                    objectToString={(r) =>
                      r.program_name ? `${r.program_name} / ${r.name}` : r.name
                    }
                    value={studentGroups.filter((r) =>
                      values.attendee_class_ids.includes(r.id),
                    )}
                    setValue={(value) => {
                      setFieldValue(
                        "attendee_class_ids",
                        value.map((v) => v.id),
                      );
                    }}
                    getId={(r) => r.id}
                    name="attendee_class_ids"
                    label="Attendees"
                    multiple
                    disabled={values.locked}
                    customRender={(item) => (
                      <Breadcrumbs dir="auto">
                        {item.program_name && (
                          <Typography>{item.program_name}</Typography>
                        )}
                        <Typography sx={{ fontWeight: "bold" }}>
                          {item.name}
                        </Typography>
                      </Breadcrumbs>
                    )}
                  />
                </Grid>

                <Grid size={12}>
                  <Stack direction="row" spacing={1} alignItems="center">
                    <ObjectSelect
                      objects={tags}
                      objectToString={(t) => t.name}
                      value={tags.filter((t) => values.tag_ids.includes(t.id))}
                      setValue={(value) => {
                        setFieldValue(
                          "tag_ids",
                          value.map((v) => v.id),
                        );
                      }}
                      getId={(t) => t.id}
                      name="tag_ids"
                      label="Tags"
                      multiple
                      disabled={values.locked}
                      customRender={(item) => (
                        <Stack
                          direction="row"
                          spacing={1}
                          alignItems="center"
                          sx={{ width: "100%" }}
                        >
                          <span
                            style={{
                              width: 10,
                              height: 10,
                              borderRadius: "50%",
                              backgroundColor: item.color,
                              display: "inline-block",
                              flexShrink: 0,
                            }}
                          />
                          <span style={{ flex: 1 }}>{item.name}</span>
                          <IconButton
                            color="primary"
                            size="small"
                            onClick={(e) => {
                              e.stopPropagation();
                              setEditTag(item);
                            }}
                          >
                            <EditIcon />
                          </IconButton>
                        </Stack>
                      )}
                    />
                    <ObjectButton
                      edit={false}
                      icon
                      name="Tag"
                      customIcon={<AddIcon />}
                      disabled={values.locked}
                    >
                      {(closeCallback) => (
                        <EventTagCreate
                          onCreate={(id) => {
                            setPendingTagId(id);
                            closeCallback();
                          }}
                          onCancel={closeCallback}
                        />
                      )}
                    </ObjectButton>
                  </Stack>
                </Grid>

                <Grid size={12}>
                  <Field
                    as={MuiTextField}
                    name="description"
                    label="Description (staff only)"
                    fullWidth
                    multiline
                    rows={2}
                    disabled={values.locked}
                  />
                </Grid>
              </Grid>
              <Grid size={6}>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={values.hidden_from_students || isCategoryInvisible}
                      disabled={isCategoryInvisible || values.locked}
                      onChange={(_, checked) => {
                        setFieldValue("hidden_from_students", checked);
                      }}
                    />
                  }
                  label={
                    isCategoryInvisible
                      ? "Hidden from students (category is invisible)"
                      : "Hidden from students"
                  }
                />
              </Grid>
              <Grid size={6}>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={values.locked}
                      onChange={(_, checked) => {
                        setFieldValue("locked", checked);
                      }}
                    />
                  }
                  label="Locked"
                />
              </Grid>
            </ObjectForm>
          );
        }}
      </Formik>
    </>
  );
};
