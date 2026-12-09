/**
 * Monaco (the VS Code editor) bundled locally - no CDN, works offline.
 * Only the core editor features and the languages we teach are included.
 */
import * as monaco from "monaco-editor/editor/editor.api";
import "monaco-editor/features/register.all";
import "monaco-editor/languages/definitions/cpp/register";
import "monaco-editor/languages/definitions/python/register";
import "monaco-editor/languages/definitions/java/register";
import EditorWorker from "monaco-editor/editor/editor.worker?worker";
import { loader } from "@monaco-editor/react";

(self as unknown as { MonacoEnvironment: unknown }).MonacoEnvironment = {
  getWorker: () => new EditorWorker(),
};

// Colours mirror the app's light/dark design tokens (--ed-* in styles.css).
monaco.editor.defineTheme("prepitd-dark", {
  base: "vs-dark",
  inherit: true,
  rules: [
    { token: "comment", foreground: "6b7891", fontStyle: "italic" },
    { token: "keyword", foreground: "c792ea", fontStyle: "bold" },
    { token: "string", foreground: "a5e075" },
    { token: "number", foreground: "f2a35e" },
    { token: "type", foreground: "5fd7d7" },
    { token: "identifier", foreground: "e4e9f2" },
  ],
  colors: {
    "editor.background": "#121821",
    "editor.foreground": "#e4e9f2",
    "editor.lineHighlightBackground": "#171e29",
    "editor.lineHighlightBorder": "#00000000",
    "editorLineNumber.foreground": "#98a4b8",
    "editorLineNumber.activeForeground": "#e4e9f2",
    "editorGutter.background": "#171e29",
    "editor.selectionBackground": "#5b8fff59",
    "editorCursor.foreground": "#e4e9f2",
    "editorIndentGuide.background1": "#2c3747",
  },
});
monaco.editor.defineTheme("prepitd-light", {
  base: "vs",
  inherit: true,
  rules: [
    { token: "comment", foreground: "7a8599", fontStyle: "italic" },
    { token: "keyword", foreground: "8a2bd6", fontStyle: "bold" },
    { token: "string", foreground: "0b7a3e" },
    { token: "number", foreground: "b35900" },
    { token: "type", foreground: "0b7f8c" },
    { token: "identifier", foreground: "1b2333" },
  ],
  colors: {
    "editor.background": "#fbfcfe",
    "editor.foreground": "#1b2333",
    "editor.lineHighlightBackground": "#eef1f780",
    "editor.lineHighlightBorder": "#00000000",
    "editorLineNumber.foreground": "#5d6880",
    "editorLineNumber.activeForeground": "#1b2333",
    "editorGutter.background": "#eef1f7",
    "editor.selectionBackground": "#2f6fed59",
    "editorCursor.foreground": "#1b2333",
    "editorIndentGuide.background1": "#d9dee8",
  },
});

loader.config({ monaco });

export { monaco };
export const monacoTheme = (theme: "dark" | "light") => (theme === "dark" ? "prepitd-dark" : "prepitd-light");
