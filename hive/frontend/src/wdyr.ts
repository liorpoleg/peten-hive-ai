if (import.meta.env.DEV && import.meta.env.HIVE_RUN_WITH_WDYR == "True") {
  const whyDidYouRender = await import("@welldone-software/why-did-you-render");
  const React = await import("react");

  whyDidYouRender.default(React.default, {
    trackAllPureComponents: true,
    logOnDifferentValues: true,
    trackHooks: true,
  });
}
