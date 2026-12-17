import StarsIcon from "@mui/icons-material/Stars";
import Grid from "@mui/material/Grid";
import Tooltip from "@mui/material/Tooltip";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import { useMemo } from "react";
import * as Yup from "yup";

import { useManagementUsersListSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { CourseUser, NotificationRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ObjectSelect } from "src/components/ObjectSelect";

export const NotificationForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  formCacheName,
  extra,
}: {
  initialValues: NotificationRequest;
  onSubmit: (object: NotificationRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  formCacheName: string;
  extra: { user: number };
}) => {
  const { data: users } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Checker, Clearance.Segel],
  });

  const { data: admins } = useManagementUsersListSuspense({
    clearance__in: [Clearance.Admin],
  });

  const sorted = useMemo(
    () =>
      [...users, ...admins].sort((a, b) =>
        a.mentees.includes(extra.user)
          ? -1
          : b.mentees.includes(extra.user)
            ? 1
            : a.display_name.localeCompare(b.display_name),
      ),
    [admins, users, extra.user],
  );

  const validationSchema = Yup.object({
    user_object: Yup.object().nullable().required("Please select a user to notify"),
  });

  return (
    <Formik
      enableReinitialize
      validationSchema={validationSchema}
      initialValues={{
        ...initialValues,
        user_object: null as unknown as CourseUser,
      }}
      onSubmit={(response, actions) => {
        onSubmit({
          ...response,
          user: response.user_object.id,
        });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        errors,
        touched,
        setFieldValue,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          saveButtonLabel={saveButtonLabel}
          name="this notification"
          isLoading={isLoading}
        >
          <Grid size={12}>
            <ObjectSelect
              objects={sorted}
              objectToString={(option) => option.display_name}
              value={values.user_object}
              setValue={(value) => setFieldValue("user_object", value)}
              name="user_object"
              label="Staff Member"
              required
              errors={errors.user_object}
              touched={touched.user_object}
              customRender={(item) => {
                const isMentor = item.mentees.includes(extra.user);
                return isMentor ? (
                  <Tooltip title="This person is the student's mentor">
                    <b>
                      {item.display_name} <StarsIcon fontSize="inherit" />
                    </b>
                  </Tooltip>
                ) : (
                  item.display_name
                );
              }}
            />
          </Grid>
          <Grid size={12}>
            <Field
              component={TextField}
              name="comment"
              label="Comment"
              sx={{ width: "100%" }}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
