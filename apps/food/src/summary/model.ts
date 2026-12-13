// The one model call, through Bedrock's Converse API: the same request shape
// for every model on Bedrock, so which model runs is configuration (MODEL_ID,
// MODEL_REGION), not code.
//
// Today: Qwen3 235B, on demand in Stockholm, chosen by the summary eval
// (apps/food/eval, landing-zone ADR 0017; DeepSeek V3.2 before it, ADR 0015).
// Open weights hosted by AWS in that region: the prompt stays in the EU and
// never reaches the model's publisher. Claude Haiku 5.5 gets evaluated once
// the account's quota for it isn't 0.
//
// The request itself (prompt, output schema, settings) is built in prompt.ts,
// shared with the eval.

import { BedrockRuntimeClient, ConverseCommand } from "@aws-sdk/client-bedrock-runtime";
import { TOOL_NAME, buildRequest } from "./prompt";
import type { SummaryContext } from "./schema";

export interface ModelResult {
  /** Which model answered, stored with the summary. */
  model_id: string;
  output: unknown;
  stop_reason: string | null;
  input_tokens: number;
  output_tokens: number;
}

export type InvokeModel = (ctx: SummaryContext) => Promise<ModelResult>;

export function bedrockModel(modelId: string, region: string): InvokeModel {
  const client = new BedrockRuntimeClient({ region, maxAttempts: 2 });
  return async (ctx) => {
    const res = await client.send(new ConverseCommand({ modelId, ...buildRequest(ctx) }), {
      abortSignal: AbortSignal.timeout(45_000),
    });
    const call = res.output?.message?.content?.find((b) => b.toolUse?.name === TOOL_NAME)?.toolUse;
    return {
      model_id: modelId,
      output: res.stopReason === "tool_use" ? (call?.input ?? null) : null,
      stop_reason: res.stopReason ?? null,
      input_tokens: res.usage?.inputTokens ?? 0,
      output_tokens: res.usage?.outputTokens ?? 0,
    };
  };
}
