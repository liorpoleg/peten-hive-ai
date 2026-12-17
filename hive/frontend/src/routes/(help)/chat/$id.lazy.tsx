import Box from "@mui/material/Box";
import { createLazyFileRoute } from "@tanstack/react-router";

import { useHelpRetrieveSuspense } from "src/backend/api/core";
import { Help } from "src/routes/(help)/-components/Help";

const HelpPage = () => {
  const { id } = Route.useParams();

  const { data: help } = useHelpRetrieveSuspense(id, {
    query: {
      refetchInterval: 10000,
    },
  });

  return (
    <Box sx={{ mb: 6 }}>
      <Box sx={{ position: "relative" }}>{<Help singular help={help} />}</Box>
    </Box>
  );
};

export const Route = createLazyFileRoute("/(help)/chat/$id")({
  component: HelpPage,
});
