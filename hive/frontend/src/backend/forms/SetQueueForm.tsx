import Grid from "@mui/material/Grid";
import { Formik } from "formik";

import { SetQueueRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { QueueSelect } from "src/routes/course/-components/queues/QueueSelect";

export const SetQueueForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  extra,
  formCacheName,
}: {
  initialValues: SetQueueRequest;
  onSubmit: (object: SetQueueRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  extra: { name: string };
  formCacheName: string;
}) => (
  <Formik
    enableReinitialize
    initialValues={initialValues}
    onSubmit={(response, actions) => {
      onSubmit(response);
      actions.setSubmitting(false);
    }}
  >
    {({
      submitForm,
      isSubmitting,
      isValid,
      touched,
      errors,
      values,
      setFieldValue,
    }) => (
      <ObjectForm
        formCacheName={formCacheName}
        submitForm={submitForm}
        enabled={!isSubmitting && isValid}
        onCancel={onCancel}
        saveButtonLabel={saveButtonLabel}
        name={extra.name}
        isLoading={isLoading}
      >
        <Grid size={12}>
          <QueueSelect
            value={values.queue}
            onSet={(id) => setFieldValue("queue", id)}
            name="queue"
            label="Queue"
            errors={errors.queue}
            touched={touched.queue}
          />
        </Grid>
      </ObjectForm>
    )}
  </Formik>
);
