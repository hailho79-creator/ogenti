import Stripe from 'stripe';
import prisma from '../models';
import { config } from '../config';
import { NotFoundError, BadRequestError, AppError } from '../middleware/errorHandler';
import { logger } from '../utils/logger';

// Lazy Stripe initialization
let _stripe: Stripe | null = null;
function getStripe(): Stripe {
  if (!_stripe) {
    if (!config.stripe.secretKey) {
      throw new AppError('Stripe is not configured. Set STRIPE_SECRET_KEY.', 500, 'STRIPE_NOT_CONFIGURED');
    }
    _stripe = new Stripe(config.stripe.secretKey, { apiVersion: '2023-10-16' as any });
  }
  return _stripe;
}
const stripe = new Proxy({} as Stripe, {
  get(_target, prop) {
    return (getStripe() as any)[prop];
  },
});

// ============================================
// Subscription Tier Configuration
// ============================================

export interface SubscriptionTier {
  id: string;
  name: string;
  nameKo: string;
  description: string;
  descriptionKo: string;
  monthlyPrice: number;
  annualPrice: number; // total per year
  annualMonthly: number; // monthly equivalent when paying annually
  executionsLimit: number; // max executions per billing period
  features: string[];
  featuresKo: string[];
  highlight?: boolean;
}

export const SUBSCRIPTION_TIERS: SubscriptionTier[] = [
  // ── Apex tier (ANCHOR / DECOY) ──────────────────────────────
  // Exists primarily to make Pro look like a bargain.
  // Shown first to set a high price anchor in the user's mind.
  {
    id: 'APEX',
    name: 'Apex',
    nameKo: '에이펙스',
    description: 'The ultimate AI experience — unlimited everything',
    descriptionKo: '궁극의 AI 경험 — 모든 것이 무제한',
    monthlyPrice: 39.99,
    annualPrice: 383.88, // $31.99/mo
    annualMonthly: 31.99,
    executionsLimit: -1, // unlimited
    features: [
      'Claim ALL agents at $0',
      'Unlimited executions',
      'Unlimited execution time',
      'Highest priority queue',
      'API access',
      'Dedicated 1:1 support',
      'Custom agent deployment',
      'Early access to new features',
    ],
    featuresKo: [
      '모든 에이전트 $0 해금',
      '무제한 실행',
      '무제한 실행 시간',
      '최고 우선순위 큐',
      'API 접근',
      '전담 1:1 지원',
      '커스텀 에이전트 배포',
      '신기능 조기 접근',
    ],
  },
  // ── Pro tier (TARGET) ───────────────────────────────────────
  // The tier we actually WANT users to buy.
  // Highlighted as "Most Popular" / "Best Value".
  {
    id: 'PRO',
    name: 'Pro',
    nameKo: '프로',
    description: 'The sweet spot — everything you need at the best price',
    descriptionKo: '최적의 선택 — 합리적인 가격에 필요한 모든 것',
    monthlyPrice: 14.99,
    annualPrice: 143.88, // $11.99/mo
    annualMonthly: 11.99,
    executionsLimit: 300,
    highlight: true,
    features: [
      'Claim ALL agents at $0 (including premium)',
      '300 executions per month',
      'Priority execution queue',
      'Extended execution time (10 min)',
      'Priority support',
      'Advanced analytics',
    ],
    featuresKo: [
      '모든 에이전트 $0 해금 (프리미엄 포함)',
      '월 300회 실행',
      '우선 실행 큐',
      '연장 실행 시간 (10분)',
      '우선 지원',
      '고급 분석',
    ],
  },
  // ── Starter tier (REAL VALUE for $4.99) ───────────────────────
  // Offers tangible benefits over free users.
  {
    id: 'STARTER',
    name: 'Starter',
    nameKo: '스타터',
    description: 'Unlock every agent at $0 + enhanced limits',
    descriptionKo: '모든 에이전트 $0 해금 + 향상된 한도',
    monthlyPrice: 4.99,
    annualPrice: 47.88, // $3.99/mo
    annualMonthly: 3.99,
    executionsLimit: 50,
    features: [
      'Claim ALL marketplace agents at $0',
      '50 executions per month',
      'Extended execution time (5 min)',
      'Standard priority queue',
      'Execution history & basic analytics',
      'Email support',
    ],
    featuresKo: [
      '모든 마켓플레이스 에이전트 $0 해금',
      '월 50회 실행',
      '연장 실행 시간 (5분)',
      '일반 우선순위 큐',
      '실행 기록 및 기본 분석',
      '이메일 지원',
    ],
  },
];

