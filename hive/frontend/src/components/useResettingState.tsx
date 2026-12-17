import { Dispatch, SetStateAction, useEffect, useRef, useState } from "react";

export const useResettingState = <T,>(
  initialState: T,
): [T, Dispatch<SetStateAction<T>>] => {
  const [state, setState] = useState(initialState);
  const stateRef = useRef(initialState);

  useEffect(() => {
    if (JSON.stringify(initialState) != JSON.stringify(stateRef.current)) {
      stateRef.current = initialState;
      setState(initialState);
    }
  }, [initialState]);

  return [state, setState];
};
