import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import { useSelector } from "react-redux";
import * as Yup from "yup";

import { useManagementUsersListSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { SeatingRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ObjectSelect } from "src/components/ObjectSelect";
import { RootState } from "src/store";

export const SeatingForm = ({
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
  initialValues: SeatingRequest;
  onSubmit: (object: SeatingRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  extra: { classroom: number };
}) => {
  const validationSchema = Yup.object({
    hostname: Yup.string().required("Please set host name"),
  });

  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );
  const { data: students } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Hanich],
    program__id__in: userProgramIds,
  });
  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        hostname: initialValues.hostname ?? "",
        classroom: extra.classroom,
        hanich: initialValues.hanich
          ? students.find((s) => s.id == initialValues.hanich)
          : null,
      }}
      validationSchema={validationSchema}
      onSubmit={(seating, actions) => {
        onSubmit({
          ...seating,
          classroom: extra.classroom,
          hanich: seating.hanich ? seating.hanich.id : null,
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
        touched,
        errors,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={initialValues.hostname ?? "this Seat"}
          isLoading={isLoading}
        >
          <Grid size={12}>
            <Field
              required
              component={TextField}
              name="hostname"
              label="Host Name"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={12}>
            <ObjectSelect
              objects={students}
              objectToString={(option) => option.display_name}
              value={values.hanich ?? null}
              setValue={(v) => setFieldValue("hanich", v)}
              name="hanich"
              label="Hanich"
              touched={touched.hanich}
              errors={errors.hanich}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
