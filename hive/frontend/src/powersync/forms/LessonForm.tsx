import Breadcrumbs from "@mui/material/Breadcrumbs";
import Grid from "@mui/material/Grid";
import Typography from "@mui/material/Typography";
import { asc, eq } from "drizzle-orm";
import { Field, Formik } from "formik";
import { TextField } from "formik-mui";
import * as Yup from "yup";

import { ObjectForm } from "src/backend/components/ObjectForm";
import { ObjectSelect } from "src/components/ObjectSelect";
import { useDrizzle, useDrizzleQuery } from "src/powersync/hooks";
import { course_module, course_subject } from "src/powersync/schema";

interface ModuleOption {
  id: string;
  name: string;
  order: string | null;
  subject_symbol: string | null;
  subject_name: string | null;
  subject_id: string | null;
}

export interface LessonFormValues {
  name: string;
  module: ModuleOption | null;
}

const moduleToString = (m: ModuleOption) => {
  const parts: string[] = [];
  if (m.subject_symbol && m.subject_name) {
    parts.push(`${m.subject_symbol}. ${m.subject_name}`);
  }
  if (m.order) {
    parts.push(`${m.order} - ${m.name}`);
  } else {
    parts.push(m.name);
  }
  return parts.join(" / ");
};

const validationSchema = Yup.object({
  name: Yup.string().required("Lesson name is required"),
  module: Yup.object().nullable().required("Module is required"),
});

export const LessonForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  formCacheName,
}: {
  initialValues: LessonFormValues;
  onSubmit: (values: LessonFormValues) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  formCacheName: string;
}) => {
  const db = useDrizzle();

  const { data: modules } = useDrizzleQuery(
    db
      .select({
        id: course_module.id,
        name: course_module.name,
        order: course_module.order,
        subject_symbol: course_subject.symbol,
        subject_name: course_subject.name,
        subject_id: course_module.parent_subject_id,
      })
      .from(course_module)
      .leftJoin(
        course_subject,
        eq(course_module.parent_subject_id, course_subject.id),
      )
      .orderBy(
        asc(course_subject.symbol),
        asc(course_module.order),
        asc(course_module.name),
      ),
    { streams: [{ name: "staff_course", waitForStream: true }] },
  );

  return (
    <Formik
      enableReinitialize
      initialValues={initialValues}
      validationSchema={validationSchema}
      onSubmit={(response, actions) => {
        onSubmit(response);
        actions.setSubmitting(false);
      }}
    >
      {({ submitForm, isSubmitting, isValid, values, setFieldValue }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          saveButtonLabel={saveButtonLabel}
          name=""
          isLoading={isLoading}
        >
          <Grid size={12}>
            <ObjectSelect
              objects={modules}
              objectToString={moduleToString}
              value={values.module}
              setValue={(value) => {
                setFieldValue("module", value);
              }}
              getId={(m) => m.id}
              name="module"
              label="Module"
              required
              customRender={(item) => (
                <Breadcrumbs dir="auto">
                  {item.subject_symbol && item.subject_name && (
                    <Typography>
                      {item.subject_symbol}. {item.subject_name}
                    </Typography>
                  )}
                  <Typography sx={{ fontWeight: "bold" }}>
                    {item.order ? `${item.order} - ${item.name}` : item.name}
                  </Typography>
                </Breadcrumbs>
              )}
            />
          </Grid>
          <Grid size={12}>
            <Field
              required
              component={TextField}
              name="name"
              label="Lesson Name"
              sx={{ width: "100%" }}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
