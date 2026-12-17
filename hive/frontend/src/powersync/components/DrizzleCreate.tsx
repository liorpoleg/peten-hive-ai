import { useState } from "react";

import { ErrorPrompt } from "src/components/MessagePrompt";

import { type DrizzleFormType } from "./types";

const defaultNullCallback = () => null;

export const DrizzleCreate = <TFormValues,>({
  Form,
  initialValues,
  onSave,
  onCreate = defaultNullCallback,
  onCancel,
  createButtonLabel = "Create",
  formCacheName = "",
  cacheOverrides,
}: {
  Form: DrizzleFormType<TFormValues>;
  initialValues: TFormValues;
  onSave: (values: TFormValues) => Promise<string>;
  onCreate?: (id: string) => void;
  onCancel?: () => void;
  createButtonLabel?: string;
  formCacheName?: string;
  cacheOverrides?: Record<string, unknown>;
}) => {
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleError = (error: unknown) => {
    const message =
      error instanceof Error ? error.message : "An unknown error occurred";
    setIsSubmitting(false);
    setErrorMessage(message);
  };

  return (
    <>
      <Form
        initialValues={initialValues}
        onSubmit={(values) => {
          setIsSubmitting(true);
          onSave(values)
            .then((id) => {
              setIsSubmitting(false);
              onCreate(id);
            })
            .catch(handleError);
        }}
        saveButtonLabel={createButtonLabel}
        isLoading={isSubmitting}
        onCancel={onCancel}
        isCreating
        formCacheName={formCacheName}
        cacheOverrides={cacheOverrides}
      />
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
    </>
  );
};
