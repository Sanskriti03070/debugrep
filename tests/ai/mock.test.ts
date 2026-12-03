import { test } from "node:test";
import assert from "node:assert/strict";

import { MockProvider } from "../../src/lib/ai/providers/mock.ts";
import type { LLMRequest } from "../../src/lib/ai/providers/provider.ts";

const provider = new MockProvider();

const validRequest: LLMRequest = {
  systemInstruction: "You are a guarded coding assistant.",
  messages: [
    {
      role: "user",
      content: "Explain this class.",
    },
  ],
  maxOutputTokens: 256,
};

// Test 1: Valid requests should produce a response.
test("returns a valid mock response", async () => {
  const response = await provider.generate(validRequest);

  assert.equal(response.model, "mock-v1");
  assert.equal(response.usage, null);
  assert.equal(
    response.content,
    "Mock response: AI infrastructure is working."
  );
});

// Test 2: Empty conversations should be rejected.
test("rejects empty message history", async () => {
  await assert.rejects(
    provider.generate({
      ...validRequest,
      messages: [],
    }),
    /Expected a user message/
  );
});

// Test 3: Conversations must end with a user message.
test("rejects invalid final message role", async () => {
  await assert.rejects(
    provider.generate({
      ...validRequest,
      messages: [
        { role: "assistant", content: "Hello" },
      ],
    }),
    /Expected a user message/
  );
});

// Test 4: Cancelled requests should not proceed.
test("respects request cancellation", async () => {
  const controller = new AbortController();
  controller.abort();

  await assert.rejects(
    provider.generate(validRequest, controller.signal),
    { name: "AbortError" }
  );
});