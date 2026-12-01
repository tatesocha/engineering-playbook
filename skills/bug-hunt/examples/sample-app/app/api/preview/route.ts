import { requireUser } from "../../../lib/session";

export async function POST(req: Request) {
  await requireUser(req);
  const body = await req.json();
  const res = await fetch(body.url, { headers: { Authorization: `Bearer ${process.env.PREVIEW_API_KEY}` } });
  return new Response(await res.text());
}
