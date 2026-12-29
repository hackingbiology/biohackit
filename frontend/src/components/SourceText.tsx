// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { ReactNode } from "react";
import { blocks } from "@/lib/markdown-blocks";

// Text written by an outside source: React escapes it, tags are dropped, and only https links
// are links. Nothing here sets HTML.
const TAG = /<\/?[a-zA-Z][^<>]*>|<!--[\s\S]*?-->/g;
const INLINE = /\[([^\]]+)\]\((https:\/\/[^\s)]+)\)|\*\*([^*]+)\*\*/g;
const PIPE = ""; // stands for an escaped pipe while the tables are split

function inline(text: string): ReactNode[] {
  const out: ReactNode[] = [];
  let from = 0;
  for (const m of text.matchAll(INLINE)) {
    out.push(text.slice(from, m.index));
    out.push(
      m[2] ? (
        <a key={m.index} href={m[2]} rel="noopener noreferrer" className="underline">
          {m[1]}
        </a>
      ) : (
        <strong key={m.index}>{m[3]}</strong>
      ),
    );
    from = m.index + m[0].length;
  }
  out.push(text.slice(from));
  return out;
}

export function SourceText({ text, label }: { text: string; label: string }) {
  const clean = text
    .replace(TAG, "")
    .replaceAll("\\|", PIPE)
    // A heading is a block of its own, also when no blank line surrounds it.
    .replace(/^#{1,6} .+$/gm, "\n$&\n");
  const show = (t: string) => inline(t.replaceAll(PIPE, "|"));
  return (
    <div lang="en" className="space-y-3 break-words">
      {blocks(clean).map((b, i) => {
        if (b.kind === "list") {
          return (
            <ul key={i} className="list-disc space-y-2 pl-5">
              {b.items.map((item, k) => (
                <li key={k}>{show(item)}</li>
              ))}
            </ul>
          );
        }
        if (b.kind === "table") {
          return (
            <div key={i} className="overflow-x-auto" role="region" aria-label={`${label}: ${b.head.join(", ")} (${i + 1})`} tabIndex={0}>
              <table className="w-full min-w-[40rem] border-collapse text-left text-sm">
                <thead>
                  <tr>
                    {b.head.map((h, k) => (
                      <th key={k} scope="col" className="p-2">
                        {show(h)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {b.rows.map((r, k) => (
                    <tr key={k} className="border-t align-top">
                      {r.map((c, n) => (
                        <td key={n} className="p-2">
                          {show(c)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        }
        const heading = /^#{1,6} (.+)$/.exec(b.text);
        if (heading) {
          return (
            <p key={i} className="font-semibold">
              {show(heading[1])}
            </p>
          );
        }
        return <p key={i}>{show(b.text)}</p>;
      })}
    </div>
  );
}
