import { admin } from "../../../../lib/supabase";
import { requireUser } from "../../../../lib/session";

export async function GET(req: Request, { params }: { params: { id: string } }) {
  await requireUser(req);
  const { data } = await admin.from("notes").select("*").eq("id", params.id).single();
  return Response.json(data);
}
