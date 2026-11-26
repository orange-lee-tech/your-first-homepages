import { createReadStream } from "node:fs";
import { cp, mkdir, readdir, realpath, rm, stat } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, isAbsolute, relative, resolve, sep } from "node:path";
import { pipeline } from "node:stream/promises";

const outputDir = resolve("out");
const host = "127.0.0.1";
const port = Number(process.env.PORT ?? 8000);

await rm(outputDir, { recursive: true, force: true });
await mkdir(outputDir);
const pages = (await readdir(".", { withFileTypes: true }))
  .filter((entry) => entry.isFile() && entry.name.endsWith(".html"))
  .map((entry) => entry.name);
for (const entry of [...pages, "LICENSE", "content/generated", "contents", "posts", "static"]) {
  await cp(entry, resolve(outputDir, entry), { recursive: true });
}
const root = await realpath(outputDir);

const contentTypes = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".md": "text/plain; charset=utf-8",
  ".yml": "text/plain; charset=utf-8",
  ".yaml": "text/plain; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".webp": "image/webp",
  ".avif": "image/avif",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
  ".pdf": "application/pdf",
};

function isWithinRoot(file) {
  const path = relative(root, file);
  return !isAbsolute(path) && path !== ".." && !path.startsWith(".." + sep);
}

const server = createServer(async (request, response) => {
  if (request.method !== "GET" && request.method !== "HEAD") {
    response.writeHead(405, { Allow: "GET, HEAD" }).end();
    return;
  }

  try {
    const pathname = decodeURIComponent(new URL(request.url, "http://127.0.0.1").pathname);
    const candidate = resolve(root, "." + (pathname === "/" ? "/index.html" : pathname));
    if (!isWithinRoot(candidate)) {
      response.writeHead(404).end("Not found");
      return;
    }

    const file = await realpath(candidate);
    if (!isWithinRoot(file) || !(await stat(file)).isFile()) {
      response.writeHead(404).end("Not found");
      return;
    }

    const contentType = contentTypes[extname(file).toLowerCase()]
      ?? (file.endsWith(sep + "LICENSE") ? "text/plain; charset=utf-8" : "application/octet-stream");
    response.writeHead(200, { "Content-Type": contentType, "Cache-Control": "no-store" });
    if (request.method === "HEAD") response.end();
    else await pipeline(createReadStream(file), response);
  } catch (error) {
    if (!response.headersSent) {
      const status = error instanceof URIError ? 400 : error.code === "ENOENT" ? 404 : 500;
      response.writeHead(status).end();
    } else {
      response.destroy();
    }
  }
});

server.on("error", (error) => {
  console.error(error.code === "EADDRINUSE" ? `端口 ${port} 已被占用，请关闭占用该端口的程序后重试。` : error);
  process.exitCode = 1;
});
server.listen(port, host, () => {
  console.log("已生成 out/index.html");
  console.log(`本地预览 http://${host}:${server.address().port}/`);
});
