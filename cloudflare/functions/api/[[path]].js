/* Cloudflare Pages Function: proxy /api/* to the live VPS API.
 *
 * Same-origin from the browser's point of view; upstream is
 * `${env.API_ORIGIN || "https://resilyx-api.elbedwehy.tech"}` + path + query.
 * Streams the response body back unbuffered (the council endpoint is NDJSON).
 */

const DEFAULT_ORIGIN = "https://resilyx-api.elbedwehy.tech";

export async function onRequest(context) {
  const { request, env } = context;
  const origin = String(
    (env && env.API_ORIGIN) || DEFAULT_ORIGIN,
  ).replace(/\/+$/, "");
  const url = new URL(request.url);
  const target = origin + url.pathname + url.search;

  const clientIp =
    request.headers.get("CF-Connecting-IP") ||
    request.headers.get("X-Forwarded-For") ||
    "";

  const outHeaders = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) outHeaders.set("content-type", contentType);
  const accept = request.headers.get("accept");
  if (accept) outHeaders.set("accept", accept);
  if (clientIp) {
    outHeaders.set("X-Forwarded-For", clientIp);
    outHeaders.set("X-Real-IP", clientIp);
  }
  // Never forward cookies; add the shared secret only when configured.
  if (env && env.PROXY_SECRET) {
    outHeaders.set("X-Resilyx-Proxy", String(env.PROXY_SECRET));
  }

  const method = request.method.toUpperCase();
  const init = { method, headers: outHeaders, redirect: "manual" };
  if (method !== "GET" && method !== "HEAD") {
    init.body = request.body;
    // Required by the workers runtime when the body is a stream.
    init.duplex = "half";
  }

  let upstream;
  try {
    upstream = await fetch(target, init);
  } catch (_err) {
    return Response.json({ detail: "api_unavailable" }, { status: 502 });
  }

  const resHeaders = new Headers();
  const upstreamContentType = upstream.headers.get("content-type");
  if (upstreamContentType) resHeaders.set("content-type", upstreamContentType);
  resHeaders.set("Cache-Control", "no-store");

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: resHeaders,
  });
}
