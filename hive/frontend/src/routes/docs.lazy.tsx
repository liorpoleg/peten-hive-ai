import { Outlet, createLazyFileRoute } from "@tanstack/react-router";

import { DocsLayout } from "./docs/-components/layout";

export const Route = createLazyFileRoute("/docs")({
  component: () => (
    <DocsLayout>
      <Outlet />
    </DocsLayout>
  ),
});
