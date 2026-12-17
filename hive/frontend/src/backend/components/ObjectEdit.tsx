import { QueryKey, useQueryClient, UseMutationResult } from "@tanstack/react-query";
import { useState } from "react";

import { GenericError } from "src/backend/api/useFetcher";
import { ErrorPrompt } from "src/components/MessagePrompt";

import { ObjectFormType } from "./ObjectForm";

/** This is the base type that all ObjectEdit forms use.
 * We define it here to allow it to be used as ...props and passed directly to us.*/
export interface ObjectEditParams<TData> {
  // id is used, but eslint doesn't understand that
  // eslint-disable-next-line react/no-unused-prop-types
  id: number;
  onCancel?: () => void;
  onUpdate?: (data: TData) => void;
  onDestroy?: () => void;
  isDestroying?: boolean;
}

/** The following is the generic ObjectEdit code - allowing both nested and non-nested objects. .*/
type GenericObjectEditParams<TData, TUpdateRequest, TExtra> =
  ObjectEditParams<TData> & {
    queryPath?: QueryKey;
    queryPaths?: QueryKey[];
    data: TData;
    Form: ObjectFormType<TData, TUpdateRequest, TExtra>;
    updateButtonLabel?: string;
    extra: TExtra;
  };

const defaultNullCallback = () => null;

const GenericObjectEdit = <
  TData,
  TUpdateError,
  TDestroyError,
  TUpdateRequest,
  TExtra = void,
>({
  queryPath,
  queryPaths,
  Form,
  onUpdate = defaultNullCallback,
  onDestroy = defaultNullCallback,
  onCancel,
  updateButtonLabel = "Save",
  extra,
  data,
  updateCallback,
  destroyCallback,
  isDestroying,
}: {
  updateCallback: (
    object: TUpdateRequest,
    onSuccess: (data: TData) => void,
    onError: (error: TUpdateError) => void,
  ) => void;
  destroyCallback?: (
    onSuccess: () => void,
    onError: (error: TDestroyError) => void,
  ) => void;
  isDestroying?: boolean;
} & GenericObjectEditParams<TData, TUpdateRequest, TExtra>) => {
  const [errorMessage, setErrorMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const queryClient = useQueryClient();

  const update = () => {
    if (queryPath) {
      queryClient.invalidateQueries({ queryKey: queryPath });
    }
    if (queryPaths) {
      queryPaths.map((path) => queryClient.invalidateQueries({ queryKey: path }));
    }
  };

  const handleError = (error: TUpdateError | TDestroyError) => {
    const e = error as GenericError;
    setIsSubmitting(false);
    setErrorMessage(`Error: ${e.errors[0] ? e.errors[0].detail : "Unknown error"}`);
  };

  return (
    <>
      <Form
        initialValues={data}
        onSubmit={(object) => {
          setIsSubmitting(true);
          updateCallback(
            object,
            (data) => {
              update();
              setIsSubmitting(false);
              onUpdate(data);
            },
            handleError,
          );
        }}
        saveButtonLabel={updateButtonLabel}
        isLoading={isSubmitting}
        onCancel={onCancel}
        onDestroy={
          destroyCallback &&
          (() => {
            destroyCallback(() => {
              update();
              onDestroy();
            }, handleError);
          })
        }
        isDestroying={isDestroying}
        isCreating={false}
        extra={extra}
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

export const NestedObjectEdit = <
  TData,
  TUpdateError,
  TUpdateRequest,
  TUpdateContext,
  TDestroyError,
  TDestroyContext,
  TExtra = void,
>({
  id,
  parent,
  updateMutation,
  destroyMutation,
  ...props
}: {
  parent: { id: number };
  updateMutation: UseMutationResult<
    TData,
    TUpdateError,
    { parentId: number; id: number; data: TUpdateRequest },
    TUpdateContext
  >;
  destroyMutation?: UseMutationResult<
    void,
    TDestroyError,
    { parentId: number; id: number },
    TDestroyContext
  >;
} & GenericObjectEditParams<TData, TUpdateRequest, TExtra>) => {
  const handleUpdate = (
    object: TUpdateRequest,
    onSuccess: (data: TData) => void,
    onError: (error: TUpdateError) => void,
  ) => {
    updateMutation.mutate(
      { parentId: parent.id, id, data: object },
      { onSuccess, onError },
    );
  };

  const handleDestroy = (
    onSuccess: () => void,
    onError: (error: TDestroyError) => void,
  ) => {
    if (!destroyMutation) return null;

    destroyMutation.mutate({ parentId: parent.id, id }, { onSuccess, onError });
  };

  return (
    <GenericObjectEdit
      id={id}
      updateCallback={handleUpdate}
      destroyCallback={handleDestroy}
      isDestroying={destroyMutation?.isPending}
      {...props}
    />
  );
};

/** This one is for objects without parent */
export const ObjectEdit = <
  TData,
  TUpdateError,
  TUpdateRequest,
  TUpdateContext,
  TDestroyError,
  TDestroyContext,
  TExtra = void,
>({
  id,
  updateMutation,
  destroyMutation,
  ...props
}: {
  updateMutation: UseMutationResult<
    TData,
    TUpdateError,
    { id: number; data: TUpdateRequest },
    TUpdateContext
  >;
  destroyMutation?: UseMutationResult<
    void,
    TDestroyError,
    { id: number },
    TDestroyContext
  >;
} & GenericObjectEditParams<TData, TUpdateRequest, TExtra>) => {
  const handleUpdate = (
    object: TUpdateRequest,
    onSuccess: (data: TData) => void,
    onError: (error: TUpdateError) => void,
  ) => {
    updateMutation.mutate({ id, data: object }, { onSuccess, onError });
  };

  const handleDestroy = (
    onSuccess: () => void,
    onError: (error: TDestroyError) => void,
  ) => {
    if (!destroyMutation) return null;

    destroyMutation.mutate({ id }, { onSuccess, onError });
  };

  return (
    <GenericObjectEdit
      id={id}
      updateCallback={handleUpdate}
      destroyCallback={destroyMutation && handleDestroy}
      isDestroying={destroyMutation?.isPending}
      {...props}
    />
  );
};
