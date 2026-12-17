import { useCallback, useEffect, useMemo, useSyncExternalStore } from "react";

const dispatchStorageEvent = (key: string, newValue: string | null) => {
  window.dispatchEvent(new StorageEvent("storage", { key, newValue }));
};

const setLocalStorageItem = (key: string, value: string) => {
  window.localStorage.setItem(key, value);
  dispatchStorageEvent(key, value);
};

const removeLocalStorageItem = (key: string) => {
  window.localStorage.removeItem(key);
  dispatchStorageEvent(key, null);
};

const getLocalStorageItem = (key: string) => window.localStorage.getItem(key);

const useLocalStorageSubscribe = (callback: () => void) => {
  window.addEventListener("storage", callback);
  return () => {
    window.removeEventListener("storage", callback);
  };
};

const parse = <T,>(data: string | null) => {
  try {
    return data ? (JSON.parse(data) as T) : null;
  } catch (e) {
    console.error(e);
    return null;
  }
};

export const useLocalStorage = <T,>(key: string, initialValue: T) => {
  const store = useSyncExternalStore(useLocalStorageSubscribe, () =>
    getLocalStorageItem(key),
  );

  const parsed = useMemo(() => parse(store) ?? initialValue, [initialValue, store]);

  const setState = useCallback(
    (value: T) => {
      try {
        if (value === undefined || value === null) {
          removeLocalStorageItem(key);
        } else {
          setLocalStorageItem(key, JSON.stringify(value));
        }
      } catch (e) {
        console.warn(e);
      }
    },
    [key],
  );

  useEffect(() => {
    if (getLocalStorageItem(key) === null && typeof initialValue !== "undefined") {
      setLocalStorageItem(key, JSON.stringify(initialValue));
    }
  }, [key, initialValue]);

  return [parsed, setState] as [T, (value: T) => void];
};