function getTier(tierId: string): SubscriptionTier {
  // Backward compat: ENTERPRISE → APEX
  const normalizedId = tierId === 'ENTERPRISE' ? 'APEX' : tierId;
  const tier = SUBSCRIPTION_TIERS.find((t) => t.id === normalizedId);
  if (!tier) throw new BadRequestError(`Invalid subscription tier: ${tierId}`);
  return tier;
}

// ============================================
// Service
// ============================================

export class SubscriptionService {
  /** Get all available subscription tiers */
  getTiers() {
    return SUBSCRIPTION_TIERS;
  }

  /** Get user's active subscription (or null) */
  async getUserSubscription(userId: string) {
    const sub = await prisma.subscription.findUnique({ where: { userId } });
    if (!sub) return null;

    // Check if expired
    if (sub.status === 'ACTIVE' && new Date() > sub.currentPeriodEnd) {
      // If cancel at period end, mark expired
      if (sub.cancelAtPeriodEnd) {
        await prisma.subscription.update({
          where: { id: sub.id },
          data: { status: 'EXPIRED' },
        });
        return { ...sub, status: 'EXPIRED' };
      }
      // Otherwise attempt renewal via Stripe (handled by webhook)
    }

    const tier = SUBSCRIPTION_TIERS.find((t) => t.id === sub.tier);
    return {
      ...sub,
      tierInfo: tier || null,
    };
  }

  /** Check if the user has an active subscription */
  async hasActiveSubscription(userId: string): Promise<boolean> {
    const sub = await prisma.subscription.findUnique({ where: { userId } });
    if (!sub) return false;
    return sub.status === 'ACTIVE' && new Date() <= sub.currentPeriodEnd;
  }

  /** Check if user has remaining executions for this period */
  async canExecute(userId: string): Promise<{ allowed: boolean; reason?: string; remaining?: number }> {
    const sub = await prisma.subscription.findUnique({ where: { userId } });

    // No subscription — check for active premium trial
    if (!sub || sub.status !== 'ACTIVE' || new Date() > sub.currentPeriodEnd) {
      const trial = await prisma.premiumTrial.findUnique({ where: { userId } });
      if (trial && trial.status === 'ACTIVE' && new Date() <= trial.expiresAt) {
        // Trial grants unlimited executions (Apex tier)
        return { allowed: true, remaining: -1 };
      }
      return { allowed: true, reason: 'no_subscription' };
    }

    const tier = getTier(sub.tier);
    // Unlimited
    if (tier.executionsLimit === -1) {
      return { allowed: true, remaining: -1 };
    }

    if (sub.executionsUsed >= tier.executionsLimit) {
      return {
        allowed: false,
        reason: `이번 달 실행 한도(${tier.executionsLimit}회)를 초과했습니다. 구독을 업그레이드하세요.`,
        remaining: 0,
      };
    }

    return { allowed: true, remaining: tier.executionsLimit - sub.executionsUsed };
  }

  /** Increment execution count after a successful execution start */
  async incrementExecution(userId: string) {
    const sub = await prisma.subscription.findUnique({ where: { userId } });
    if (!sub || sub.status !== 'ACTIVE') return;

    await prisma.subscription.update({
      where: { id: sub.id },
      data: { executionsUsed: { increment: 1 } },
    });
  }

  // ============================================
  // Subscription Revenue Sharing
  // ============================================
  // Model: subscription revenue = 25% platform + 75% developer pool
  // The 75% pool is distributed to developers proportionally by agent execution count.

