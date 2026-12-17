import Divider from "@mui/material/Divider";
import FormLabel from "@mui/material/FormLabel";
import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField, CheckboxWithLabel } from "formik-mui";
import * as Yup from "yup";

import {
  useManagementClassesListSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { ProgramRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ObjectSelect } from "src/components/ObjectSelect";
import { ClassSelect } from "src/filters/ClassFilter";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const ProgramForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  extra,
  formCacheName,
}: {
  initialValues: ProgramRequest;
  onSubmit: (object: ProgramRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  extra: { id: number | undefined };
  formCacheName: string;
}) => {
  const { isAdmin } = useImmutableUserData();

  const { data: users } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Checker, Clearance.Segel],
  });

  const { data: classes } = useManagementClassesListSuspense();

  const validationSchema = Yup.object({
    ...(isAdmin && {
      name: Yup.string().required("Please set program name"),
      checker: Yup.object().nullable().required("Please set program checker"),
    }),
  });

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        checker: users.find((u) => u.id == initialValues.checker) ?? null,
        default_class:
          classes.find((c) => c.id == initialValues.default_class) ?? null,
      }}
      validationSchema={validationSchema}
      onSubmit={(program, actions) => {
        onSubmit({
          ...program,
          checker: program.checker ? program.checker.id : 0,
          default_class: program.default_class
            ? program.default_class.id
            : undefined,
        });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        touched,
        errors,
        setFieldValue,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={isAdmin ? onDestroy : undefined}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={initialValues.name}
          isLoading={isLoading}
        >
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
            <ObjectSelect
              objects={users}
              objectToString={(option) => option.display_name}
              value={values.checker}
              setValue={(value) => setFieldValue("checker", value)}
              name="checker"
              label="Checker"
              errors={errors.checker}
              touched={touched.checker}
              required
            />
          </Grid>

          {extra.id && (
            <Grid size={12}>
              <ClassSelect
                objects={classes.filter((c) => c.program == extra.id)}
                value={values.default_class}
                setValue={(value) => setFieldValue("default_class", value)}
                name="default_class"
                label="Default Class for mentor view"
                errors={errors.default_class}
                touched={touched.default_class}
              />
            </Grid>
          )}
          <Grid size={12}>
            <Divider textAlign="left">
              <FormLabel component="legend">Features</FormLabel>
            </Divider>
          </Grid>
          <Grid size={6}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "Raise Hand",
              }}
              name="hanich_raise_hand"
              type="checkbox"
            />
          </Grid>
          <Grid size={6}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "Auto Seat",
              }}
              name="auto_room"
              type="checkbox"
            />
          </Grid>

          <Grid size={12}>
            <Divider textAlign="left">
              <FormLabel component="legend">Automation</FormLabel>
            </Divider>
          </Grid>

          <Grid size={4}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "Auto Toilet",
              }}
              name="auto_toilet"
              type="checkbox"
            />
          </Grid>

          <Grid size={8}>
            <Field
              required
              component={TextField}
              name="auto_toilet_count"
              label="# Of Students Allowed Out At The Same Time"
              type="number"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={12}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "Auto Schedule",
              }}
              name="auto_schedule"
              type="checkbox"
            />
          </Grid>
          <Grid size={12}>
            <Divider textAlign="left">
              <FormLabel component="legend">Student Schedule Permissions</FormLabel>
            </Divider>
          </Grid>

          <Grid size={6}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "Access the schedule",
              }}
              name="hanich_schedule"
              type="checkbox"
            />
          </Grid>
          <Grid size={6}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "Access only their schedule",
              }}
              name="hanich_classes_only"
              type="checkbox"
            />
          </Grid>
          <Grid size={6}>
            <Field
              component={CheckboxWithLabel}
              Label={{
                label: "See only today",
              }}
              name="hanich_day_only"
              type="checkbox"
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
