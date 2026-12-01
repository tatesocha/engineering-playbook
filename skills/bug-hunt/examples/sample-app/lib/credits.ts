import { admin } from "./supabase";

export async function grantCredits(userId: string, amount: number) {
  await admin.rpc("add_credits", { user_id: userId, amount });
}

export async function spendCredit(userId: string) {
  const { data } = await admin.from("profiles").select("credits").eq("id", userId).single();
  if (!data || data.credits < 1) throw new Error("no credits");
  await admin.from("profiles").update({ credits: data.credits - 1 }).eq("id", userId);
}