  /**
   * Record an agent execution for a subscription user.
   * Call this when a subscriber starts an execution with a specific agent.
   */
  async trackAgentUsage(userId: string, agentId: string, developerId: string, executionTimeMs: number = 0) {
    const sub = await prisma.subscription.findUnique({ where: { userId } });
    if (!sub || sub.status !== 'ACTIVE') return;

    await prisma.subscriptionUsage.upsert({
      where: {
        subscriptionId_agentId_periodStart: {
          subscriptionId: sub.id,
          agentId,
          periodStart: sub.currentPeriodStart,
        },
      },
      create: {
        subscriptionId: sub.id,
        userId,
        agentId,
        developerId,
        executionCount: 1,
        executionTimeMs,
        periodStart: sub.currentPeriodStart,
        periodEnd: sub.currentPeriodEnd,
      },
      update: {
        executionCount: { increment: 1 },
        executionTimeMs: { increment: executionTimeMs },
      },
    });
  }

  /**
   * Distribute subscription revenue to developers at period renewal.
   * Called when invoice.paid webhook fires for a subscription renewal.
   *
   * Revenue model:
   *   subscriptionPrice * 25% → platform
   *   subscriptionPrice * 75% → developer pool
   *   developer pool distributed by (agent execution count / total execution count)
   */
  async distributeRevenue(subscriptionId: string) {
    const sub = await prisma.subscription.findFirst({
      where: { stripeSubscriptionId: subscriptionId },
    });
    if (!sub) return;

    const actualPrice = sub.billingCycle === 'ANNUAL'
      ? sub.monthlyPrice // Already the monthly equivalent for annual
      : sub.monthlyPrice;

    const platformPercent = config.stripe.subscriptionPlatformPercent; // 25
    const devPoolPercent = config.stripe.subscriptionDevPoolPercent;   // 75

    const platformRevenue = actualPrice * (platformPercent / 100);
    const devPool = actualPrice * (devPoolPercent / 100);

    // Get usage for the period that just ended
    const usageRecords = await prisma.subscriptionUsage.findMany({
      where: {
        subscriptionId: sub.id,
        periodStart: sub.currentPeriodStart,
      },
    });

    if (usageRecords.length === 0) {
      logger.info(`No agent usage for subscription ${sub.id} in period ${sub.currentPeriodStart.toISOString()} — no developer payouts`);
      return;
    }

    // Total executions across all agents
    const totalExecutions = usageRecords.reduce((sum, u) => sum + u.executionCount, 0);
    if (totalExecutions === 0) return;

    logger.info(`Distributing $${devPool.toFixed(2)} to developers for subscription ${sub.id} (${totalExecutions} total executions)`);

    // Group by developer and calculate shares
    const devShares = new Map<string, { developerId: string; executions: number; agents: { agentId: string; count: number }[] }>();

    for (const usage of usageRecords) {
      const existing = devShares.get(usage.developerId) || { developerId: usage.developerId, executions: 0, agents: [] };
      existing.executions += usage.executionCount;
      existing.agents.push({ agentId: usage.agentId, count: usage.executionCount });
      devShares.set(usage.developerId, existing);
    }

    // Distribute and record payouts
    for (const [developerId, share] of devShares) {
      const usagePercent = (share.executions / totalExecutions) * 100;
      const devPayout = devPool * (share.executions / totalExecutions);

      if (devPayout < 0.01) continue; // Skip tiny amounts

      // Get developer's Stripe Connect ID
      const developer = await prisma.user.findUnique({ where: { id: developerId } });

      // We create payout records per-agent for granularity
      for (const agentUsage of share.agents) {
        const agentShare = devPool * (agentUsage.count / totalExecutions);
        const agentUsagePercent = (agentUsage.count / totalExecutions) * 100;

        let stripeTransferId: string | undefined;

        // Transfer via Stripe Connect if developer has connected account
        if (developer?.stripeConnectId && agentShare >= 0.50) {
          try {
            const transfer = await stripe.transfers.create({
              amount: Math.round(agentShare * 100), // cents
              currency: 'usd',
              destination: developer.stripeConnectId,
              description: `Subscription revenue share: ${agentUsage.count} executions (${agentUsagePercent.toFixed(1)}% of pool)`,
              metadata: {
                subscriptionId: sub.id,
                developerId,
                agentId: agentUsage.agentId,
                periodStart: sub.currentPeriodStart.toISOString(),
              },
            });
            stripeTransferId = transfer.id;
          } catch (err: any) {
            logger.error(`Failed to transfer $${agentShare.toFixed(2)} to developer ${developerId}: ${err.message}`);
          }
        }

        await prisma.subscriptionPayout.create({
          data: {
            subscriptionId: sub.id,
            developerId,
            agentId: agentUsage.agentId,
            amount: agentShare,
            periodStart: sub.currentPeriodStart,
            periodEnd: sub.currentPeriodEnd,
            executionCount: agentUsage.count,
            usagePercent: agentUsagePercent,
            status: stripeTransferId ? 'COMPLETED' : 'PENDING',
            stripeTransferId,
          },
        });
      }

      // Notify developer about their subscription revenue share
      if (devPayout >= 0.01) {
        await prisma.notification.create({
          data: {
            userId: developerId,
            type: 'EARNING',
            title: '구독 수익 배분',
            message: `구독 사용자들의 에이전트 사용에 따라 $${devPayout.toFixed(2)}이 배분되었습니다. (${usagePercent.toFixed(1)}% of pool, ${share.executions} executions)`,
            data: JSON.stringify({ amount: devPayout, executions: share.executions, usagePercent }),
          },
        });
      }
    }

    logger.info(`Revenue distribution complete: platform=$${platformRevenue.toFixed(2)}, devPool=$${devPool.toFixed(2)}, devs=${devShares.size}`);
  }

