import { createFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import { getTitle } from "src/utils/getTitle";

import Index from "./-docs/00 - index.mdx";

const Docs = () => {
  useEffect(() => {
    document.title = getTitle("Documentation");
  }, []);

  return <Index />;
};

export const Route = createFileRoute("/docs/")({
  component: Docs,
});
