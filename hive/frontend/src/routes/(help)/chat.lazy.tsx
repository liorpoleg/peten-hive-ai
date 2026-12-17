import { Outlet, createLazyFileRoute } from "@tanstack/react-router";

export const Route = createLazyFileRoute("/(help)/chat")({
  component: () => <Outlet />,
});
