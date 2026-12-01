import { admin } from "./supabase";

export async function requireUser(req: Request) {
  const token = (req.headers.get("authorization") || "").replace("Bearer ", "");
  const { data, error } = await admin.auth.getUser(token);
  if (error || !data.user) throw new Response("unauthorized", { status: 401 });
  return { user: data.user, token };
}
