import { createLazyFileRoute } from "@tanstack/react-router";

const Program = () => null;

export const Route = createLazyFileRoute("/course/")({
  component: Program,
});