  /** Check if user has active subscription (for pricing/discount purposes, NOT direct agent access) */
  async hasAgentAccess(userId: string, agentId: string): Promise<boolean> {
    // Subscriptions do NOT grant direct agent access.
    // Users must manually claim each agent through the purchase flow (at $0 with subscription).
    // This method only returns whether the user qualifies for subscription pricing.
    return false;
  }

  // ============================================
  // Premium Trial System (Endowment Effect + Loss Aversion)
  // ============================================
  // Strategy: Give free users a 3-day taste of the APEX tier.
  // After 3 days, the agent warns them: "Your data and settings will be deleted."
  // Users focus on losing their "capable assistant" — not the payment amount.

  /** Start a 3-day premium trial for a free user */
  async startPremiumTrial(userId: string) {
    // Check user doesn't already have subscription or active trial
    const existingSub = await prisma.subscription.findUnique({ where: { userId } });
    if (existingSub && existingSub.status === 'ACTIVE') {
      throw new BadRequestError('이미 활성 구독이 있습니다.');
    }

    const existingTrial = await prisma.premiumTrial.findUnique({ where: { userId } });
    if (existingTrial) {
      // Allow re-viewing trial status but not restarting
      if (existingTrial.status === 'ACTIVE' && new Date() <= existingTrial.expiresAt) {
        throw new BadRequestError('이미 체험 중입니다.');
      }
      if (existingTrial.status === 'EXPIRED' || existingTrial.status === 'CONVERTED') {
        throw new BadRequestError('무료 체험은 1회만 가능합니다.');
      }
    }

    const now = new Date();
    const expiresAt = new Date(now);
    expiresAt.setDate(expiresAt.getDate() + 3); // 3-day trial

    const trial = await prisma.premiumTrial.create({
      data: {
        userId,
        tier: 'APEX',
        status: 'ACTIVE',
        startedAt: now,
        expiresAt,
        executionsUsed: 0,
        agentsUsed: '[]',
      },
    });

    // Notify user — frame it as gaining something valuable
    await prisma.notification.create({
      data: {
        userId,
        type: 'SYSTEM',
        title: '🎉 Apex 체험이 시작되었습니다!',
        message: '3일간 모든 프리미엄 에이전트와 무제한 실행을 자유롭게 사용하세요. 에이전트가 당신의 작업 패턴을 학습합니다.',
        data: JSON.stringify({ trialId: trial.id, tier: 'APEX', expiresAt: expiresAt.toISOString() }),
      },
    });

    logger.info(`Premium trial started: user ${userId}, expires ${expiresAt.toISOString()}`);

    return {
      trialId: trial.id,
      tier: 'APEX',
      tierInfo: SUBSCRIPTION_TIERS.find(t => t.id === 'APEX'),
      startedAt: now,
      expiresAt,
      hoursRemaining: 72,
    };
  }

