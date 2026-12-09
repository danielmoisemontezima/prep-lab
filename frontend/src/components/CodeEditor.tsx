import Editor, { type OnMount } from "@monaco-editor/react";
import { monacoTheme } from "../monaco";
import { useTheme } from "../theme";
import { Spinner } from "./ui";

export type EditorInstance = Parameters<OnMount>[0];

interface Props {
  value: string;
  onChange?: (v: string) => void;
  language?: string;
  readOnly?: boolean;
  fontSize?: number;
  onMount?: OnMount;
  height?: string | number;
  ariaLabel?: string;
}

/** Monaco editor: syntax highlighting, line numbers, auto-indent, bracket matching. */
export default function CodeEditor({ value, onChange, language = "c", readOnly, fontSize = 14, onMount, height = "100%", ariaLabel = "Code editor" }: Props) {
  const { theme } = useTheme();
  return (
    <Editor
      height={height}
      language={language}
      value={value}
      theme={monacoTheme(theme)}
      onChange={(v) => onChange?.(v ?? "")}
      onMount={onMount}
      loading={<Spinner />}
      options={{
        readOnly,
        fontSize,
        fontFamily: 'ui-monospace, "Cascadia Code", "JetBrains Mono", Consolas, "Liberation Mono", monospace',
        lineHeight: Math.round(fontSize * 1.55),
        minimap: { enabled: false },
        lineNumbers: "on",
        autoIndent: "full",
        formatOnType: true,
        tabSize: 4,
        insertSpaces: true,
        automaticLayout: true,
        scrollBeyondLastLine: false,
        smoothScrolling: true,
        cursorBlinking: "smooth",
        renderLineHighlight: "line",
        bracketPairColorization: { enabled: false },
        guides: { indentation: true },
        padding: { top: 10, bottom: 10 },
        lineNumbersMinChars: 3,
        overviewRulerLanes: 0,
        hideCursorInOverviewRuler: true,
        wordWrap: "off",
        ariaLabel,
        accessibilitySupport: "auto",
      }}
    />
  );
}
