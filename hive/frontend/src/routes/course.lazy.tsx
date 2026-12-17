import { Outlet, createLazyFileRoute } from "@tanstack/react-router";

import { CourseLayout } from "./course/-components/layout/CourseLayout";

export const Route = createLazyFileRoute("/course")({
  component: () => (
    <CourseLayout>
      <Outlet />
    </CourseLayout>
  ),
});
