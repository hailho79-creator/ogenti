import Stripe from 'stripe';
import prisma from '../models';
import { config } from '../config';
import { NotFoundError, BadRequestError, AppError } from '../middleware/errorHandler';
import { logger } from '../utils/logger';
import { generateLicenseKey } from '../utils/crypto';
import { subscriptionService } from './subscriptionService';

// Lazy-initialize Stripe to avoid crash when secret key is empty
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

export class PaymentService {
  /**
   * Claim an agent without payment.
   * Works for: free agents (price = 0) OR any agent when user has active subscription/trial.
   */
  async claimFreeAgent(userId: string, agentId: string) {
    const agent = await prisma.agent.findUnique({
      where: { id: agentId },
      include: { developer: true },
    });
    if (!agent) throw new NotFoundError('Agent');

    // Allow claiming if: agent is free OR user has active subscription/trial
    const hasSubscription = await subscriptionService.hasActiveSubscription(userId);
    const hasTrial = await subscriptionService.hasActiveTrial(userId);
    const canClaimFree = agent.price === 0 || hasSubscription || hasTrial;

    if (!canClaimFree) {
      throw new BadRequestError('Agent is not free. Use payment flow or subscribe to a plan.');
    }

    // Check if already claimed
    const existing = await prisma.purchase.findUnique({
      where: { userId_agentId: { userId, agentId } },
    });
    if (existing && existing.status === 'COMPLETED') {
      throw new BadRequestError('Agent already claimed');
    }

    // Create completed purchase for free agent
    const purchase = await prisma.purchase.upsert({
      where: { userId_agentId: { userId, agentId } },
      create: {
        userId,
        agentId,
        amount: 0,
        platformFee: 0,
        developerPayout: 0,
        currency: agent.currency,
        status: 'COMPLETED',
        licenseKey: generateLicenseKey(),
      },
      update: {
        status: 'COMPLETED',
      },
    });

    // Increment downloads
    await prisma.agent.update({
      where: { id: agentId },
      data: { downloads: { increment: 1 } },
    });

    // Notify developer
    if (agent.developerId) {
      await prisma.notification.create({
        data: {
          userId: agent.developerId,
          type: 'SALE',
          title: 'New user!',
          message: `Your free agent "${agent.name}" was claimed by a new user`,
          data: JSON.stringify({ agentId }),
        },
      });
    }

    logger.info(`Free agent claimed: user ${userId}, agent ${agentId}`);

    return purchase;
  }

