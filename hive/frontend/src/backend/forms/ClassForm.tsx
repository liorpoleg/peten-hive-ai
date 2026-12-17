import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import { Field, Formik } from "formik";
import { TextField, Select } from "formik-mui";
import { ChangeEvent } from "react";
import * as Yup from "yup";

import {
  useCourseProgramsListSuspense,
  useManagementClassesListSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import {
  Class,
  ClassRequest,
  ClassTypeEnum,
  CourseUser,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ObjectSelect } from "src/components/ObjectSelect";

export const ClassForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
  extra,
}: {
  initialValues: ClassRequest;
  onSubmit: (object: ClassRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  extra: { isCreating: boolean; id: number | null };
}) => {
  const { data: programs } = useCourseProgramsListSuspense();
  const { data: users } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Hanich],
  });

  const { data: classes } = useManagementClassesListSuspense();

  const validationSchema = Yup.object({
    name: Yup.string().required("Please set class name"),
    email: Yup.string().email().nullable(),
    program: Yup.number().nullable().required("Please set program name"),
  });

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        classes: (initialValues.classes ?? []).reduce<Class[]>(
          (courseClasses, currentClass) => {
            const courseClass = classes.find((c) => c.id == currentClass);
            if (courseClass) return [...courseClasses, courseClass];
            return courseClasses;
          },
          [],
        ),
        users: initialValues.users.reduce<CourseUser[]>(
          (courseUsers, currentUser) => {
            const courseUser = users.find((u) => u.id == currentUser);
            if (courseUser) return [...courseUsers, courseUser];
            return courseUsers;
          },
          [],
        ),
      }}
      validationSchema={validationSchema}
      onSubmit={(classroom, actions) => {
        onSubmit({
          ...classroom,
          users: classroom.users.map((user) => user.id),
          classes: classroom.classes.map((c) => c.id),
        });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        setFieldValue,
        errors,
        touched,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={initialValues.name}
          isLoading={isLoading}
        >
          {extra.isCreating && (
            <Grid size={12}>
              <Field
                value={values.type}
                component={Select}
                name="type"
                label="Type"
                formControl={{
                  sx: { width: "100%" },
                  required: true,
                }}
              >
                {[ClassTypeEnum.Student_Group, ClassTypeEnum.Room].map((type) => (
                  <MenuItem value={type} key={type}>
                    {type}
                  </MenuItem>
                ))}
              </Field>
            </Grid>
          )}

          <Grid size={12}>
            <Field
              required
              component={TextField}
              name="name"
              label="Name"
              sx={{ width: "100%" }}
            />
          </Grid>

          <Grid size={12}>
            <Field
              component={TextField}
              name="description"
              label="Description (invisible to students)"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={12}>
            <Field
              value={values.program ? values.program : ""}
              component={Select}
              name="program"
              label="Program"
              formControl={{
                sx: { width: "100%" },
                required: true,
              }}
              onChange={(e: ChangeEvent<HTMLInputElement>) => {
                setFieldValue("program", e.target.value);
              }}
            >
              {programs.map((program) => (
                <MenuItem value={program.id} key={program.id}>
                  {program.name}
                </MenuItem>
              ))}
            </Field>
          </Grid>
          <Grid size={12}>
            <ObjectSelect
              objects={users}
              objectToString={(option) => option.display_name}
              value={values.users}
              setValue={(value) => setFieldValue("users", value)}
              name="users"
              label="Hanichim"
              multiple
              errors={errors.users}
              touched={touched.users}
            />
          </Grid>

          <Grid size={12}>
            <ObjectSelect
              objects={classes.filter((c) => c.id != extra.id)}
              objectToString={(option) => option.display_name}
              value={values.classes}
              setValue={(value) => setFieldValue("classes", value)}
              name="classes"
              label="Copy students from other groups"
              multiple
              errors={errors.classes}
              touched={touched.classes}
            />
          </Grid>

          <Grid size={12}>
            <Field
              component={TextField}
              name="email"
              label="Email"
              sx={{ width: "100%" }}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
