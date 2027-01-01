import type { Note } from "./types.ts";

export type EvalResult = { ok: true; value: number } | { ok: false; error: string };

export function evaluateExpression(input: string): EvalResult {
  const src = input.trim();
  if (!src || src.length > 64) return { ok: false, error: "expression is empty or too long" };
  if (!/^[\d.+\-*/()\s]+$/.test(src)) return { ok: false, error: "expression contains unsupported characters" };
  const compact = src.replace(/\s+/g, "");
  let index = 0;

  const peek = () => compact[index];

  function parseExpression(): number {
    let value = parseTerm();
    while (peek() === "+" || peek() === "-") {
      const op = compact[index++];
      const right = parseTerm();
      value = op === "+" ? value + right : value - right;
    }
    return value;
  }

  function parseTerm(): number {
    let value = parseFactor();
    while (peek() === "*" || peek() === "/") {
      const op = compact[index++];
      const right = parseFactor();
      if (op === "/" && right === 0) throw new Error("division by zero");
      value = op === "*" ? value * right : value / right;
    }
    return value;
  }

  function parseFactor(): number {
    if (peek() === "+" || peek() === "-") {
      const sign = compact[index++] === "-" ? -1 : 1;
      return sign * parseFactor();
    }
    if (peek() === "(") {
      index += 1;
      const value = parseExpression();
      if (compact[index++] !== ")") throw new Error("unbalanced parentheses");
      return value;
    }
    const start = index;
    while (peek() && /[\d.]/.test(peek())) index += 1;
    if (start === index) throw new Error("expected a number");
    const value = Number(compact.slice(start, index));
    if (!Number.isFinite(value)) throw new Error("invalid number");
    return value;
  }

  try {
    const value = parseExpression();
    if (index !== compact.length) return { ok: false, error: "expression did not parse completely" };
    return { ok: true, value };
  } catch (error) {
    return { ok: false, error: error instanceof Error ? error.message : "expression rejected" };
  }
}

export function extractExpression(goal: string): string | null {
  const match = goal.match(/[0-9()][0-9+\-*/().\s]{0,80}[0-9)]/);
  if (!match) return null;
  const candidate = match[0].trim();
  if (!/[+\-*/]/.test(candidate)) return null;
  return evaluateExpression(candidate).ok ? candidate : null;
}

export function searchNotes(notes: Note[], sessionId: string, query: string): Note[] {
  const needle = query.trim().toLowerCase();
  if (!needle) return [];
  return notes.filter(
    (note) => note.sessionId === sessionId && note.body.toLowerCase().includes(needle),
  );
}