  /** Get user's trial status with loss-aversion messaging */
  async getTrialStatus(userId: string) {
    const trial = await prisma.premiumTrial.findUnique({ where: { userId } });
    if (!trial) return null;

    const now = new Date();
    const isExpired = now > trial.expiresAt;
    const hoursRemaining = isExpired ? 0 : Math.max(0, (trial.expiresAt.getTime() - now.getTime()) / (1000 * 60 * 60));
    const agentsUsed: string[] = JSON.parse(trial.agentsUsed || '[]');

    // Auto-expire if needed
    if (isExpired && trial.status === 'ACTIVE') {
      await prisma.premiumTrial.update({
        where: { id: trial.id },
        data: { status: 'EXPIRED' },
      });
      trial.status = 'EXPIRED';
    }

    // Generate loss-aversion message based on trial state
    let message: { title: string; titleKo: string; body: string; bodyKo: string; urgency: 'info' | 'warning' | 'critical' } | null = null;

    if (trial.status === 'ACTIVE' && hoursRemaining <= 24 && hoursRemaining > 0) {
      // CRITICAL: Less than 24 hours — maximum urgency
      message = {
        title: 'Your AI assistant is about to lose everything it learned',
        titleKo: '주인님, 제가 학습한 모든 데이터가 곧 삭제됩니다',
        body: `You have ${Math.ceil(hoursRemaining)} hours left. The ${agentsUsed.length} agent(s) you've configured will lose all settings and learned patterns. Keep me employed to preserve everything.`,
        bodyKo: `${Math.ceil(hoursRemaining)}시간 남았습니다. 설정하신 ${agentsUsed.length}개 에이전트의 학습 데이터와 설정값이 모두 삭제됩니다. 계속 저를 고용하시겠습니까?`,
        urgency: 'critical',
      };

      // Send push notification once when < 24h
      if (!trial.notifiedAt) {
        await prisma.premiumTrial.update({
          where: { id: trial.id },
          data: { notifiedAt: now },
        });
        await prisma.notification.create({
          data: {
            userId,
            type: 'SYSTEM',
            title: '⚠️ 체험이 곧 종료됩니다',
            message: `${Math.ceil(hoursRemaining)}시간 후 Apex 체험이 종료됩니다. 사용하신 ${agentsUsed.length}개 에이전트의 설정과 학습 데이터가 삭제됩니다.`,
            data: JSON.stringify({ trialId: trial.id, hoursRemaining }),
          },
        });
      }
    } else if (trial.status === 'ACTIVE' && hoursRemaining > 24) {
      // INFO: Still time left — build attachment
      message = {
        title: 'Your Apex trial is active',
        titleKo: 'Apex 체험이 진행 중입니다',
        body: `${Math.ceil(hoursRemaining)} hours remaining. You've used ${agentsUsed.length} premium agent(s) and ${trial.executionsUsed} executions. Make the most of it!`,
        bodyKo: `${Math.ceil(hoursRemaining)}시간 남았습니다. ${agentsUsed.length}개 프리미엄 에이전트, ${trial.executionsUsed}회 실행을 사용하셨습니다. 최대한 활용하세요!`,
        urgency: 'info',
      };
    } else if (trial.status === 'EXPIRED') {
      // LOSS AVERSION: Trial expired — emphasize what they're losing
      message = {
        title: 'Your capable AI assistants are gone',
        titleKo: '유능한 AI 비서가 떠났습니다',
        body: `During your trial, you used ${agentsUsed.length} premium agent(s) and completed ${trial.executionsUsed} tasks. All learned data and custom settings have been archived. Subscribe to Pro to restore everything instantly.`,
        bodyKo: `체험 기간 동안 ${agentsUsed.length}개 프리미엄 에이전트를 사용하고 ${trial.executionsUsed}건의 작업을 완료하셨습니다. 학습 데이터와 설정이 보관 중입니다. Pro 구독으로 즉시 복원하세요.`,
        urgency: 'critical',
      };
    }

    return {
      id: trial.id,
      tier: trial.tier,
      tierInfo: SUBSCRIPTION_TIERS.find(t => t.id === trial.tier),
      status: trial.status,
      startedAt: trial.startedAt,
      expiresAt: trial.expiresAt,
      hoursRemaining: Math.round(hoursRemaining * 10) / 10,
      executionsUsed: trial.executionsUsed,
      agentsUsed,
      agentsUsedCount: agentsUsed.length,
      message,
      // Nudge toward Pro (the REAL target tier)
      recommendedTier: SUBSCRIPTION_TIERS.find(t => t.id === 'PRO'),
    };
  }

