import type {
  LLMProvider,
  LLMRequest,
  LLMResponse,
} from "./provider";

export class MockProvider implements LLMProvider {
  readonly name = "mock";

  async generate(
    request: LLMRequest,
    signal?: AbortSignal
  ): Promise<LLMResponse> {

    // Respect cancellation requests.
    signal?.throwIfAborted();

    const lastMessage =
      request.messages[request.messages.length - 1];

    // Validate that a user message exists.
    if (!lastMessage || lastMessage.role !== "user") {
      throw new Error("Expected a user message.");
    }

    // Return a predictable response for development.
    return {
      content: "Mock response: AI infrastructure is working.",
      model: "mock-v1",

      // No real token consumption.
      usage: null,
    };
  }
}