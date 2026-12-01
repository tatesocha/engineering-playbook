import { grantCredits } from "../../../lib/credits";

// Stripe webhook
export async function POST(req: Request) {
  const event = await req.json();
  if (event.type === "checkout.session.completed") {
    await grantCredits(event.data.object.client_reference_id, 100);
  }
  return new Response("ok");
}