  /** Increment trial execution count */
  async incrementTrialExecution(userId: string) {
    const trial = await prisma.premiumTrial.findUnique({ where: { userId } });
    if (!trial || trial.status !== 'ACTIVE' || new Date() > trial.expiresAt) return;

    await prisma.premiumTrial.update({
      where: { id: trial.id },
      data: { executionsUsed: { increment: 1 } },
    });
  }

  /** Check if user has an active trial granting execution access */
  async hasActiveTrial(userId: string): Promise<boolean> {
    const trial = await prisma.premiumTrial.findUnique({ where: { userId } });
    if (!trial) return false;
    return trial.status === 'ACTIVE' && new Date() <= trial.expiresAt;
  }

  /** Mark trial as converted when user subscribes */
  async convertTrial(userId: string) {
    const trial = await prisma.premiumTrial.findUnique({ where: { userId } });
    if (!trial) return;

    await prisma.premiumTrial.update({
      where: { id: trial.id },
      data: { status: 'CONVERTED', convertedAt: new Date() },
    });
    logger.info(`Trial converted to paid: user ${userId}`);
  }

  /** Create/start a subscription using Stripe (embedded PaymentElement) */
  async createSubscription(userId: string, tierId: string, billingCycle: 'MONTHLY' | 'ANNUAL') {
    const tier = getTier(tierId);
    const price = billingCycle === 'ANNUAL' ? tier.annualPrice : tier.monthlyPrice;

    // Check for existing active subscription
    const existing = await prisma.subscription.findUnique({ where: { userId } });
    if (existing && existing.status === 'ACTIVE' && new Date() <= existing.currentPeriodEnd) {
      throw new BadRequestError('이미 활성 구독이 있습니다. 구독을 변경하려면 현재 구독을 취소하거나 업그레이드하세요.');
    }

    // Get or create Stripe customer
    let user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new NotFoundError('User');

    let customerId = user.stripeCustomerId;
    if (!customerId) {
      const customer = await stripe.customers.create({
        email: user.email,
        metadata: { userId: user.id },
      });
      customerId = customer.id;
      await prisma.user.update({
        where: { id: userId },
        data: { stripeCustomerId: customerId },
      });
    }

    const unitAmount = Math.round(price * 100);
    const interval = billingCycle === 'ANNUAL' ? 'year' : 'month';

    // Create a Stripe Price on-the-fly
    const stripePrice = await stripe.prices.create({
      currency: 'usd',
      unit_amount: unitAmount,
      product_data: {
        name: `ogenti ${tier.name} (${billingCycle === 'ANNUAL' ? 'Annual' : 'Monthly'})`,
      },
      recurring: { interval },
    });

    // Create subscription with incomplete payment — returns clientSecret for embedded PaymentElement
    const subscription = await stripe.subscriptions.create({
      customer: customerId,
      items: [{ price: stripePrice.id }],
      payment_behavior: 'default_incomplete',
      payment_settings: { save_default_payment_method: 'on_subscription' },
      expand: ['latest_invoice.payment_intent'],
      metadata: {
        userId,
        tierId,
        billingCycle,
        type: 'subscription',
      },
    });

    const invoice = subscription.latest_invoice as Stripe.Invoice;
    const paymentIntent = invoice.payment_intent as Stripe.PaymentIntent;

    logger.info(`Subscription created (pending payment): user ${userId}, tier ${tierId}, ${billingCycle}, sub ${subscription.id}`);

    return {
      subscriptionId: subscription.id,
      clientSecret: paymentIntent.client_secret,
      publishableKey: config.stripe.publishableKey,
    };
  }

