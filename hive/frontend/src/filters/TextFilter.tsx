import { ReactElement, ReactNode, useMemo } from "react";

import { ObjectSelect } from "src/components/ObjectSelect";

export const TextFilter = <T,>({
  text,
  setText,
  options,
  label,
  name,
  customRender,
  iconRender,
  objectToString,
  hideTagName = false,
}: {
  text: T[];
  setText: (object: T[]) => void;
  options: T[];
  label: string;
  name: string;
  customRender?: (option: T) => ReactNode;
  iconRender?: (option: T) => ReactElement;
  objectToString?: (object: { id: string; name: T }) => string;
  hideTagName?: boolean;
}) => {
  const objects = useMemo(
    () => options.map((o) => ({ id: o as string, name: o })),
    [options],
  );
  const texts = useMemo(
    () => text.map((t) => ({ id: t as string, name: t })),
    [text],
  );

  return (
    <ObjectSelect
      objects={objects}
      objectToString={objectToString ?? ((option) => option.name as string)}
      label={label}
      name={name}
      value={texts}
      setValue={(value) => {
        setText(value.map((v) => v.name));
      }}
      multiple
      customRender={customRender ? (v) => customRender(v.name) : undefined}
      iconRender={iconRender ? (v) => iconRender(v.name) : undefined}
      hideTagName={hideTagName}
    />
  );
};
