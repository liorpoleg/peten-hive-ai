import { ReactNode, useEffect, useMemo } from "react";

import { Clearance } from "src/backend/api/core.enums";
import { ErrorMessage } from "src/components/ErrorMessage";
import { getTitle } from "src/utils/getTitle";

import { useImmutableUserData } from "./hooks";

export const Protector = ({
  requiredClearance = Clearance.Hanich,
  preventClearance,
  children,
  allowTeacher = false,
}: {
  requiredClearance?: Clearance;
  preventClearance?: Clearance;
  children: ReactNode;
  allowTeacher?: boolean;
}) => {
  const { clearance, teacher } = useImmutableUserData();

  const hasClearance = useMemo(
    () =>
      (teacher && allowTeacher) ||
      (clearance >= requiredClearance &&
        (!preventClearance || clearance != preventClearance)),
    [teacher, allowTeacher, clearance, requiredClearance, preventClearance],
  );

  useEffect(() => {
    if (!hasClearance) {
      document.title = getTitle("Error");
    }
  }, [hasClearance]);

  // If this page has access clearance, show it
  if (hasClearance) {
    return children;
  }

  // Otherwise - show permission error
  return (
    <ErrorMessage error={{ status: 401, errors: [{ detail: "Unauthorized" }] }} />
  );
};
