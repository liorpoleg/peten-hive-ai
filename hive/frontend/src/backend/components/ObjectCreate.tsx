import { QueryKey, useQueryClient, UseMutationResult } from "@tanstack/react-query";
import { useState } from "react";

import { GenericError } from "src/backend/api/useFetcher";
import { ErrorPrompt } from "src/components/MessagePrompt";

import { ObjectFormType } from "./ObjectForm";

/** This is the base type that all ObjectCreate forms use.
 * We define it here to allow it to be used as ...props and passed directly to us.*/
export interface ObjectCreateParams<TData> {
  onCancel?: () => void;
  onCreate?: (object: TData) => void;
}

/** The following is the generic ObjectCreate code - allowing both nested and non-nested objects. .*/
type GenericObjectCreateParams<TData, TCreateRequest, TExtra> =
  ObjectCreateParams<TData> & {
    queryPath?: QueryKey;
    queryPaths?: QueryKey[];
    Form: ObjectFormType<TCreateRequest, TCreateRequest, TExtra>;
    initialValues: Required<TCreateRequest>;
    createButtonLabel?: string;
    extra: TExtra;
    formCacheName: string;
  };

const defaultNullCallback = () => null;

const GenericObjectCreate = <TData, TCreateError, TCreateRequest, TExtra = void>({
  queryPath,
  queryPaths,
  Form,
  onCreate = defaultNullCallback,
  onCancel,
  initialValues,
  createButtonLabel = "Create",
  extra,
  formCacheName,
  createCallback,
}: {
  createCallback: (
    object: TCreateRequest,
    onSuccess: (object: TData) => void,
    onError: (error: TCreateError) => void,
  ) => void;
} & GenericObjectCreateParams<TData, TCreateRequest, TExtra>) => {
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

  const handleError = (error: TCreateError) => {
    const e = error as GenericError;
    setIsSubmitting(false);
    setErrorMessage(`Error: ${e.errors[0] ? e.errors[0].detail : "Unknown error"}`);
  };

  return (
    <>
      <Form
        initialValues={initialValues}
        onSubmit={(object) => {
          setIsSubmitting(true);
          createCallback(
            object,
            (object) => {
              update();
              setIsSubmitting(false);
              onCreate(object);
            },
            handleError,
          );
        }}
        saveButtonLabel={createButtonLabel}
        isLoading={isSubmitting}
        onCancel={onCancel}
        isCreating
        extra={extra}
        formCacheName={formCacheName}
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

/** This is the instance of GenericObjectCreate for objects with parent */
type Parent<
  TParentData extends { id: number },
  TParentRequest,
  TParentError,
  TParentContext,
> =
  | {
      id?: number;
      mutation: UseMutationResult<
        TParentData,
        TParentError,
        { data: TParentRequest },
        TParentContext
      >;
      request: TParentRequest;
    }
  | {
      id: number;
    };

export const NestedObjectCreate = <
  TData,
  TCreateRequest,
  TCreateError,
  TCreateContext,
  TParentData extends { id: number },
  TParentRequest,
  TParentError,
  TParentContext,
  TExtra = void,
>({
  parent,
  createMutation,
  ...props
}: {
  parent: Parent<TParentData, TParentRequest, TParentError, TParentContext>;
  createMutation: UseMutationResult<
    TData,
    TCreateError,
    { parentId: number; data: TCreateRequest },
    TCreateContext
  >;
} & GenericObjectCreateParams<TData, TCreateRequest, TExtra>) => {
  const parentNotCreatable = (
    parent: Parent<TParentData, TParentRequest, TParentError, TParentContext>,
  ): parent is {
    id: number;
  } => !("mutation" in parent);

  const _handleCreate = (
    parentId: number,
    request: TCreateRequest,
    onSuccess: (object: TData) => void,
    onError: (error: TCreateError) => void,
  ) => {
    createMutation.mutate({ parentId, data: request }, { onSuccess, onError });
  };
  const handleCreate = (
    request: TCreateRequest,
    onSuccess: (object: TData) => void,
    onError: (error: TParentError | TCreateError) => void,
  ) => {
    if (parentNotCreatable(parent)) {
      _handleCreate(parent.id, request, onSuccess, onError);
    } else if (parent.id) {
      _handleCreate(parent.id, request, onSuccess, onError);
    } else {
      parent.mutation.mutate(
        { data: parent.request },
        {
          onSuccess: (object: TParentData) => {
            _handleCreate(object.id, request, onSuccess, onError);
          },
          onError,
        },
      );
    }
  };

  return <GenericObjectCreate createCallback={handleCreate} {...props} />;
};

/** This one is for objects without parent */
export const SetObjectCreate = <
  TCreateRequest,
  TCreateError,
  TCreateContext,
  TExtra = void,
>({
  id,
  createMutation,
  ...props
}: {
  id: number;
  createMutation: UseMutationResult<
    void,
    TCreateError,
    { id: number; data: TCreateRequest },
    TCreateContext
  >;
} & GenericObjectCreateParams<void, TCreateRequest, TExtra>) => {
  const handleCreate = (
    request: TCreateRequest,
    onSuccess: (object: any) => void,
    onError: (error: TCreateError) => void,
  ) => {
    createMutation.mutate({ id, data: request }, { onSuccess, onError });
  };

  return <GenericObjectCreate createCallback={handleCreate} {...props} />;
};

/** This one is for objects without parent */
export const ObjectCreate = <
  TData,
  TCreateRequest,
  TCreateError,
  TCreateContext,
  TExtra = void,
>({
  createMutation,
  ...props
}: {
  createMutation: UseMutationResult<
    TData,
    TCreateError,
    { data: TCreateRequest },
    TCreateContext
  >;
} & GenericObjectCreateParams<TData, TCreateRequest, TExtra>) => {
  const handleCreate = (
    request: TCreateRequest,
    onSuccess: (object: TData) => void,
    onError: (error: TCreateError) => void,
  ) => {
    createMutation.mutate({ data: request }, { onSuccess, onError });
  };

  return <GenericObjectCreate createCallback={handleCreate} {...props} />;
};

export const BulkObjectCreate = <
  TData,
  TCreateRequest,
  TCreateError,
  TCreateContext,
  TCreateParams,
  TExtra = void,
>({
  createMutation,
  params,
  ...props
}: {
  createMutation: UseMutationResult<
    TData[],
    TCreateError,
    { data: TCreateRequest; params?: TCreateParams },
    TCreateContext
  >;
  params: TCreateParams;
} & GenericObjectCreateParams<TData[], TCreateRequest, TExtra>) => {
  const handleCreate = (
    request: TCreateRequest,
    onSuccess: (object: TData[]) => void,
    onError: (error: TCreateError) => void,
  ) => {
    createMutation.mutate({ data: request, params }, { onSuccess, onError });
  };

  return <GenericObjectCreate createCallback={handleCreate} {...props} />;
};
