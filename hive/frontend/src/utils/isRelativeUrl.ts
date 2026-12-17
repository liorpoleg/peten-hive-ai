export const isRelativeUrl = (url?: string) =>
  url &&
  !(
    url.startsWith("http://") ||
    url.startsWith("https://") ||
    url.startsWith("blob:")
  );
