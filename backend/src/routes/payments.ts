import { Router, Request, Response, NextFunction } from 'express';
import { authenticate, AuthRequest } from '../middleware/auth';
import { paymentService } from '../services/paymentService';

const router = Router();

// POST /api/payments/claim-free - Claim a free agent (no payment)
router.post('/claim-free', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { agentId } = req.body;
    const purchase = await paymentService.claimFreeAgent(req.userId!, agentId);
    res.json({ success: true, data: purchase });
  } catch (error) {
    next(error);
  }
});

// POST /api/payments/create-intent - Create PaymentIntent for in-app checkout
router.post('/create-intent', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { agentId } = req.body;
    const result = await paymentService.createPaymentIntent(req.userId!, agentId);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/payments/confirm - Confirm purchase after payment
router.post('/confirm', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { agentId, paymentIntentId } = req.body;
    const result = await paymentService.confirmPurchase(req.userId!, agentId, paymentIntentId);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/payments/checkout
router.post('/checkout', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const { agentId } = req.body;
    const result = await paymentService.createCheckoutSession(req.userId!, agentId);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

// POST /api/payments/webhook - Stripe webhook
router.post('/webhook', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const sig = req.headers['stripe-signature'] as string;
    const result = await paymentService.handleWebhook(req.body, sig);
    res.json(result);
  } catch (error) {
    next(error);
  }
});

// GET /api/payments/purchases
router.get('/purchases', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const purchases = await paymentService.getUserPurchases(req.userId!);
    res.json({ success: true, data: purchases });
  } catch (error) {
    next(error);
  }
});

// GET /api/payments/earnings - Developer earnings
router.get('/earnings', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const earnings = await paymentService.getDeveloperEarnings(req.userId!);
    res.json({ success: true, data: earnings });
  } catch (error) {
    next(error);
  }
});

// POST /api/payments/connect - Create Stripe Connect account
router.post('/connect', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const result = await paymentService.createConnectAccount(req.userId!);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

export default router;
