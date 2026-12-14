import { existsSync } from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath } from "node:url";

const build = new URL("../../.test-build/", import.meta.url);

function compiled(url) {
  for (const candidate of [`${url.href}.js`, `${url.href}/index.js`]) {
    if (existsSync(fileURLToPath(candidate))) return candidate;
  }
  return url.href;
}

registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier === "next/image") {
      return nextResolve(new URL("./next-image.mjs", import.meta.url).href, context);
    }
    if (specifier.startsWith("@/")) {
      return nextResolve(compiled(new URL(specifier.slice(2), build)), context);
    }
    const relative = specifier.startsWith("./") || specifier.startsWith("../");
    if (relative && context.parentURL?.startsWith(build.href) && !/\.(c|m)?js$|\.json$/.test(specifier)) {
      return nextResolve(compiled(new URL(specifier, context.parentURL)), context);
    }
    try {
      return nextResolve(specifier, context);
    } catch (error) {
      const bareSubpath = /^(@[^/]+\/)?[^./@][^/]*\/.+/.test(specifier) && !/\.(c|m)?js$/.test(specifier);
      if (error?.code !== "ERR_MODULE_NOT_FOUND" || !bareSubpath) throw error;
      return nextResolve(`${specifier}.js`, context);
    }
  },
});

globalThis.fetch = () => Promise.reject(new Error("Network access is disabled in tests"));
