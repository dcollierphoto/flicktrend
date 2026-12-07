export default {
  async fetch(req, env) {
    const h = {"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"GET,PUT,OPTIONS","Access-Control-Allow-Headers":"content-type"};
    if (req.method === "OPTIONS") return new Response(null, {headers: h});
    const m = new URL(req.url).pathname.match(/^\/s\/([A-Za-z0-9]{20,70})$/);
    if (!m) return new Response("not found", {status: 404, headers: h});
    if (req.method === "GET") {
      const v = await env.STORE.get(m[1]);
      return new Response(v || "null", {headers: {...h, "content-type": "application/json"}});
    }
    if (req.method === "PUT") {
      const b = await req.text();
      if (b.length > 300000) return new Response("too big", {status: 413, headers: h});
      try { JSON.parse(b); } catch (e) { return new Response("bad", {status: 400, headers: h}); }
      await env.STORE.put(m[1], b);
      return new Response("ok", {headers: h});
    }
    return new Response("no", {status: 405, headers: h});
  }
};
