// A provider-independent message format.
export interface LLMMessage {
  role: "user" | "assistant";
  content: string;
}

// Everything required to generate a response.
export interface LLMRequest {
  systemInstruction: string;
  messages: LLMMessage[];
  maxOutputTokens: number;
}

// Metadata for monitoring token consumption.
export interface TokenUsage {
  inputTokens: number;
  outputTokens: number;
}

// A normalized response from any LLM provider.
export interface LLMResponse {
  content: string;
  model: string;
  usage: TokenUsage | null;
}

// Every LLM provider must implement this contract.
export interface LLMProvider {
  readonly name: string;

  generate(
    request: LLMRequest,
    signal?: AbortSignal
  ): Promise<LLMResponse>;
}