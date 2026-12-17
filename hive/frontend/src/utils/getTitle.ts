export const getTitle = (page?: string) =>
  `${page ? `${page} · ` : ""}${import.meta.env.HIVE_SITE_TITLE}`;
