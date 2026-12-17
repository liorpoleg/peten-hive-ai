/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly HIVE_SITE_TITLE: string;
  readonly HIVE_APPBAR_COLOR: string;
  readonly HIVE_PRIMARY_COLOR: string;
  readonly HIVE_SECONDARY_COLOR: string;
  readonly HIVE_MAX_UPLOAD_SIZE: string;
  readonly HIVE_LOGO_FILENAME: string;
  readonly HIVE_CHECK_IN_URL: string;
  readonly HIVE_TRASH_STAFF_FS: string;
  readonly HIVE_ENABLE_REGISTRATION: string;
  readonly HIVE_ENABLE_PW_CHANGE: string;
  readonly HIVE_ENABLE_AI: string;
  readonly HIVE_DAILY_REVIEW_SUBJECT_NAME: string;
  readonly HIVE_DAILY_REVIEW_MODULE_ORDER: string;
  readonly HIVE_DAILY_REVIEW_MODULE_NAME: string;
  readonly HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_ORDER: string;
  readonly HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_NAME: string;
  readonly HIVE_DAILY_REVIEW_BASE_EXERCISE_ORDER: string;
  readonly HIVE_DAILY_REVIEW_BASE_EXERCISE_NAME: string;
  readonly HIVE_HOST_LINK_FORMAT: string;
  readonly HIVE_DEAR_STUDENT_DEFAULT: string;
  readonly HIVE_RUN_WITH_WDYR: string;
  readonly HIVE_SCHEDULE_MODE: string;
}

declare const __APP_VERSION__: string;

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
