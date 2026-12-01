import fs from "node:fs";
import path from "node:path";

const IMAGE = /\.(png|webp|jpe?g|svg)$/i;

export function loadFigureIndex(): Set<string> {
  const root = path.join(process.cwd(), "public");
  const figures = path.join(root, "figures");
  const found = new Set<string>();

  const walk = (directory: string) => {
    if (!fs.existsSync(directory)) return;
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      if (entry.name.startsWith(".")) continue;
      const full = path.join(directory, entry.name);
      if (entry.isDirectory()) {
        walk(full);
        continue;
      }
      if (!IMAGE.test(entry.name)) continue;
      found.add(path.relative(root, full).split(path.sep).join("/"));
    }
  };

  walk(figures);
  return found;
}

export function figureSrc(file: string): string {
  return `/${file.split(path.sep).join("/")}`;
}
