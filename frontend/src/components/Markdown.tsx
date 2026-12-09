import DOMPurify from "dompurify";
import { marked } from "marked";
import { useEffect, useMemo, useRef } from "react";
import { monaco } from "../monaco";

marked.setOptions({ gfm: true, breaks: false });

/** Sanitised markdown with C syntax highlighting (via Monaco's tokenizer) in code blocks. */
export default function Markdown({ text, className = "" }: { text: string; className?: string }) {
  const html = useMemo(() => DOMPurify.sanitize(marked.parse(text || "", { async: false }) as string), [text]);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = ref.current;
    if (!root) return;
    root.querySelectorAll("pre code").forEach((el) => {
      const code = el as HTMLElement;
      const lang = code.className.match(/language-(\w+)/)?.[1] ?? "c";
      const source = code.textContent ?? "";
      monaco.editor.colorize(source, ["c", "cpp", "python", "java"].includes(lang) ? lang : "c", { tabSize: 4 }).then((colored) => {
        if (code.isConnected && code.textContent === source) code.innerHTML = DOMPurify.sanitize(colored);
      });
    });
  }, [html]);

  return <div ref={ref} className={`md ${className}`} dangerouslySetInnerHTML={{ __html: html }} />;
}
