import Box from "@mui/material/Box";
import { createLazyFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import { HelpList } from "src/routes/(help)/help/-components/HelpList";
import { getTitle } from "src/utils/getTitle";

const Help = () => {
  useEffect(() => {
    document.title = getTitle("Helps");
  }, []);

  return (
    <>
      <HelpList rows={2} titlerank="h3" expandedByDefault alwaysExpanded />
      <Box sx={{ m: 4 }} />
    </>
  );
};

export const Route = createLazyFileRoute("/(help)/help/")({
  component: Help,
});
