import { userClient } from "../../../lib/supabase";
import { requireUser } from "../../../lib/session";

export async function GET(req: Request) {
  const { token } = await requireUser(req);
  const { data } = await userClient(token).from("notes").select("id,title");
  return Response.json(data);
}
