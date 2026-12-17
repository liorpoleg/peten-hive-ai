import { useState } from "react";

import { ErrorPrompt } from "src/components/MessagePrompt";

import { type DrizzleFormType } from "./types";

const defaultNullCallback = () => null;

export const DrizzleEdit = <TFormValues,>({
  Form,
  data,
  onSave,
  onDestroy,
  onUpdate = defaultNullCallback,
  onCancel,
  saveButtonLabel = "Save",
}: {
  Form: DrizzleFormType<TFormValues>;
  data: TFormValues;
  onSave: (values: TFormValues) => Promise<void>;
  onDestroy?: () => Promise<void>;
  onUpdate?: () => void;
  onCancel?: () => void;
  saveButtonLabel?: string;
}) => {
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDestroying, setIsDestroying] = useState(false);

  const handleError = (error: unknown) => {
    const message =
      error instanceof Error ? error.message : "An unknown error occurred";
    setIsSubmitting(false);
    setIsDestroying(false);
    setErrorMessage(message);
  };

  return (
    <>
      <Form
        initialValues={data}
        onSubmit={(values) => {
          setIsSubmitting(true);
          onSave(values)
            .then(() => {
              setIsSubmitting(false);
              onUpdate();
            })
            .catch(handleError);
        }}
        saveButtonLabel={saveButtonLabel}
        isLoading={isSubmitting}
        onCancel={onCancel}
        onDestroy={
          onDestroy
            ? () => {
                setIsDestroying(true);
                onDestroy()
                  .then(() => {
                    setIsDestroying(false);
                  })
                  .catch(handleError);
              }
            : undefined
        }
        isDestroying={isDestroying}
        isCreating={false}
        formCacheName=""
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
