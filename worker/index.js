// Horloge de la collecte et stockage des défis. Les scores se calculent dans la page.
import roster from '../players.json';

const TAGS = new Set(roster.map(p => p.tag.replace('#', '')));
const ROUNDS = new Set(['net', 'cr', 'sr', 'w', 'wr', 'n']);
const ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
const DAY = 86400, PENDING_DAYS = 7, MAX_OPEN = 5;
const now = () => Math.floor(Date.now() / 1000);

class Refused extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
const hash = async (tag, code) => {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${tag}:${code}`));
  return [...new Uint8Array(bytes)].map(b => b.toString(16).padStart(2, '0')).join('');
};
const newCode = () => {
  let code = '';
  while (code.length < 8) {
    const [n] = crypto.getRandomValues(new Uint8Array(1));
    if (n < 248) code += ALPHABET[n % ALPHABET.length]; // 248 = 8 x 31, tirage équitable
  }
  return code;
};
const checkTag = tag => { if (!TAGS.has(tag)) throw new Refused(400, 'Joueur inconnu.'); };

async function identify(db, body) {
  checkTag(body.tag);
  const row = await db.prepare('SELECT hash FROM players WHERE tag = ?').bind(body.tag).first();
  if (!row || row.hash !== await hash(body.tag, String(body.code || '').trim().toUpperCase()))
    throw new Refused(403, 'Code incorrect.');
  return body.tag;
}

async function claim(db, {tag}) {
  checkTag(tag);
  const code = newCode();
  const done = await db.prepare('INSERT OR IGNORE INTO players VALUES (?, ?, ?)').bind(tag, await hash(tag, code), now()).run();
  if (!done.meta.changes) throw new Refused(409, 'Ce joueur a déjà un code.');
  return {code};
}

async function create(db, body) {
  const a = await identify(db, body), {opponent: b, days, mode, rounds} = body;
  checkTag(b);
  if (a === b) throw new Refused(400, 'Choisis un autre joueur.');
  if (![3, 7].includes(days) || !['c', 't', 'd'].includes(mode)) throw new Refused(400, 'Réglage invalide.');
  if (!Array.isArray(rounds) || ![3, 5].includes(rounds.length) || new Set(rounds).size !== rounds.length || !rounds.every(r => ROUNDS.has(r)))
    throw new Refused(400, 'Choisis 3 ou 5 indicateurs.');
  const open = `(status = 'pending' AND created > ${now() - PENDING_DAYS * DAY} OR status = 'on' AND end > ${now()})`;
  const {n} = await db.prepare(`SELECT COUNT(*) n FROM duels WHERE ${open} AND (a = ?1 AND b = ?2 OR a = ?2 AND b = ?1)`).bind(a, b).first();
  if (n) throw new Refused(409, 'Un défi est déjà ouvert entre vous deux.');
  const mine = await db.prepare(`SELECT COUNT(*) n FROM duels WHERE ${open} AND a = ?`).bind(a).first();
  if (mine.n >= MAX_OPEN) throw new Refused(409, 'Tu as déjà 5 défis ouverts.');
  await db.prepare('INSERT INTO duels (a, b, days, mode, rounds, created) VALUES (?, ?, ?, ?, ?, ?)')
    .bind(a, b, days, mode, rounds.join(','), now()).run();
  return list(db);
}

async function answer(db, id, action, body) {
  const tag = await identify(db, body), t = now();
  const query = {
    accept: db.prepare("UPDATE duels SET status = 'on', start = ?1, end = ?1 + days * 86400 WHERE id = ?2 AND b = ?3 AND status = 'pending' AND created > ?4").bind(t, id, tag, t - PENDING_DAYS * DAY),
    refuse: db.prepare("UPDATE duels SET status = 'refused' WHERE id = ? AND b = ? AND status = 'pending'").bind(id, tag),
    cancel: db.prepare("UPDATE duels SET status = 'cancelled' WHERE id = ? AND a = ? AND status = 'pending'").bind(id, tag),
  }[action];
  if (!(await query.run()).meta.changes) throw new Refused(409, "Ce défi n'est plus disponible.");
  return list(db);
}

async function list(db) {
  const {results} = await db.prepare("SELECT * FROM duels WHERE status = 'on' OR status = 'pending' AND created > ? ORDER BY created DESC LIMIT 50").bind(now() - PENDING_DAYS * DAY).all();
  return {duels: results.map(d => ({...d, rounds: d.rounds.split(',')}))};
}

async function route(request, env) {
  const {pathname} = new URL(request.url);
  if (request.method === 'GET' && pathname === '/duels') return list(env.DB);
  if (request.method !== 'POST') throw new Refused(404, 'Introuvable.');
  const body = await request.json().catch(() => null);
  if (!body || typeof body !== 'object') throw new Refused(400, 'Requête invalide.');
  if (pathname === '/claim') return claim(env.DB, body);
  if (pathname === '/login') return {tag: await identify(env.DB, body)};
  if (pathname === '/duels') return create(env.DB, body);
  const match = pathname.match(/^\/duels\/(\d+)\/(accept|refuse|cancel)$/);
  if (match) return answer(env.DB, +match[1], match[2], body);
  throw new Refused(404, 'Introuvable.');
}

export default {
  async fetch(request, env) {
    const headers = {'Access-Control-Allow-Origin': env.ORIGIN, 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Allow-Methods': 'GET, POST', 'Cache-Control': 'no-store', Vary: 'Origin'};
    if (request.method === 'OPTIONS') return new Response(null, {headers});
    try {
      return Response.json(await route(request, env), {headers});
    } catch (err) {
      if (!(err instanceof Refused)) console.error(err);
      return Response.json({error: err instanceof Refused ? err.message : 'Erreur du serveur, réessaie.'}, {status: err.status || 500, headers});
    }
  },
  async scheduled(event, env) {
    if (!env.GH_TOKEN) return console.log('GH_TOKEN absent : collecte non lancée.');
    const res = await fetch(`https://api.github.com/repos/${env.REPO}/actions/workflows/collect.yml/dispatches`, {
      method: 'POST', body: JSON.stringify({ref: 'main'}),
      headers: {Authorization: `Bearer ${env.GH_TOKEN}`, Accept: 'application/vnd.github+json', 'User-Agent': 'clash-stats'},
    });
    if (!res.ok) throw new Error(`GitHub a répondu ${res.status}`);
  },
};