  async createPaymentIntent(userId: string, agentId: string) {
    const agent = await prisma.agent.findUnique({
      where: { id: agentId },
      include: { developer: true },
    });
    if (!agent) throw new NotFoundError('Agent');
    if (agent.price === 0) throw new BadRequestError('Agent is free. Use claim endpoint.');

    // Check if already purchased
    const existing = await prisma.purchase.findUnique({
      where: { userId_agentId: { userId, agentId } },
    });
    if (existing && existing.status === 'COMPLETED') {
      throw new BadRequestError('Agent already purchased');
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

    const unitAmount = Math.round(agent.price * 100);

    // Revenue sharing logic:
    // - Platform agent (developer.role === 'ADMIN' or no stripeConnectId): 100% to platform
    // - Third-party developer agent (has stripeConnectId): 15% platform, 85% developer
    const isPlatformAgent = agent.developer.role === 'ADMIN' || !agent.developer.stripeConnectId;
    const platformFeePercent = isPlatformAgent ? 100 : config.stripe.platformFeePercent; // default 15
    const platformFeeAmount = Math.round(unitAmount * (platformFeePercent / 100));
    const developerPayoutAmount = unitAmount - platformFeeAmount;

    const intentParams: Stripe.PaymentIntentCreateParams = {
      amount: unitAmount,
      currency: agent.currency.toLowerCase(),
      customer: customerId,
      metadata: {
        userId,
        agentId,
        developerId: agent.developerId,
        isPlatformAgent: isPlatformAgent ? 'true' : 'false',
        platformFeePercent: String(platformFeePercent),
      },
      automatic_payment_methods: { enabled: true },
    };

    // Only use Stripe Connect transfer for third-party developers
    if (!isPlatformAgent && agent.developer.stripeConnectId) {
      intentParams.application_fee_amount = platformFeeAmount;
      intentParams.transfer_data = { destination: agent.developer.stripeConnectId };
    }

    const paymentIntent = await stripe.paymentIntents.create(intentParams);

    // Create pending purchase
    await prisma.purchase.upsert({
      where: { userId_agentId: { userId, agentId } },
      create: {
        userId,
        agentId,
        stripePaymentId: paymentIntent.id,
        amount: agent.price,
        platformFee: agent.price * (platformFeePercent / 100),
        developerPayout: agent.price * ((100 - platformFeePercent) / 100),
        currency: agent.currency,
        status: 'PENDING',
        licenseKey: generateLicenseKey(),
      },
      update: {
        stripePaymentId: paymentIntent.id,
        status: 'PENDING',
      },
    });

    logger.info(`PaymentIntent created: ${paymentIntent.id} for agent ${agentId} (platform=${isPlatformAgent}, fee=${platformFeePercent}%)`);

    return {
      clientSecret: paymentIntent.client_secret,
      publishableKey: config.stripe.publishableKey,
      paymentIntentId: paymentIntent.id,
    };
  }

  async confirmPurchase(userId: string, agentId: string, paymentIntentId: string) {
    const paymentIntent = await stripe.paymentIntents.retrieve(paymentIntentId);

    if (paymentIntent.status !== 'succeeded') {
      throw new BadRequestError('Payment not completed');
    }

    const agent = await prisma.agent.findUnique({
      where: { id: agentId },
      include: { developer: true },
    });
    if (!agent) throw new NotFoundError('Agent');

    const amount = paymentIntent.amount / 100;
    const isPlatformAgent = agent.developer.role === 'ADMIN' || !agent.developer.stripeConnectId;
    const platformFeePercent = isPlatformAgent ? 100 : config.stripe.platformFeePercent;
    const platformFee = amount * (platformFeePercent / 100);
    const developerPayout = amount - platformFee;

    await prisma.purchase.upsert({
      where: { userId_agentId: { userId, agentId } },
      create: {
        userId,
        agentId,
        stripePaymentId: paymentIntentId,
        amount,
        platformFee,
        developerPayout,
        currency: paymentIntent.currency.toUpperCase(),
        status: 'COMPLETED',
        licenseKey: generateLicenseKey(),
      },
      update: {
        stripePaymentId: paymentIntentId,
        amount,
        platformFee,
        developerPayout,
        status: 'COMPLETED',
      },
    });

    await prisma.agent.update({
      where: { id: agentId },
      data: { downloads: { increment: 1 } },
    });

    logger.info(`Purchase confirmed: user ${userId}, agent ${agentId}, amount ${amount}, platform=${isPlatformAgent} (fee=${platformFeePercent}%)`);

    return { success: true };
  }

  async createCheckoutSession(userId: string, agentId: string) {
    const agent = await prisma.agent.findUnique({
      where: { id: agentId },
      include: { developer: true },
    });
    if (!agent) throw new NotFoundError('Agent');
    if (agent.price === 0) throw new BadRequestError('Agent is free. Use claim endpoint.');

    // Check if already purchased
    const existing = await prisma.purchase.findUnique({
      where: { userId_agentId: { userId, agentId } },
    });
    if (existing && existing.status === 'COMPLETED') {
      throw new BadRequestError('Agent already purchased');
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

    // Create price for the agent
    const unitAmount = Math.round(agent.price * 100);

    const sessionParams: Stripe.Checkout.SessionCreateParams = {
      customer: customerId,
      mode: agent.pricingModel.includes('SUBSCRIPTION') ? 'subscription' : 'payment',
      line_items: [
        {
          price_data: {
            currency: agent.currency.toLowerCase(),
            unit_amount: unitAmount,
            product_data: {
              name: agent.name,
              description: agent.description,
              metadata: { agentId: agent.id },
            },
            ...(agent.pricingModel === 'SUBSCRIPTION_MONTHLY'
              ? { recurring: { interval: 'month' } }
              : agent.pricingModel === 'SUBSCRIPTION_YEARLY'
              ? { recurring: { interval: 'year' } }
              : {}),
          },
          quantity: 1,
        },
      ],
      metadata: {
        userId,
        agentId,
        developerId: agent.developerId,
      },
      success_url: `${config.frontendUrl}/checkout/success?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${config.frontendUrl}/marketplace/${agent.slug}`,
      payment_intent_data: agent.pricingModel.includes('SUBSCRIPTION')
        ? undefined
        : agent.developer.stripeConnectId
          ? {
              application_fee_amount: Math.round(unitAmount * (config.stripe.platformFeePercent / 100)),
              transfer_data: { destination: agent.developer.stripeConnectId },
            }
          : undefined,
    };

    const session = await stripe.checkout.sessions.create(sessionParams);

    logger.info(`Checkout session created: ${session.id} for agent ${agentId}`);

    return {
      sessionId: session.id,
      url: session.url,
    };
  }

  async handleWebhook(rawBody: Buffer, signature: string) {
    let event: Stripe.Event;

    try {
      event = stripe.webhooks.constructEvent(rawBody, signature, config.stripe.webhookSecret);
    } catch (err: any) {
      throw new BadRequestError(`Webhook signature verification failed: ${err.message}`);
    }

    logger.info(`Stripe webhook received: ${event.type}`);

    switch (event.type) {
      case 'checkout.session.completed': {
        const session = event.data.object as Stripe.Checkout.Session;
        if (session.metadata?.type === 'subscription') {
          await subscriptionService.handleSubscriptionCheckout(session);
        } else {
          await this.handleCheckoutComplete(session);
        }
        break;
      }
      case 'payment_intent.succeeded':
        await this.handlePaymentSuccess(event.data.object as Stripe.PaymentIntent);
        break;
      case 'payment_intent.payment_failed':
        await this.handlePaymentFailed(event.data.object as Stripe.PaymentIntent);
        break;
      case 'customer.subscription.deleted':
        await subscriptionService.handleSubscriptionCancelled(event.data.object as Stripe.Subscription);
        break;
      case 'invoice.paid': {
        const invoice = event.data.object as Stripe.Invoice;
        if (invoice.subscription) {
          await subscriptionService.handleSubscriptionRenewal(invoice);
        }
        break;
      }
    }

    return { received: true };
  }

  private async handleCheckoutComplete(session: Stripe.Checkout.Session) {
    const { userId, agentId, developerId } = session.metadata || {};
    if (!userId || !agentId) return;

    const agent = await prisma.agent.findUnique({
      where: { id: agentId },
      include: { developer: true },
    });
    if (!agent) return;

    const amount = (session.amount_total || 0) / 100;
    const isPlatformAgent = agent.developer.role === 'ADMIN' || !agent.developer.stripeConnectId;
    const platformFeePercent = isPlatformAgent ? 100 : config.stripe.platformFeePercent;
    const platformFee = amount * (platformFeePercent / 100);
    const developerPayout = amount - platformFee;

    await prisma.purchase.upsert({
      where: { userId_agentId: { userId, agentId } },
      create: {
        userId,
        agentId,
        stripePaymentId: session.payment_intent as string,
        amount,
        platformFee,
        developerPayout,
        currency: session.currency?.toUpperCase() || 'USD',
        status: 'COMPLETED',
        licenseKey: generateLicenseKey(),
      },
      update: {
        stripePaymentId: session.payment_intent as string,
        amount,
        platformFee,
        developerPayout,
        status: 'COMPLETED',
      },
    });

    await prisma.agent.update({
      where: { id: agentId },
      data: { downloads: { increment: 1 } },
    });

    // Notify developer
    if (developerId && !isPlatformAgent) {
      await prisma.notification.create({
        data: {
          userId: developerId,
          type: 'SALE',
          title: 'New sale!',
          message: `Your agent "${agent.name}" was purchased for $${amount.toFixed(2)} (your share: $${developerPayout.toFixed(2)})`,
          data: JSON.stringify({ agentId, amount, developerPayout }),
        },
      });
    }

    logger.info(`Purchase completed: user ${userId}, agent ${agentId}, amount ${amount}, platform=${isPlatformAgent}`);
  }

  private async handlePaymentSuccess(paymentIntent: Stripe.PaymentIntent) {
    logger.info(`Payment succeeded: ${paymentIntent.id}`);
  }

  private async handlePaymentFailed(paymentIntent: Stripe.PaymentIntent) {
    logger.warn(`Payment failed: ${paymentIntent.id}`);
    const { userId, agentId } = paymentIntent.metadata || {};
    if (userId && agentId) {
      await prisma.purchase.updateMany({
        where: { userId, agentId, status: 'PENDING' },
        data: { status: 'FAILED' },
      });
    }
  }

  async getDeveloperEarnings(developerId: string) {
    const now = new Date();
    const startOfMonth = new Date(now.getFullYear(), now.getMonth(), 1);
    const startOfLastMonth = new Date(now.getFullYear(), now.getMonth() - 1, 1);

    const [totalResult, thisMonthResult, lastMonthResult, recentTransactions] = await Promise.all([
      prisma.purchase.aggregate({
        where: {
          agent: { developerId },
          status: 'COMPLETED',
        },
        _sum: { developerPayout: true },
      }),
      prisma.purchase.aggregate({
        where: {
          agent: { developerId },
          status: 'COMPLETED',
          createdAt: { gte: startOfMonth },
        },
        _sum: { developerPayout: true },
      }),
      prisma.purchase.aggregate({
        where: {
          agent: { developerId },
          status: 'COMPLETED',
          createdAt: { gte: startOfLastMonth, lt: startOfMonth },
        },
        _sum: { developerPayout: true },
      }),
      prisma.purchase.findMany({
        where: { agent: { developerId }, status: 'COMPLETED' },
        include: { agent: { select: { name: true } }, user: { select: { username: true } } },
        orderBy: { createdAt: 'desc' },
        take: 50,
      }),
    ]);

    return {
      totalEarnings: totalResult._sum.developerPayout || 0,
      pendingPayout: 0,
      thisMonth: thisMonthResult._sum.developerPayout || 0,
      lastMonth: lastMonthResult._sum.developerPayout || 0,
      transactions: recentTransactions,
    };
  }

  async createConnectAccount(userId: string) {
    // Graceful check: if Stripe is not configured, return a helpful message
    if (!config.stripe.secretKey) {
      throw new BadRequestError('Stripe가 아직 설정되지 않았습니다. 관리자에게 문의하세요.');
    }

    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new NotFoundError('User');

    if (user.stripeConnectId) {
      const loginLink = await stripe.accounts.createLoginLink(user.stripeConnectId);
      return { url: loginLink.url };
    }

    const account = await stripe.accounts.create({
      type: 'express',
      email: user.email,
      metadata: { userId: user.id },
      capabilities: {
        card_payments: { requested: true },
        transfers: { requested: true },
      },
    });

    await prisma.user.update({
      where: { id: userId },
      data: { stripeConnectId: account.id },
    });

    const accountLink = await stripe.accountLinks.create({
      account: account.id,
      refresh_url: `${config.frontendUrl}/developer/stripe/refresh`,
      return_url: `${config.frontendUrl}/developer/stripe/return`,
      type: 'account_onboarding',
    });

    return { url: accountLink.url };
  }

  async getUserPurchases(userId: string) {
    return prisma.purchase.findMany({
      where: { userId, status: 'COMPLETED' },
      include: {
        agent: {
          include: {
            developer: {
              select: { id: true, username: true, displayName: true },
            },
          },
        },
      },
      orderBy: { createdAt: 'desc' },
    });
  }
}

export const paymentService = new PaymentService();
