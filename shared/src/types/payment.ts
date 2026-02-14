// ============================================
// Payment Types
// ============================================

export interface PaymentIntent {
  id: string;
  clientSecret: string;
  amount: number;
  currency: string;
  status: PaymentStatus;
}

export enum PaymentStatus {
  PENDING = 'PENDING',
  PROCESSING = 'PROCESSING',
  COMPLETED = 'COMPLETED',
  FAILED = 'FAILED',
  REFUNDED = 'REFUNDED',
  CANCELLED = 'CANCELLED',
}

export interface Purchase {
  id: string;
  userId: string;
  agentId: string;
  stripePaymentId: string;
  amount: number;
  platformFee: number;
  developerPayout: number;
  currency: string;
  status: PaymentStatus;
  createdAt: string;
}

export interface DeveloperPayout {
  id: string;
  developerId: string;
  amount: number;
  currency: string;
  status: PayoutStatus;
  stripeTransferId?: string;
  createdAt: string;
  completedAt?: string;
}

export enum PayoutStatus {
  PENDING = 'PENDING',
  PROCESSING = 'PROCESSING',
  COMPLETED = 'COMPLETED',
  FAILED = 'FAILED',
}

export interface CheckoutRequest {
  agentId: string;
  pricingModel: string;
}

export interface CheckoutResponse {
  sessionId: string;
  url: string;
}

export interface DeveloperEarnings {
  totalEarnings: number;
  pendingPayout: number;
  thisMonth: number;
  lastMonth: number;
  transactions: Purchase[];
}

export interface SubscriptionInfo {
  id: string;
  agentId: string;
  status: 'active' | 'cancelled' | 'past_due' | 'expired';
  currentPeriodStart: string;
  currentPeriodEnd: string;
  cancelAtPeriodEnd: boolean;
}
