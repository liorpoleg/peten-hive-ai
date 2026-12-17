import { useEffect } from "react";

import { ErrorMessage } from "src/components/ErrorMessage";
import { getTitle } from "src/utils/getTitle";
export const NotFound = () => {
  useEffect(() => {
    document.title = getTitle("Error");
  }, []);

  return <ErrorMessage error={{ status: 404, errors: [{ detail: "Not Found" }] }} />;
};
