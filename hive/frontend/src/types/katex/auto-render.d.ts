declare module "katex/dist/contrib/auto-render" {
  /**
   * Options for the renderMathInElement function.
   * Extends from KaTeX rendering options.
   */
  export interface RenderMathInElementOptions extends KatexOptions {
    /**
     * A list of delimiters to look for math expressions.
     * Each delimiter includes a left and right delimiter, and a flag indicating whether it’s display mode.
     */
    delimiters?: {
      left: string;
      right: string;
      display: boolean;
    }[];

    /**
     * A CSS selector string to exclude certain elements from auto-rendering.
     * Matching elements will not be rendered as math.
     */
    ignoredTags?: string[];
  }

  /**
   * 
  /**
   * Renders math expressions inside a given HTML element.
   * @param element The element whose math expressions should be rendered.
   * @param options Optional configuration options.
   */
  // eslint-disable-next-line import/no-default-export
  export default function renderMathInElement(
    element: HTMLElement,
    options?: RenderMathInElementOptions,
  ): void;
}
