const PROV = {8:"N",9:"P",337:"D",1899:"M",15:"H",350:"A",386:"K",531:"R",73:"T",300:"U",207:"O",43:"Z",526:"C",258:"F",99:"S",235:"Y"};
async function tm(env, path) {
  const r = await fetch("https://api.themoviedb.org/3" + path, {headers: {Authorization: "Bearer " + env.TMDB_TOKEN.trim(), accept: "application/json"}, cf: {cacheTtl: 3600, cacheEverything: true}});
  if (!r.ok) throw new Error("tmdb " + r.status);
  return r.json();
}
async function build(env, id) {
  const d = await tm(env, "/movie/" + id + "?language=en-US&append_to_response=videos,watch/providers,credits,release_dates");
  const prov = (d["watch/providers"] || {}).results?.US || {};
  const flat = [].concat(prov.flatrate || [], prov.free || [], prov.ads || []);
  const sv = [], ot = [], rb = [];
  for (const p of flat) {
    const c = PROV[p.provider_id];
    if (c) { if (!sv.includes(c)) sv.push(c); } else if (!ot.includes(p.provider_name)) ot.push(p.provider_name);
  }
  for (const p of [].concat(prov.rent || [], prov.buy || [])) if (!rb.includes(p.provider_name)) rb.push(p.provider_name);
  let cr = "";
  for (const r of (d.release_dates?.results || [])) if (r.iso_3166_1 === "US") { for (const x of r.release_dates || []) if (x.certification) { cr = x.certification; break; } }
  const cred = d.credits || {};
  const vids = (d.videos?.results || []).filter(v => v.site === "YouTube" && v.type === "Trailer").sort((a, b) => (b.official ? 1 : 0) - (a.official ? 1 : 0) || (a.published_at < b.published_at ? -1 : 1));
  const cast = (cred.cast || []).map(c => c.name);
  return {
    id: d.id, t: d.title, y: parseInt((d.release_date || "0").slice(0, 4)) || 0, rt: d.runtime || 0,
    g: (d.genres || []).map(g => g.name).slice(0, 3), sv, sr: {}, c: [], rank: 0, wk: 0,
    pop: Math.round(d.popularity || 0), va: Math.round((d.vote_average || 0) * 10) / 10,
    syn: d.overview || "", yt: vids[0] ? vids[0].key : "", poster: d.poster_path || "",
    ot: ot.slice(0, 6), rb: rb.slice(0, 9), cr, wl: prov.link || "",
    dir: (cred.crew || []).filter(c => c.job === "Director").map(c => c.name).slice(0, 2),
    cast: cast.slice(0, 6), cs: cast.slice(6, 20), th: 0, x: 1
  };
}
export default {
  async fetch(req, env) {
    const h = {"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"GET,PUT,POST,OPTIONS","Access-Control-Allow-Headers":"content-type"};
    if (req.method === "OPTIONS") return new Response(null, {headers: h});
    const u = new URL(req.url), jh = {...h, "content-type": "application/json"};
    if (req.method === "GET" && u.pathname === "/t/search") {
      const q = (u.searchParams.get("q") || "").trim().slice(0, 80);
      if (q.length < 2 || !env.TMDB_TOKEN) return new Response("[]", {headers: jh});
      try {
        const s = await tm(env, "/search/movie?include_adult=false&language=en-US&query=" + encodeURIComponent(q));
        const ids = s.results.filter(r => r.poster_path || r.vote_count > 20).slice(0, 8).map(r => r.id);
        const all = await Promise.all(ids.map(i => build(env, i).catch(() => null)));
        return new Response(JSON.stringify(all.filter(Boolean)), {headers: jh});
      } catch (e) { return new Response("[]", {headers: jh}); }
    }
    if (req.method === "POST" && u.pathname === "/g/login") {
      try {
        const b = await req.json();
        const tk = String(b.token || ""), sid = String(b.sid || "");
        if (!/^[A-Za-z0-9._-]{20,3000}$/.test(tk) || !/^[A-Za-z0-9]{20,64}$/.test(sid)) return new Response("bad", {status: 400, headers: h});
        const r = await fetch("https://oauth2.googleapis.com/tokeninfo?id_token=" + encodeURIComponent(tk));
        if (!r.ok) return new Response("bad token", {status: 401, headers: h});
        const t = await r.json();
        if (t.aud !== (env.GOOGLE_CLIENT_ID || "740481118572-0m6hql9g3kuf72jl6871dha2tlf9v0ua.apps.googleusercontent.com") || !t.sub) return new Response("wrong app", {status: 401, headers: h});
        const key = "gmap:" + t.sub;
        let cur = await env.STORE.get(key);
        if (!cur) { cur = sid; await env.STORE.put(key, cur); }
        return new Response(JSON.stringify({sid: cur, email: t.email || ""}), {headers: jh});
      } catch (e) { return new Response("err", {status: 500, headers: h}); }
    }
    const mv = u.pathname.match(/^\/t\/movie\/(\d{1,9})$/);
    if (req.method === "GET" && mv) {
      try { return new Response(JSON.stringify(await build(env, mv[1])), {headers: jh}); }
      catch (e) { return new Response("null", {headers: jh}); }
    }
    const m = u.pathname.match(/^\/s\/([A-Za-z0-9]{20,70})$/);
    if (!m) return new Response("not found", {status: 404, headers: h});
    if (req.method === "GET") {
      const v = await env.STORE.get(m[1]);
      return new Response(v || "null", {headers: jh});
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