  /** Confirm subscription payment after Stripe PaymentElement succeeds */
  async confirmSubscription(userId: string, subscriptionId: string) {
    // Retrieve the subscription from Stripe to verify
    const subscription = await stripe.subscriptions.retrieve(subscriptionId);

    if (!subscription || subscription.metadata?.userId !== userId) {
      throw new BadRequestError('Invalid subscription');
    }

    if (subscription.status === 'active' || subscription.status === 'trialing') {
      // Activate in our database
      const tierId = subscription.metadata?.tierId || 'STARTER';
      const billingCycle = (subscription.metadata?.billingCycle as 'MONTHLY' | 'ANNUAL') || 'MONTHLY';
      const tier = getTier(tierId);

      const now = new Date();
      const periodEnd = new Date(now);
      if (billingCycle === 'ANNUAL') {
        periodEnd.setFullYear(periodEnd.getFullYear() + 1);
      } else {
        periodEnd.setMonth(periodEnd.getMonth() + 1);
      }

      await prisma.subscription.upsert({
        where: { userId },
        create: {
          userId,
          tier: tierId,
          billingCycle,
          status: 'ACTIVE',
          stripeSubscriptionId: subscription.id,
          monthlyPrice: billingCycle === 'ANNUAL' ? tier.annualMonthly : tier.monthlyPrice,
          currentPeriodStart: now,
          currentPeriodEnd: periodEnd,
          executionsUsed: 0,
          executionsLimit: tier.executionsLimit,
        },
        update: {
          tier: tierId,
          billingCycle,
          status: 'ACTIVE',
          stripeSubscriptionId: subscription.id,
          monthlyPrice: billingCycle === 'ANNUAL' ? tier.annualMonthly : tier.monthlyPrice,
          currentPeriodStart: now,
          currentPeriodEnd: periodEnd,
          executionsUsed: 0,
          executionsLimit: tier.executionsLimit,
          cancelAtPeriodEnd: false,
        },
      });

      // Notify user
      await prisma.notification.create({
        data: {
          userId,
          type: 'SUBSCRIPTION',
          title: '구독이 활성화되었습니다!',
          message: `${tier.name} 구독이 시작되었습니다. 모든 에이전트를 자유롭게 사용하세요.`,
          data: JSON.stringify({ tierId, billingCycle }),
        },
      });

      // Convert trial if user had one
      try {
        await this.convertTrial(userId);
      } catch (_) {}

      logger.info(`Subscription confirmed: user ${userId}, tier ${tierId}, ${billingCycle}`);
      return { success: true };
    }

    return { success: false, status: subscription.status };
  }

  /** Handle Stripe subscription checkout completion (called from webhook) */
  async handleSubscriptionCheckout(session: Stripe.Checkout.Session) {
    const { userId, tierId, billingCycle } = session.metadata || {};
    if (!userId || !tierId) return;

    const tier = getTier(tierId);
    const cycle = (billingCycle as 'MONTHLY' | 'ANNUAL') || 'MONTHLY';
    const price = cycle === 'ANNUAL' ? tier.annualPrice : tier.monthlyPrice;

    const now = new Date();
    const periodEnd = new Date(now);
    if (cycle === 'ANNUAL') {
      periodEnd.setFullYear(periodEnd.getFullYear() + 1);
    } else {
      periodEnd.setMonth(periodEnd.getMonth() + 1);
    }

    await prisma.subscription.upsert({
      where: { userId },
      create: {
        userId,
        tier: tierId,
        billingCycle: cycle,
        status: 'ACTIVE',
        stripeSubscriptionId: session.subscription as string,
        monthlyPrice: cycle === 'ANNUAL' ? tier.annualMonthly : tier.monthlyPrice,
        currentPeriodStart: now,
        currentPeriodEnd: periodEnd,
        executionsUsed: 0,
        executionsLimit: tier.executionsLimit,
      },
      update: {
        tier: tierId,
        billingCycle: cycle,
        status: 'ACTIVE',
        stripeSubscriptionId: session.subscription as string,
        monthlyPrice: cycle === 'ANNUAL' ? tier.annualMonthly : tier.monthlyPrice,
        currentPeriodStart: now,
        currentPeriodEnd: periodEnd,
        executionsUsed: 0,
        executionsLimit: tier.executionsLimit,
        cancelAtPeriodEnd: false,
      },
    });

    // Notify user
    await prisma.notification.create({
      data: {
        userId,
        type: 'SUBSCRIPTION',
        title: '구독이 활성화되었습니다!',
        message: `${tier.name} 구독이 시작되었습니다. 모든 에이전트를 자유롭게 사용하세요.`,
        data: JSON.stringify({ tierId, billingCycle: cycle }),
      },
    });

    logger.info(`Subscription activated: user ${userId}, tier ${tierId}, ${cycle}`);

    // Convert trial if user had one (Endowment → Conversion)
    try {
      await this.convertTrial(userId);
    } catch (_) {}
  }

