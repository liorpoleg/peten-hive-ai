import Grid from "@mui/material/Grid";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { useCourseSubjectsListSuspense } from "src/backend/api/core";
import { ModuleRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";
import { SubjectSelect } from "src/filters/SubjectSelect";

export const ModuleForm = ({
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
  initialValues: ModuleRequest;
  onSubmit: (object: ModuleRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  extra: { parentSubject: number; isCreating: boolean };
}) => {
  const { data: subjects } = useCourseSubjectsListSuspense();

  const validationSchema = Yup.object({
    name: Yup.string().required("Required"),
    order: Yup.string().required("Required"),
  });

  const forSubject = extra.isCreating
    ? extra.parentSubject
    : initialValues.parent_subject;
  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        parent_subject: subjects.find((s) => s.id == forSubject),
      }}
      validationSchema={validationSchema}
      onSubmit={(response, actions) => {
        onSubmit({
          ...response,
          parent_subject: extra.isCreating
            ? extra.parentSubject
            : // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
              response.parent_subject!.id,
        });
        actions.setSubmitting(false);
      }}
    >
      {({ submitForm, isSubmitting, isValid, values, setFieldValue }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={`${initialValues.order} - ${initialValues.name}`}
          isLoading={isLoading}
        >
          {forSubject && !extra.isCreating && (
            <Grid size={12}>
              <SubjectSelect
                value={values.parent_subject ?? null}
                setValue={(value) => setFieldValue("parent_subject", value)}
              />
            </Grid>
          )}
          <Grid size={3}>
            <Field
              required
              component={TextField}
              name="order"
              label="Order"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={9}>
            <Field
              required
              component={TextField}
              name="name"
              label="Name"
              sx={{ width: "100%" }}
            />
          </Grid>
          <Grid size={12}>
            <SyntaxHighlightedField
              language="markdown"
              name="segel_brief"
              label="Segel's Brief"
              multiline
              minRows={2}
              fullWidth
              value={values.segel_brief}
              component={TextField}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
