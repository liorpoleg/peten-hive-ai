import { createFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import { NotFound } from "src/components/NotFound";
import { getTitle } from "src/utils/getTitle";

const modules = import.meta.glob("./-docs/**/*.mdx", {
  import: "default",
  eager: true,
});

const Docs = () => {
  const { _splat } = Route.useParams();

  useEffect(() => {
    if (_splat) {
      // Convert the splat parameter to a readable title
      const title = _splat
        .split("/")
        .map((part: string) => part.replace(/^\d+\s*-\s*/, "")) // Remove leading numbers and dashes
        .join(" - ");
      document.title = getTitle(`Docs: ${title}`);
    } else {
      document.title = getTitle("Documentation");
    }
  }, [_splat]);

  if (!_splat) return <NotFound />;

  const mdxPath = `./-docs/${_splat}.mdx`;

  if (mdxPath in modules) {
    const Component = modules[mdxPath] as () => React.JSX.Element;
    return <Component />;
  }

  const indexPath = `./-docs/${_splat}/00 - index.mdx`;
  if (indexPath in modules) {
    const Component = modules[indexPath] as () => React.JSX.Element;
    return <Component />;
  }
  return <NotFound />;
};

export const Route = createFileRoute("/docs/$")({
  component: Docs,
});