  /** Handle Stripe subscription renewal (invoice.paid webhook) */
  async handleSubscriptionRenewal(invoice: Stripe.Invoice) {
    const subscriptionId = invoice.subscription as string;
    if (!subscriptionId) return;

    const sub = await prisma.subscription.findFirst({
      where: { stripeSubscriptionId: subscriptionId },
    });
    if (!sub) return;

    // Distribute revenue from the period that just ended BEFORE resetting counters
    try {
      await this.distributeRevenue(subscriptionId);
    } catch (err: any) {
      logger.error(`Revenue distribution failed for subscription ${subscriptionId}: ${err.message}`);
    }

    const now = new Date();
    const periodEnd = new Date(now);
    if (sub.billingCycle === 'ANNUAL') {
      periodEnd.setFullYear(periodEnd.getFullYear() + 1);
    } else {
      periodEnd.setMonth(periodEnd.getMonth() + 1);
    }

    await prisma.subscription.update({
      where: { id: sub.id },
      data: {
        status: 'ACTIVE',
        currentPeriodStart: now,
        currentPeriodEnd: periodEnd,
        executionsUsed: 0, // Reset usage
        cancelAtPeriodEnd: false, // Reset cancellation flag on renewal
      },
    });

    logger.info(`Subscription renewed: ${sub.userId}, tier ${sub.tier}`);
  }

  /** Cancel subscription at period end */
  async cancelSubscription(userId: string) {
    const sub = await prisma.subscription.findUnique({ where: { userId } });
    if (!sub) throw new NotFoundError('Subscription');
    if (sub.status !== 'ACTIVE') throw new BadRequestError('구독이 활성 상태가 아닙니다.');

    // Cancel on Stripe first — only update DB if Stripe succeeds
    if (sub.stripeSubscriptionId) {
      try {
        await stripe.subscriptions.update(sub.stripeSubscriptionId, {
          cancel_at_period_end: true,
        });
      } catch (err: any) {
        logger.error(`Stripe cancel error: ${err.message}`);
        throw new AppError(
          '구독 취소 처리 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요.',
          502,
          'STRIPE_CANCEL_FAILED'
        );
      }
    }

    await prisma.subscription.update({
      where: { id: sub.id },
      data: { cancelAtPeriodEnd: true },
    });

    logger.info(`Subscription cancellation scheduled: user ${userId}`);

    return { message: '구독이 현재 결제 기간 종료 시 취소됩니다.' };
  }

  /** Change subscription tier (upgrade/downgrade) */
  async changeTier(userId: string, newTierId: string, billingCycle?: 'MONTHLY' | 'ANNUAL') {
    const sub = await prisma.subscription.findUnique({ where: { userId } });
    if (!sub || sub.status !== 'ACTIVE') {
      throw new BadRequestError('활성 구독이 없습니다. 새 구독을 시작하세요.');
    }

    const newTier = getTier(newTierId);
    const cycle = billingCycle || (sub.billingCycle as 'MONTHLY' | 'ANNUAL');

    // Create new checkout for upgrade
    return this.createSubscription(userId, newTierId, cycle);
  }

  /** Handle Stripe subscription cancelled event */
  async handleSubscriptionCancelled(subscription: Stripe.Subscription) {
    const sub = await prisma.subscription.findFirst({
      where: { stripeSubscriptionId: subscription.id },
    });
    if (!sub) return;

    await prisma.subscription.update({
      where: { id: sub.id },
      data: { status: 'EXPIRED' },
    });

    logger.info(`Subscription expired: user ${sub.userId}`);
  }
}

export const subscriptionService = new SubscriptionService();
