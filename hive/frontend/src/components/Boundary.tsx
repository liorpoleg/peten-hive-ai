import { useRouterState } from "@tanstack/react-router";
import { ReactNode, Suspense } from "react";
import { ErrorBoundary } from "react-error-boundary";

import { Loader } from "src/components/Loading";

import { ErrorMessage, UIErrorMessage } from "./ErrorMessage";

export const Boundary = ({
  children,
  spinner = false,
  skeleton = false,
  ui = false,
}: {
  children: ReactNode;
  spinner?: boolean;
  skeleton?: boolean;
  ui?: boolean;
}) => {
  const resolvedLocation = useRouterState({
    select: (state) => state.resolvedLocation,
  });
  return (
    <ErrorBoundary
      FallbackComponent={ui ? UIErrorMessage : ErrorMessage}
      resetKeys={[resolvedLocation]}
    >
      <Suspense fallback={<Loader loading spinner={spinner} skeleton={skeleton} />}>
        {children}
      </Suspense>
    </ErrorBoundary>
  );
};
