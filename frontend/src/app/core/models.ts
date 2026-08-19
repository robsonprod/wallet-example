export interface Account {
  id: string;
  ownerName: string;
  balanceCents: number;
}

export type TransactionType = 'DEPOSIT' | 'WITHDRAW' | 'TRANSFER_OUT' | 'TRANSFER_IN';

export interface Transaction {
  id: string;
  accountId: string;
  type: TransactionType;
  amountCents: number;
  counterpartyAccountId: string | null;
  timestamp: number;
}

export interface ToolDescription {
  name: string;
  description: string;
}

export type AgentEvent =
  | { type: 'text'; content: string }
  | { type: 'tool_call'; name: string; args: Record<string, unknown> }
  | { type: 'tool_result'; name: string; result: string }
  | { type: 'done' };
