/** Convert SQLite integer (1/0) to boolean for form use. */
export const fromSqliteBool = (value: number | null): boolean => value === 1;

/** Convert boolean to SQLite integer for db writes. */
export const toSqliteBool = (value: boolean): number => (value ? 1 : 0);
